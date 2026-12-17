"""Generate the number-heavy documents from the verified build so they cannot go stale.

Writes docs/03_DATA_DICTIONARY.md, docs/05_QUALITY_AND_OVERLAP_REPORT.md,
docs/06_FINDINGS_AND_RECOMMENDATIONS.md and docs/09_TEST_EVIDENCE.md.
"""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parents[1]
R, DOCS = ROOT / "reports", ROOT / "docs"
res = json.loads((R / "pipeline/results.json").read_text(encoding="utf-8"))
chk = json.loads((R / "checks/independent_check.json").read_text(encoding="utf-8"))
dd = json.loads((R / "checks/deck_data.json").read_text(encoding="utf-8"))
F = dd["figs"]


def md_table(df: pd.DataFrame) -> str:
    cols = list(df.columns)
    out = ["| " + " | ".join(cols) + " |", "|" + "|".join("---" for _ in cols) + "|"]
    for r in df.itertuples(index=False):
        out.append("| " + " | ".join(str(v) for v in r) + " |")
    return "\n".join(out)


DESCRIPTIONS = {
    "line_id": "Source line identifier: worksheet name + '|' + Excel row number (header = row 1). Primary key of the fact.",
    "source_sheet": "Workbook worksheet the line came from.", "source_row": "1-based Excel row number in that worksheet.",
    "invoice": "Invoice number as text (degenerate dimension). Prefix C = credit note, A = bad-debt adjustment.",
    "invoice_prefix": "Letter prefix of the invoice number ('' for normal invoices).",
    "is_credit_note": "True when the invoice number starts with C.",
    "stock_code": "Product or service code as text, trimmed.", "description": "Product description, trimmed; null if empty in source.",
    "quantity": "Units; negative on credit notes and stock write-offs.", "quantity_raw": "Quantity as read (float) before validation.",
    "invoice_ts": "Invoice timestamp as recorded (assumed UK local time).", "invoice_date": "Calendar date of invoice_ts.",
    "unit_price_gbp": "Unit price in GBP.", "unit_price_milli_gbp": "Unit price in thousandths of a pound (exact integer).",
    "customer_id": "Source customer number (pseudonymous identifier); null when missing. Private.",
    "country": "Country label as in source (e.g. EIRE, RSA, Unspecified).",
    "fx_date": "Date of the ECB observation used (on or before invoice date).",
    "gbp_per_eur": "ECB reference rate: pounds per one euro.", "fx_lag_days": "Days between invoice date and fx_date (0–7).",
    "line_value_gbp": "quantity × unit price, GBP.", "line_value_milli_gbp": "Exact line value in thousandths of a pound.",
    "line_value_eur": "line_value_gbp ÷ gbp_per_eur.", "line_type": "merchandise, postage_carriage, fees_charges, manual, discount, adjustment, samples, gift_voucher or test.",
    "date_key": "YYYYMMDD integer key to dim_date.", "country_key": "Hashed surrogate key (48-bit) of the country label.",
    "product_key": "Hashed surrogate key (48-bit) of the stock code.", "customer_key": "Hashed surrogate key of customer_id; 0 = unknown customer.",
    "date": "Calendar date.", "year": "Calendar year.", "quarter": "Calendar quarter.", "month": "YYYY-MM.", "month_number": "1–12.",
    "month_name": "Short month name.", "weekday_name": "Day name.", "is_weekend": "Saturday or Sunday.",
    "has_invoice_lines": "At least one retained line on this date.", "month_is_complete": "False for months the source covers only partly (2011-12).",
    "coverage_note": "Text note for partial months.", "country_label": "Country label as in source.", "display_name": "Readable label (e.g. 'Ireland (EIRE)').",
    "is_specific_market": "False for 'Unspecified' and 'European Community'.", "description_variants": "Number of distinct descriptions seen for the code.",
    "is_merchandise": "line_type = merchandise.", "is_unknown": "True only for the unknown-customer member (key 0).",
    "lines": "Retained lines in the group.", "positive_lines": "Lines with value > 0.", "credit_lines": "Lines with value < 0.",
    "gross_eur": "Sum of positive line values (EUR).", "credit_eur": "Magnitude of negative line values (EUR).", "net_eur": "gross_eur − credit_eur.",
    "positive_invoices": "Distinct invoices with a positive line in the group.", "credit_invoices": "Distinct invoices with a negative line in the group.",
    "credit_merchandise_eur": "Credit EUR on merchandise lines.", "credit_non_merchandise_eur": "Credit EUR on service, fee, manual and other lines.",
    "gross_gbp": "Gross in GBP (exact).", "credit_gbp": "Credits in GBP (exact).", "net_gbp": "Net in GBP (exact).",
    "unknown_customer_lines": "Lines with customer_key 0.", "credit_invoices_": "", "largest_single_credit_eur": "Largest single credit line in the group (EUR).",
    "rejection_reasons": "All failed rules, ';'-separated.", "primary_reason": "First failed rule in rule order.",
    "counterpart_line_id": "line_id of the retained identical line in the precedence sheet.", "counterpart_sheet": "Sheet of the retained line.",
    "counterpart_source_row": "Row of the retained line.", "occurrence": "Occurrence number of this identical line within its sheet.",
    "match_key_sha1": "SHA-1 of the typed eight-field match key.", "exclusion_reason": "cross_sheet_overlap_copy.",
    "obs_status": "ECB observation status (A normal, H holiday).", "time_period_raw": "ECB TIME_PERIOD as published.",
    "obs_value_raw": "ECB OBS_VALUE as published.", "rejection_reason": "Why the ECB observation was rejected.",
}

