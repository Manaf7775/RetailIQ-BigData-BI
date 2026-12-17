"""Fair engine comparison: Pandas vs DuckDB vs local PySpark.

Same input snapshot (Gold fact + date + country dims, Parquet), same logical
workload (market-month gross / credit / net / distinct positive invoices),
same output ordering and the same validation against one reference result.

Phases are timed separately where the engine allows it:
  startup      : creating the engine/session (Spark JVM; DuckDB connection)
  read         : loading Parquet into memory (Pandas only; DuckDB and Spark scan lazily)
  end_to_end   : read + execute + materialise into a sorted pandas DataFrame
Each engine gets WARMUP untimed runs, then REPEATS timed runs. Spark plans are
rebuilt from spark.read every repetition and no cache() is used, so no result
reuse happens across repetitions.

Run: python benchmarks/benchmark_engines.py [--repeats 5] [--no-spark]
"""
from __future__ import annotations

import argparse
import json
import os
import platform
import statistics
import time
from datetime import datetime, timezone
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
G = ROOT / "data/gold"
OUT = ROOT / "reports/benchmark"
FACT, DATE, COUNTRY = G / "fact_invoice_line.parquet", G / "dim_date.parquet", G / "dim_country.parquet"
COLS = ["date_key", "country_key", "invoice", "line_value_eur"]


def cpu_model() -> str:
    try:
        for line in Path("/proc/cpuinfo").read_text().splitlines():
            if line.startswith("model name"):
                return line.split(":", 1)[1].strip()
    except OSError:
        pass
    return platform.processor() or "unknown"


def mem_gb() -> float | None:
    try:
        for line in Path("/proc/meminfo").read_text().splitlines():
            if line.startswith("MemTotal"):
                return round(int(line.split()[1]) / 1024 / 1024, 1)
    except OSError:
        return None


def finish(df: pd.DataFrame) -> pd.DataFrame:
    return df[["month", "country", "gross_eur", "credit_eur", "net_eur", "positive_invoices"]].sort_values(
        ["month", "country"]).reset_index(drop=True)


def pandas_run() -> pd.DataFrame:
    f = pd.read_parquet(FACT, columns=COLS)
    d = pd.read_parquet(DATE, columns=["date_key", "month"])
    c = pd.read_parquet(COUNTRY, columns=["country_key", "country_label"])
    x = f.merge(d, on="date_key").merge(c, on="country_key")
    v = x["line_value_eur"]
    x["gross"] = v.where(v > 0, 0.0)
    x["credit"] = (-v).where(v < 0, 0.0)
    x["pos_inv"] = x["invoice"].where(v > 0)
    g = x.groupby(["month", "country_label"]).agg(gross_eur=("gross", "sum"), credit_eur=("credit", "sum"),
                                                   net_eur=("line_value_eur", "sum"), positive_invoices=("pos_inv", "nunique"))
    return finish(g.reset_index().rename(columns={"country_label": "country"}))


DUCK_SQL = f"""
SELECT d.month, c.country_label AS country,
       sum(CASE WHEN f.line_value_eur > 0 THEN f.line_value_eur ELSE 0 END) AS gross_eur,
       -sum(CASE WHEN f.line_value_eur < 0 THEN f.line_value_eur ELSE 0 END) AS credit_eur,
       sum(f.line_value_eur) AS net_eur,
       count(DISTINCT CASE WHEN f.line_value_eur > 0 THEN f.invoice END) AS positive_invoices
FROM read_parquet('{FACT.as_posix()}') f
JOIN read_parquet('{DATE.as_posix()}') d USING (date_key)
JOIN read_parquet('{COUNTRY.as_posix()}') c USING (country_key)
GROUP BY ALL ORDER BY 1, 2"""


def spark_query(spark):
    from pyspark.sql import functions as F
    f = spark.read.parquet(str(FACT)).select(*COLS)
    d = spark.read.parquet(str(DATE)).select("date_key", "month")
    c = spark.read.parquet(str(COUNTRY)).select("country_key", F.col("country_label").alias("country"))
    v = F.col("line_value_eur")
    return (f.join(d, "date_key").join(c, "country_key").groupBy("month", "country")
            .agg(F.sum(F.when(v > 0, v).otherwise(0.0)).alias("gross_eur"),
                 F.sum(F.when(v < 0, -v).otherwise(0.0)).alias("credit_eur"),
                 F.sum(v).alias("net_eur"),
                 F.countDistinct(F.when(v > 0, F.col("invoice"))).alias("positive_invoices"))
            .orderBy("month", "country"))


def timed(fn, repeats: int, warmup: int):
    for _ in range(warmup):
        fn()
    times, res = [], None
    for _ in range(repeats):
        t = time.perf_counter()
        res = fn()
        times.append(time.perf_counter() - t)
    return times, res


