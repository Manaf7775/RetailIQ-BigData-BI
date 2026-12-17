# Data quality, overlap and integration report

Build `00c586d7649e`, generated 2026-12-17T07:10:58+00:00. All counts below are reproduced by `python run_pipeline.py`.

## 1. Row accounting (mutually exclusive categories)

| Category | Rows |
|---|---|
| Raw source rows (both worksheets) | 1,067,371 |
| Accepted into Silver and Gold | 1,044,842 |
| Overlap copies excluded (linked to retained twin) | 22,523 |
| Quarantined (failed at least one rule) | 6 |
| Check: raw = accepted + overlap + quarantined | True ; every line_id in exactly one category: True |

## 2. Source profile (all physical rows, before exclusions)

| Measure | Value |
|---|---|
| Rows per sheet | Year 2009-2010: 525,461, Year 2010-2011: 541,910 |
| Date range | 2009-12-01 07:45:00 to 2011-12-09 12:50:00 |
| Country labels | 43 (of which non-specific lines: 817) |
| Distinct invoices / stock codes | 53,628 / 5,304 |
| Missing customer ID | 243,007 lines (22.8%) |
| Missing description | 4,382 lines |
| Exact repeat rows after the first (all sheets) | 34,335; within sheets: Year 2009-2010: 6,865, Year 2010-2011: 5,268 |
| Credit-note lines (prefix C) | 19,494; of which positive quantity: 1 |
| Negative quantity without C prefix | 3,457 (all with zero price: 3,457) |
| Zero-price lines | 6,202 |
| Negative-price lines | 5 |
| Lines with \|quantity\| ≥ 10,000 | 15 |
| Prices not a multiple of £0.001 | 0 |
| Stock codes with several descriptions | 1,214 |
| Invoices with two timestamps in one sheet | 84 (spanning a minute boundary) |
| Invoices with more than one country / customer | 0 / 0 |
| Lines by line type | merchandise: 1,061,459, postage_carriage: 3,850, manual: 1,426, discount: 177, fees_charges: 161, samples: 104, gift_voucher: 101, adjustment: 76, test: 17 |

**Why a valid credit has a negative quantity.** A credit note reverses goods or charges: the unit price stays positive and the quantity is negative, so the line value is negative and reduces net value. Negative-quantity lines without a C prefix all have zero price (stock write-offs) and change no monetary KPI. Zero-price lines are kept: they are recorded lines, they add nothing to value, and they do not count as positive invoices.

## 3. Validation rules (failures counted per rule; one line can fail several)

| rule | failures | description |
|---|---|---|
| missing_invoice | 0 | Invoice number is empty. |
| missing_stock_code | 0 | Stock code is empty. |
| missing_country | 0 | Country label is empty. |
| invalid_timestamp | 0 | Invoice timestamp cannot be parsed. |
| invalid_quantity | 0 | Quantity missing, zero or not a whole number. |
| missing_unit_price | 0 | Unit price missing or not numeric. |
| negative_unit_price | 5 | Unit price below zero; not a sales or credit line. |
| bad_debt_adjustment | 6 | Invoice prefix A / stock code B ('Adjust bad debt'): accounting write-off, outside booked-invoice scope. |
| no_fx_within_7_days | 0 | No valid ECB observation on or up to 7 days before the invoice date. |

Quarantined lines:

| line_id | invoice | stock_code | unit_price_gbp | rejection_reasons |
|---|---|---|---|---|
| Year 2009-2010|179405 | A506401 | B | -53594.36 | negative_unit_price;bad_debt_adjustment |
| Year 2009-2010|276276 | A516228 | B | -44031.79 | negative_unit_price;bad_debt_adjustment |
| Year 2009-2010|403474 | A528059 | B | -38925.87 | negative_unit_price;bad_debt_adjustment |
| Year 2010-2011|299984 | A563185 | B | 11062.06 | bad_debt_adjustment |
| Year 2010-2011|299985 | A563186 | B | -11062.06 | negative_unit_price;bad_debt_adjustment |
| Year 2010-2011|299986 | A563187 | B | -11062.06 | negative_unit_price;bad_debt_adjustment |

