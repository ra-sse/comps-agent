"""Score the hold-out companies with the same rules as run_eval and write eval/holdout_report.md.

The report is only written to the file, never printed.
"""

from datetime import date
from pathlib import Path

import yaml

from comps_agent.extract import PROMPT_VERSION
from comps_agent.fetch import company_key
from eval.run_eval import (
    METRICS,
    case,
    evaluate_company,
    headline,
    manual_cases,
    number,
    partial_case,
    share,
    stats,
    table,
)

REPORT_PATH = Path("eval/holdout_report.md")


def holdout_filings(pinned: list[dict]) -> list[dict]:
    """The pinned filings of the hold-out companies."""
    return [e for e in pinned if e["group"] == "holdout"]


def holdout_manual_cases(entries: list[dict], rows: list[dict]) -> list[dict]:
    """Like manual_cases(), but a null value means the case has not been filled in yet."""
    cases = manual_cases(entries, rows)
    return [{**c, "result": "not filled"} if c["value"] is None else c for c in cases]


def render(rows: list[dict], manual: list[dict], provider: str, model: str, today: str) -> str:
    stat_header = ["accuracy", "unit errors", "citation validity", "coverage"]
    case_header = ["company", "metric", "extracted", "reference", "concept", "result"]
    companies = sorted({r["company"] for r in rows})
    filled = [m for m in manual if m["result"] != "not filled"]
    manual_accuracy = share(sum(m["result"] == "correct" for m in filled), len(filled))
    unit_errors = stats(rows)[1]
    lines = [
        "# Hold-out evaluation", "",
        f"- date: {today}", f"- provider: {provider}", f"- model: {model}",
        f"- prompt version: {PROMPT_VERSION}", "",
        "Companies in the hold-out group only. Scoring is the same as in the main report: "
        "accuracy counts only cases with a full tag reference (tolerance ±0.5%). Unit errors "
        "are values off by a factor of 1,000 or 1,000,000. Citation validity is the share of "
        "extracted components that passed verification. Coverage is the share of metrics with "
        "a non-empty extraction.", "",
        f"**Hold-out accuracy: {stats(rows)[0]}**", "",
        f"Unit errors: {unit_errors}. Citation validity: {stats(rows)[2]}. "
        f"Coverage: {stats(rows)[3]}.", "",
        "## Per metric", "",
        *table(["metric", *stat_header], [[m, *stats([r for r in rows if r["metric"] == m])]
                                           for m in METRICS]),
        "## Per company", "",
        *table(["company", *stat_header], [[c, *stats([r for r in rows if r["company"] == c])]
                                            for c in companies]),
        "## Debt with a partial reference (not counted)", "",
        "Borrowings or lease liabilities are not tagged, so the reference may be incomplete.", "",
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
        "## Manual reference (not in the hold-out accuracy)", "",
        "Values read by hand from the reports (eval/holdout_manual_reference.yaml), compared as "
        "absolute values with ±0.5% tolerance.", "",
        f"**Manual reference accuracy: {manual_accuracy}** "
        f"({len(manual) - len(filled)} not filled)", "",
        *table(["company", "metric", "extracted", "manual", "result", "source"],
               [[m["company"], m["metric"], number(m["extracted"]), number(m["value"]),
                 m["result"], m["source"] or "–"] for m in manual]),
    ]
    return "\n".join(lines)


def score(pinned: list[dict], tag_map: dict, raw_dir: Path, verified_dir: Path) -> list[dict]:
    """One row per metric for every hold-out company."""
    return [
        row
        for entry in holdout_filings(pinned)
        for row in evaluate_company(company_key(entry["company"]), entry["period_end"],
                                    raw_dir, verified_dir, tag_map)
    ]


def main() -> None:
    pinned = yaml.safe_load(Path("config/pinned_filings.yaml").read_text())
    tag_map = yaml.safe_load(Path("eval/tag_map.yaml").read_text())
    llm = yaml.safe_load(Path("config/llm.yaml").read_text())
    rows = score(pinned, tag_map, Path("data/raw"), Path("data/verified"))
    entries = yaml.safe_load(Path("eval/holdout_manual_reference.yaml").read_text())
    manual = holdout_manual_cases(entries, rows)
    report = render(rows, manual, llm["provider"], llm["model"], date.today().isoformat())
    REPORT_PATH.write_text(report)
    print(f"wrote {REPORT_PATH}")


if __name__ == "__main__":
    main()
