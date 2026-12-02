from types import SimpleNamespace

from comps_agent import fetch

PINNED = """
- company: Test Co
  xhtml_url: https://example.test/a/report.xhtml
  json_url: https://example.test/a/report.json
"""


def test_fetch_writes_files_and_skips_existing(tmp_path, monkeypatch):
    config = tmp_path / "pinned.yaml"
    config.write_text(PINNED)
    raw = tmp_path / "raw"
    calls = []

    def fake_get(url, **kwargs):
        calls.append(url)
        return SimpleNamespace(status_code=200, content=b"data")

    monkeypatch.setattr(fetch.requests, "get", fake_get)

    fetch.fetch_all(config, raw)
    assert (raw / "test_co" / "report.xhtml").read_bytes() == b"data"
    assert (raw / "test_co" / "report.json").read_bytes() == b"data"
    assert len(calls) == 2

    fetch.fetch_all(config, raw)
    assert len(calls) == 2  # existing files were skipped

