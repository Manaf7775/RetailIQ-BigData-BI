# Data dictionary

Generated from the Parquet schemas of build `00c586d7649e`. Row counts are from this build.

## `data/silver/invoice_lines.parquet`

Silver: every accepted line, typed, with FX and EUR value. Grain: one retained source line. Rows: **1,044,842**.

| column | type | description |
|---|---|---|
| line_id | string | Source line identifier: worksheet name + '|' + Excel row number (header = row 1). Primary key of the fact. |
| source_sheet | string | Workbook worksheet the line came from. |
| source_row | int64 | 1-based Excel row number in that worksheet. |
| invoice | string | Invoice number as text (degenerate dimension). Prefix C = credit note, A = bad-debt adjustment. |
| invoice_prefix | string | Letter prefix of the invoice number ('' for normal invoices). |
| stock_code | string | Product or service code as text, trimmed. |
| description | string | Product description, trimmed; null if empty in source. |
| quantity | int64 | Units; negative on credit notes and stock write-offs. |
| invoice_ts | timestamp[us] | Invoice timestamp as recorded (assumed UK local time). |
| invoice_date | timestamp[us] | Calendar date of invoice_ts. |
| unit_price_gbp | double | Unit price in GBP. |
| unit_price_milli_gbp | int64 | Unit price in thousandths of a pound (exact integer). |
| customer_id | int64 | Source customer number (pseudonymous identifier); null when missing. Private. |
| country | string | Country label as in source (e.g. EIRE, RSA, Unspecified). |
| fx_date | timestamp[us] | Date of the ECB observation used (on or before invoice date). |
| gbp_per_eur | double | ECB reference rate: pounds per one euro. |
| fx_lag_days | int16 | Days between invoice date and fx_date (0–7). |
| line_value_gbp | double | quantity × unit price, GBP. |
| line_value_eur | double | line_value_gbp ÷ gbp_per_eur. |
| line_type | string | merchandise, postage_carriage, fees_charges, manual, discount, adjustment, samples, gift_voucher or test. |

## `data/silver/fx_rates.parquet`

Silver: valid ECB observations (unique dates, positive values). Rows: **527**.

| column | type | description |
|---|---|---|
| fx_date | timestamp[us] | Date of the ECB observation used (on or before invoice date). |
| gbp_per_eur | double | ECB reference rate: pounds per one euro. |

## `data/quarantine/retail_rejected.parquet`

Quarantine: lines failing at least one validation rule, with all reasons and source coordinates. Rows: **6**.

| column | type | description |
|---|---|---|
| line_id | string | Source line identifier: worksheet name + '|' + Excel row number (header = row 1). Primary key of the fact. |
| source_sheet | string | Workbook worksheet the line came from. |
| source_row | int64 | 1-based Excel row number in that worksheet. |
| invoice | string | Invoice number as text (degenerate dimension). Prefix C = credit note, A = bad-debt adjustment. |
| invoice_prefix | string | Letter prefix of the invoice number ('' for normal invoices). |
| stock_code | string | Product or service code as text, trimmed. |
| description | string | Product description, trimmed; null if empty in source. |
| quantity_raw | double | Quantity as read (float) before validation. |
| invoice_ts | timestamp[us] | Invoice timestamp as recorded (assumed UK local time). |
| unit_price_gbp | double | Unit price in GBP. |
| customer_id | int64 | Source customer number (pseudonymous identifier); null when missing. Private. |
| country | string | Country label as in source (e.g. EIRE, RSA, Unspecified). |
| rejection_reasons | string | All failed rules, ';'-separated. |
| primary_reason | string | First failed rule in rule order. |

## `data/quarantine/overlap_excluded.parquet`

Overlap exclusions: paired cross-sheet copies, each linked to its retained twin. Rows: **22,523**.

