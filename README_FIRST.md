# RetailIQ: start here

Manaf Abbas · SRH University · Big Data and Business Intelligence (BST-CS4BD-08). Verified build `00c586d7649e`.

| To do this | Open |
|---|---|
| Present | `Presentation/RetailIQ_Final_Presentation.pptx` (PDF fallback beside it; speaker notes inside) |
| Rehearse, demo script, viva questions | `Presentation/Speaker_Script_Demo_and_Viva.md` |
| Live demo (offline, no install) | `RetailIQ/dashboard/RetailIQ_Dashboard.html`; fallback screenshots in `RetailIQ/reports/qa/screenshots/` |
| Read the analysis | `RetailIQ/notebooks/RetailIQ_Analysis.html` (or the `.ipynb`) and `RetailIQ/docs/06_FINDINGS_AND_RECOMMENDATIONS.md` |
| Check quality and the overlap decision | `RetailIQ/docs/05_QUALITY_AND_OVERLAP_REPORT.md` |
| See requirement status | `Audit/REQUIREMENTS_MATRIX.md` |
| Build in Power BI | `PowerBI/README_PowerBI.md` (editable kit, not yet validated in Power BI Desktop) |
| Rebuild from source | `RetailIQ/README.md` |

## Rebuild on Windows (PowerShell)

```powershell
cd RetailIQ
# Only if data\bronze is missing (public package): copy the two supplied files back first
#   data\bronze\retail\online_retail_II.zip   and   data\bronze\ecb\gbp_eur_daily.csv
# or download them: python run_pipeline.py --download-missing  (needs: pip install requests)
.\run.ps1
Start-Process .\dashboard\RetailIQ_Dashboard.html
```

The build checks the Bronze file hashes, rebuilds every layer, runs an independent SQL check, rebuilds the dashboard, reconciles all figures and then runs the tests. It prints `RetailIQ build OK` with the row accounting and KPIs.

**Headline.** Net booked value €22.05M (gross €23.75M − credits €1.70M; credit share 7.17%). UK 84.9% of net value. About half of credits are not merchandise credits: start the review with UK manual credits (€366k) and fees (€333k).
