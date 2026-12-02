import json
from pathlib import Path

from comps_agent.cli import main
from comps_agent.prepare import CHUNK_SIZE, html_to_lines, split_into_chunks

FIXTURE = Path(__file__).parent / "fixtures" / "tiny_report.xhtml"


def test_no_ixbrl_hidden_text_or_images_remain():
    text = "\n".join(html_to_lines(FIXTURE.read_bytes()))
    assert "ix:" not in text
    assert "HIDDEN_SECRET" not in text
    assert "HIDDEN_ENTITY" not in text
    assert "base64" not in text and "AAAABBBB" not in text


def test_visible_numbers_are_kept_on_the_line_of_their_label():
    lines = html_to_lines(FIXTURE.read_bytes())
    assert "Revenue | 1,234 | 1,100" in lines  # table row, empty cell dropped
    assert "Operating profit | ( 56 )" in lines
    assert "Net sales 4,187.8 4,227.0" in lines  # div with span children
    assert "Cash and cash equivalents 789" in lines  # block inside an ix element


def test_chunks_never_cut_a_line_and_ids_are_stable():
    lines = [f"Line number {i} " + "x" * 90 for i in range(300)]
    first = split_into_chunks(lines)
    assert first == split_into_chunks(lines)
    assert [c["id"] for c in first][:2] == ["s0001", "s0002"]
    assert len(first) > 1
    assert all(len(c["text"]) <= CHUNK_SIZE for c in first)
    assert [line for c in first for line in c["text"].split("\n")] == lines


def test_prepare_command_writes_json_with_same_ids_on_second_run(tmp_path, monkeypatch):
    company = tmp_path / "data" / "raw" / "test_ab"
    company.mkdir(parents=True)
    (company / "report.xhtml").write_bytes(FIXTURE.read_bytes())
    monkeypatch.chdir(tmp_path)
    main(["prepare"])
    output = tmp_path / "data" / "prepared" / "test_ab.json"
    first = json.loads(output.read_text())
    main(["prepare"])
    assert json.loads(output.read_text()) == first
    assert first["sections"][0]["id"] == "s0001"
