"""Validation rules, profiling and line classification."""
from __future__ import annotations

import numpy as np
import pandas as pd

from . import config

RULE_ORDER = [
    "missing_invoice",
    "missing_stock_code",
    "missing_country",
    "invalid_timestamp",
    "invalid_quantity",
    "missing_unit_price",
    "negative_unit_price",
    "bad_debt_adjustment",
]

RULE_DESCRIPTIONS = {
    "missing_invoice": "Invoice number is empty.",
    "missing_stock_code": "Stock code is empty.",
    "missing_country": "Country label is empty.",
    "invalid_timestamp": "Invoice timestamp cannot be parsed.",
    "invalid_quantity": "Quantity missing, zero or not a whole number.",
    "missing_unit_price": "Unit price missing or not numeric.",
    "negative_unit_price": "Unit price below zero; not a sales or credit line.",
    "bad_debt_adjustment": "Invoice prefix A / stock code B ('Adjust bad debt'): accounting write-off, outside booked-invoice scope.",
    "no_fx_within_7_days": "No valid ECB observation on or up to 7 days before the invoice date.",
}


def rule_masks(lines: pd.DataFrame) -> dict[str, pd.Series]:
    """Each rule is evaluated independently, so one line can fail several rules."""
    q = lines["quantity_raw"]
    return {
        "missing_invoice": lines["invoice"].isna(),
        "missing_stock_code": lines["stock_code"].isna(),
        "missing_country": lines["country"].isna(),
        "invalid_timestamp": lines["invoice_ts"].isna(),
        "invalid_quantity": q.isna() | ~np.isfinite(q.fillna(0)) | q.eq(0) | (q % 1).ne(0),
        "missing_unit_price": lines["unit_price_gbp"].isna(),
        "negative_unit_price": lines["unit_price_gbp"].lt(0).fillna(False),
        "bad_debt_adjustment": lines["invoice_prefix"].eq("A") | lines["stock_code"].eq("B").fillna(False),
    }


def apply_rules(lines: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, dict[str, int]]:
    masks = rule_masks(lines)
    reasons = pd.Series("", index=lines.index, dtype="object")
    for name in RULE_ORDER:
        m = masks[name].fillna(False).astype(bool)
        reasons.loc[m] = reasons.loc[m] + name + ";"
    failed = reasons.ne("")
    rejected = lines.loc[failed].copy()
    rejected["rejection_reasons"] = reasons.loc[failed].str.rstrip(";")
    rejected["primary_reason"] = rejected["rejection_reasons"].str.split(";").str[0]
    counts = {name: int(masks[name].fillna(False).sum()) for name in RULE_ORDER}
    return lines.loc[~failed].copy(), rejected, counts


def classify_line_type(stock_code: pd.Series) -> pd.Series:
    sc = stock_code.astype("string")
    out = pd.Series("merchandise", index=sc.index, dtype="object")
    for label, codes in config.LINE_TYPE_RULES:
        out.loc[sc.isin(codes).fillna(False)] = label
    upper = sc.str.upper()
    for label, prefix in config.LINE_TYPE_PREFIX_RULES:
        out.loc[upper.str.startswith(prefix).fillna(False)] = label
    return out


def profile_raw(raw: pd.DataFrame, typed: pd.DataFrame) -> dict:
    """Source profile on all physical rows, before any exclusion."""
    value = typed["quantity_raw"] * typed["unit_price_gbp"]
    is_c = typed["invoice_prefix"].eq("C")
    sc = typed["stock_code"]
    line_type = classify_line_type(sc)
    key_cols = config.SOURCE_FIELDS
    repeats_all = raw.duplicated(key_cols).sum()
    per_sheet = {s: int(g.duplicated(key_cols).sum()) for s, g in raw.groupby("source_sheet")}
    desc_variants = typed.dropna(subset=["description"]).groupby("stock_code")["description"].nunique()
    inv_ts = typed.groupby(["source_sheet", "invoice"])["invoice_ts"].nunique()
    return {
        "rows": int(len(raw)),
        "sheet_rows": {s: int(n) for s, n in raw.groupby("source_sheet").size().items()},
        "null_cells": {c: int(raw[c].isna().sum()) for c in key_cols},
        "exact_repeat_rows_after_first_all_sheets": int(repeats_all),
        "exact_repeat_rows_after_first_within_sheet": per_sheet,
        "date_min": str(typed["invoice_ts"].min()),
        "date_max": str(typed["invoice_ts"].max()),
        "country_labels": int(typed["country"].nunique()),
        "non_specific_country_lines": int(typed["country"].isin(list(config.NON_SPECIFIC_COUNTRY_LABELS)).sum()),
        "distinct_invoices": int(typed["invoice"].nunique()),
        "distinct_stock_codes": int(sc.nunique()),
        "stock_codes_with_multiple_descriptions": int((desc_variants > 1).sum()),
        "invoices_with_two_timestamps_in_a_sheet": int((inv_ts > 1).sum()),
        "invoices_with_multiple_countries": int((typed.groupby("invoice")["country"].nunique() > 1).sum()),
        "invoices_with_multiple_customers": int((typed.groupby("invoice")["customer_id"].nunique() > 1).sum()),
        "negative_price_lines": int(typed["unit_price_gbp"].lt(0).sum()),
        "zero_price_lines": int(typed["unit_price_gbp"].eq(0).sum()),
        "negative_quantity_lines": int(typed["quantity_raw"].lt(0).sum()),
        "credit_note_lines_C_prefix": int(is_c.sum()),
        "credit_note_lines_with_positive_quantity": int((is_c & typed["quantity_raw"].gt(0)).sum()),
        "negative_quantity_without_C_prefix": int((~is_c & typed["quantity_raw"].lt(0)).sum()),
        "negative_quantity_without_C_prefix_zero_price": int((~is_c & typed["quantity_raw"].lt(0) & typed["unit_price_gbp"].eq(0)).sum()),
        "lines_by_value_sign": {"positive": int((value > 0).sum()), "negative": int((value < 0).sum()), "zero": int((value == 0).sum())},
        "quantity_min": int(typed["quantity_raw"].min()), "quantity_max": int(typed["quantity_raw"].max()),
        "lines_abs_quantity_ge_10000": int(typed["quantity_raw"].abs().ge(10000).sum()),
        "non_integer_quantities": int((typed["quantity_raw"] % 1).ne(0).sum()),
        "prices_not_multiple_of_0_001": int(((typed["unit_price_gbp"] * 1000).round(6) % 1).ne(0).sum()),
        "line_type_lines": {k: int(v) for k, v in line_type.value_counts().items()},
        "missing_customer_id_lines": int(typed["customer_id"].isna().sum()),
        "missing_description_lines": int(typed["description"].isna().sum()),
    }
