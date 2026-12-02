import json

import pytest

from comps_agent import extract, llm

VALID_ANSWER = {
    "revenue": [
        {
            "value": 100.0,
            "scale": "millions",
            "currency": "EUR",
            "quote": "Revenue 100",
            "section_id": "s2",
        }
    ],
    "ebit": [],
    "depreciation_amortisation": [],
    "cash": [],
    "debt": [],
    "shares": [],
}


@pytest.fixture
def dirs(tmp_path):
    prepared = {
        "company": "acme",
        "sections": [{"id": f"s{i}", "text": f"text of s{i}"} for i in range(1, 5)],
    }
    located = {
        "company": "acme",
        "targets": {
            "income_statement": {"chunks": ["s3", "s2"]},
            "balance_sheet": {"chunks": ["s2", "s3"]},
        },
    }
    for name, data in (("prepared", prepared), ("located", located)):
        (tmp_path / name).mkdir()
        (tmp_path / name / "acme.json").write_text(json.dumps(data))
    return tmp_path


def run(dirs):
    return extract.extract_company(
        "acme", dirs / "prepared", dirs / "located", dirs / "extracted"
    )


def test_prompt_has_each_located_chunk_once_in_document_order(dirs, monkeypatch):
    prompts = []
    monkeypatch.setattr(llm, "complete", lambda p: prompts.append(p) or json.dumps(VALID_ANSWER))
    run(dirs)
    prompt = prompts[0]
    assert prompt.count("=== SECTION s2 ===") == 1
    assert prompt.count("=== SECTION s3 ===") == 1
    assert prompt.index("SECTION s2") < prompt.index("SECTION s3")
    assert "SECTION s1" not in prompt


def test_valid_answer_is_written(dirs, monkeypatch):
    monkeypatch.setattr(llm, "complete", lambda p: json.dumps(VALID_ANSWER))
    run(dirs)
    written = json.loads((dirs / "extracted" / "acme.json").read_text())
    assert written["revenue"][0]["value"] == 100.0


@pytest.mark.parametrize(
    "wrap",
    [
        lambda j: j,
        lambda j: "```json\n" + j + "\n```",
        lambda j: "```json\n" + j + "\n```\n\n- **Debt:** left empty.\n- **Shares:** year end {x}",
    ],
    ids=["bare", "fenced", "fenced_with_commentary"],
)
def test_json_answer_is_parsed(dirs, monkeypatch, wrap):
    answer = wrap(json.dumps(VALID_ANSWER))
    monkeypatch.setattr(llm, "complete", lambda p: answer)
    assert run(dirs).revenue[0].quote == "Revenue 100"


def test_invalid_answer_raises_with_company_name(dirs, monkeypatch):
    monkeypatch.setattr(llm, "complete", lambda p: "not json")
    with pytest.raises(ValueError, match="acme"):
        run(dirs)


def test_too_long_prompt_raises(dirs, monkeypatch):
    monkeypatch.setattr(extract, "MAX_PROMPT_TOKENS", 10)
    monkeypatch.setattr(llm, "complete", lambda p: pytest.fail("must not be called"))
    with pytest.raises(ValueError, match="exceeds"):
        run(dirs)
