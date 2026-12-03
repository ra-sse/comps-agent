from openpyxl import Workbook

from comps_agent.comps import COMPS_HEADERS, INPUT_HEADERS
from comps_agent.memo import write_memo

INPUTS = [  # company, metric, status, section_id
    ("Alpha", "revenue", "ok", "s0001"),
    ("Beta", "revenue", "ok", "s0005"),
    ("Beta", "debt", "ok", "s0006"),
    ("Beta", "debt", "number_not_in_quote", "s0007"),
]
COMPANIES = [  # stored values, as LibreOffice leaves them after recalculation
    {"company": "Beta", "subgroup": "equipment", "reporting currency": "NOK", "EV": 950.0,
     "EV/Sales": 3.16, "EV/EBITDA": 12.04, "EV/EBIT": "n/a", "check": 1},
    {"company": "Alpha", "subgroup": "fabless", "reporting currency": "EUR", "EV": 1234.56,
     "EV/Sales": 2.0, "EV/EBITDA": 8.26, "EV/EBIT": 10.0, "check": 0},
]
PRICE_NOTE = (
    "Share prices are fetched with the prices command from external sources listed in "
    "data/market.csv; they and the exchange rates are not verified against the annual reports, "
    "except that the share prices of ASM International and BE Semi are cross-checked against them."
)
STATS = [{"company": "median (all)", "EV/Sales": 2.58, "EV/EBITDA": 10.145, "EV/EBIT": 10.0}]


def memo_for(tmp_path, inputs=INPUTS, companies=COMPANIES):
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Inputs"
    sheet.append(INPUT_HEADERS)
    for company, metric, status, section_id in inputs:
        line = {"company": company, "metric": metric, "status": status, "section_id": section_id}
        sheet.append([line.get(h) for h in INPUT_HEADERS])
    comps = workbook.create_sheet("Comps")
    comps.append(["money in units of", 1_000_000])
    comps.append([])
    comps.append(COMPS_HEADERS)
    for row in [*companies, {}, *STATS]:
        comps.append([row.get(h) for h in COMPS_HEADERS])
    workbook.save(tmp_path / "comps.xlsx")
    market = tmp_path / "market.csv"
    market.write_text(
        "company,price,currency,fx_to_reporting,date,source\n"
        "Alpha,10,EUR,1,2026-11-30,test\nBeta,50,NOK,0.1,2026-11-27,test\n"
    )
    write_memo(tmp_path / "comps.xlsx", market, tmp_path / "memo.md")
    return (tmp_path / "memo.md").read_text()


def test_memo_shows_workbook_values_sources_and_checks(tmp_path):
    memo = memo_for(tmp_path)
    assert memo.startswith((
        "# Comparable-company valuation, share prices as of 2026-11-27, 2026-11-30\n"
    ))
    assert "Money is in millions" in memo
    assert "| Beta | equipment | NOK 950.0 | 3.2x | 12.0x | n/a |" in memo
    assert "| Alpha | fabless | EUR 1,234.6 | 2.0x | 8.3x | 10.0x |" in memo
    assert "| median (all) |  |  | 2.6x | 10.1x | 10.0x |" in memo
    assert "- Beta: revenue s0005; debt s0006, s0007" in memo
    assert "- Beta (check 1): debt number_not_in_quote" in memo
    assert "passed quote verification" not in memo
    assert f"debt number_not_in_quote\n\n{PRICE_NOTE}\n" in memo
    assert len(memo.splitlines()) <= 45


def test_memo_without_flags_says_all_verified(tmp_path):
    inputs = [line for line in INPUTS if line[2] == "ok"]
    companies = [{**row, "check": 0} for row in COMPANIES]
    memo = memo_for(tmp_path, inputs, companies)
    assert (
        "## Checks\nAll extracted inputs passed quote verification: each number appears in the "
        f"quoted report text.\n\n{PRICE_NOTE}\n"
    ) in memo
