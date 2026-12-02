"""Thin LLM adapter: one public function, complete(), with an on-disk cache."""

import hashlib
from pathlib import Path

import yaml

CONFIG_PATH = Path("config/llm.yaml")
CACHE_DIR = Path("data/cache")


def _anthropic(prompt: str, model: str, max_tokens: int) -> str:
    import anthropic

    client = anthropic.Anthropic()  # reads ANTHROPIC_API_KEY
    response = client.messages.create(
        model=model,
        max_tokens=max_tokens,
        messages=[{"role": "user", "content": prompt}],
    )
    return response.content[0].text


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
