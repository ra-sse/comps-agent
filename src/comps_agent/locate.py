"""Find the chunks of each prepared report that probably contain the numbers we need."""

import json
import re
from pathlib import Path

TOP_N = 3  # best-scoring chunks kept per target (each comes with its two neighbours)
NUMBER = re.compile(r"\d+(?:[,.]\d+)*")  # 5, 1,234, 11,245.2

KEYWORDS = {
    "income_statement": [
        "revenue", "sales", "gross profit", "cost of sales", "operating profit",
        "operating income", "operating result", "earnings before interest", "finance costs",
        "financial expenses", "profit before tax", "income tax", "net profit", "net income",
        "profit for the year",
    ],
    "balance_sheet": [
        "cash and cash equivalents", "total assets", "total equity", "total liabilities",
        "current assets", "non-current assets", "inventories", "trade receivables",
        "trade payables", "borrowings", "loans", "lease liabilities", "retained earnings",
    ],
    "depreciation_amortisation": [
        "depreciation", "amortisation", "amortization", "impairment",
        "operating activities", "adjustments for", "right-of-use", "intangible assets",
        "property, plant and equipment",
    ],
    "shares": [
        "shares outstanding", "weighted average", "number of shares", "treasury shares",
        "issued shares", "ordinary shares", "share capital", "earnings per share",
        "basic", "diluted",
    ],
    "lease_liabilities": [
        "lease liabilities", "lease liability", "lease financial liabilities",
    ],
}


def squash(text: str) -> str:
    """Lower-case and remove all whitespace, so 'Conso lidated' matches 'consolidated'."""
    return "".join(text.lower().split())


def score_chunk(text: str, keywords: list[str]) -> int:
    """Number of distinct keywords found on lines with at least two numbers."""
    found = set()
    for line in text.split("\n"):
        if len(NUMBER.findall(line)) >= 2:
            squashed = squash(line)
            found.update(k for k in keywords if squash(k) in squashed)
    return len(found)


def locate_target(chunks: list[dict], keywords: list[str]) -> dict:
    """The TOP_N best chunks ranked by score, and those chunks plus neighbours in document order."""
    scores = {c["id"]: score_chunk(c["text"], keywords) for c in chunks}
    ids = [c["id"] for c in chunks]
    best = sorted((i for i in ids if scores[i] > 0), key=lambda i: (-scores[i], i))[:TOP_N]
    wanted: set[int] = set()
    for chunk_id in best:
        position = ids.index(chunk_id)
        wanted.update(range(max(position - 1, 0), min(position + 2, len(ids))))
    return {
        "ranked": [{"id": i, "score": scores[i]} for i in best],
        "chunks": [ids[position] for position in sorted(wanted)],
    }


def locate_all(prepared_dir: Path, located_dir: Path) -> None:
    """Write located_dir/<company>.json for every prepared report."""
    located_dir.mkdir(parents=True, exist_ok=True)
    for path in sorted(prepared_dir.glob("*.json")):
        prepared = json.loads(path.read_text())
        targets = {
            target: locate_target(prepared["sections"], keywords)
            for target, keywords in KEYWORDS.items()
        }
        result = {"company": prepared["company"], "targets": targets}
        (located_dir / path.name).write_text(json.dumps(result, indent=1))
        print(f"{prepared['company']}: located {len(targets)} targets")
