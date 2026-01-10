"""
Database Manager
Stores best deal
"""

import sqlite3

def init_db():
    conn = sqlite3.connect("deals.db")
    c = conn.cursor()
    c.execute("""
    CREATE TABLE IF NOT EXISTS deals (
        product TEXT,
        platform TEXT,
        price INTEGER
    )
    """)
    conn.commit()
    conn.close()

def save_deal(product, platform, price):
    conn = sqlite3.connect("deals.db")
    c = conn.cursor()
    c.execute("INSERT INTO deals VALUES (?, ?, ?)",
              (product, platform, price))
    conn.commit()
    conn.close()
