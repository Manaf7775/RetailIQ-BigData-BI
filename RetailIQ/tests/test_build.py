"""Integration tests on the built outputs. Run `python run_pipeline.py` first."""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
G, S, Q, R = ROOT / "data/gold", ROOT / "data/silver", ROOT / "data/quarantine", ROOT / "reports"

pytestmark = pytest.mark.skipif(
    not ((R / "pipeline/results.json").exists() and (G / "fact_invoice_line.parquet").exists() and (S / "invoice_lines.parquet").exists()),
    reason="build outputs missing (public source tree or no build yet): add the Bronze files and run run_pipeline.py")


@pytest.fixture(scope="module")
def res():
    return json.loads((R / "pipeline/results.json").read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def con():
    c = duckdb.connect()
    for f in G.glob("*.parquet"):
        c.execute(f"CREATE VIEW {f.stem} AS SELECT * FROM read_parquet('{f.as_posix()}')")
    c.execute(f"CREATE VIEW silver_lines AS SELECT * FROM read_parquet('{(S / 'invoice_lines.parquet').as_posix()}')")
    c.execute(f"CREATE VIEW overlap_excluded AS SELECT * FROM read_parquet('{(Q / 'overlap_excluded.parquet').as_posix()}')")
    c.execute(f"CREATE VIEW retail_rejected AS SELECT * FROM read_parquet('{(Q / 'retail_rejected.parquet').as_posix()}')")
    return c


def one(con, sql):
    return con.execute(sql).fetchone()[0]


def test_row_categories_are_mutually_exclusive_and_complete(res, con):
    a = res["row_accounting"]
    assert a["raw_rows"] == a["accepted"] + a["quarantined"] + a["overlap_excluded"]
    assert a["each_row_in_exactly_one_category"]
    ids = one(con, """SELECT count(*) - count(DISTINCT line_id) FROM (
        SELECT line_id FROM silver_lines UNION ALL SELECT line_id FROM retail_rejected UNION ALL SELECT line_id FROM overlap_excluded)""")
    assert ids == 0
    assert one(con, "SELECT count(*) FROM fact_invoice_line") == a["accepted"]
    assert sum(res["profile"]["sheet_rows"].values()) == a["raw_rows"]


def test_overlap_exclusions_link_to_retained_lines(res, con):
    assert one(con, "SELECT count(*) FROM overlap_excluded") == res["overlap"]["pairs"][0]["typed_pairs"]
    assert one(con, "SELECT count(*) FROM overlap_excluded o ANTI JOIN fact_invoice_line f ON o.counterpart_line_id = f.line_id") == 0
    assert one(con, "SELECT count(*) - count(DISTINCT counterpart_line_id) FROM overlap_excluded") == 0
    assert one(con, "SELECT count(*) FROM overlap_excluded o JOIN fact_invoice_line f ON o.line_id = f.line_id") == 0


def test_overlap_evidence_is_complete_multiset_match(res):
    p = res["overlap"]["pairs"][0]
    assert p["unmatched_rows"] == {p["excluded_sheet"]: 0, p["retained_sheet"]: 0}
    assert p["keys_with_unequal_multiplicity"] == 0 and p["matches_only_after_normalisation"] == 0
    assert p["invoices"]["identical_line_multisets"] == p["invoices"]["common"]


def test_legitimate_repeats_retained(con):
    repeats = one(con, """SELECT count(*) FROM (SELECT invoice, stock_code, description, quantity, invoice_ts, unit_price_gbp,
                          customer_id, country, count(*) n FROM silver_lines GROUP BY ALL HAVING n > 1)""")
    assert repeats > 0  # repeated identical lines inside one sheet are kept, not DISTINCT-ed away


def test_quarantine_reasons_and_coordinates(res, con):
    assert one(con, "SELECT count(*) FROM retail_rejected WHERE rejection_reasons IS NULL OR rejection_reasons = ''") == 0
    assert one(con, "SELECT count(*) FROM retail_rejected WHERE source_sheet IS NULL OR source_row IS NULL") == 0
    assert one(con, "SELECT count(*) FROM retail_rejected") == res["row_accounting"]["quarantined"]


def test_dimension_keys_unique_and_fact_keys_valid(con):
    for dim, key in [("dim_date", "date_key"), ("dim_country", "country_key"), ("dim_product", "product_key"), ("dim_customer", "customer_key")]:
        assert one(con, f"SELECT count(*) - count(DISTINCT {key}) FROM {dim}") == 0
        assert one(con, f"SELECT count(*) FROM fact_invoice_line ANTI JOIN {dim} USING ({key})") == 0
        assert one(con, f"SELECT count(*) FROM fact_invoice_line WHERE {key} IS NULL") == 0
    assert one(con, "SELECT count(*) FROM dim_customer WHERE customer_key = 0 AND customer_id IS NULL") == 1


def test_no_join_inflation(con):
    n = one(con, "SELECT count(*) FROM fact_invoice_line")
    joined = one(con, """SELECT count(*) FROM fact_invoice_line JOIN dim_date USING(date_key) JOIN dim_country USING(country_key)
                         JOIN dim_product USING(product_key) JOIN dim_customer USING(customer_key)""")
    assert joined == n
    net_fact = one(con, "SELECT sum(line_value_eur) FROM fact_invoice_line")
    net_joined = one(con, "SELECT sum(line_value_eur) FROM fact_invoice_line JOIN dim_product USING(product_key) JOIN dim_country USING(country_key)")
    # Counts above prove no inflation; sums may differ only by floating-point summation order,
    # so the declared KPI tolerance (EUR 0.01) applies.
    from retailiq import kpi
    assert abs(net_fact - net_joined) <= kpi.TOLERANCE_EUR


def test_fact_rows_trace_to_silver_source_rows(con):
    assert one(con, "SELECT count(*) - count(DISTINCT line_id) FROM fact_invoice_line") == 0
    assert one(con, "SELECT count(*) FROM fact_invoice_line f ANTI JOIN silver_lines s USING (line_id)") == 0
    assert one(con, """SELECT count(*) FROM fact_invoice_line f JOIN silver_lines s USING(line_id)
                       WHERE f.source_sheet <> s.source_sheet OR f.source_row <> s.source_row OR f.invoice <> s.invoice""") == 0


def test_fx_semantics(con):
    assert one(con, "SELECT count(*) FROM fact_invoice_line WHERE fx_lag_days < 0 OR fx_lag_days > 7") == 0
    assert one(con, "SELECT count(*) FROM fact_invoice_line f JOIN dim_date d USING(date_key) WHERE f.fx_date > d.date") == 0
    assert one(con, "SELECT max(abs(line_value_eur - line_value_gbp / gbp_per_eur)) FROM fact_invoice_line") < 1e-9
    assert one(con, "SELECT count(*) FROM fact_invoice_line WHERE line_value_milli_gbp <> quantity * round(unit_price_gbp * 1000)") == 0


def test_mart_reconciles_by_month_and_market(con):
    diff = one(con, """WITH f AS (SELECT d.month, c.country_label country, sum(line_value_eur) net, count(*) n
                  FROM fact_invoice_line JOIN dim_date d USING(date_key) JOIN dim_country c USING(country_key) GROUP BY ALL)
                  SELECT max(abs(f.net - m.net_eur)) + max(abs(f.n - m.lines)) FROM f JOIN mart_market_month m USING(month, country)""")
    assert diff < 0.01
    assert one(con, "SELECT count(*) FROM mart_market_month") == one(con, "SELECT count(DISTINCT (month, country)) FROM mart_market_month")
    assert one(con, "SELECT max(abs(net_eur - (gross_eur - credit_eur))) FROM mart_market_month") < 1e-6


def test_positive_invoice_counts_are_distinct_in_filter_contexts(con):
    """Summing market-month counts is only valid if no invoice spans groups; verify for several filters."""
    assert one(con, """SELECT count(*) FROM (SELECT invoice FROM fact_invoice_line JOIN dim_date USING(date_key)
                       WHERE line_value_eur > 0 GROUP BY invoice HAVING count(DISTINCT (month, country_key)) > 1)""") == 0
    for where in ["1=1", "c.country_label = 'Spain'", "d.month BETWEEN '2011-01' AND '2011-11'", "c.country_label = 'United Kingdom' AND d.month >= '2011-06'"]:
        distinct = one(con, f"""SELECT count(DISTINCT invoice) FROM fact_invoice_line JOIN dim_date d USING(date_key)
                               JOIN dim_country c USING(country_key) WHERE line_value_eur > 0 AND {where}""")
        summed = one(con, f"SELECT sum(positive_invoices) FROM mart_market_month m JOIN dim_country c ON m.country = c.country_label WHERE {where.replace('d.month', 'm.month')}")
        assert distinct == summed


def test_partial_month_flagged(con, res):
    assert one(con, "SELECT list(DISTINCT month) FROM mart_market_month WHERE NOT month_is_complete") == ["2011-12"]
    assert res["coverage"]["partial_months"] == ["2011-12"]


def test_independent_check_passed():
    chk = json.loads((R / "checks/independent_check.json").read_text(encoding="utf-8"))
    assert chk["passed"]
    assert chk["fx_rederivation"]["fx_date_disagreements"] == 0


def test_dashboard_payload_matches_gold():
    html = (ROOT / "dashboard/RetailIQ_Dashboard.html").read_text(encoding="utf-8")
    rows = pd.DataFrame(json.loads(re.search(r"const DATA=(\[.*?\]);\nconst META", html, re.S).group(1)))
    gold = pd.read_parquet(G / "mart_market_month.parquet")
    assert len(rows) == len(gold)
    for k in ["net_eur", "gross_eur", "credit_eur"]:
        assert abs(rows[k].sum() - gold[k].sum()) < 0.01
    assert rows["positive_invoices"].sum() == gold["positive_invoices"].sum()
    assert "http://" not in html.replace("http://www.w3.org/2000/svg", "") and "https://" not in html  # fully offline


def test_no_customer_identifiers_in_dashboard():
    html = (ROOT / "dashboard/RetailIQ_Dashboard.html").read_text(encoding="utf-8")
    assert "customer_id" not in html and "customer_key" not in html


def test_bronze_unchanged(res):
    from retailiq import config, ingest
    if not (config.RETAIL_ZIP.exists() and config.ECB_CSV.exists()):
        pytest.skip("Bronze files not present: restore them (restore_bronze.ps1) before rebuilding")
    for name, digest in config.EXPECTED_SHA256.items():
        p = config.RETAIL_ZIP if name.endswith(".zip") else config.ECB_CSV
        assert ingest.sha256(p) == digest
