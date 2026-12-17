"""Publish the RetailIQ Gold layer to AWS S3 and verify it.

Layout in the bucket (one immutable folder per pipeline build):

    s3://<bucket>/<prefix>/<output_version[:12]>/gold/<table>.parquet
    s3://<bucket>/<prefix>/<output_version[:12]>/manifest.json
    s3://<bucket>/<prefix>/latest.json          -> points to the newest build

Safety rules built in:
* Credentials come only from the standard AWS chain (aws configure, environment,
  SSO). There is no option to pass keys on the command line.
* The bucket must block all public access, or the upload stops.
* Every object is written with server-side encryption (SSE-S3, AES256) and its
  SHA-256 stored as object metadata.
* By default only Gold is uploaded, with no customer-linked data: dim_customer is
  left out and the customer_key column is removed from the fact table copy that is
  uploaded (customer numbers are pseudonymous and the key could be re-linked).
  Silver, Bronze, dim_customer and the unmodified fact table need
  --allow-customer-level.

Verification (--verify, on by default) downloads every object again, checks its
SHA-256, recomputes the KPIs from the downloaded fact table with DuckDB and compares
them with reports/pipeline/results.json (tolerance EUR 0.01).

Usage:
    python cloud/s3_sync.py --bucket my-retailiq-bucket            # upload + verify
    python cloud/s3_sync.py --bucket my-retailiq-bucket --dry-run  # list only
    python cloud/s3_sync.py --bucket my-retailiq-bucket --verify-only
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import io
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
RESULTS = ROOT / "reports" / "pipeline" / "results.json"
REPORT = ROOT / "reports" / "cloud" / "s3_verification.json"
CUSTOMER_LEVEL = {"dim_customer.parquet"}
CUSTOMER_COLUMNS = {"fact_invoice_line.parquet": ["customer_key"]}
LAYERS = ("gold", "silver", "bronze")
TOLERANCE_EUR = 0.01


class CloudError(RuntimeError):
    pass


def sha256(path_or_bytes) -> str:
    h = hashlib.sha256()
    if isinstance(path_or_bytes, (bytes, bytearray)):
        h.update(path_or_bytes)
    else:
        with open(path_or_bytes, "rb") as f:
            for chunk in iter(lambda: f.read(1 << 20), b""):
                h.update(chunk)
    return h.hexdigest()


def plan(layers, allow_customer_level: bool) -> list[tuple[Path, str, list]]:
    """Return (local file, key suffix, columns to drop) for each object to upload."""
    if not allow_customer_level and any(l != "gold" for l in layers):
        raise CloudError("Silver and Bronze hold customer-level rows; add --allow-customer-level to upload them.")
    files = []
    for layer in layers:
        base = DATA / layer
        if not base.exists():
            raise CloudError(f"{base} not found. Run the pipeline first (python run_pipeline.py).")
        for p in sorted(base.rglob("*")):
            if not p.is_file() or p.name.startswith("."):
                continue
            if p.name in CUSTOMER_LEVEL and not allow_customer_level:
                continue
            drop = [] if allow_customer_level else CUSTOMER_COLUMNS.get(p.name, [])
            files.append((p, f"{layer}/{p.relative_to(base).as_posix()}", drop))
    if not files:
        raise CloudError("Nothing to upload.")
    return files


def check_bucket(s3, bucket: str) -> None:
    from botocore.exceptions import ClientError
    try:
        s3.head_bucket(Bucket=bucket)
    except ClientError as e:
        raise CloudError(f"Bucket {bucket} is not reachable with these credentials: {e}") from e
    try:
        cfg = s3.get_public_access_block(Bucket=bucket)["PublicAccessBlockConfiguration"]
    except ClientError as e:
        raise CloudError(f"Bucket {bucket} has no public access block. Deploy cloud/retailiq_s3_bucket.yaml "
                         "or turn on 'Block all public access' first.") from e
    missing = [k for k in ("BlockPublicAcls", "IgnorePublicAcls", "BlockPublicPolicy", "RestrictPublicBuckets")
               if not cfg.get(k)]
    if missing:
        raise CloudError(f"Bucket {bucket} does not block all public access ({', '.join(missing)} off). Upload stopped.")


def without_columns(path: Path, columns: list) -> bytes:
    import pyarrow.parquet as pq
    tbl = pq.read_table(path)
    present = [c for c in columns if c in tbl.column_names]
    if not present:                      # already a cloud-safe copy
        return path.read_bytes()
    buf = io.BytesIO()
    pq.write_table(tbl.drop_columns(present), buf, compression="zstd", coerce_timestamps="us")
    return buf.getvalue()


def kpis_from_fact(fact_bytes: bytes) -> dict:
    import duckdb
    import pyarrow.parquet as pq
    tbl = pq.read_table(io.BytesIO(fact_bytes), columns=["invoice", "line_value_eur"])
    con = duckdb.connect()
    con.register("f", tbl)
    gross, credit, net, inv = con.execute(
        "SELECT SUM(CASE WHEN line_value_eur > 0 THEN line_value_eur ELSE 0 END),"
        " -SUM(CASE WHEN line_value_eur < 0 THEN line_value_eur ELSE 0 END),"
        " SUM(line_value_eur),"
        " COUNT(DISTINCT CASE WHEN line_value_eur > 0 THEN invoice END) FROM f").fetchone()
    return {"gross_eur": gross, "credit_eur": credit, "net_eur": net, "positive_invoices": int(inv),
            "rows": tbl.num_rows}


def upload(s3, bucket: str, base_key: str, files, output_version: str) -> dict:
    entries = []
    for path, suffix, drop in files:
        body = without_columns(path, drop) if drop else path.read_bytes()
        digest = sha256(body)
        key = f"{base_key}/{suffix}"
        s3.put_object(Bucket=bucket, Key=key, Body=body, ServerSideEncryption="AES256",
                      Metadata={"sha256": digest, "output-version": output_version})
        entries.append({"key": key, "bytes": len(body), "sha256": digest, "local_sha256": sha256(path),
                        "columns_removed": drop})
        note = f", removed {', '.join(drop)}" if drop else ""
        print(f"  uploaded s3://{bucket}/{key} ({len(body):,} bytes{note})")
    manifest = {"output_version": output_version, "uploaded_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
                "objects": entries}
    body = json.dumps(manifest, indent=2).encode()
    s3.put_object(Bucket=bucket, Key=f"{base_key}/manifest.json", Body=body, ServerSideEncryption="AES256",
                  ContentType="application/json")
    return manifest


def verify(s3, bucket: str, base_key: str, expected: dict) -> dict:
    manifest = json.loads(s3.get_object(Bucket=bucket, Key=f"{base_key}/manifest.json")["Body"].read())
    problems, fact_bytes = [], None
    for obj in manifest["objects"]:
        resp = s3.get_object(Bucket=bucket, Key=obj["key"])
        data = resp["Body"].read()
        if sha256(data) != obj["sha256"] or resp.get("Metadata", {}).get("sha256") != obj["sha256"]:
            problems.append(f"hash mismatch: {obj['key']}")
        if resp.get("ServerSideEncryption") not in ("AES256", "aws:kms", "aws:kms:dsse"):
            problems.append(f"not encrypted at rest: {obj['key']}")
        if obj["key"].endswith("gold/fact_invoice_line.parquet"):
            fact_bytes = data
    kpis = None
    if fact_bytes is None:
        problems.append("gold/fact_invoice_line.parquet missing from the manifest")
    else:
        kpis = kpis_from_fact(fact_bytes)
        for k in ("gross_eur", "credit_eur", "net_eur"):
            if abs(kpis[k] - expected[k]) > TOLERANCE_EUR:
                problems.append(f"{k}: S3 {kpis[k]:.2f} vs local {expected[k]:.2f}")
        if kpis["positive_invoices"] != expected["positive_invoices"]:
            problems.append(f"positive_invoices: S3 {kpis['positive_invoices']} vs local {expected['positive_invoices']}")
    return {"objects_checked": len(manifest["objects"]), "kpis_from_s3": kpis,
            "kpis_local": {k: expected[k] for k in ("gross_eur", "credit_eur", "net_eur", "positive_invoices")},
            "problems": problems, "passed": not problems}


def main(argv=None, s3=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--bucket", required=True)
    ap.add_argument("--prefix", default="retailiq")
    ap.add_argument("--region", default=None, help="AWS region, e.g. eu-central-1 (default: your AWS config)")
    ap.add_argument("--profile", default=None, help="named AWS CLI profile")
    ap.add_argument("--layers", nargs="+", default=["gold"], choices=LAYERS)
    ap.add_argument("--allow-customer-level", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--verify-only", action="store_true")
    ap.add_argument("--no-verify", action="store_true")
    a = ap.parse_args(argv)

    try:
        results = json.loads(RESULTS.read_text())
        version = results["output_version"]
        base_key = f"{a.prefix.strip('/')}/{version[:12]}"
        files = [] if a.verify_only else plan(a.layers, a.allow_customer_level)
        if a.dry_run:
            print(f"Would upload {len(files)} files to s3://{a.bucket}/{base_key}/")
            for p, suffix, drop in files:
                note = f", without {', '.join(drop)}" if drop else ""
                print(f"  {suffix}  ({p.stat().st_size:,} bytes locally{note})")
            return 0
        if s3 is None:
            import boto3
            s3 = boto3.Session(profile_name=a.profile, region_name=a.region).client("s3")
        check_bucket(s3, a.bucket)
        if not a.verify_only:
            print(f"Uploading build {version[:12]} to s3://{a.bucket}/{base_key}/")
            upload(s3, a.bucket, base_key, files, version)
        report = {"bucket": a.bucket, "base_key": base_key, "output_version": version}
        if not a.no_verify:
            report.update(verify(s3, a.bucket, base_key, results["kpis_full_coverage"]))
            REPORT.parent.mkdir(parents=True, exist_ok=True)
            REPORT.write_text(json.dumps(report, indent=2))
            status = "PASSED" if report["passed"] else "FAILED"
            print(f"Verification {status}: {report['objects_checked']} objects, "
                  f"net EUR from S3 = {report['kpis_from_s3']['net_eur']:,.2f}" if report["kpis_from_s3"]
                  else f"Verification {status}")
            for p in report["problems"]:
                print("  PROBLEM:", p)
            if not report["passed"]:
                return 6
        if not a.verify_only:
            s3.put_object(Bucket=a.bucket, Key=f"{a.prefix.strip('/')}/latest.json", ServerSideEncryption="AES256",
                          Body=json.dumps({"base_key": base_key, "output_version": version}).encode(),
                          ContentType="application/json")
        return 0
    except CloudError as e:
        print("STOPPED:", e, file=sys.stderr)
        return 7


if __name__ == "__main__":
    sys.exit(main())
