import pytest
from pydantic import ValidationError

from comps_agent.schemas import CompanyExtraction, Metric

VALID = {
    "value": -1234.5,
    "scale": "millions",
    "currency": "EUR",
    "quote": "Revenue 1,234.5",
    "section_id": "s12",
}


def test_valid_metric_parses():
    metric = Metric(**VALID)
    assert metric.value == -1234.5
    assert metric.scale == "millions"


def test_bad_scale_is_rejected():
    with pytest.raises(ValidationError):
        Metric(**{**VALID, "scale": "billions"})


def test_missing_quote_is_rejected():
    without_quote = {k: v for k, v in VALID.items() if k != "quote"}
    with pytest.raises(ValidationError):
        Metric(**without_quote)


def test_metric_can_be_none():
    fields = dict.fromkeys(CompanyExtraction.model_fields)
    assert CompanyExtraction(**fields).revenue is None
