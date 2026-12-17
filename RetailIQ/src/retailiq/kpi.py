"""The single authoritative KPI definitions.

Every Gold mart, the independent check, the dashboard and the Power BI measures
implement these formulas. Values are EUR = GBP line value / ECB GBP-per-EUR rate.

* gross_eur          sum of positive line values
* credit_eur         magnitude (absolute value) of the sum of negative line values
* net_eur            gross_eur - credit_eur  (equals the plain sum of line values)
* positive_invoices  distinct invoices with at least one positive line in the filter context
* credit_share       credit_eur / gross_eur; blank (None) when gross_eur is zero

Rounding: values are stored unrounded (float64 EUR; exact integer milli-GBP).
Display rounds to whole euros or 0.01 percentage points. Declared tolerance when
comparing two computation paths: |difference| <= EUR 0.01 per group and in total.
"""
from __future__ import annotations

import pandas as pd

TOLERANCE_EUR = 0.01

SQL = {
    "gross_eur": "SUM(CASE WHEN line_value_eur > 0 THEN line_value_eur ELSE 0 END)",
    "credit_eur": "-SUM(CASE WHEN line_value_eur < 0 THEN line_value_eur ELSE 0 END)",
    "net_eur": "SUM(line_value_eur)",
    "positive_invoices": "COUNT(DISTINCT CASE WHEN line_value_eur > 0 THEN invoice END)",
    "gross_gbp": "SUM(CASE WHEN line_value_gbp > 0 THEN line_value_gbp ELSE 0 END)",
    "credit_gbp": "-SUM(CASE WHEN line_value_gbp < 0 THEN line_value_gbp ELSE 0 END)",
    "net_gbp": "SUM(line_value_gbp)",
}


def credit_share(credit: float, gross: float) -> float | None:
    return None if gross == 0 else credit / gross


def compute(lines: pd.DataFrame, value_col: str = "line_value_eur") -> dict:
    """Reference implementation on line-level data (used in tests and notebook)."""
    v = lines[value_col]
    gross = float(v[v > 0].sum())
    credit = float(-v[v < 0].sum())
    return {
        "gross_eur": gross,
        "credit_eur": credit,
        "net_eur": gross - credit,
        "positive_invoices": int(lines.loc[v > 0, "invoice"].nunique()),
        "credit_share": credit_share(credit, gross),
    }
