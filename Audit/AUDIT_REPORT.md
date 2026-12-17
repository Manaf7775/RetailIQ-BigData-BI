# RetailIQ audit (examiner view, 17 Dec 2026)

## 1. What was opened and how

* **Root:** `C:\Users\manaf\Downloads\RetailIQ_Codex_Handoff_Claude` (connected through the Claude desktop app). The bridge allowed listing, copying files into a cloud workspace and writing files back; there was no shell on the PC. All 75 files were copied and worked on in the workspace; the original folder was not modified. Results were written back to a new subfolder.
* **Integrity:** `SHA256SUMS.txt` 73/73 entries OK. Bronze hashes match the original `source_manifest.json` (ZIP `572e3627…`, ECB CSV `0eca73ec…`).
* **Git:** no repository in the handoff; no backups other than the bundle. No newer implementation existed beside the handoff.
* **Course materials:** the linked Drive folder could not be opened through the connected Google Drive. Requirements come from the course map in the prompt and the working brief; no rubric, marks or deadline are claimed.

## 2. Baseline (reproduced, not just read)

The original `src/pipeline.py` was rerun unchanged from the supplied Bronze files: profile, quality, model and metrics were identical to the handoff (1,067,371 rows; 1,067,366 accepted; 5 quarantined; net €22,505,553.21 — the original baseline, now superseded). `Audit/overlap.sql` on the preserved Silver gave the same 22,523 lines / €447,663.67. Evidence: `RetailIQ/reports/baseline/`.

## 3. Findings before any change

| # | Finding | Severity |
|---|---|---|
| 1 | Both sheets contain 1–9 Dec 2010; all 22,523 rows are exact copies (typed, null-safe, equal multiplicity, 1,088 identical invoices). The baseline counted them twice: +€447,664 net, December 2010 shown as €1.33M instead of €0.89M. | Wrong numbers |
| 2 | Five negative-price "Adjust bad debt" lines were quarantined but their positive twin (+£11,062.06) was counted in gross value. | Wrong numbers |
| 3 | Half of credit value is manual adjustments and marketplace/bank fees; the slides presented credits as a return-like signal and prioritised Spain. | Wrong recommendation |
| 4 | The pipeline imported `requests` even offline, extracted the XLSX into Bronze, overwrote outputs in place and had no failure handling. | Blocked/unsafe execution |
| 5 | Surrogate keys came from sorted values, so they could change after a refresh. | Model risk |
| 6 | Dashboard drew missing market-months as zero, had no partial-month exclusion, and was tested only in a DOM simulation. | Demo risk |
| 7 | Benchmark compared different workloads (in-memory Pandas vs Parquet scans), 3 runs, hard-coded row count. | Unfair evidence |
| 8 | No editable deck (PNG + layout JSON only), no notebook, no native Power BI, no independent check, no reproducibility test. | Missing deliverables |

**Three biggest risks in plain English.** (1) The headline numbers were inflated by a copy-paste overlap between the two worksheets, so an examiner who checks December 2010 would find double counting. (2) The credit story was misleading: credits were treated as if they were returns, but half are fees and manual adjustments. (3) The project could not be shown to run from scratch or to give the same answer twice, and the demo had only been tested in a simulation.

## 4. Plan followed (in order)

1. Reproduce the baseline and the overlap check. 2. Prove the overlap from the raw workbook and decide the policy. 3. Rebuild the pipeline (staged, hash-pinned, offline) with the policy, rules and FX checks. 4. Independent SQL check, tests, two clean builds, failure paths. 5. Dashboard rebuild and real-browser QA. 6. Notebook. 7. Benchmark. 8. Power BI kit. 9. Deck, notes, demo and viva pack. 10. Documents, matrix, packaging, extract test.

## 5. Result

Net booked value €22,045,266.66 (gross €23,747,490.67; credits €1,702,224.01; credit share 7.17%; 40,077 positive invoices). Row accounting 1,067,371 = 1,044,842 accepted + 22,523 overlap copies + 6 quarantined. All surfaces (results.json, Gold, dashboard, Power BI expected values, slides and notes) match the independent SQL. Requirement status: `Audit/REQUIREMENTS_MATRIX.md`.

## 6. Final examiner review (second pass, trying to disprove the result)

| Check | Result |
|---|---|
| Superseded figures in final deliverables (README, docs, dashboard, deck text and notes, Power BI kit) | 0 unlabelled occurrences (`reports/checks/reconciliation.json`); baseline figures appear only where labelled "original baseline" |
| Contradictory explanations | Deck, notes, findings, notebook and speaker pack read their figures from the same build; notebook interpretations checked against its own outputs |
| Inflated joins | Joined row count = fact row count; per-group sums match independent SQL |
| Broken paths / hidden dependencies | Each package extracted to a fresh folder with a new environment from `requirements.txt` only; this exposed a missing `python-pptx` requirement, which was fixed and the test repeated (`RetailIQ/reports/tests/extract_test.json`) |
| Mislabelled credits | Credits described as "credits, fees and adjustments", never as returns; merchandise split shown |
| Problems found and fixed in the second pass | Single-rate FX edge-case crash; Spark-incompatible Parquet timestamps; misleading axis rounding; slide titles overflowing; demo slide showing an unrounded figure; time cues not matching note length; missing `python-pptx` requirement; real customer numbers reused in test fixtures |
| Open | Windows run, Power BI Desktop validation, measured rehearsal, lecturer confirmation of requirements and date |