| column | type | description |
|---|---|---|
| line_id | string | Source line identifier: worksheet name + '|' + Excel row number (header = row 1). Primary key of the fact. |
| source_sheet | string | Workbook worksheet the line came from. |
| source_row | int64 | 1-based Excel row number in that worksheet. |
| counterpart_line_id | string | line_id of the retained identical line in the precedence sheet. |
| counterpart_sheet | string | Sheet of the retained line. |
| counterpart_source_row | int64 | Row of the retained line. |
| occurrence | int64 | Occurrence number of this identical line within its sheet. |
| match_key_sha1 | string | SHA-1 of the typed eight-field match key. |
| exclusion_reason | string | cross_sheet_overlap_copy. |

## `data/quarantine/fx_rejected.parquet`

Rejected ECB observations (TARGET holidays without a value). Rows: **6**.

| column | type | description |
|---|---|---|
| fx_date | timestamp[us] | Date of the ECB observation used (on or before invoice date). |
| gbp_per_eur | double | ECB reference rate: pounds per one euro. |
| obs_status | string | ECB observation status (A normal, H holiday). |
| time_period_raw | string | ECB TIME_PERIOD as published. |
| obs_value_raw | string | ECB OBS_VALUE as published. |
| rejection_reason | string | Why the ECB observation was rejected. |

## `data/gold/fact_invoice_line.parquet`

Gold fact. Grain: one retained, validated source invoice line. Rows: **1,044,842**.

| column | type | description |
|---|---|---|
| line_id | string | Source line identifier: worksheet name + '|' + Excel row number (header = row 1). Primary key of the fact. |
| source_sheet | string | Workbook worksheet the line came from. |
| source_row | int64 | 1-based Excel row number in that worksheet. |
| invoice | string | Invoice number as text (degenerate dimension). Prefix C = credit note, A = bad-debt adjustment. |
| is_credit_note | bool | True when the invoice number starts with C. |
| date_key | int32 | YYYYMMDD integer key to dim_date. |
| country_key | int64 | Hashed surrogate key (48-bit) of the country label. |
| product_key | int64 | Hashed surrogate key (48-bit) of the stock code. |
| customer_key | int64 | Hashed surrogate key of customer_id; 0 = unknown customer. |
| quantity | int64 | Units; negative on credit notes and stock write-offs. |
| unit_price_gbp | double | Unit price in GBP. |
| line_value_milli_gbp | int64 | Exact line value in thousandths of a pound. |
| line_value_gbp | double | quantity × unit price, GBP. |
| fx_date | timestamp[us] | Date of the ECB observation used (on or before invoice date). |
| gbp_per_eur | double | ECB reference rate: pounds per one euro. |
| fx_lag_days | int16 | Days between invoice date and fx_date (0–7). |
| line_value_eur | double | line_value_gbp ÷ gbp_per_eur. |

## `data/gold/dim_date.parquet`

Gold calendar dimension, one row per day from the first to the last invoice date. Rows: **739**.

| column | type | description |
|---|---|---|
| date_key | int32 | YYYYMMDD integer key to dim_date. |
| date | timestamp[us] | Calendar date. |
| year | int16 | Calendar year. |
| quarter | int8 | Calendar quarter. |
| month | string | YYYY-MM. |
| month_number | int8 | 1–12. |
| month_name | string | Short month name. |
| weekday_name | string | Day name. |
| is_weekend | bool | Saturday or Sunday. |
| has_invoice_lines | bool | At least one retained line on this date. |
| month_is_complete | bool | False for months the source covers only partly (2011-12). |
| coverage_note | string | Text note for partial months. |

## `data/gold/dim_country.parquet`

Gold country dimension, one row per source country label (labels kept as published; display names added). Rows: **43**.

| column | type | description |
|---|---|---|
| country_key | int64 | Hashed surrogate key (48-bit) of the country label. |
| country_label | string | Country label as in source. |
| display_name | string | Readable label (e.g. 'Ireland (EIRE)'). |
| is_specific_market | bool | False for 'Unspecified' and 'European Community'. |

