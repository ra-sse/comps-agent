# Hold-out evaluation

- date: 2026-12-04
- provider: anthropic
- model: claude-sonnet-5-5
- prompt version: v3

Companies in the hold-out group only. Scoring is the same as in the main report: accuracy counts only cases with a full tag reference (tolerance ±0.5%). Unit errors are values off by a factor of 1,000 or 1,000,000. Citation validity is the share of extracted components that passed verification. Coverage is the share of metrics with a non-empty extraction.

**Hold-out accuracy: 11/11 (100%)**

Unit errors: 0. Citation validity: 22/22 (100%). Coverage: 18/18 (100%).

## Per metric

| metric | accuracy | unit errors | citation validity | coverage |
| --- | --- | --- | --- | --- |
| revenue | 3/3 (100%) | 0 | 3/3 (100%) | 3/3 (100%) |
| ebit | 2/2 (100%) | 0 | 3/3 (100%) | 3/3 (100%) |
| depreciation_amortisation | 3/3 (100%) | 0 | 3/3 (100%) | 3/3 (100%) |
| cash | 3/3 (100%) | 0 | 3/3 (100%) | 3/3 (100%) |
| debt | n/a | 0 | 6/6 (100%) | 3/3 (100%) |
| shares | n/a | 0 | 4/4 (100%) | 3/3 (100%) |

## Per company

| company | accuracy | unit errors | citation validity | coverage |
| --- | --- | --- | --- | --- |
| carlsberg | 3/3 (100%) | 0 | 7/7 (100%) | 6/6 (100%) |
| neste | 4/4 (100%) | 0 | 7/7 (100%) | 6/6 (100%) |
| upm | 4/4 (100%) | 0 | 8/8 (100%) | 6/6 (100%) |

## Debt with a partial reference (not counted)

Borrowings or lease liabilities are not tagged, so the reference may be incomplete.

| company | metric | extracted | reference | concept | result |
| --- | --- | --- | --- | --- | --- |
| carlsberg | debt | 70,623,000,000 | 70,623,000,000 | ifrs-full:LongtermBorrowings + ifrs-full:ShorttermBorrowings | correct |
| upm | debt | 3,794,000,000 | 3,794,000,000 | ifrs-full:LongtermBorrowings + ifrs-full:CurrentBorrowingsAndCurrentPortionOfNoncurrentBorrowings | correct |

## Wrong cases

| company | metric | extracted | reference | concept | result |
| --- | --- | --- | --- | --- | --- |

## No reference (not counted)

| company | metric | extracted | reason |
| --- | --- | --- | --- |
| carlsberg | ebit | 13,356,000,000 | no accepted ifrs-full concept tagged |
| carlsberg | shares | 132,172,000 | no accepted ifrs-full concept tagged |
| neste | debt | 5,183,000,000 | no accepted ifrs-full concept tagged |
| neste | shares | 768,274,059 | no accepted ifrs-full concept tagged |
| upm | shares | 527,324,046 | no accepted ifrs-full concept tagged |

## All cases

| company | metric | extracted | reference | concept | result |
| --- | --- | --- | --- | --- | --- |
| carlsberg | revenue | 89,095,000,000 | 89,095,000,000 | ifrs-full:Revenue | correct |
| carlsberg | ebit | 13,356,000,000 | – | – | no_reference |
| carlsberg | depreciation_amortisation | 5,428,000,000 | 5,428,000,000 | ifrs-full:AdjustmentsForDepreciationAndAmortisationExpenseAndImpairmentLossReversalOfImpairmentLossRecognisedInProfitOrLoss | correct |
| carlsberg | cash | 9,585,000,000 | 9,585,000,000 | ifrs-full:CashAndCashEquivalents | correct |
| carlsberg | debt | 70,623,000,000 | 70,623,000,000 | ifrs-full:LongtermBorrowings + ifrs-full:ShorttermBorrowings | correct |
| carlsberg | shares | 132,172,000 | – | – | no_reference |
| neste | revenue | 19,016,000,000 | 19,016,000,000 | ifrs-full:Revenue | correct |
| neste | ebit | 503,000,000 | 503,000,000 | ifrs-full:ProfitLossFromOperatingActivities | correct |
| neste | depreciation_amortisation | 934,000,000 | 934,000,000 | ifrs-full:AdjustmentsForDepreciationAndAmortisationExpenseAndImpairmentLossReversalOfImpairmentLossRecognisedInProfitOrLoss | correct |
| neste | cash | 1,367,000,000 | 1,367,000,000 | ifrs-full:CashAndCashEquivalents | correct |
| neste | debt | 5,183,000,000 | – | – | no_reference |
| neste | shares | 768,274,059 | – | – | no_reference |
| upm | revenue | 9,656,000,000 | 9,656,000,000 | ifrs-full:RevenueFromContractsWithCustomers | correct |
| upm | ebit | 749,000,000 | 749,000,000 | ifrs-full:ProfitLossFromOperatingActivities | correct |
| upm | depreciation_amortisation | 594,000,000 | 594,000,000 | ifrs-full:AdjustmentsForDepreciationAndAmortisationExpense | correct |
| upm | cash | 715,000,000 | 715,000,000 | ifrs-full:CashAndCashEquivalents | correct |
| upm | debt | 3,794,000,000 | 3,794,000,000 | ifrs-full:LongtermBorrowings + ifrs-full:CurrentBorrowingsAndCurrentPortionOfNoncurrentBorrowings | correct |
| upm | shares | 527,324,046 | – | – | no_reference |

## Manual reference (not in the hold-out accuracy)

Values read by hand from the reports (eval/holdout_manual_reference.yaml), compared as absolute values with ±0.5% tolerance.

**Manual reference accuracy: 5/6 (83%)** (0 not filled)

| company | metric | extracted | manual | result | source |
| --- | --- | --- | --- | --- | --- |
| carlsberg | shares | 132,172,000 | 132,172,074 | correct | p. 43 (issued 132,656,806 less treasury 484,732; p. 133 treasury table) |
| neste | shares | 768,274,059 | 768,274,059 | correct | p. 193 (issued 769,211,058 less treasury 936,999) |
| upm | shares | 527,324,046 | 527,324,046 | correct | p. 254 (total 527,735,699 less treasury 411,653; p. 256 market cap uses shares excluding treasury) |
| carlsberg | debt | 70,623,000,000 | 70,623,000,000 | correct | p. 138, section 4.7.1 (gross financial debt: non-current 61,452 + current 9,171 DKKm; lease liabilities 2,303 + 610 included) |
| neste | debt | 5,183,000,000 | 5,183,000,000 | correct | p. 194, note 21 (interest-bearing non-current 4,713 + current 470 MEUR; lease liabilities 740 + 205 included) |
| upm | debt | 3,794,000,000 | 3,680,000,000 | wrong | p. 301, note 5.2 (non-current debt 3,638 less derivatives 111 + current debt 156 less derivatives 3; lease liabilities 684 + 88 included; reported total debt 3,794 includes derivatives 114) |
