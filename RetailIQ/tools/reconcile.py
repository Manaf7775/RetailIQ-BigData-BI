"""Cross-surface reconciliation.

Compares the independent check (truth) with: results.json, the Gold mart, the
dashboard payload, the Power BI expected-values sheet, and the slide deck and
speaker notes when they exist. Also searches the deliverables for superseded
baseline figures. Writes reports/checks/reconciliation.json.
"""
from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
HANDOFF = ROOT.parent
TOL = 0.01

# Figures published before the overlap review. They must not appear in final
# deliverables except where explicitly labelled as the baseline.
SUPERSEDED = ["22,505,553", "22.51M", "22.51 M", "24,280,285", "24.28M", "1,774,732", "1.77M",
              "40,078", "1,067,366", "85.1%", "15.82%", "7.48%"]
# Note: 5,304 is not listed: it is the correct raw count of distinct stock codes (Gold has 5,303 after quarantine).


def money_m(v: float) -> str:
    return f"€{v/1e6:.2f}M"


def published_figures(chk: dict) -> dict:
    """Display strings used on slides and in the written report."""
    t = chk["totals"]
    c = chk["contexts"]
    countries = {r["country"]: r for r in chk["by_country"]}
    uk = countries["United Kingdom"]
    months = {r["month"]: r for r in chk["by_month"]}
    share = lambda k: f"{100*c[k]['credit_share']:.2f}%"
    return {
        "net_eur": money_m(t["net_eur"]),
        "net_eur_full": f"€{t['net_eur']:,.2f}",
        "gross_eur": money_m(t["gross_eur"]),
        "credit_eur": money_m(t["credit_eur"]),
        "credit_share": f"{100*chk['credit_share']:.2f}%",
        "positive_invoices": f"{t['positive_invoices']:,}",
        "accepted_lines": f"{t['lines']:,}",
        "uk_share_of_net": f"{100*uk['net_eur']/t['net_eur']:.1f}%",
        "uk_credit_share": share("united_kingdom_full"),
        "spain_credit_share": share("spain_full"),
        "spain_credit_share_jan_nov_2011": share("spain_jan_nov_2011"),
        "nov_2010_net": money_m(months["2010-11"]["net_eur"]),
        "nov_2011_net": money_m(months["2011-11"]["net_eur"]),
        "dec_2011_partial_net": money_m(months["2011-12"]["net_eur"]),
    }


def dashboard_rows() -> pd.DataFrame | None:
    p = ROOT / "dashboard/RetailIQ_Dashboard.html"
    if not p.exists():
        return None
    html = p.read_text(encoding="utf-8")
    m = re.search(r"const DATA=(\[.*?\]);\nconst META", html, re.S)
    return pd.DataFrame(json.loads(m.group(1)))


def deck_text() -> list[dict] | None:
    p = HANDOFF / "Presentation" / "RetailIQ_Final_Presentation.pptx"
    if not p.exists():
        return None
    try:
        from pptx import Presentation
    except ImportError:
        return "python-pptx not installed (pip install -r requirements.txt)"
    prs = Presentation(p)
    out = []
    for i, s in enumerate(prs.slides, 1):
        parts = []
        for sh in s.shapes:
            if sh.has_text_frame:
                parts.append(sh.text_frame.text)
            if getattr(sh, "has_table", False) and sh.has_table:
                for row in sh.table.rows:
                    parts.extend(cell.text for cell in row.cells)
            if getattr(sh, "has_chart", False) and sh.has_chart:
                for plot in sh.chart.plots:
                    parts.extend(str(c) for c in plot.categories)
        notes = s.notes_slide.notes_text_frame.text if s.has_notes_slide else ""
        out.append({"slide": i, "text": "\n".join(parts), "notes": notes})
    return out


def scan_superseded() -> list[dict]:
    """Search final deliverables (not baseline evidence) for superseded figures."""
    hits = []
    roots = [ROOT / "README.md", ROOT / "docs", ROOT / "dashboard", HANDOFF / "Presentation", HANDOFF / "PowerBI"]
    for r in roots:
        files = [r] if r.is_file() else (list(r.rglob("*")) if r.exists() else [])
        for f in files:
            if f.suffix.lower() not in {".md", ".html", ".txt", ".m", ".dax", ".json"} or "baseline" in f.name.lower():  # numeric CSV extracts are checked by value, not text
                continue
            text = f.read_text(encoding="utf-8", errors="ignore")
            lines = text.splitlines(keepends=True)
            starts, pos = [], 0
            for ln in lines:
                starts.append(pos)
                pos += len(ln)

            def in_labelled_table(offset: int) -> bool:
                """True if the offset sits in a markdown table whose header row mentions the baseline."""
                i = max(j for j, st in enumerate(starts) if st <= offset) if starts else 0
                if not lines or not lines[i].lstrip().startswith("|"):
                    return False
                while i > 0 and lines[i - 1].lstrip().startswith("|"):
                    i -= 1
                return re.search(r"(?i)baseline|superseded", lines[i]) is not None

            for s in SUPERSEDED:
                for mt in re.finditer(re.escape(s), text):
                    ctx = text[max(0, mt.start() - 80): mt.end() + 40]
                    if re.search(r"baseline|original|before|superseded|earlier|old ", ctx, re.I) or in_labelled_table(mt.start()):
                        continue  # labelled comparison
                    hits.append({"file": str(f.relative_to(HANDOFF)), "figure": s, "context": ctx.replace("\n", " ")})
    return hits


