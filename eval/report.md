# Extraction evaluation

- date: 2026-12-04
- provider: anthropic
- model: claude-sonnet-5-5
- prompt version: v3

Accuracy counts only cases with a full reference (tolerance ±0.5%). Unit errors are values off by a factor of 1,000 or 1,000,000. Citation validity is the share of extracted components that passed verification. Coverage is the share of metrics with a non-empty extraction.

**Headline accuracy: 44/44 (100%)**

## Per metric

| metric | accuracy | unit errors | citation validity | coverage |
| --- | --- | --- | --- | --- |
| revenue | 10/10 (100%) | 0 | 10/10 (100%) | 10/10 (100%) |
| ebit | 10/10 (100%) | 0 | 10/10 (100%) | 10/10 (100%) |
| depreciation_amortisation | 9/9 (100%) | 0 | 10/10 (100%) | 10/10 (100%) |
| cash | 10/10 (100%) | 0 | 10/10 (100%) | 10/10 (100%) |
| debt | 4/4 (100%) | 0 | 29/29 (100%) | 10/10 (100%) |
| shares | 1/1 (100%) | 0 | 12/12 (100%) | 10/10 (100%) |

## Per company

| company | accuracy | unit errors | citation validity | coverage |
| --- | --- | --- | --- | --- |
| asm_international | 3/3 (100%) | 0 | 7/7 (100%) | 6/6 (100%) |
| asml | 5/5 (100%) | 0 | 9/9 (100%) | 6/6 (100%) |
| be_semi | 5/5 (100%) | 0 | 8/8 (100%) | 6/6 (100%) |
| iss | 4/4 (100%) | 0 | 8/8 (100%) | 6/6 (100%) |
| kone | 4/4 (100%) | 0 | 8/8 (100%) | 6/6 (100%) |
| konecranes | 4/4 (100%) | 0 | 7/7 (100%) | 6/6 (100%) |
| metso | 5/5 (100%) | 0 | 9/9 (100%) | 6/6 (100%) |
| nordic_semiconductor | 5/5 (100%) | 0 | 8/8 (100%) | 6/6 (100%) |
| stmicroelectronics | 4/4 (100%) | 0 | 8/8 (100%) | 6/6 (100%) |
| valmet | 5/5 (100%) | 0 | 9/9 (100%) | 6/6 (100%) |

## Debt with a partial reference (not in the headline)

Borrowings or lease liabilities are not tagged, so the reference may be incomplete.
Here the tag reference covers borrowings only (leases are not tagged), so differences are expected; the manual reference below checks the full definition.

| company | metric | extracted | reference | concept | result |
| --- | --- | --- | --- | --- | --- |
| asml | debt | 4,642,300,000 | 4,390,900,000 | ifrs-full:LongtermBorrowings + ifrs-full:CurrentPortionOfLongtermBorrowings | differs |
| stmicroelectronics | debt | 2,334,000,000 | 2,010,000,000 | ifrs-full:LongtermBorrowings + ifrs-full:CurrentBorrowingsAndCurrentPortionOfNoncurrentBorrowings | differs |
| konecranes | debt | 469,900,000 | 469,900,000 | ifrs-full:LongtermBorrowings + ifrs-full:ShorttermBorrowings | correct |
| iss | debt | 15,077,000,000 | 15,077,000,000 | ifrs-full:LongtermBorrowings + ifrs-full:ShorttermBorrowings | correct |

## Wrong cases

| company | metric | extracted | reference | concept | result |
| --- | --- | --- | --- | --- | --- |

## No reference (not counted)

| company | metric | extracted | reason |
| --- | --- | --- | --- |
| asm_international | depreciation_amortisation | 239,600,000 | no accepted ifrs-full concept tagged |
| asm_international | debt | 33,500,000 | no accepted ifrs-full concept tagged |
| asm_international | shares | 48,881,549 | no accepted ifrs-full concept tagged |
| be_semi | shares | 79,281,785 | no accepted ifrs-full concept tagged |
| nordic_semiconductor | shares | 198,287,005 | no accepted ifrs-full concept tagged |
| stmicroelectronics | shares | 888,768,152 | no accepted ifrs-full concept tagged |
| kone | debt | 869,700,000 | no accepted ifrs-full concept tagged |
| kone | shares | 517,858,622 | no accepted ifrs-full concept tagged |
| metso | shares | 827,760,757 | no accepted ifrs-full concept tagged |
| konecranes | shares | 79,214,269 | no accepted ifrs-full concept tagged |
| valmet | shares | 184,232,430 | no accepted ifrs-full concept tagged |
| iss | shares | 161,432,938 | no accepted ifrs-full concept tagged |

