"""Build output/comps.xlsx: sourced inputs, market prices and a comps sheet made of formulas."""

import csv
import json
import shutil
import subprocess
import tempfile
from itertools import groupby
from pathlib import Path

import yaml
from openpyxl import Workbook

from comps_agent.fetch import company_key
from comps_agent.verify import SCALE_FACTORS

METRICS = ["revenue", "ebit", "depreciation_amortisation", "cash", "debt", "shares"]
INPUT_HEADERS = [
    "company", "subgroup", "metric", "value", "scale", "factor",
    "scaled_value", "status", "section_id", "quote",
]
MARKET_HEADERS = ["company", "price", "currency", "fx_to_reporting", "date", "source"]
COMPS_HEADERS = [
    "company", "subgroup", "reporting currency", "revenue", "EBIT", "D&A", "EBITDA",
    "cash", "debt", "net debt", "shares", "price", "market cap", "EV",
    "EV/Sales", "EV/EBITDA", "EV/EBIT", "check",
]
UNITS_CELL = "$B$1"  # money columns are divided by this cell: 1,000,000 shows millions
FIRST_ROW = 4  # row 1 holds the units cell, row 3 the headers
FORMATS = {**dict.fromkeys("DEFGHIJMN", "#,##0"), **dict.fromkeys("OPQ", '0.0"x"')}


def ok_criteria(metric: str, row: int) -> str:
    """SUMIFS/COUNTIFS criteria: this row's company, this metric, status ok."""
    return f'Inputs!$A:$A,$A{row},Inputs!$C:$C,"{metric}",Inputs!$H:$H,"ok"'


def metric_formula(metric: str, row: int, divisor: str) -> str:
    """Sum of the ok components, or #N/A when there is none (never a default of zero)."""
    ok = ok_criteria(metric, row)
    return f"=IF(COUNTIFS({ok}),SUMIFS(Inputs!$G:$G,{ok}){divisor},NA())"


def multiple_formula(numerator: str, denominator: str, row: int) -> str:
    """'n/a' when an input is missing (error) or the denominator is zero or negative."""
    n, d = f"{numerator}{row}", f"{denominator}{row}"
    return f'=IFERROR(IF({d}>0,{n}/{d},"n/a"),"n/a")'


def check_formula(row: int) -> str:
    """Components that are not ok, plus metrics that have no ok component."""
    not_ok = f'COUNTIFS(Inputs!$A:$A,$A{row},Inputs!$H:$H,"<>ok")'
    no_ok = "+".join(f"(COUNTIFS({ok_criteria(m, row)})=0)" for m in METRICS)
    return f"={not_ok}+{no_ok}"


def reporting_currency(name: str, verified: dict) -> str:
    """The one currency of a company's components; mixed currencies cannot be summed."""
    currencies = {c["currency"] for cs in verified.values() for c in cs if c.get("currency")}
    if len(currencies) != 1:
        raise ValueError(f"{name}: expected one reporting currency, found {sorted(currencies)}")
    return currencies.pop()


def market_cell(header: str, text: str) -> str | float | None:
    """Price and fx as numbers so formulas can use them, other fields as text, empty as blank."""
    if not text:
        return None
    return float(text) if header in ("price", "fx_to_reporting") else text


def build_comps(
    config_path: Path = Path("config/pinned_filings.yaml"),
    verified_dir: Path = Path("data/verified"),
    market_path: Path = Path("data/market.csv"),
    output_path: Path = Path("output/comps.xlsx"),
) -> None:
    """Write the Inputs, Market and Comps sheets for the demo companies, sorted by subgroup."""
    entries = [e for e in yaml.safe_load(config_path.read_text()) if e["group"] == "demo"]
    companies = sorted(entries, key=lambda e: e["subgroup"])
    market_rows = list(csv.DictReader(market_path.read_text().splitlines()))
    market_row = {r["company"]: i for i, r in enumerate(market_rows, start=2)}  # row on Market
    by_company = {r["company"]: r for r in market_rows}
    for e in companies:
        market = by_company.get(e["company"], {})
        if not market.get("price") or not market.get("fx_to_reporting"):
            raise ValueError(f"{e['company']}: no price or fx_to_reporting in {market_path}")

    workbook = Workbook()
    inputs = workbook.active
    inputs.title = "Inputs"
    inputs.append(INPUT_HEADERS)
    market_sheet = workbook.create_sheet("Market")
    market_sheet.append(MARKET_HEADERS)
    for r in market_rows:
        market_sheet.append([market_cell(h, r[h]) for h in MARKET_HEADERS])
    comps = workbook.create_sheet("Comps")
    comps["A1"], comps["B1"] = "money in units of", 1_000_000
    for col, header in enumerate(COMPS_HEADERS, start=1):
        comps.cell(FIRST_ROW - 1, col, header)

    for row, e in enumerate(companies, start=FIRST_ROW):
        name, m = e["company"], market_row[e["company"]]
        verified = json.loads((verified_dir / f"{company_key(name)}.json").read_text())
        for metric, components in verified.items():
            for c in components:
                r = inputs.max_row + 1
                inputs.append([
                    name, e["subgroup"], metric, c.get("value"), c.get("scale"),
                    SCALE_FACTORS.get(c.get("scale")), f"=D{r}*F{r}" if "value" in c else None,
                    c["status"], c.get("section_id"), c.get("quote"),
                ])
        money = {metric: metric_formula(metric, row, f"/{UNITS_CELL}") for metric in METRICS}
        values = [
            name, e["subgroup"], reporting_currency(name, verified),
            money["revenue"], money["ebit"], money["depreciation_amortisation"],
            f"=E{row}+F{row}",
            money["cash"], money["debt"],
            f"=I{row}-H{row}",
            metric_formula("shares", row, ""),
            f"=Market!B{m}",
            f"=L{row}*Market!D{m}*K{row}/{UNITS_CELL}",
            f"=M{row}+J{row}",
            multiple_formula("N", "D", row),
            multiple_formula("N", "G", row),
            multiple_formula("N", "E", row),
            check_formula(row),
        ]
        for col, value in enumerate(values, start=1):
            comps.cell(row, col, value)

    last = FIRST_ROW + len(companies) - 1
    ranges = [("all", FIRST_ROW, last)]
    numbered = enumerate(companies, start=FIRST_ROW)
    for subgroup, pairs in groupby(numbered, lambda pair: pair[1]["subgroup"]):
        rows = [row for row, _ in pairs]
        if len(rows) >= 2:
            ranges.append((subgroup, rows[0], rows[-1]))
    row = last + 2
    for label, first, end in ranges:
        for stat, function in (("median", "MEDIAN"), ("mean", "AVERAGE")):
            comps.cell(row, 1, f"{stat} ({label})")
            for col in "OPQ":
                comps[f"{col}{row}"] = f"={function}({col}{first}:{col}{end})"
            row += 1

    for col, number_format in FORMATS.items():
        for r in range(FIRST_ROW, row):
            comps[f"{col}{r}"].number_format = number_format
    output_path.parent.mkdir(parents=True, exist_ok=True)
    workbook.save(output_path)


def recalculate(path: Path) -> None:
    """Let LibreOffice compute every formula, so the results are stored next to the formulas."""
    soffice = shutil.which("soffice")
    if soffice is None:
        raise RuntimeError("LibreOffice (soffice) not found; it is needed to store formula results")
    with tempfile.TemporaryDirectory() as out_dir:
        command = [soffice, "--headless", "--convert-to", "xlsx", "--outdir", out_dir, str(path)]
        subprocess.run(command, check=True, capture_output=True, timeout=120)
        shutil.move(Path(out_dir) / path.name, path)
