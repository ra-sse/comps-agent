# Comps Agent

This tool helps answer whether a company's share price is high or low compared with similar companies, a method known as comparable-company valuation, or "comps". It takes in annual reports that listed European companies must publish in a machine-readable format. It produces an Excel workbook and a one-page memo, in which the figures taken from the reports can be traced back to a quoted line of the report.

## In plain terms
- **Problem:** a share price alone does not say whether a company is expensive; it has to be set against what the company sells and earns, and compared with similar companies.
- **Step 1, read:** the tool downloads each annual report and keeps the text a human reader would see.
- **Step 2, ask:** a language model (software that reads and writes text) is asked to find six figures: sales, operating profit, depreciation and amortisation (the yearly write-down of assets), cash, debt and number of shares.
- **Step 3, check:** program code confirms that each quoted line is in the cited part of the report and that the number is in that line.
- **Step 4, calculate:** the comparison is calculated by program code and Excel formulas.
- **No arithmetic by the model:** it only copies figures as printed, so sums and ratios can be repeated and inspected.
- **Audit:** the workbook lists each extracted figure with its quoted line and section number, so a reader can look it up.

## Example result
The table is taken from [examples/memo.md](examples/memo.md); the workbook behind it is [examples/comps.xlsx](examples/comps.xlsx). Share prices are as of 2025-12-30 and 2025-12-31. Money is in millions of each company's reporting currency.

| company | subgroup | EV | EV/Sales | EV/EBITDA | EV/EBIT |
|---|---|---:|---:|---:|---:|
| ASML | equipment | EUR 346,850.1 | 10.6x | 25.7x | 28.8x |
| ASM International | equipment | EUR 24,307.7 | 7.7x | 20.6x | 25.9x |
| BE Semi | equipment | EUR 10,752.2 | 18.2x | 52.0x | 62.1x |
| Nordic Semiconductor | fabless | USD 2,481.9 | 3.7x | 37.5x | 107.0x |
| STMicroelectronics | idm | USD 22,551.6 | 1.9x | 9.2x | 70.5x |
| median (all) |  |  | 7.7x | 25.7x | 62.1x |
| median (equipment) |  |  | 10.6x | 25.7x | 28.8x |

EV (enterprise value) is the market value of the shares plus debt minus cash. A "multiple" divides it by a yearly figure: ASML's EV/EBITDA of 25.7x means the company is valued at 25.7 times its yearly operating cash earnings (EBITDA: operating profit before depreciation and amortisation). The median is the middle value of a group.

Share prices are fetched with the `prices` command; their sources are in [data/market.csv](data/market.csv).

## Example extraction
ASML's revenue as stored in `data/verified/asml.json`. That folder is produced by running the tool and is not committed; the same figure and quote are in the `Inputs` sheet of [examples/comps.xlsx](examples/comps.xlsx).

```json
{
 "value": 32667.3,
 "scale": "millions",
 "currency": "EUR",
 "quote": "Total net sales | 2, 3 | 27,558.5 | 28,262.9 | 32,667.3",
 "section_id": "s0180",
 "status": "ok",
 "scaled_value": 32667300000.0
}
```

The value is stored as printed, `scale` says it is in millions, `section_id` names the part of the report, `quote` is the table row it came from (the `|` marks separate table cells) and `status` "ok" means it passed the check.

## How accurate is it?
Companies also tag many of the figures in their reports with standard labels that computers can read. These tags serve as an answer key that the tool never sees. A figure counts as correct if it is within 0.5% of the tagged value.

**Headline result: 44/44 (100%)** of the figures with a complete answer in the tags were correct, across ten companies ([eval/report.md](eval/report.md), prompt version v3, evaluated 2026-12-04). Figures with no matching tag, or with possibly incomplete debt tags, are not counted. In two of the latter, ASML and STMicroelectronics debt, the extracted value differs from the partial tags and matches the manual reference described below.

| prompt version (instructions to the model) | headline accuracy (tags) | manual reference accuracy | manual cases pending | report |
|---|---|---|---:|---|
| v1 (baseline) | 43/44 (98%) | 5/9 (56%) | 7 | [report_v1.md](eval/report_v1.md) |
| v2 | 44/44 (100%) | 5/8 (62%) | 8 | [report_v2.md](eval/report_v2.md) |
| v3 | 44/44 (100%) | 15/15 (100%) | 0 (1 not determinable) | [report.md](eval/report.md) |

The manual reference is a second check made by reading the reports by hand; 15 of its 16 cases are filled and all 15 match the extracted value; 1 is not determinable ([eval/manual_reference.yaml](eval/manual_reference.yaml)). The reference changed between these reports (the ASM International debt case went back to pending after v1, and the Nordic Semiconductor share count was corrected after v2, because the first manual value was the number of issued shares, and was changed to the number of outstanding shares after checking Note 23, Shares outstanding), so its columns are not a like-for-like comparison.

