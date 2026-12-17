"""Run sql/independent_check.sql on Silver and compare with Gold.

Writes reports/checks/independent_check.json, which also holds the expected
values for named filter contexts. The dashboard browser test, the Power BI
test sheet and the slide checks all compare against this file.
"""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

import duckdb
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
TOL = 0.01

# Filter contexts shown on slides, in the demo and in the browser test.
CONTEXTS = {
    "all_markets_full_coverage": {"country": None, "start": None, "end": None},
    "all_markets_jan_nov_2011": {"country": None, "start": "2011-01", "end": "2011-11"},
    "united_kingdom_full": {"country": "United Kingdom", "start": None, "end": None},
    "spain_full": {"country": "Spain", "start": None, "end": None},
    "spain_jan_nov_2011": {"country": "Spain", "start": "2011-01", "end": "2011-11"},
    "germany_full": {"country": "Germany", "start": None, "end": None},
    "eire_full": {"country": "EIRE", "start": None, "end": None},
    "netherlands_full": {"country": "Netherlands", "start": None, "end": None},
    "france_full": {"country": "France", "start": None, "end": None},
    "saudi_arabia_full_sparse": {"country": "Saudi Arabia", "start": None, "end": None},
    "germany_mar_apr_2011_short": {"country": "Germany", "start": "2011-03", "end": "2011-04"},
    "nigeria_2011_empty": {"country": "Nigeria", "start": "2011-01", "end": "2011-11"},
    "all_markets_nov_2010": {"country": None, "start": "2010-11", "end": "2010-11"},
    "all_markets_nov_2011": {"country": None, "start": "2011-11", "end": "2011-11"},
    "all_markets_dec_2010": {"country": None, "start": "2010-12", "end": "2010-12"},
    "all_markets_dec_2011_partial": {"country": None, "start": "2011-12", "end": "2011-12"},
}


def connect() -> duckdb.DuckDBPyConnection:
    con = duckdb.connect()
    con.execute(f"CREATE VIEW silver_lines AS SELECT * FROM read_parquet('{(ROOT / 'data/silver/invoice_lines.parquet').as_posix()}')")
    con.execute(f"CREATE VIEW silver_fx AS SELECT * FROM read_parquet('{(ROOT / 'data/silver/fx_rates.parquet').as_posix()}')")
    con.execute((ROOT / "sql/independent_check.sql").read_text(encoding="utf-8"))
    return con


def context_kpis(con, country, start, end) -> dict:
    where, params = ["1=1"], []
    if country:
        where.append("country = ?"); params.append(country)
    if start:
        where.append("month >= ?"); params.append(start)
    if end:
        where.append("month <= ?"); params.append(end)
    row = con.execute(f"""
        SELECT count(*),
               coalesce(sum(CASE WHEN value_eur > 0 THEN value_eur ELSE 0 END), 0),
               coalesce(-sum(CASE WHEN value_eur < 0 THEN value_eur ELSE 0 END), 0),
               coalesce(sum(value_eur), 0),
               count(DISTINCT CASE WHEN value_eur > 0 THEN invoice END),
               count(DISTINCT month)
        FROM chk_values WHERE {' AND '.join(where)}""", params).fetchone()
    lines, gross, credit, net, inv, months = row
    return {"lines": int(lines), "gross_eur": float(gross), "credit_eur": float(credit), "net_eur": float(net),
            "positive_invoices": int(inv), "credit_share": (credit / gross) if gross else None,
            "months_with_lines": int(months)}


