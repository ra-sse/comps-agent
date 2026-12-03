"""Write output/memo.md from the stored results of output/comps.xlsx: no LLM, no typed numbers."""

import csv
from pathlib import Path

from openpyxl import load_workbook

from comps_agent.comps import FIRST_ROW
from comps_agent.verify import SCALE_FACTORS

MULTIPLES = ["EV/Sales", "EV/EBITDA", "EV/EBIT"]
UNIT_NAMES = {factor: name for name, factor in SCALE_FACTORS.items()}
PRICE_NOTE = (
    "Share prices are fetched with the prices command from external sources listed in "
    "data/market.csv; they and the exchange rates are not verified against the annual reports, "
    "except that the share prices of ASM International and BE Semi are cross-checked against them."
)
LIMITATIONS = [
    "The valuation date applies only to the share prices (market data date in the title); "
    "all other figures are from the annual report at the financial year end.",
    "Net debt is debt including lease liabilities minus cash and cash equivalents only; "
    "short-term investments and deposits are not counted.",
    "A subgroup with one company has no median.",
    "EV/EBIT is high where EBIT is depressed, so read it together with EV/EBITDA and EV/Sales.",
    "Multiples use reported figures of the last financial year, not forecasts.",
]


def shown(value, suffix: str = "") -> str:
    """A stored number rounded to one decimal; text such as 'n/a' or '#N/A' as it is."""
    if isinstance(value, int | float):
        return f"{value:,.1f}{suffix}"
    return "" if value is None else str(value)


def sheet_rows(sheet, header_row: int) -> list[dict]:
    """Rows below the header row as dicts keyed by header, skipping empty rows."""
    rows = sheet.iter_rows(min_row=header_row, values_only=True)
    headers = next(rows)
    return [dict(zip(headers, row, strict=False)) for row in rows if row[0] is not None]


def table_row(row: dict) -> str:
    """A company or median/mean row: EV with its currency, multiples as in the workbook."""
    ev = f"{row['reporting currency']} {shown(row['EV'])}" if row["EV"] is not None else ""
    cells = [row["company"], row["subgroup"] or "", ev] + [shown(row[m], "x") for m in MULTIPLES]
    return "| " + " | ".join(cells) + " |"


def section_ids(name: str, inputs: list[dict]) -> str:
    """'metric s0001, s0002; ...': every distinct section id each metric was taken from."""
    ids: dict[str, list[str]] = {}
    for line in inputs:
        if line["company"] == name:
            ids.setdefault(line["metric"], []).append(line["section_id"] or "no section")
    return "; ".join(f"{metric} {', '.join(dict.fromkeys(i))}" for metric, i in ids.items())


def write_memo(
    comps_path: Path = Path("output/comps.xlsx"),
    market_path: Path = Path("data/market.csv"),
    output_path: Path = Path("output/memo.md"),
) -> None:
    """One-page memo: comps table, sources, checks and limitations, all read from files."""
    workbook = load_workbook(comps_path, data_only=True)
    comps = workbook["Comps"]
    rows = sheet_rows(comps, FIRST_ROW - 1)
    companies = [r for r in rows if r["subgroup"]]  # median/mean rows have no subgroup
    if any(r["EV"] is None for r in companies):
        raise ValueError(f"{comps_path} has no stored formula results; run the comps command")
    inputs = sheet_rows(workbook["Inputs"], 1)
    market = {r["company"]: r for r in csv.DictReader(market_path.read_text().splitlines())}
    dates = ", ".join(sorted({market[r["company"]]["date"] for r in companies}))

    lines = [
        f"# Comparable-company valuation, share prices as of {dates}",
        "",
        f"Money is in {UNIT_NAMES[comps['B1'].value]} of each company's reporting currency.",
        "",
        "| company | subgroup | EV | " + " | ".join(MULTIPLES) + " |",
        "|---|---|---:|---:|---:|---:|",
        *(table_row(r) for r in rows),
        "",
        "## Sources (section ids of the annual report)",
        *(f"- {r['company']}: {section_ids(r['company'], inputs)}" for r in companies),
        "",
        "## Checks",
    ]
    flagged = [r for r in companies if r["check"]]
    for r in flagged:
        issues = [f"{i['metric']} {i['status']}" for i in inputs
                  if i["company"] == r["company"] and i["status"] != "ok"]
        lines.append(f"- {r['company']} (check {r['check']}): {', '.join(issues)}")
    if not flagged:
        lines.append(
            "All extracted inputs passed quote verification: each number appears in the quoted "
            "report text."
        )
    lines += ["", PRICE_NOTE]
    lines += ["", "## Limitations", *(f"- {text}" for text in LIMITATIONS)]
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text("\n".join(lines) + "\n")
