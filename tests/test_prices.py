import json
from datetime import date
from pathlib import Path
from types import SimpleNamespace

import pytest

from comps_agent import prices

FIXTURES = Path("tests/fixtures/prices")
NEW_YEARS_EVE = date(2025, 12, 31)  # no bar in the fixture; the bars around it are 30.12 and 02.01
NORDIC = {
    "company": "Nordic Semiconductor",
    "yahoo_symbol": "NOD.OL",
    "price_currency": "NOK",
    "reporting_currency": "USD",
}


@pytest.fixture
def responses(monkeypatch):
    """Serve the fixtures instead of the network; tests may change the Yahoo data."""
    yahoo = json.loads((FIXTURES / "yahoo.json").read_text())
    rates = (FIXTURES / "norges_bank.csv").read_text()

    def fake_get(url, **kwargs):
        return SimpleNamespace(raise_for_status=lambda: None, json=lambda: yahoo, text=rates)

    monkeypatch.setattr(prices.requests, "get", fake_get)
    return yahoo


def test_takes_unadjusted_close_of_last_trading_day(responses):
    row = prices.market_row(NORDIC, NEW_YEARS_EVE)
    assert row["date"] == date(2025, 12, 30)
    assert row["price"] == 133.3  # close, not the adjclose of 127.2


def test_fx_is_inverted_and_rounded(responses):
    row = prices.market_row(NORDIC, NEW_YEARS_EVE)
    assert row["fx_to_reporting"] == 0.099416  # 1 / 10.0587
    assert "Norges Bank USD/NOK 10.0587" in row["source"]


def test_writes_market_csv(responses, tmp_path):
    tickers = tmp_path / "tickers.yaml"
    tickers.write_text(json.dumps([NORDIC]))  # JSON is valid YAML
    market = tmp_path / "market.csv"
    prices.write_prices(NEW_YEARS_EVE, tickers, market)
    assert market.read_text().splitlines() == [
        "company,price,currency,fx_to_reporting,date,source",
        "Nordic Semiconductor,133.3,NOK,0.099416,2025-12-30,"
        '"Yahoo Finance (NOD.OL), close; Norges Bank USD/NOK 10.0587 (2025-12-30)"',
    ]


@pytest.mark.parametrize(("report_price", "warns"), [(133.75, False), (140.0, True)])
def test_mismatch_with_report_price_warns(responses, capsys, report_price, warns):
    entry = NORDIC | {"report_price": report_price, "report_price_source": "p. 1"}
    prices.market_row(entry, NEW_YEARS_EVE)
    output = capsys.readouterr().out
    assert ("WARNING" in output) == warns
    if warns:
        assert "133.3" in output and "140.0" in output


def test_unsupported_currency_pair_stops(responses):
    with pytest.raises(ValueError, match="Nordic Semiconductor.*SEK to USD"):
        prices.market_row(NORDIC | {"price_currency": "SEK"}, NEW_YEARS_EVE)


@pytest.mark.parametrize("closes", [[], [131.0, None, 140.0]])
def test_missing_price_names_the_company(responses, closes):
    result = responses["chart"]["result"][0]
    result["indicators"]["quote"][0]["close"] = closes
    if not closes:
        del result["timestamp"]  # what Yahoo sends when there are no bars
    with pytest.raises(RuntimeError, match="Nordic Semiconductor"):
        prices.market_row(NORDIC, NEW_YEARS_EVE)
