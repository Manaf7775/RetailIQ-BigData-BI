-- RetailIQ analytical SQL examples on Gold (DuckDB). Register the Gold Parquet files as views first, e.g.
--   CREATE VIEW fact_invoice_line AS SELECT * FROM read_parquet('data/gold/fact_invoice_line.parquet')  -- and the same for dims and marts

-- 1. KPIs by market for complete months only (ratio of sums, distinct invoices in this filter context)
SELECT c.display_name AS market,
       SUM(CASE WHEN f.line_value_eur > 0 THEN f.line_value_eur ELSE 0 END)            AS gross_eur,
       -SUM(CASE WHEN f.line_value_eur < 0 THEN f.line_value_eur ELSE 0 END)           AS credit_eur,
       SUM(f.line_value_eur)                                                           AS net_eur,
       COUNT(DISTINCT CASE WHEN f.line_value_eur > 0 THEN f.invoice END)               AS positive_invoices,
       -SUM(CASE WHEN f.line_value_eur < 0 THEN f.line_value_eur ELSE 0 END)
         / NULLIF(SUM(CASE WHEN f.line_value_eur > 0 THEN f.line_value_eur ELSE 0 END), 0) AS credit_share
FROM fact_invoice_line f
JOIN dim_date d USING (date_key)
JOIN dim_country c USING (country_key)
WHERE d.month_is_complete
GROUP BY c.display_name
ORDER BY net_eur DESC;

-- 2. Credit composition by line type (where to investigate credits)
SELECT p.line_type, COUNT(*) AS credit_lines, -SUM(f.line_value_eur) AS credit_eur
FROM fact_invoice_line f JOIN dim_product p USING (product_key)
WHERE f.line_value_eur < 0
GROUP BY p.line_type ORDER BY credit_eur DESC;

-- 3. Same month a year earlier: EUR vs underlying GBP (rate effect)
WITH m AS (SELECT d.month, SUM(f.line_value_eur) AS net_eur, SUM(f.line_value_milli_gbp) / 1000.0 AS net_gbp
           FROM fact_invoice_line f JOIN dim_date d USING (date_key) WHERE d.month_is_complete GROUP BY d.month)
SELECT cur.month, cur.net_eur / prev.net_eur - 1 AS eur_change, cur.net_gbp / prev.net_gbp - 1 AS gbp_change,
       (cur.net_eur / prev.net_eur) - (cur.net_gbp / prev.net_gbp) AS rate_effect
FROM m cur JOIN m prev ON prev.month = strftime(CAST(cur.month || '-01' AS DATE) - INTERVAL 1 YEAR, '%Y-%m')
ORDER BY cur.month;

-- 4. Integrity: orphan keys (expect 0 each) and no invoice in two market-months (expect 0)
SELECT (SELECT COUNT(*) FROM fact_invoice_line ANTI JOIN dim_product USING (product_key))  AS orphan_products,
       (SELECT COUNT(*) FROM fact_invoice_line ANTI JOIN dim_customer USING (customer_key)) AS orphan_customers,
       (SELECT COUNT(*) FROM (SELECT invoice FROM fact_invoice_line JOIN dim_date USING (date_key)
                              WHERE line_value_eur > 0 GROUP BY invoice
                              HAVING COUNT(DISTINCT (month, country_key)) > 1))              AS invoices_spanning_groups;

-- 5. Audit trail: an excluded overlap copy and the retained line it duplicates
SELECT o.line_id AS excluded_copy, o.counterpart_line_id AS retained_line, f.invoice, f.line_value_eur
FROM read_parquet('data/quarantine/overlap_excluded.parquet') o
JOIN fact_invoice_line f ON f.line_id = o.counterpart_line_id
LIMIT 5;
