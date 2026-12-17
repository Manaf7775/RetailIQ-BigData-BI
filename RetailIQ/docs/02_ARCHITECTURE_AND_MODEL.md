# Architecture and dimensional model

## Architecture (deployed components only, plus labelled proposals)

```mermaid
flowchart LR
  subgraph Bronze["Bronze (read-only, SHA-256 pinned)"]
    A[UCI ZIP / XLSX]
    B[ECB CSV]
  end
  subgraph Silver["Silver (validated, typed)"]
    C[invoice_lines.parquet<br/>sheet + row lineage, FX, EUR]
    D[fx_rates.parquet]
    Q[quarantine: retail_rejected,<br/>overlap_excluded, fx_rejected]
  end
  subgraph Gold["Gold (star schema + marts)"]
    F[fact_invoice_line]
    G[dim_date / dim_country /<br/>dim_product / dim_customer]
    M[mart_market_month<br/>mart_credit_drivers]
  end
  A --> C
  A --> Q
  B --> D
  B --> Q
  C --> F
  D --> C
  F --> M
  G --> M
  M --> H[Offline HTML dashboard]
  F --> P[Power BI kit - not validated]
  C --> X[Independent DuckDB check]
  X -. compares .-> M
  F --> S[(AWS S3 bucket: private, encrypted,<br/>versioned - eu-central-1, verified)]
  M --> S
  F -.-> L[[Proposed: Delta/Iceberg table format]]
  H -.-> K[[Proposed: scheduled cloud run]]
```

Solid arrows = built and run in this project. Dotted boxes = proposed extensions, not deployed.

**Entry point.** `python run_pipeline.py` (Windows: `.\run.ps1`) runs: verify Bronze hashes → read the workbook straight from the ZIP → type fields → detect cross-sheet overlap → apply validation rules → validate ECB rates → as-of join → write Silver and quarantine → build Gold and marts → integrity checks → independent SQL check → dashboard → reconciliation. All outputs are written to `.build_staging/` and swapped into `data/silver`, `data/gold`, `data/quarantine` and `reports/pipeline` only after every check passes; a failure keeps the previous outputs.

**Storage choices.** Parquet with zstd compression gives column pruning (the Spark plan reads 4 of 15 fact columns) and small files (Gold fact 12 MB vs a 45.6 MB workbook). The data are not partitioned: at one million rows, partitioning by month would create dozens of small files (the small-files problem) for no scan benefit. Plain Parquet has no ACID transactions, time travel or concurrent writers; a table format such as Delta Lake or Iceberg would add them if several jobs wrote at once.

**Cloud storage (AWS S3).** `cloud/s3_sync.py` publishes each verified Gold build to `s3://<bucket>/retailiq/<build-id>/gold/` with a manifest of SHA-256 hashes, then downloads every object again, checks hashes and encryption, and recomputes the KPIs from the cloud copy (they must equal the local results within €0.01). The bucket comes from a CloudFormation template (`cloud/retailiq_s3_bucket.yaml`): all public access blocked, AES-256 encryption at rest, HTTPS-only policy, versioning, and a least-privilege upload policy. Only Gold goes to the cloud by default, without `dim_customer` and without the `customer_key` column. Status: deployed on 17 Dec 2026 to a bucket in `eu-central-1` (Frankfurt) and verified; the KPIs recomputed from the S3 copy equal the local build (net €22,045,266.66; `reports/cloud/s3_verification_aws_2026-12-17.json`). The upload ran from AWS CloudShell under the account owner's session; scheduled runs should use the template's least-privilege policy.

## Star schema

```mermaid
erDiagram
  DIM_DATE ||--o{ FACT_INVOICE_LINE : "date_key (1:N)"
  DIM_COUNTRY ||--o{ FACT_INVOICE_LINE : "country_key (1:N)"
  DIM_PRODUCT ||--o{ FACT_INVOICE_LINE : "product_key (1:N)"
  DIM_CUSTOMER ||--o{ FACT_INVOICE_LINE : "customer_key (1:N), 0 = unknown"
  FACT_INVOICE_LINE {
    string line_id PK "sheet|row"
    string invoice "degenerate dimension"
    int date_key FK
    bigint country_key FK
    bigint product_key FK
    bigint customer_key FK
    bigint quantity
    double unit_price_gbp
    bigint line_value_milli_gbp
    double gbp_per_eur
    double line_value_eur
  }
  DIM_DATE { int date_key PK  date date  string month  bool month_is_complete }
  DIM_COUNTRY { bigint country_key PK  string country_label  string display_name }
  DIM_PRODUCT { bigint product_key PK  string stock_code  string description  string line_type }
  DIM_CUSTOMER { bigint customer_key PK  bigint customer_id  bool is_unknown }
```

* **Business process:** invoice booking. **Grain:** one retained, validated source invoice line (`line_id` = sheet + row), after the overlap policy. 1,044,842 rows.
* **Measures:** quantity, price and GBP value are additive across all dimensions; EUR value is additive; credit share is non-additive (computed as a ratio of sums); positive invoices is a distinct count (semi-additive: it sums across market-months only because no invoice spans two, checked every build).
* **Unknown member:** customer key 0 keeps the 23% of lines without a customer ID in every total.
* **Keys:** deterministic 48-bit hashes of the natural key, so keys survive refreshes and new snapshots; collision-checked. Date key is `YYYYMMDD`.
* **Changing dimensions:** product description and country label are Type 1 (current/representative value). Type 2 history is not needed for the question; it would require versioned keys with valid-from/valid-to dates.
* **Marts:** `mart_market_month` (one row per observed country and month, 594 rows) feeds the dashboard and supports market and month filters only; `mart_credit_drivers` (country × line type, 90 rows). Product or customer filters need the full star schema (the Power BI kit uses it).

**Dimensions available to each visual.** Dashboard: market and month (from the mart). Power BI kit: market, month, complete-month flag, line type and product (from the star schema). Customer attributes are deliberately not exposed.
