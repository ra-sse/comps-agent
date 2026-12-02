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
