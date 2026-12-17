"""Write PowerBI/expected_test_values.csv and an aggregate mart extract from the independent check."""
from __future__ import annotations

import json
import shutil
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
PBI = ROOT.parent / "PowerBI"


def main() -> None:
    chk = json.loads((ROOT / "reports/checks/independent_check.json").read_text(encoding="utf-8"))
    rows = []
    for name, c in chk["contexts"].items():
        rows.append({"context": name, "market_slicer": c["country"] or "All", "month_from": c["start"] or "2009-12",
                     "month_to": c["end"] or "2011-12", "lines": c["lines"], "gross_eur": round(c["gross_eur"], 2),
                     "credit_eur": round(c["credit_eur"], 2), "net_eur": round(c["net_eur"], 2),
                     "positive_invoices": c["positive_invoices"],
                     "credit_share_pct": None if c["credit_share"] is None else round(100 * c["credit_share"], 2)})
    cm = chk["complete_months_only"]
    rows.append({"context": "complete_months_only", "market_slicer": "All", "month_from": "2009-12", "month_to": "2011-11",
                 "lines": cm["lines"], "gross_eur": round(cm["gross_eur"], 2), "credit_eur": round(cm["credit_eur"], 2),
                 "net_eur": round(cm["net_eur"], 2), "positive_invoices": cm["positive_invoices"],
                 "credit_share_pct": round(100 * cm["credit_share"], 2)})
    PBI.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows).to_csv(PBI / "expected_test_values.csv", index=False)
    (PBI / "data").mkdir(exist_ok=True)
    shutil.copy2(ROOT / "reports/pipeline/mart_market_month.csv", PBI / "data/mart_market_month.csv")
    shutil.copy2(ROOT / "reports/pipeline/mart_credit_drivers.csv", PBI / "data/mart_credit_drivers.csv")
    print(f"Power BI test sheet: {len(rows)} contexts -> {PBI / 'expected_test_values.csv'}")


if __name__ == "__main__":
    main()
