"""Cross-sheet overlap detection.

The workbook's two sheets cover overlapping dates. This module pairs rows that
are identical on all eight original fields, comparing the original cell types
null-safely, and keeps repeated occurrences apart by numbering them within each
sheet (occurrence 1, 2, ... ordered by source row). Only paired occurrences in
the non-precedence sheet are excluded; repeated lines inside one sheet, changed
lines and unmatched lines are retained.
"""
from __future__ import annotations

import hashlib
import logging
import math

import pandas as pd

from . import config

log = logging.getLogger("retailiq.overlap")


def typed_token(v) -> str:
    """Null-safe, type-preserving token for one original cell."""
    if v is None or (isinstance(v, float) and math.isnan(v)):
        return "NULL"
    return f"{type(v).__name__}:{v!r}"


def normalised_token(v) -> str:
    """Looser token used only to report matches that rely on normalisation."""
    if v is None or (isinstance(v, float) and math.isnan(v)):
        return "NULL"
    if isinstance(v, str):
        v = v.strip()
        return v if v else "NULL"
    if isinstance(v, float) and v.is_integer():
        return str(int(v))
    return str(v)


def _row_key(df: pd.DataFrame, token) -> pd.Series:
    cols = [df[c].map(token) for c in config.SOURCE_FIELDS]
    joined = cols[0]
    for c in cols[1:]:
        joined = joined + "\x1f" + c
    return joined


def _pair(a: pd.DataFrame, b: pd.DataFrame, key: str) -> pd.DataFrame:
    a = a.sort_values("source_row").copy()
    b = b.sort_values("source_row").copy()
    a["occ"] = a.groupby(key).cumcount() + 1
    b["occ"] = b.groupby(key).cumcount() + 1
    return a.merge(b, on=[key, "occ"], suffixes=("_a", "_b"))


