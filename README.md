# Comps Agent

Builds a comparable-company valuation for listed European companies. It
downloads their latest ESEF annual reports from filings.xbrl.org, extracts six
financial metrics (revenue, EBIT, D&A, cash, interest-bearing debt, shares
outstanding) from the report text, computes EV multiples in Excel and writes a
one-page memo. Every number links back to its source quote, and extraction
accuracy is measured against the companies' own iXBRL tags.

Status: project skeleton only; the pipeline steps are not implemented yet.

## Run

Requires [uv](https://docs.astral.sh/uv/) and Python 3.12.

    uv sync
    make run     # run the pipeline steps
    make eval    # compare extracted values with the iXBRL tags
    make test    # unit tests
    make lint    # ruff

The companies and pinned filings are listed in `config/`.
`scripts/check_filings.py` checks which companies have a usable English filing.
