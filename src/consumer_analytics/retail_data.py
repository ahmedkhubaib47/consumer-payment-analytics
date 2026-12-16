"""Download, load and clean the UCI Online Retail II public dataset.

Source: UCI Machine Learning Repository, "Online Retail II" (dataset 502),
transactions of a UK-based online retailer, 2009-12-01 to 2011-12-09.
https://archive.ics.uci.edu/dataset/502/online+retail+ii
Download: https://archive.ics.uci.edu/static/public/502/online+retail+ii.zip

The raw archive is never committed (``data/raw/`` is gitignored); use
``scripts/download_data.py`` to fetch it.  A cleaned cache is written to
``data/processed/`` (also gitignored) because parsing the 45 MB workbook
is slow; the cache is derived data and can be rebuilt at any time.
"""

from __future__ import annotations

import hashlib
import json
import io
import urllib.request
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

DATASET_URL = "https://archive.ics.uci.edu/dataset/502/online+retail+ii"
DOWNLOAD_URL = "https://archive.ics.uci.edu/static/public/502/online+retail+ii.zip"
ARCHIVE_NAME = "online_retail_ii.zip"
WORKBOOK_NAME = "online_retail_II.xlsx"

# Stock codes that are not merchandise: postage/carriage, fees, discounts,
# manual adjustments, samples, test products and gift vouchers.  They are
# retained in the cleaned table (flagged) but excluded from merchandise
# revenue, product rankings and basket statistics.
NON_MERCHANDISE_CODES = frozenset({
    "POST", "DOT", "C2",              # postage / dotcom postage / carriage
    "AMAZONFEE", "BANK CHARGES", "CRUK",  # channel fees and commission
    "D", "S", "PADS",                 # discount / samples / cushion pads
    "M", "m", "B", "ADJUST", "ADJUST2",   # manual / bad-debt adjustments
    "TEST001", "TEST002",             # test products
})
GIFT_VOUCHER_PREFIX = "gift_"

RAW_COLUMNS = ["Invoice", "StockCode", "Description", "Quantity",
               "InvoiceDate", "Price", "Customer ID", "Country"]


def download_dataset(raw_dir: str | Path, force: bool = False) -> Path:
    """Download the UCI archive into ``raw_dir`` (skipped if present)."""
    raw_dir = Path(raw_dir)
    raw_dir.mkdir(parents=True, exist_ok=True)
    dest = raw_dir / ARCHIVE_NAME
    if dest.exists() and not force:
        return dest
    request = urllib.request.Request(
        DOWNLOAD_URL, headers={"User-Agent": "consumer-payment-analytics/2.0"})
    with urllib.request.urlopen(request) as response:  # noqa: S310 (fixed URL)
        payload = response.read()
    if not zipfile.is_zipfile(io.BytesIO(payload)):
        raise ValueError(f"Download from {DOWNLOAD_URL} is not a zip archive")
    dest.write_bytes(payload)
    return dest


