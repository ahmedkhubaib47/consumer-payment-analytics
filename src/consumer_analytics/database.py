"""SQLite database build for the synthetic consumer analytics dataset."""

from __future__ import annotations

import sqlite3
from pathlib import Path

import pandas as pd

SCHEMA = """
CREATE TABLE customers (
    customer_id   TEXT PRIMARY KEY,
    customer_type TEXT NOT NULL,
    region        TEXT NOT NULL,
    signup_date   TEXT NOT NULL,
    activity_rate REAL NOT NULL
);
CREATE TABLE products (
    product_id     TEXT PRIMARY KEY,
    category       TEXT NOT NULL,
    unit_price_pkr REAL NOT NULL
);
CREATE TABLE transactions (
    transaction_id   TEXT PRIMARY KEY,
    customer_id      TEXT NOT NULL REFERENCES customers(customer_id),
    product_id       TEXT NOT NULL REFERENCES products(product_id),
    transaction_date TEXT NOT NULL,
    quantity         INTEGER NOT NULL,
    amount_pkr       REAL NOT NULL,
    payment_method   TEXT NOT NULL,
    is_return        INTEGER NOT NULL
);
CREATE TABLE ledger (
    ledger_id      TEXT PRIMARY KEY,
    transaction_id TEXT NOT NULL,
    booking_date   TEXT NOT NULL,
    payment_method TEXT NOT NULL,
    amount_pkr     REAL NOT NULL
);
CREATE TABLE settlement (
    settlement_ref  TEXT PRIMARY KEY,
    transaction_id  TEXT NOT NULL,
    payment_method  TEXT NOT NULL,
    amount_pkr      REAL NOT NULL,
    settlement_date TEXT NOT NULL
);
CREATE INDEX idx_txn_customer ON transactions(customer_id);
CREATE INDEX idx_txn_date ON transactions(transaction_date);
CREATE INDEX idx_txn_payment ON transactions(payment_method);
"""


def build_database(tables: dict[str, pd.DataFrame], db_path: str | Path) -> Path:
    """Create (or replace) the SQLite database and load all tables."""
    db_path = Path(db_path)
    db_path.parent.mkdir(parents=True, exist_ok=True)
    if db_path.exists():
        db_path.unlink()
    with sqlite3.connect(db_path) as conn:
        conn.executescript(SCHEMA)
        for name in ("customers", "products", "transactions", "ledger", "settlement"):
            frame = tables[name].copy()
            for col in frame.columns:
                if frame[col].dtype == object:
                    frame[col] = frame[col].astype(str)
            frame.to_sql(name, conn, if_exists="append", index=False)
        conn.commit()
    return db_path


def connect(db_path: str | Path) -> sqlite3.Connection:
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn
