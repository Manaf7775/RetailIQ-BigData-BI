# KPI contract

Single authoritative definition: `src/retailiq/kpi.py`. The Gold marts, the independent SQL (`sql/independent_check.sql`), the dashboard JavaScript and the Power BI measures (`PowerBI/RetailIQ_Measures.dax`) implement exactly these formulas. Owner: the commercial manager (business meaning); the pipeline maintainer (calculation).

Line value in EUR = quantity × unit price (GBP) ÷ ECB GBP-per-EUR rate of the latest valid day on or before the invoice date (max 7 days earlier).

| KPI | Formula | Unit | Additivity | Use |
|---|---|---|---|---|
| Gross positive value | Σ line_value_eur where line_value_eur > 0 | EUR | Additive | Scale of positive bookings |
| Credit value | −Σ line_value_eur where line_value_eur < 0 (a positive magnitude) | EUR | Additive | Monetary exposure to credits, fees and adjustments |
| Net booked value | Gross − Credit (equals Σ line_value_eur) | EUR | Additive | Contribution by market and month |
| Positive invoices | COUNT DISTINCT invoice with at least one line_value_eur > 0, in the current filter context | invoices | Distinct count; summing market-month counts is valid only because no positive invoice spans two market-months (checked every build: 0) | Activity |
| Credit share | Credit ÷ Gross for the whole selection; blank when Gross = 0 | % | Not additive; never average per-group ratios | Compare exposure, always shown with the euro amount and gross base |

Rules:
* **Precision.** GBP line values are exact integers in thousandths of a pound (`line_value_milli_gbp`); EUR values are float64 and are never rounded before aggregation. Display: whole euros on cards; 2 decimals for shares.
* **Tolerance.** Two computation paths must agree within €0.01 per group and in total (observed: below €0.0000001).
* **Partial periods.** December 2011 (1–9 Dec) is flagged `month_is_complete = False` and excluded from full-month comparisons; the dashboard has a "Complete months only" switch.
* **Missing vs zero.** A market-month with no lines has no row; the dashboard shows "✕ no records" or "—", never €0. A true zero (lines exist, value 0) shows as €0.
* **Small bases.** A credit share on gross below €10,000 is flagged "small base".
* **Credits ≠ returns.** Credit value includes credit notes for goods, manual adjustments, marketplace and bank fees, postage and discounts. `line_type` separates them.
* **Currency.** EUR comparisons over time mix trading and exchange-rate movements; GBP is kept for every group so the rate effect can be shown separately.
