"""Find the chunks of each prepared report that probably contain the numbers we need."""

import json
import re
from pathlib import Path

NUMBER = re.compile(r"\d+(?:[,.]\d+)*")  # 5, 1,234, 11,245.2

# Per target: the keywords to look for, how many numbers a line needs before its keywords
# count (statement lines have a value per year; share counts and lease notes often only one),
# and how many best-scoring chunks to keep (each comes with its two neighbours).
TARGETS = {
    "income_statement": {
        "keywords": [
            "revenue", "sales", "gross profit", "cost of sales", "operating profit",
            "operating income", "operating result", "earnings before interest", "finance costs",
            "financial expenses", "profit before tax", "income tax", "net profit", "net income",
            "profit for the year",
        ],
        "min_numbers": 2,
        "candidates": 3,
    },
    "balance_sheet": {
        "keywords": [
            "cash and cash equivalents", "total assets", "total equity", "total liabilities",
            "current assets", "non-current assets", "inventories", "trade receivables",
            "trade payables", "borrowings", "loans", "lease liabilities", "retained earnings",
        ],
        "min_numbers": 2,
        "candidates": 3,
    },
    "depreciation_amortisation": {
        "keywords": [
            "depreciation", "amortisation", "amortization", "impairment",
            "operating activities", "adjustments for", "right-of-use", "intangible assets",
            "property, plant and equipment",
        ],
        "min_numbers": 2,
        "candidates": 3,
    },
    "shares": {
        "keywords": [
            "shares outstanding", "outstanding shares", "total shares", "treasury shares",
            "shares issued", "issued shares", "number of shares", "share capital",
            "common shares", "ordinary shares",
        ],
        "min_numbers": 1,
        "candidates": 5,
    },
    "lease_liabilities": {
        "keywords": ["lease liabilities", "lease liability", "lease financial liabilities"],
        "min_numbers": 1,
        "candidates": 5,
    },
}


def squash(text: str) -> str:
    """Lower-case and remove all whitespace, so 'Conso lidated' matches 'consolidated'."""
    return "".join(text.lower().split())


def keyword_lines(text: str, keywords: list[str], min_numbers: int) -> list[set[str]]:
    """The keywords found on each line that has at least min_numbers numbers and a keyword."""
    lines = []
    for line in text.split("\n"):
        if len(NUMBER.findall(line)) >= min_numbers:
            squashed = squash(line)
            found = {k for k in keywords if squash(k) in squashed}
            if found:
                lines.append(found)
    return lines


def score_chunk(text: str, keywords: list[str], min_numbers: int) -> int:
    """Number of distinct keywords found on lines with at least min_numbers numbers."""
    return len(set().union(*keyword_lines(text, keywords, min_numbers)))


def locate_target(chunks: list[dict], target: dict) -> dict:
    """The best chunks, and those chunks plus neighbours in document order.

    Ranked by score; equal scores by more keyword lines, then by the lower chunk id.
    """
    ids = [c["id"] for c in chunks]
    hits = {c["id"]: keyword_lines(c["text"], target["keywords"], target["min_numbers"])
            for c in chunks}
    scores = {i: len(set().union(*hits[i])) for i in ids}
    best = sorted((i for i in ids if scores[i] > 0),
                  key=lambda i: (-scores[i], -len(hits[i]), i))[:target["candidates"]]
    wanted: set[int] = set()
    for chunk_id in best:
        position = ids.index(chunk_id)
        wanted.update(range(max(position - 1, 0), min(position + 2, len(ids))))
    return {
        "ranked": [{"id": i, "score": scores[i], "keyword_lines": len(hits[i])} for i in best],
        "chunks": [ids[position] for position in sorted(wanted)],
    }


def locate_all(prepared_dir: Path, located_dir: Path) -> None:
    """Write located_dir/<company>.json for every prepared report."""
    located_dir.mkdir(parents=True, exist_ok=True)
    for path in sorted(prepared_dir.glob("*.json")):
        prepared = json.loads(path.read_text())
        targets = {
            name: locate_target(prepared["sections"], target)
            for name, target in TARGETS.items()
        }
        result = {"company": prepared["company"], "targets": targets}
        (located_dir / path.name).write_text(json.dumps(result, indent=1))
        print(f"{prepared['company']}: located {len(targets)} targets")
