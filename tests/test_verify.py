import json
from pathlib import Path

import pytest

from comps_agent.verify import SCALE_FACTORS, check_component, verify_company

FIXTURE = Path(__file__).parent / "fixtures" / "verify_prepared.json"
SECTIONS = {s["id"]: s["text"] for s in json.loads(FIXTURE.read_text())["sections"]}


def component(value, quote, section_id="s0001", scale="millions"):
    return {
        "value": value, "scale": scale, "currency": "EUR",
        "quote": quote, "section_id": section_id,
    }


def status(*args, **kwargs):
    return check_component(component(*args, **kwargs), SECTIONS)["status"]


def test_ok_component_gets_scaled_value():
    result = check_component(component(5197.0, "Net sales | 2, 3 | 5,197 | 5,359"), SECTIONS)
    assert result["status"] == "ok"
    assert result["scaled_value"] == 5_197_000_000


def test_quote_not_in_section():
    assert status(999.0, "Net sales | 999 | 1") == "quote_not_in_section"


def test_quote_in_other_section_only():
    result = status(438.0, "Operating profit | 438 | 449", section_id="s0002")
    assert result == "quote_not_in_section"


def test_unknown_section():
    assert status(438.0, "Operating profit | 438 | 449", section_id="s9999") == "section_not_found"


def test_number_not_in_quote():
    assert status(5198.0, "Net sales | 2, 3 | 5,197 | 5,359") == "number_not_in_quote"


def test_stray_space_number():
    assert status(591331.0, "Cash and cash equivalents | 8 | 5 91,331 | 482", "s0002") == "ok"


BESI_LINE = "Shares net of treasury at year end 79,281 , 785 79,3 12, 140"
BESI_SECTIONS = {"s0107": "Shareholder information\n" + BESI_LINE}


def test_stray_spaces_around_separator_pass():
    result = check_component(component(79281785.0, BESI_LINE, "s0107", "units"), BESI_SECTIONS)
    assert result["status"] == "ok"
    assert result["quote"] == BESI_LINE  # the repair is only used for the comparison


def test_number_not_in_quote_still_fails_after_repair():
    result = check_component(component(79281786.0, BESI_LINE, "s0107", "units"), BESI_SECTIONS)
    assert result["status"] == "number_not_in_quote"


def test_quote_without_stray_spaces_unchanged():
    assert status(5197.0, "Net sales | 2, 3 | 5,197 | 5,359") == "ok"
    assert status(5359.0, "Net sales | 2, 3 | 5,197 | 5,359") == "ok"
    assert status(5198.0, "Net sales | 2, 3 | 5,197 | 5,359") == "number_not_in_quote"


def test_parentheses_and_sign_ignored():
    assert status(-1234.0, "Loss | (1,234) | 5", "s0002") == "ok"


def test_failed_component_is_kept_without_scaled_value():
    result = check_component(component(1.0, "Net sales | 999 | 1"), SECTIONS)
    assert result["quote"] == "Net sales | 999 | 1"
    assert "scaled_value" not in result


SCALES = [("units", 1), ("thousands", 1_000), ("millions", 1_000_000)]


@pytest.mark.parametrize("scale, factor", SCALES)
def test_scale_factors(scale, factor):
    assert SCALE_FACTORS[scale] == factor
    quote = "Operating profit | 438 | 449"
    result = check_component(component(438.0, quote, scale=scale), SECTIONS)
    assert result["scaled_value"] == 438 * factor


def test_empty_metric_is_missing_and_file_is_written(tmp_path):
    extracted = tmp_path / "extracted"
    extracted.mkdir()
    ok = component(438.0, "Operating profit | 438 | 449")
    empty = {m: [] for m in ["revenue", "depreciation_amortisation", "cash", "debt", "shares"]}
    (extracted / "test_v.json").write_text(json.dumps({"ebit": [ok], **empty}))
    prepared_dir = tmp_path / "prepared"
    prepared_dir.mkdir()
    (prepared_dir / "test_v.json").write_text(FIXTURE.read_text())
    verified = verify_company("test_v", prepared_dir, extracted, tmp_path / "verified")
    assert verified["revenue"] == [{"status": "missing"}]
    assert verified["ebit"][0]["status"] == "ok"
    assert (tmp_path / "verified" / "test_v.json").exists()