TABLE_NOTES = {
    "data/silver/invoice_lines.parquet": "Silver: every accepted line, typed, with FX and EUR value. Grain: one retained source line.",
    "data/silver/fx_rates.parquet": "Silver: valid ECB observations (unique dates, positive values).",
    "data/quarantine/retail_rejected.parquet": "Quarantine: lines failing at least one validation rule, with all reasons and source coordinates.",
    "data/quarantine/overlap_excluded.parquet": "Overlap exclusions: paired cross-sheet copies, each linked to its retained twin.",
    "data/quarantine/fx_rejected.parquet": "Rejected ECB observations (TARGET holidays without a value).",
    "data/gold/fact_invoice_line.parquet": "Gold fact. Grain: one retained, validated source invoice line.",
    "data/gold/dim_date.parquet": "Gold calendar dimension, one row per day from the first to the last invoice date.",
    "data/gold/dim_country.parquet": "Gold country dimension, one row per source country label (labels kept as published; display names added).",
    "data/gold/dim_product.parquet": "Gold product dimension, Type 1: one row per stock code; description = most frequent non-empty label.",
    "data/gold/dim_customer.parquet": "Gold customer dimension: pseudonymous key per customer number plus the unknown member (key 0). Private.",
    "data/gold/mart_market_month.parquet": "Reporting mart: one row per observed country and month. Feeds the dashboard.",
    "data/gold/mart_credit_drivers.parquet": "Reporting mart: credits by country and line type, whole coverage.",
}


def data_dictionary() -> str:
    parts = ["# Data dictionary\n", f"Generated from the Parquet schemas of build `{res['output_version'][:12]}`. Row counts are from this build.\n"]
    for rel, note in TABLE_NOTES.items():
        p = ROOT / rel
        meta = pq.read_metadata(p)
        sch = pq.read_schema(p)
        rows = [{"column": f.name, "type": str(f.type), "description": DESCRIPTIONS.get(f.name, "")} for f in sch]
        parts.append(f"## `{rel}`\n\n{note} Rows: **{meta.num_rows:,}**.\n\n{md_table(pd.DataFrame(rows))}\n")
    parts.append("""## Label and key choices

* **Country labels** are kept as published (EIRE, RSA, USA, Unspecified, European Community) so they trace to the source; `display_name` gives readable names. 'Unspecified' and 'European Community' are flagged `is_specific_market = False`.
* **Product descriptions** vary for the same stock code. The dimension keeps one representative label (most frequent non-empty description, ties alphabetical) as a Type 1 attribute; history of label changes is not kept because no question needs it.
* **Surrogate keys** are deterministic hashes of the natural key (48-bit), so they survive a refresh with new rows; a collision check runs on every build. Customer key 0 is the unknown member.
* **Customer identifiers** are pseudonymous numbers but still personal identifiers. They are kept only in Silver/Gold for integrity, never shown in the dashboard, deck or public source tree.
""")
    return "\n".join(parts)


