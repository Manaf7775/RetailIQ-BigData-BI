"""RetailIQ batch pipeline: Bronze -> Silver/quarantine -> Gold -> reports.

Outputs are written to a staging folder and only swapped into place after every
check passes, so a failed run never leaves half-written derived data.
"""
from __future__ import annotations

import hashlib
import json
import logging
import os
import platform
import shutil
import sys
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd

from . import config, fx, ingest, kpi, model, overlap, quality

log = logging.getLogger("retailiq")

TARGETS = {  # staging name -> final location
    "silver": config.DATA / "silver",
    "gold": config.DATA / "gold",
    "quarantine": config.DATA / "quarantine",
    "pipeline_reports": config.REPORTS / "pipeline",
}


class PipelineError(RuntimeError):
    pass


def setup_logging(log_file: Path | None = None) -> None:
    root = logging.getLogger("retailiq")
    root.setLevel(logging.INFO)
    for h in list(root.handlers):
        root.removeHandler(h)
        h.close()
    fmt = logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s", "%Y-%m-%d %H:%M:%S")
    sh = logging.StreamHandler(sys.stdout)
    sh.setFormatter(fmt)
    root.addHandler(sh)
    if log_file:
        fh = logging.FileHandler(log_file, encoding="utf-8")
        fh.setFormatter(fmt)
        root.addHandler(fh)


def clean_outputs() -> list[str]:
    """Remove derived outputs only. Bronze is never touched."""
    removed = []
    for path in [*TARGETS.values(), config.ROOT / ".build_staging", config.ROOT / ".build_previous"]:
        if path.exists():
            shutil.rmtree(path)
            removed.append(path.relative_to(config.ROOT).as_posix())
    return removed


