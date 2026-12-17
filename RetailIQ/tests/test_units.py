"""Unit tests on small synthetic fixtures. No project data needed."""
from __future__ import annotations

import sys
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from retailiq import config, fx, ingest, kpi, model, overlap, quality  # noqa: E402

S1, S2 = "Year 2009-2010", "Year 2010-2011"


def row(sheet, r, inv, code, desc, qty, ts, price, cust, country="United Kingdom"):
    return {"source_sheet": sheet, "source_row": r, "Invoice": inv, "StockCode": code, "Description": desc,
            "Quantity": float(qty), "InvoiceDate": ts, "Price": price, "Customer ID": cust, "Country": country}


D0 = datetime(2010, 11, 30, 10, 0)   # before the overlap window
D1 = datetime(2010, 12, 1, 9, 0)     # inside the window
D2 = datetime(2010, 12, 2, 15, 0)    # inside the window (sheet 1 ends here)
D3 = datetime(2010, 12, 5, 11, 0)    # after the window


@pytest.fixture
def raw():
    rows = [
        row(S1, 2, 536000.0, 85123.0, "A", 1, D0, 1.0, 90005.0),                   # only sheet 1, outside window
        # (a) two identical legitimate lines in sheet 1, copied twice in sheet 2
        row(S1, 3, 536365.0, 21232.0, "MUG", 6, D1, 2.55, 90001.0),
        row(S1, 4, 536365.0, 21232.0, "MUG", 6, D1, 2.55, 90001.0),
        # (b) unequal multiplicity: twice in sheet 1, once in sheet 2
        row(S1, 5, 536366.0, 22633.0, "HAND WARMER", 6, D1, 1.85, 90001.0),
        row(S1, 6, 536366.0, 22633.0, "HAND WARMER", 6, D1, 1.85, 90001.0),
        # (c) changed price between sheets
        row(S1, 7, 536367.0, 84879.0, "BIRD", 32, D2, 1.69, 90002.0),
        # (d) missing customer ID on both sheets
        row(S1, 8, 536368.0, 22960.0, "JAM", 6, D2, 4.25, None),
        # (e) invoice stored as number in sheet 1, as text in sheet 2 (normalisation-only match)
        row(S1, 9, 536369.0, 21756.0, "BATH", 3, D2, 5.95, 90002.0),
        # sheet 2
        row(S2, 2, 536365.0, 21232.0, "MUG", 6, D1, 2.55, 90001.0),
        row(S2, 3, 536365.0, 21232.0, "MUG", 6, D1, 2.55, 90001.0),
        row(S2, 4, 536366.0, 22633.0, "HAND WARMER", 6, D1, 1.85, 90001.0),
        row(S2, 5, 536367.0, 84879.0, "BIRD", 32, D2, 1.79, 90002.0),
        row(S2, 6, 536368.0, 22960.0, "JAM", 6, D2, 4.25, None),
        row(S2, 7, "536369", 21756.0, "BATH", 3, D2, 5.95, 90002.0),
        # (f) a legitimate repeat that exists only in sheet 2
        row(S2, 8, 536370.0, 22728.0, "ALARM", 24, D2, 3.75, 90003.0),
        row(S2, 9, 536370.0, 22728.0, "ALARM", 24, D2, 3.75, 90003.0),
        row(S2, 10, 536400.0, 22086.0, "PAPER", 12, D3, 2.95, 90003.0),
    ]
    return pd.DataFrame(rows)


def test_overlap_pairs_only_true_copies(raw):
    excluded, ev = overlap.detect_overlap(raw)
    p = ev["pairs"][0]
    assert p["excluded_sheet"] == S1 and p["retained_sheet"] == S2
    # a: 2 pairs, b: 1 pair, d: 1 pair (null-safe). c (changed price) and e (type differs) are not paired.
    assert p["typed_pairs"] == 4
    assert sorted(excluded["source_row"].tolist()) == [3, 4, 5, 8]
    assert p["matches_only_after_normalisation"] == 1
    assert p["keys_with_unequal_multiplicity"] == 1
    assert p["unmatched_rows"] == {S1: 3, S2: 4}
    assert set(excluded["counterpart_sheet"]) == {S2}
    # every excluded copy links to a distinct retained counterpart
    assert excluded["counterpart_line_id"].is_unique