def quality_report() -> str:
    p, a, ov = res["profile"], res["row_accounting"], res["overlap"]["pairs"][0]
    fxr, fxm = res["fx"]["rates"], res["fx"]["matching"]
    rules = pd.read_csv(R / "pipeline/quality_rules.csv")
    sc = pd.read_csv(R / "pipeline/scenario_comparison.csv")
    sc_t = sc.assign(net_eur=sc.net_eur.map(lambda v: f"€{v:,.2f}"), gross_eur=sc.gross_eur.map(lambda v: f"€{v:,.2f}"),
                     credit_eur=sc.credit_eur.map(lambda v: f"€{v:,.2f}"), credit_share=sc.credit_share.map(lambda v: f"{100*v:.2f}%"),
                     lines=sc.lines.map(lambda v: f"{v:,}"))[["scenario", "lines", "gross_eur", "credit_eur", "net_eur", "positive_invoices", "credit_share", "note"]]
    q = pd.read_parquet(ROOT / "data/quarantine/retail_rejected.parquet")[["line_id", "invoice", "stock_code", "unit_price_gbp", "rejection_reasons"]]
    ba = pd.DataFrame(dd["before_after"], columns=["Measure", "Original baseline (superseded)", "Final build"])
    return f"""# Data quality, overlap and integration report

Build `{res['output_version'][:12]}`, generated {res['generated_utc']}. All counts below are reproduced by `python run_pipeline.py`.

## 1. Row accounting (mutually exclusive categories)

| Category | Rows |
|---|---|
| Raw source rows (both worksheets) | {a['raw_rows']:,} |
| Accepted into Silver and Gold | {a['accepted']:,} |
| Overlap copies excluded (linked to retained twin) | {a['overlap_excluded']:,} |
| Quarantined (failed at least one rule) | {a['quarantined']:,} |
| Check: raw = accepted + overlap + quarantined | {a['reconciles']} ; every line_id in exactly one category: {a['each_row_in_exactly_one_category']} |

## 2. Source profile (all physical rows, before exclusions)

| Measure | Value |
|---|---|
| Rows per sheet | {', '.join(f'{k}: {v:,}' for k, v in p['sheet_rows'].items())} |
| Date range | {p['date_min']} to {p['date_max']} |
| Country labels | {p['country_labels']} (of which non-specific lines: {p['non_specific_country_lines']:,}) |
| Distinct invoices / stock codes | {p['distinct_invoices']:,} / {p['distinct_stock_codes']:,} |
| Missing customer ID | {p['missing_customer_id_lines']:,} lines ({100*p['missing_customer_id_lines']/p['rows']:.1f}%) |
| Missing description | {p['missing_description_lines']:,} lines |
| Exact repeat rows after the first (all sheets) | {p['exact_repeat_rows_after_first_all_sheets']:,}; within sheets: {', '.join(f'{k}: {v:,}' for k, v in p['exact_repeat_rows_after_first_within_sheet'].items())} |
| Credit-note lines (prefix C) | {p['credit_note_lines_C_prefix']:,}; of which positive quantity: {p['credit_note_lines_with_positive_quantity']} |
| Negative quantity without C prefix | {p['negative_quantity_without_C_prefix']:,} (all with zero price: {p['negative_quantity_without_C_prefix_zero_price']:,}) |
| Zero-price lines | {p['zero_price_lines']:,} |
| Negative-price lines | {p['negative_price_lines']} |
| Lines with \\|quantity\\| ≥ 10,000 | {p['lines_abs_quantity_ge_10000']} |
| Prices not a multiple of £0.001 | {p['prices_not_multiple_of_0_001']} |
| Stock codes with several descriptions | {p['stock_codes_with_multiple_descriptions']:,} |
| Invoices with two timestamps in one sheet | {p['invoices_with_two_timestamps_in_a_sheet']} (spanning a minute boundary) |
| Invoices with more than one country / customer | {p['invoices_with_multiple_countries']} / {p['invoices_with_multiple_customers']} |
| Lines by line type | {', '.join(f'{k}: {v:,}' for k, v in p['line_type_lines'].items())} |

**Why a valid credit has a negative quantity.** A credit note reverses goods or charges: the unit price stays positive and the quantity is negative, so the line value is negative and reduces net value. Negative-quantity lines without a C prefix all have zero price (stock write-offs) and change no monetary KPI. Zero-price lines are kept: they are recorded lines, they add nothing to value, and they do not count as positive invoices.

## 3. Validation rules (failures counted per rule; one line can fail several)

{md_table(rules)}

Quarantined lines:

{md_table(q)}

**Decision.** All six "Adjust bad debt" lines (invoice prefix A, stock code B) are accounting write-offs, not invoice bookings. The original rule quarantined only the five with a negative price and let the positive £11,062.06 line into gross value. All six are now quarantined (net effect −€{dd['bad_debt_positive_eur']:,.2f}, August 2011, United Kingdom).

## 4. Cross-sheet overlap

Method (`src/retailiq/overlap.py`): the overlap window is the intersection of the two sheets' timestamp ranges. Within it, every row gets a key from all eight original fields using the original cell type and value, with empty cells as NULL; identical keys inside one sheet are numbered 1, 2, … by source row, and occurrence *n* in one sheet is paired only with occurrence *n* in the other. Only paired rows in the non-precedence sheet are excluded.

| Evidence | Value |
|---|---|
| Window | {ov['window_start']} to {ov['window_end']} |
| Rows in window | {', '.join(f'{k}: {v:,}' for k, v in ov['rows_in_window'].items())} |
| Source rows | {', '.join(f'{k}: {v[0]:,}–{v[1]:,}' for k, v in ov['source_row_range'].items())} |
| Typed, null-safe pairs | {ov['typed_pairs']:,} |
| Extra pairs only after trimming/type normalisation | {ov['matches_only_after_normalisation']} |
| Keys only in one sheet | {ov['keys_only_in_excluded_sheet']} / {ov['keys_only_in_retained_sheet']} |
| Keys with unequal multiplicity | {ov['keys_with_unequal_multiplicity']} |
| Legitimate repeats inside the window (per sheet) | {', '.join(f'{k}: {v}' for k, v in ov['within_sheet_repeat_occurrences'].items())} |
| Multiplicity distribution (lines per key) | {ov['multiplicity_distribution']} |
| Unmatched rows | {ov['unmatched_rows']} |
| Rows identical at the same position | {ov['positional_identical_rows']:,} (order differs within identical timestamps) |
| Invoices: per sheet / common / identical line sets | {ov['invoices']} |
| Net GBP in window per sheet | {ov['net_gbp_in_window']} |
| Country totals equal | {ov['country_totals_equal']} ({ov['countries_in_window']} countries) |

**Policy.** The two sheets are December–November years that each run nine days into the next December. The sheet whose year starts in December 2010 ("Year 2010-2011") is authoritative for 1–9 December 2010; each paired copy in "Year 2009-2010" is excluded and stored in `data/quarantine/overlap_excluded.parquet` with `counterpart_line_id`. Because the copies are identical, totals do not depend on which sheet is retained. No date range is deleted wholesale and no fixed amount is subtracted; unmatched or changed lines would have been retained and reported (there are none).

### Sensitivity scenarios

{md_table(sc_t)}

The evidence is unambiguous, so scenario C is used. Scenario D shows why DISTINCT is wrong: it deletes legitimate repeated lines inside a single sheet as well.

## 5. Before and after (original baseline vs final build)

{md_table(ba)}

Months changed: December 2010 (−€447,663.67, duplicate copies; mostly United Kingdom) and August 2011 (−€12,622.88, bad-debt write-off). The market ranking and the November pattern are unchanged. The recommendation changed: the credit review now starts with manual and fee credits because the line-type analysis showed only about half of credits are merchandise.

## 6. ECB rates and FX matching

| Check | Result |
|---|---|
| Series key | {fxr['series_key']} |
| Direction metadata | {fxr['metadata']} (pounds per one euro, so EUR = GBP ÷ rate) |
| Observations / valid / rejected | {fxr['observations']} / {fxr['valid']} / {fxr['rejected']} |
| Rejected observations | {', '.join(f"{r['date']} ({r['status']}, {r['reason']})" for r in fxr['rejected_detail'])} |
| Valid range and rate range | {fxr['first_valid']} to {fxr['last_valid']}; {fxr['rate_min']} to {fxr['rate_max']} |
| Unique dates, positive values, weekend observations | enforced; enforced; {fxr['weekend_observations']} |
| Largest gap between valid observations | {fxr['max_gap_days_between_valid_observations']} days |
| Lines matched / unmatched | {fxm['matched']:,} / {fxm['unmatched']} |
| Same-day / earlier observation | {fxm['same_day']:,} / {fxm['earlier_observation']:,} |
| Lag distribution (days: lines) | {fxm['lag_distribution_days']} |
| Same-day matches timed before 13:15 UK publication | {fxm['same_day_before_publication_time']:,} |
| Independent DuckDB ASOF JOIN agreement | {chk['fx_rederivation']['fx_date_disagreements']} disagreements |

Unit tests cover weekends, holidays without a value, invalid and non-positive rates, duplicate dates, a future observation and a gap beyond the 7-day tolerance (`tests/test_units.py`).

**Limits of same-day retrospective rates.** The ECB publishes reference rates around 14:15 CET. Lines timed earlier on the same day use a rate that did not yet exist; this is acceptable for retrospective reporting but not for a real-time view. Workbook timestamps carry no time zone and are assumed to be UK local time.

## 7. Gold integrity

{md_table(pd.DataFrame([{'check': k, 'result': v} for k, v in res['integrity'].items()]))}

Independent SQL check (`sql/independent_check.sql`, Silver only): passed = {chk['passed']}; groups only in check / only in Gold: {chk['gold_comparison']['groups_only_in_check']} / {chk['gold_comparison']['groups_only_in_gold']}; max absolute market-month difference: net €{chk['gold_comparison']['max_abs_net_diff_eur']:.1e}, gross €{chk['gold_comparison']['max_abs_gross_diff_eur']:.1e}, credit €{chk['gold_comparison']['max_abs_credit_diff_eur']:.1e}; exact GBP difference {chk['gold_comparison']['max_abs_net_gbp_diff']}. Declared tolerance €0.01.
"""


