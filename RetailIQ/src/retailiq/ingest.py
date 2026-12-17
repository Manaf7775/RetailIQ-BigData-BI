"""Bronze access: verify, optionally download, and read sources without modifying them."""
from __future__ import annotations

import hashlib
import io
import json
import logging
import zipfile
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

from . import config

log = logging.getLogger("retailiq.ingest")


class SourceError(RuntimeError):
    """Raised when a Bronze source is missing, changed or malformed."""


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def download(url: str, path: Path) -> None:
    """Online refresh route. Only used with --download-missing; never overwrites."""
    import requests  # imported lazily so offline runs do not need it

    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".part")
    log.info("Downloading %s -> %s", url, path)
    with requests.get(url, stream=True, timeout=180) as r:
        r.raise_for_status()
        with tmp.open("wb") as out:
            for chunk in r.iter_content(1 << 20):
                out.write(chunk)
    tmp.replace(path)


def verify_bronze(download_missing: bool = False, accept_new_source: bool = False) -> list[dict]:
    """Check both Bronze files exist and match the pinned snapshot hashes."""
    manifest = []
    for provider, url, path in [
        ("UCI Online Retail II", config.RETAIL_URL, config.RETAIL_ZIP),
        ("ECB EXR.D.GBP.EUR.SP00.A", config.ECB_URL, config.ECB_CSV),
    ]:
        if not path.exists():
            if not download_missing:
                raise SourceError(
                    f"Missing Bronze file {path.relative_to(config.ROOT)}. Copy the supplied file "
                    "into place, or rerun with --download-missing to fetch it online."
                )
            download(url, path)
        digest = sha256(path)
        expected = config.EXPECTED_SHA256.get(path.name)
        status = "matches pinned snapshot" if digest == expected else "DIFFERS from pinned snapshot"
        if digest != expected and not accept_new_source:
            raise SourceError(
                f"{path.name} hash {digest[:12]}... differs from the pinned snapshot {expected[:12]}... "
                "Results would not be comparable. Rerun with --accept-new-source to build from the new file."
            )
        manifest.append({
            "provider": provider,
            "url": url,
            "path": path.relative_to(config.ROOT).as_posix(),
            "bytes": path.stat().st_size,
            "sha256": digest,
            "pinned_status": status,
            "note": "File modification time does not establish retrieval time.",
        })
        log.info("Bronze %s: %s bytes, sha256 %s (%s)", path.name, path.stat().st_size, digest[:16], status)
    return manifest


def read_workbook(zip_path: Path = config.RETAIL_ZIP) -> tuple[pd.DataFrame, dict]:
    """Read both worksheets straight from the ZIP (Bronze stays unchanged).

    Cells keep their original Python types (float, str, datetime). Empty cells
    become None. Each row carries its physical coordinates: sheet and 1-based
    Excel row number (header is row 1).
    """
    from python_calamine import CalamineWorkbook

    with zipfile.ZipFile(zip_path) as z:
        members = [n for n in z.namelist() if n.lower().endswith(".xlsx")]
        if len(members) != 1:
            raise SourceError(f"Expected one .xlsx in {zip_path.name}, found {members}")
        info = z.getinfo(members[0])
        data = z.read(members[0])
    wb = CalamineWorkbook.from_filelike(io.BytesIO(data))
    frames = []
    meta = {"workbook_member": members[0], "workbook_bytes": info.file_size,
            "workbook_sha256": hashlib.sha256(data).hexdigest(), "sheets": {}}
    for sheet in wb.sheet_names:
        rows = wb.get_sheet_by_name(sheet).to_python(skip_empty_area=False)
        header, body = rows[0], rows[1:]
        if list(header) != config.SOURCE_FIELDS:
            raise SourceError(f"Unexpected header in sheet {sheet!r}: {header}")
        df = pd.DataFrame(body, columns=header, dtype=object)
        df = df.replace({"": None})
        df.insert(0, "source_row", np.arange(2, len(df) + 2, dtype="int64"))
        df.insert(0, "source_sheet", sheet)
        frames.append(df)
        meta["sheets"][sheet] = {"rows": len(df)}
        log.info("Read sheet %r: %s rows", sheet, len(df))
    raw = pd.concat(frames, ignore_index=True)
    return raw, meta


def _code_to_str(v):
    if v is None:
        return None
    if isinstance(v, float):
        if np.isnan(v):
            return None
        return str(int(v)) if v.is_integer() else repr(v)
    return str(v).strip() or None


def type_raw(raw: pd.DataFrame) -> pd.DataFrame:
    """Convert original cells to typed Silver columns. Lineage columns are kept."""
    out = pd.DataFrame({
        "source_sheet": raw["source_sheet"].astype("string"),
        "source_row": raw["source_row"].astype("int64"),
    })
    out["line_id"] = out["source_sheet"] + "|" + out["source_row"].astype("string")
    out["invoice"] = raw["Invoice"].map(_code_to_str).astype("string")
    out["invoice_prefix"] = out["invoice"].str.extract(r"^([A-Za-z]+)", expand=False).str.upper().fillna("")
    out["stock_code"] = raw["StockCode"].map(_code_to_str).astype("string")
    desc = raw["Description"].map(lambda v: None if v is None else (_code_to_str(v) if isinstance(v, float) else str(v).strip() or None))
    out["description"] = desc.astype("string")
    qty = pd.to_numeric(raw["Quantity"], errors="coerce")
    out["quantity_raw"] = qty.astype("float64")
    out["quantity"] = qty.where(qty.notna() & (qty % 1 == 0)).astype("Int64")
    out["invoice_ts"] = pd.to_datetime(raw["InvoiceDate"], errors="coerce")
    price = pd.to_numeric(raw["Price"], errors="coerce").astype("float64")
    out["unit_price_gbp"] = price
    # Prices in this source are exact multiples of 0.001 GBP; keep an exact integer
    # representation so GBP line values carry no floating-point error.
    milli = np.round(price * 1000)
    out["unit_price_milli_gbp"] = pd.array(np.where(np.isfinite(milli), milli, np.nan)).astype("Int64")
    out["customer_id"] = pd.to_numeric(raw["Customer ID"], errors="coerce").astype("Int64")
    out["country"] = raw["Country"].map(lambda v: None if v is None else str(v).strip() or None).astype("string")
    return out


def read_ecb(path: Path = config.ECB_CSV) -> pd.DataFrame:
    df = pd.read_csv(path, dtype=str, keep_default_na=False, na_values=[""])
    required = {"KEY", "CURRENCY", "CURRENCY_DENOM", "TIME_PERIOD", "OBS_VALUE", "UNIT", "UNIT_MULT", "FREQ"}
    missing = required - set(df.columns)
    if missing:
        raise SourceError(f"ECB CSV lacks columns {sorted(missing)}")
    return df


def write_manifest(manifest: list[dict], meta: dict, path: Path) -> None:
    payload = {"generated_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
               "bronze_files": manifest, "workbook": meta}
    path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