def validate(ref: pd.DataFrame, other: pd.DataFrame) -> dict:
    same_keys = ref[["month", "country"]].equals(other[["month", "country"]])
    m = {k: float(np.max(np.abs(ref[k].to_numpy() - other[k].to_numpy()))) for k in ["gross_eur", "credit_eur", "net_eur"]}
    inv = bool((ref["positive_invoices"].to_numpy() == other["positive_invoices"].to_numpy()).all())
    return {"same_groups_and_order": bool(same_keys), "max_abs_diff_eur": m, "positive_invoices_equal": inv,
            "valid": bool(same_keys and inv and max(m.values()) <= 0.01)}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repeats", type=int, default=5)
    ap.add_argument("--warmup", type=int, default=1)
    ap.add_argument("--no-spark", action="store_true")
    ap.add_argument("--spark-cores", type=int, default=os.cpu_count() or 2)
    a = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    rows, plan, env = [], None, {}

    t = time.perf_counter()
    _ = pd.read_parquet(FACT, columns=COLS)
    read_s = time.perf_counter() - t
    times, ref = timed(pandas_run, a.repeats, a.warmup)
    rows += [{"engine": "Pandas", "phase": "end_to_end", "run": i + 1, "seconds": s} for i, s in enumerate(times)]
    rows.append({"engine": "Pandas", "phase": "read_fact_only", "run": 1, "seconds": read_s})
    validations = {"Pandas": {"reference": True}}

    t = time.perf_counter()
    con = duckdb.connect()
    con.execute("SELECT 1").fetchall()
    rows.append({"engine": "DuckDB", "phase": "startup", "run": 1, "seconds": time.perf_counter() - t})
    times, dres = timed(lambda: finish(con.execute(DUCK_SQL).df()), a.repeats, a.warmup)
    rows += [{"engine": "DuckDB", "phase": "end_to_end", "run": i + 1, "seconds": s} for i, s in enumerate(times)]
    validations["DuckDB"] = validate(ref, dres)
    duck_threads = con.execute("SELECT current_setting('threads')").fetchone()[0]
    con.close()

    if not a.no_spark:
        try:
            os.environ.setdefault("SPARK_LOCAL_IP", "127.0.0.1")
            from pyspark.sql import SparkSession
            t = time.perf_counter()
            spark = (SparkSession.builder.master(f"local[{a.spark_cores}]").appName("RetailIQ-benchmark")
                     .config("spark.ui.enabled", "false").config("spark.sql.shuffle.partitions", str(a.spark_cores * 2))
                     .config("spark.driver.memory", "2g").getOrCreate())
            spark.sparkContext.setLogLevel("ERROR")
            rows.append({"engine": f"Spark local[{a.spark_cores}]", "phase": "startup", "run": 1, "seconds": time.perf_counter() - t})
            times, sres = timed(lambda: finish(spark_query(spark).toPandas()), a.repeats, a.warmup)
            rows += [{"engine": f"Spark local[{a.spark_cores}]", "phase": "end_to_end", "run": i + 1, "seconds": s} for i, s in enumerate(times)]
            validations[f"Spark local[{a.spark_cores}]"] = validate(ref, sres)
            q = spark_query(spark)
            plan = q._jdf.queryExecution().executedPlan().toString()
            formatted = q._sc._jvm.PythonSQLUtils.explainString(q._jdf.queryExecution(), "formatted") if hasattr(q._sc._jvm, "PythonSQLUtils") else plan
            q.collect()  # execute once so AQE finalises the plan
            final_plan = q._jdf.queryExecution().executedPlan().toString()
            env["spark"] = {"version": spark.version, "master": spark.sparkContext.master,
                            "default_parallelism": spark.sparkContext.defaultParallelism,
                            "fact_input_partitions": spark.read.parquet(str(FACT)).rdd.getNumPartitions(),
                            "shuffle_partitions_configured": a.spark_cores * 2,
                            "adaptive_execution": spark.conf.get("spark.sql.adaptive.enabled"),
                            "java": [l for l in os.popen("java -version 2>&1").read().splitlines() if "version" in l][:1]}
            (OUT / "spark_plan_initial.txt").write_text(plan, encoding="utf-8")
            (OUT / "spark_plan_final_after_aqe.txt").write_text(final_plan, encoding="utf-8")
            (OUT / "spark_plan_formatted.txt").write_text(formatted, encoding="utf-8")
            spark.stop()
        except Exception as e:  # keep the experiment honest: record why Spark did not run
            env["spark_error"] = repr(e)

    df = pd.DataFrame(rows)
    df.to_csv(OUT / "benchmark_runs.csv", index=False, float_format="%.6f")
    summary = (df.groupby(["engine", "phase"])["seconds"].agg(runs="count", median="median", min="min", max="max").reset_index())
    summary.to_csv(OUT / "benchmark_summary.csv", index=False, float_format="%.4f")
    env.update({"generated_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"), "cpu": cpu_model(),
                "logical_cpus": os.cpu_count(), "memory_gb": mem_gb(), "platform": platform.platform(),
                "python": platform.python_version(), "pandas": pd.__version__, "duckdb": duckdb.__version__,
                "duckdb_threads": duck_threads, "repeats": a.repeats, "warmup": a.warmup,
                "fact_rows": int(len(_)), "groups": int(len(ref)),
                "workload": "market-month gross/credit/net/distinct positive invoices from Gold Parquet (fact + date + country)",
                "validation": validations})
    (OUT / "benchmark_environment.json").write_text(json.dumps(env, indent=2), encoding="utf-8")
    print(summary.to_string(index=False))
    print(json.dumps(validations, indent=1))
    return 0 if all(v.get("valid", True) for v in validations.values() if isinstance(v, dict)) else 1


if __name__ == "__main__":
    raise SystemExit(main())
