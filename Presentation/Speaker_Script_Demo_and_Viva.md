# RetailIQ: speaker script, demo script and viva preparation

All figures come from verified build `00c586d7649e` (independent SQL check passed). Speaking times below are **estimates from word count, not a measured rehearsal**. Record your own timing in the rehearsal log at the end.

Target: about 10 min 30 s including the demo, hard ceiling 12 min (working assumption; follow your lecturer's current guidance if it differs). No presentation date is printed on the deck because the dates in the project files and course calendar disagree.

## The point of the project in one sentence

"RetailIQ turns about a million raw sales lines into a trustworthy answer for a shop manager: the UK drives the business, November is the peak, and half of the money given back is fees and manual corrections rather than product credits, so that is where to look first; and checking the data properly, including removing 22,523 duplicated rows, changed the answer."

Every slide supports one of three parts: **the question and the answer** (slides 1–2), **why you can trust it** (slides 3–6 and 10), and **what it means** (slides 7–9, 11–13).

## Timing plan (estimated)

| Slide | Title | Estimated time |
|---|---|---|
| 1 | RetailIQ | 0:39 |
| 2 | UK makes 84.9% of net value; half of credits are not returns | 0:41 |
| 3 | Two open sources, one euro basis | 0:40 |
| 4 | Medallion pipeline, from raw files to a verified cloud copy | 0:38 |
| 5 | Every source row is accounted for exactly once | 0:39 |
| 6 | Star schema with one fact per invoice line, one KPI contract | 0:39 |
| 7 | Outside the UK, Ireland and the Netherlands lead | 0:31 |
| 8 | November is the strongest complete month in both years | 0:33 |
| 9 | Investigate manual and fee credits before product returns | 0:34 |
| 10 | Gold layer stored and verified in AWS S3 (Frankfurt) | 0:39 |
| 11 | Live demo: the same answer, interactively | 1:45 |
| 12 | At 1M rows one machine is enough; Spark pays to coordinate | 0:36 |
| 13 | Decision, limits and next steps | 0:39 |
| | **Total main deck** | **9:13** (plus about 45 s for transitions and switching to the browser) |

Slides 14–18 are backup slides for questions.

## Speaker script (same text as the PowerPoint speaker notes)

### Slide 1: RetailIQ

[0:00–0:39] Good morning. I'm Manaf Abbas. My project is RetailIQ, and it answers one business question for a UK online retailer: which markets and months bring in the most net booked value, and where should the manager investigate credits, the money that is given back? To answer it, I turned about a million raw sales lines into numbers a manager can trust. The one idea I want you to take away: an answer is only as good as the data behind it, and in this project, checking the data properly changed the answer.

### Slide 2: UK makes 84.9% of net value; half of credits are not returns

[0:39–1:20] Here is the answer first. The shop booked €22.05M net over two years. 84.9% of it comes from the UK, so this is a UK business with an international tail. The surprise is in the credits: 7.17% of sales is given back, but only about half of that is merchandise. The other half is manual adjustments and marketplace and bank fees. So my recommendation is to investigate those first: UK manual credits of €366k and fees of €333k. The rest of the talk shows how I got here, and why you can trust these numbers.

### Slide 3: Two open sources, one euro basis

[1:20–2:00] Two open datasets. UCI Online Retail II has every invoice line of the shop: just over a million rows in two Excel sheets, priced in pounds. The European Central Bank publishes the daily euro rate as pounds per euro, so I divide. Each sale takes the latest rate on or before its date, never a future one, and every line found a rate. Why euros? The reader and the four biggest markets outside the UK use euros. I keep pounds alongside, so an exchange-rate effect is never mistaken for a change in trading.

### Slide 4: Medallion pipeline, from raw files to a verified cloud copy

[2:00–2:38] This is how the data flows. Bronze keeps the raw files untouched and checks their fingerprints. Silver cleans every line, converts it to euros and sets rejected rows aside with a reason, so nothing disappears silently. Gold is a star schema with two summary tables for the dashboard, the notebook and Power BI. The key design choice: a run replaces the old results only if every check passes. The verified Gold layer is also stored in AWS in Frankfurt. So this architecture is about trust and traceability, not size.

### Slide 5: Every source row is accounted for exactly once

[2:38–3:17] This is the slide that changed the answer. Every one of the 1,067,371 source rows ends up in exactly one place. While checking, I found that both Excel sheets contain the same nine days of December 2010: 22,523 rows, each with an identical twin. Counting both would have added about €448k of sales that never happened. I removed only the exact copies. A simple DISTINCT would have been wrong, because it also deletes 11,812 real repeated lines. Cleaning has to be precise, or you fix one error by creating another.

### Slide 6: Star schema with one fact per invoice line, one KPI contract

[3:17–3:56] To make the numbers easy to query and hard to get wrong, I used a star schema: one fact row per invoice line, linked to date, country, product and customer. Customers without an ID are kept under an unknown key, so no value is lost. All five KPIs are defined once in the code, and the dashboard, the SQL check and Power BI use those same definitions. The credit share, for example, is total credits divided by total sales, never an average of percentages. One definition means one answer, wherever you look.

### Slide 7: Outside the UK, Ireland and the Netherlands lead

[3:56–4:27] Now the findings. The UK makes 84.9% of net value, so I show it separately. Outside the UK, Ireland and the Netherlands lead, followed by Germany and France. The Netherlands stands out: its credit share is about one percent, against about seven for the UK. The ranking held after the duplicate fix. But these are bookings, not profit, so before calling any market an opportunity we would need margin and shipping costs.

### Slide 8: November is the strongest complete month in both years

[4:27–5:00] Over time, sales build from September and peak in November in both years: €1.66M and €1.70M, the pre-Christmas season. The change is similar in euros and pounds, so it is real trading, not the exchange rate. This chart also shows why the duplicate fix matters: December 2010 looked like 1.33 million euros in the original baseline, and the real value is 0.89 million. December 2011 has only nine days, so I leave it out of the comparison.

### Slide 9: Investigate manual and fee credits before product returns

[5:00–5:34] This is the main business insight. Of €1.70M in credits, only 49% are merchandise credits. 29% are manual adjustments and 20% are Amazon and bank fees, which are costs, not returns. So the manager should start with three things: the UK manual credit notes, the fee lines, and two bulk orders credited back within minutes, which alone are 17% of all credits. Spain looks high, but on a small base, so that is an invoice check, not a trend.

### Slide 10: Gold layer stored and verified in AWS S3 (Frankfurt)

[5:34–6:13] To make the result usable beyond my laptop, the verified Gold layer is also stored in the cloud. A CloudFormation template creates a private S3 bucket in Frankfurt: no public access, encrypted, versioned, HTTPS only. My upload script writes the six Gold files with a fingerprint each, downloads them again and recomputes the KPIs from the cloud copy. They match the local build to the cent, and no customer data goes to the cloud. The same principle as everywhere in this project: don't trust a copy until you have checked it.

### Slide 11: Live demo: the same answer, interactively

[6:13–7:58] DEMO (fixed allowance 1:45). Open RetailIQ_Dashboard.html. One: with all markets, point at the five cards; net value matches slide two. Two: tick 'Rank markets outside the UK only'; Ireland and the Netherlands come first. Three: choose Spain, show the 15.94 percent credit share, then click 'Jan–Nov 2011' and show it fall to 11.42. Four: scroll to 'Where to investigate credits' and show that fees and manual credits are as large as merchandise credits for the UK. Press Reset. If the browser fails, show the screenshots in reports/qa/screenshots.

### Slide 12: At 1M rows one machine is enough; Spark pays to coordinate

[7:58–8:34] Is this Big Data? By volume, honestly no: a million rows fits on one machine. So I measured it. The same query took 0.27 seconds in DuckDB, 0.75 in Pandas and 1.48 in Spark, plus 6.5 seconds for Spark to start. Spark's plan reads only the columns it needs and broadcasts the small tables, but still shuffles data three times. Spark pays off on a cluster, when data outgrow one machine. Choosing the right tool for the size is part of the result.

### Slide 13: Decision, limits and next steps

[8:34–9:13] To bring it together. The question was where value is made and where to investigate credits. The answer: the UK drives the business, November is the peak, and half of the money given back is fees and manual corrections, so that is where to look first. You can trust these numbers because every row is accounted for, the duplicates were removed precisely, and every figure was recomputed independently, locally and in the cloud. The limits: booked value, not profit, for two years of one shop. Thank you; I'm happy to take questions.

### Backup slide 14: Before and after the overlap and adjustment review

Use if asked what changed. The baseline was reproduced exactly before any change, so the difference is due only to the two decisions: removing paired cross-sheet copies and quarantining all six bad-debt adjustment lines.

### Backup slide 15: FX matching and validation rules

Use if asked about quality rules or why some anomalies were kept. Negative quantities are valid credits; negative prices only occur on bad-debt write-offs.

### Backup slide 16: Storage and platform options for this workload

Use if asked why no lakehouse or NoSQL. The core question is answerable with descriptive BI on one machine plus a verified cloud copy in S3; each other option is listed with the problem it would solve.

### Backup slide 17: Reproducibility, tests, cloud and Power BI status

Use if asked how I know the results are right, or about Power BI. Be precise: the Power BI kit is a handoff with expected values, not a tested report.

### Backup slide 18: Spark physical plan, read bottom-up

Use if asked to explain the execution plan, lazy evaluation or shuffle. Nothing runs until toPandas() triggers the job; AQE then coalesces the small shuffle partitions.


## Timed demo script (target 1:45, ceiling 2:15)

Before the talk: open `RetailIQ/dashboard/RetailIQ_Dashboard.html` in Chrome or Edge, press Reset, set browser zoom to 100% (90% on a 1280×720 projector), and keep `reports/qa/screenshots/` open in a second window as the fallback.

| Time | Action | Say | Expected on screen |
|---|---|---|---|
| 0:00 | Show header and cards | "Coverage and build version are shown separately; December 2011 is flagged as partial." | Net €22,045,267, credit share 7.17%, invoices 40,077 |
| 0:20 | Tick "Rank markets outside the UK only" | "Without the UK, Ireland and the Netherlands lead." | Ireland (EIRE) first, Netherlands second |
| 0:35 | Market = Spain | "Spain's credit share is high, but look at the euro amount and the base." | Credit share 15.94%, gross about €125k |
| 0:55 | Click "Jan–Nov 2011" | "For complete 2011 months it is lower." | Credit share 11.42% |
| 1:10 | Reset, scroll to "Where to investigate credits" | "For the UK, fees, manual and other credits are as large as merchandise credits." | UK row: merchandise ≈ €741k, fees/manual/other ≈ €734k |
| 1:30 | Tick "Complete months only", hover a November bar | "Hover shows EUR and GBP; partial December is removed." | Tooltip with net, gross, credits, invoices, GBP |
| 1:45 | Press Reset | "Back to the full view." | Cards return to the first values |

If anything fails: say "I'll show the tested screenshots" and open `01_full`, `08_ranking_excluding_uk`, `03_spain`, `04_jan_nov_2011` in that order.

## Two-minute emergency summary

"RetailIQ answers which markets and months make the most net booked value for a UK online retailer, and where to look first when investigating credits. I combined 1.07 million invoice lines from the UCI Online Retail II workbook with ECB daily GBP-per-EUR rates, dividing pounds by the rate of the latest day on or before each invoice.

Before trusting the numbers I found that both worksheets contain 1–9 December 2010. Every one of those 22,523 rows has an identical twin, so I excluded only the paired copies and kept a link to each retained line; that removed about €448 thousand. Every source row is now accounted for once: 1,044,842 accepted, 22,523 duplicate copies, 6 bad-debt write-offs.

The answer: net booked value is €22.05M, 84.9% of it from the UK; Ireland and the Netherlands lead elsewhere; November is the strongest complete month in both years. Credits are 7.17% of gross, but only about half are merchandise credits; the rest are manual adjustments and marketplace or bank fees. So the manager should start with UK manual credits (€366k) and fees (€333k), then two bulk orders reversed within minutes, and treat Spain's 15.94% as a small-base check.

The pipeline is a local medallion design on Parquet with a star schema. An independent DuckDB check recomputes everything from Silver and matches Gold to the cent; two clean builds are identical. The verified Gold layer is also stored in a private, encrypted S3 bucket in Frankfurt, and the KPIs recomputed from the cloud copy match. Limits: booked value is not profit or verified returns, and the data are two historical years."

## Viva questions and answers

1. **Why did net value fall from the original €22.51M (baseline) to €22.05M?** Two decisions: excluding the paired cross-sheet copies for 1–9 Dec 2010 (−€447,664, all in December 2010) and quarantining a positive bad-debt write-off (−€12,623, August 2011). The original pipeline was rerun unchanged first and reproduced the baseline exactly, so the difference is due only to these decisions (`reports/pipeline/scenario_comparison.csv`).
2. **How do you know the December 2010 rows are copies and not repeat orders?** `src/retailiq/overlap.py` compares all eight original fields with their original cell types, treats empty cells as equal, and numbers repeated lines within each sheet so that pairs are matched one to one. All 22,523 rows pair, multiplicities agree for every line, all 1,088 invoices have identical line sets, nothing is unmatched and nothing depends on trimming. The same invoice number cannot be a new sale in a second sheet.
3. **Why not use DISTINCT?** It would delete 11,812 legitimate repeated lines inside a single sheet, such as the same item entered twice on one invoice. `tests/test_units.py::test_overlap_keeps_legitimate_repeats` covers this.
4. **Which copy did you keep?** The "Year 2010-2011" sheet, because the sheets are December-to-November years and that sheet's year starts in December 2010. Because the copies are identical, totals are the same either way; only the lineage coordinates differ.
5. **Why divide by the ECB rate?** The series is pounds per one euro (`CURRENCY=GBP`, `CURRENCY_DENOM=EUR`). £100 at 0.80 is €125. `fx.validate_rates` stops the run if the direction metadata changes; a failure-path test proves it.
6. **Why a backward as-of join with a 7-day limit?** There are no rates at weekends and on TARGET holidays. The latest earlier rate keeps those invoices without using future information; the limit stops a stale rate being used silently. The maximum lag observed is 2 days. DuckDB's `ASOF JOIN` in `sql/independent_check.sql` picks the same rate date for every line.
7. **Is the same-day rate a look-ahead?** For 418,878 lines timed before the 14:15 CET publication, yes. It is a retrospective reporting convention, stated as a limitation. A real-time report would use the previous day's rate.
8. **Why are negative quantities valid but negative prices quarantined?** A credit note reverses goods: negative quantity times a positive price gives a negative value. Negative prices occur only on five "Adjust bad debt" write-offs (invoice prefix A, stock code B); these and their positive twin are accounting adjustments, not invoice bookings.
9. **What is the fact grain?** One retained source invoice line, identified by sheet and row. An invoice is not a key because it has many lines; it is kept as a degenerate dimension. `tests/test_build.py` traces every fact row to Silver and its source coordinates.
10. **How do you know joins do not inflate totals?** Every dimension key is unique and every fact key matches exactly one dimension row; joining all four dimensions returns exactly 1,044,842 rows (`test_no_join_inflation`).
11. **Why hashed surrogate keys?** The key is derived from the natural key, so a stock code keeps its key in every refresh without a key registry. They are 48-bit so JavaScript and spreadsheets do not round them, and each build checks for collisions. A Type 2 history would need versioned keys; it is not required here.
12. **Can you add up positive invoice counts?** Only because no positive invoice spans two market-months, which the build checks every time (0 exceptions) and tests verify in several filter contexts. Power BI uses `DISTINCTCOUNT`, which is correct in any context.
13. **Why a ratio of sums for credit share?** Averaging market ratios gives Singapore's 47.6% on €29k the same weight as the UK's 7.31% on €20M. Credits ÷ gross for the selection weights by value.
14. **Is Spain a problem market?** Spain's 15.94% rests on €125k gross and €20k of credits, and is 11.42% in January–November 2011. It is a reason to read the invoices, not to change policy.
15. **Why is DuckDB faster than Spark here?** DuckDB runs vectorised in the same process; Spark starts a JVM (6.5 s) and its plan has three shuffle exchanges. One million rows fit in memory, so coordination costs more than it saves. Spark is worth it when data exceed one machine.
16. **What would change on a real cluster?** HDFS splits files into replicated blocks across data nodes, YARN allocates executors near the data, and shuffles cross the network. Skew would matter: the UK holds most lines, so partitioning by country would overload one task.
17. **Is this Big Data?** Not by volume (45 MB, 1.07M rows). It shows the techniques: columnar storage, lineage, integration of variety, veracity checks and a measured comparison with a distributed engine. Choosing one machine is a justified result, not a gap.
18. **How is the run reproducible and idempotent?** Bronze is pinned by SHA-256; outputs are written to staging and swapped in only after all checks pass; results are deterministic and fingerprinted by an output version. Two clean builds and a repeat run produced identical tables (`reports/tests/verify_runs.json`).
19. **What about privacy?** Customer IDs are pseudonymous numbers but still identifiers: they stay in the private archive and the Gold customer dimension, never on the dashboard, the slides, the cloud copy or the public source tree.
20. **Why report in EUR if it can mislead?** EUR puts every market on the reader's currency, but it mixes trading with exchange-rate moves. December 2010 vs December 2009 is −0.1% in EUR but −6.4% in GBP: the weaker euro hid a real decline. That is why every mart row keeps GBP and the dashboard shows the rate effect (`sql/analysis_queries.sql`, query 3).
21. **Why S3, and how is the bucket secured?** Object storage is the usual cloud data-lake layer: durable, cheap per GB, and Spark, Athena or DuckDB can read the Parquet files where they are. The bucket comes from a CloudFormation template (infrastructure as code): all public access blocked, AES-256 encryption at rest, an HTTPS-only policy, and versioning with old versions expiring after 30 days. Each build gets its own folder with a SHA-256 manifest.
22. **How do you know the cloud copy is correct, and which credentials did you use?** `cloud/s3_sync.py` downloads every object again, checks its hash and encryption and recomputes the KPIs with DuckDB: net €22,045,266.66, equal to the local build (`reports/cloud/s3_verification_aws_2026-12-17.json`). The upload ran in AWS CloudShell under my account's session, so no access keys were created or stored. For scheduled runs I would attach the template's least-privilege upload policy to a dedicated IAM role. No customer data was uploaded: the customer table and key were left out.
23. **What did the AI do, and what did you verify?** Answer this yourself, honestly, using `docs/10_AI_USE_LIMITATIONS_AND_REFLECTION.md`. Name the checks you personally ran (for example `.\run.ps1`, the tests and the demo) and what you changed or rejected.

## Rehearsal log (fill in yourself)

| Date | Run | Measured time | What overran | Fix |
|---|---|---|---|---|
| | 1 | | | |
| | 2 | | | |
