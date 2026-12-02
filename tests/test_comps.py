import csv
import json
import shutil
import subprocess
from pathlib import Path

import pytest
from openpyxl import load_workbook

from comps_agent.comps import build_comps, recalculate

FIXTURES = Path(__file__).parent / "fixtures" / "comps"
FIRST, LAST = 4, 6  # data rows of the three demo companies on the Comps sheet


def build(tmp_path, market_path=FIXTURES / "market.csv"):
    output = tmp_path / "comps.xlsx"
    build_comps(FIXTURES / "pinned_filings.yaml", FIXTURES / "verified", market_path, output)
    return output


def column(sheet, col):
    return [sheet[f"{col}{row}"].value for row in range(FIRST, LAST + 1)]


def test_comps_cells_are_formulas(tmp_path):
    workbook = load_workbook(build(tmp_path))
    comps = workbook["Comps"]
    for col in "DEFGHIJKLMNOPQR":
        assert all(str(value).startswith("=") for value in column(comps, col)), col
    scaled = [row[6].value for row in workbook["Inputs"].iter_rows(min_row=2) if row[3].value]
    assert scaled and all(value.startswith("=") for value in scaled)
    assert comps[f"O{LAST + 2}"].value == f"=MEDIAN(O{FIRST}:O{LAST})"


def test_rows_sorted_by_subgroup_without_eval_companies(tmp_path):
    comps = load_workbook(build(tmp_path))["Comps"]
    assert column(comps, "A") == ["Beta", "Alpha", "Gamma"]
    assert column(comps, "B") == ["equipment", "fabless", "fabless"]
    labels = [comps[f"A{row}"].value for row in range(LAST + 2, LAST + 6)]
    assert labels == ["median (all)", "mean (all)", "median (fabless)", "mean (fabless)"]


def test_failed_component_is_kept_excluded_and_flagged(tmp_path):
    workbook = load_workbook(build(tmp_path))
    inputs = workbook["Inputs"].iter_rows(min_row=2, values_only=True)
    statuses = [(r[0], r[2], r[7]) for r in inputs]
    assert ("Beta", "debt", "number_not_in_quote") in statuses
    assert ("Gamma", "depreciation_amortisation", "missing") in statuses
    comps = workbook["Comps"]
    assert 'Inputs!$H:$H,"ok"' in comps[f"I{FIRST}"].value  # Beta's debt sums ok lines only
    assert '"<>ok"' in comps[f"R{FIRST}"].value  # Beta's check counts lines that are not ok


def test_missing_price_names_the_company(tmp_path):
    market = tmp_path / "market.csv"
    market.write_text((FIXTURES / "market.csv").read_text().replace("Gamma,5,", "Gamma,,"))
    with pytest.raises(ValueError, match="Gamma"):
        build(tmp_path, market)


def expected_multiples(key, price, fx):
    """Independent of comps.py: sum ok components, then EV over sales, EBITDA and EBIT."""
    factors = {"units": 1, "thousands": 1_000, "millions": 1_000_000}
    verified = json.loads((FIXTURES / "verified" / f"{key}.json").read_text())
    totals = {}
    for metric, components in verified.items():
        ok = [c["value"] * factors[c["scale"]] for c in components if c["status"] == "ok"]
        totals[metric] = sum(ok) if ok else None
    ebit, da = totals["ebit"], totals["depreciation_amortisation"]
    ebitda = None if None in (ebit, da) else ebit + da
    ev = price * fx * totals["shares"] + totals["debt"] - totals["cash"]
    return [ev / d if d is not None and d > 0 else "n/a" for d in (totals["revenue"], ebitda, ebit)]


@pytest.mark.skipif(shutil.which("soffice") is None, reason="LibreOffice (soffice) not installed")
def test_libreoffice_recalculation_matches_python(tmp_path):
    source = build(tmp_path)
    out_dir = tmp_path / "recalculated"
    subprocess.run(
        ["soffice", "--headless", "--convert-to", "xlsx", "--outdir", str(out_dir), str(source)],
        check=True, capture_output=True, timeout=120,
    )
    comps = load_workbook(out_dir / "comps.xlsx", data_only=True)["Comps"]
    market_lines = (FIXTURES / "market.csv").read_text().splitlines()
    market = {r["company"]: r for r in csv.DictReader(market_lines)}
    for row in range(FIRST, LAST + 1):
        name = comps[f"A{row}"].value
        price, fx = float(market[name]["price"]), float(market[name]["fx_to_reporting"])
        actual = [comps[f"{col}{row}"].value for col in "OPQ"]
        assert actual == pytest.approx(expected_multiples(name.lower(), price, fx)), name
    assert column(comps, "R") == [1, 0, 2]  # Beta: failed debt line; Gamma: D&A row + metric


@pytest.mark.skipif(shutil.which("soffice") is None, reason="LibreOffice (soffice) not installed")
def test_recalculate_stores_results_and_keeps_formulas(tmp_path):
    output = build(tmp_path)
    recalculate(output)
    median = f"O{LAST + 2}"
    assert load_workbook(output)["Comps"][median].value == f"=MEDIAN(O{FIRST}:O{LAST})"
    assert isinstance(load_workbook(output, data_only=True)["Comps"][median].value, float)


def test_recalculate_without_soffice_stops(tmp_path, monkeypatch):
    monkeypatch.setattr(shutil, "which", lambda name: None)
    with pytest.raises(RuntimeError, match="soffice"):
        recalculate(tmp_path / "comps.xlsx")
