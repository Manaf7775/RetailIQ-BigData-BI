"""Reproducibility and failure-path verification.

1. Two clean builds in separate fresh copies of the project from the same Bronze inputs.
2. One repeat run without cleanup on top of an existing build.
3. Failure paths: missing Bronze file, changed Bronze file, wrong ECB currency direction.
Business results are compared after sorting, excluding timestamps and runtimes.
Writes reports/tests/verify_runs.json. Takes a few minutes.
"""
from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
COPY_ITEMS = ["run_pipeline.py", "src", "sql", "tools", "dashboard/build_dashboard.py", "data/bronze"]


def fresh_copy(dest: Path) -> Path:
    proj = dest / "RetailIQ"
    for item in COPY_ITEMS:
        s, d = ROOT / item, proj / item
        d.parent.mkdir(parents=True, exist_ok=True)
        if s.is_dir():
            shutil.copytree(s, d, ignore=shutil.ignore_patterns("__pycache__"))
        else:
            shutil.copy2(s, d)
    return proj


def run(proj: Path, *args: str) -> dict:
    p = subprocess.run([sys.executable, "run_pipeline.py", *args], cwd=proj, capture_output=True, text=True)
    return {"args": list(args), "exit_code": p.returncode, "stdout_tail": p.stdout[-600:], "stderr_tail": p.stderr[-600:]}


def fingerprint(proj: Path) -> dict:
    res = json.loads((proj / "reports/pipeline/results.json").read_text(encoding="utf-8"))
    out = {"output_version": res["output_version"], "row_accounting": res["row_accounting"],
           "kpis": {k: round(v, 6) if isinstance(v, float) else v for k, v in res["kpis_full_coverage"].items()},
           "model_rows": res["model"], "tables": {}}
    for f in sorted((proj / "data").glob("*/*.parquet")):
        if "bronze" in f.parts:
            continue
        df = pd.read_parquet(f)
        df = df.sort_values(list(df.columns[:2])).reset_index(drop=True)
        csv = df.to_csv(index=False, float_format="%.6f")
        out["tables"][f.relative_to(proj).as_posix()] = {"rows": len(df), "sha256": hashlib.sha256(csv.encode()).hexdigest()}
    return out


def main() -> int:
    report = {"started_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"), "python": sys.version.split()[0]}
    with tempfile.TemporaryDirectory() as t1, tempfile.TemporaryDirectory() as t2, tempfile.TemporaryDirectory() as t3:
        a, b = fresh_copy(Path(t1)), fresh_copy(Path(t2))
        report["clean_build_1"] = run(a, "--clean", "--skip-dashboard")
        report["clean_build_2"] = run(b, "--clean", "--skip-dashboard")
        fa, fb = fingerprint(a), fingerprint(b)
        report["repeat_run_without_cleanup"] = run(a, "--skip-dashboard")
        fa2 = fingerprint(a)
        diff_tables = [k for k in fa["tables"] if fa["tables"][k] != fb["tables"].get(k)]
        diff_repeat = [k for k in fa["tables"] if fa["tables"][k] != fa2["tables"].get(k)]
        report["comparison"] = {
            "clean_builds_identical": fa == fb, "tables_differing_between_clean_builds": diff_tables,
            "repeat_run_identical": fa == fa2, "tables_differing_after_repeat": diff_repeat,
            "output_version": fa["output_version"], "tables": fa["tables"],
        }

        # Failure paths on a third copy that has a good build to protect
        c = fresh_copy(Path(t3))
        run(c, "--skip-dashboard")
        before = (c / "reports/pipeline/results.json").read_bytes()
        fails = {}
        ecb = c / "data/bronze/ecb/gbp_eur_daily.csv"
        original = ecb.read_bytes()
        ecb.rename(ecb.with_suffix(".bak"))
        fails["missing_bronze_file"] = run(c, "--skip-dashboard")
        ecb.with_suffix(".bak").rename(ecb)
        ecb.write_bytes(original.replace(b",0.9031,", b",0.9032,", 1))
        fails["changed_bronze_file"] = run(c, "--skip-dashboard")
        ecb.write_bytes(original.replace(b",GBP,EUR,", b",EUR,GBP,"))
        fails["wrong_currency_direction_with_accept_new_source"] = run(c, "--skip-dashboard", "--accept-new-source")
        ecb.write_bytes(original)
        unchanged = (c / "reports/pipeline/results.json").read_bytes() == before
        no_staging_left = not (c / ".build_previous").exists()
        report["failure_paths"] = {
            "cases": fails,
            "expected_exit_codes": {"missing_bronze_file": 2, "changed_bronze_file": 2, "wrong_currency_direction_with_accept_new_source": 3},
            "all_exit_codes_as_expected": fails["missing_bronze_file"]["exit_code"] == 2 and fails["changed_bronze_file"]["exit_code"] == 2
                                          and fails["wrong_currency_direction_with_accept_new_source"]["exit_code"] == 3,
            "previous_good_outputs_unchanged": unchanged,
            "no_half_swapped_output": no_staging_left,
        }
    report["passed"] = (report["clean_build_1"]["exit_code"] == 0 and report["clean_build_2"]["exit_code"] == 0
                        and report["repeat_run_without_cleanup"]["exit_code"] == 0
                        and report["comparison"]["clean_builds_identical"] and report["comparison"]["repeat_run_identical"]
                        and report["failure_paths"]["all_exit_codes_as_expected"] and report["failure_paths"]["previous_good_outputs_unchanged"])
    report["finished_utc"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    out = ROOT / "reports/tests/verify_runs.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps({k: report[k] for k in ["passed"]} | {"comparison": {k: v for k, v in report["comparison"].items() if k != "tables"}},
                     indent=2))
    print(json.dumps({k: v["exit_code"] for k, v in report["failure_paths"]["cases"].items()}),
          "unchanged:", report["failure_paths"]["previous_good_outputs_unchanged"])
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
