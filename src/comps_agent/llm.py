"""Thin LLM adapter: one public function, complete(), with an on-disk cache."""

import hashlib
from pathlib import Path

import yaml

CONFIG_PATH = Path("config/llm.yaml")
CACHE_DIR = Path("data/cache")


def _answer_text(response) -> str:
    """Join the text blocks of a response; thinking blocks are skipped."""
    if response.stop_reason == "max_tokens":
        raise ValueError("LLM answer was cut off (stop_reason=max_tokens)")
    texts = [block.text for block in response.content if block.type == "text"]
    if not texts:
        raise ValueError("LLM response has no text block")
    return "".join(texts)


def _anthropic(prompt: str, model: str, max_tokens: int) -> str:
    import anthropic

    client = anthropic.Anthropic()  # reads ANTHROPIC_API_KEY
    response = client.messages.create(
        model=model,
        max_tokens=max_tokens,
        messages=[{"role": "user", "content": prompt}],
    )
    return _answer_text(response)


PROVIDERS = {"anthropic": _anthropic}


def complete(prompt: str) -> str:
    config = yaml.safe_load(CONFIG_PATH.read_text())
    provider, model = config["provider"], config["model"]

    key = hashlib.sha256(f"{provider}\n{model}\n{prompt}".encode()).hexdigest()
    cache_file = CACHE_DIR / f"{key}.txt"
    if cache_file.exists():
        return cache_file.read_text()

    text = PROVIDERS[provider](prompt, model, config["max_tokens"])
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    cache_file.write_text(text)
    return text