def sha256_of(path: str | Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def load_raw(archive_path: str | Path) -> pd.DataFrame:
    """Load both workbook sheets ('Year 2009-2010', 'Year 2010-2011').

    Uses the calamine engine when available (much faster on this workbook)
    and falls back to openpyxl.
    """
    archive_path = Path(archive_path)
    if archive_path.suffix == ".zip":
        with zipfile.ZipFile(archive_path) as archive:
            payload = archive.read(WORKBOOK_NAME)
        source: io.BytesIO | Path = io.BytesIO(payload)
    else:
        source = archive_path
    try:
        workbook = pd.ExcelFile(source, engine="calamine")
    except ImportError:
        if isinstance(source, io.BytesIO):
            source.seek(0)
        workbook = pd.ExcelFile(source, engine="openpyxl")
    frames = [pd.read_excel(workbook, sheet_name=sheet)
              for sheet in workbook.sheet_names]
    raw = pd.concat(frames, ignore_index=True)
    missing = [c for c in RAW_COLUMNS if c not in raw.columns]
    if missing:
        raise ValueError(f"Unexpected workbook schema, missing {missing}")
    return raw[RAW_COLUMNS]


def is_merchandise(stock_code: pd.Series) -> pd.Series:
    codes = stock_code.astype(str)
    return ~codes.isin(NON_MERCHANDISE_CODES) & ~codes.str.startswith(
        GIFT_VOUCHER_PREFIX)


def clean_transactions(raw: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Normalise raw lines and classify each one; returns (frame, audit).

    Cleaning decisions (all counted in the audit dict):
    - Exact duplicate lines are *retained* (they can be genuine repeated
      lines on one invoice) and their count is reported.
    - Cancellations are invoices prefixed ``C`` (negative quantities).
    - Merchandise sales require quantity > 0 and price > 0.
    - Negative-quantity non-cancellation lines (all priced at zero in this
      dataset) are stock adjustments, excluded from revenue.
    - Zero/negative-price merchandise lines are excluded from revenue.
    - Non-merchandise codes (postage, fees, adjustments, gift vouchers)
      are flagged and excluded from merchandise revenue.
    - Lines with a missing customer ID are retained for revenue, product
      and country analysis but excluded from customer-level analysis.
    - Missing descriptions are filled with ``UNKNOWN``.
    """
    df = pd.DataFrame({
        "invoice": raw["Invoice"].astype(str).str.strip(),
        "stock_code": raw["StockCode"].astype(str).str.strip(),
        "description": raw["Description"].astype("string").str.strip(),
        "quantity": pd.to_numeric(raw["Quantity"], errors="coerce"),
        "invoice_date": pd.to_datetime(raw["InvoiceDate"], errors="coerce"),
        "price_gbp": pd.to_numeric(raw["Price"], errors="coerce"),
        "customer_id": pd.to_numeric(raw["Customer ID"], errors="coerce"),
        "country": raw["Country"].astype("string").str.strip(),
    })
    audit: dict = {"raw_rows": int(len(df))}
    audit["exact_duplicate_rows_retained"] = int(df.duplicated().sum())
    audit["missing_customer_id_rows"] = int(df["customer_id"].isna().sum())
    audit["missing_description_rows"] = int(df["description"].isna().sum())
    audit["unparseable_date_rows"] = int(df["invoice_date"].isna().sum())
    df["description"] = df["description"].fillna("UNKNOWN")
    df["country"] = df["country"].fillna("Unknown")
    df["customer_id"] = df["customer_id"].astype("Int64")
    df["is_cancellation"] = df["invoice"].str.startswith("C")
    df["is_merchandise"] = is_merchandise(df["stock_code"])
    df["line_revenue_gbp"] = (df["quantity"] * df["price_gbp"]).round(2)

    df["line_type"] = np.select(
        [~df["is_merchandise"],
         df["is_cancellation"],
         (df["quantity"] > 0) & (df["price_gbp"] > 0),
         df["quantity"] < 0],
        ["non_merchandise", "cancellation", "sale", "stock_adjustment"],
        default="zero_price")
    counts = df["line_type"].value_counts()
    audit["line_type_counts"] = {k: int(counts.get(k, 0)) for k in
                                 ("sale", "cancellation", "stock_adjustment",
                                  "zero_price", "non_merchandise")}
    audit["cancellation_invoice_rows"] = int(df["is_cancellation"].sum())
    audit["negative_quantity_rows"] = int((df["quantity"] < 0).sum())
    audit["non_positive_price_rows"] = int((df["price_gbp"] <= 0).sum())
    audit["date_min"] = str(df["invoice_date"].min())
    audit["date_max"] = str(df["invoice_date"].max())
    return df, audit


def sales_lines(clean: pd.DataFrame) -> pd.DataFrame:
    """Merchandise sale lines (the basis for most analyses)."""
    return clean.loc[clean["line_type"] == "sale"].copy()


def identified_sales(clean: pd.DataFrame) -> pd.DataFrame:
    """Merchandise sale lines with a known customer (RFM/cohort basis)."""
    sales = sales_lines(clean)
    return sales.loc[sales["customer_id"].notna()].copy()


def cache_path(processed_dir: str | Path) -> Path:
    return Path(processed_dir) / "online_retail_ii_clean.csv.gz"


def load_or_build(raw_dir: str | Path, processed_dir: str | Path,
                  rebuild: bool = False) -> tuple[pd.DataFrame, dict]:
    """Return cleaned transactions, using the processed cache if present."""
    cache = cache_path(processed_dir)
    audit_file = Path(processed_dir) / "cleaning_audit.json"
    if cache.exists() and not rebuild:
        clean = pd.read_csv(cache, parse_dates=["invoice_date"],
                            dtype={"invoice": str, "stock_code": str,
                                   "customer_id": "Int64"})
        if audit_file.exists():
            audit = json.loads(audit_file.read_text(encoding="utf-8"))
        else:
            audit = _audit_from_clean(clean)
        audit["source"] = DOWNLOAD_URL
        return clean, audit
    archive = download_dataset(raw_dir)
    raw = load_raw(archive)
    clean, audit = clean_transactions(raw)
    audit["source"] = DOWNLOAD_URL
    audit["archive_sha256"] = sha256_of(archive)
    cache.parent.mkdir(parents=True, exist_ok=True)
    clean.to_csv(cache, index=False, compression="gzip")
    audit_file.write_text(json.dumps(audit, indent=2) + "\n", encoding="utf-8")
    return clean, audit


def _audit_from_clean(clean: pd.DataFrame) -> dict:
    """Recompute the cleaning audit from a cached cleaned table."""
    counts = clean["line_type"].value_counts()
    return {
        "raw_rows": int(len(clean)),
        "exact_duplicate_rows_retained": int(clean.duplicated(
            subset=["invoice", "stock_code", "description", "quantity",
                    "invoice_date", "price_gbp", "customer_id",
                    "country"]).sum()),
        "missing_customer_id_rows": int(clean["customer_id"].isna().sum()),
        "missing_description_rows": int(
            (clean["description"] == "UNKNOWN").sum()),
        "unparseable_date_rows": int(clean["invoice_date"].isna().sum()),
        "line_type_counts": {k: int(counts.get(k, 0)) for k in
                             ("sale", "cancellation", "stock_adjustment",
                              "zero_price", "non_merchandise")},
        "cancellation_invoice_rows": int(clean["is_cancellation"].sum()),
        "negative_quantity_rows": int((clean["quantity"] < 0).sum()),
        "non_positive_price_rows": int((clean["price_gbp"] <= 0).sum()),
        "date_min": str(clean["invoice_date"].min()),
        "date_max": str(clean["invoice_date"].max()),
    }