**Decision.** All six "Adjust bad debt" lines (invoice prefix A, stock code B) are accounting write-offs, not invoice bookings. The original rule quarantined only the five with a negative price and let the positive £11,062.06 line into gross value. All six are now quarantined (net effect −€12,622.88, August 2011, United Kingdom).

## 4. Cross-sheet overlap

Method (`src/retailiq/overlap.py`): the overlap window is the intersection of the two sheets' timestamp ranges. Within it, every row gets a key from all eight original fields using the original cell type and value, with empty cells as NULL; identical keys inside one sheet are numbered 1, 2, … by source row, and occurrence *n* in one sheet is paired only with occurrence *n* in the other. Only paired rows in the non-precedence sheet are excluded.

| Evidence | Value |
|---|---|
| Window | 2010-12-01 08:26:00 to 2010-12-09 20:01:00 |
| Rows in window | Year 2009-2010: 22,523, Year 2010-2011: 22,523 |
| Source rows | Year 2009-2010: 502,940–525,462, Year 2010-2011: 2–22,524 |
| Typed, null-safe pairs | 22,523 |
| Extra pairs only after trimming/type normalisation | 0 |
| Keys only in one sheet | 0 / 0 |
| Keys with unequal multiplicity | 0 |
| Legitimate repeats inside the window (per sheet) | Year 2009-2010: 321, Year 2010-2011: 321 |
| Multiplicity distribution (lines per key) | {'1': 21906, '2': 273, '3': 22, '5': 1} |
| Unmatched rows | {'Year 2009-2010': 0, 'Year 2010-2011': 0} |
| Rows identical at the same position | 18,972 (order differs within identical timestamps) |
| Invoices: per sheet / common / identical line sets | {'Year 2009-2010': 1088, 'Year 2010-2011': 1088, 'common': 1088, 'identical_line_multisets': 1088} |
| Net GBP in window per sheet | {'Year 2009-2010': 377488.45, 'Year 2010-2011': 377488.45} |
| Country totals equal | True (18 countries) |

**Policy.** The two sheets are December–November years that each run nine days into the next December. The sheet whose year starts in December 2010 ("Year 2010-2011") is authoritative for 1–9 December 2010; each paired copy in "Year 2009-2010" is excluded and stored in `data/quarantine/overlap_excluded.parquet` with `counterpart_line_id`. Because the copies are identical, totals do not depend on which sheet is retained. No date range is deleted wholesale and no fixed amount is subtracted; unmatched or changed lines would have been retained and reported (there are none).

### Sensitivity scenarios

| scenario | lines | gross_eur | credit_eur | net_eur | positive_invoices | credit_share | note |
|---|---|---|---|---|---|---|---|
| A_original_baseline | 1,067,366 | €24,280,285.68 | €1,774,732.47 | €22,505,553.21 | 40078 | 7.31% | No overlap handling; negative-price lines quarantined (original rule). |
| B_overlap_only | 1,044,843 | €23,760,113.55 | €1,702,224.01 | €22,057,889.54 | 40078 | 7.16% | Paired cross-sheet copies excluded; original quarantine rule. |
| C_adopted_policy | 1,044,842 | €23,747,490.67 | €1,702,224.01 | €22,045,266.66 | 40077 | 7.17% | Adopted: paired copies excluded and all six bad-debt adjustment lines quarantined. |
| D_blanket_distinct_rejected | 1,033,031 | €23,693,515.09 | €1,698,475.60 | €21,995,039.49 | 40078 | 7.17% | Rejected alternative: DISTINCT on all fields also deletes legitimate repeated lines inside one sheet. |

The evidence is unambiguous, so scenario C is used. Scenario D shows why DISTINCT is wrong: it deletes legitimate repeated lines inside a single sheet as well.

## 5. Before and after (original baseline vs final build)

