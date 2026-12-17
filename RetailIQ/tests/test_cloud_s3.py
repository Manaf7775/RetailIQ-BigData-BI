"""S3 storage tests against a local S3 emulator (moto). No AWS account or network is used.

Skips when moto/boto3 are not installed or the Gold layer has not been built.
"""
import json
from pathlib import Path

import pytest

boto3 = pytest.importorskip("boto3")
moto = pytest.importorskip("moto")

ROOT = Path(__file__).resolve().parents[1]
GOLD_FACT = ROOT / "data" / "gold" / "fact_invoice_line.parquet"
pytestmark = pytest.mark.skipif(not GOLD_FACT.exists(), reason="Gold not built")

import sys
sys.path.insert(0, str(ROOT / "cloud"))
import s3_sync  # noqa: E402

BUCKET = "retailiq-test-bucket"


@pytest.fixture
def s3(monkeypatch):
    for k, v in {"AWS_ACCESS_KEY_ID": "testing", "AWS_SECRET_ACCESS_KEY": "testing",
                 "AWS_DEFAULT_REGION": "eu-central-1"}.items():
        monkeypatch.setenv(k, v)
    with moto.mock_aws():
        client = boto3.client("s3", region_name="eu-central-1")
        client.create_bucket(Bucket=BUCKET, CreateBucketConfiguration={"LocationConstraint": "eu-central-1"})
        yield client


def _block_public(client):
    client.put_public_access_block(Bucket=BUCKET, PublicAccessBlockConfiguration={
        "BlockPublicAcls": True, "IgnorePublicAcls": True, "BlockPublicPolicy": True, "RestrictPublicBuckets": True})


def test_upload_and_round_trip_kpis(s3, tmp_path, monkeypatch):
    monkeypatch.setattr(s3_sync, "REPORT", tmp_path / "s3_verification.json")
    _block_public(s3)
    assert s3_sync.main(["--bucket", BUCKET], s3=s3) == 0
    report = json.loads((tmp_path / "s3_verification.json").read_text())
    assert report["passed"], report["problems"]
    expected = json.loads(s3_sync.RESULTS.read_text())["kpis_full_coverage"]
    assert abs(report["kpis_from_s3"]["net_eur"] - expected["net_eur"]) <= 0.01
    keys = [o["Key"] for o in s3.list_objects_v2(Bucket=BUCKET)["Contents"]]
    assert not any(k.endswith("dim_customer.parquet") for k in keys), "customer dimension must not be uploaded by default"
    assert any(k.endswith("gold/mart_market_month.parquet") for k in keys)
    assert "retailiq/latest.json" in keys
    import io, pyarrow.parquet as pq
    fact_key = next(k for k in keys if k.endswith("fact_invoice_line.parquet"))
    cols = pq.read_schema(io.BytesIO(s3.get_object(Bucket=BUCKET, Key=fact_key)["Body"].read())).names
    assert "customer_key" not in cols and "line_value_eur" in cols
    head = s3.head_object(Bucket=BUCKET, Key=next(k for k in keys if k.endswith("fact_invoice_line.parquet")))
    assert head["ServerSideEncryption"] == "AES256"


def test_refuses_bucket_without_public_access_block(s3):
    assert s3_sync.main(["--bucket", BUCKET, "--no-verify"], s3=s3) == 7
    assert s3.list_objects_v2(Bucket=BUCKET).get("KeyCount", 0) == 0


def test_refuses_partially_public_bucket(s3):
    s3.put_public_access_block(Bucket=BUCKET, PublicAccessBlockConfiguration={
        "BlockPublicAcls": True, "IgnorePublicAcls": True, "BlockPublicPolicy": False, "RestrictPublicBuckets": True})
    assert s3_sync.main(["--bucket", BUCKET, "--no-verify"], s3=s3) == 7


def test_customer_level_layers_need_explicit_flag(s3):
    _block_public(s3)
    assert s3_sync.main(["--bucket", BUCKET, "--layers", "gold", "silver", "--no-verify"], s3=s3) == 7
    assert s3.list_objects_v2(Bucket=BUCKET).get("KeyCount", 0) == 0


def test_tampered_object_fails_verification(s3, tmp_path, monkeypatch):
    monkeypatch.setattr(s3_sync, "REPORT", tmp_path / "s3_verification.json")
    _block_public(s3)
    assert s3_sync.main(["--bucket", BUCKET, "--no-verify"], s3=s3) == 0
    key = next(o["Key"] for o in s3.list_objects_v2(Bucket=BUCKET)["Contents"] if o["Key"].endswith("dim_date.parquet"))
    s3.put_object(Bucket=BUCKET, Key=key, Body=b"tampered", ServerSideEncryption="AES256", Metadata={"sha256": "x"})
    assert s3_sync.main(["--bucket", BUCKET, "--verify-only"], s3=s3) == 6
