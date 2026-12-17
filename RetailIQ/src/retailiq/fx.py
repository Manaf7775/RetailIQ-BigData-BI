"""ECB rate validation and the backward as-of join.

ECB quotes GBP per 1 EUR, so EUR = GBP / rate. Each invoice uses the latest valid
daily observation dated on or before the invoice calendar date, at most
FX_TOLERANCE_DAYS earlier. Future observations are never used.
"""
from __future__ import annotations

import logging

import pandas as pd

from . import config

log = logging.getLogger("retailiq.fx")


class FxError(ValueError):
    pass


def validate_rates(ecb: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    """Return valid rates, rejected observations and a profile."""
    keys = set(ecb["KEY"].dropna().unique())
    if keys != {config.ECB_SERIES_KEY}:
        raise FxError(f"Unexpected ECB series {keys}; expected {config.ECB_SERIES_KEY}")
    meta = {c: sorted(ecb[c].dropna().unique().tolist()) for c in ["CURRENCY", "CURRENCY_DENOM", "UNIT", "UNIT_MULT", "FREQ"]}
    if meta["CURRENCY"] != [config.ECB_CURRENCY] or meta["CURRENCY_DENOM"] != [config.ECB_CURRENCY_DENOM]:
        raise FxError(f"Currency direction is not GBP per EUR: {meta}")
    if meta["UNIT"] != ["GBP"] or meta["UNIT_MULT"] != ["0"] or meta["FREQ"] != ["D"]:
        raise FxError(f"Unexpected unit or frequency: {meta}")

    df = pd.DataFrame({
        "fx_date": pd.to_datetime(ecb["TIME_PERIOD"], errors="coerce", format="%Y-%m-%d"),
        "gbp_per_eur": pd.to_numeric(ecb["OBS_VALUE"], errors="coerce"),
        "obs_status": ecb.get("OBS_STATUS", pd.Series(index=ecb.index, dtype=str)),
        "time_period_raw": ecb["TIME_PERIOD"],
        "obs_value_raw": ecb["OBS_VALUE"],
    })
    reason = pd.Series("", index=df.index, dtype="object")
    reason[df["fx_date"].isna()] += "invalid_date;"
    reason[df["gbp_per_eur"].isna()] += "missing_value;"
    reason[df["gbp_per_eur"].le(0).fillna(False)] += "non_positive_rate;"
    dated = df["fx_date"].notna()
    dup = df.loc[dated].duplicated("fx_date", keep=False)
    reason[dup[dup].index] += "duplicate_date;"
    bad = reason.ne("")
    rejected = df.loc[bad].assign(rejection_reason=reason[bad].str.rstrip(";"))
    valid = df.loc[~bad, ["fx_date", "gbp_per_eur"]].sort_values("fx_date").reset_index(drop=True)
    if not valid["fx_date"].is_unique:
        raise FxError("Valid ECB dates are not unique")
    gaps = valid["fx_date"].diff().dt.days
    profile = {
        "series_key": config.ECB_SERIES_KEY,
        "metadata": meta,
        "observations": int(len(df)),
        "valid": int(len(valid)),
        "rejected": int(len(rejected)),
        "rejected_detail": [{"date": str(r.time_period_raw), "status": str(r.obs_status), "reason": r.rejection_reason}
                            for r in rejected.itertuples()],
        "first_valid": str(valid["fx_date"].min().date()),
        "last_valid": str(valid["fx_date"].max().date()),
        "rate_min": float(valid["gbp_per_eur"].min()),
        "rate_max": float(valid["gbp_per_eur"].max()),
        "max_gap_days_between_valid_observations": None if gaps.dropna().empty else int(gaps.max()),
        "weekend_observations": int((valid["fx_date"].dt.weekday >= 5).sum()),
    }
    return valid, rejected, profile


def asof_join(lines: pd.DataFrame, rates: pd.DataFrame, tolerance_days: int = config.FX_TOLERANCE_DAYS) -> pd.DataFrame:
    """Attach fx_date, gbp_per_eur and fx_lag_days. Unmatched lines get NaN rates.

    Row order and row count are preserved.
    """
    if not rates["fx_date"].is_unique:
        raise FxError("Rates must have unique dates")
    left = lines.copy()
    left["_order"] = range(len(left))
    left["invoice_date"] = left["invoice_ts"].dt.normalize()
    right = rates[["fx_date", "gbp_per_eur"]].sort_values("fx_date")
    joined = pd.merge_asof(
        left.sort_values("invoice_date"), right,
        left_on="invoice_date", right_on="fx_date",
        direction="backward", tolerance=pd.Timedelta(days=tolerance_days),
    ).sort_values("_order").drop(columns="_order")
    joined.index = lines.index
    joined["fx_lag_days"] = (joined["invoice_date"] - joined["fx_date"]).dt.days.astype("Int64")
    if len(joined) != len(lines):
        raise FxError("As-of join changed the row count")
    return joined


def fx_match_profile(joined: pd.DataFrame) -> dict:
    matched = joined["gbp_per_eur"].notna()
    lag = joined.loc[matched, "fx_lag_days"].astype(int)
    same_day = joined.loc[matched & joined["fx_lag_days"].eq(0)]
    pub_h, pub_m = map(int, config.ECB_PUBLICATION_UK_TIME.split(":"))
    minutes = same_day["invoice_ts"].dt.hour * 60 + same_day["invoice_ts"].dt.minute
    return {
        "lines": int(len(joined)),
        "matched": int(matched.sum()),
        "unmatched": int((~matched).sum()),
        "same_day": int(lag.eq(0).sum()),
        "earlier_observation": int(lag.gt(0).sum()),
        "lag_distribution_days": {str(k): int(v) for k, v in lag.value_counts().sort_index().items()},
        "max_lag_days": int(lag.max()) if len(lag) else None,
        "same_day_before_publication_time": int((minutes < pub_h * 60 + pub_m).sum()),
        "assumption": "Workbook timestamps are treated as UK local time; ECB publishes about 14:15 CET (13:15 UK).",
    }
