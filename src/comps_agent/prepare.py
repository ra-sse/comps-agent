"""Turn each raw xHTML report into plain visible text, split into fixed-size chunks.

All iXBRL markup and hidden content is removed, so the extractor never sees tags.
"""

import json
import re
from pathlib import Path

from lxml import etree

CHUNK_SIZE = 6000  # target characters per chunk
BLOCKS = {"div", "p", "table", "thead", "tbody", "tfoot", "ul", "ol", "li", "body", "br",
          "h1", "h2", "h3", "h4", "h5", "h6"}
CELLS = {"td", "th"}
SKIPPED = {"header", "img", "style", "script"}  # 'header' is the hidden ix:header


def _name(element) -> str:
    """Tag name without namespace, e.g. '{...}div' -> 'div'."""
    return etree.QName(element).localname


def _squash(parts) -> str:
    """Join text pieces with single spaces."""
    return " ".join(" ".join(parts).split())


def html_to_lines(xhtml: bytes) -> list[str]:
    """Visible text of an xHTML report, one line per block element or table row."""
    xhtml = re.sub(rb"<img\b[^>]*>", b"", xhtml)  # drops the base64 images before parsing
    parser = etree.XMLParser(huge_tree=True, remove_comments=True, remove_pis=True)
    root = etree.fromstring(xhtml, parser)
    lines: list[str] = []
    pending: list[str] = []  # inline text waiting for the end of its block

    def flush() -> None:
        line = _squash(pending)
        if line:
            lines.append(line)
        pending.clear()

    def walk(element) -> None:
        name = _name(element)
        if name in SKIPPED:
            return
        if name == "tr":
            flush()
            cells = [_squash(cell.itertext()) for cell in element if _name(cell) in CELLS]
            row = " | ".join(cell for cell in cells if cell)
            if row:
                lines.append(row)
            return
        is_block = name in BLOCKS
        if is_block:
            flush()
        pending.append(element.text or "")
        for child in element:
            walk(child)
            pending.append(child.tail or "")
        if is_block:
            flush()

    walk(root)
    flush()
    return lines


def split_into_chunks(lines: list[str]) -> list[dict]:
    """Group whole lines into chunks of about CHUNK_SIZE characters, ids s0001, s0002, ..."""
    groups: list[list[str]] = [[]]
    size = 0
    for line in lines:
        if groups[-1] and size + len(line) > CHUNK_SIZE:
            groups.append([])
            size = 0
        groups[-1].append(line)
        size += len(line) + 1
    return [{"id": f"s{i:04d}", "text": "\n".join(g)} for i, g in enumerate(groups, 1) if g]


def prepare_all(raw_dir: Path, prepared_dir: Path) -> None:
    """Write prepared_dir/<company key>.json for every company folder in raw_dir."""
    prepared_dir.mkdir(parents=True, exist_ok=True)
    for company_dir in sorted(p for p in raw_dir.iterdir() if p.is_dir()):
        (report,) = company_dir.glob("*.xhtml")
        chunks = split_into_chunks(html_to_lines(report.read_bytes()))
        result = {"company": company_dir.name, "sections": chunks}
        (prepared_dir / f"{company_dir.name}.json").write_text(json.dumps(result, indent=1))
        print(f"{company_dir.name}: {len(chunks)} chunks")