The case that is not determinable is ASM International's debt: the report states that the company is debt-free and discloses only the current lease liability of EUR 13.9 million and non-current lease obligations of EUR 19.6 million as undiscounted contractual obligations, with no carrying amount. The extracted EUR 33.5 million is therefore an upper bound, under 0.15% of ASM International's enterprise value. 7 of the 15 values were filled in by hand after prompt v3 was frozen and v3 matched all 7; the companies were still part of earlier tuning on other metrics, so this is not a hold-out test.

What the result does **not** prove:

- The 44/44 result is in-sample: the prompt was tuned on the same cases it is measured on. The [hold-out test](#hold-out-test) below is out-of-sample but small (3 companies, 17 checked figures).
- The sample is small.
- The headline includes only 1 shares case and 4 debt cases.
- Passing the quote check shows that a number is printed in the report, not that it is the right line or year.

## Hold-out test
Three companies not used in tuning, Carlsberg (beverages), Neste (energy) and UPM (forest industry), were run once with prompt v3 frozen; the repository tag `pre-holdout` marks the frozen state. They were chosen before any extraction, on the availability of an English ESEF report on filings.xbrl.org and on the author's familiarity with the companies, not on how their reports read. The located text was inspected for layout only and nothing was changed.

- **Tags:** 11/11 figures with a complete tag reference were correct (revenue, EBIT, depreciation and amortisation, cash). Carlsberg's EBIT has no tag reference and is not counted.
- **Quote check:** all 22 extracted components passed.
- **Read by hand:** 5 of the 6 figures for shares and debt matched. The miss is UPM's debt: the model returned EUR 3,794 million, the balance sheet total including derivatives (EUR 114 million); the hand-read reference, fixed before the hold-out report was opened, excludes derivatives (EUR 3,680 million). It is a definition difference, about 0.7% of UPM's enterprise value (EUR 114 million of about EUR 16,150 million; the enterprise value is the market capitalisation of EUR 13,072 million on p. 256 plus debt of EUR 3,794 million on p. 301 less cash of EUR 715 million on p. 261), not a misread number.

The full results are in [eval/holdout_report.md](eval/holdout_report.md).

## What it does not do
- **Only a small independent test.** Versions v2 and v3 were tuned on the cases they are measured on, so the 44/44 result is in-sample. The [hold-out test](#hold-out-test) is out-of-sample but small (3 companies, 17 checked figures).
- **Manual check has one gap.** ASM International's debt cannot be determined exactly from the report.
- **Debt is a chosen definition.** It means borrowings plus lease liabilities wherever disclosed. For ASM International the non-current lease part comes from a table of future contractual payments, treated here as undiscounted (not reduced to today's value), and cannot be verified against a balance sheet line.
- **Cash is narrow.** Net debt (debt minus cash) subtracts cash and cash equivalents only, not short-term investments or deposits.
- **Few peers.** Only the equipment group has more than one company, so it is the only group with its own median; the other median covers all companies.
- **Share prices come from outside the reports.** They are fetched from Yahoo Finance's unofficial chart endpoint, which can change without notice, and exchange rates from Norges Bank. The prices for ASM International and BE Semi are cross-checked against their annual reports. Sources are in [data/market.csv](data/market.csv).
- **No forecasts.** It uses reported figures of the last financial year and share prices at the market data date.
- **Narrow coverage.** Only companies that report under IFRS (international accounting rules), in English, with a report on filings.xbrl.org, are covered.

## Skills shown
**Finance**

- Comparable-company valuation with EV/Sales, EV/EBITDA and EV/EBIT ([examples/comps.xlsx](examples/comps.xlsx)).
- Enterprise value that includes lease liabilities in debt.
- Multiples written as Excel formulas that can be inspected.
- Currency conversion between share price and reporting currency (Nordic Semiconductor: NOK price, USD report).
- Share counts that exclude treasury shares (shares the company holds itself).

**Data and AI**

- Extraction of figures from report text with a language model, each with a quote and section number.
- Automatic checking of every figure against its quote ([verify.py](src/comps_agent/verify.py)).
- Evaluation against an answer key the model does not see ([eval/](eval/)).
- Caching of model responses so that repeated runs reuse them ([llm.py](src/comps_agent/llm.py)).
- Tests without network or model calls ([tests/](tests/)), run with a code style check on every push ([ci.yml](.github/workflows/ci.yml)).

## Glossary
- **ESEF:** European Single Electronic Format, the required format for annual reports of companies listed on regulated markets in the EU.
- **iXBRL:** computer-readable tags embedded in a report that a person can also read.
- **EV:** enterprise value; market value of the shares plus debt minus cash.
- **EBITDA:** earnings before interest, taxes, depreciation and amortisation; here operating profit plus depreciation and amortisation.
- **EBIT:** earnings before interest and taxes; here the reported operating profit.
- **comps:** comparable-company valuation; valuing a company against similar listed ones.
- **LLM:** large language model, the kind of AI model that reads the report text here.
- **lease liabilities:** the amount a company owes for assets it rents, such as buildings.
- **in-sample:** measured on the same cases that were used to improve the method.
- **hold-out:** companies kept out of tuning and tested once at the end.
- **equipment:** a subgroup label in the example table; makers of semiconductor manufacturing equipment.
- **fabless:** a subgroup label in the example table; a company that designs chips but has them made by others.
- **idm:** a subgroup label in the example table; a company that designs and manufactures its own chips.

## Technical details
<details>
<summary>Pipeline, design decisions and how to run</summary>

### Pipeline
The LLM provider (`anthropic`) and model (`claude-sonnet-5-5`) are set in [config/llm.yaml](config/llm.yaml). The modules are in [src/comps_agent/](src/comps_agent/).

1. `fetch.py`: downloads the pinned ESEF/iXBRL annual reports from filings.xbrl.org.
2. `prepare.py`: keeps the visible report text, with the iXBRL tags stripped.
3. `locate.py`: finds the sections likely to hold each metric.
4. `extract.py`: extracts the six metrics with the LLM, through `llm.py`.
5. `verify.py`: checks each number against its quote and the cited section.
6. `prices.py`: fetches closing prices and the NOK/USD rate into `data/market.csv`.
7. `comps.py`: builds the comps workbook.
8. `memo.py`: writes the memo.

The evaluation is in [eval/run_eval.py](eval/run_eval.py), with the accepted tags per metric in [eval/tag_map.yaml](eval/tag_map.yaml). The hold-out evaluation is in [eval/run_holdout.py](eval/run_holdout.py); it reuses the same scoring and tag map.

### Design decisions
- The LLM never does arithmetic: it returns components and code sums them.
- Values are stored as printed, together with their scale.
- Every number must appear in its quote, and the quote in the cited section; failures are marked, not dropped.
- Multiples in the workbook are Excel formulas.
- The memo is generated by code from the workbook and `data/market.csv`.
- LLM responses are cached on disk, keyed by a hash of provider, model and prompt.
- Tests make no network or LLM calls.

### How to run

Requires [uv](https://docs.astral.sh/uv/), Python 3.12 and, for the `comps` step, LibreOffice (`soffice` on the PATH) to store the formula results. Set `ANTHROPIC_API_KEY` in the environment before `extract`.

```sh
uv sync

uv run comps-agent fetch
uv run comps-agent prepare
uv run comps-agent locate

# extract and verify take one company at a time
for company in asml asm_international be_semi nordic_semiconductor stmicroelectronics \
               kone metso konecranes valmet iss; do
  uv run comps-agent extract "$company"
  uv run comps-agent verify "$company"
done

uv run comps-agent prices --date 2025-12-31   # writes data/market.csv
uv run comps-agent comps   # writes output/comps.xlsx
uv run comps-agent memo    # writes output/memo.md
```

The first five companies in the loop are the demo set used in the workbook; the other five are used only in the evaluation. The hold-out companies carlsberg, neste and upm are processed the same way (fetch, prepare and locate already include them; run extract and verify for each one) and are used only by `make eval-holdout`.

```sh
make test   # unit tests
make lint   # ruff
make eval   # needs verified output for all ten companies; overwrites eval/report.md
make eval-holdout   # needs verified output for carlsberg, neste and upm; writes eval/holdout_report.md
```

Companies and pinned filings are listed in [config/](config/).

- `comps` reads [data/market.csv](data/market.csv), which `prices` writes for the companies in [config/tickers.yaml](config/tickers.yaml): one row per demo company, with the columns `company`, `price`, `currency`, `fx_to_reporting` (converts the price currency into the reporting currency), `date` and `source`.
- `data/raw`, `data/prepared`, `data/located`, `data/extracted`, `data/verified`, `data/cache` and `output` are not committed, so running `extract` uses API credits.
- The model and provider come from [config/llm.yaml](config/llm.yaml).

</details>

## Related work

- [FinTagging](https://arxiv.org/abs/2505.20650): benchmark for XBRL tagging with language models, based on SEC 10-K filings (US-GAAP).
- [HiFi-KPI](https://arxiv.org/abs/2502.15411): dataset for extracting key figures from SEC earnings filings, linked to iXBRL taxonomies.
- [comps-analysis skill](https://github.com/anthropics/financial-services) (Apache-2.0): instructions for building comps workbooks in Excel.

This project works on European ESEF/IFRS annual reports, uses the companies' own tags as an answer key and verifies every number against its quote.