def detect_overlap(raw: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Return excluded copies (with linkage) and an evidence dictionary."""
    sheets = list(raw["source_sheet"].unique())
    ranges = raw.groupby("source_sheet")["InvoiceDate"].agg(["min", "max"])
    evidence: dict = {"sheet_ranges": {s: [str(ranges.loc[s, "min"]), str(ranges.loc[s, "max"])] for s in sheets},
                      "pairs": []}
    excluded_frames = []
    ordered = sorted(sheets, key=lambda s: ranges.loc[s, "min"])
    for s1, s2 in zip(ordered, ordered[1:]):
        lo = max(ranges.loc[s1, "min"], ranges.loc[s2, "min"])
        hi = min(ranges.loc[s1, "max"], ranges.loc[s2, "max"])
        if lo > hi:
            continue
        prec = config.SHEET_PRECEDENCE
        if s1 in prec and s2 in prec:
            keep = s1 if prec.index(s1) < prec.index(s2) else s2
        else:
            keep = s2  # default: the later-starting sheet owns the shared dates
        drop = s1 if keep == s2 else s2
        in_win = raw["InvoiceDate"].between(lo, hi)
        a = raw.loc[in_win & raw["source_sheet"].eq(drop)].copy()
        b = raw.loc[in_win & raw["source_sheet"].eq(keep)].copy()
        a["k"] = _row_key(a, typed_token)
        b["k"] = _row_key(b, typed_token)
        a["kn"] = _row_key(a, normalised_token)
        b["kn"] = _row_key(b, normalised_token)

        pairs = _pair(a[["source_row", "k"]], b[["source_row", "k"]], "k")
        pairs_norm = _pair(a[["source_row", "kn"]], b[["source_row", "kn"]], "kn")
        ca, cb = a["k"].value_counts(), b["k"].value_counts()
        allk = ca.index.union(cb.index)
        n1, n2 = ca.reindex(allk, fill_value=0), cb.reindex(allk, fill_value=0)

        a_inv = a["Invoice"].map(normalised_token)
        b_inv = b["Invoice"].map(normalised_token)
        ms_a = a.assign(inv=a_inv).groupby("inv")["k"].apply(lambda s: tuple(sorted(s)))
        ms_b = b.assign(inv=b_inv).groupby("inv")["k"].apply(lambda s: tuple(sorted(s)))
        common_inv = ms_a.index.intersection(ms_b.index)
        identical_inv = int((ms_a.loc[common_inv] == ms_b.loc[common_inv]).sum())

        def money(df):
            return (pd.to_numeric(df["Quantity"]) * pd.to_numeric(df["Price"]))

        ct_a = money(a).groupby(a["Country"]).sum()
        ct_b = money(b).groupby(b["Country"]).sum()
        ct = pd.concat([ct_a.rename("a"), ct_b.rename("b")], axis=1).fillna(0)

        unmatched_a = a.loc[~a["source_row"].isin(pairs["source_row_a"])]
        unmatched_b = b.loc[~b["source_row"].isin(pairs["source_row_b"])]
        ev = {
            "window_start": str(lo), "window_end": str(hi),
            "retained_sheet": keep, "excluded_sheet": drop,
            "rows_in_window": {drop: int(len(a)), keep: int(len(b))},
            "source_row_range": {drop: [int(a.source_row.min()), int(a.source_row.max())],
                                 keep: [int(b.source_row.min()), int(b.source_row.max())]},
            "typed_pairs": int(len(pairs)),
            "normalised_pairs": int(len(pairs_norm)),
            "matches_only_after_normalisation": int(len(pairs_norm) - len(pairs)),
            "distinct_line_keys": int(len(allk)),
            "keys_only_in_excluded_sheet": int((n2 == 0).sum()),
            "keys_only_in_retained_sheet": int((n1 == 0).sum()),
            "keys_with_unequal_multiplicity": int(((n1 != n2) & (n1 > 0) & (n2 > 0)).sum()),
            "within_sheet_repeat_occurrences": {drop: int(a["k"].duplicated().sum()), keep: int(b["k"].duplicated().sum())},
            "multiplicity_distribution": {str(k): int(v) for k, v in cb.value_counts().sort_index().items()},
            "unmatched_rows": {drop: int(len(unmatched_a)), keep: int(len(unmatched_b))},
            "positional_identical_rows": int((a["k"].to_numpy() == b["k"].to_numpy()).sum()) if len(a) == len(b) else None,
            "invoices": {drop: int(ms_a.size), keep: int(ms_b.size), "common": int(len(common_inv)),
                         "identical_line_multisets": identical_inv},
            "net_gbp_in_window": {drop: round(float(money(a).sum()), 2), keep: round(float(money(b).sum()), 2)},
            "country_totals_equal": bool(((ct["a"] - ct["b"]).abs() < 0.005).all()),
            "countries_in_window": int(len(ct)),
        }
        evidence["pairs"].append(ev)
        log.info("Overlap %s vs %s: %s typed pairs in window %s..%s; unmatched %s/%s",
                 drop, keep, len(pairs), lo, hi, len(unmatched_a), len(unmatched_b))

        ex = pairs.rename(columns={"source_row_a": "source_row", "source_row_b": "counterpart_source_row"})
        ex["source_sheet"] = drop
        ex["counterpart_sheet"] = keep
        ex["line_id"] = drop + "|" + ex["source_row"].astype(str)
        ex["counterpart_line_id"] = keep + "|" + ex["counterpart_source_row"].astype(str)
        ex["match_key_sha1"] = ex["k"].map(lambda s: hashlib.sha1(s.encode()).hexdigest())
        ex["exclusion_reason"] = "cross_sheet_overlap_copy"
        excluded_frames.append(ex[["line_id", "source_sheet", "source_row", "counterpart_line_id",
                                   "counterpart_sheet", "counterpart_source_row", "occ",
                                   "match_key_sha1", "exclusion_reason"]].rename(columns={"occ": "occurrence"}))
    excluded = pd.concat(excluded_frames, ignore_index=True) if excluded_frames else pd.DataFrame(
        columns=["line_id", "source_sheet", "source_row", "counterpart_line_id", "counterpart_sheet",
                 "counterpart_source_row", "occurrence", "match_key_sha1", "exclusion_reason"])
    return excluded, evidence