## All cases

| company | metric | extracted | reference | concept | result |
| --- | --- | --- | --- | --- | --- |
| asml | revenue | 32,667,300,000 | 32,667,300,000 | ifrs-full:RevenueFromContractsWithCustomers | correct |
| asml | ebit | 12,054,000,000 | 12,054,000,000 | ifrs-full:ProfitLossFromOperatingActivities | correct |
| asml | depreciation_amortisation | 1,432,800,000 | 1,432,800,000 | ifrs-full:AdjustmentsForDepreciationAndAmortisationExpense | correct |
| asml | cash | 12,916,000,000 | 12,916,000,000 | ifrs-full:CashAndCashEquivalents | correct |
| asml | debt | 4,642,300,000 | 4,390,900,000 | ifrs-full:LongtermBorrowings + ifrs-full:CurrentPortionOfLongtermBorrowings | wrong |
| asml | shares | 385,417,665 | 385,400,000 | ifrs-full:NumberOfSharesOutstanding | correct |
| asm_international | revenue | 3,173,200,000 | 3,173,200,000 | ifrs-full:RevenueFromContractsWithCustomers | correct |
| asm_international | ebit | 938,000,000 | 938,000,000 | ifrs-full:ProfitLossFromOperatingActivities | correct |
| asm_international | depreciation_amortisation | 239,600,000 | – | – | no_reference |
| asm_international | cash | 1,026,900,000 | 1,026,900,000 | ifrs-full:CashAndCashEquivalents | correct |
| asm_international | debt | 33,500,000 | – | – | no_reference |
| asm_international | shares | 48,881,549 | – | – | no_reference |
| be_semi | revenue | 591,331,000 | 591,331,000 | ifrs-full:RevenueFromContractsWithCustomers | correct |
| be_semi | ebit | 173,056,000 | 173,056,000 | ifrs-full:ProfitLossFromOperatingActivities | correct |
| be_semi | depreciation_amortisation | 33,723,000 | 33,723,000 | ifrs-full:AdjustmentsForDepreciationAndAmortisationExpenseAndImpairmentLossReversalOfImpairmentLossRecognisedInProfitOrLoss | correct |
| be_semi | cash | 372,986,000 | 372,986,000 | ifrs-full:CashAndCashEquivalents | correct |
| be_semi | debt | 521,238,000 | 521,238,000 | ifrs-full:LongtermBorrowings + ifrs-full:ShorttermBorrowings + ifrs-full:CurrentPortionOfLongtermBorrowings + ifrs-full:NoncurrentLeaseLiabilities + ifrs-full:CurrentLeaseLiabilities | correct |
| be_semi | shares | 79,281,785 | – | – | no_reference |
| nordic_semiconductor | revenue | 667,619,000 | 667,619,000 | ifrs-full:Revenue | correct |
| nordic_semiconductor | ebit | 23,191,000 | 23,191,000 | ifrs-full:ProfitLossFromOperatingActivities | correct |
| nordic_semiconductor | depreciation_amortisation | 43,059,000 | 43,059,000 | ifrs-full:AdjustmentsForDepreciationAndAmortisationExpense | correct |
| nordic_semiconductor | cash | 307,402,000 | 307,402,000 | ifrs-full:CashAndCashEquivalents | correct |
| nordic_semiconductor | debt | 161,598,000 | 161,598,000 | ifrs-full:LongtermBorrowings + ifrs-full:NoncurrentLeaseLiabilities + ifrs-full:CurrentLeaseLiabilities | correct |
| nordic_semiconductor | shares | 198,287,005 | – | – | no_reference |
| stmicroelectronics | revenue | 11,800,000,000 | 11,800,000,000 | ifrs-full:Revenue | correct |
| stmicroelectronics | ebit | 320,000,000 | 320,000,000 | ifrs-full:ProfitLossFromOperatingActivities | correct |
| stmicroelectronics | depreciation_amortisation | 2,139,000,000 | 2,139,000,000 | ifrs-full:AdjustmentsForDepreciationAndAmortisationExpense | correct |
| stmicroelectronics | cash | 2,837,000,000 | 2,837,000,000 | ifrs-full:CashAndCashEquivalents | correct |
| stmicroelectronics | debt | 2,334,000,000 | 2,010,000,000 | ifrs-full:LongtermBorrowings + ifrs-full:CurrentBorrowingsAndCurrentPortionOfNoncurrentBorrowings | wrong |
| stmicroelectronics | shares | 888,768,152 | – | – | no_reference |
| kone | revenue | 11,245,200,000 | 11,245,200,000 | ifrs-full:Revenue | correct |
| kone | ebit | 1,336,200,000 | 1,336,200,000 | ifrs-full:ProfitLossFromOperatingActivities | correct |
| kone | depreciation_amortisation | 319,900,000 | 319,900,000 | ifrs-full:AdjustmentsForDepreciationAndAmortisationExpense | correct |
| kone | cash | 440,500,000 | 440,500,000 | ifrs-full:CashAndCashEquivalents | correct |
| kone | debt | 869,700,000 | – | – | no_reference |
| kone | shares | 517,858,622 | – | – | no_reference |
| metso | revenue | 5,240,000,000 | 5,240,000,000 | ifrs-full:Revenue | correct |
| metso | ebit | 735,000,000 | 735,000,000 | ifrs-full:ProfitLossFromOperatingActivities | correct |
| metso | depreciation_amortisation | 186,000,000 | 186,000,000 | ifrs-full:AdjustmentsForDepreciationAndAmortisationExpense | correct |
| metso | cash | 501,000,000 | 501,000,000 | ifrs-full:CashAndCashEquivalents | correct |
| metso | debt | 1,594,000,000 | 1,594,000,000 | ifrs-full:LongtermBorrowings + ifrs-full:ShorttermBorrowings + ifrs-full:NoncurrentLeaseLiabilities + ifrs-full:CurrentLeaseLiabilities | correct |
| metso | shares | 827,760,757 | – | – | no_reference |
| konecranes | revenue | 4,187,800,000 | 4,187,800,000 | ifrs-full:Revenue | correct |
| konecranes | ebit | 542,400,000 | 542,400,000 | ifrs-full:ProfitLossFromOperatingActivities | correct |
| konecranes | depreciation_amortisation | 136,400,000 | 136,400,000 | ifrs-full:AdjustmentsForDepreciationAndAmortisationExpenseAndImpairmentLossReversalOfImpairmentLossRecognisedInProfitOrLoss | correct |
| konecranes | cash | 631,900,000 | 631,900,000 | ifrs-full:CashAndCashEquivalents | correct |
| konecranes | debt | 469,900,000 | 469,900,000 | ifrs-full:LongtermBorrowings + ifrs-full:ShorttermBorrowings | correct |
| konecranes | shares | 79,214,269 | – | – | no_reference |
| valmet | revenue | 5,197,000,000 | 5,197,000,000 | ifrs-full:Revenue | correct |
| valmet | ebit | 438,000,000 | 438,000,000 | ifrs-full:ProfitLossFromOperatingActivities | correct |
| valmet | depreciation_amortisation | 209,000,000 | 209,000,000 | ifrs-full:AdjustmentsForDepreciationAndAmortisationExpense | correct |
| valmet | cash | 535,000,000 | 535,000,000 | ifrs-full:CashAndCashEquivalents | correct |
| valmet | debt | 1,461,000,000 | 1,461,000,000 | ifrs-full:LongtermBorrowings + ifrs-full:CurrentBorrowingsAndCurrentPortionOfNoncurrentBorrowings + ifrs-full:NoncurrentLeaseLiabilities + ifrs-full:CurrentLeaseLiabilities | correct |
| valmet | shares | 184,232,430 | – | – | no_reference |
| iss | revenue | 84,684,000,000 | 84,684,000,000 | ifrs-full:Revenue | correct |
| iss | ebit | 3,950,000,000 | 3,950,000,000 | ifrs-full:ProfitLossFromOperatingActivities | correct |
| iss | depreciation_amortisation | 1,555,000,000 | 1,555,000,000 | ifrs-full:AdjustmentsForDepreciationAndAmortisationExpense | correct |
| iss | cash | 1,729,000,000 | 1,729,000,000 | ifrs-full:CashAndCashEquivalents | correct |
| iss | debt | 15,077,000,000 | 15,077,000,000 | ifrs-full:LongtermBorrowings + ifrs-full:ShorttermBorrowings | correct |
| iss | shares | 161,432,938 | – | – | no_reference |