def _write_parquet(df: pd.DataFrame, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    # Microsecond timestamps: nanosecond Parquet timestamps cannot be read by Spark and some BI tools.
    df.to_parquet(path, index=False, compression="zstd", coerce_timestamps="us", allow_truncated_timestamps=False)


def _frame_digest(df: pd.DataFrame, sort_cols: list[str]) -> str:
    """Order-independent digest of business content (floats rounded to 6 dp)."""
    d = df.sort_values(sort_cols).reset_index(drop=True)
    csv = d.to_csv(index=False, float_format="%.6f", lineterminator="\n")
    return hashlib.sha256(csv.encode("utf-8")).hexdigest()


def _swap_into_place(staging: Path) -> None:
    previous = config.ROOT / ".build_previous"
    if previous.exists():
        shutil.rmtree(previous)
    previous.mkdir(parents=True)
    moved = []
    try:
        for name, target in TARGETS.items():
            target.parent.mkdir(parents=True, exist_ok=True)
            if target.exists():
                os.replace(target, previous / name)
                moved.append((name, target))
            os.replace(staging / name, target)
    except Exception:
        for name, target in moved:  # restore the last good outputs
            if target.exists():
                shutil.rmtree(target)
            os.replace(previous / name, target)
        raise
    shutil.rmtree(previous)
    shutil.rmtree(staging)


def scenario_table(typed: pd.DataFrame, overlap_ids: set, rejected_ids: set, rates: pd.DataFrame) -> pd.DataFrame:
    """Sensitivity of the KPIs to the overlap and adjustment decisions."""
    t = typed.loc[typed["invoice_ts"].notna() & typed["quantity_raw"].notna() & typed["unit_price_gbp"].notna()].copy()
    t = fx.asof_join(t, rates)
    t = t.loc[t["gbp_per_eur"].notna()]
    t["line_value_eur"] = t["quantity_raw"] * t["unit_price_gbp"] / t["gbp_per_eur"]
    neg_price = t["unit_price_gbp"] < 0
    bad_debt = t["invoice_prefix"].eq("A") | t["stock_code"].eq("B")
    in_overlap = t["line_id"].isin(overlap_ids)
    distinct_mask = ~typed.loc[t.index].duplicated(subset=["invoice", "stock_code", "description", "quantity_raw",
                                                           "invoice_ts", "unit_price_gbp", "customer_id", "country"])
    rows = []
    for name, keep, note in [
        ("A_original_baseline", ~neg_price, "No overlap handling; negative-price lines quarantined (original rule)."),
        ("B_overlap_only", ~neg_price & ~in_overlap, "Paired cross-sheet copies excluded; original quarantine rule."),
        ("C_adopted_policy", ~t["line_id"].isin(rejected_ids) & ~in_overlap,
         "Adopted: paired copies excluded and all six bad-debt adjustment lines quarantined."),
        ("D_blanket_distinct_rejected", ~neg_price & distinct_mask,
         "Rejected alternative: DISTINCT on all fields also deletes legitimate repeated lines inside one sheet."),
    ]:
        k = kpi.compute(t.loc[keep])
        rows.append({"scenario": name, "lines": int(keep.sum()), **k, "note": note})
    return pd.DataFrame(rows)


def run(download_missing: bool = False, accept_new_source: bool = False) -> dict:
    run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ") + "-" + uuid.uuid4().hex[:6]
    t0 = time.perf_counter()
    staging = config.ROOT / ".build_staging"
    if staging.exists():
        shutil.rmtree(staging)
    rep = staging / "pipeline_reports"
    rep.mkdir(parents=True)
    setup_logging(rep / "pipeline.log")
    log.info("RetailIQ run %s started in %s", run_id, config.ROOT)
    timings = {}

    # 1 Bronze
    t = time.perf_counter()
    manifest = ingest.verify_bronze(download_missing, accept_new_source)
    raw, wb_meta = ingest.read_workbook()
    ecb_raw = ingest.read_ecb()
    timings["bronze_read_s"] = time.perf_counter() - t

    # 2 Typing and profile
    t = time.perf_counter()
    typed = ingest.type_raw(raw)
    profile = quality.profile_raw(raw, typed)
    log.info("Profiled %s raw rows across %s sheets", profile["rows"], len(profile["sheet_rows"]))

    # 3 Cross-sheet overlap (on original cell types)
    excluded, overlap_ev = overlap.detect_overlap(raw)
    overlap_ids = set(excluded["line_id"])
    remaining = typed.loc[~typed["line_id"].isin(overlap_ids)]

    # 4 Validation rules
    accepted_pre_fx, rejected, rule_counts = quality.apply_rules(remaining)

    # 5 FX
    rates, fx_rejected, fx_profile = fx.validate_rates(ecb_raw)
    joined = fx.asof_join(accepted_pre_fx, rates)
    no_fx = joined["gbp_per_eur"].isna()
    rule_counts["no_fx_within_7_days"] = int(no_fx.sum())
    if no_fx.any():
        extra = joined.loc[no_fx].assign(rejection_reasons="no_fx_within_7_days", primary_reason="no_fx_within_7_days")
        rejected = pd.concat([rejected, extra], ignore_index=True)
    silver = joined.loc[~no_fx].copy()
    fx_match = fx.fx_match_profile(joined)
    silver["line_value_gbp"] = silver["quantity"].astype("int64") * silver["unit_price_milli_gbp"].astype("int64") / 1000.0
    silver["line_value_eur"] = silver["line_value_gbp"] / silver["gbp_per_eur"]
    silver["line_type"] = quality.classify_line_type(silver["stock_code"])
    silver["fx_lag_days"] = silver["fx_lag_days"].astype("int16")
    timings["silver_s"] = time.perf_counter() - t

    accounting = {
        "raw_rows": int(len(typed)),
        "accepted": int(len(silver)),
        "quarantined": int(len(rejected)),
        "overlap_excluded": int(len(excluded)),
    }
    accounting["reconciles"] = accounting["raw_rows"] == accounting["accepted"] + accounting["quarantined"] + accounting["overlap_excluded"]
    ids = pd.concat([silver["line_id"], rejected["line_id"], excluded["line_id"]])
    accounting["each_row_in_exactly_one_category"] = bool(ids.is_unique and len(ids) == len(typed))
    if not (accounting["reconciles"] and accounting["each_row_in_exactly_one_category"]):
        raise PipelineError(f"Row accounting failed: {accounting}")
    log.info("Row accounting %s", accounting)

    # 6 Gold
    t = time.perf_counter()
    dims = model.build_dimensions(silver)
    fact = model.build_fact(silver, dims)
    marts = model.build_marts(fact, dims)
    checks = model.integrity_checks(fact, dims, marts)
    problems = {k: v for k, v in checks.items() if (k.endswith(("duplicates", "duplicate_keys", "orphan_fact_rows",
                "after_invoice_date", "over_tolerance")) and v != 0)
                or (isinstance(v, bool) and not v) or (k == "mart_net_minus_fact_net_eur" and abs(v) > kpi.TOLERANCE_EUR)}
    if problems:
        raise PipelineError(f"Gold integrity checks failed: {problems}")
    timings["gold_s"] = time.perf_counter() - t

    # 7 Metrics
    mm = marts["mart_market_month"]
    totals = kpi.compute(fact.assign(invoice=fact["invoice"]))
    complete = mm[mm["month_is_complete"]]
    totals_complete = {
        "gross_eur": float(complete["gross_eur"].sum()), "credit_eur": float(complete["credit_eur"].sum()),
        "net_eur": float(complete["net_eur"].sum()), "positive_invoices": int(complete["positive_invoices"].sum()),
    }
    totals_complete["credit_share"] = kpi.credit_share(totals_complete["credit_eur"], totals_complete["gross_eur"])
    by_country = (mm.groupby("country")[["gross_eur", "credit_eur", "net_eur", "positive_invoices", "lines",
                                          "credit_merchandise_eur", "credit_non_merchandise_eur", "net_gbp"]]
                  .sum().sort_values("net_eur", ascending=False))
    by_country["credit_share"] = by_country["credit_eur"] / by_country["gross_eur"].where(by_country["gross_eur"] > 0)
    by_country["share_of_net"] = by_country["net_eur"] / by_country["net_eur"].sum()
    by_month = mm.groupby(["month", "month_is_complete"])[["gross_eur", "credit_eur", "net_eur", "net_gbp", "positive_invoices"]].sum().reset_index()
    credit_by_type = (silver.loc[silver["line_value_eur"] < 0].groupby("line_type")["line_value_eur"]
                      .agg(credit_lines="count", credit_eur=lambda s: -s.sum()).sort_values("credit_eur", ascending=False))
    top_credit = (silver.loc[silver["line_value_eur"] < 0]
                  .nsmallest(15, "line_value_eur")[["invoice", "invoice_date", "country", "stock_code", "description",
                                                     "line_type", "quantity", "unit_price_gbp", "line_value_gbp", "line_value_eur", "line_id"]])

    scenarios = scenario_table(typed, overlap_ids, set(rejected["line_id"]), rates)

    # 8 Write staged outputs
    t = time.perf_counter()
    silver_cols = ["line_id", "source_sheet", "source_row", "invoice", "invoice_prefix", "stock_code", "description",
                   "quantity", "invoice_ts", "invoice_date", "unit_price_gbp", "unit_price_milli_gbp", "customer_id",
                   "country", "fx_date", "gbp_per_eur", "fx_lag_days", "line_value_gbp", "line_value_eur", "line_type"]
    _write_parquet(silver[silver_cols].reset_index(drop=True), staging / "silver" / "invoice_lines.parquet")
    _write_parquet(rates, staging / "silver" / "fx_rates.parquet")
    q_cols = ["line_id", "source_sheet", "source_row", "invoice", "invoice_prefix", "stock_code", "description",
              "quantity_raw", "invoice_ts", "unit_price_gbp", "customer_id", "country", "rejection_reasons", "primary_reason"]
    _write_parquet(rejected[q_cols].reset_index(drop=True), staging / "quarantine" / "retail_rejected.parquet")
    _write_parquet(fx_rejected.reset_index(drop=True).astype({"obs_status": "string", "time_period_raw": "string", "obs_value_raw": "string"}),
                   staging / "quarantine" / "fx_rejected.parquet")
    _write_parquet(excluded, staging / "quarantine" / "overlap_excluded.parquet")
    for name, df in {**dims, "fact_invoice_line": fact, **marts}.items():
        _write_parquet(df, staging / "gold" / f"{name}.parquet")

    # Aggregate, non-personal extracts for BI tools and slides
    mm.to_csv(rep / "mart_market_month.csv", index=False, float_format="%.6f")
    marts["mart_credit_drivers"].to_csv(rep / "mart_credit_drivers.csv", index=False, float_format="%.6f")
    by_country.reset_index().to_csv(rep / "country_summary.csv", index=False, float_format="%.6f")
    by_month.to_csv(rep / "month_summary.csv", index=False, float_format="%.6f")
    credit_by_type.reset_index().to_csv(rep / "credit_by_line_type.csv", index=False, float_format="%.6f")
    top_credit.to_csv(rep / "top_credit_lines.csv", index=False, float_format="%.4f")
    scenarios.to_csv(rep / "scenario_comparison.csv", index=False, float_format="%.6f")
    pd.DataFrame([{"rule": r, "failures": n, "description": quality.RULE_DESCRIPTIONS[r]} for r, n in rule_counts.items()]
                 ).to_csv(rep / "quality_rules.csv", index=False)
    pd.DataFrame([{"category": k, "rows": v} for k, v in accounting.items() if isinstance(v, int) and not isinstance(v, bool)]
                 ).to_csv(rep / "row_accounting.csv", index=False)
    rejected[["line_id", "invoice", "stock_code", "unit_price_gbp", "rejection_reasons"]].to_csv(rep / "quarantine_summary.csv", index=False)
    (rep / "overlap_evidence.json").write_text(json.dumps(overlap_ev, indent=2, default=str), encoding="utf-8")
    ingest.write_manifest(manifest, wb_meta, rep / "source_manifest.json")

    output_version = hashlib.sha256("".join([
        _frame_digest(mm, ["month", "country"]),
        _frame_digest(fact[["line_id", "invoice", "date_key", "country_key", "product_key", "customer_key",
                            "quantity", "line_value_milli_gbp", "gbp_per_eur", "line_value_eur"]], ["line_id"]),
        *[_frame_digest(d, [d.columns[0]]) for d in dims.values()],
    ]).encode()).hexdigest()
    timings["write_s"] = time.perf_counter() - t

    result = {
        "run_id": run_id,
        "generated_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "input_snapshot": {m["path"]: m["sha256"] for m in manifest},
        "output_version": output_version,
        "policy": {
            "overlap": f"Exclude only rows paired on all eight original fields (typed, null-safe, occurrence-numbered) "
                       f"in the non-precedence sheet; retained sheet = {config.SHEET_PRECEDENCE[0]}.",
            "fx": f"Latest valid ECB GBP-per-EUR observation on or before the invoice date, max {config.FX_TOLERANCE_DAYS} days; EUR = GBP / rate.",
            "quarantine": "Lines failing any validation rule, including all bad-debt adjustment lines (invoice prefix A / stock code B).",
        },
        "row_accounting": accounting,
        "rule_failures": rule_counts,
        "profile": profile,
        "overlap": overlap_ev,
        "fx": {"rates": fx_profile, "matching": fx_match},
        "model": {name: int(len(df)) for name, df in {**dims, "fact_invoice_line": fact, **marts}.items()},
        "integrity": checks,
        "kpis_full_coverage": totals,
        "kpis_complete_months_only": totals_complete,
        "coverage": {
            "first_invoice": str(silver["invoice_ts"].min()), "last_invoice": str(silver["invoice_ts"].max()),
            "partial_months": sorted(mm.loc[~mm["month_is_complete"], "month"].unique().tolist()),
            "complete_months": int(mm.loc[mm["month_is_complete"], "month"].nunique()),
        },
        "top_markets": [
            {"country": c, "net_eur": float(r.net_eur), "gross_eur": float(r.gross_eur), "credit_eur": float(r.credit_eur),
             "credit_share": None if pd.isna(r.credit_share) else float(r.credit_share), "share_of_net": float(r.share_of_net),
             "positive_invoices": int(r.positive_invoices)}
            for c, r in by_country.head(12).iterrows()
        ],
        "credit_by_line_type": {k: float(v) for k, v in credit_by_type["credit_eur"].items()},
        "scenarios": scenarios.drop(columns="note").to_dict(orient="records"),
        "timings_s": {k: round(v, 3) for k, v in timings.items()},
        "environment": {
            "python": platform.python_version(), "platform": platform.platform(), "machine": platform.machine(),
            "logical_cpus": os.cpu_count(), "pandas": pd.__version__, "numpy": np.__version__,
            "duckdb": duckdb.__version__, "pyarrow": __import__("pyarrow").__version__,
        },
    }
    result["runtime_s"] = round(time.perf_counter() - t0, 3)
    (rep / "results.json").write_text(json.dumps(result, indent=2, default=str), encoding="utf-8")

    for h in list(logging.getLogger("retailiq").handlers):  # release log file before moving it
        if isinstance(h, logging.FileHandler):
            h.close()
            logging.getLogger("retailiq").removeHandler(h)
    _swap_into_place(staging)
    log.info("Run %s complete in %.1f s; output version %s", run_id, result["runtime_s"], output_version[:16])
    hist = config.LOGS / "run_history.jsonl"
    hist.parent.mkdir(parents=True, exist_ok=True)
    with hist.open("a", encoding="utf-8") as f:
        f.write(json.dumps({"run_id": run_id, "generated_utc": result["generated_utc"], "status": "success",
                            "output_version": output_version, "runtime_s": result["runtime_s"],
                            "accepted": accounting["accepted"]}) + "\n")
    return result
