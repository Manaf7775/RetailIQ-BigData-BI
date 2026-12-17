"""Gold star schema and reporting marts.

Fact grain: one retained, validated source invoice line (sheet + row).
Surrogate keys are deterministic hashes of the natural key, so the same stock
code, country or customer receives the same key in every refresh without a
key registry. A collision check runs on every build.
"""
from __future__ import annotations

import hashlib

import duckdb
import numpy as np
import pandas as pd

from . import config, kpi
from .quality import classify_line_type

KEY_BITS = 48  # < 2^53 (JavaScript-safe) and <= 15 digits (survives spreadsheet export)


def hash_key(namespace: str, values: pd.Series) -> pd.Series:
    uniques = pd.Series(values.dropna().unique())
    mapping = {}
    for v in uniques:
        d = hashlib.sha256(f"{namespace}|{v}".encode("utf-8")).digest()
        k = int.from_bytes(d[:8], "big") & ((1 << KEY_BITS) - 1)
        mapping[v] = k or 1
    if len(set(mapping.values())) != len(mapping):
        raise ValueError(f"Surrogate key collision in {namespace}")
    return values.map(mapping)


def build_dimensions(lines: pd.DataFrame) -> dict[str, pd.DataFrame]:
    dates = lines["invoice_date"]
    start, end = dates.min(), dates.max()
    cal = pd.DataFrame({"date": pd.date_range(start, end, freq="D")})
    cal["date_key"] = cal["date"].dt.strftime("%Y%m%d").astype("int32")
    cal["year"] = cal["date"].dt.year.astype("int16")
    cal["quarter"] = cal["date"].dt.quarter.astype("int8")
    cal["month"] = cal["date"].dt.strftime("%Y-%m")
    cal["month_number"] = cal["date"].dt.month.astype("int8")
    cal["month_name"] = cal["date"].dt.strftime("%b")
    cal["weekday_name"] = cal["date"].dt.day_name()
    cal["is_weekend"] = cal["date"].dt.weekday >= 5
    cal["has_invoice_lines"] = cal["date"].isin(set(dates.unique()))
    month_start = cal["date"].dt.to_period("M").dt.start_time
    month_end = cal["date"].dt.to_period("M").dt.end_time.dt.normalize()
    cal["month_is_complete"] = (month_start >= start) & (month_end <= end)
    cal["coverage_note"] = np.where(cal["month_is_complete"], "", "partial month in source")

    countries = sorted(lines["country"].dropna().unique())
    dim_country = pd.DataFrame({"country_label": countries})
    dim_country["country_key"] = hash_key("country", dim_country["country_label"]).astype("int64")
    dim_country["display_name"] = dim_country["country_label"].map(lambda c: config.COUNTRY_DISPLAY.get(c, c))
    dim_country["is_specific_market"] = ~dim_country["country_label"].isin(list(config.NON_SPECIFIC_COUNTRY_LABELS))

    # Representative description: most frequent non-missing label, ties alphabetical.
    lab = (lines.dropna(subset=["description"]).groupby(["stock_code", "description"]).size()
           .reset_index(name="n").sort_values(["stock_code", "n", "description"], ascending=[True, False, True]))
    rep = lab.drop_duplicates("stock_code").set_index("stock_code")["description"]
    variants = lab.groupby("stock_code").size()
    codes = pd.Series(sorted(lines["stock_code"].unique()), name="stock_code")
    dim_product = pd.DataFrame({"stock_code": codes})
    dim_product["product_key"] = hash_key("product", dim_product["stock_code"]).astype("int64")
    dim_product["description"] = dim_product["stock_code"].map(rep).fillna("Unknown description")
    dim_product["description_variants"] = dim_product["stock_code"].map(variants).fillna(0).astype("int32")
    dim_product["line_type"] = classify_line_type(dim_product["stock_code"])
    dim_product["is_merchandise"] = dim_product["line_type"].eq("merchandise")

    cust = pd.Series(sorted(lines["customer_id"].dropna().unique()), dtype="Int64")
    dim_customer = pd.DataFrame({"customer_id": cust})
    dim_customer["customer_key"] = hash_key("customer", dim_customer["customer_id"].astype(str)).astype("int64")
    unknown = pd.DataFrame({"customer_id": pd.array([pd.NA], dtype="Int64"), "customer_key": [0]})
    dim_customer = pd.concat([unknown, dim_customer], ignore_index=True)
    dim_customer["is_unknown"] = dim_customer["customer_key"].eq(0)
    dim_customer = dim_customer[["customer_key", "customer_id", "is_unknown"]]

    return {
        "dim_date": cal[["date_key", "date", "year", "quarter", "month", "month_number", "month_name",
                         "weekday_name", "is_weekend", "has_invoice_lines", "month_is_complete", "coverage_note"]],
        "dim_country": dim_country[["country_key", "country_label", "display_name", "is_specific_market"]],
        "dim_product": dim_product[["product_key", "stock_code", "description", "description_variants",
                                    "line_type", "is_merchandise"]],
        "dim_customer": dim_customer,
    }


