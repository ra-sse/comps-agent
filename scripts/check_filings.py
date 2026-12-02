# /// script
# requires-python = ">=3.12,<3.13"
# dependencies = ["xbrl-filings-api", "requests", "pyyaml"]
# ///
"""Throwaway availability check: does each candidate company have an English
ESEF annual report with xHTML + xBRL-JSON on filings.xbrl.org?

Run with:
    uv run --python 3.12 scripts/check_filings.py ASML BESI "Infineon=Infineon Technologies AG"
    uv run --python 3.12 scripts/check_filings.py --file config/companies.yaml
    uv run --python 3.12 scripts/check_filings.py --file config/companies.yaml --pin config/pinned_filings.yaml

Each company is a search name, optionally followed by "=exact legal name" to
pick one entity when several match. The YAML file maps a search name to either the exact legal name (may be empty)
or a mapping with optional legal_name, group (demo/eval) and subgroup:
    BESI:
    ASML: ASML Holding N.V.
    ASM International:
      legal_name: ASM International N.V.
      group: demo
      subgroup: equipment
With --pin, the eligible companies are written to a YAML file with the exact
filing URLs, so later pipeline steps use the same filing every time.

Not part of the pipeline. No LLM calls. Selection logic:
1. Find the latest full annual reporting period (never an older year).
2. List every filing for that period (one per language variant).
3. Read each variant's xHTML to detect its real language, and pick English.
Downloads are limited to the xHTML of the variants of that one period (held in
memory), plus one xBRL-JSON read when an interim filing has to be ruled out.
"""

import argparse
import json
import re
import sys
import warnings
from dataclasses import dataclass, field
from datetime import date

import requests
import xbrl_filings_api as xf
import yaml

BASE_URL = "https://filings.xbrl.org"
USER_AGENT = "comps-agent availability check (personal portfolio project; research use)"
TIMEOUT = 60
# A newest annual period ending more than this long ago means the latest year's
# report is missing from filings.xbrl.org. We do not fall back to it.
MAX_AGE_DAYS = 480

# English is accepted only if at least this share of the visible words are one of
# the 10 English stop-words below (see detect_language for how it was chosen).
MIN_ENGLISH_SHARE = 0.08

# Small stop-word lists for a quick "what language is the visible text" check.
STOPWORDS = {
    "en": ["the", "and", "of", "to", "in", "is", "for", "that", "with", "our"],
    "fr": ["le", "la", "les", "des", "et", "du", "une", "pour", "dans", "est"],
    "sv": ["och", "att", "det", "som", "för", "är", "av", "med", "till", "den"],
    "da": ["og", "at", "det", "som", "til", "er", "af", "med", "den", "ikke"],
    "fi": ["ja", "on", "että", "oli", "ei", "se", "myös", "sekä", "joka", "kuin"],
}


warnings.filterwarnings("ignore", category=xf.FilterNotSupportedWarning)  # filter works; warning is noise


def install_user_agent() -> None:
    """xbrl-filings-api calls requests.get() with fixed headers and has no
    user-agent option, so wrap requests.get to add ours to every request.

    The library also sends 'Content-Type: application/vnd.api+json' on its GET
    requests. As of 2026-12 filings.xbrl.org answers any GET carrying that
    header with 403 Forbidden, so the wrapper drops it."""
    original_get = requests.get

    def get_with_user_agent(url, *args, **kwargs):
        headers = dict(kwargs.pop("headers", None) or {})
        headers.pop("Content-Type", None)
        headers.setdefault("User-Agent", USER_AGENT)
        return original_get(url, *args, headers=headers, **kwargs)

    requests.get = get_with_user_agent


@dataclass
class Variant:
    """One filing = one language variant of the annual report."""

    filing: object
    language: str = "?"
    xhtml_ok: bool = False
    json_ok: bool = False


