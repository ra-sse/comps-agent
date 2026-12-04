from pathlib import Path

import pytest

from eval.run_eval import (
    headline,
    judge,
    load_tagged,
    manual_cases,
    reference,
    render,
    report_filings,
)

FIXTURE = Path(__file__).parent / "fixtures" / "xbrl_test_ab.json"
REVENUE = {"any_of": ["ifrs-full:Revenue", "ifrs-full:RevenueFromContractsWithCustomers"]}
DEBT = {"sum_of": {"borrowings": ["ifrs-full:LongtermBorrowings"],
                   "leases": ["ifrs-full:NoncurrentLeaseLiabilities"]}}


def test_only_fiscal_year_facts_without_dimensions_and_standard_concepts_are_loaded():
    tagged = load_tagged(FIXTURE, "2025-12-31")
    assert tagged == {"ifrs-full:Revenue": 1_000_000, "ifrs-full:CashAndCashEquivalents": 50_000}


@pytest.mark.parametrize("extracted, result", [
    (100.5, "correct"), (99.5, "correct"), (100.6, "wrong"), (99.4, "wrong"), (None, "wrong"),
])
def test_tolerance_edge(extracted, result):
    assert judge(extracted, 100.0) == result


@pytest.mark.parametrize("extracted", [100_000.0, 100_000_000.0, 0.1])
def test_unit_error_is_detected(extracted):
    assert judge(extracted, 100.0) == "unit_error"


def test_revenue_prefers_revenue_over_contracts_with_customers():
    both = {"ifrs-full:Revenue": 11_800, "ifrs-full:RevenueFromContractsWithCustomers": 11_754}
    assert reference(REVENUE, both)["value"] == 11_800
    only_contracts = {"ifrs-full:RevenueFromContractsWithCustomers": 11_754}
    contracts = reference(REVENUE, only_contracts)["concept"]
    assert contracts == "ifrs-full:RevenueFromContractsWithCustomers"


def test_debt_without_leases_is_partial_and_excluded_from_headline():
    both = {"ifrs-full:LongtermBorrowings": 10, "ifrs-full:NoncurrentLeaseLiabilities": 5}
    full = reference(DEBT, both)
    partial = reference(DEBT, {"ifrs-full:LongtermBorrowings": 10})
    assert (full["value"], full["quality"], partial["quality"]) == (15, "full", "partial")
    rows = [{"reference": full, "result": "correct"}, {"reference": partial, "result": "correct"}]
    assert headline(rows) == rows[:1]


def test_no_reference_is_not_counted():
    assert reference(REVENUE, {}) is None
    rows = [{"reference": None, "result": "no_reference"}]
    assert headline(rows) == []


@pytest.mark.parametrize("manual, result", [
    (1_002_000, "correct"), (-1_002_000, "correct"), (1_100_000, "wrong"),
    (None, "not determinable"),
])
def test_manual_reference_verdict(manual, result):
    rows = [{"company": "test_ab", "metric": "shares", "extracted": 1_000_000.0}]
    entry = {"company": "test_ab", "metric": "shares", "value": manual, "source": "Note 20"}
    [case] = manual_cases([entry], rows)
    assert (case["extracted"], case["result"]) == (1_000_000.0, result)


def test_report_wording_for_partial_debt_and_not_determinable_manual_cases():
    partial = reference(DEBT, {"ifrs-full:LongtermBorrowings": 10})
    full = reference(REVENUE, {"ifrs-full:Revenue": 100})
    base = {"company": "test_ab", "components": 1, "ok": 1, "result": "wrong", "extracted": 15.0}
    rows = [{**base, "metric": "debt", "reference": partial},
            {**base, "metric": "revenue", "reference": full}]
    entries = [{"company": "test_ab", "metric": "debt", "value": value, "source": "Note 20"}
               for value in (15, None)]
    report = render(rows, manual_cases(entries, rows), "provider", "model", "2026-01-01")
    partial_section = report.split("## Debt with a partial reference")[1].split("## Wrong cases")[0]
    assert "| differs |" in partial_section and "| wrong |" not in partial_section
    assert "| wrong |" in report.split("## Wrong cases")[1]
    assert "**Headline accuracy: 0/1 (0%)**" in report
    assert "**Manual reference accuracy: 1/1 (100%)** (1 not determinable)" in report


def test_holdout_filings_are_left_out_of_the_report():
    pinned = [{"company": name, "group": name} for name in ("demo", "eval", "holdout")]
    assert [e["company"] for e in report_filings(pinned)] == ["demo", "eval"]
