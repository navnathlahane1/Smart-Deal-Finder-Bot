"""
Database Manager
Stores price history
"""

import sqlite3
from datetime import datetime

DB_NAME = "deals.db"

def init_db():
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()

    c.execute("""
    CREATE TABLE IF NOT EXISTS price_history (
        product TEXT,
        platform TEXT,
        price INTEGER,
        url TEXT,
        date TEXT
    )
    """)

    conn.commit()
    conn.close()

    # ensure older databases get migrated
    ensure_db_schema()


def ensure_db_schema():
    """Ensure database has the `url` column in `price_history`.

    This is a safe, idempotent migration: if the column exists nothing is changed.
    """
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    try:
        c.execute("PRAGMA table_info(price_history)")
        cols = [row[1] for row in c.fetchall()]
        if 'url' not in cols:
            # add column with NULL default
            c.execute("ALTER TABLE price_history ADD COLUMN url TEXT")
            conn.commit()
    finally:
        conn.close()

def save_price(product, platform, price, url=None):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()

    c.execute(
        "INSERT INTO price_history VALUES (?, ?, ?, ?, ?)",
        (product, platform, price, url, datetime.now().strftime("%Y-%m-%d"))
    )

    conn.commit()
    conn.close()

def fetch_price_history(product):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()

    c.execute(
        "SELECT platform, price, date FROM price_history WHERE product = ?",
        (product,)
    )

    rows = c.fetchall()
    conn.close()
    return rows
