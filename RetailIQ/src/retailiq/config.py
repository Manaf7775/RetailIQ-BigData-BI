"""Central configuration for the RetailIQ pipeline.

All paths are relative to the project root so the same code runs on Windows
PowerShell and POSIX shells.
"""
from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data"
BRONZE = DATA / "bronze"
REPORTS = ROOT / "reports"
LOGS = REPORTS / "logs"

RETAIL_ZIP = BRONZE / "retail" / "online_retail_II.zip"
ECB_CSV = BRONZE / "ecb" / "gbp_eur_daily.csv"

RETAIL_URL = "https://archive.ics.uci.edu/static/public/502/online+retail+ii.zip"
ECB_URL = (
    "https://data-api.ecb.europa.eu/service/data/EXR/D.GBP.EUR.SP00.A"
    "?startPeriod=2009-11-25&endPeriod=2011-12-09&format=csvdata"
)

# SHA-256 of the supplied Bronze snapshot (verified against the original
# reports/source_manifest.json on 17 Dec 2026). A different file stops the run
# unless --accept-new-source is given, so a silent source change cannot alter results.
EXPECTED_SHA256 = {
    "online_retail_II.zip": "572e36277c2390fbfde10664750731e0a86f55e33470d91919085f0408e67bfb",
    "gbp_eur_daily.csv": "0eca73ec0904292b53b71561208ed0dd1039b37eab45d4cd517baa3a91767fc1",
}

SOURCE_FIELDS = [
    "Invoice", "StockCode", "Description", "Quantity",
    "InvoiceDate", "Price", "Customer ID", "Country",
]

# Overlap policy: when two worksheets cover the same dates, the sheet whose
# Dec-Nov reporting year starts in that December is authoritative. The
# workbook's later sheet ("Year 2010-2011") therefore owns 1-9 Dec 2010.
SHEET_PRECEDENCE = ["Year 2010-2011", "Year 2009-2010"]  # first = retained

# ECB series expectations
ECB_SERIES_KEY = "EXR.D.GBP.EUR.SP00.A"
ECB_CURRENCY = "GBP"          # numerator: pounds
ECB_CURRENCY_DENOM = "EUR"    # per one euro
FX_TOLERANCE_DAYS = 7
# ECB reference rates are published around 14:15 CET, i.e. 13:15 UK local time.
ECB_PUBLICATION_UK_TIME = "13:15"

# Stock codes that are not merchandise (service, fee, adjustment and test lines).
LINE_TYPE_RULES = [
    ("postage_carriage", {"POST", "DOT", "C2"}),
    ("fees_charges", {"AMAZONFEE", "BANK CHARGES", "CRUK"}),
    ("discount", {"D"}),
    ("manual", {"M", "m"}),
    ("adjustment", {"ADJUST", "ADJUST2", "B"}),
    ("samples", {"S"}),
]
LINE_TYPE_PREFIX_RULES = [
    ("test", "TEST"),
    ("gift_voucher", "GIFT"),
]

NON_SPECIFIC_COUNTRY_LABELS = {"Unspecified", "European Community"}
COUNTRY_DISPLAY = {"EIRE": "Ireland (EIRE)", "RSA": "South Africa (RSA)", "USA": "United States (USA)"}

SMALL_MARKET_GROSS_EUR = 10_000  # below this gross base, credit shares are flagged as unstable
