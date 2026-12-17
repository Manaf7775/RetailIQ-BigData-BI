# RetailIQ: speaker script, demo script and viva preparation

All figures come from verified build `00c586d7649e` (independent SQL check passed). Speaking times below are **estimates from word count, not a measured rehearsal**. Record your own timing in the rehearsal log at the end.

Target: about 10 min 30 s including the demo, hard ceiling 12 min (working assumption; follow your lecturer's current guidance if it differs). No presentation date is printed on the deck because the dates in the project files and course calendar disagree.

## Timing plan (estimated)

| Slide | Title | Estimated time |
|---|---|---|
| 1 | RetailIQ | 0:23 |
| 2 | UK makes 84.9% of net value; half of credits are not returns | 0:33 |
| 3 | Two open sources, one euro basis | 0:31 |
| 4 | Medallion pipeline, from raw files to a verified cloud copy | 0:35 |
| 5 | Every source row is accounted for exactly once | 0:37 |
| 6 | Star schema with one fact per invoice line, one KPI contract | 0:31 |
| 7 | Outside the UK, Ireland and the Netherlands lead | 0:28 |
| 8 | November is the strongest complete month in both years | 0:32 |
| 9 | Investigate manual and fee credits before product returns | 0:30 |
| 10 | Gold layer stored and verified in AWS S3 (Frankfurt) | 0:31 |
| 11 | Live demo: the same answer, interactively | 1:45 |
| 12 | At 1M rows one machine is enough; Spark pays to coordinate | 0:28 |
| 13 | Decision, limits and next steps | 0:33 |
| | **Total main deck** | **7:57** (plus about 45 s for transitions and switching to the browser) |

Slides 14–18 are backup slides for questions.

## Speaker script (same text as the PowerPoint speaker notes)

### Slide 1: RetailIQ

[0:00–0:23] Good morning. I'm Manaf Abbas. RetailIQ answers one management question for a UK online retailer: which markets and months make the most net booked value, and where should a manager look first when investigating credits. Every figure today comes from one verified build of my pipeline, and the final data also sits in AWS.

### Slide 2: UK makes 84.9% of net value; half of credits are not returns

[0:23–0:56] Here is the answer first. Net booked value over the two years is €22.05M: €23.75M of sales lines less €1.70M of credits. The UK makes 84.9% of it. Credits are 7.17% of gross value, and only about half of them are merchandise credits; the rest are manual adjustments and fees. So I recommend starting the credit investigation with UK manual credits and fee lines, and looking at Ireland and the Netherlands next, once costs are known.

### Slide 3: Two open sources, one euro basis

[0:56–1:27] Two open sources. The UCI workbook has just over a million invoice lines, priced in pounds. The ECB series is pounds per euro, so I divide, not multiply. Each line takes the latest rate on or before its date, at most seven days back, so weekends and holidays are covered and no future rate is used. Every retained line matched. The bottom row shows the Big Data Vs as measured on this data.

### Slide 4: Medallion pipeline, from raw files to a verified cloud copy

[1:27–2:02] This is a medallion pipeline on Parquet. Bronze keeps the source files untouched and pinned by hash. Silver types every field, keeps sheet and row for lineage, joins the rate and sets rejected rows aside with reasons. Gold is a star schema with two marts, served to the dashboard, the notebook and Power BI. Every run is checked: DuckDB recomputes all KPIs from Silver, and thirty-five automated tests pass. The verified Gold layer is also copied to AWS S3 in Frankfurt.

### Slide 5: Every source row is accounted for exactly once

[2:02–2:39] Every one of the 1,067,371 source rows lands in exactly one place. The key quality finding: both worksheets contain the first nine days of December 2010. I compared them on all eight fields, and every overlapping row has an identical twin, so these are copies. I remove only the paired copies and link each to its twin. That lowers net value by about €448k. A blanket DISTINCT would have been wrong, because it also deletes real repeated lines. And every line found a valid euro rate.

### Slide 6: Star schema with one fact per invoice line, one KPI contract

[2:39–3:10] The star schema has one fact row per retained invoice line, joined many-to-one to date, country, product and customer. Missing customer IDs map to an unknown member, key zero, so their value is kept. The five KPIs come from one definition in the code, and the dashboard, the independent SQL and the Power BI measures all use the same formulas. The credit share is a ratio of sums, never an average of percentages.

### Slide 7: Outside the UK, Ireland and the Netherlands lead

[3:10–3:38] By market, the UK makes 84.9% of net value, so I show it separately. Among the others, Ireland and the Netherlands lead, followed by Germany and France. The Netherlands stands out with a credit share of only about one percent. The ranking did not change after the overlap correction. These are bookings, so calling any of them an opportunity needs margin and shipping costs first.

### Slide 8: November is the strongest complete month in both years

[3:38–4:10] Over time, value builds from September and peaks in November in both years: €1.66M and €1.70M. The change is similar in euros and pounds, so it is trading, not the exchange rate. With two years, I call this a pattern to plan around, not a proven seasonal law. December 2010 was inflated by the duplicate rows and is now 0.89 million euros, and December 2011 has only nine days, so I leave it out.

### Slide 9: Investigate manual and fee credits before product returns

[4:10–4:40] This is the credit answer. Of €1.70M in credits, only 49% are merchandise credits. So the order I recommend is: first, UK manual credit notes, €366k; second, Amazon fees and bank charges, €333k, which are costs, not returns; third, two bulk orders credited back within minutes, 17% of all credits. Spain's high share rests on a small base and falls in 2011, so it is an invoice check, not a trend.

### Slide 10: Gold layer stored and verified in AWS S3 (Frankfurt)

[4:40–5:11] The final Gold layer also lives in the cloud. A CloudFormation template creates a private S3 bucket in Frankfurt with encryption, versioning and HTTPS only. My upload script writes the six Gold files with a hash for each, then downloads everything again and recomputes the KPIs from the cloud copy. They match the local build to the cent: twenty-two point zero five million euros net. No customer data goes to the cloud.

### Slide 11: Live demo: the same answer, interactively

[5:11–6:56] DEMO (fixed allowance 1:45). Open RetailIQ_Dashboard.html. One: with all markets, point at the five cards; net value matches slide two. Two: tick 'Rank markets outside the UK only'; Ireland and the Netherlands come first. Three: choose Spain, show the 15.94 percent credit share, then click 'Jan–Nov 2011' and show it fall to 11.42. Four: scroll to 'Where to investigate credits' and show that fees and manual credits are as large as merchandise credits for the UK. Press Reset. If the browser fails, show the screenshots in reports/qa/screenshots.

### Slide 12: At 1M rows one machine is enough; Spark pays to coordinate

[6:56–7:24] I ran the same query on the same Parquet files in three engines, with identical results. DuckDB took 0.27 seconds, Pandas 0.75 and Spark 1.48, plus 6.5 seconds to start. Spark's plan prunes columns and broadcasts the small tables, but still needs three shuffles. This is local, not a cluster. At a million rows one machine is enough; Spark pays off when data outgrow it.

### Slide 13: Decision, limits and next steps

[7:24–7:57] To close. The decision is practical: review the UK manual credits, the fee lines and the two bulk reversals first, because that is where most credit value sits, then assess Ireland and the Netherlands. The limits are clear: booked value is not profit, credits are not verified returns, and it is two years of one retailer. Next I would need margins, reasons for manual credits, returns data and current sales. Thank you; I'm happy to take questions.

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
