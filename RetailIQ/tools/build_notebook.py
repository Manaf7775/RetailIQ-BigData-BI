"""Create and execute notebooks/RetailIQ_Analysis.ipynb from a fresh kernel.

The notebook imports the tested pipeline functions from src/retailiq; it does
not contain a parallel implementation.
"""
from __future__ import annotations

from pathlib import Path

import nbformat as nbf
from nbclient import NotebookClient

ROOT = Path(__file__).resolve().parents[1]
NB = ROOT / "notebooks" / "RetailIQ_Analysis.ipynb"

md, code = nbf.v4.new_markdown_cell, nbf.v4.new_code_cell
cells = [
    md("""# RetailIQ: profiling, quality, overlap evidence and Gold analysis

**Question.** Which markets and months contribute most to net booked invoice value (EUR), and where should a commercial manager investigate credits? Coverage: 1 Dec 2009 – 9 Dec 2011.

This notebook re-runs the profiling and checks with the same functions the pipeline uses (`src/retailiq`). It reads Bronze directly from the ZIP and the ECB CSV, and reads Gold from `data/gold` (build it first with `python run_pipeline.py`). Customer identifiers are never displayed."""),
    code("""import sys, json
from pathlib import Path
ROOT = Path.cwd().resolve().parent if Path.cwd().name == 'notebooks' else Path.cwd().resolve()
sys.path.insert(0, str(ROOT / 'src'))
import pandas as pd, duckdb
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from retailiq import config, ingest, overlap, quality, fx, kpi
pd.set_option('display.float_format', lambda v: f'{v:,.2f}')
pd.set_option('display.width', 160)
print('Project root:', ROOT.name, '| pandas', pd.__version__, '| duckdb', duckdb.__version__)"""),
    md("## 1. Source profile (Bronze, before any exclusion)"),
    code("""raw, meta = ingest.read_workbook(config.RETAIL_ZIP)
typed = ingest.type_raw(raw)
prof = quality.profile_raw(raw, typed)
keys = ['rows','sheet_rows','date_min','date_max','country_labels','distinct_invoices','distinct_stock_codes',
        'missing_customer_id_lines','missing_description_lines','negative_price_lines','zero_price_lines',
        'negative_quantity_lines','credit_note_lines_C_prefix','credit_note_lines_with_positive_quantity',
        'negative_quantity_without_C_prefix','negative_quantity_without_C_prefix_zero_price',
        'exact_repeat_rows_after_first_all_sheets','exact_repeat_rows_after_first_within_sheet',
        'lines_abs_quantity_ge_10000','prices_not_multiple_of_0_001','stock_codes_with_multiple_descriptions']
pd.Series({k: prof[k] for k in keys}, name='value').to_frame()"""),
    code("""lt = pd.Series(prof['line_type_lines'], name='lines').to_frame()
lt['share_of_lines_%'] = 100 * lt['lines'] / lt['lines'].sum()
lt"""),
    md("""**Why a valid credit has a negative quantity.** A credit note (invoice prefix `C`) reverses goods or charges: the unit price stays positive and the quantity is negative, so the line value is negative and reduces net booked value. In this source 19,493 of 19,494 `C` lines have negative quantity. The 3,457 negative-quantity lines without a `C` prefix all have a zero price (stock write-offs), so they change no monetary KPI. Negative *prices* are different: they occur only on five "Adjust bad debt" entries."""),
    md("## 2. Cross-sheet overlap (1–9 Dec 2010)"),
    code("""excluded, ev = overlap.detect_overlap(raw)
p = ev['pairs'][0]
pd.Series({k: p[k] for k in ['window_start','window_end','retained_sheet','excluded_sheet','rows_in_window','source_row_range',
          'typed_pairs','matches_only_after_normalisation','keys_only_in_excluded_sheet','keys_only_in_retained_sheet',
          'keys_with_unequal_multiplicity','within_sheet_repeat_occurrences','multiplicity_distribution','unmatched_rows',
          'positional_identical_rows','invoices','net_gbp_in_window','country_totals_equal']}, name='evidence').to_frame()"""),
    md("""Every one of the 22,523 rows in the overlap window has an identical counterpart in the other sheet when all eight original fields are compared with their original cell types and nulls treated as equal. Multiplicities agree for every distinct line (321 legitimate repeats occur in both sheets), all 1,088 invoices have identical line multisets, and no match depends on normalisation. Row order differs inside identical timestamps, which is why only 18,972 rows match positionally. The excluded copies are therefore exact duplicates of retained lines, not changed or partial records."""),
    code("""sc = pd.read_csv(ROOT / 'reports/pipeline/scenario_comparison.csv')
sc[['scenario','lines','gross_eur','credit_eur','net_eur','positive_invoices','credit_share','note']]"""),
    md("## 3. Validation rules and quarantine"),
    code("""remaining = typed.loc[~typed['line_id'].isin(set(excluded['line_id']))]
accepted, rejected, counts = quality.apply_rules(remaining)
display(pd.Series(counts, name='failures (one line can fail several rules)').to_frame())
rejected[['line_id','invoice','stock_code','description','quantity_raw','unit_price_gbp','country','rejection_reasons']]"""),
    md("""The six quarantined lines are all "Adjust bad debt" write-offs (invoice prefix A, stock code B). Five carry a negative price, and one carries a positive price of £11,062.06 that the original rule let into gross value. They are accounting adjustments rather than invoice bookings, so all six are kept in quarantine with their reasons and coordinates."""),
    md("## 4. FX integration (ECB GBP per EUR)"),
    code("""rates, fx_rej, fx_prof = fx.validate_rates(ingest.read_ecb(config.ECB_CSV))
joined = fx.asof_join(accepted, rates)
match = fx.fx_match_profile(joined)
display(pd.Series({k: fx_prof[k] for k in ['series_key','metadata','observations','valid','rejected','rate_min','rate_max',
                   'max_gap_days_between_valid_observations']}, name='ECB').to_frame())
display(fx_rej[['time_period_raw','obs_status','rejection_reason']])
pd.Series(match, name='as-of match').to_frame()"""),
    md("""ECB quotes pounds per one euro, so EUR = GBP ÷ rate. Every retained line matched a rate dated on or before its invoice date, with a maximum lag of two days (weekends) and no future observation. The six rejected ECB observations are TARGET holidays without a value. Caveat: about 419,000 same-day matches are for invoices timed before the 14:15 CET (13:15 UK) publication, so this is a retrospective reporting convention, not the rate the business could have known at the time."""),
    md("## 5. Integration checks on Gold"),
    code("""con = duckdb.connect()
for f in (ROOT / 'data/gold').glob('*.parquet'):
    con.execute(f"CREATE VIEW {f.stem} AS SELECT * FROM read_parquet('{f.as_posix()}')")
checks = {
  'fact rows': con.execute('SELECT count(*) FROM fact_invoice_line').fetchone()[0],
  'duplicate line_id': con.execute('SELECT count(*)-count(DISTINCT line_id) FROM fact_invoice_line').fetchone()[0],
  'rows after joining all 4 dimensions': con.execute('''SELECT count(*) FROM fact_invoice_line JOIN dim_date USING(date_key)
      JOIN dim_country USING(country_key) JOIN dim_product USING(product_key) JOIN dim_customer USING(customer_key)''').fetchone()[0],
}
for dim, key in [('dim_date','date_key'),('dim_country','country_key'),('dim_product','product_key'),('dim_customer','customer_key')]:
    checks[f'{dim}: duplicate keys'] = con.execute(f'SELECT count(*)-count(DISTINCT {key}) FROM {dim}').fetchone()[0]
    checks[f'{dim}: orphan fact rows'] = con.execute(f'SELECT count(*) FROM fact_invoice_line ANTI JOIN {dim} USING({key})').fetchone()[0]
checks['invoices spanning two market-months'] = con.execute('''SELECT count(*) FROM (SELECT invoice FROM fact_invoice_line
      JOIN dim_date USING(date_key) WHERE line_value_eur>0 GROUP BY invoice HAVING count(DISTINCT (month,country_key))>1)''').fetchone()[0]
chk = json.loads((ROOT / 'reports/checks/independent_check.json').read_text())
checks['independent SQL check passed'] = chk['passed']
checks['max market-month net difference vs independent SQL (EUR)'] = chk['gold_comparison']['max_abs_net_diff_eur']
pd.Series(checks, name='result').to_frame()"""),
    md("## 6. Gold table 1: market-month mart (net booked value by market and month)"),
    code("""mm = con.execute('SELECT * FROM mart_market_month').df()
by_c = mm.groupby('country')[['gross_eur','credit_eur','net_eur','positive_invoices']].sum().sort_values('net_eur', ascending=False)
by_c['share_of_net_%'] = 100 * by_c['net_eur'] / by_c['net_eur'].sum()
by_c['credit_share_%'] = 100 * by_c['credit_eur'] / by_c['gross_eur']
display(by_c.head(10))
mon = mm.groupby(['month','month_is_complete'])[['net_eur','net_gbp','credit_eur']].sum().reset_index()
fig, ax = plt.subplots(figsize=(11, 3.6))
ax.bar(mon['month'], mon['net_eur'] / 1e6, color=['#257de0' if c else '#9dc8f7' for c in mon['month_is_complete']])
ax.set_ylabel('Net booked value, EUR m'); ax.set_ylim(0, None)
ax.set_title('Monthly net booked value (light bar = Dec 2011, 9 days only)')
ax.tick_params(axis='x', rotation=90); ax.spines[['top','right']].set_visible(False)
plt.tight_layout(); plt.show()
n10, n11 = mon.set_index('month').loc[['2010-11','2011-11']].itertuples()
print(f"Nov 2011 vs Nov 2010: EUR {n11.net_eur/n10.net_eur-1:+.1%}, underlying GBP {n11.net_gbp/n10.net_gbp-1:+.1%}")"""),
    md("""**Interpretation.** The United Kingdom provides about 85% of net booked value, so overall performance is essentially UK performance. Ireland (EIRE) and the Netherlands are the next largest markets at roughly €0.70M and €0.64M over the period, with Germany and France behind them, so they are where an international review would start. Value peaks in September–November in both years, and November is the largest complete month each year (€1.66M in 2010, €1.70M in 2011); with only two years this is a pattern to plan around, not a proven seasonal law. The year-on-year November change is similar in EUR (+2.4%) and GBP (+2.7%), so that comparison is not driven by the exchange rate. December 2011 contains nine days and must not be compared with full months."""),
    md("## 7. Gold table 2: credit drivers (credits by market and line type)"),
    code("""cd = con.execute('SELECT * FROM mart_credit_drivers').df()
by_type = cd.groupby('line_type')[['credit_eur','credit_lines']].sum().sort_values('credit_eur', ascending=False)
by_type['share_of_credits_%'] = 100 * by_type['credit_eur'] / by_type['credit_eur'].sum()
display(by_type)
top = pd.read_csv(ROOT / 'reports/pipeline/top_credit_lines.csv')
display(top[['invoice','invoice_date','country','stock_code','description','quantity','line_value_eur']].head(7))
cs = by_c[by_c['gross_eur'] >= 10000].sort_values('credit_share_%', ascending=False)[['gross_eur','credit_eur','credit_share_%']].head(8)
cs"""),
    md("""**Interpretation.** Only about half of the €1.70M credit value is merchandise credit; the rest is manual adjustments (≈29%) and marketplace or bank fees such as AMAZONFEE and BANK CHARGES (≈20%), so a credit-reduction effort aimed at product returns would address at most half of the exposure. Two bulk-quantity lines that were credited back within minutes of being booked (80,995 and 74,215 units) account for about €290k, or 17% of all credits, and they alone explain the 32% credit share of the partial December 2011. Spain's high share (15.9%) rests on a small gross base (€125k) and falls to 11.4% for January–November 2011, so it should be checked invoice by invoice rather than treated as a trend. The manager's first investigation list is therefore: UK manual credits (€366k), UK fee lines (€333k), the two bulk reversals, and then markets with high shares on a gross base above €10k."""),
    md("""## 8. Limitations
* Booked invoice value is not profit, cash or verified returns; credits include fees and manual adjustments.
* Two years of history, one retailer, a frozen extract; no causal claims and no current-market conclusions.
* About 23% of source lines have no customer ID (kept as unknown key 0), so customer-level analysis is not attempted.
* ECB daily reference rates are a reporting convention, not the transaction rate."""),
]

nb = nbf.v4.new_notebook(cells=cells, metadata={"kernelspec": {"name": "python3", "display_name": "Python 3", "language": "python"}})


def main() -> None:
    NB.parent.mkdir(parents=True, exist_ok=True)
    client = NotebookClient(nb, timeout=600, kernel_name="python3", resources={"metadata": {"path": str(NB.parent)}})
    client.execute()
    nbf.write(nb, NB)
    errors = [o for c in nb.cells if c.cell_type == "code" for o in c.get("outputs", []) if o.get("output_type") == "error"]
    print(f"Executed {sum(c.cell_type == 'code' for c in nb.cells)} code cells from a fresh kernel; errors: {len(errors)} -> {NB.relative_to(ROOT)}")
    if errors:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