def build_fact(lines: pd.DataFrame, dims: dict[str, pd.DataFrame]) -> pd.DataFrame:
    f = pd.DataFrame({
        "line_id": lines["line_id"].astype("string"),
        "source_sheet": lines["source_sheet"].astype("string"),
        "source_row": lines["source_row"].astype("int64"),
        "invoice": lines["invoice"].astype("string"),
        "is_credit_note": lines["invoice_prefix"].eq("C"),
        "date_key": lines["invoice_date"].dt.strftime("%Y%m%d").astype("int32"),
    })
    f["country_key"] = lines["country"].map(dims["dim_country"].set_index("country_label")["country_key"]).astype("int64")
    f["product_key"] = lines["stock_code"].map(dims["dim_product"].set_index("stock_code")["product_key"]).astype("int64")
    ck = dims["dim_customer"].dropna(subset=["customer_id"]).set_index("customer_id")["customer_key"]
    f["customer_key"] = lines["customer_id"].map(ck).fillna(0).astype("int64")
    f["quantity"] = lines["quantity"].astype("int64")
    f["unit_price_gbp"] = lines["unit_price_gbp"].astype("float64")
    milli = lines["quantity"].astype("int64") * lines["unit_price_milli_gbp"].astype("int64")
    f["line_value_milli_gbp"] = milli.astype("int64")
    f["line_value_gbp"] = milli / 1000.0
    f["fx_date"] = lines["fx_date"].astype("datetime64[ns]")
    f["gbp_per_eur"] = lines["gbp_per_eur"].astype("float64")
    f["fx_lag_days"] = lines["fx_lag_days"].astype("int16")
    f["line_value_eur"] = f["line_value_gbp"] / f["gbp_per_eur"]
    return f.reset_index(drop=True)


def _con(tables: dict[str, pd.DataFrame]) -> duckdb.DuckDBPyConnection:
    con = duckdb.connect()
    for name, df in tables.items():
        con.register(name, df)
    return con


