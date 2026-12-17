# RetailIQ in Power BI: 10-minute version

This builds a working one-page report from `data/mart_market_month.csv` (aggregates only, no customer data). It needs no Python and no pipeline run.

## 1. Load the data (2 min)
1. Open Power BI Desktop → **Blank report**.
2. **Home → Get data → Text/CSV** → choose `PowerBI\data\mart_market_month.csv` → **Transform Data**.
3. In Power Query, check that `month` and `display_name` are **Text**, `month_is_complete` is **True/False**, and every column ending in `_eur`, `_gbp`, `lines` or `invoices` is **Decimal/Whole number**. If the numbers look 1000× too big, right-click the column → Change type → **Using locale → English (United States)**.
4. Rename the query to `mart` → **Close & Apply**.

## 2. Add measures (3 min)
Click the `mart` table → **New measure**, one at a time:

```
Gross EUR = SUM ( mart[gross_eur] )
Credit EUR = SUM ( mart[credit_eur] )
Net EUR = [Gross EUR] - [Credit EUR]
Positive Invoices = SUM ( mart[positive_invoices] )
Credit Share = DIVIDE ( [Credit EUR], [Gross EUR] )
Merchandise Credit EUR = SUM ( mart[credit_merchandise_eur] )
Fees Manual Other Credit EUR = SUM ( mart[credit_non_merchandise_eur] )
```

Format the EUR measures as Currency (€), 0 decimals, and `Credit Share` as Percentage, 2 decimals.
Summing invoices is valid here only because the pipeline verified that no positive invoice spans two market-months.

## 3. Theme (30 s)
**View → Themes → Browse for themes** → `RetailIQ_theme.json`.

## 4. Visuals (4 min)
- **Five cards** across the top: Net EUR, Gross EUR, Credit EUR, Positive Invoices, Credit Share.
- **Slicers**: `display_name` (dropdown) and `month` (list), plus `month_is_complete` set to True for month comparisons.
- **Clustered column chart**: X axis `month`, values `Net EUR` and `Credit EUR`.
- **Bar chart**: Y axis `display_name`, value `Net EUR`, filter Top N = 10 by Net EUR. Duplicate it and add a filter `display_name` is not United Kingdom.
- **Table** "Where to investigate credits": `display_name`, Credit EUR, Credit Share, Merchandise Credit EUR, Fees Manual Other Credit EUR, Gross EUR, sorted by Credit EUR descending.
- **Text box**: "Coverage 1 Dec 2009 – 9 Dec 2011. December 2011 has 9 days only. Booked value is not profit or cash."

## 5. Check it (1 min)
With no slicers selected, the cards must show:

| Card | Expected |
|---|---|
| Net EUR | €22,045,267 |
| Gross EUR | €23,747,491 |
| Credit EUR | €1,702,224 |
| Positive Invoices | 40,077 |
| Credit Share | 7.17% |

These totals were checked against this CSV. More filter contexts are in `expected_test_values.csv`.
Save as `RetailIQ.pbix`.

The full star-schema version (Parquet, relationships, product and line-type filters) is described in `README_PowerBI.md`.