@dataclass
class Result:
    search_name: str
    group: str | None = None
    subgroup: str | None = None
    entity_name: str = "-"
    lei: str = "-"
    fiscal_year_end: str = "-"
    variants: list[Variant] = field(default_factory=list)
    selected: Variant | None = None
    reporting_standard: str = "-"
    status: str = "-"
    notes: list[str] = field(default_factory=list)


def find_entity(search_name: str, expected_name: str | None, notes: list[str]) -> dict | None:
    """Search entity names on filings.xbrl.org (the library cannot filter by name)."""
    pattern = json.dumps([{"name": "name", "op": "ilike", "val": f"%{search_name}%"}])
    response = requests.get(
        f"{BASE_URL}/api/entities",
        params={"filter": pattern, "page[size]": 50},
        timeout=TIMEOUT,
    )
    response.raise_for_status()
    candidates = [item["attributes"] for item in response.json()["data"]]
    # Keep names that start with the search term (drops e.g. "Azelis" for "Elis").
    candidates = [c for c in candidates if c["name"].lower().startswith(search_name.lower())]
    exact = [c for c in candidates if expected_name and c["name"].lower() == expected_name.lower()]
    if len(candidates) > 1:
        others = ", ".join(f"{c['name']} ({c['identifier']})" for c in candidates)
        if exact:
            notes.append(f"several entities matched: {others}; chose exact name '{expected_name}'")
        else:
            # Never guess between entities: report and let the owner pick one.
            notes.append(f"several entities matched and no exact name given: {others}")
    if exact:
        return exact[0]
    return candidates[0] if len(candidates) == 1 else None


def check_legal_entity(lei: str, notes: list[str]) -> None:
    """Cross-check the LEI against GLEIF (legal name, status, country)."""
    response = requests.get(f"https://api.gleif.org/api/v1/lei-records/{lei}", timeout=TIMEOUT)
    if response.status_code != 200:
        notes.append(f"GLEIF lookup failed (HTTP {response.status_code})")
        return
    entity = response.json()["data"]["attributes"]["entity"]
    notes.append(
        f"GLEIF: {entity['legalName']['name']}, status {entity['status']}, "
        f"country {entity['legalAddress']['country']}"
    )


def classify_by_period_length(json_url: str) -> float:
    """Longest reporting period (in days) found in an xBRL-JSON file: ~365 = annual."""
    response = requests.get(json_url, timeout=TIMEOUT)
    response.raise_for_status()
    longest = 0
    for fact in response.json().get("facts", {}).values():
        period = fact.get("dimensions", {}).get("period", "")
        if "/" in period:
            start, end = period.split("/")
            days = (date.fromisoformat(end[:10]) - date.fromisoformat(start[:10])).days
            longest = max(longest, days)
    return longest


def detect_reporting_standard(json_url: str) -> str:
    """Reporting standard from the concept prefixes of the facts in an xBRL-JSON
    file: ifrs-full means IFRS, us-gaap means US GAAP. Company-specific
    extension prefixes are ignored."""
    response = requests.get(json_url, timeout=TIMEOUT)
    response.raise_for_status()
    counts = {"ifrs-full": 0, "us-gaap": 0}
    for fact in response.json().get("facts", {}).values():
        prefix = fact.get("dimensions", {}).get("concept", "").split(":")[0]
        if prefix in counts:
            counts[prefix] += 1
    found = [prefix for prefix, n in counts.items() if n > 0]
    if len(found) == 1:
        return found[0]
    return "unclear (" + ", ".join(f"{k}={v}" for k, v in counts.items()) + ")"


def latest_annual_period_filings(lei: str, notes: list[str]) -> list:
    """All filings (language variants) for the newest full annual period.

    Filings are grouped by period end date. Metadata has no filing-type field,
    and some issuers (ISS) also file half-year reports. If the recent period
    ends all fall in the same month, the newest period is annual. Otherwise one
    filing of the newest period has its xBRL-JSON read to measure the period
    length; interim periods are skipped, but never into an older fiscal year
    than the newest annual one.
    """
    filings = xf.get_filings(
        filters={"entity.identifier": lei}, sort="-last_end_date", limit=12
    )
    by_period: dict = {}
    for filing in filings:
        by_period.setdefault(filing.last_end_date, []).append(filing)
    periods = sorted(by_period, reverse=True)
    if not periods:
        return []
    recent = [p for p in periods if (periods[0] - p).days < 400]
    if len({p.month for p in recent}) == 1:
        return by_period[periods[0]]
    for period in recent:
        days = classify_by_period_length(by_period[period][0].json_url)
        if days >= 330:
            return by_period[period]
        notes.append(f"skipped interim period ending {period} (longest period {days} days)")
    return []