| Measure | Original baseline (superseded) | Final build |
|---|---|---|
| Net booked value | €22.51M | €22.05M |
| Gross positive value | €24.28M | €23.75M |
| Credit value | €1.77M | €1.70M |
| Credit share | 7.31% | 7.17% |
| Positive invoices | 40,078 | 40,077 |
| Accepted lines | 1,067,366 | 1,044,842 |
| December 2010 net | €1.33M | €0.89M |
| UK share of net | 85.1% | 84.9% |
| Spain credit share | 15.82% | 15.94% |
| UK credit share | 7.48% | 7.31% |
| Top 5 market ranking | UK > EIRE > Netherlands > Germany > France | UK > EIRE > Netherlands > Germany > France |

Months changed: December 2010 (−€447,663.67, duplicate copies; mostly United Kingdom) and August 2011 (−€12,622.88, bad-debt write-off). The market ranking and the November pattern are unchanged. The recommendation changed: the credit review now starts with manual and fee credits because the line-type analysis showed only about half of credits are merchandise.

## 6. ECB rates and FX matching

| Check | Result |
|---|---|
| Series key | EXR.D.GBP.EUR.SP00.A |
| Direction metadata | {'CURRENCY': ['GBP'], 'CURRENCY_DENOM': ['EUR'], 'UNIT': ['GBP'], 'UNIT_MULT': ['0'], 'FREQ': ['D']} (pounds per one euro, so EUR = GBP ÷ rate) |
| Observations / valid / rejected | 533 / 527 / 6 |
| Rejected observations | 2009-12-25 (H, missing_value), 2010-01-01 (H, missing_value), 2010-04-02 (H, missing_value), 2010-04-05 (H, missing_value), 2011-04-22 (H, missing_value), 2011-04-25 (H, missing_value) |
| Valid range and rate range | 2009-11-25 to 2011-12-09; 0.8104 to 0.91155 |
| Unique dates, positive values, weekend observations | enforced; enforced; 0 |
| Largest gap between valid observations | 5 days |
| Lines matched / unmatched | 1,044,842 / 0 |
| Same-day / earlier observation | 907,909 / 136,933 |
| Lag distribution (days: lines) | {'0': 907909, '1': 402, '2': 136531} |
| Same-day matches timed before 13:15 UK publication | 418,878 |
| Independent DuckDB ASOF JOIN agreement | 0 disagreements |

Unit tests cover weekends, holidays without a value, invalid and non-positive rates, duplicate dates, a future observation and a gap beyond the 7-day tolerance (`tests/test_units.py`).

**Limits of same-day retrospective rates.** The ECB publishes reference rates around 14:15 CET. Lines timed earlier on the same day use a rate that did not yet exist; this is acceptable for retrospective reporting but not for a real-time view. Workbook timestamps carry no time zone and are assumed to be UK local time.

## 7. Gold integrity

| check | result |
|---|---|
| fact_rows | 1044842 |
| fact_line_id_duplicates | 0 |
| dim_date_rows | 739 |
| dim_date_duplicate_keys | 0 |
| dim_date_orphan_fact_rows | 0 |
| dim_country_rows | 43 |
| dim_country_duplicate_keys | 0 |
| dim_country_orphan_fact_rows | 0 |
| dim_product_rows | 5303 |
| dim_product_duplicate_keys | 0 |
| dim_product_orphan_fact_rows | 0 |
| dim_customer_rows | 5943 |
| dim_customer_duplicate_keys | 0 |
| dim_customer_orphan_fact_rows | 0 |
| fx_rate_after_invoice_date | 0 |
| fx_lag_over_tolerance | 0 |
| joined_rows_equal_fact_rows | True |
| mart_lines_equal_fact_rows | True |
| invoices_in_multiple_market_months | 0 |
| mart_net_minus_fact_net_eur | -2.2724270820617676e-07 |

Independent SQL check (`sql/independent_check.sql`, Silver only): passed = True; groups only in check / only in Gold: 0 / 0; max absolute market-month difference: net €3.4e-08, gross €3.4e-08, credit €1.2e-10; exact GBP difference 0.0. Declared tolerance €0.01.
