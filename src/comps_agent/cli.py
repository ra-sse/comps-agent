"""Command-line entry point."""

import argparse
from datetime import date
from importlib.metadata import version
from pathlib import Path

from comps_agent.comps import build_comps, recalculate
from comps_agent.extract import extract_company
from comps_agent.fetch import fetch_all
from comps_agent.locate import locate_all
from comps_agent.memo import write_memo
from comps_agent.prepare import prepare_all
from comps_agent.prices import write_prices
from comps_agent.verify import verify_company


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="comps-agent")
    subcommands = parser.add_subparsers(dest="command", required=True)
    subcommands.add_parser("version", help="print the installed version")
    subcommands.add_parser("fetch", help="download the pinned ESEF filings")
    subcommands.add_parser("prepare", help="turn raw reports into plain-text chunks")
    subcommands.add_parser("locate", help="find candidate chunks for each metric")
    extract = subcommands.add_parser("extract", help="extract metrics for one company with the LLM")
    extract.add_argument("company", help="company key, e.g. valmet")
    verify = subcommands.add_parser("verify", help="check one company's extracted figures")
    verify.add_argument("company", help="company key, e.g. valmet")
    prices = subcommands.add_parser("prices", help="fill data/market.csv with prices and rates")
    prices.add_argument("--date", type=date.fromisoformat, required=True, help="YYYY-MM-DD")
    subcommands.add_parser("comps", help="build output/comps.xlsx for the demo companies")
    subcommands.add_parser("memo", help="write output/memo.md from output/comps.xlsx")
    args = parser.parse_args(argv)
    if args.command == "fetch":
        fetch_all(Path("config/pinned_filings.yaml"), Path("data/raw"))
    elif args.command == "prepare":
        prepare_all(Path("data/raw"), Path("data/prepared"))
    elif args.command == "locate":
        locate_all(Path("data/prepared"), Path("data/located"))
    elif args.command == "extract":
        extract_company(args.company)
    elif args.command == "verify":
        verify_company(args.company)
    elif args.command == "prices":
        write_prices(args.date)
    elif args.command == "comps":
        build_comps()
        recalculate(Path("output/comps.xlsx"))
    elif args.command == "memo":
        write_memo()
    else:
        print(version("comps-agent"))
