from types import SimpleNamespace

import pytest

from comps_agent import llm


def test_cache_hit_skips_provider_and_new_prompt_calls_it(tmp_path, monkeypatch):
    monkeypatch.setattr(llm, "CACHE_DIR", tmp_path)
    calls = []

    def stub(prompt, model, max_tokens):
        calls.append(prompt)
        return f"answer to {prompt}"

    monkeypatch.setitem(llm.PROVIDERS, "anthropic", stub)

    assert llm.complete("a") == "answer to a"
    assert llm.complete("a") == "answer to a"
    assert calls == ["a"]

    assert llm.complete("b") == "answer to b"
    assert calls == ["a", "b"]


def stub_response(blocks, stop_reason="end_turn"):
    return SimpleNamespace(content=blocks, stop_reason=stop_reason)


def test_thinking_block_is_skipped_and_text_returned():
    thinking = SimpleNamespace(type="thinking", thinking="hmm")
    blocks = [thinking, SimpleNamespace(type="text", text="{}")]
    assert llm._answer_text(stub_response(blocks)) == "{}"


def test_response_without_text_block_raises():
    with pytest.raises(ValueError, match="no text block"):
        llm._answer_text(stub_response([SimpleNamespace(type="thinking", thinking="hmm")]))


def test_cut_off_answer_raises():
    blocks = [SimpleNamespace(type="text", text='{"revenue": [')]
    with pytest.raises(ValueError, match="cut off"):
        llm._answer_text(stub_response(blocks, stop_reason="max_tokens"))
