"""Collect every number the slides use into reports/checks/deck_data.json.

All values come from the final build (independent check, results.json, Gold
marts, benchmark) or, for the before/after table, from the labelled baseline
evidence. The deck builder reads only this file, so slides cannot drift from
the verified build.
"""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
R = ROOT / "reports"


def m(v):
    return f"€{v/1e6:.2f}M"


def k(v):
    return f"€{v/1e3:,.0f}k"


def main() -> None:
    res = json.loads((R / "pipeline/results.json").read_text(encoding="utf-8"))
    chk = json.loads((R / "checks/independent_check.json").read_text(encoding="utf-8"))
    figs = json.loads((R / "checks/published_figures.json").read_text(encoding="utf-8"))
    base = json.loads((R / "baseline/baseline_results_2026-12-16.json").read_text(encoding="utf-8"))
    bmm = pd.read_csv(R / "baseline/baseline_monthly_market.csv")
    mm = pd.read_parquet(ROOT / "data/gold/mart_market_month.parquet")
    cd = pd.read_parquet(ROOT / "data/gold/mart_credit_drivers.csv".replace(".csv", ".parquet"))
    bench = pd.read_csv(R / "benchmark/benchmark_summary.csv")
    benv = json.loads((R / "benchmark/benchmark_environment.json").read_text(encoding="utf-8"))
    tests = json.loads((R / "tests/pytest_summary.json").read_text(encoding="utf-8")) if (R / "tests/pytest_summary.json").exists() else {}
    qa = json.loads((R / "qa/browser_qa.json").read_text(encoding="utf-8"))
    t, a, ov = chk["totals"], res["row_accounting"], res["overlap"]["pairs"][0]
    fxm = res["fx"]["matching"]

    by_c = mm.groupby("country")[["net_eur", "gross_eur", "credit_eur"]].sum().sort_values("net_eur", ascending=False)
    non_uk = by_c.drop("United Kingdom").head(9)
    months = mm[mm["month_is_complete"]].groupby("month")[["net_eur", "net_gbp"]].sum()
    lt = cd.groupby("line_type")["credit_eur"].sum().sort_values(ascending=False)
    other = lt.drop(["merchandise", "manual", "fees_charges"]).sum()
    uk = cd[cd["country"] == "United Kingdom"].set_index("line_type")["credit_eur"]
    top = pd.read_csv(R / "pipeline/top_credit_lines.csv")
    bulk = float(-top.loc[top["quantity"].abs() >= 10000, "line_value_eur"].sum())
    ctx = chk["contexts"]
    sc = {s["scenario"]: s for s in res["scenarios"]}

    bc = bmm.groupby("country")["net_eur"].sum()
    bmo = bmm.groupby("month")["net_eur"].sum()
    bsp = bmm[bmm["country"] == "Spain"]
    buk = bmm[bmm["country"] == "United Kingdom"]
    before_after = [
        ["Net booked value", m(base["metrics"]["net_eur"]), figs["net_eur"]],
        ["Gross positive value", m(base["metrics"]["gross_eur"]), figs["gross_eur"]],
        ["Credit value", m(base["metrics"]["credit_eur"]), figs["credit_eur"]],
        ["Credit share", f"{100*base['metrics']['credit_eur']/base['metrics']['gross_eur']:.2f}%", figs["credit_share"]],
        ["Positive invoices", f"{base['metrics']['distinct_positive_invoices']:,}", figs["positive_invoices"]],
        ["Accepted lines", f"{base['quality']['retail_accepted']:,}", f"{a['accepted']:,}"],
        ["December 2010 net", m(bmo['2010-12']), m(float(months.loc['2010-12', 'net_eur']))],
        ["UK share of net", f"{100*bc['United Kingdom']/bc.sum():.1f}%", figs["uk_share_of_net"]],
        ["Spain credit share", f"{100*bsp.credit_eur.sum()/bsp.gross_eur.sum():.2f}%", figs["spain_credit_share"]],
        ["UK credit share", f"{100*buk.credit_eur.sum()/buk.gross_eur.sum():.2f}%", figs["uk_credit_share"]],
        ["Top 5 market ranking", " > ".join(bc.sort_values(ascending=False).head(5).index.str.replace("United Kingdom", "UK")),
         " > ".join(by_c.head(5).index.str.replace("United Kingdom", "UK"))],
    ]
    med = lambda e, p: float(bench[(bench.engine.str.startswith(e)) & (bench.phase == p)]["median"].iloc[0])
    spark_name = next((e for e in bench.engine.unique() if e.startswith("Spark")), "Spark")
    n10, n11 = months.loc["2010-11"], months.loc["2011-11"]
    data = {
        "output_version": res["output_version"][:12],
        "generated_utc": res["generated_utc"],
        "figs": figs,
        "totals": {"net": t["net_eur"], "gross": t["gross_eur"], "credit": t["credit_eur"], "share": chk["credit_share"],
                   "invoices": t["positive_invoices"]},
        "rows": {"raw": a["raw_rows"], "accepted": a["accepted"], "overlap": a["overlap_excluded"], "quarantined": a["quarantined"],
                 "sheet1": res["profile"]["sheet_rows"]["Year 2009-2010"], "sheet2": res["profile"]["sheet_rows"]["Year 2010-2011"]},
        "fx": {"same_day": fxm["same_day"], "earlier": fxm["earlier_observation"], "unmatched": fxm["unmatched"],
               "max_lag": fxm["max_lag_days"], "before_pub": fxm["same_day_before_publication_time"],
               "obs": res["fx"]["rates"]["observations"], "valid": res["fx"]["rates"]["valid"]},
        "overlap": {"rows": ov["typed_pairs"], "invoices": ov["invoices"]["common"], "repeats": ov["within_sheet_repeat_occurrences"]["Year 2010-2011"],
                    "norm_only": ov["matches_only_after_normalisation"], "positional": ov["positional_identical_rows"],
                    "value_eur": sc["A_original_baseline"]["net_eur"] - sc["B_overlap_only"]["net_eur"]},
        "scenarios": [["Original baseline (no overlap handling)", sc["A_original_baseline"]["net_eur"]],
                      ["Adopted: paired copies + bad-debt lines excluded", sc["C_adopted_policy"]["net_eur"]],
                      ["Rejected: blanket DISTINCT on all fields", sc["D_blanket_distinct_rejected"]["net_eur"]]],
        "distinct_extra_removed": sc["B_overlap_only"]["lines"] - sc["D_blanket_distinct_rejected"]["lines"],
        "bad_debt_positive_eur": sc["B_overlap_only"]["net_eur"] - sc["C_adopted_policy"]["net_eur"],
        "model": res["model"],
        "uk_share": figs["uk_share_of_net"],
        "uk_net": m(float(by_c.loc["United Kingdom", "net_eur"])),
        "markets": [[c.replace("EIRE", "Ireland (EIRE)"), float(r.net_eur), float(r.credit_eur / r.gross_eur)] for c, r in non_uk.iterrows()],
        "months": [[mo, float(v)] for mo, v in months["net_eur"].items()],
        "nov": {"eur_2010": m(float(n10.net_eur)), "eur_2011": m(float(n11.net_eur)),
                "eur_change": f"{100*(n11.net_eur/n10.net_eur-1):+.1f}%", "gbp_change": f"{100*(n11.net_gbp/n10.net_gbp-1):+.1f}%"},
        "dec2011": figs["dec_2011_partial_net"], "dec2011_share": f"{100*ctx['all_markets_dec_2011_partial']['credit_share']:.1f}%",
        "credit_types": [["Merchandise credits", float(lt["merchandise"])], ["Manual adjustments", float(lt["manual"])],
                         ["Marketplace & bank fees", float(lt["fees_charges"])], ["Postage, discounts, other", float(other)]],
        "credit_type_shares": {"merch": f"{100*lt['merchandise']/lt.sum():.0f}%", "manual": f"{100*lt['manual']/lt.sum():.0f}%",
                               "fees": f"{100*lt['fees_charges']/lt.sum():.0f}%", "nonmerch": f"{100*(1-lt['merchandise']/lt.sum()):.0f}%"},
        "uk_manual": k(uk["manual"]), "uk_fees": k(uk["fees_charges"]),
        "bulk_reversals": k(bulk), "bulk_share": f"{100*bulk/t['credit_eur']:.0f}%",
        "spain": {"share": figs["spain_credit_share"], "share_2011": figs["spain_credit_share_jan_nov_2011"],
                  "gross": k(ctx["spain_full"]["gross_eur"]), "credit": k(ctx["spain_full"]["credit_eur"])},
        "credit_high_small": [[c, float(r.credit_eur / r.gross_eur), float(r.gross_eur)] for c, r in
                              by_c[by_c.gross_eur >= 10000].assign(s=lambda d: d.credit_eur / d.gross_eur).sort_values("s", ascending=False).head(4).iterrows()],
        "bench": {"duckdb": med("DuckDB", "end_to_end"), "pandas": med("Pandas", "end_to_end"), "spark": med("Spark", "end_to_end"),
                  "spark_start": med("Spark", "startup"), "spark_name": spark_name, "repeats": benv["repeats"],
                  "cpu": benv["cpu"], "cpus": benv["logical_cpus"], "mem": benv["memory_gb"],
                  "spark_version": benv.get("spark", {}).get("version"), "duckdb_version": benv["duckdb"], "pandas_version": benv["pandas"],
                  "partitions": benv.get("spark", {}).get("fact_input_partitions"), "shuffle": benv.get("spark", {}).get("shuffle_partitions_configured")},
        "tests": tests,
        "browser_scenarios": len(qa["scenarios"]), "browser_passed": qa["passed"],
        "before_after": before_after,
    }
    (R / "checks/deck_data.json").write_text(json.dumps(data, indent=2), encoding="utf-8")
    print("deck data written:", len(data), "keys")


if __name__ == "__main__":
    main()