def url_exists(url: str | None) -> bool:
    if not url:
        return False
    response = requests.head(url, allow_redirects=True, timeout=TIMEOUT)
    return response.status_code == 200


def detect_language(xhtml: str) -> tuple[str, str]:
    """Return ("en" or "unclear", evidence).

    English must be positively confirmed, two conditions together:
    1. the English stop-words make up at least MIN_ENGLISH_SHARE of all visible
       words, and
    2. the html lang attribute is "en" or absent (it must not contradict).
    Anything else is "unclear". Other languages are not identified; their
    stop-word counts are only shown as evidence."""
    declared = re.search(r'<html[^>]*?\b(?:xml:)?lang="([^"]+)"', xhtml, re.I)
    declared_lang = declared.group(1).lower()[:2] if declared else "none"

    text = re.sub(r"(?is)<ix:header.*?</ix:header>|<script.*?</script>|<style.*?</style>", " ", xhtml)
    text = re.sub(r"(?s)<[^>]+>", " ", text)
    words = re.findall(r"[a-zà-ÿ]+", text.lower()[:400_000])
    scores = {lang: sum(words.count(w) for w in set(stop)) for lang, stop in STOPWORDS.items()}
    english_share = scores["en"] / len(words) if words else 0.0
    is_english = english_share >= MIN_ENGLISH_SHARE and declared_lang in ("en", "none")
    summary = ", ".join(f"{k}={v}" for k, v in scores.items())
    evidence = f"html lang={declared_lang}; english share {english_share:.1%}; stopwords {summary}"
    return ("en" if is_english else "unclear"), evidence


def inspect_variant(filing, notes: list[str]) -> Variant:
    variant = Variant(filing)
    variant.json_ok = url_exists(filing.json_url)
    if filing.xhtml_url:
        report = requests.get(filing.xhtml_url, timeout=TIMEOUT)
        variant.xhtml_ok = report.status_code == 200
        if variant.xhtml_ok:
            variant.language, evidence = detect_language(report.text)
            notes.append(f"variant {filing.xhtml_url.rsplit('/', 1)[-1]}: {variant.language} ({evidence})")
    return variant


def check_company(search_name: str, expected_name: str | None) -> Result:
    result = Result(search_name)
    entity = find_entity(search_name, expected_name, result.notes)
    if entity is None:
        result.status = "INELIGIBLE: entity not found or ambiguous"
        return result
    result.entity_name, result.lei = entity["name"], entity["identifier"]
    check_legal_entity(result.lei, result.notes)

    filings = latest_annual_period_filings(result.lei, result.notes)
    if not filings:
        result.status = "INELIGIBLE: no annual filing found"
        return result
    result.fiscal_year_end = str(filings[0].last_end_date)
    result.variants = [inspect_variant(f, result.notes) for f in filings]

    age_days = (date.today() - filings[0].last_end_date).days
    if age_days > MAX_AGE_DAYS:
        result.status = (
            f"INELIGIBLE: newest annual filing is FY {result.fiscal_year_end} "
            f"({age_days // 30} months old); latest year missing, not using it"
        )
        return result
    english = [v for v in result.variants if v.language == "en" and v.xhtml_ok]
    if not english:
        result.status = f"INELIGIBLE: no English variant for FY {result.fiscal_year_end}"
        return result
    result.selected = max(english, key=lambda v: v.filing.added_time)
    if not result.selected.json_ok:
        result.status = "INELIGIBLE: English variant has no xBRL-JSON"
        return result
    result.reporting_standard = detect_reporting_standard(result.selected.filing.json_url)
    result.status = "ELIGIBLE"
    return result


