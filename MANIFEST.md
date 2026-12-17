# RetailIQ delivery manifest (17 Dec 2026, build `00c586d7649e`)

Written to `C:\Users\manaf\Downloads\RetailIQ_Codex_Handoff_Claude\Final_Claude_2026-12-17\`. The original handoff files in the parent folder were not changed.

## Packages

| Package | Purpose | Contains | Excludes |
|---|---|---|---|
| `RetailIQ_Submission.zip` | Clean folder to submit or show | `README_FIRST.md`, `EXAMINER_REPORT.md`, `MANIFEST.md`, `Presentation/` (PPTX, PDF, speaker/demo/viva pack), `PowerBI/` kit, `Audit/` (audit report, requirements matrix), `RetailIQ/` source tree with docs, executed notebook, built dashboard, aggregate reports, QA screenshots, non-personal Gold tables (dates, countries, products, marts) | Raw Bronze files, Silver, quarantine, Gold fact and customer dimension (customer-level), logs, AI authoring prompts |
| `RetailIQ_GitReady_Source.zip` | Repository-ready source tree (same as `RetailIQ/` in the submission) | Code, SQL, tests, tools, docs, notebook, dashboard, aggregate reports; `.gitignore` keeps data and logs out | Same exclusions; no commits were made on your behalf |
| `RetailIQ_Private_Working_Archive.zip` + `RetailIQ_Private_Silver.zip` | Keep privately | Everything except the two raw Bronze files: full Gold, quarantine, all reports and logs, `baseline_evidence/original_handoff/` (original code, docs, slide PNGs and logs), `authoring_prompts/`, and (second ZIP) the Silver layer. `restore_bronze.ps1` copies the unchanged raw files from your original handoff folder | Contains customer identifiers — do not publish. The raw files were not duplicated: they are already in `..\RetailIQ\data\bronze` and the build checks their SHA-256 |

Loose copies for immediate use: `RetailIQ_Final_Presentation.pptx`, `RetailIQ_Final_Presentation.pdf`, `Speaker_Script_Demo_and_Viva.md`, `RetailIQ_Dashboard.html`, `EXAMINER_REPORT.md`, this file.

## Exact Windows commands

```powershell
# 1. Right-click RetailIQ_Private_Working_Archive.zip > Extract All, then the same for RetailIQ_Private_Silver.zip
#    into the SAME folder (it adds RetailIQ\data\silver). Windows may add one extra folder level;
#    use the folder that contains run.ps1.
cd "$HOME\Downloads\RetailIQ_Codex_Handoff_Claude\Final_Claude_2026-12-17\RetailIQ_Private_Working_Archive\RetailIQ_Private_Working_Archive\RetailIQ"
# 2. Copy the unchanged raw files from the original handoff (hash-checked by the build)
.\restore_bronze.ps1 -From "$HOME\Downloads\RetailIQ_Codex_Handoff_Claude\RetailIQ\data\bronze"
.\run.ps1                      # creates .venv, installs requirements.txt, builds offline, runs 30 tests
Start-Process .\dashboard\RetailIQ_Dashboard.html
# If scripts are blocked:
powershell -ExecutionPolicy Bypass -File .\run.ps1
```

Expected last lines: `RetailIQ build OK`, `net EUR 22,045,266.66 | gross 23,747,490.67 | credit 1,702,224.01 | credit share 7.17% | positive invoices 40,077`, `output version 00c586d7649e…`, then `30 passed`.

## Source acquisition (for the submission / Git tree, which exclude raw data)

Copy `data\bronze\retail\online_retail_II.zip` and `data\bronze\ecb\gbp_eur_daily.csv` from the private archive (or the original handoff) into the same paths, or run `python run_pipeline.py --download-missing` with internet access (`pip install requests`). Pinned SHA-256: ZIP `572e36277c2390fbfde10664750731e0a86f55e33470d91919085f0408e67bfb`, CSV `0eca73ec0904292b53b71561208ed0dd1039b37eab45d4cd517baa3a91767fc1`.

## Demo fallback

If the browser or projector fails: show `RetailIQ/reports/qa/screenshots/` in this order — `01_full`, `08_ranking_excluding_uk`, `03_spain`, `04_jan_nov_2011`, `07_tooltip` — or present from the PDF.

## Verification performed on the packages

Each ZIP was extracted into a fresh folder and run with a new environment created from `requirements.txt` only: see `RetailIQ/reports/tests/extract_test.json`. Not tested here: Windows PowerShell and Power BI Desktop.
