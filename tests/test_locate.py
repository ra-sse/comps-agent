import json
from pathlib import Path

from comps_agent.locate import KEYWORDS, locate_all, locate_target, score_chunk

FIXTURE = Path(__file__).parent / "fixtures" / "prepared_test_ab.json"
INCOME = KEYWORDS["income_statement"]


def test_statement_chunk_outranks_table_of_contents():
    chunks = json.loads(FIXTURE.read_text())["sections"]
    result = locate_target(chunks, INCOME)
    assert [c["id"] for c in result["ranked"]] == ["s0005", "s0006", "s0004"]  # 6, 6, 5 keywords
    assert "s0001" not in result["chunks"]  # contents page scores 0


def test_line_with_only_one_number_does_not_count():
    assert score_chunk("Revenue | 5", INCOME) == 0
    assert score_chunk("Revenue | 5 | 6", INCOME) == 1


def test_debit_does_not_match_and_stray_spaces_do():
    assert score_chunk("Debit notes | 1,234 | 2,345", INCOME) == 0
    assert score_chunk("Rev enue | 5 91,331 | 6 0 7,473", INCOME) == 1


def test_lease_liabilities_target_matches_note_lines():
    leases = KEYWORDS["lease_liabilities"]
    assert score_chunk("Lease financial liabilities | 324 | 301", leases) == 1
    assert score_chunk("Non-current LEASE LIABILITIES | 190.6 | 175.2", leases) == 1
    assert score_chunk("Leased equipment | 12 | 14", leases) == 0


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