def yes_no(flag: bool) -> str:
    return "yes" if flag else "no"


@dataclass
class CompanyInput:
    expected_name: str | None = None
    group: str | None = None
    subgroup: str | None = None


def parse_company(value) -> CompanyInput:
    """Old format: the value is the legal name (or empty). New format: a mapping."""
    if isinstance(value, dict):
        return CompanyInput(
            expected_name=str(value["legal_name"]) if value.get("legal_name") else None,
            group=value.get("group"),
            subgroup=value.get("subgroup"),
        )
    return CompanyInput(expected_name=str(value) if value else None)


def read_companies() -> tuple[dict[str, CompanyInput], str | None]:
    """Company list from the command line or a YAML file, plus the --pin path."""
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("companies", nargs="*", help='search name, or "search name=exact legal name"')
    parser.add_argument("--file", help="YAML file with the companies (see top of this file)")
    parser.add_argument("--pin", help="write the eligible filings to this YAML file")
    args = parser.parse_args()
    companies: dict[str, CompanyInput] = {}
    if args.file:
        with open(args.file, encoding="utf-8") as handle:
            companies.update({str(k): parse_company(v) for k, v in yaml.safe_load(handle).items()})
    for item in args.companies:
        name, _, expected = item.partition("=")
        companies[name.strip()] = CompanyInput(expected_name=expected.strip() or None)
    if not companies:
        parser.error("give at least one company, or --file")
    return companies, args.pin


def write_pinned_file(results: list[Result], path: str) -> None:
    """Write the eligible companies with the exact filing URLs that were checked."""
    pinned = []
    for r in results:
        if r.status != "ELIGIBLE":
            continue
        filing = r.selected.filing
        pinned.append({
            "company": r.search_name,
            "legal_name": r.entity_name,
            "lei": r.lei,
            "group": r.group,
            "subgroup": r.subgroup,
            "period_end": r.fiscal_year_end,
            "language": r.selected.language,
            "standard": r.reporting_standard,
            "xhtml_url": filing.xhtml_url,
            "json_url": filing.json_url,
        })
    with open(path, "w", encoding="utf-8") as handle:
        yaml.safe_dump(pinned, handle, sort_keys=False, allow_unicode=True)


def main() -> None:
    companies, pin_path = read_companies()
    install_user_agent()
    results = []
    for search_name, company in companies.items():
        try:
            result = check_company(search_name, company.expected_name)
        except Exception as error:  # keep going: every company must be checked
            result = Result(search_name, status=f"CHECK FAILED: {error!r}")
        result.group, result.subgroup = company.group, company.subgroup
        results.append(result)

    columns = ["Group", "Entity", "LEI", "FY end", "Standard", "Language variants (detected)", "Selected", "xHTML", "xBRL-JSON", "Source filing URL", "Eligibility"]
    print("| " + " | ".join(columns) + " |")
    print("|" + "---|" * len(columns))
    for r in results:
        shown = r.selected or (r.variants[0] if r.variants else None)
        variants = ", ".join(sorted(v.language for v in r.variants)) or "-"
        selected = r.selected.language if r.selected else "none"
        xhtml = yes_no(shown.xhtml_ok) if shown else "-"
        xjson = yes_no(shown.json_ok) if shown else "-"
        url = shown.filing.xhtml_url if shown else "-"
        cells = [f"{r.group or '-'}/{r.subgroup or '-'}", r.entity_name, r.lei, r.fiscal_year_end, r.reporting_standard, variants, selected, xhtml, xjson, url, r.status]
        print("| " + " | ".join(cells) + " |")

    if pin_path:
        write_pinned_file(results, pin_path)
        print(f"\nWrote eligible filings to {pin_path}")

    print("\nNotes:")
    for r in results:
        for note in r.notes:
            print(f"- {r.search_name}: {note}")


if __name__ == "__main__":
    sys.exit(main())
