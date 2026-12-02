"""Download the pinned ESEF filings (xHTML report and xBRL-JSON) for each company."""

from pathlib import Path

import requests
import yaml

USER_AGENT = "comps-agent/0.1 (portfolio project; downloads public ESEF filings)"


def company_key(name: str) -> str:
    """Short folder name for a company, e.g. 'BE Semi' -> 'be_semi'."""
    return name.lower().replace(" ", "_")


def download(company: str, url: str, target: Path) -> None:
    """Save url to target. Skip if the file exists; raise with company and URL on failure."""
    if target.exists():
        return
    response = requests.get(url, headers={"User-Agent": USER_AGENT}, timeout=120)
    if response.status_code != 200:
        raise RuntimeError(f"{company}: HTTP {response.status_code} for {url}")
    if not response.content:
        raise RuntimeError(f"{company}: empty file from {url}")
    target.write_bytes(response.content)


def fetch_all(config_path: Path, raw_dir: Path) -> None:
    """Download the pinned files of every company in the YAML into raw_dir/<company key>/."""
    for entry in yaml.safe_load(config_path.read_text()):
        folder = raw_dir / company_key(entry["company"])
        folder.mkdir(parents=True, exist_ok=True)
        for url in (entry["xhtml_url"], entry["json_url"]):
            download(entry["company"], url, folder / url.rsplit("/", 1)[1])
