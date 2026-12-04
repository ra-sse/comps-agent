"""Compare verified extractions with the companies' own iXBRL tags and write eval/report.md."""

import json
from datetime import date, timedelta
from pathlib import Path

import yaml

from comps_agent.extract import PROMPT_VERSION
from comps_agent.fetch import company_key

TOLERANCE = 0.005  # +-0.5% of the reference
UNIT_FACTORS = (1_000, 1_000_000)
BASE_DIMENSIONS = {"concept", "entity", "period", "unit"}
METRICS = ["revenue", "ebit", "depreciation_amortisation", "cash", "debt", "shares"]
REPORT_GROUPS = ("demo", "eval")  # holdout companies stay out of eval/report.md


def load_tagged(path: Path, period_end: str) -> dict[str, float]:
    """Standard ifrs-full facts without extra dimensions for the fiscal year or its end."""
    end = f"{date.fromisoformat(period_end) + timedelta(days=1)}T00:00:00"  # ends are exclusive
    tagged = {}
    for fact in json.loads(path.read_text())["facts"].values():
        dims = fact["dimensions"]
        if set(dims) != BASE_DIMENSIONS or not dims["concept"].startswith("ifrs-full:"):
            continue
        start, _, stop = dims["period"].rpartition("/")
        is_year = start and stop == end and (date.fromisoformat(end[:10])
                                             - date.fromisoformat(start[:10])).days >= 360
        if is_year or dims["period"] == end:
            tagged[dims["concept"]] = float(fact["value"])
    return tagged


def report_filings(pinned: list[dict]) -> list[dict]:
    """The pinned filings whose results go into eval/report.md."""
    return [e for e in pinned if e["group"] in REPORT_GROUPS]


def reference(rule: dict, tagged: dict[str, float]) -> dict | None:
    """Reference value, concept(s) used and quality ('full' or 'partial'); None if not tagged."""
    if "any_of" in rule:
        concept = next((c for c in rule["any_of"] if c in tagged), None)
        if concept is None:
            return None
        return {"value": abs(tagged[concept]), "concept": concept, "quality": "full"}
    groups = rule["sum_of"].items()
    found = {group: [c for c in concepts if c in tagged] for group, concepts in groups}
    used = [c for concepts in found.values() for c in concepts]
    if not used:
        return None
    return {
        "value": abs(sum(tagged[c] for c in used)),
        "concept": " + ".join(used),
        "quality": "full" if all(found.values()) else "partial",
    }


def extracted_total(components: list[dict]) -> float | None:
    """Sum of the scaled values of the ok components; None if no component is ok."""
    ok = [c["scaled_value"] for c in components if c["status"] == "ok"]
    return abs(sum(ok)) if ok else None


def judge(extracted: float | None, ref: float) -> str:
    """'correct' within tolerance, 'unit_error' if off by 1,000 or 1,000,000, else 'wrong'."""
    if extracted is None:
        return "wrong"
    if abs(extracted - ref) <= TOLERANCE * ref:
        return "correct"
    for factor in UNIT_FACTORS:
        if any(abs(extracted - r) <= TOLERANCE * r for r in (ref * factor, ref / factor)):
            return "unit_error"
    return "wrong"


def evaluate_company(key: str, period_end: str, raw_dir: Path, verified_dir: Path,
                     tag_map: dict) -> list[dict]:
    """One row per metric with the extracted value, the reference and the result."""
    tagged = load_tagged(next((raw_dir / key).glob("*.json")), period_end)
    verified = json.loads((verified_dir / f"{key}.json").read_text())
    rows = []
    for metric in METRICS:
        components = [c for c in verified[metric] if c["status"] != "missing"]
        ref = reference(tag_map[metric], tagged)
        extracted = extracted_total(components)
        rows.append({
            "company": key, "metric": metric, "extracted": extracted,
            "components": len(components), "ok": sum(c["status"] == "ok" for c in components),
            "reference": ref,
            "result": judge(extracted, ref["value"]) if ref else "no_reference",
        })
    return rows


def headline(rows: list[dict]) -> list[dict]:
    """Rows that count for accuracy: a reference exists and it is not a partial debt sum."""
    return [r for r in rows if r["reference"] and r["reference"]["quality"] == "full"]


def manual_cases(entries: list[dict], rows: list[dict]) -> list[dict]:
    """Each manual entry with the extracted value; 'not determinable' if its value is null."""
    extracted = {(r["company"], r["metric"]): r["extracted"] for r in rows}
    cases = []
    for e in entries:
        value = extracted[(e["company"], e["metric"])]
        result = "not determinable" if e["value"] is None else judge(value, abs(e["value"]))
        cases.append({**e, "extracted": value, "result": result})
    return cases


