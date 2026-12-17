# RetailIQ Power BI build kit

**Status (17 Dec 2026): editable handoff, not a validated report.** No Power BI Desktop was available in the environment that built this kit, so no `.pbix`/`.pbip` file was created or opened. Nothing here has been renamed to look like a Power BI file. The tested, working visual is the offline HTML dashboard (`RetailIQ/dashboard/RetailIQ_Dashboard.html`); keep it as the demo fallback.

| File | What it is | Verified here? |
|---|---|---|
| `RetailIQ_PowerQuery.m` | Parameterised Power Query for the Gold star schema (reads the Parquet files directly) | Column names and types checked against the Gold Parquet schema; not run in Power Query |
| `RetailIQ_Measures.dax` | Measures that implement the KPI contract (`src/retailiq/kpi.py`) | Formulas reviewed against the contract; not run in DAX |
| `RetailIQ_theme.json` | Report theme using the dashboard's validated colours | Valid JSON; not imported |
| `expected_test_values.csv` | Expected card values for 17 filter contexts, from the independent SQL check | Yes: generated from `reports/checks/independent_check.json` |
| `data/mart_market_month.csv`, `data/mart_credit_drivers.csv` | Aggregate Gold marts (no customer data) for a quick mart-only report | Yes: exported by the pipeline |

## Build steps (Power BI Desktop, about 30–40 minutes)

1. **Build Gold first.** In PowerShell in the `RetailIQ` folder: `.\run.ps1` (or `python run_pipeline.py`). This creates `data\gold\*.parquet`.
2. **Parameter.** Transform data → Manage parameters → New: `GoldFolder`, Text, value = the full path to `RetailIQ\data\gold\` **with a trailing backslash**.
3. **Queries.** For each block in `RetailIQ_PowerQuery.m`, create a Blank query, open Advanced editor, paste the block, and rename the query exactly as its comment says (`fact_invoice_line`, `dim_date`, `dim_country`, `dim_product`, `dim_customer`). Close & apply.
4. **Model view: relationships** (all many-to-one, single direction, from fact to dimension):
   - `fact_invoice_line[date_key]` → `dim_date[date_key]`
   - `fact_invoice_line[country_key]` → `dim_country[country_key]`
   - `fact_invoice_line[product_key]` → `dim_product[product_key]`
   - `fact_invoice_line[customer_key]` → `dim_customer[customer_key]`
   Hide the key columns. Mark `dim_date` as date table on `dim_date[date]`. Sort `dim_date[month_name]` by `month_number`.
5. **Measures.** Enter data → a table called `Measures` with one blank column. Add each measure from `RetailIQ_Measures.dax` (one at a time). Formats: EUR measures currency € with 0 decimals; `Credit Share` and the `YoY %` measures percentage with 2 decimals.
6. **Theme.** View → Themes → Browse for themes → `RetailIQ_theme.json`.

## Page layout

**Page 1 – Overview (16:9).**
- Top row: five cards: `Net EUR`, `Gross EUR`, `Credit EUR`, `Positive Invoices`, `Credit Share`. Under them a text box: "Coverage 1 Dec 2009 – 9 Dec 2011. December 2011 contains 9 days only. Booked value is not profit or cash."
- Slicers in one row above the charts: `dim_country[display_name]` (dropdown, single select + "Select all"), `dim_date[month]` (between/list), and `dim_date[month_is_complete]` (tick TRUE for full-month comparisons).
- Left: clustered column chart, axis `dim_date[month]`, values `Net EUR` and `Credit EUR`. Y axis starts at 0.
- Right: bar chart, axis `dim_country[display_name]`, value `Net EUR`, Top N = 10 by `Net EUR`. Add a second copy filtered to exclude United Kingdom so international markets are readable.
- Bottom: table "Where to investigate credits": `dim_country[display_name]`, `Credit EUR`, `Credit Share`, `Merchandise Credit EUR`, `Fees Manual Other Credit EUR`, `Gross EUR`, `Net EUR`, `Positive Invoices`; sort by `Credit EUR` descending. Conditional formatting: flag rows where `Gross EUR` < 10,000 as "small base".
- Card or text: `Net EUR YoY %`, `Net GBP YoY %` and `Rate Effect pp` for the selected complete month, so EUR movements caused by the exchange rate are visible.

**Page 2 – Credit investigation.** Matrix rows `dim_country[display_name]`, columns `dim_product[line_type]`, value `Credit EUR`. Table of the largest credit lines: `fact_invoice_line[invoice]`, `dim_date[date]`, `dim_product[stock_code]`, `dim_product[description]`, `fact_invoice_line[quantity]`, `fact_invoice_line[line_value_eur]`, filtered to `line_value_eur < 0`, Top N 20 by most negative value. Never place `customer_id` on a page.

## Test before relying on it

For each row of `expected_test_values.csv`, set the slicers to `market_slicer`, `month_from`–`month_to` and compare the five cards. Pass = within €1 on the euro cards (display rounding), exact on invoices, within 0.01 percentage points on credit share. Also check `Net Check` = 0 in a table by month and market. The empty context (Nigeria, Jan–Nov 2011) must show blanks, not zero, and `Credit Share` must be blank.

Known points to watch: `SAMEPERIODLASTYEAR` needs `dim_date` marked as the date table; the calendar starts 1 Dec 2009, so year-earlier values before Dec 2010 are blank by design. `Positive Invoices` is a true distinct count in any filter context (it does not sum market-month counts).

## Refresh

Change `GoldFolder` if the project moves, then Home → Refresh. After a pipeline rerun, refresh and re-check the `all_markets_full_coverage` row. The Gold build version is in `RetailIQ/reports/pipeline/results.json` (`output_version`).

## Lightweight alternative (mart only)

If time is short, import only `data/mart_market_month.csv` (Text/CSV, decimal point locale = English). Measures: `Gross EUR = SUM(mart[gross_eur])`, `Credit EUR = SUM(mart[credit_eur])`, `Net EUR = [Gross EUR] - [Credit EUR]`, `Credit Share = DIVIDE([Credit EUR],[Gross EUR])`, `Positive Invoices = SUM(mart[positive_invoices])`. Summing invoices is valid here only because the pipeline verified that no positive invoice spans two market-months in this build (`integrity.invoices_in_multiple_market_months = 0`). This version cannot filter by product or line type.
