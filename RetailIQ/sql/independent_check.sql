-- RetailIQ independent check.
-- Recomputes the FX match and every KPI from validated Silver lines and Silver
-- rates only. It never reads Gold or published totals; tools/independent_check.py
-- compares the output with Gold afterwards.
-- Views expected: silver_lines (data/silver/invoice_lines.parquet),
--                 silver_fx    (data/silver/fx_rates.parquet)

-- 1. Re-derive the FX match with DuckDB's ASOF JOIN (latest rate on or before the date).
CREATE OR REPLACE TEMP VIEW chk_lines AS
SELECT l.line_id,
       l.invoice,
       l.country,
       CAST(l.invoice_ts AS DATE)                                AS invoice_date,
       strftime(CAST(l.invoice_ts AS DATE), '%Y-%m')              AS month,
       CAST(l.quantity AS DECIMAL(18, 0)) * CAST(l.unit_price_gbp AS DECIMAL(18, 3)) AS value_gbp_exact,
       r.fx_date                                                  AS chk_fx_date,
       r.gbp_per_eur                                              AS chk_rate,
       date_diff('day', CAST(r.fx_date AS DATE), CAST(l.invoice_ts AS DATE)) AS chk_lag_days,
       l.fx_date                                                  AS silver_fx_date
FROM silver_lines l
ASOF JOIN silver_fx r ON CAST(l.invoice_ts AS DATE) >= CAST(r.fx_date AS DATE);

CREATE OR REPLACE TEMP VIEW chk_values AS
SELECT *, CAST(value_gbp_exact AS DOUBLE) / chk_rate AS value_eur
FROM chk_lines;

-- 2. FX re-derivation summary
CREATE OR REPLACE TEMP VIEW chk_fx_summary AS
SELECT count(*)                                                       AS lines,
       count(*) FILTER (WHERE chk_rate IS NULL)                        AS unmatched,
       count(*) FILTER (WHERE chk_lag_days > 7)                        AS lag_over_7_days,
       count(*) FILTER (WHERE chk_fx_date IS DISTINCT FROM silver_fx_date) AS fx_date_disagreements,
       max(chk_lag_days)                                               AS max_lag_days
FROM chk_values;

-- 3. KPIs for the whole coverage, computed at line level (no summing of groups)
CREATE OR REPLACE TEMP VIEW chk_totals AS
SELECT count(*)                                                             AS lines,
       sum(CASE WHEN value_eur > 0 THEN value_eur ELSE 0 END)               AS gross_eur,
       -sum(CASE WHEN value_eur < 0 THEN value_eur ELSE 0 END)              AS credit_eur,
       sum(value_eur)                                                       AS net_eur,
       count(DISTINCT CASE WHEN value_eur > 0 THEN invoice END)             AS positive_invoices,
       sum(value_gbp_exact)                                                 AS net_gbp_exact
FROM chk_values;

-- 4. Market-month aggregates
CREATE OR REPLACE TEMP VIEW chk_market_month AS
SELECT month, country,
       count(*)                                                    AS lines,
       sum(CASE WHEN value_eur > 0 THEN value_eur ELSE 0 END)      AS gross_eur,
       -sum(CASE WHEN value_eur < 0 THEN value_eur ELSE 0 END)     AS credit_eur,
       sum(value_eur)                                              AS net_eur,
       count(DISTINCT CASE WHEN value_eur > 0 THEN invoice END)    AS positive_invoices,
       sum(value_gbp_exact)                                        AS net_gbp_exact
FROM chk_values
GROUP BY month, country;
