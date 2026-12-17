# Test and verification evidence

All results below were produced in this run on 2026-12-17 in the build environment
(Linux-6.18.44-fc-v2771-x86_64-with-glibc2.39, Python 3.13.18, pandas 2.2.3, DuckDB 2.0.1).
They are not evidence of a run on the student's Windows PC. Earlier logs from 16 Dec 2026 are kept separately in `reports/baseline/`.

| Check | Command | Result | Evidence |
|---|---|---|---|
| Baseline reproduction (original code, unchanged) | original `src/pipeline.py` in a scratch copy | profile, quality, model and metrics identical to the original results | `reports/baseline/baseline_reproduced_2026-12-17.json` |
| Original overlap SQL on preserved Silver | `Audit/overlap.sql` | 22,523 lines, €447,663.67 (same as supplied) | `reports/baseline/overlap_sql_rerun_2026-12-17.txt` |
| Unit and build tests | `python -m pytest -q` | 35 tests, 0 failures, 0 errors (30 core + 5 S3 emulator tests; the S3 tests skip without boto3/moto) | `reports/tests/pytest_summary.json`, `pytest_junit.xml` |
| Two clean builds + repeat run | `python tools/verify_runs.py` | clean builds identical: True; repeat run identical: True; output version `00c586d7649e` | `reports/tests/verify_runs.json` |
| Failure paths | (same script) | missing Bronze → exit 2; changed Bronze → exit 2; wrong currency direction → exit 3; previous outputs unchanged: True | `reports/tests/verify_runs.json` |
| Cloud storage (S3) | `python -m pytest tests/test_cloud_s3.py -q` (local S3 emulator, moto 5.2.7); `cfn-lint cloud/retailiq_s3_bucket.yaml` | 5 passed: round-trip KPIs equal local (net €22,045,266.66, 40,077 invoices), no customer key uploaded, refuses a public or partly public bucket, refuses Silver/Bronze without a flag, detects a tampered object; template: no lint findings | `reports/cloud/s3_emulator_run.txt`, `reports/cloud/s3_verification_emulator.json` |
| Cloud storage on AWS | Stack `retailiq-datalake` (eu-central-1); `python3 cloud/s3_sync.py` in AWS CloudShell, 17 Dec 2026 | passed: 6 objects re-downloaded, hashes and encryption checked, no problems; KPIs from the S3 copy equal the local build (net €22,045,266.66, 40,077 positive invoices) | `reports/cloud/s3_verification_aws_2026-12-17.json` (script output, downloaded unchanged) |
| Independent SQL vs Gold | `python tools/independent_check.py` | passed: True | `reports/checks/independent_check.json` |
| Cross-surface reconciliation | `python tools/reconcile.py` | results.json: match, gold_mart_market_month: match, dashboard_payload: match, powerbi_expected_values: match, slides_and_notes: match; superseded figures in deliverables: 0 | `reports/checks/reconciliation.json` |
| Real-browser dashboard QA | `python tests/browser_qa.py` | 15/15 scenarios pass; console errors 0; external requests 0; horizontal overflow at 1366×768, 1920×1080, 1280×720: none | `reports/qa/browser_qa.json`, `reports/qa/screenshots/` |
| Notebook | `python tools/build_notebook.py` | executed top to bottom in a fresh kernel, 0 errors | `notebooks/RetailIQ_Analysis.ipynb` (+ `.html`) |
| Engine benchmark | `python benchmarks/benchmark_engines.py` | all engines return identical results | `reports/benchmark/` |
| Deck file | `validate.py` (OOXML checks) and LibreOffice render | passed; every page rendered and inspected | `Presentation/RetailIQ_Final_Presentation.pdf` |
| Package extraction test | unzip each package into a fresh folder, new venv from `requirements.txt` only, documented commands | submission: no Bronze → exit 2 with instructions; with Bronze → identical output version, 30 tests pass, browser QA passes; private archive (two ZIPs + restored Bronze) rebuilds to the same version; Git-ready tree: 14 unit tests pass, build tests skip | `reports/tests/extract_test.json` |

Browser: Chromium-based 158.0.8127.107 (headless, real rendering engine). Scenarios:

| Scenario | Result |
|---|---|
| Full dataset (all markets, Dec 2009–Dec 2011) | pass |
| United Kingdom | pass |
| Spain | pass |
| Germany | pass |
| Jan–Nov 2011 preset (all markets) | pass |
| Spain Jan–Nov 2011 | pass |
| Sparse market: Saudi Arabia | pass |
| Sparse market shows months without lines as ✕ (not zero) | pass |
| Short range: Germany Mar–Apr 2011 | pass |
| Empty result: Nigeria Jan–Nov 2011 | pass |
| Complete months only (excludes Dec 2011) | pass |
| Partial month alone: Dec 2011 | pass |
| Reset returns to full coverage | pass |
| Tooltip on hover and keyboard focus | pass |
| Rank markets outside the UK | pass |

Bugs found by these checks and fixed in this run (cause fixed, tests not weakened):
1. `fx.validate_rates` crashed when only one valid rate existed (gap statistic on an empty series) — found by `test_fx_duplicate_dates_rejected`.
2. Gold Parquet used nanosecond timestamps that Spark cannot read (`PARQUET_TYPE_ILLEGAL`) — found by the benchmark; writer now uses microseconds.
3. `test_no_join_inflation` first compared sums at 1e-6; the difference was floating-point summation order (1.8e-6 €) with identical row counts, so the test now uses the declared €0.01 KPI tolerance and keeps the exact row-count assertion.
4. Dashboard axis ticks rounded €7.5k to "€8k" — fixed formatting and re-tested.
5. The reconciliation step needed `python-pptx`, which was only optional, so a fresh install failed — found by the package extraction test; added to `requirements.txt`, import made to fail clearly, test repeated.
6. Unit-test fixtures reused customer numbers that exist in the real data — replaced with synthetic IDs 90001–90005 before packaging the public tree.

Not verified on this platform: Windows PowerShell (`run.ps1` written but not executed; the build ran on Linux), Power BI Desktop (no `.pbix` created), benchmark on the student's laptop, presentation timing (estimated from word count). Benchmark machine: Intel(R) Xeon(R) Processor @ 2.10GHz, 2 vCPU, 7.8 GB.
