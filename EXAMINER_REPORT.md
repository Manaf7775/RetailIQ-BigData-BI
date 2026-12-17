# RetailIQ examiner report (17 Dec 2026, build `00c586d7649e`)

## 1. Readiness verdict and outstanding risks

**Verdict: ready to present and submit as a verified core, with four open items that need you.** The numbers are now defensible: every source row is accounted for, an independent SQL path reproduces every KPI to below €0.0000001, two clean builds and a repeat run are identical, and every surface (results, Gold, dashboard, Power BI test values, slides and notes) carries the same figures. No grade is implied; no rubric, marks or deadline could be verified because the course Drive folder was not accessible.

| Outstanding risk | Evidence | Mitigation in place |
|---|---|---|
| `run.ps1` never executed on Windows | Build verified on Linux only (`docs/09`) | Dashboard and deck already built; run `.\run.ps1` once before the talk |
| Power BI report not built or validated | No Power BI Desktop available | Editable kit with expected values; HTML dashboard is the tested demo |
| Talk length not measured | 9:44 estimated from word count (+~0:45 transitions) | Rehearse with a timer; cut backup material first |
| Lecturer requirements and date unverified | Drive folder "not found" | No date on cover; requirements from course map + working brief |

## 2. What changed, why it mattered, effect on the answer

| Change | Why | Effect |
|---|---|---|
| Excluded 22,523 cross-sheet copies (1–9 Dec 2010), each linked to its retained twin | Both sheets contained the same rows: typed, null-safe match on all 8 fields, equal multiplicity, 1,088 identical invoices, 0 unmatched | Net −€447,663.67; December 2010 €1.33M → €0.89M |
| Quarantined all six bad-debt write-offs (not just the five negative prices) | A +£11,062.06 write-off was counted in gross | Net −€12,622.88 (Aug 2011) |
| Split credits by line type | Half of credit value is manual adjustments and marketplace/bank fees | Recommendation now starts with UK manual credits (€366k) and fees (€333k), not Spain |
| Rebuilt pipeline (staged swap, pinned hashes, offline, hashed keys, FX direction checks) | Original overwrote in place, needed `requests`, modified Bronze, unstable keys | Reproducible; failure leaves last good outputs |
| Dashboard rebuilt and browser-tested | Missing months drawn as zero; no partial-month handling; DOM-only test | 15/15 real-browser checks pass |
| Editable deck from verified data; notebook; benchmark; Power BI kit | Missing or unfair before | See §3 |

**Answer now:** net booked value **€22,045,266.66** (gross €23,747,490.67 − credits €1,702,224.01; credit share **7.17%**; **40,077** positive invoices). UK **84.9%** of net; Ireland and the Netherlands lead elsewhere (ranking unchanged); November is the strongest complete month in both years (€1.66M, €1.70M). December 2010 vs 2009 is flat in EUR (−0.1%) but −6.4% in GBP: the exchange rate hid a decline.

## 3. Requirement status

Full matrix: `Audit/REQUIREMENTS_MATRIX.md` — 30 Verified, 5 Partial, 1 Blocked, 1 Out of scope, 0 Missing.
Partial: R11 Windows run not executed · R25 Power BI not validated · R28/R29 timing estimated, not rehearsed · R34 team roles not recorded (add only if real). Blocked: R03 course Drive. Out of scope: R36 ML extension (not justified).
Key evidence: `RetailIQ/docs/05` (quality and overlap), `docs/06` (findings), `docs/09` (tests), `reports/checks/independent_check.json`, `reports/checks/reconciliation.json`, `reports/tests/verify_runs.json`, `reports/qa/browser_qa.json`, `reports/tests/extract_test.json`.

## 4. Files

**Submit** (unless your lecturer specifies otherwise): `RetailIQ_Submission.zip` — or from it: `Presentation/RetailIQ_Final_Presentation.pptx` (+ PDF), `RetailIQ/notebooks/RetailIQ_Analysis.ipynb` (+ HTML), `RetailIQ/dashboard/RetailIQ_Dashboard.html`, `RetailIQ/docs/`, `RetailIQ/README.md`, source code.
**Open for the demo:** `RetailIQ_Dashboard.html` (Chrome/Edge, Reset first), the PPTX, and `reports/qa/screenshots/` as fallback; follow `Speaker_Script_Demo_and_Viva.md`.
**Keep private:** `RetailIQ_Private_Working_Archive.zip` + `RetailIQ_Private_Silver.zip` (customer-level Silver and Gold, all logs, authoring prompts, original handoff evidence) and the raw Bronze files, which stay in your original handoff folder (`restore_bronze.ps1` copies them). Do not upload any of these publicly.

## 5. Commands run and results (Linux build environment, Python 3.13; not your PC)

| Command | Result |
|---|---|
| Original `src/pipeline.py` rerun unchanged | Baseline reproduced exactly |
| `python run_pipeline.py --clean` | exit 0; raw 1,067,371 = 1,044,842 + 22,523 + 6; output version `00c586d7649e` |
| `python -m pytest -q` | 30 passed |
| `python tools/verify_runs.py` | 2 clean builds + repeat run identical; failure paths exit 2/2/3, previous outputs kept |
| `python tests/browser_qa.py` | 15/15 pass; 0 console errors; 0 network requests; no overflow at 1366×768, 1920×1080, 1280×720 |
| `python tools/build_notebook.py` | fresh kernel, 0 errors |
| `python benchmarks/benchmark_engines.py` | identical results; medians DuckDB 0.27 s, Pandas 0.75 s, Spark local[2] 1.48 s (+6.5 s start) |
| Deck `validate.py` + LibreOffice render | passed; all 18 pages inspected |
| Extraction test of every ZIP with a fresh venv | passed (after fixing a missing `python-pptx` requirement it exposed); private archive rebuilds to the same version once Bronze is restored |

Not verified: Windows PowerShell, Power BI Desktop, your laptop's benchmark, a timed rehearsal.

## 6. Actions only you can take (by urgency)

1. **Confirm today's slot and any lecturer requirements** (duration, file format, submission channel); the project files claim 17 Dec 2026 but this is unverified.
2. **Run `.\run.ps1` once on your PC** (see `MANIFEST.md`) and check the last lines match §5; then open the dashboard and do the demo once.
3. **Rehearse with a timer** and fill the rehearsal log; if over 10:30, shorten slides 6 and 7 spoken notes first.
4. **Write your own AI-use and verification entries and reflection** in `RetailIQ/docs/10_AI_USE_LIMITATIONS_AND_REFLECTION.md`, following your university's AI rules.
5. Optional: build the Power BI report from `PowerBI/README_PowerBI.md` and check it against `expected_test_values.csv`; otherwise present the HTML dashboard and describe the kit as a handoff.
