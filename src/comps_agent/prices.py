"""Fill data/market.csv with closing prices (Yahoo Finance) and exchange rates (Norges Bank)."""

import csv
from datetime import UTC, date, datetime, time, timedelta
from pathlib import Path

import requests
import yaml

from comps_agent.comps import MARKET_HEADERS
from comps_agent.fetch import USER_AGENT

YAHOO_URL = "https://query1.finance.yahoo.com/v8/finance/chart/"
NORGES_BANK_URL = "https://data.norges-bank.no/api/data/EXR/B.USD.NOK.SP"
BROWSER_AGENT = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"
LOOKBACK_DAYS = 7  # long enough to reach a trading day across weekends and holidays
MISMATCH_LIMIT = 0.005


def get(company: str, url: str, params: dict, user_agent: str) -> requests.Response:
    """GET url; any failure becomes an error that names the company."""
    try:
        response = requests.get(url, params=params, headers={"User-Agent": user_agent}, timeout=60)
        response.raise_for_status()
    except requests.RequestException as error:
        raise RuntimeError(f"{company}: could not fetch {url}: {error}") from error
    return response


def unix_seconds(day: date) -> int:
    return int(datetime.combine(day, time(), UTC).timestamp())


def closing_price(company: str, symbol: str, day: date) -> tuple[date, float]:
    """Unadjusted close of the last trading day on or before day."""
    params = {
        "period1": unix_seconds(day - timedelta(days=LOOKBACK_DAYS)),
        "period2": unix_seconds(day + timedelta(days=1)),
        "interval": "1d",
    }
    data = get(company, YAHOO_URL + symbol, params, BROWSER_AGENT).json()
    try:
        result = data["chart"]["result"][0]
        # Daily bars are stamped at market open: the same date in UTC for these exchanges.
        days = [datetime.fromtimestamp(t, UTC).date() for t in result["timestamp"]]
        closes = result["indicators"]["quote"][0]["close"]
        trading_day, close = [bar for bar in zip(days, closes, strict=True) if bar[0] <= day][-1]
    except (KeyError, IndexError, TypeError) as error:
        raise RuntimeError(f"{company}: no price for {symbol} on or before {day}") from error
    if close is None:
        raise RuntimeError(f"{company}: no close for {symbol} on {trading_day}")
    return trading_day, round(close, 4)  # removes floating-point noise such as 1069.85998535


def nok_per_usd(company: str, day: date) -> str:
    """Norges Bank USD/NOK rate for exactly this day, as published."""
    params = {"format": "csv", "startPeriod": day.isoformat(), "endPeriod": day.isoformat()}
    text = get(company, NORGES_BANK_URL, params, USER_AGENT).text
    for row in csv.DictReader(text.splitlines(), delimiter=";"):
        if row.get("TIME_PERIOD") == day.isoformat():
            return row["OBS_VALUE"]
    raise RuntimeError(f"{company}: no Norges Bank USD/NOK rate for {day}")


def market_row(entry: dict, day: date) -> dict:
    """One market.csv row for a tickers.yaml entry."""
    company = entry["company"]
    currency, reporting = entry["price_currency"], entry["reporting_currency"]
    if currency != reporting and (currency, reporting) != ("NOK", "USD"):
        raise ValueError(f"{company}: unsupported currency pair {currency} to {reporting}")
    trading_day, price = closing_price(company, entry["yahoo_symbol"], day)
    fx, source = 1, f"Yahoo Finance ({entry['yahoo_symbol']}), close"
    if currency != reporting:
        rate = nok_per_usd(company, trading_day)
        fx = round(1 / float(rate), 6)
        source += f"; Norges Bank USD/NOK {rate} ({trading_day})"
    expected = entry.get("report_price")
    if expected and abs(price - expected) / expected > MISMATCH_LIMIT:
        print(
            f"WARNING {company}: fetched price {price} differs from report price {expected} "
            f"({entry['report_price_source']})"
        )
    return dict(zip(MARKET_HEADERS, [company, price, currency, fx, trading_day, source],
                    strict=True))


def write_prices(
    day: date,
    tickers_path: Path = Path("config/tickers.yaml"),
    market_path: Path = Path("data/market.csv"),
) -> None:
    """Fetch every company first, so a failure leaves the existing file untouched."""
    rows = [market_row(entry, day) for entry in yaml.safe_load(tickers_path.read_text())]
    with market_path.open("w", newline="") as file:
        writer = csv.DictWriter(file, MARKET_HEADERS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
