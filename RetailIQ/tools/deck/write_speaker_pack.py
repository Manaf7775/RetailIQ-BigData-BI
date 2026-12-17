"""Write Presentation/Speaker_Script_Demo_and_Viva.md from the deck notes and the verified build."""
from __future__ import annotations

import json
import re
from pathlib import Path

from pptx import Presentation

ROOT = Path(__file__).resolve().parents[2]
PRES = ROOT.parent / "Presentation"
D = json.loads((ROOT / "reports/checks/deck_data.json").read_text(encoding="utf-8"))
F = D["figs"]


def main() -> None:
    prs = Presentation(PRES / "RetailIQ_Final_Presentation.pptx")
    rows, script = [], []
    total = 0
    for i, s in enumerate(prs.slides, 1):
        title = next((sh.text_frame.text for sh in s.shapes if sh.has_text_frame and sh.text_frame.text.strip()), "")
        notes = s.notes_slide.notes_text_frame.text if s.has_notes_slide else ""
        m = re.match(r"\[(\d+):(\d+)–(\d+):(\d+)\]", notes)
        if m:
            secs = (int(m.group(3)) * 60 + int(m.group(4))) - (int(m.group(1)) * 60 + int(m.group(2)))
            total += secs
            rows.append(f"| {i} | {title.splitlines()[0][:70]} | {secs // 60}:{secs % 60:02d} |")
            script.append(f"### Slide {i}: {title.splitlines()[0]}\n\n{notes}\n")
        else:
            script.append(f"### Backup slide {i}: {title.splitlines()[0]}\n\n{notes}\n")
    est = f"{total // 60}:{total % 60:02d}"
    md = f"""# RetailIQ: speaker script, demo script and viva preparation

All figures come from verified build `{D['output_version']}` (independent SQL check passed). Speaking times below are **estimates from word count, not a measured rehearsal**. Record your own timing in the rehearsal log at the end.

Target: about 10 min 30 s including the demo, hard ceiling 12 min (working assumption; follow your lecturer's current guidance if it differs). No presentation date is printed on the deck because the dates in the project files and course calendar disagree.

## The point of the project in one sentence

"RetailIQ turns about a million raw sales lines into a trustworthy answer for a shop manager: the UK drives the business, November is the peak, and half of the money given back is fees and manual corrections rather than product credits, so that is where to look first; and checking the data properly, including removing 22,523 duplicated rows, changed the answer."

Every slide supports one of three parts: **the question and the answer** (slides 1–2), **why you can trust it** (slides 3–6 and 10), and **what it means** (slides 7–9, 11–13).

## Timing plan (estimated)

| Slide | Title | Estimated time |
|---|---|---|
{chr(10).join(rows)}
| | **Total main deck** | **{est}** (plus about 45 s for transitions and switching to the browser) |

Slides 14–18 are backup slides for questions.

## Speaker script (same text as the PowerPoint speaker notes)

{chr(10).join(script)}

## Timed demo script (target 1:45, ceiling 2:15)

Before the talk: open `RetailIQ/dashboard/RetailIQ_Dashboard.html` in Chrome or Edge, press Reset, set browser zoom to 100% (90% on a 1280×720 projector), and keep `reports/qa/screenshots/` open in a second window as the fallback.

| Time | Action | Say | Expected on screen |
|---|---|---|---|
| 0:00 | Show header and cards | "Coverage and build version are shown separately; December 2011 is flagged as partial." | Net €{round(D['totals']['net']):,}, credit share {F['credit_share']}, invoices {F['positive_invoices']} |
| 0:20 | Tick "Rank markets outside the UK only" | "Without the UK, Ireland and the Netherlands lead." | Ireland (EIRE) first, Netherlands second |
| 0:35 | Market = Spain | "Spain's credit share is high, but look at the euro amount and the base." | Credit share {F['spain_credit_share']}, gross about {D['spain']['gross']} |
| 0:55 | Click "Jan–Nov 2011" | "For complete 2011 months it is lower." | Credit share {F['spain_credit_share_jan_nov_2011']} |
| 1:10 | Reset, scroll to "Where to investigate credits" | "For the UK, fees, manual and other credits are as large as merchandise credits." | UK row: merchandise ≈ €741k, fees/manual/other ≈ €734k |
| 1:30 | Tick "Complete months only", hover a November bar | "Hover shows EUR and GBP; partial December is removed." | Tooltip with net, gross, credits, invoices, GBP |
| 1:45 | Press Reset | "Back to the full view." | Cards return to the first values |

If anything fails: say "I'll show the tested screenshots" and open `01_full`, `08_ranking_excluding_uk`, `03_spain`, `04_jan_nov_2011` in that order.

## Two-minute emergency summary

"RetailIQ answers which markets and months make the most net booked value for a UK online retailer, and where to look first when investigating credits. I combined 1.07 million invoice lines from the UCI Online Retail II workbook with ECB daily GBP-per-EUR rates, dividing pounds by the rate of the latest day on or before each invoice.

Before trusting the numbers I found that both worksheets contain 1–9 December 2010. Every one of those {D['overlap']['rows']:,} rows has an identical twin, so I excluded only the paired copies and kept a link to each retained line; that removed about €448 thousand. Every source row is now accounted for once: {D['rows']['accepted']:,} accepted, {D['rows']['overlap']:,} duplicate copies, {D['rows']['quarantined']} bad-debt write-offs.

The answer: net booked value is {F['net_eur']}, {D['uk_share']} of it from the UK; Ireland and the Netherlands lead elsewhere; November is the strongest complete month in both years. Credits are {F['credit_share']} of gross, but only about half are merchandise credits; the rest are manual adjustments and marketplace or bank fees. So the manager should start with UK manual credits ({D['uk_manual']}) and fees ({D['uk_fees']}), then two bulk orders reversed within minutes, and treat Spain's {F['spain_credit_share']} as a small-base check.

The pipeline is a local medallion design on Parquet with a star schema. An independent DuckDB check recomputes everything from Silver and matches Gold to the cent; two clean builds are identical. The verified Gold layer is also stored in a private, encrypted S3 bucket in Frankfurt, and the KPIs recomputed from the cloud copy match. Limits: booked value is not profit or verified returns, and the data are two historical years."

## Viva questions and answers

1. **Why did net value fall from the original €22.51M (baseline) to {F['net_eur']}?** Two decisions: excluding the paired cross-sheet copies for 1–9 Dec 2010 (−€447,664, all in December 2010) and quarantining a positive bad-debt write-off (−€12,623, August 2011). The original pipeline was rerun unchanged first and reproduced the baseline exactly, so the difference is due only to these decisions (`reports/pipeline/scenario_comparison.csv`).
2. **How do you know the December 2010 rows are copies and not repeat orders?** `src/retailiq/overlap.py` compares all eight original fields with their original cell types, treats empty cells as equal, and numbers repeated lines within each sheet so that pairs are matched one to one. All {D['overlap']['rows']:,} rows pair, multiplicities agree for every line, all {D['overlap']['invoices']:,} invoices have identical line sets, nothing is unmatched and nothing depends on trimming. The same invoice number cannot be a new sale in a second sheet.
3. **Why not use DISTINCT?** It would delete {D['distinct_extra_removed']:,} legitimate repeated lines inside a single sheet, such as the same item entered twice on one invoice. `tests/test_units.py::test_overlap_keeps_legitimate_repeats` covers this.
4. **Which copy did you keep?** The "Year 2010-2011" sheet, because the sheets are December-to-November years and that sheet's year starts in December 2010. Because the copies are identical, totals are the same either way; only the lineage coordinates differ.
5. **Why divide by the ECB rate?** The series is pounds per one euro (`CURRENCY=GBP`, `CURRENCY_DENOM=EUR`). £100 at 0.80 is €125. `fx.validate_rates` stops the run if the direction metadata changes; a failure-path test proves it.
6. **Why a backward as-of join with a 7-day limit?** There are no rates at weekends and on TARGET holidays. The latest earlier rate keeps those invoices without using future information; the limit stops a stale rate being used silently. The maximum lag observed is {D['fx']['max_lag']} days. DuckDB's `ASOF JOIN` in `sql/independent_check.sql` picks the same rate date for every line.
7. **Is the same-day rate a look-ahead?** For {D['fx']['before_pub']:,} lines timed before the 14:15 CET publication, yes. It is a retrospective reporting convention, stated as a limitation. A real-time report would use the previous day's rate.
8. **Why are negative quantities valid but negative prices quarantined?** A credit note reverses goods: negative quantity times a positive price gives a negative value. Negative prices occur only on five "Adjust bad debt" write-offs (invoice prefix A, stock code B); these and their positive twin are accounting adjustments, not invoice bookings.
9. **What is the fact grain?** One retained source invoice line, identified by sheet and row. An invoice is not a key because it has many lines; it is kept as a degenerate dimension. `tests/test_build.py` traces every fact row to Silver and its source coordinates.
10. **How do you know joins do not inflate totals?** Every dimension key is unique and every fact key matches exactly one dimension row; joining all four dimensions returns exactly {D['rows']['accepted']:,} rows (`test_no_join_inflation`).
11. **Why hashed surrogate keys?** The key is derived from the natural key, so a stock code keeps its key in every refresh without a key registry. They are 48-bit so JavaScript and spreadsheets do not round them, and each build checks for collisions. A Type 2 history would need versioned keys; it is not required here.
12. **Can you add up positive invoice counts?** Only because no positive invoice spans two market-months, which the build checks every time (0 exceptions) and tests verify in several filter contexts. Power BI uses `DISTINCTCOUNT`, which is correct in any context.
13. **Why a ratio of sums for credit share?** Averaging market ratios gives Singapore's 47.6% on €29k the same weight as the UK's 7.31% on €20M. Credits ÷ gross for the selection weights by value.
14. **Is Spain a problem market?** Spain's {F['spain_credit_share']} rests on {D['spain']['gross']} gross and {D['spain']['credit']} of credits, and is {F['spain_credit_share_jan_nov_2011']} in January–November 2011. It is a reason to read the invoices, not to change policy.
15. **Why is DuckDB faster than Spark here?** DuckDB runs vectorised in the same process; Spark starts a JVM ({D['bench']['spark_start']:.1f} s) and its plan has three shuffle exchanges. One million rows fit in memory, so coordination costs more than it saves. Spark is worth it when data exceed one machine.
16. **What would change on a real cluster?** HDFS splits files into replicated blocks across data nodes, YARN allocates executors near the data, and shuffles cross the network. Skew would matter: the UK holds most lines, so partitioning by country would overload one task.
17. **Is this Big Data?** Not by volume (45 MB, 1.07M rows). It shows the techniques: columnar storage, lineage, integration of variety, veracity checks and a measured comparison with a distributed engine. Choosing one machine is a justified result, not a gap.
18. **How is the run reproducible and idempotent?** Bronze is pinned by SHA-256; outputs are written to staging and swapped in only after all checks pass; results are deterministic and fingerprinted by an output version. Two clean builds and a repeat run produced identical tables (`reports/tests/verify_runs.json`).
19. **What about privacy?** Customer IDs are pseudonymous numbers but still identifiers: they stay in the private archive and the Gold customer dimension, never on the dashboard, the slides, the cloud copy or the public source tree.
20. **Why report in EUR if it can mislead?** EUR puts every market on the reader's currency, but it mixes trading with exchange-rate moves. December 2010 vs December 2009 is −0.1% in EUR but −6.4% in GBP: the weaker euro hid a real decline. That is why every mart row keeps GBP and the dashboard shows the rate effect (`sql/analysis_queries.sql`, query 3).
21. **Why S3, and how is the bucket secured?** Object storage is the usual cloud data-lake layer: durable, cheap per GB, and Spark, Athena or DuckDB can read the Parquet files where they are. The bucket comes from a CloudFormation template (infrastructure as code): all public access blocked, AES-256 encryption at rest, an HTTPS-only policy, and versioning with old versions expiring after 30 days. Each build gets its own folder with a SHA-256 manifest.
22. **How do you know the cloud copy is correct, and which credentials did you use?** `cloud/s3_sync.py` downloads every object again, checks its hash and encryption and recomputes the KPIs with DuckDB: net €22,045,266.66, equal to the local build (`reports/cloud/s3_verification_aws_2026-12-17.json`). The upload ran in AWS CloudShell under my account's session, so no access keys were created or stored. For scheduled runs I would attach the template's least-privilege upload policy to a dedicated IAM role. No customer data was uploaded: the customer table and key were left out.
23. **What did the AI do, and what did you verify?** Answer this yourself, honestly, using `docs/10_AI_USE_LIMITATIONS_AND_REFLECTION.md`. Name the checks you personally ran (for example `.\\run.ps1`, the tests and the demo) and what you changed or rejected.

## Rehearsal log (fill in yourself)

| Date | Run | Measured time | What overran | Fix |
|---|---|---|---|---|
| | 1 | | | |
| | 2 | | | |
"""
    (PRES / "Speaker_Script_Demo_and_Viva.md").write_text(md, encoding="utf-8")
    print("speaker pack written; estimated main deck", est)


if __name__ == "__main__":
    main()
