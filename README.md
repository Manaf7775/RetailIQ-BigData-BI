# RetailIQ: where net booked value is made, and where to investigate credits

**Manaf Abbas · SRH University · Big Data and Business Intelligence (BST-CS4BD-08)**

RetailIQ answers one management question for a UK online retailer: *which markets and months contribute most to net booked invoice value, and where should a commercial manager investigate credits?* It combines 1.07 million invoice lines from the UCI Online Retail II dataset (1 Dec 2009 – 9 Dec 2011) with European Central Bank daily GBP/EUR reference rates, in a reproducible medallion pipeline (Bronze → Silver → Gold) with a star schema, an independent SQL check and an offline BI dashboard.

## Results (verified build `00c586d7649e`)

| KPI | Value |
|---|---|
| Net booked value | **€22.05M** (gross €23.75M − credits €1.70M) |
| Credit share | **7.17%** of gross |
| Positive invoices | 40,077 |
| United Kingdom share of net value | **84.9%**; Ireland and the Netherlands lead the other markets |
| Strongest complete month | November in both years (€1.66M in 2010, €1.70M in 2011) |
| Credit composition | Only about half is merchandise credit; the rest is manual adjustments and marketplace/bank fees |

**Recommendation:** start the credit review with UK manual credits (€366k) and marketplace and bank fees (€333k), then two bulk orders reversed within minutes (€290k); treat Spain's 15.94% credit share as a small-base check. Booked value is not profit, cash or verified returns.

**Data-quality finding:** the two workbook sheets both contain 1–9 December 2010. All 22,523 overlapping rows are exact copies (typed, null-safe comparison of all eight fields, equal multiplicities, 1,088 identical invoices). Only the paired copies were excluded, each linked to its retained twin; a blanket `DISTINCT` would also have deleted 11,812 legitimate repeated lines. Every source row is accounted for once: 1,067,371 = 1,044,842 accepted + 22,523 overlap copies + 6 quarantined bad-debt adjustments.

## What is in this repository

| Path | Contents |
|---|---|
| [`Presentation/`](Presentation) | Final slide deck (PPTX and PDF, with speaker notes) and the speaker, demo and viva script |
| [`RetailIQ/dashboard/RetailIQ_Dashboard.html`](RetailIQ/dashboard/RetailIQ_Dashboard.html) | Offline interactive dashboard (download and open in Chrome or Edge) |
| [`RetailIQ/notebooks/`](RetailIQ/notebooks) | Executed notebook: profiling, quality, overlap evidence, integration checks, two interpreted Gold tables |
| [`RetailIQ/src/retailiq/`](RetailIQ/src/retailiq) | Pipeline package: ingest, overlap detection, validation, FX as-of join, star schema, KPI contract |
| [`RetailIQ/sql/`](RetailIQ/sql) | Independent recomputation from Silver and example analytical SQL (DuckDB) |
| [`RetailIQ/tests/`](RetailIQ/tests) | Unit tests on fixtures, build-integrity tests and real-browser dashboard QA |
| [`RetailIQ/docs/`](RetailIQ/docs) | Proposal and sources, architecture and star schema, data dictionary, KPI contract, quality report, findings, technology evaluation, decisions and risks, test evidence, AI use and limitations |
| [`RetailIQ/reports/`](RetailIQ/reports) | Machine-readable results, reconciliation, benchmark, QA screenshots, labelled baseline evidence |
| [`RetailIQ/cloud/`](RetailIQ/cloud) | AWS S3 storage: CloudFormation bucket template (private, encrypted, versioned, HTTPS-only) and an upload script that verifies hashes and KPIs after the round trip |
| [`PowerBI/`](PowerBI) | Power BI build kit: Power Query (M), DAX measures, theme and expected test values (not yet validated in Power BI Desktop) |
| [`Audit/`](Audit) | Audit report and requirement-by-requirement status matrix |

## Run it (Windows PowerShell)

The raw source files are not stored in this repository. Download them first (or run with `--download-missing`):

| File | Source |
|---|---|
| `RetailIQ/data/bronze/retail/online_retail_II.zip` | https://archive.ics.uci.edu/static/public/502/online+retail+ii.zip |
| `RetailIQ/data/bronze/ecb/gbp_eur_daily.csv` | https://data-api.ecb.europa.eu/service/data/EXR/D.GBP.EUR.SP00.A?startPeriod=2009-11-25&endPeriod=2011-12-09&format=csvdata |

```powershell
cd RetailIQ
.\run.ps1                                  # creates .venv, installs requirements, builds, runs the tests
Start-Process .\dashboard\RetailIQ_Dashboard.html
```

macOS/Linux: `cd RetailIQ && python3 -m venv .venv && .venv/bin/pip install -r requirements.txt && .venv/bin/python run_pipeline.py && .venv/bin/python -m pytest -q`.

The build verifies the source hashes, rebuilds every layer, runs an independent SQL check, rebuilds the dashboard and reconciles every reported figure; a failed check leaves the previous outputs untouched. Details: [`RetailIQ/README.md`](RetailIQ/README.md).

## Verification

35 automated tests pass (5 of them upload to and read back from a local S3 emulator); two clean builds and a repeat run produce identical outputs; missing or changed sources and a wrong currency direction stop the run safely; an independent DuckDB check matches every market-month to within €0.0000001; 15 real-browser dashboard checks pass. Evidence: [`RetailIQ/docs/09_TEST_EVIDENCE.md`](RetailIQ/docs/09_TEST_EVIDENCE.md). Verified on Linux (Python 3.13); the Gold layer is deployed to a private, encrypted S3 bucket in AWS Frankfurt and verified against the local build ([`RetailIQ/reports/cloud/s3_verification_aws_2026-12-17.json`](RetailIQ/reports/cloud/s3_verification_aws_2026-12-17.json)). The Windows script and the Power BI kit have not yet been validated.

## Data, attribution and AI use

* Chen, D. (2012). *Online Retail II* [Dataset]. UCI Machine Learning Repository. https://doi.org/10.24432/C5CG6D — CC BY 4.0. Transformations: typing, removal of duplicate cross-sheet copies and bad-debt write-offs, EUR conversion, aggregation.
* European Central Bank, series EXR.D.GBP.EUR.SP00.A (pounds per euro).
* Customer identifiers and raw files are excluded from this repository.
* AI tools were used to build and verify this project; see [`RetailIQ/docs/10_AI_USE_LIMITATIONS_AND_REFLECTION.md`](RetailIQ/docs/10_AI_USE_LIMITATIONS_AND_REFLECTION.md).