## Manual reference (not in the headline)

Values read by hand from the reports (eval/manual_reference.yaml), compared as absolute values with ±0.5% tolerance.

**Manual reference accuracy: 15/15 (100%)** (1 not determinable)

| company | metric | extracted | manual | result | source |
| --- | --- | --- | --- | --- | --- |
| asml | shares | 385,417,665 | 385,417,665 | correct | p. 84 (total issued 388,147,674 less treasury 2,730,009) |
| asm_international | shares | 48,881,549 | 48,881,549 | correct | p.46: 49,328,548 issued common shares minus 446,999 treasury shares; p.45 market capitalization based on 48,881,549 outstanding shares |
| be_semi | shares | 79,281,785 | 79,281,785 | correct | Shareholder Information: number of ordinary shares net of shares held in treasury at year end 79,281,785 (81,146,738 issued minus 1,864,953 treasury) |
| nordic_semiconductor | shares | 198,287,005 | 198,287,005 | correct | Note 23 Shares outstanding, closing balance 31.12.2025: shares issued 199,781,600, shares outstanding 198,287,005 (the earlier shareholder table total 199,781,600 is the issued count) |
| stmicroelectronics | shares | 888,768,152 | 888,768,150 | correct | Major shareholders table: total common shares 911,281,918 minus treasury shares 22,513,768 (ST Holding 250,704,754 + public 638,063,396) |
| kone | shares | 517,858,622 | 517,858,622 | correct | Board of Directors' Report, Shares and share capital: total shares 529,395,860 minus treasury shares 11,537,238 (market cap footnote confirms treasury shares are excluded) |
| metso | shares | 827,760,757 | 827,760,757 | correct | p. 179 (outstanding shares at end of year) |
| konecranes | shares | 79,214,269 | 79,214,269 | correct | p. 194 (total 79,221,906 less 7,637 held by Konecranes) |
| valmet | shares | 184,232,430 | 184,232,430 | correct | p. 151 (shares outstanding at end of the period) |
| iss | shares | 161,432,938 | 161,432,938 | correct | p. 142 (share capital 174,200,000 less treasury 12,767,062) |
| asm_international | debt | 33,500,000 | – | not determinable | not determinable exactly: report states debt-free, no borrowings (note 17); current lease liabilities 13.9 (note 15); non-current lease liabilities only as 19.6 in the contractual obligations table (undiscounted, MD&A), carrying amount not disclosed (within other liabilities 64.0); total at most 33.5 |
| stmicroelectronics | debt | 2,334,000,000 | 2,334,000,000 | correct | Statement of financial position, USD: interest-bearing loans and borrowings non-current 1,032 + current 978; note 7.6.14.2 lease financial liabilities 324 |
| asml | debt | 4,642,300,000 | 4,642,300,000 | correct | Balance sheet: long-term debt 2,709.0 + short-term borrowings and current portion 1,681.9; Note 14: lease liabilities current 60.8 + non-current 190.6 = 251.4 (presented within accrued and other liabilities) |
| kone | debt | 869,700,000 | 869,700,000 | correct | Balance sheet: loans and other interest-bearing liabilities, non-current 514.6 + current 355.1 MEUR (these include lease liabilities 314.4 + 141.1) |
| konecranes | debt | 469,900,000 | 469,900,000 | correct | note 27 (303.7 non-current + 166.2 current interest-bearing liabilities; lease liabilities 109.5 + 47.6 included) |
| iss | debt | 15,077,000,000 | 15,077,000,000 | correct | p. 144, note 4.2.1 (borrowings 15,077 DKKm; lease liabilities 2,308 included) |
