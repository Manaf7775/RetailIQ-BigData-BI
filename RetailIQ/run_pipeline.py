"""Single entry point for RetailIQ.

Usage (from the RetailIQ folder):
    python run_pipeline.py                 # offline build from the supplied Bronze files
    python run_pipeline.py --clean         # delete derived outputs first (Bronze is kept)
    python run_pipeline.py --download-missing   # online route: fetch a Bronze file only if absent
    python run_pipeline.py --skip-dashboard     # pipeline + checks only

Steps: verify Bronze hashes -> Silver/quarantine -> Gold star schema and marts ->
independent SQL check -> offline dashboard -> cross-surface reconciliation.
Exit code is non-zero on any failure; previous outputs are kept intact.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Build RetailIQ from Bronze to dashboard.")
    p.add_argument("--clean", action="store_true", help="remove derived outputs before building")
    p.add_argument("--download-missing", action="store_true", help="download a Bronze file only if it is missing")
    p.add_argument("--accept-new-source", action="store_true", help="allow Bronze files whose hash differs from the pinned snapshot")
    p.add_argument("--skip-dashboard", action="store_true", help="do not rebuild the HTML dashboard")
    args = p.parse_args(argv)

    from retailiq import pipeline
    from retailiq.fx import FxError
    from retailiq.ingest import SourceError

    if args.clean:
        removed = pipeline.clean_outputs()
        print("Removed derived outputs:", ", ".join(removed) or "none")
    try:
        result = pipeline.run(args.download_missing, args.accept_new_source)
    except SourceError as e:
        print(f"SOURCE ERROR: {e}", file=sys.stderr)
        return 2
    except (pipeline.PipelineError, FxError) as e:
        print(f"PIPELINE CHECK FAILED: {e}", file=sys.stderr)
        print("Previous outputs were left unchanged.", file=sys.stderr)
        return 3

    sys.path.insert(0, str(ROOT / "tools"))
    import independent_check
    chk = independent_check.main()
    if not chk["passed"]:
        print("INDEPENDENT CHECK FAILED", file=sys.stderr)
        return 4
    if not args.skip_dashboard:
        sys.path.insert(0, str(ROOT / "dashboard"))
        import build_dashboard
        build_dashboard.main()
    import reconcile
    rec = reconcile.main()
    if not rec["passed"]:
        print("RECONCILIATION FAILED", file=sys.stderr)
        return 5
    k = result["kpis_full_coverage"]
    a = result["row_accounting"]
    print("\nRetailIQ build OK")
    print(f"  rows: raw {a['raw_rows']:,} = accepted {a['accepted']:,} + quarantined {a['quarantined']:,} + overlap excluded {a['overlap_excluded']:,}")
    print(f"  net EUR {k['net_eur']:,.2f} | gross {k['gross_eur']:,.2f} | credit {k['credit_eur']:,.2f} | "
          f"credit share {k['credit_share']:.2%} | positive invoices {k['positive_invoices']:,}")
    print(f"  output version {result['output_version'][:16]}  (reports/pipeline/results.json)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