def build_marts(fact: pd.DataFrame, dims: dict[str, pd.DataFrame]) -> dict[str, pd.DataFrame]:
    con = _con({"fact_invoice_line": fact, **dims})
    k = kpi.SQL
    market_month = con.execute(f"""
        SELECT d.month, c.country_label AS country, c.display_name, c.is_specific_market,
               bool_and(d.month_is_complete) AS month_is_complete,
               count(*) AS lines,
               count(*) FILTER (WHERE line_value_eur > 0) AS positive_lines,
               count(*) FILTER (WHERE line_value_eur < 0) AS credit_lines,
               {k['gross_eur']} AS gross_eur,
               {k['credit_eur']} AS credit_eur,
               {k['net_eur']} AS net_eur,
               {k['positive_invoices']} AS positive_invoices,
               COUNT(DISTINCT CASE WHEN line_value_eur < 0 THEN invoice END) AS credit_invoices,
               -SUM(CASE WHEN line_value_eur < 0 AND p.is_merchandise THEN line_value_eur ELSE 0 END) AS credit_merchandise_eur,
               -SUM(CASE WHEN line_value_eur < 0 AND NOT p.is_merchandise THEN line_value_eur ELSE 0 END) AS credit_non_merchandise_eur,
               SUM(CASE WHEN line_value_milli_gbp > 0 THEN line_value_milli_gbp ELSE 0 END) / 1000.0 AS gross_gbp,
               -SUM(CASE WHEN line_value_milli_gbp < 0 THEN line_value_milli_gbp ELSE 0 END) / 1000.0 AS credit_gbp,
               SUM(line_value_milli_gbp) / 1000.0 AS net_gbp,
               count(*) FILTER (WHERE customer_key = 0) AS unknown_customer_lines
        FROM fact_invoice_line f
        JOIN dim_date d USING (date_key)
        JOIN dim_country c USING (country_key)
        JOIN dim_product p USING (product_key)
        GROUP BY ALL
        ORDER BY d.month, c.country_label
    """).df()
    credit_drivers = con.execute("""
        WITH cr AS (
            SELECT c.country_label AS country, p.line_type, f.invoice, f.line_value_eur, d.month_is_complete
            FROM fact_invoice_line f
            JOIN dim_country c USING (country_key)
            JOIN dim_product p USING (product_key)
            JOIN dim_date d USING (date_key)
            WHERE f.line_value_eur < 0)
        SELECT country, line_type,
               count(*) AS credit_lines,
               count(DISTINCT invoice) AS credit_invoices,
               -sum(line_value_eur) AS credit_eur,
               -min(line_value_eur) AS largest_single_credit_eur
        FROM cr GROUP BY ALL ORDER BY country, credit_eur DESC
    """).df()
    con.close()
    return {"mart_market_month": market_month, "mart_credit_drivers": credit_drivers}


def integrity_checks(fact: pd.DataFrame, dims: dict[str, pd.DataFrame], marts: dict[str, pd.DataFrame]) -> dict:
    con = _con({"fact_invoice_line": fact, **dims, **marts})
    q = lambda s: con.execute(s).fetchone()[0]
    checks = {
        "fact_rows": int(len(fact)),
        "fact_line_id_duplicates": q("SELECT count(*) - count(DISTINCT line_id) FROM fact_invoice_line"),
    }
    for dim, key in [("dim_date", "date_key"), ("dim_country", "country_key"),
                     ("dim_product", "product_key"), ("dim_customer", "customer_key")]:
        checks[f"{dim}_rows"] = int(len(dims[dim]))
        checks[f"{dim}_duplicate_keys"] = q(f"SELECT count(*) - count(DISTINCT {key}) FROM {dim}")
        checks[f"{dim}_orphan_fact_rows"] = q(f"SELECT count(*) FROM fact_invoice_line f ANTI JOIN {dim} d USING ({key})")
    checks["fx_rate_after_invoice_date"] = q("SELECT count(*) FROM fact_invoice_line f JOIN dim_date d USING(date_key) WHERE f.fx_date > d.date")
    checks["fx_lag_over_tolerance"] = q(f"SELECT count(*) FROM fact_invoice_line WHERE fx_lag_days > {config.FX_TOLERANCE_DAYS} OR fx_lag_days < 0")
    checks["joined_rows_equal_fact_rows"] = q("""SELECT count(*) FROM fact_invoice_line f JOIN dim_date USING(date_key)
        JOIN dim_country USING(country_key) JOIN dim_product USING(product_key) JOIN dim_customer USING(customer_key)""") == len(fact)
    checks["mart_lines_equal_fact_rows"] = q("SELECT sum(lines) FROM mart_market_month") == len(fact)
    checks["invoices_in_multiple_market_months"] = q("""SELECT count(*) FROM (SELECT f.invoice FROM fact_invoice_line f
        JOIN dim_date d USING(date_key) WHERE f.line_value_eur > 0 GROUP BY f.invoice
        HAVING count(DISTINCT (d.month, f.country_key)) > 1)""")
    checks["mart_net_minus_fact_net_eur"] = float(q("SELECT sum(net_eur) FROM mart_market_month") - fact["line_value_eur"].sum())
    con.close()
    return checks