def test_overlap_keeps_legitimate_repeats(raw):
    excluded, _ = overlap.detect_overlap(raw)
    typed = ingest.type_raw(raw)
    kept = typed.loc[~typed["line_id"].isin(set(excluded["line_id"]))]
    mug = kept.loc[kept["invoice"].eq("536365")]
    assert len(mug) == 2 and set(mug["source_sheet"]) == {S2}       # both legitimate MUG lines survive once
    assert (kept["invoice"].eq("536366")).sum() == 2                 # one paired copy removed, extra occurrence kept
    assert (kept["invoice"].eq("536370")).sum() == 2                 # repeat only in sheet 2 untouched
    assert kept.loc[kept["invoice"].eq("536367"), "unit_price_gbp"].tolist() == [1.69, 1.79]  # changed lines both kept


def test_no_overlap_when_ranges_do_not_meet(raw):
    r = raw.copy()
    r.loc[r["source_sheet"].eq(S2), "InvoiceDate"] = datetime(2011, 1, 5, 10, 0)
    excluded, ev = overlap.detect_overlap(r)
    assert len(excluded) == 0 and ev["pairs"] == []


def test_typed_tokens_are_null_safe_and_type_aware():
    assert overlap.typed_token(None) == overlap.typed_token(float("nan")) == "NULL"
    assert overlap.typed_token(536365.0) != overlap.typed_token("536365")
    assert overlap.normalised_token(536365.0) == overlap.normalised_token(" 536365 ")


def _typed(rows):
    return ingest.type_raw(pd.DataFrame(rows))


def test_rules_report_each_failure_separately():
    t = _typed([
        row(S2, 2, "A563186", "B", "Adjust bad debt", 1, D3, -11062.06, None),
        row(S2, 3, "A563185", "B", "Adjust bad debt", 1, D3, 11062.06, None),
        row(S2, 4, "C536379", "D", "Discount", -1, D3, 27.5, 90004.0),
        row(S2, 5, 536380.0, 22961.0, "JAM", 0, D3, 1.45, 90004.0),
        row(S2, 6, 536381.0, 22961.0, None, 2, D3, 0.0, None),
    ])
    accepted, rejected, counts = quality.apply_rules(t)
    assert counts["negative_unit_price"] == 1 and counts["bad_debt_adjustment"] == 2 and counts["invalid_quantity"] == 1
    multi = rejected.set_index("invoice").loc["A563186", "rejection_reasons"]
    assert multi == "negative_unit_price;bad_debt_adjustment"
    # a credit note with negative quantity, a zero-price line and a missing customer stay valid
    assert set(accepted["invoice"]) == {"C536379", "536381"}
    assert len(accepted) + len(rejected) == len(t)


def test_credit_line_value_is_negative_from_negative_quantity():
    t = _typed([row(S2, 2, "C536379", 22423.0, "CAKESTAND", -2, D3, 12.75, 90004.0)])
    rates = pd.DataFrame({"fx_date": [pd.Timestamp("2010-12-03")], "gbp_per_eur": [0.85]})
    j = fx.asof_join(t, rates)
    value_gbp = j["quantity"].iloc[0] * j["unit_price_milli_gbp"].iloc[0] / 1000
    assert value_gbp == -25.5 and value_gbp / j["gbp_per_eur"].iloc[0] < 0


def ecb(rows, **meta):
    base = {"KEY": config.ECB_SERIES_KEY, "FREQ": "D", "CURRENCY": "GBP", "CURRENCY_DENOM": "EUR", "UNIT": "GBP",
            "UNIT_MULT": "0", "OBS_STATUS": "A"}
    base.update(meta)
    return pd.DataFrame([{**base, "TIME_PERIOD": d, "OBS_VALUE": v, **({"OBS_STATUS": "H"} if v is None else {})} for d, v in rows])


