"""Command-line entry point."""

import argparse
from importlib.metadata import version
from pathlib import Path

from comps_agent.fetch import fetch_all
from comps_agent.locate import locate_all
from comps_agent.prepare import prepare_all


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="comps-agent")
    subcommands = parser.add_subparsers(dest="command", required=True)
    subcommands.add_parser("version", help="print the installed version")
    subcommands.add_parser("fetch", help="download the pinned ESEF filings")
    subcommands.add_parser("prepare", help="turn raw reports into plain-text chunks")
    subcommands.add_parser("locate", help="find candidate chunks for each metric")
    args = parser.parse_args(argv)
    if args.command == "fetch":
        fetch_all(Path("config/pinned_filings.yaml"), Path("data/raw"))
    elif args.command == "prepare":
        prepare_all(Path("data/raw"), Path("data/prepared"))
    elif args.command == "locate":
        locate_all(Path("data/prepared"), Path("data/located"))
    else:
        print(version("comps-agent"))
