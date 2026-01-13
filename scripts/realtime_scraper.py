#!/usr/bin/env python3
"""
Real-time price poller.

Usage examples:
  # use mock prices for local testing
  USE_MOCK_PRICES=1 python3 scripts/realtime_scraper.py "iphone 14" --interval 10

  # use headless Playwright scraping
  USE_HEADLESS=1 HEADLESS=1 python3 scripts/realtime_scraper.py "iphone 14" --interval 30

The script saves every observed price into the DB via `save_price` and
prints updates when the best price changes (or every poll if you prefer).
"""
import argparse
import time
import os
import sys
from datetime import datetime

# make `src` package importable when running this script from the repo root
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
SRC = os.path.join(ROOT, 'src')
if SRC not in sys.path:
    sys.path.insert(0, SRC)

from scraper.scraper import fetch_prices
from ml.price_model import find_best_deal
from database.db_manager import init_db, save_price


def poll(product: str, interval: int, always_print: bool = False):
    init_db()
    last_best = None
    try:
        while True:
            try:
                result = fetch_prices(product)
            except Exception as e:
                print(f"[{datetime.now()}] Error fetching prices: {e}")
                time.sleep(interval)
                continue

            # normalize result shape
            if isinstance(result, tuple) and len(result) == 2:
                prices, used_mock = result
            else:
                prices, used_mock = result, False

            if not prices:
                print(f"[{datetime.now()}] No prices found.")
                time.sleep(interval)
                continue

            platform, price = find_best_deal(prices)
            # persist
            save_price(product, platform, price)

            now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            changed = (last_best is None) or (price != last_best)
            if changed or always_print:
                mock_note = " (mock)" if used_mock else ""
                print(f"[{now}] Best: {platform} ₹{price}{mock_note}")
            last_best = price

            time.sleep(interval)
    except KeyboardInterrupt:
        print("\nStopped polling.")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("product", help="Product name to search (quotes if contains spaces)")
    p.add_argument("--interval", type=int, default=60, help="Polling interval in seconds")
    p.add_argument("--always-print", action="store_true", help="Print every poll, not only changes")
    args = p.parse_args()

    poll(args.product, args.interval, always_print=args.always_print)


if __name__ == "__main__":
    main()