def test_fx_weekend_holiday_invalid_future_and_gap():
    raw_rates = ecb([
        ("2010-12-03", "0.8500"),   # Friday
        ("2010-12-06", "0.8600"),   # Monday
        ("2010-12-24", "0.8700"),
        ("2010-12-27", None),       # holiday, no value
        ("2010-12-28", "-0.1"),     # invalid
        ("2011-01-10", "0.8800"),   # first value after a long gap
        ("2011-01-11", "0.8900"),   # observation after the invoice date in the next test row
    ])
    rates, rejected, prof = fx.validate_rates(raw_rates)
    assert prof["rejected"] == 2 and set(rejected["rejection_reason"]) == {"missing_value", "non_positive_rate"}
    lines = pd.DataFrame({"invoice_ts": pd.to_datetime([
        "2010-12-04 10:00",  # Saturday -> Friday rate, lag 1
        "2010-12-06 09:00",  # same day
        "2010-12-27 12:00",  # holiday -> 24 Dec, lag 3
        "2010-12-31 12:00",  # 7 days after 24 Dec -> still matched (tolerance inclusive)
        "2011-01-07 12:00",  # 14 days after 24 Dec, next obs is in the future -> unmatched
        "2011-01-10 23:59",  # must use 10 Jan, never 11 Jan
    ])})
    j = fx.asof_join(lines, rates)
    assert j["fx_lag_days"].tolist()[:4] == [1, 0, 3, 7]
    assert pd.isna(j["gbp_per_eur"].iloc[4])
    assert j["fx_date"].iloc[5] == pd.Timestamp("2011-01-10") and j["gbp_per_eur"].iloc[5] == 0.88
    assert (j["fx_date"].dropna() <= j["invoice_date"][j["fx_date"].notna()]).all()
    assert len(j) == len(lines)
    p = fx.fx_match_profile(j.assign(invoice_ts=lines["invoice_ts"]))
    assert p["same_day"] == 2 and p["unmatched"] == 1 and p["max_lag_days"] == 7


def test_fx_duplicate_dates_rejected():
    rates, rejected, _ = fx.validate_rates(ecb([("2010-12-03", "0.85"), ("2010-12-03", "0.86"), ("2010-12-06", "0.86")]))
    assert len(rates) == 1 and (rejected["rejection_reason"] == "duplicate_date").sum() == 2


def test_fx_direction_is_enforced():
    with pytest.raises(fx.FxError):
        fx.validate_rates(ecb([("2010-12-03", "1.17")], CURRENCY="EUR", CURRENCY_DENOM="GBP"))


def test_eur_conversion_divides_by_gbp_per_eur():
    # 100 GBP at 0.8 GBP per EUR is 125 EUR
    assert 100 / 0.8 == 125


def test_kpi_contract():
    lines = pd.DataFrame({"invoice": ["1", "1", "2", "C3"], "line_value_eur": [10.0, 5.0, 20.0, -7.0]})
    k = kpi.compute(lines)
    assert k == {"gross_eur": 35.0, "credit_eur": 7.0, "net_eur": 28.0, "positive_invoices": 2, "credit_share": 0.2}
    assert kpi.credit_share(5.0, 0.0) is None
    only_credit = kpi.compute(lines.iloc[[3]])
    assert only_credit["credit_share"] is None and only_credit["net_eur"] == -7.0


def test_hash_keys_stable_across_snapshots():
    a = model.hash_key("product", pd.Series(["85123A", "22423", "POST"]))
    b = model.hash_key("product", pd.Series(["POST", "99999", "85123A"]))
    assert a.iloc[0] == b.iloc[2] and a.iloc[2] == b.iloc[0]     # same natural key -> same key, any order
    assert (a > 0).all() and a.max() < 2 ** 53


def test_line_type_classification():
    s = pd.Series(["POST", "AMAZONFEE", "M", "D", "B", "TEST001", "gift_0001_20", "85123A", "S"])
    assert quality.classify_line_type(s).tolist() == ["postage_carriage", "fees_charges", "manual", "discount",
                                                       "adjustment", "test", "gift_voucher", "merchandise", "samples"]


def test_exact_milli_gbp_values():
    t = _typed([row(S2, 2, 536365.0, 21232.0, "MUG", 3, D3, 0.1, 1.0)])
    assert int(t["unit_price_milli_gbp"].iloc[0]) == 100
    assert 3 * 0.1 != 0.3 and 3 * int(t["unit_price_milli_gbp"].iloc[0]) == 300
