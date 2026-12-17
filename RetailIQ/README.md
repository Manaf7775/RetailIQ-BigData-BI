# RetailIQ: net booked value and credit exposure

**Manaf Abbas · SRH University · Big Data and Business Intelligence (BST-CS4BD-08)**

Which markets and months contribute most to net booked invoice value, and where should a commercial manager investigate credits? A UK online retailer, 1 Dec 2009 – 9 Dec 2011, reported in EUR with ECB daily reference rates.

**Answer (verified build `00c586d7649e`).** Net booked value €22.05M (gross €23.75M − credits €1.70M, credit share 7.17%). The UK provides 84.9%; Ireland and the Netherlands lead elsewhere; November is the strongest complete month in both years. Only about half of credit value is merchandise credit, so the credit review should start with UK manual credits (€366k) and marketplace/bank fees (€333k). Details: `docs/06_FINDINGS_AND_RECOMMENDATIONS.md`.

## Quick demo (no installation)

Open `dashboard/RetailIQ_Dashboard.html` in Chrome or Edge. It is one offline file built from the Gold mart; no server, account or network. Tested screenshots for a fallback are in `reports/qa/screenshots/`.

## Rebuild everything (Windows PowerShell)

From this `RetailIQ` folder:

```powershell
.\run.ps1            # creates .venv, installs requirements, builds offline, runs the tests
.\run.ps1 -Clean     # same, after deleting derived outputs (Bronze is never touched)
Start-Process .\dashboard\RetailIQ_Dashboard.html
```

If PowerShell blocks scripts: `powershell -ExecutionPolicy Bypass -File .\run.ps1`. Manual equivalent:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe run_pipeline.py
.\.venv\Scripts\python.exe -m pytest -q
```

macOS/Linux: `python3 -m venv .venv && .venv/bin/pip install -r requirements.txt && .venv/bin/python run_pipeline.py && .venv/bin/python -m pytest -q`.

`run_pipeline.py` verifies the Bronze hashes, builds Silver, quarantine and Gold, runs the independent SQL check, rebuilds the dashboard and reconciles every surface. It prints the row accounting and KPIs and exits non-zero on any failure, leaving the previous outputs untouched. A full run takes about one minute.

**Status of platforms.** Verified on Linux (Python 3.13). The PowerShell script has not yet been run on Windows: run it once before the presentation.

## Data sources and acquisition

| Source | File (Bronze, read-only) | How to obtain |
|---|---|---|
| UCI Online Retail II (D. Chen, CC BY 4.0, doi:10.24432/C5CG6D) | `data/bronze/retail/online_retail_II.zip` | Supplied in the private archive, or download https://archive.ics.uci.edu/static/public/502/online+retail+ii.zip |
| ECB EXR.D.GBP.EUR.SP00.A (GBP per EUR) | `data/bronze/ecb/gbp_eur_daily.csv` | Supplied, or https://data-api.ecb.europa.eu/service/data/EXR/D.GBP.EUR.SP00.A?startPeriod=2009-11-25&endPeriod=2011-12-09&format=csvdata |

If you have the private archive, `.\restore_bronze.ps1 -From "<original handoff>\RetailIQ\data\bronze"` copies and hash-checks both files. **Offline (default):** the supplied files are used and their SHA-256 hashes must match `src/retailiq/config.py`. **Online refresh route:** move the old file aside and run `python run_pipeline.py --download-missing` (needs `pip install requests`). A downloaded file with a different hash stops the run unless you add `--accept-new-source`, because results would no longer be comparable.

## Layout

| Path | Contents |
|---|---|
| `run_pipeline.py`, `run.ps1` | Single entry point (Python) and Windows wrapper |
| `src/retailiq/` | `ingest` (Bronze), `overlap` (cross-sheet copies), `quality` (rules, profile), `fx` (ECB validation, as-of join), `model` (star schema, marts), `kpi` (the KPI contract), `pipeline` (orchestration, staged swap) |
| `sql/independent_check.sql`, `sql/analysis_queries.sql` | Independent recomputation from Silver; example analytical SQL |
| `tools/` | Independent check, reconciliation, reproducibility runs, notebook and document generators, deck builder |
| `tests/` | `test_units.py` (fixtures: overlap, FX, rules, KPIs, keys), `test_build.py` (integrity of the built outputs), `browser_qa.py` (real-browser dashboard checks) |
| `benchmarks/benchmark_engines.py` | Pandas vs DuckDB vs local PySpark |
| `notebooks/RetailIQ_Analysis.ipynb` (+ `.html`) | Executed notebook: profiling, quality, overlap evidence, integration checks, two interpreted Gold tables |
| `dashboard/` | Dashboard builder and the built HTML |
| `data/` | `bronze/` raw, `silver/`, `quarantine/`, `gold/` (private archive only for raw and customer-level files) |
| `reports/` | `pipeline/` (results.json, quality, marts as CSV), `checks/`, `tests/`, `qa/`, `benchmark/`, `baseline/` (superseded original figures, labelled) |
| `docs/` | 01 proposal and sources · 02 architecture and model · 03 data dictionary · 04 KPI contract · 05 quality and overlap report · 06 findings · 07 technology evaluation · 08 decisions, risks, governance · 09 test evidence · 10 AI use, limitations, reflection |

## Optional extras

`pip install -r requirements-optional.txt`, then: `python tests/browser_qa.py` (needs Chrome or Edge), `python benchmarks/benchmark_engines.py` (needs Java 17/21), `python tools/build_notebook.py`, `python tools/verify_runs.py` (two clean builds, a repeat run and failure paths, about 5 minutes).

## Cloud storage (AWS S3)

`cloud/README_AWS.md` creates a private, encrypted S3 bucket from `cloud/retailiq_s3_bucket.yaml` and publishes the verified Gold build with `python cloud\s3_sync.py --bucket <name> --region eu-central-1`. The script re-downloads everything and checks hashes and KPIs. Deployed and verified on AWS (eu-central-1) on 17 Dec 2026: `reports/cloud/s3_verification_aws_2026-12-17.json`.

## Data and privacy

Customer numbers are pseudonymous identifiers: they are kept only in the private archive (`data/silver`, `data/gold/dim_customer.parquet`, `data/gold/fact_invoice_line.parquet`) and never appear on the dashboard, slides or in the public source tree. Do not publish raw or customer-level data.

## Limitations

Booked value is not profit, cash or verified returns; credits include fees and manual adjustments. Two historical years, one retailer; December 2011 is partial; 22.8% of lines lack a customer ID; ECB daily rates are a reporting convention. See `docs/10_AI_USE_LIMITATIONS_AND_REFLECTION.md`, which also records how AI tools were used.
