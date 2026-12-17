# RetailIQ cloud storage on AWS S3

**Status (17 Dec 2026): deployed and verified on AWS.** The bucket was created from `retailiq_s3_bucket.yaml` (stack `retailiq-datalake`, region `eu-central-1`), and Gold build `00c586d7649e` was uploaded with `s3_sync.py` from AWS CloudShell. The script's own report, downloaded from CloudShell unchanged, is `reports/cloud/s3_verification_aws_2026-12-17.json`: 6 objects checked, no problems, and the KPIs recomputed from the S3 copy equal the local build (net €22,045,266.66, 40,077 positive invoices). Before that, the template passed `cfn-lint` and the script passed 5 tests against a local S3 emulator (`tests/test_cloud_s3.py`, `reports/cloud/s3_emulator_run.txt`).

**Route used on 17 Dec 2026 (no access keys needed):** create the stack (step 2 below), open **CloudShell** in the console, upload a zip of the Gold files (without `dim_customer`), then run:
```bash
cd ~ && git clone -q https://github.com/Manaf7775/RetailIQ-BigData-BI.git && cd RetailIQ-BigData-BI/RetailIQ && mkdir -p data/gold && unzip -oq ~/retailiq_gold_cloud.zip -d data/gold
python3 -m pip install -q boto3 pyarrow duckdb
B=$(aws cloudformation describe-stacks --stack-name retailiq-datalake --region eu-central-1 --query "Stacks[0].Outputs[?OutputKey=='BucketName'].OutputValue" --output text)
python3 cloud/s3_sync.py --bucket "$B" --region eu-central-1
```
That run used the account owner's CloudShell session. For scheduled runs, use the route below with a dedicated IAM user or role that has only the template's `PipelineUploadPolicy`.

## What it adds to the architecture

```
local pipeline (Bronze → Silver → Gold, verified)
        │  cloud/s3_sync.py  (SSE-S3 encryption, SHA-256 per object, manifest)
        ▼
s3://<bucket>/retailiq/<build-id>/gold/*.parquet      immutable folder per build
s3://<bucket>/retailiq/<build-id>/manifest.json       hashes, sizes, build id
s3://<bucket>/retailiq/latest.json                    points to the newest verified build
        │
        ▼  read back, hash-checked, KPIs recomputed with DuckDB = local results (±€0.01)
```

| File | Purpose |
|---|---|
| `retailiq_s3_bucket.yaml` | CloudFormation: private bucket, all public access blocked, AES-256 encryption at rest, HTTPS-only policy, versioning, old versions expire after 30 days, and a least-privilege upload policy limited to `retailiq/*` |
| `s3_sync.py` | Uploads Gold, writes the manifest, then downloads everything again and checks hashes, encryption and KPIs |
| `../tests/test_cloud_s3.py` | Round trip; refuses a bucket without public-access block; refuses a partly public bucket; refuses Silver/Bronze without an explicit flag; checks that no customer key is uploaded; detects a tampered object |

**Governance choices.** By default only Gold goes to the cloud, with no customer-linked data: `dim_customer` is left out and the `customer_key` column is removed from the uploaded copy of the fact table (customer numbers are pseudonymous, and a hashed key could be re-linked). The KPIs do not need it. Silver, Bronze, `dim_customer` and the unmodified fact table need `--allow-customer-level`. Keys are never accepted on the command line; the script uses the normal AWS credential chain.

## Steps on your machine (about 15 minutes)

1. **AWS account.** Sign in to the AWS console. Choose one region and keep it, for example `eu-central-1` (Frankfurt). Set a budget alert under Billing → Budgets. The Gold layer is about 12 MB; check the current price on the Amazon S3 pricing page.
2. **Create the bucket.** Console → CloudFormation → Create stack → *Upload a template file* → `cloud\retailiq_s3_bucket.yaml`. Stack name `retailiq-datalake`. Leave `BucketName` empty (AWS generates a unique name) or type a lower-case unique name. Tick *I acknowledge that AWS CloudFormation might create IAM resources* → Submit. When it shows CREATE_COMPLETE, open **Outputs** and copy `BucketName` and `UploadPolicyArn`.
   CLI alternative:
   ```powershell
   aws cloudformation deploy --template-file cloud\retailiq_s3_bucket.yaml --stack-name retailiq-datalake --capabilities CAPABILITY_IAM --region eu-central-1
   aws cloudformation describe-stacks --stack-name retailiq-datalake --region eu-central-1 --query "Stacks[0].Outputs"
   ```
3. **Credentials (not the root account).** IAM → Users → Create user `retailiq-pipeline` → attach the policy from `UploadPolicyArn` → Security credentials → Create access key (CLI). On your PC run `aws configure` and enter the key there. Never paste keys into chat, code, slides or Git.
4. **Upload and verify.** In the `RetailIQ` folder, after the pipeline has built Gold:
   ```powershell
   pip install boto3
   python cloud\s3_sync.py --bucket <BucketName> --region eu-central-1 --dry-run
   python cloud\s3_sync.py --bucket <BucketName> --region eu-central-1
   ```
   Expected last line: `Verification PASSED: 6 objects, net EUR from S3 = 22,045,266.66`. The report is written to `reports\cloud\s3_verification.json`. Exit codes: 0 passed, 6 verification failed, 7 stopped by a safety check.
5. **Screenshot for the evidence folder:** the S3 console showing `retailiq/00c586d7649e/gold/` and the *Properties* tab (encryption, versioning), plus the terminal line from step 4.

## Optional: query the data where it lives (not run here)

DuckDB can read the Parquet files straight from S3 with the `httpfs` and `aws` extensions:

```sql
INSTALL httpfs; LOAD httpfs; INSTALL aws; LOAD aws;
CREATE OR REPLACE SECRET retailiq_s3 (TYPE s3, PROVIDER credential_chain, REGION 'eu-central-1');
SELECT d.display_name, SUM(f.line_value_eur) AS net_eur
FROM 's3://<BucketName>/retailiq/00c586d7649e/gold/fact_invoice_line.parquet' f
JOIN 's3://<BucketName>/retailiq/00c586d7649e/gold/dim_country.parquet' d USING (country_key)
GROUP BY 1 ORDER BY 2 DESC LIMIT 10;
```

Next steps that fit the same layout: AWS Glue crawler + Athena for SQL in the console, or Power BI reading the marts.

## Removing it

The bucket is kept if the stack is deleted (`DeletionPolicy: Retain`) so data is never lost by accident. To remove everything: empty the bucket in the S3 console (including *Show versions*), delete the bucket, then delete the stack.
