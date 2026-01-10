"""
Advanced Web Scraper Module
Scrapes real product prices from e-commerce search pages
Academic use only
"""

import requests
from bs4 import BeautifulSoup
import re
import os
import time
from .real_scraper import (
    scrape_amazon_playwright,
    scrape_flipkart_playwright,
)

HEADERS = {
    "User-Agent": 
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/120.0 Safari/537.36"
}

def scrape_amazon(product):
    try:
        query = product.replace(" ", "+")
        url = f"https://www.amazon.in/s?k={query}"
        # if enabled, prefer headless browser scraping to render JS-heavy pages
        if os.getenv("USE_HEADLESS", "0") == "1":
            headless = os.getenv("HEADLESS", "1") == "1"
            val = scrape_amazon_playwright(product, headless=headless)
            if val:
                return val

        # simple retry to avoid transient network issues
        for _ in range(2):
            response = requests.get(url, headers=HEADERS, timeout=10)
            if response.status_code == 200 and response.text:
                break
            time.sleep(1)

        if response.status_code != 200:
            return None

        soup = BeautifulSoup(response.text, "lxml")

        # Try multiple common selectors for Amazon prices
        selectors = [
            "span.a-price-whole",
            "span.a-offscreen",
            "span.a-size-medium.a-color-price",
            "span.a-price span.a-offscreen",
        ]
        for sel in selectors:
            price_tag = soup.select_one(sel)
            if price_tag and price_tag.text:
                price = re.sub(r"[^\d]", "", price_tag.text)
                if price:
                    return int(price)

        # fallback: look for currency symbol and digits anywhere
        text = soup.get_text()
        m = re.search(r"₹\s?([\d,]+)", text)
        if m:
            price = re.sub(r"[^\d]", "", m.group(1))
            return int(price)

        # debug: optionally save HTML for inspection
        if os.getenv("SCRAPER_DEBUG", "0") == "1":
            fname = f"/tmp/amazon_{query}.html"
            with open(fname, "w", encoding="utf-8") as f:
                f.write(response.text)
        return None
    except Exception:
        return None

def scrape_flipkart(product):
    try:
        query = product.replace(" ", "%20")
        url = f"https://www.flipkart.com/search?q={query}"
        if os.getenv("USE_HEADLESS", "0") == "1":
            headless = os.getenv("HEADLESS", "1") == "1"
            val = scrape_flipkart_playwright(product, headless=headless)
            if val:
                return val

        for _ in range(2):
            response = requests.get(url, headers=HEADERS, timeout=10)
            if response.status_code == 200 and response.text:
                break
            time.sleep(1)

        if response.status_code != 200:
            return None

        soup = BeautifulSoup(response.text, "lxml")

        # Try to locate product cards and extract price from the most relevant card
        min_price = int(os.getenv("MIN_PRICE", "1000"))
        # brand-specific minimums to avoid obviously false low prices
        brand_mins = {
            'iphone': 20000,
            'samsung': 8000,
            'oneplus': 10000,
            'pixel': 15000,
        }
        brand_min = None
        for b, v in brand_mins.items():
            if b in product_tokens:
                brand_min = v
                break
        if brand_min:
            min_price = max(min_price, brand_min)
        product_tokens = [t.lower() for t in product.split() if t]

        container_selectors = [
            'div._1AtVbE',
            'div._13oc-S',
            'div._2kHMtA',
            'div._3pLy-4',
        ]

        price_selectors = ['div._30jeq3', 'div._25b18c', 'div._1vC4OE', 'div._3I9_wc']

        from difflib import SequenceMatcher

        min_similarity = float(os.getenv("MIN_SIMILARITY", "0.45"))

        for cont_sel in container_selectors:
            for card in soup.select(cont_sel):
                title = "" 
                try:
                    # attempt to get a product title inside the card
                    title_el = card.select_one('a') or card.select_one('h2') or card.select_one('h3')
                    title = title_el.get_text(separator=' ').strip().lower() if title_el else card.get_text(separator=' ').strip().lower()
                except Exception:
                    title = card.get_text(separator=' ').strip().lower()

                if not title:
                    continue

                # compute similarity between query and card title
                sim = SequenceMatcher(None, " ".join(product_tokens), title).ratio()

                # require token presence or numeric token match
                numeric_tokens = [t for t in product_tokens if t.isdigit()]
                has_numeric_match = all(nt in title for nt in numeric_tokens) if numeric_tokens else True

                has_token = any(tok in title for tok in product_tokens)

                if not has_token and not has_numeric_match:
                    continue

                if sim < min_similarity and not has_numeric_match:
                    # not similar enough
                    continue

                # look for price inside this card
                for ps in price_selectors:
                    price_tag = card.select_one(ps)
                    if price_tag and price_tag.text:
                        price = re.sub(r"[^\d]", "", price_tag.text)
                        if price:
                            val = int(price)
                            if val >= min_price:
                                if os.getenv("SCRAPER_DEBUG", "0") == "1":
                                    print(f"[SCRAPER] matched card title='{title}' sim={sim} price={val}")
                                return val

        # fallback: global regex but enforce min_price
        text = soup.get_text()
        m = re.search(r"₹\s?([\d,]+)", text)
        if m:
            price = re.sub(r"[^\d]", "", m.group(1))
            if price:
                val = int(price)
                if val >= min_price:
                    return val

        if os.getenv("SCRAPER_DEBUG", "0") == "1":
            fname = f"/tmp/flipkart_{query}.html"
            with open(fname, "w", encoding="utf-8") as f:
                f.write(response.text)
        return None
    except Exception:
        return None

def fetch_prices(product):
    prices = {}

    amazon_price = scrape_amazon(product)
    if amazon_price:
        prices["Amazon"] = amazon_price

    flipkart_price = scrape_flipkart(product)
    if flipkart_price:
        prices["Flipkart"] = flipkart_price

    used_mock = False

    if not prices:
        # As a last attempt, try a relaxed query (first two words)
        parts = product.split()
        if len(parts) > 1:
            relaxed = " ".join(parts[:2])
            amazon_price = scrape_amazon(relaxed)
            if amazon_price:
                prices["Amazon"] = amazon_price
            flipkart_price = scrape_flipkart(relaxed)
            if flipkart_price:
                prices["Flipkart"] = flipkart_price

    if not prices:
        # If running in a development environment, allow a mock fallback
        if os.getenv("USE_MOCK_PRICES", "0") == "1":
            # provide deterministic mock prices for offline/dev usage
            prices = {"Amazon": 49999, "Flipkart": 47999}
            used_mock = True
        else:
            # return empty prices with flag so caller can decide how to proceed
            return {}, False

    return prices, used_mock
