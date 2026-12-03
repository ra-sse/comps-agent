# Comparable-company valuation, share prices as of 2025-12-30, 2025-12-31

Money is in millions of each company's reporting currency.

| company | subgroup | EV | EV/Sales | EV/EBITDA | EV/EBIT |
|---|---|---:|---:|---:|---:|
| ASML | equipment | EUR 346,850.1 | 10.6x | 25.7x | 28.8x |
| ASM International | equipment | EUR 24,307.7 | 7.7x | 20.6x | 25.9x |
| BE Semi | equipment | EUR 10,752.2 | 18.2x | 52.0x | 62.1x |
| Nordic Semiconductor | fabless | USD 2,481.9 | 3.7x | 37.5x | 107.0x |
| STMicroelectronics | idm | USD 22,551.6 | 1.9x | 9.2x | 70.5x |
| median (all) |  |  | 7.7x | 25.7x | 62.1x |
| mean (all) |  |  | 8.4x | 29.0x | 58.9x |
| median (equipment) |  |  | 10.6x | 25.7x | 28.8x |
| mean (equipment) |  |  | 12.2x | 32.8x | 38.9x |

## Sources (section ids of the annual report)
- ASML: revenue s0180; ebit s0180; depreciation_amortisation s0182; cash s0181; debt s0181, s0195; shares s0207
- ASM International: revenue s0106; ebit s0106; depreciation_amortisation s0131; cash s0106; debt s0126, s0128; shares s0123
- BE Semi: revenue s0128; ebit s0128; depreciation_amortisation s0128; cash s0127; debt s0127; shares s0107
- Nordic Semiconductor: revenue s0067; ebit s0067; depreciation_amortisation s0068; cash s0068; debt s0068; shares s0083
- STMicroelectronics: revenue s0144; ebit s0144; depreciation_amortisation s0145; cash s0144; debt s0144, s0145, s0164; shares s0137

## Checks
All extracted inputs passed quote verification: each number appears in the quoted report text.

Share prices are fetched with the prices command from external sources listed in data/market.csv; they and the exchange rates are not verified against the annual reports, except that the share prices of ASM International and BE Semi are cross-checked against them.

## Limitations
- The valuation date applies only to the share prices (market data date in the title); all other figures are from the annual report at the financial year end.
- Net debt is debt including lease liabilities minus cash and cash equivalents only; short-term investments and deposits are not counted.
- A subgroup with one company has no median.
- EV/EBIT is high where EBIT is depressed, so read it together with EV/EBITDA and EV/Sales.
- Multiples use reported figures of the last financial year, not forecasts.
