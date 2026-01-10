"""
Real-time scraper using Playwright (headless browser).

This module is optional — it is only used when `USE_HEADLESS=1` is set.
It requires `playwright` to be installed and browsers to be installed via
`playwright install --with-deps` (see `scripts/setup_playwright.sh`).
"""
from typing import Optional
import os
import re

try:
    from playwright.sync_api import sync_playwright
except Exception:
    sync_playwright = None


def _extract_digits(text: str) -> Optional[int]:
    if not text:
        return None
    digits = re.sub(r"[^\d]", "", text)
    return int(digits) if digits else None


def scrape_amazon_playwright(product: str, headless: bool = True) -> Optional[int]:
    if sync_playwright is None:
        return None

    query = product.replace(" ", "+")
    url = f"https://www.amazon.in/s?k={query}"

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=headless)
        page = browser.new_page()
        try:
            page.goto(url, timeout=15000)
            # wait for typical price selector
            page.wait_for_selector('span.a-price-whole', timeout=8000)
            el = page.query_selector('span.a-price-whole')
            text = el.inner_text() if el else None
            return _extract_digits(text)
        except Exception:
            return None
        finally:
            browser.close()


def scrape_flipkart_playwright(product: str, headless: bool = True) -> Optional[int]:
    if sync_playwright is None:
        return None

    query = product.replace(" ", "%20")
    url = f"https://www.flipkart.com/search?q={query}"

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=headless)
        page = browser.new_page()
        try:
            page.goto(url, timeout=15000)
            page.wait_for_selector('div._30jeq3', timeout=8000)
            el = page.query_selector('div._30jeq3')
            text = el.inner_text() if el else None
            return _extract_digits(text)
        except Exception:
            return None
        finally:
            browser.close()
