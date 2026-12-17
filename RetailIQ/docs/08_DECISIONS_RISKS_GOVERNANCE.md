# Decisions, risks and governance

## Decision records

| # | Decision | Alternatives considered | Why | Evidence |
|---|---|---|---|---|
| ADR-1 | Exclude only paired cross-sheet copies (typed, null-safe, occurrence-numbered); keep the "Year 2010-2011" copy | Keep all rows; blanket DISTINCT; delete 1–9 Dec 2010 from one sheet; subtract a fixed amount | All 22,523 rows pair with equal multiplicity and identical invoices; DISTINCT would also delete 11,812 legitimate repeats; deleting a date range would be unsafe if a sheet held unmatched rows | `docs/05`, `reports/pipeline/overlap_evidence.json`, `scenario_comparison.csv` |
| ADR-2 | Quarantine all six "Adjust bad debt" lines (prefix A / code B) | Quarantine only the five negative prices (original rule) | They are write-offs, not bookings; the old rule let a +£11,062.06 write-off into gross | `data/quarantine/retail_rejected.parquet` |
| ADR-3 | Keep credit notes, zero-price lines, service codes and missing customer IDs; flag line types | Drop non-merchandise and unknown customers | Net booked value includes them; dropping would hide half the credit exposure; line type lets users separate them | `mart_credit_drivers`, `docs/06` |
| ADR-4 | Backward as-of FX join, 7-day tolerance, EUR = GBP ÷ rate | Inner join on date (loses weekends); forward fill without limit; nearest date (uses future rates) | Keeps every line without look-ahead beyond the same day; bounded staleness; direction verified from ECB metadata | `fx.py`, unit tests, DuckDB ASOF check |
| ADR-5 | Local Parquet medallion + DuckDB; Spark only as a measured experiment | Spark as the main engine; lakehouse table format; cloud | Data fit one machine; DuckDB fastest in the measured comparison; no concurrent writers | `docs/07` |
| ADR-6 | Deterministic hashed surrogate keys (48-bit) | Sequential keys from sorted values (original) | Original keys could change when a new code appeared; hashes are stable without a registry; collision-checked | `model.py`, `test_hash_keys_stable_across_snapshots` |
| ADR-7 | Staged build with atomic swap; pinned Bronze hashes | Overwrite in place | A failed run never leaves half-written outputs; a silently changed source stops the run | `reports/tests/verify_runs.json` |
| ADR-8 | Offline single-file HTML dashboard as the tested demo; Power BI as an editable handoff | Power BI only | Works without licences, network or server; Power BI Desktop was not available to validate a report | `dashboard/`, `PowerBI/README_PowerBI.md` |

## Risk register

| Risk | Likelihood / impact | Detection | Mitigation | Status |
|---|---|---|---|---|
| Duplicate rows from the sheet overlap inflate KPIs | Occurred / high | Typed overlap pairing | ADR-1; regression tests | Resolved (−€447,664) |
| Adjustment lines distort gross or credits | Occurred / medium | Rule profile | ADR-2; line-type split | Resolved |
| Credits read as returns | High / high | Line-type analysis | KPI contract wording; merchandise vs other split on every surface | Mitigated |
| FX inversion, gap or future rate | Low / high | Metadata check, lag tests, independent ASOF join | ADR-4 | Controlled |
| Same-day rate published after the invoice | Certain / low | Publication-time count (418,878 lines) | Stated as a retrospective convention | Accepted |
| Partial December 2011 compared with full months | High / high | `month_is_complete` | Flag, notice, "Complete months only" switch | Controlled |
| Small-base credit shares over-interpreted (Spain, Singapore) | High / medium | Gross base | "Small base" flag; euro amount shown with every share | Controlled |
| Missing customer IDs bias customer analysis | Certain / medium | Profile (22.8% of rows) | Unknown key 0; no customer-level claims | Accepted |
| Stale figures in slides or docs | Medium / high | `tools/reconcile.py` scan | Deck and docs generated from the verified build | Controlled |
| Customer identifiers leak into public material | Low / high | Packaging manifest; dashboard test | Customer-level data only in the private archive | Controlled |
| Windows run fails on presentation day | Medium / high | Not yet tested on Windows | `run.ps1`; dashboard already built and works offline | Open: student to run once |
| Power BI report not ready | High / medium | No Desktop available | Kit + expected values; HTML dashboard as fallback | Open |
| Presentation date and requirements unverified | Medium / high | Course Drive not accessible | No date on deck; confirm with lecturer | Open |

## Governance

* **Licensing and attribution.** UCI Online Retail II, CC BY 4.0: cite Chen (2012) and list transformations (see `docs/01`). ECB data: attribute the ECB and the series key; check ECB reuse terms before redistributing the raw CSV.
* **Privacy.** Customer numbers are pseudonymous but identify customers. They stay in Silver, Gold `dim_customer` and the private archive only; the dashboard, deck, notebook outputs and public source tree contain no customer identifiers. No attempt at re-identification.
* **Access and retention.** Keep the private archive on your own device; do not upload raw or customer-level data to public repositories. Delete scratch copies after submission.
* **Security.** No credentials, tokens or environment files are used or stored. The pipeline never downloads unless `--download-missing` is given.
* **Bias and limits.** One retailer, two years, UK-dominated; small markets have unstable ratios; booked value is not profit.
* **Lineage.** Source manifest with SHA-256; every Silver, quarantine and fact row carries its worksheet and row; overlap exclusions link to the retained twin; output version hash in `results.json` and on every surface.

## Dashboard review (eight-part checklist from the Days 5–6 checkpoint, self-assessed, no score claimed)

| Criterion | How the dashboard addresses it | Evidence |
|---|---|---|
| Purpose | Header states the decision: where net value is made and where to investigate credits | Screenshot `01_full_1366x768.png` |
| KPI definitions and ownership | Five definitions on the page; contract in `docs/04` with owner | Page footer section |
| Chart selection | Columns for months (net above, credits below the axis); ranked bars for markets; sortable table for credits | Screenshots |
| Visual hierarchy | Filters → scope line → cards → trend and ranking → credit table → definitions | Screenshots |
| Fair comparisons | Bars start at zero; partial month hatched and switchable; ranking without the UK; same-month-last-year comparison in EUR and GBP | `04_jan_nov_2011`, `08_ranking_excluding_uk` |
| Clarity | Whole-euro cards; amounts shown with shares; small-base flag; missing months marked ✕, not zero | `05_sparse_saudi` |
| Trust | Coverage, generation time and build version shown; values match independent SQL in 15 browser checks | `reports/qa/browser_qa.json` |
| Loading performance | One 236 KB file, no network requests, renders immediately | `browser_qa.json` (external requests: none) |

**Stakeholder, decision and trigger.** The commercial manager uses the page in a monthly review. The decision is which credits and markets to examine first. The trigger for action is a market or line type whose credit value is large in euros, or whose credit share is high on a gross base of at least €10,000; for the current data that points to UK manual credits and fees, then the two bulk reversals, then Spain.
