import json
import shutil
from pathlib import Path

from eval.run_holdout import holdout_manual_cases, render, score

FIXTURE = Path(__file__).parent / "fixtures" / "xbrl_test_ab.json"
TAG_MAP = {
    "revenue": {"any_of": ["ifrs-full:Revenue"]},
    "ebit": {"any_of": ["ifrs-full:ProfitLossFromOperatingActivities"]},
    "depreciation_amortisation": {"any_of": ["ifrs-full:DepreciationAndAmortisationExpense"]},
    "cash": {"any_of": ["ifrs-full:CashAndCashEquivalents"]},
    "debt": {"sum_of": {"borrowings": ["ifrs-full:LongtermBorrowings"]}},
    "shares": {"any_of": ["ifrs-full:NumberOfSharesOutstanding"]},
}


def ok(value):
    return [{"status": "ok", "scaled_value": value}]


def scored_rows(tmp_path):
    """Rows for one made-up hold-out company; the demo company has no files and must be skipped."""
    (tmp_path / "raw" / "test_ab").mkdir(parents=True)
    shutil.copy(FIXTURE, tmp_path / "raw" / "test_ab" / "test_ab.json")
    missing = [{"status": "missing"}]
    verified = {
        "revenue": ok(1_000_000), "cash": ok(50), "ebit": ok(7),
        "depreciation_amortisation": missing, "debt": missing,
        "shares": [{"status": "number_not_in_quote"}],
    }
    (tmp_path / "test_ab.json").write_text(json.dumps(verified))
    pinned = [
        {"company": "Test AB", "group": "holdout", "period_end": "2025-12-31"},
        {"company": "Other", "group": "demo", "period_end": "2025-12-31"},
    ]
    return score(pinned, TAG_MAP, tmp_path / "raw", tmp_path)


def test_only_holdout_companies_are_scored(tmp_path):
    rows = scored_rows(tmp_path)
    assert {r["company"] for r in rows} == {"test_ab"} and len(rows) == 6


def test_holdout_report_headline_unreferenced_cases_and_unfilled_manual_cases(tmp_path):
    rows = scored_rows(tmp_path)
    entries = [{"company": "test_ab", "metric": "shares", "value": None, "source": ""},
               {"company": "test_ab", "metric": "ebit", "value": 7, "source": "p. 1"}]
    manual = holdout_manual_cases(entries, rows)
    assert [m["result"] for m in manual] == ["not filled", "correct"]
    report = render(rows, manual, "provider", "model", "2026-01-01")
    # revenue is correct, cash is off by 1,000; the other metrics have no tag in the fixture
    assert "**Hold-out accuracy: 1/2 (50%)**" in report
    assert "Unit errors: 1. Citation validity: 3/4 (75%). Coverage: 4/6 (67%)." in report
    unreferenced = report.split("## No reference")[1].split("## All cases")[0]
    assert "| test_ab | ebit | 7 |" in unreferenced and "revenue" not in unreferenced
    assert "**Manual reference accuracy: 1/1 (100%)** (1 not filled)" in report
    assert "| – | – | not filled | – |" in report