## `data/gold/dim_product.parquet`

Gold product dimension, Type 1: one row per stock code; description = most frequent non-empty label. Rows: **5,303**.

| column | type | description |
|---|---|---|
| product_key | int64 | Hashed surrogate key (48-bit) of the stock code. |
| stock_code | string | Product or service code as text, trimmed. |
| description | string | Product description, trimmed; null if empty in source. |
| description_variants | int32 | Number of distinct descriptions seen for the code. |
| line_type | string | merchandise, postage_carriage, fees_charges, manual, discount, adjustment, samples, gift_voucher or test. |
| is_merchandise | bool | line_type = merchandise. |

## `data/gold/dim_customer.parquet`

Gold customer dimension: pseudonymous key per customer number plus the unknown member (key 0). Private. Rows: **5,943**.

| column | type | description |
|---|---|---|
| customer_key | int64 | Hashed surrogate key of customer_id; 0 = unknown customer. |
| customer_id | int64 | Source customer number (pseudonymous identifier); null when missing. Private. |
| is_unknown | bool | True only for the unknown-customer member (key 0). |

## `data/gold/mart_market_month.parquet`

Reporting mart: one row per observed country and month. Feeds the dashboard. Rows: **594**.

| column | type | description |
|---|---|---|
| month | string | YYYY-MM. |
| country | string | Country label as in source (e.g. EIRE, RSA, Unspecified). |
| display_name | string | Readable label (e.g. 'Ireland (EIRE)'). |
| is_specific_market | bool | False for 'Unspecified' and 'European Community'. |
| month_is_complete | bool | False for months the source covers only partly (2011-12). |
| lines | int64 | Retained lines in the group. |
| positive_lines | int64 | Lines with value > 0. |
| credit_lines | int64 | Lines with value < 0. |
| gross_eur | double | Sum of positive line values (EUR). |
| credit_eur | double | Magnitude of negative line values (EUR). |
| net_eur | double | gross_eur − credit_eur. |
| positive_invoices | int64 | Distinct invoices with a positive line in the group. |
| credit_invoices | int64 | Distinct invoices with a negative line in the group. |
| credit_merchandise_eur | double | Credit EUR on merchandise lines. |
| credit_non_merchandise_eur | double | Credit EUR on service, fee, manual and other lines. |
| gross_gbp | double | Gross in GBP (exact). |
| credit_gbp | double | Credits in GBP (exact). |
| net_gbp | double | Net in GBP (exact). |
| unknown_customer_lines | int64 | Lines with customer_key 0. |

## `data/gold/mart_credit_drivers.parquet`

Reporting mart: credits by country and line type, whole coverage. Rows: **90**.

| column | type | description |
|---|---|---|
| country | string | Country label as in source (e.g. EIRE, RSA, Unspecified). |
| line_type | string | merchandise, postage_carriage, fees_charges, manual, discount, adjustment, samples, gift_voucher or test. |
| credit_lines | int64 | Lines with value < 0. |
| credit_invoices | int64 | Distinct invoices with a negative line in the group. |
| credit_eur | double | Magnitude of negative line values (EUR). |
| largest_single_credit_eur | double | Largest single credit line in the group (EUR). |

## Label and key choices

* **Country labels** are kept as published (EIRE, RSA, USA, Unspecified, European Community) so they trace to the source; `display_name` gives readable names. 'Unspecified' and 'European Community' are flagged `is_specific_market = False`.
* **Product descriptions** vary for the same stock code. The dimension keeps one representative label (most frequent non-empty description, ties alphabetical) as a Type 1 attribute; history of label changes is not kept because no question needs it.
* **Surrogate keys** are deterministic hashes of the natural key (48-bit), so they survive a refresh with new rows; a collision check runs on every build. Customer key 0 is the unknown member.
* **Customer identifiers** are pseudonymous numbers but still personal identifiers. They are kept only in Silver/Gold for integrity, never shown in the dashboard, deck or public source tree.