def main() -> dict:
    con = connect()
    fx = dict(zip(["lines", "unmatched", "lag_over_7_days", "fx_date_disagreements", "max_lag_days"],
                  con.execute("SELECT * FROM chk_fx_summary").fetchone()))
    tot = con.execute("SELECT * FROM chk_totals").df().iloc[0].to_dict()
    chk_mm = con.execute("SELECT * FROM chk_market_month").df()
    last_day = con.execute("SELECT max(CAST(invoice_ts AS DATE)), min(CAST(invoice_ts AS DATE)) FROM silver_lines").fetchone()
    last, first = pd.Timestamp(last_day[0]), pd.Timestamp(last_day[1])
    partial = [m for m in sorted(chk_mm["month"].unique())
               if pd.Period(m).end_time.normalize() > last or pd.Period(m).start_time < first]

    gold = pd.read_parquet(ROOT / "data/gold/mart_market_month.parquet")
    m = chk_mm.merge(gold, on=["month", "country"], how="outer", suffixes=("_chk", "_gold"), indicator=True)
    diffs = {
        "groups_only_in_check": int((m["_merge"] == "left_only").sum()),
        "groups_only_in_gold": int((m["_merge"] == "right_only").sum()),
        "max_abs_net_diff_eur": float((m["net_eur_chk"] - m["net_eur_gold"]).abs().max()),
        "max_abs_gross_diff_eur": float((m["gross_eur_chk"] - m["gross_eur_gold"]).abs().max()),
        "max_abs_credit_diff_eur": float((m["credit_eur_chk"] - m["credit_eur_gold"]).abs().max()),
        "line_count_mismatches": int((m["lines_chk"] != m["lines_gold"]).sum()),
        "positive_invoice_mismatches": int((m["positive_invoices_chk"] != m["positive_invoices_gold"]).sum()),
        "max_abs_net_gbp_diff": float((m["net_gbp_exact"].astype(float) - m["net_gbp"]).abs().max()),
    }
    results = json.loads((ROOT / "reports/pipeline/results.json").read_text(encoding="utf-8"))
    pub = results["kpis_full_coverage"]
    total_diffs = {k: abs(float(tot[k]) - float(pub[k])) for k in ["gross_eur", "credit_eur", "net_eur"]}
    total_diffs["positive_invoices"] = abs(int(tot["positive_invoices"]) - int(pub["positive_invoices"]))
    total_diffs["gold_mart_net_vs_check"] = abs(float(gold["net_eur"].sum()) - float(tot["net_eur"]))
    total_diffs["summed_market_month_invoices_vs_distinct"] = int(gold["positive_invoices"].sum()) - int(tot["positive_invoices"])

    contexts = {name: {**spec, **context_kpis(con, spec["country"], spec["start"], spec["end"])} for name, spec in CONTEXTS.items()}
    complete = context_kpis(con, None, None, max(mo for mo in chk_mm["month"] if mo not in partial)) if partial else None
    by_country = con.execute("""SELECT country, sum(value_eur) net_eur,
            sum(CASE WHEN value_eur>0 THEN value_eur ELSE 0 END) gross_eur,
            -sum(CASE WHEN value_eur<0 THEN value_eur ELSE 0 END) credit_eur,
            count(DISTINCT CASE WHEN value_eur>0 THEN invoice END) positive_invoices
            FROM chk_values GROUP BY country ORDER BY net_eur DESC""").df()
    by_month = con.execute("""SELECT month, sum(value_eur) net_eur, sum(value_gbp_exact)::DOUBLE net_gbp,
            -sum(CASE WHEN value_eur<0 THEN value_eur ELSE 0 END) credit_eur
            FROM chk_values GROUP BY month ORDER BY month""").df()

    passed = (fx["unmatched"] == 0 and fx["lag_over_7_days"] == 0 and fx["fx_date_disagreements"] == 0
              and diffs["groups_only_in_check"] == 0 and diffs["groups_only_in_gold"] == 0
              and max(diffs["max_abs_net_diff_eur"], diffs["max_abs_gross_diff_eur"], diffs["max_abs_credit_diff_eur"]) <= TOL
              and diffs["line_count_mismatches"] == 0 and diffs["positive_invoice_mismatches"] == 0
              and diffs["max_abs_net_gbp_diff"] <= 0.0005
              and max(total_diffs[k] for k in ["gross_eur", "credit_eur", "net_eur", "gold_mart_net_vs_check"]) <= TOL
              and total_diffs["positive_invoices"] == 0)
    out = {
        "generated_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "source": "sql/independent_check.sql on data/silver only (Gold read only for comparison)",
        "output_version_checked": results["output_version"],
        "tolerance_eur": TOL,
        "passed": bool(passed),
        "fx_rederivation": {k: (int(v) if v is not None else None) for k, v in fx.items()},
        "totals": {k: (float(v) if k != "positive_invoices" and k != "lines" else int(v)) for k, v in tot.items()},
        "credit_share": float(tot["credit_eur"]) / float(tot["gross_eur"]),
        "partial_months": partial,
        "complete_months_only": complete,
        "gold_comparison": diffs,
        "published_total_differences": total_diffs,
        "contexts": contexts,
        "by_country": by_country.to_dict(orient="records"),
        "by_month": by_month.to_dict(orient="records"),
    }
    path = ROOT / "reports/checks/independent_check.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(out, indent=2, default=str), encoding="utf-8")
    print(f"Independent check {'PASSED' if passed else 'FAILED'}: net {tot['net_eur']:,.2f} EUR; "
          f"max group diff {diffs['max_abs_net_diff_eur']:.2e} EUR; FX disagreements {fx['fx_date_disagreements']}")
    con.close()
    return out


if __name__ == "__main__":
    raise SystemExit(0 if main()["passed"] else 1)
