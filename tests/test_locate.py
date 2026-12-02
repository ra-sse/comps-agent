import json
from pathlib import Path

from comps_agent.locate import TARGETS, locate_all, locate_target, score_chunk

FIXTURE = Path(__file__).parent / "fixtures" / "prepared_test_ab.json"
INCOME = TARGETS["income_statement"]
SHARES = TARGETS["shares"]
LEASES = TARGETS["lease_liabilities"]


def score(text: str, target: dict) -> int:
    return score_chunk(text, target["keywords"], target["min_numbers"])


def test_statement_chunk_outranks_table_of_contents():
    chunks = json.loads(FIXTURE.read_text())["sections"]
    result = locate_target(chunks, INCOME)
    assert [c["id"] for c in result["ranked"]] == ["s0005", "s0006", "s0004"]  # 6, 6, 5 keywords
    assert "s0001" not in result["chunks"]  # contents page scores 0


def test_line_with_only_one_number_does_not_count_for_statements():
    assert score("Revenue | 5", INCOME) == 0
    assert score("Revenue | 5 | 6", INCOME) == 1


def test_one_number_is_enough_for_shares_and_leases():
    assert score("Treasury shares 11,537,238", SHARES) == 1
    assert score("Non-current lease liabilities 19.6", LEASES) == 1
    assert score("Treasury shares", SHARES) == 0  # a heading without numbers still does not count


def test_eps_words_no_longer_match_shares():
    eps = "\n".join([
        "Weighted average | 193 411 | 192 196",
        "Earnings per share, basic | 0.08 | -0.20",
        "Earnings per share, diluted | 0.08 | -0.20",
    ])
    assert score(eps, SHARES) == 0


def test_debit_does_not_match_and_stray_spaces_do():
    assert score("Debit notes | 1,234 | 2,345", INCOME) == 0
    assert score("Rev enue | 5 91,331 | 6 0 7,473", INCOME) == 1


def test_lease_liabilities_target_matches_note_lines():
    assert score("Lease financial liabilities | 324 | 301", LEASES) == 1
    assert score("Non-current LEASE LIABILITIES | 190.6 | 175.2", LEASES) == 1
    assert score("Leased equipment | 12 | 14", LEASES) == 0


def test_equal_scores_prefer_more_keyword_lines_then_lower_id():
    target = {"keywords": ["lease liabilities"], "min_numbers": 1, "candidates": 2}
    two_lines = "Current lease liabilities | 13.9\nNon-current lease liabilities | 19.6"
    chunks = [
        {"id": "s0001", "text": "Payment of lease liabilities | 14.1"},
        {"id": "s0002", "text": "Current lease liabilities | 13.9"},
        {"id": "s0003", "text": two_lines},
    ]
    ranked = locate_target(chunks, target)["ranked"]
    assert [(c["id"], c["score"], c["keyword_lines"]) for c in ranked] == [
        ("s0003", 1, 2),  # same score, more keyword lines
        ("s0001", 1, 1),  # tie on both: lower id wins over s0002
    ]


def test_statement_starting_in_previous_chunk_is_included():
    chunks = json.loads(FIXTURE.read_text())["sections"]
    result = locate_target(chunks, INCOME)
    assert "s0003" not in [c["id"] for c in result["ranked"]]  # too few keywords to rank
    assert result["chunks"] == ["s0003", "s0004", "s0005", "s0006"]  # but kept, in document order


def test_output_is_identical_on_second_run(tmp_path):
    prepared = tmp_path / "prepared"
    prepared.mkdir()
    (prepared / "test_ab.json").write_text(FIXTURE.read_text())
    locate_all(prepared, tmp_path / "located")
    first = (tmp_path / "located" / "test_ab.json").read_text()
    locate_all(prepared, tmp_path / "located")
    assert (tmp_path / "located" / "test_ab.json").read_text() == first