def stats(rows: list[dict]) -> list[str]:
    """Accuracy, unit errors, citation validity and coverage for a group of rows."""
    scored = headline(rows)
    return [
        share(sum(r["result"] == "correct" for r in scored), len(scored)),
        str(sum(r["result"] == "unit_error" for r in scored)),
        share(sum(r["ok"] for r in rows), sum(r["components"] for r in rows)),
        share(sum(r["components"] > 0 for r in rows), len(rows)),
    ]


def share(part: int, whole: int) -> str:
    return f"{part}/{whole} ({part / whole:.0%})" if whole else "n/a"


def number(value: float | None) -> str:
    return "–" if value is None else f"{value:,.0f}"


def table(header: list[str], body: list[list[str]]) -> list[str]:
    """Markdown table lines."""
    rows = [header, ["---"] * len(header), *body]
    return ["| " + " | ".join(row) + " |" for row in rows] + [""]


def case(r: dict) -> list[str]:
    """Company, metric, extracted, reference, concept and result of one row."""
    ref = r["reference"] or {"value": None, "concept": "–"}
    return [r["company"], r["metric"], number(r["extracted"]), number(ref["value"]),
            ref["concept"], r["result"]]


def partial_case(r: dict) -> list[str]:
    """Like case(), but 'differs' instead of 'wrong': a partial reference cannot prove an error."""
    *cells, result = case(r)
    return [*cells, "differs" if result == "wrong" else result]


def render(rows: list[dict], manual: list[dict], provider: str, model: str, today: str) -> str:
    stat_header = ["accuracy", "unit errors", "citation validity", "coverage"]
    case_header = ["company", "metric", "extracted", "reference", "concept", "result"]
    companies = sorted({r["company"] for r in rows})
    judged = [m for m in manual if m["result"] != "not determinable"]
    manual_accuracy = share(sum(m["result"] == "correct" for m in judged), len(judged))
    undetermined = len(manual) - len(judged)
    lines = [
        "# Extraction evaluation", "",
        f"- date: {today}", f"- provider: {provider}", f"- model: {model}",
        f"- prompt version: {PROMPT_VERSION}", "",
        "Accuracy counts only cases with a full reference (tolerance ±0.5%). Unit errors are "
        "values off by a factor of 1,000 or 1,000,000. Citation validity is the share of "
        "extracted components that passed verification. Coverage is the share of metrics with "
        "a non-empty extraction.", "",
        f"**Headline accuracy: {stats(rows)[0]}**", "",
        "## Per metric", "",
        *table(["metric", *stat_header], [[m, *stats([r for r in rows if r["metric"] == m])]
                                           for m in METRICS]),
        "## Per company", "",
        *table(["company", *stat_header], [[c, *stats([r for r in rows if r["company"] == c])]
                                            for c in companies]),
        "## Debt with a partial reference (not in the headline)", "",
        "Borrowings or lease liabilities are not tagged, so the reference may be incomplete.",
        "Here the tag reference covers borrowings only (leases are not tagged), so differences "
        "are expected; the manual reference below checks the full definition.", "",
        *table(case_header, [partial_case(r) for r in rows
                             if r["reference"] and r["reference"]["quality"] == "partial"]),
        "## Wrong cases", "",
        *table(case_header, [case(r) for r in headline(rows) if r["result"] != "correct"]),
        "## No reference (not counted)", "",
        *table(["company", "metric", "extracted", "reason"],
               [[r["company"], r["metric"], number(r["extracted"]),
                 "no accepted ifrs-full concept tagged"] for r in rows if not r["reference"]]),
        "## All cases", "",
        *table(case_header, [case(r) for r in rows]),
        "## Manual reference (not in the headline)", "",
        "Values read by hand from the reports (eval/manual_reference.yaml), compared as "
        "absolute values with ±0.5% tolerance.", "",
        f"**Manual reference accuracy: {manual_accuracy}** ({undetermined} not determinable)",
        "",
        *table(["company", "metric", "extracted", "manual", "result", "source"],
               [[m["company"], m["metric"], number(m["extracted"]), number(m["value"]),
                 m["result"], m["source"]] for m in manual]),
    ]
    return "\n".join(lines)


def main() -> None:
    pinned = yaml.safe_load(Path("config/pinned_filings.yaml").read_text())
    tag_map = yaml.safe_load(Path("eval/tag_map.yaml").read_text())
    llm = yaml.safe_load(Path("config/llm.yaml").read_text())
    rows = [
        row
        for entry in report_filings(pinned)
        for row in evaluate_company(company_key(entry["company"]), entry["period_end"],
                                    Path("data/raw"), Path("data/verified"), tag_map)
    ]
    manual = manual_cases(yaml.safe_load(Path("eval/manual_reference.yaml").read_text()), rows)
    report = render(rows, manual, llm["provider"], llm["model"], date.today().isoformat())
    Path("eval/report.md").write_text(report)
    print(report)


if __name__ == "__main__":
    main()
