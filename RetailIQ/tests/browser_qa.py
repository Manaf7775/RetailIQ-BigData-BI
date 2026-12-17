"""Real-browser QA of the offline dashboard (Chrome/Chromium via Playwright).

Run:  python tests/browser_qa.py [--chrome PATH]
Compares every displayed KPI with reports/checks/independent_check.json, checks
console errors, network access, layout overflow and saves screenshots to
reports/qa/screenshots/. Writes reports/qa/browser_qa.json.
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
from datetime import datetime, timezone
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "reports/qa"
SHOTS = OUT / "screenshots"


def digits(s: str) -> float | None:
    s = s.strip()
    if s in ("—", ""):
        return None
    return float(re.sub(r"[^0-9.\-]", "", s.replace("−", "-")))


def find_chrome(explicit: str | None) -> str | None:
    if explicit:
        return explicit
    for c in ["google-chrome", "chromium", "chromium-browser", "chrome", "msedge"]:
        p = shutil.which(c)
        if p:
            return p
    for p in [r"C:\Program Files\Google\Chrome\Application\chrome.exe",
              r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"]:
        if Path(p).exists():
            return p
    return None


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--chrome")
    args = ap.parse_args()
    chk = json.loads((ROOT / "reports/checks/independent_check.json").read_text(encoding="utf-8"))
    ctx = chk["contexts"]
    SHOTS.mkdir(parents=True, exist_ok=True)
    url = (ROOT / "dashboard/RetailIQ_Dashboard.html").resolve().as_uri()
    results, console, requests = [], [], []
    exe = find_chrome(args.chrome)
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=exe, args=["--no-sandbox"]) if exe else pw.chromium.launch()
        page = browser.new_page(viewport={"width": 1366, "height": 768})
        page.on("console", lambda m: console.append({"type": m.type, "text": m.text}) if m.type in ("error", "warning") else None)
        page.on("pageerror", lambda e: console.append({"type": "pageerror", "text": str(e)}))
        page.on("request", lambda r: requests.append(r.url))
        page.goto(url)
        page.wait_for_timeout(300)

        def set_filters(market="ALL", start=None, end=None, complete=False):
            page.click("#reset")
            page.select_option("#market", market)
            if start:
                page.select_option("#start", start)
            if end:
                page.select_option("#end", end)
            if complete:
                page.check("#complete")
            page.wait_for_timeout(100)

        def read_cards():
            return {k: page.inner_text(f"#{i}") for k, i in
                    [("net", "k_net"), ("gross", "k_gross"), ("credit", "k_credit"), ("inv", "k_inv"), ("share", "k_share")]}

        def check(name, expected, shot=None):
            c = read_cards()
            row = {"scenario": name, "displayed": c, "expected": None, "pass": True, "problems": []}
            if expected is None or expected["lines"] == 0:
                row["expected"] = "empty"
                if any(v != "—" for v in c.values()):
                    row["pass"] = False
                    row["problems"].append("empty selection should show — in every card")
                notice = page.inner_text("#notice")
                if "No invoice lines" not in notice:
                    row["pass"] = False
                    row["problems"].append("missing empty-state notice")
            else:
                exp = {"net": expected["net_eur"], "gross": expected["gross_eur"], "credit": expected["credit_eur"],
                       "inv": expected["positive_invoices"],
                       "share": None if expected["credit_share"] is None else round(100 * expected["credit_share"], 2)}
                row["expected"] = exp
                for k in ["net", "gross", "credit"]:
                    if abs(digits(c[k]) - exp[k]) > 1.0:  # whole-euro display rounding
                        row["pass"] = False
                        row["problems"].append(f"{k}: shown {c[k]} vs {exp[k]:.2f}")
                if digits(c["inv"]) != exp["inv"]:
                    row["pass"] = False
                    row["problems"].append(f"invoices: shown {c['inv']} vs {exp['inv']}")
                if exp["share"] is not None and abs(digits(c["share"]) - exp["share"]) > 0.006:
                    row["pass"] = False
                    row["problems"].append(f"share: shown {c['share']} vs {exp['share']}")
            if shot:
                page.screenshot(path=str(SHOTS / shot), full_page=False)
                row["screenshot"] = f"reports/qa/screenshots/{shot}"
            results.append(row)

        set_filters()
        check("Full dataset (all markets, Dec 2009–Dec 2011)", ctx["all_markets_full_coverage"], "01_full_1366x768.png")
        set_filters("United Kingdom")
        check("United Kingdom", ctx["united_kingdom_full"], "02_uk_1366x768.png")
        set_filters("Spain")
        check("Spain", ctx["spain_full"], "03_spain_1366x768.png")
        set_filters("Germany")
        check("Germany", ctx["germany_full"])
        page.click("#reset")
        page.click("#preset2011")
        page.wait_for_timeout(100)
        check("Jan–Nov 2011 preset (all markets)", ctx["all_markets_jan_nov_2011"], "04_jan_nov_2011_1366x768.png")
        set_filters("Spain", "2011-01", "2011-11")
        check("Spain Jan–Nov 2011", ctx["spain_jan_nov_2011"])
        set_filters("Saudi Arabia")
        check("Sparse market: Saudi Arabia", ctx["saudi_arabia_full_sparse"], "05_sparse_saudi_1366x768.png")
        missing_markers = page.locator("#trend text", has_text="✕").count()
        results.append({"scenario": "Sparse market shows months without lines as ✕ (not zero)",
                        "displayed": {"no_record_markers": missing_markers},
                        "expected": {"no_record_markers": 25 - ctx["saudi_arabia_full_sparse"]["months_with_lines"]},
                        "pass": missing_markers == 25 - ctx["saudi_arabia_full_sparse"]["months_with_lines"], "problems": []})
        set_filters("Germany", "2011-03", "2011-04")
        check("Short range: Germany Mar–Apr 2011", ctx["germany_mar_apr_2011_short"])
        set_filters("Nigeria", "2011-01", "2011-11")
        check("Empty result: Nigeria Jan–Nov 2011", None, "06_empty_nigeria_1366x768.png")
        set_filters(complete=True)
        check("Complete months only (excludes Dec 2011)", chk["complete_months_only"])
        set_filters("ALL", "2011-12", "2011-12")
        check("Partial month alone: Dec 2011", ctx["all_markets_dec_2011_partial"])
        page.click("#reset")
        page.wait_for_timeout(100)
        check("Reset returns to full coverage", ctx["all_markets_full_coverage"])

        # Tooltip on hover and keyboard focus
        bars = page.locator("#trend rect.bar")
        bars.nth(23).hover()
        tip_hover = page.inner_text("#tip") if page.is_visible("#tip") else ""
        bars.nth(10).focus()
        tip_focus = page.inner_text("#tip") if page.is_visible("#tip") else ""
        results.append({"scenario": "Tooltip on hover and keyboard focus", "displayed": {"hover": tip_hover[:120], "focus": tip_focus[:120]},
                        "expected": "Month title with net, gross, credits, invoices, GBP", "pass": "Net booked" in tip_hover and "Net booked" in tip_focus,
                        "problems": []})
        page.screenshot(path=str(SHOTS / "07_tooltip_1366x768.png"))

        # Ranking without UK
        page.check("#exuk")
        page.wait_for_timeout(100)
        first_label = page.locator("#markets text").first.text_content()
        results.append({"scenario": "Rank markets outside the UK", "displayed": {"first_ranked": first_label},
                        "expected": {"first_ranked": "Ireland (EIRE)"}, "pass": first_label == "Ireland (EIRE)", "problems": []})
        page.screenshot(path=str(SHOTS / "08_ranking_excluding_uk_1366x768.png"))
        page.click("#reset")

        layout = {}
        for w, h, name in [(1366, 768, "laptop"), (1920, 1080, "projector_1080p"), (1280, 720, "projector_720p")]:
            page.set_viewport_size({"width": w, "height": h})
            page.wait_for_timeout(150)
            sw = page.evaluate("document.documentElement.scrollWidth")
            layout[name] = {"viewport": [w, h], "scroll_width": sw, "horizontal_overflow": sw > w}
            page.screenshot(path=str(SHOTS / f"09_full_{w}x{h}.png"), full_page=True)
        browser_version = browser.version
        browser.close()

    external = [u for u in requests if not u.startswith("file:") and not u.startswith("data:")]
    passed = all(r["pass"] for r in results) and not console and not external and not any(v["horizontal_overflow"] for v in layout.values())
    out = {"generated_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
           "browser": f"Chromium-based {browser_version} (headless, real rendering engine)", "executable": exe or "playwright bundled",
           "dashboard": "dashboard/RetailIQ_Dashboard.html", "expected_values": "reports/checks/independent_check.json",
           "passed": passed, "scenarios": results, "console_errors_or_warnings": console,
           "external_requests": external, "layout": layout}
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "browser_qa.json").write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")
    for r in results:
        print(("PASS " if r["pass"] else "FAIL ") + r["scenario"], "; ".join(r["problems"]))
    print("console:", console, "| external requests:", external, "| layout:", {k: v["horizontal_overflow"] for k, v in layout.items()})
    print("BROWSER QA", "PASSED" if passed else "FAILED")
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
