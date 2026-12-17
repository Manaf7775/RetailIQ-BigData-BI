# Proposal, assessment basis and source register

## Stakeholder, question and decision

* **Stakeholder:** commercial manager of a UK online retailer with limited time.
* **Question:** which markets and months contribute most to net booked invoice value, and where should the manager investigate credits relative to positive bookings, 1 Dec 2009 – 9 Dec 2011?
* **Decision supported:** where to start a credit review and which markets to examine next. Descriptive and diagnostic only: no profit, cash, causal or current-market claims.
* **Trigger for action:** a market or line type whose credit value is large in euros, or whose credit share is high on a gross base of at least €10,000.
* **Success criteria (working brief):** two profiled independent sources; every source row reconciled; documented overlap policy; typed Silver with reason-coded quarantine; Gold with declared grain and valid keys; 3–5 defined KPIs; one working interaction; reproducible single entry point; consistent numbers on every surface.

## Assessment basis actually reviewed (17 Dec 2026)

| Source | Reviewed | What it establishes |
|---|---|---|
| Student's current assignment prompt (course map, Day 1–7 summary, Day 4 project/lab guidance, Days 5–6 checkpoint) | Yes, in full | Current task scope; course areas to evidence; Day 4 lab portfolio items (runnable notebook, quality report, two interpreted Gold tables, AI-use description); Days 5–6 checkpoint (documented layers, Silver typing and deduplication decisions, measured checks, declared Gold grain, single entry point, 3–5 KPIs, one interaction, eight-part dashboard review) |
| `RetailIQ_Project_Description.md` (handoff) | Yes, in full | Unofficial working specification; KPI table; baseline figures; open overlap issue. States it carries no official grade weights. |
| `START_HERE.md` (handoff) | Yes, in full | Contents of the handoff; Power BI not supplied; deck exists only as rendered PNGs, text and layout JSON |
| `Codex_Master_Prompt.md` (handoff) | Yes, as historical context only | Earlier instructions (6–8 minute script assumption, superseded by the current 10:30 target) |
| Course Google Drive folder `1o_dUWLttUwpbLNwCr31-7qR27RCAKzhN` | **Not accessible**: the connected Google Drive returned "not found" for the folder and no matching course files | No lecturer wording, rubric, marks or deadline could be verified. Nothing in this project claims them. |

Priority used: verified lecturer instructions (none available) → course checkpoints as summarised in the prompt → the working description. Lab exercises and illustrative examples are treated as guidance, not a binding rubric. Requested professional extras (Power BI, Spark comparison, browser QA) are marked as enhancements in the requirements matrix.

**Dates.** The project files say 17 December 2026 for the presentation and the course calendar reportedly disagrees. The deck therefore shows no date. Confirm the slot with the lecturer.

## Source register

| Property | UCI Online Retail II | ECB GBP/EUR reference rate |
|---|---|---|
| Provider and citation | Chen, D. (2012). *Online Retail II* [Dataset]. UCI Machine Learning Repository. https://doi.org/10.24432/C5CG6D | European Central Bank, series EXR.D.GBP.EUR.SP00.A |
| Acquisition URL | https://archive.ics.uci.edu/static/public/502/online+retail+ii.zip | https://data-api.ecb.europa.eu/service/data/EXR/D.GBP.EUR.SP00.A?startPeriod=2009-11-25&endPeriod=2011-12-09&format=csvdata |
| Licence / terms | CC BY 4.0 (attribution; transformations listed below) | ECB statistics reuse with attribution; check ECB terms before redistribution |
| Format and volume | ZIP (45,622,418 bytes) holding one XLSX (45,622,278 bytes), sheets of 525,461 and 541,910 rows, 8 fields | CSV, 533 observations, 32 columns |
| Grain and key | One invoice line; physical key = worksheet + row (invoice is not unique) | One daily observation; key = date |
| Coverage | 2009-12-01 07:45 to 2011-12-09 12:50 | 2009-11-25 to 2011-12-09 (buffer for earlier rates) |
| Snapshot hash (SHA-256) | `572e3627…67bfb` (ZIP) | `0eca73ec…767fc1` |
| Quality issues found | Sheet overlap 1–9 Dec 2010; missing customer IDs and descriptions; bad-debt write-offs; service codes; bulk reversals | 6 TARGET holidays with no value |

Full hashes, sizes and URLs: `reports/pipeline/source_manifest.json`. File modification time does not establish retrieval time; the files were supplied in the handoff, and the original manifest records the earlier download.

**Transformations of the UCI data (for CC BY attribution):** typed and trimmed fields; duplicate cross-sheet copies and six bad-debt lines excluded (kept for audit); EUR values added using ECB rates; aggregated to market-month marts.

## Five Vs, measured

| V | Measurement | Consequence |
|---|---|---|
| Volume | 1,067,371 rows; 45.6 MB workbook; Gold fact 12 MB as Parquet | Fits one machine; Spark measured but not required |
| Velocity | Frozen historical extract; daily business-day rates with gaps up to 5 days | Batch processing; 7-day as-of tolerance |
| Variety | XLSX with mixed cell types (numbers and text in the same column) + API CSV | Type-aware parsing; typed comparison for the overlap |
| Veracity | 22,523 duplicate copies; 243,007 missing customer IDs; 6 bad-debt lines; 6 holiday gaps | Quarantine, overlap exclusions, unknown customer key, FX checks |
| Value | A ranked credit-investigation list and market comparison for one manager | KPIs and dashboard built around that decision |

## Plan and history

Actual history only. Team roles, commits and meetings are not recorded in the handoff; add them yourself if they exist.

| Date | Work | Evidence |
|---|---|---|
| 16 Dec 2026 | Original pipeline, dashboard, 12-slide deck and docs produced with ChatGPT/Codex assistance | `reports/baseline/`, original handoff |
| 17 Dec 2026 | Audit, overlap investigation, pipeline rebuild, tests, benchmark, notebook, dashboard, Power BI kit, deck and docs revised with Claude | This repository; `docs/09_TEST_EVIDENCE.md` |
| To do (student) | Run `.\run.ps1` on Windows, rehearse, personal reflection, confirm institutional requirements | `docs/10_AI_USE_LIMITATIONS_AND_REFLECTION.md` |

Incremental processing (not implemented, not required): a daily job would land new files in Bronze with a date folder, use the maximum invoice timestamp already loaded as the watermark, re-run validation on the new slice, and accept late-arriving rates by re-matching lines whose 7-day window is still open. Retries would be safe because outputs are swapped in only after checks pass.