def main() -> dict:
    chk = json.loads((ROOT / "reports/checks/independent_check.json").read_text(encoding="utf-8"))
    res = json.loads((ROOT / "reports/pipeline/results.json").read_text(encoding="utf-8"))
    t = chk["totals"]
    out = {"generated_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
           "output_version": res["output_version"], "surfaces": {}}

    def cmp(name, vals: dict):
        d = {k: abs(float(vals[k]) - float(t[k])) for k in ["gross_eur", "credit_eur", "net_eur"] if k in vals}
        if "positive_invoices" in vals:
            d["positive_invoices"] = abs(int(vals["positive_invoices"]) - int(t["positive_invoices"]))
        ok = all(v <= TOL for k, v in d.items() if k != "positive_invoices") and d.get("positive_invoices", 0) == 0
        out["surfaces"][name] = {"status": "match" if ok else "MISMATCH", "abs_differences": d}

    cmp("results.json", res["kpis_full_coverage"])
    gold = pd.read_parquet(ROOT / "data/gold/mart_market_month.parquet")
    cmp("gold_mart_market_month", {k: gold[k].sum() for k in ["gross_eur", "credit_eur", "net_eur", "positive_invoices"]})
    dash = dashboard_rows()
    if dash is not None:
        cmp("dashboard_payload", {k: dash[k].sum() for k in ["gross_eur", "credit_eur", "net_eur", "positive_invoices"]})
        out["surfaces"]["dashboard_payload"]["rows"] = int(len(dash))
    else:
        out["surfaces"]["dashboard_payload"] = {"status": "not built"}
    pbi = HANDOFF / "PowerBI" / "expected_test_values.csv"
    if pbi.exists():
        ev = pd.read_csv(pbi)
        row = ev.loc[ev["context"] == "all_markets_full_coverage"].iloc[0]
        cmp("powerbi_expected_values", {"gross_eur": row["gross_eur"], "credit_eur": row["credit_eur"],
                                         "net_eur": row["net_eur"], "positive_invoices": row["positive_invoices"]})
    else:
        out["surfaces"]["powerbi_expected_values"] = {"status": "not built"}

    figs = published_figures(chk)
    (ROOT / "reports/checks/published_figures.json").write_text(json.dumps(figs, indent=2), encoding="utf-8")
    deck = deck_text()
    if isinstance(deck, str):
        out["surfaces"]["slides_and_notes"] = {"status": "NOT CHECKED", "reason": deck}
    elif deck:
        alltext = "\n".join(d["text"] + "\n" + d["notes"] for d in deck)
        required = ["net_eur", "gross_eur", "credit_eur", "credit_share", "positive_invoices", "uk_share_of_net",
                    "spain_credit_share", "nov_2010_net", "nov_2011_net", "dec_2011_partial_net"]
        missing = [k for k in required if figs[k] not in alltext]
        stale = []
        for d in deck:  # a superseded figure is allowed only on a slide that labels it as the original baseline
            body = d["text"] + "\n" + d["notes"]
            labelled = re.search(r"(?i)original baseline|baseline \(", body) is not None
            stale += [{"slide": d["slide"], "figure": f} for f in SUPERSEDED if f in body and not labelled]
        out["surfaces"]["slides_and_notes"] = {"status": "match" if not missing and not stale else "MISMATCH", "slides": len(deck),
                                               "missing_figures": missing, "unlabelled_superseded_figures": stale}
    else:
        out["surfaces"]["slides_and_notes"] = {"status": "not built"}
    out["superseded_figure_hits"] = scan_superseded()
    out["published_figures"] = figs
    out["passed"] = all(v.get("status") in ("match", "not built") for v in out["surfaces"].values()) and not out["superseded_figure_hits"]
    p = ROOT / "reports/checks/reconciliation.json"
    p.write_text(json.dumps(out, indent=2), encoding="utf-8")
    print("Reconciliation", "PASSED" if out["passed"] else "FAILED", {k: v["status"] for k, v in out["surfaces"].items()},
          f"superseded hits: {len(out['superseded_figure_hits'])}")
    return out


if __name__ == "__main__":
    raise SystemExit(0 if main()["passed"] else 1)