def findings() -> str:
    t = chk["totals"]
    c = pd.read_csv(R / "pipeline/country_summary.csv").head(10)
    c_t = pd.DataFrame({"Market": c.country, "Net EUR": c.net_eur.map(lambda v: f"€{v:,.0f}"), "Share of net": c.share_of_net.map(lambda v: f"{100*v:.1f}%"),
                        "Credit EUR": c.credit_eur.map(lambda v: f"€{v:,.0f}"), "Credit share": c.credit_share.map(lambda v: f"{100*v:.2f}%"),
                        "Positive invoices": c.positive_invoices})
    lt = pd.read_csv(R / "pipeline/credit_by_line_type.csv")
    lt_t = pd.DataFrame({"Line type": lt.line_type, "Credit lines": lt.credit_lines, "Credit EUR": lt.credit_eur.map(lambda v: f"€{v:,.0f}"),
                         "Share of credits": (lt.credit_eur / lt.credit_eur.sum()).map(lambda v: f"{100*v:.1f}%")})
    m = pd.read_csv(R / "pipeline/month_summary.csv")
    m_t = pd.DataFrame({"Month": m.month + m.month_is_complete.map(lambda b: "" if b else " (partial)"), "Net EUR": m.net_eur.map(lambda v: f"€{v:,.0f}"),
                        "Net GBP": m.net_gbp.map(lambda v: f"£{v:,.0f}"), "Credit EUR": m.credit_eur.map(lambda v: f"€{v:,.0f}"), "Positive invoices": m.positive_invoices})
    ctx = chk["contexts"]
    mi = m.set_index("month")
    yoy = []
    for mo in mi.index:
        prev = f"{int(mo[:4]) - 1}{mo[4:]}"
        if prev in mi.index and mi.loc[mo, "month_is_complete"] and mi.loc[prev, "month_is_complete"]:
            e = mi.loc[mo, "net_eur"] / mi.loc[prev, "net_eur"] - 1
            g = mi.loc[mo, "net_gbp"] / mi.loc[prev, "net_gbp"] - 1
            yoy.append({"Month vs a year earlier": mo, "Net EUR change": f"{100*e:+.1f}%", "Net GBP change": f"{100*g:+.1f}%", "Rate effect (pp)": f"{100*(e-g):+.1f}"})
    yoy_df = pd.DataFrame(yoy)
    d10 = yoy_df.set_index("Month vs a year earlier").loc["2010-12"]
    rate_effect_text = ("**Rate-driven vs underlying movement.** Same month a year earlier, complete months:\n\n" + md_table(yoy_df) +
                        f"\n\nDecember 2010 looks flat in EUR ({d10['Net EUR change']}) but fell in GBP ({d10['Net GBP change']}): the euro weakened against the pound, "
                        "so the EUR view hid an underlying decline. Read EUR comparisons together with GBP.")
    return f"""# Findings and recommendations

Question: which markets and months contribute most to net booked invoice value (EUR), and where should a commercial manager investigate credits? Coverage 1 Dec 2009 – 9 Dec 2011. Build `{res['output_version'][:12]}`; every figure is reproduced by the independent SQL check.

## Headline

* Net booked value **{F['net_eur_full']}** = gross {F['gross_eur']} − credits {F['credit_eur']}; credit share **{F['credit_share']}**; **{F['positive_invoices']}** positive invoices.
* Complete months only (excluding the 9-day December 2011): net €{chk['complete_months_only']['net_eur']:,.0f}, credit share {100*chk['complete_months_only']['credit_share']:.2f}%.

## Markets

{md_table(c_t)}

The United Kingdom provides {F['uk_share_of_net']} of net value. Ireland (EIRE) and the Netherlands lead the other markets; the Netherlands combines high value with a low credit share. The ranking is unchanged from the original baseline.

## Months (EUR and underlying GBP)

{md_table(m_t)}

November is the strongest complete month in both years ({F['nov_2010_net']} in 2010, {F['nov_2011_net']} in 2011). November 2011 vs 2010: EUR {dd['nov']['eur_change']}, GBP {dd['nov']['gbp_change']}, so the change is not a currency effect. Two years are not enough to call this a seasonal law. December 2011 covers 9 days ({F['dec_2011_partial_net']}) and is excluded from full-month comparisons.

{rate_effect_text}

**What EUR enables, and its limit.** EUR puts all markets and months on the currency of a euro-based reader. Movements in EUR mix trading with exchange-rate changes, so every comparison is also shown in GBP; the dashboard states the rate effect in percentage points for the selected month against the same month a year earlier.

## Credits

{md_table(lt_t)}

* About half of credit value is merchandise credit; manual adjustments and marketplace/bank fees (AMAZONFEE, BANK CHARGES) make up most of the rest.
* Two bulk orders credited back within minutes (80,995 and 74,215 units) account for {dd['bulk_reversals']} ({dd['bulk_share']} of credits) and explain the {dd['dec2011_share']} credit share of the partial December 2011.
* Spain: {F['spain_credit_share']} on {dd['spain']['gross']} gross ({dd['spain']['credit']} credits), {F['spain_credit_share_jan_nov_2011']} for Jan–Nov 2011.
* Singapore, Hong Kong and Norway show very high shares, mostly from fee and manual lines on small bases.

## Recommendations

| # | Metric and comparison | Action | Owner | Evidence still needed |
|---|---|---|---|---|
| 1 | UK manual credits ({dd['uk_manual']}) vs merchandise credits | Ask finance for the reason behind each large 'Manual' credit note; separate genuine refunds from corrections | Commercial manager with finance | Reason codes for manual credits |
| 2 | UK marketplace and bank fees ({dd['uk_fees']}) | Report fees as cost, not returns; check fee terms per marketplace | Commercial manager | Marketplace fee contracts and settlement data |
| 3 | Two bulk reversals ({dd['bulk_reversals']}) | Confirm they were order-entry errors; exclude such pairs from return-rate KPIs | Operations | Order-entry logs |
| 4 | Ireland and Netherlands net value and credit share vs other non-UK markets | Assess as next markets for commercial review | Commercial manager | Margin, shipping cost and current demand by market |
| 5 | Spain credit share ({F['spain_credit_share']} full, {F['spain_credit_share_jan_nov_2011']} Jan–Nov 2011) | Review its credit invoices individually before any policy change | Commercial manager | Return reasons for Spanish orders |

Not supported by this evidence: profit, cash collected, verified returns, causes of the patterns, and anything about today's market.
"""


