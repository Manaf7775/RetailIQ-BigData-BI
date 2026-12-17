# Technology evaluation

## Engine comparison: Pandas vs DuckDB vs local PySpark

Script: `benchmarks/benchmark_engines.py`. Results: `reports/benchmark/benchmark_summary.csv`, `benchmark_runs.csv`, `benchmark_environment.json`, Spark plans `spark_plan_*.txt`.

**Fair set-up.** Same input snapshot (Gold Parquet: fact + date + country dimensions, build `00c586d7649e`), same logical workload (market-month gross, credit, net and distinct positive invoices, 594 groups), same ordering, results materialised into a sorted pandas DataFrame and validated against one reference (all engines identical: max difference ≤ €0.0000002, invoice counts equal). One untimed warm-up, then 5 timed repetitions; the Spark query is rebuilt from `spark.read` each time and nothing is cached. No hard-coded row counts.

**Environment (measured).** Intel Xeon @ 2.10 GHz, 2 vCPU, 7.8 GB RAM, Linux; Python 3.13.18, pandas 2.2.3, DuckDB 2.0.1 (2 threads), PySpark 4.3.0 `local[2]` on OpenJDK 21, 2 input partitions, 4 shuffle partitions configured, adaptive execution on.

| Engine | Phase | Median (s) | Min–max (s) |
|---|---|---|---|
| DuckDB | end-to-end (scan + join + aggregate + materialise) | 0.27 | 0.21–0.28 |
| DuckDB | connection start | 0.07 | – |
| Pandas | end-to-end (read 3 Parquet files + merge + group) | 0.75 | 0.70–0.89 |
| Pandas | read fact only | 0.19 | – |
| Spark local[2] | end-to-end | 1.48 | 1.37–1.89 |
| Spark local[2] | session start (JVM) | 6.51 | – |

An earlier complete run in the same session (before a logging fix) gave medians of 0.25 s, 0.81 s and 1.45 s with a 5.8 s Spark start: the same order, with run-to-run variation of about ±10%.

Spark reads lazily, so its read, execute and materialise phases cannot be separated without changing the work; the table reports what can be separated honestly.

**Reading the Spark plan** (`spark_plan_final_after_aqe.txt`, bottom-up): Parquet scan reading only `invoice, date_key, country_key, line_value_eur` (column pruning) → the small date and country tables are broadcast to every task, so the joins need no shuffle → partial hash aggregate per partition → **Exchange hashpartitioning** (shuffle 1, to group rows for the distinct count) → merge → **Exchange hashpartitioning** by month and country (shuffle 2) → final aggregate → **Exchange rangepartitioning** + sort (shuffle 3). Nothing runs until `toPandas()` triggers the job (lazy evaluation). Adaptive execution coalesced the shuffle partitions at run time. Partial-then-final aggregation is the MapReduce combine/reduce pattern.

**Local parallelism vs a cluster.** `local[2]` is two worker threads in one JVM on one machine. On a cluster, HDFS would store the Parquet files as replicated blocks on data nodes, YARN would allocate executors close to those blocks, and the three shuffles would move data across the network. Skew would matter: the United Kingdom holds 92% of lines, so any partitioning by country would overload one task.

**Conclusion.** No universal winner. At about one million rows the in-process vectorised engine (DuckDB) is fastest; Spark's coordination (JVM start, task scheduling, shuffles) costs more than it saves. Spark becomes worthwhile when data no longer fit one machine or must be read from distributed storage. The timings were measured on the build machine; rerun on your own laptop before quoting exact numbers.

Earlier evidence (16 Dec 2026, a simpler country-sum query, 3 runs, 9 CPUs) is kept in the private archive under `baseline_evidence/`; it is not comparable with these results.

## Storage and platform options

| Option | Status | Helps when | Cost or risk for RetailIQ |
|---|---|---|---|
| Local Parquet + DuckDB SQL | Deployed | Columnar scans, compression, pruning; one analyst, one machine | No ACID, no concurrent writers, no time travel |
| Transactional lakehouse table (Delta Lake / Iceberg) | Proposed | Several writers, incremental MERGE, time travel for audits | Extra format and tooling; no demonstrated need with one batch job |
| Document NoSQL (e.g. MongoDB) | Not needed | Evolving catalogue attributes, key lookups by product | Weaker joins for star-schema analytics; must choose consistency (e.g. majority writes), replication and a shard key (stock code would skew towards popular items) |
| Cloud object storage + managed compute | Proposed sketch | Scheduled refresh, shared access, central audit | Spend and governance: private bucket, IAM roles per layer, encryption, budget alerts, no customer data in public locations |
| Spark cluster (HDFS + YARN) | Measured locally only | Data far beyond one machine's memory | Start-up and shuffle overhead at this size |

Only infrastructure that solves a demonstrated problem was built. A predictive extension (e.g. forecasting monthly credits) would need a stated business use, a chronological hold-out (train on 2010, test on 2011), leakage checks (no future rates or later credit notes in features) and a naïve seasonal baseline; with two years of data it is not justified here.
