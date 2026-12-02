"""Check that every extracted number really appears in the report text it cites."""

import json
import re
from pathlib import Path

from comps_agent.locate import squash

SCALE_FACTORS = {"units": 1, "thousands": 1_000, "millions": 1_000_000}
PLAIN_NUMBER = re.compile(r"\d+(?:\.\d+)?")


def parse_number(token: str) -> float | None:
    """'(1,234.5)' -> 1234.5. Absolute value: signs, parentheses and thousand separators ignored."""
    cleaned = token.translate(str.maketrans("", "", "(),-−–"))
    return float(cleaned) if PLAIN_NUMBER.fullmatch(cleaned) else None


def numbers_in_quote(quote: str) -> set[float]:
    """Numbers from every whitespace token, and from every '|' cell with its spaces removed."""
    cells = quote.split("|")
    tokens = quote.replace("|", " ").split() + ["".join(cell.split()) for cell in cells]
    return {n for token in tokens if (n := parse_number(token)) is not None}


def check_component(component: dict, sections: dict[str, str]) -> dict:
    """Return the component plus a status, and scaled_value when the status is 'ok'."""
    section_text = sections.get(component["section_id"])
    if section_text is None:
        status = "section_not_found"
    elif squash(component["quote"]) not in squash(section_text):
        status = "quote_not_in_section"
    elif abs(component["value"]) not in numbers_in_quote(component["quote"]):
        status = "number_not_in_quote"
    else:
        status = "ok"
    checked = {**component, "status": status}
    if status == "ok":
        checked["scaled_value"] = component["value"] * SCALE_FACTORS[component["scale"]]
    return checked


def verify_company(
    key: str,
    prepared_dir: Path = Path("data/prepared"),
    extracted_dir: Path = Path("data/extracted"),
    verified_dir: Path = Path("data/verified"),
) -> dict:
    """Check every component of one company and write verified_dir/<key>.json."""
    prepared = json.loads((prepared_dir / f"{key}.json").read_text())
    extracted = json.loads((extracted_dir / f"{key}.json").read_text())
    sections = {s["id"]: s["text"] for s in prepared["sections"]}
    verified = {
        metric: [check_component(c, sections) for c in components] or [{"status": "missing"}]
        for metric, components in extracted.items()
    }
    verified_dir.mkdir(parents=True, exist_ok=True)
    (verified_dir / f"{key}.json").write_text(json.dumps(verified, indent=1))
    return verified