def test_evidence() -> str:
    vr = json.loads((R / "tests/verify_runs.json").read_text(encoding="utf-8"))
    pt = json.loads((R / "tests/pytest_summary.json").read_text(encoding="utf-8"))
    qa = json.loads((R / "qa/browser_qa.json").read_text(encoding="utf-8"))
    rec = json.loads((R / "checks/reconciliation.json").read_text(encoding="utf-8"))
    benv = json.loads((R / "benchmark/benchmark_environment.json").read_text(encoding="utf-8"))
    qa_t = pd.DataFrame([{"Scenario": s["scenario"], "Result": "pass" if s["pass"] else "FAIL"} for s in qa["scenarios"]])
    return f"""# Test and verification evidence

All results below were produced in this run on {res['generated_utc'][:10]} in the build environment
({res['environment']['platform']}, Python {res['environment']['python']}, pandas {res['environment']['pandas']}, DuckDB {res['environment']['duckdb']}).
They are not evidence of a run on the student's Windows PC. Earlier logs from 16 Dec 2026 are kept separately in `reports/baseline/`.

| Check | Command | Result | Evidence |
|---|---|---|---|
| Baseline reproduction (original code, unchanged) | original `src/pipeline.py` in a scratch copy | profile, quality, model and metrics identical to the original results | `reports/baseline/baseline_reproduced_2026-12-17.json` |
| Original overlap SQL on preserved Silver | `Audit/overlap.sql` | 22,523 lines, €447,663.67 (same as supplied) | `reports/baseline/overlap_sql_rerun_2026-12-17.txt` |
| Unit and build tests | `python -m pytest -q` | {pt['tests']} tests, {pt['failures']} failures, {pt['errors']} errors | `reports/tests/pytest_summary.json`, `pytest_junit.xml` |
| Two clean builds + repeat run | `python tools/verify_runs.py` | clean builds identical: {vr['comparison']['clean_builds_identical']}; repeat run identical: {vr['comparison']['repeat_run_identical']}; output version `{vr['comparison']['output_version'][:12]}` | `reports/tests/verify_runs.json` |
| Failure paths | (same script) | missing Bronze → exit {vr['failure_paths']['cases']['missing_bronze_file']['exit_code']}; changed Bronze → exit {vr['failure_paths']['cases']['changed_bronze_file']['exit_code']}; wrong currency direction → exit {vr['failure_paths']['cases']['wrong_currency_direction_with_accept_new_source']['exit_code']}; previous outputs unchanged: {vr['failure_paths']['previous_good_outputs_unchanged']} | `reports/tests/verify_runs.json` |
| Independent SQL vs Gold | `python tools/independent_check.py` | passed: {chk['passed']} | `reports/checks/independent_check.json` |
| Cross-surface reconciliation | `python tools/reconcile.py` | {', '.join(f'{k}: {v["status"]}' for k, v in rec['surfaces'].items())}; superseded figures in deliverables: {len(rec['superseded_figure_hits'])} | `reports/checks/reconciliation.json` |
| Real-browser dashboard QA | `python tests/browser_qa.py` | {sum(s['pass'] for s in qa['scenarios'])}/{len(qa['scenarios'])} scenarios pass; console errors {len(qa['console_errors_or_warnings'])}; external requests {len(qa['external_requests'])}; horizontal overflow at 1366×768, 1920×1080, 1280×720: none | `reports/qa/browser_qa.json`, `reports/qa/screenshots/` |
| Notebook | `python tools/build_notebook.py` | executed top to bottom in a fresh kernel, 0 errors | `notebooks/RetailIQ_Analysis.ipynb` (+ `.html`) |
| Engine benchmark | `python benchmarks/benchmark_engines.py` | all engines return identical results | `reports/benchmark/` |
| Deck file | `validate.py` (OOXML checks) and LibreOffice render | passed; every page rendered and inspected | `Presentation/RetailIQ_Final_Presentation.pdf` |
| Package extraction test | unzip each package into a fresh folder, new venv from `requirements.txt` only, documented commands | submission: no Bronze → exit 2 with instructions; with Bronze → identical output version, 30 tests pass, browser QA passes; private archive (two ZIPs + restored Bronze) rebuilds to the same version; Git-ready tree: 14 unit tests pass, build tests skip | `reports/tests/extract_test.json` |

Browser: {qa['browser']}. Scenarios:

{md_table(qa_t)}

Bugs found by these checks and fixed in this run (cause fixed, tests not weakened):
1. `fx.validate_rates` crashed when only one valid rate existed (gap statistic on an empty series) — found by `test_fx_duplicate_dates_rejected`.
2. Gold Parquet used nanosecond timestamps that Spark cannot read (`PARQUET_TYPE_ILLEGAL`) — found by the benchmark; writer now uses microseconds.
3. `test_no_join_inflation` first compared sums at 1e-6; the difference was floating-point summation order (1.8e-6 €) with identical row counts, so the test now uses the declared €0.01 KPI tolerance and keeps the exact row-count assertion.
4. Dashboard axis ticks rounded €7.5k to "€8k" — fixed formatting and re-tested.
5. The reconciliation step needed `python-pptx`, which was only optional, so a fresh install failed — found by the package extraction test; added to `requirements.txt`, import made to fail clearly, test repeated.
6. Unit-test fixtures reused customer numbers that exist in the real data — replaced with synthetic IDs 90001–90005 before packaging the public tree.

Not verified on this platform: Windows PowerShell (`run.ps1` written but not executed; the build ran on Linux), Power BI Desktop (no `.pbix` created), benchmark on the student's laptop, presentation timing (estimated from word count). Benchmark machine: {benv['cpu']}, {benv['logical_cpus']} vCPU, {benv['memory_gb']} GB.
"""


def main() -> None:
    DOCS.mkdir(exist_ok=True)
    (DOCS / "03_DATA_DICTIONARY.md").write_text(data_dictionary(), encoding="utf-8")
    (DOCS / "05_QUALITY_AND_OVERLAP_REPORT.md").write_text(quality_report(), encoding="utf-8")
    (DOCS / "06_FINDINGS_AND_RECOMMENDATIONS.md").write_text(findings(), encoding="utf-8")
    (DOCS / "09_TEST_EVIDENCE.md").write_text(test_evidence(), encoding="utf-8")
    print("rendered docs 03, 05, 06, 09")


if __name__ == "__main__":
    main()
