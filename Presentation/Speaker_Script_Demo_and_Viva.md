# RetailIQ: speaker script, demo script and viva preparation

All figures come from verified build `00c586d7649e` (independent SQL check passed). Speaking times below are **estimates from word count, not a measured rehearsal**. Record your own timing in the rehearsal log at the end.

Target: about 10 min 30 s including the demo, hard ceiling 12 min (working assumption; follow your lecturer's current guidance if it differs). No presentation date is printed on the deck because the dates in the project files and course calendar disagree.

## Timing plan (estimated)

| Slide | Title | Estimated time |
|---|---|---|
| 1 | RetailIQ | 0:24 |
| 2 | UK makes 84.9% of net value; half of credits are not returns | 0:52 |
| 3 | Two independent sources put every market on one euro basis | 0:38 |
| 4 | A file-based medallion pipeline with an independent SQL check | 0:36 |
| 5 | Every source row is accounted for exactly once | 0:40 |
| 6 | Only exact cross-sheet copies are removed: €448k off net value | 1:01 |
| 7 | One invoice line per fact row; five KPIs from one contract | 0:48 |
| 8 | Outside the UK, Ireland and the Netherlands lead | 0:35 |
| 9 | November is the strongest complete month in both years | 0:33 |
| 10 | Investigate manual and fee credits before product returns | 0:41 |
| 11 | Live demo: the same answer, interactively | 1:45 |
| 12 | At 1M rows one machine is enough; Spark pays to coordinate | 0:29 |
| 13 | Decision, uncertainty and the next data needed | 0:42 |
| | **Total main deck** | **9:44** (plus about 45 s for transitions and switching to the browser) |

Slides 14–18 are backup slides for questions.

## Speaker script (same text as the PowerPoint speaker notes)

### Slide 1: RetailIQ

[0:00–0:24] Good morning. I'm Manaf Abbas. RetailIQ answers one management question: which markets and months make the most net booked value for a UK online retailer, and where should a commercial manager look first when investigating credits. Everything I show today comes from one verified build of the pipeline, and I'll show you how I checked it.

### Slide 2: UK makes 84.9% of net value; half of credits are not returns

[0:24–1:16] Here is the answer first. Over the two years, net booked value is €22.05M: €23.75M of positive invoice lines less €1.70M of credits. The UK accounts for 84.9% of it, so overall performance is essentially UK performance. Credits are 7.17% of gross value, and the important finding is what they consist of: only about half are merchandise credits. The rest are manual adjustments and marketplace or bank fees. So my recommendation is to start the credit investigation with UK manual credits and fee lines, look at Ireland and the Netherlands as the next markets, but only with cost data, and to treat Spain's high share as a small-base check. These are booked values, not profit, and credits are not verified returns.

### Slide 3: Two independent sources put every market on one euro basis

[1:16–1:54] The UCI workbook holds just over a million invoice lines, priced in pounds. The ECB series is pounds per one euro, so I divide, not multiply. Each line takes the latest rate on or before its invoice date, at most seven days back, so weekends and holidays are covered and no future rate is used. Euros put every market on one basis, and I keep pounds alongside: November 2011 against 2010 is up 2.4 percent in euros and 2.7 in pounds, so that change is trading, not currency.

### Slide 4: A file-based medallion pipeline with an independent SQL check

[1:54–2:30] This is a local medallion design on Parquet. Bronze keeps the source files untouched and pinned by hash. Silver types every field, keeps sheet and row for lineage, joins the rate and sets aside rejected and duplicate rows with reasons. Gold is a star schema with two marts. A run only replaces the previous outputs after every check passes. DuckDB then recomputes all KPIs from Silver without reading Gold, and every surface is compared with that. The dashed boxes are extensions, not deployed.

### Slide 5: Every source row is accounted for exactly once

[2:30–3:10] This is the reconciliation. 1,067,371 physical rows go into exactly one of three categories: 1,044,842 accepted, 22,523 duplicate copies from the worksheet overlap, and 6 bad-debt adjustments in quarantine. Each excluded row keeps its sheet, row and reason. The FX join matched everything, and DuckDB's own as-of join picks the same rate date for every line. In the model there are no duplicate keys, no orphan facts, and joining all four dimensions keeps the row count, so nothing is double counted. Rule failures are counted per rule, because one line can fail two rules.

### Slide 6: Only exact cross-sheet copies are removed: €448k off net value

[3:10–4:11] The biggest correction concerns the overlap. Both worksheets cover the first nine days of December 2010. I compared the two sheets on all eight original fields, keeping the original cell types and treating empty cells as equal, and I numbered repeated lines so that two identical lines on one invoice are matched one to one, not collapsed. Every one of the 22,523 rows has a twin in the other sheet with the same multiplicity, all 1,088 invoices are identical, and no match depends on normalisation. So these are copies. I keep the later sheet, exclude each paired copy and store a link to the row it duplicates. A blanket DISTINCT would have been wrong: it removes legitimate repeated lines too. The adopted policy lowers net value by about €448k, almost all of it in December 2010, which falls from €1.33M to €0.89M.

### Slide 7: One invoice line per fact row; five KPIs from one contract

[4:11–4:59] The star schema has one fact row per retained source invoice line. The line, not the invoice, is the grain, because one invoice has many lines. It joins many-to-one to date, country, product and customer. Missing customer IDs map to an unknown member, key zero, so their value is kept. Surrogate keys are hashes of the natural key, so a stock code keeps the same key after a refresh. The five KPIs come from one definition in the code, and the dashboard, independent SQL and Power BI measures all implement the same formulas. Net is gross minus credits, and the credit share is a ratio of sums, never an average of percentages.

### Slide 8: Outside the UK, Ireland and the Netherlands lead

[4:59–5:34] By market, the UK dominates with 84.9% of net value, so I show it separately. Among the other markets, Ireland and the Netherlands lead at roughly seven hundred and six hundred and forty thousand euros, followed by Germany and France. The Netherlands is interesting because its credit share is only about one percent. The ranking did not change after the overlap correction. These are bookings, so before calling any of them an opportunity we would need margin, shipping cost and current demand.

### Slide 9: November is the strongest complete month in both years

[5:34–6:07] Over time, value builds from September and peaks in November in both years, €1.66M and €1.70M. With only two years I describe this as a pattern to plan around, not a proven seasonal effect. Two corrections matter here: December 2010 was inflated by the duplicated rows and is now 0.89 million euros, and December 2011 has only nine days, so I exclude it from full-month comparisons; its high credit share comes from a single large reversal.

### Slide 10: Investigate manual and fee credits before product returns

[6:07–6:48] This is the credit answer. Of €1.70M in credits, only 49% are merchandise credits. Manual adjustments are 29% and marketplace or bank fees 20%. So the investigation order I recommend is: first, the UK manual credit notes, which are large single lines; second, the Amazon fees and bank charges, which are costs, not returns; third, two bulk orders of eighty thousand and seventy-four thousand units that were credited back within minutes and alone make up 17% of credits; and only then Spain, whose 15.94% rests on a small gross base and falls to 11.42% in 2011.

### Slide 11: Live demo: the same answer, interactively

[6:48–8:33] DEMO (fixed allowance 1:45). Open RetailIQ_Dashboard.html from the RetailIQ dashboard folder. One: with all markets, point at the five cards and the coverage line; the net value matches slide two. Two: tick 'Rank markets outside the UK only'; Ireland and the Netherlands come first. Three: choose Spain; show the 15.94 percent credit share with its euro amount, then click 'Jan–Nov 2011' and show it fall to 11.42. Four: scroll to 'Where to investigate credits' and show that fees, manual and other credits are as large as merchandise credits for the UK. Five: tick 'Complete months only', then press Reset. If the browser fails, show the screenshots in reports/qa/screenshots in the same order.

### Slide 12: At 1M rows one machine is enough; Spark pays to coordinate

[8:33–9:02] Same Parquet input, same query, one warm-up and five timed runs, identical results from all three engines. DuckDB took 0.27 seconds, Pandas 0.75 and Spark 1.48, plus 6.5 seconds to start. The plan shows why: Spark prunes columns and broadcasts the small tables, but still needs three shuffles. This is local parallelism, not a cluster. At a million rows one machine is enough; there is no universal winner.

### Slide 13: Decision, uncertainty and the next data needed

[9:02–9:44] To close. The decision this supports is narrow and practical: the commercial manager should first review the UK manual credits, the fee lines and the two bulk reversals, because that is where most credit value sits, and then assess Ireland and the Netherlands. The uncertainty is clear: these are booked values over two years for one retailer, not profit or verified returns, and almost a quarter of lines have no customer ID. To go further I would need margins and shipping costs, reasons for manual credits, returns data and current sales. Thank you; I'm happy to take questions.

### Backup slide 14: Before and after the overlap and adjustment review

Use if asked what changed. The baseline was reproduced exactly before any change, so the difference is due only to the two decisions: removing paired cross-sheet copies and quarantining all six bad-debt adjustment lines.

### Backup slide 15: FX matching and validation rules

Use if asked about quality rules or why some anomalies were kept. Negative quantities are valid credits; negative prices only occur on bad-debt write-offs.

### Backup slide 16: Storage and platform options for this workload

Use if asked why no lakehouse, NoSQL or cloud. The core question is answerable with descriptive BI on one machine; each option is listed with the problem it would solve.

### Backup slide 17: Reproducibility, tests and Power BI status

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

The pipeline is a local medallion design on Parquet with a star schema. An independent DuckDB check recomputes everything from Silver and matches Gold to the cent; two clean builds are identical. Limits: booked value is not profit or verified returns, and the data are two historical years."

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
19. **What about privacy?** Customer IDs are pseudonymous numbers but still identifiers: they stay in the private archive and the Gold customer dimension, never on the dashboard, slides or the public source tree.
20. **Why report in EUR if it can mislead?** EUR puts every market on the reader's currency, but it mixes trading with exchange-rate moves. December 2010 vs December 2009 is −0.1% in EUR but −6.4% in GBP: the weaker euro hid a real decline. That is why every mart row keeps GBP and the dashboard shows the rate effect (`sql/analysis_queries.sql`, query 3).
21. **What did the AI do, and what did you verify?** Answer this yourself, honestly, using `docs/AI_USE_AND_LIMITATIONS.md`. Name the checks you personally ran (for example `.\run.ps1`, the tests and the demo) and what you changed or rejected.

## Rehearsal log (fill in yourself)

| Date | Run | Measured time | What overran | Fix |
|---|---|---|---|---|
| | 1 | | | |
| | 2 | | | |
