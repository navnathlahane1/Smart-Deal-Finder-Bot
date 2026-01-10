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
from .real_scraper import (
    scrape_croma_playwright,
    scrape_reliance_playwright,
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

        # Prefer per-result parsing: find result items and match title to query
        product_tokens = [t.lower() for t in product.split() if t]
        min_price = int(os.getenv("MIN_PRICE", "1000"))
        # brand-specific minimums
        brand_mins = {
            'iphone': 20000,
            'samsung': 8000,
            'oneplus': 10000,
            'pixel': 15000,
        }
        for b, v in brand_mins.items():
            if b in product_tokens:
                min_price = max(min_price, v)

        from difflib import SequenceMatcher
        min_similarity = float(os.getenv("MIN_SIMILARITY", "0.45"))

        # Amazon search results container
        results = soup.select("div.s-main-slot div.s-result-item")
        if not results:
            results = soup.select("div.s-result-item")

        for r in results:
            # title
            title_el = r.select_one("h2 a span") or r.select_one("span.a-size-medium")
            title = title_el.get_text(strip=True).lower() if title_el else r.get_text(separator=' ').lower()
            if not title:
                continue
            sim = SequenceMatcher(None, " ".join(product_tokens), title).ratio()
            has_token = any(tok in title for tok in product_tokens)
            numeric_tokens = [t for t in product_tokens if t.isdigit()]
            has_numeric_match = all(nt in title for nt in numeric_tokens) if numeric_tokens else True
            if not has_token and not has_numeric_match:
                continue
            if sim < min_similarity and not has_numeric_match:
                continue

            price_el = r.select_one("span.a-offscreen") or r.select_one("span.a-price .a-offscreen")
            if price_el and price_el.text:
                price = re.sub(r"[^\d]", "", price_el.text)
                if price:
                    val = int(price)
                    if val >= min_price:
                        if os.getenv("SCRAPER_DEBUG", "0") == "1":
                            print(f"[AMAZON] matched title='{title}' sim={sim} price={val}")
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


def scrape_croma(product):
    try:
        query = product.replace(" ", "+")
        url = f"https://www.croma.com/search/?text={query}"

        # playwright option
        if os.getenv("USE_HEADLESS", "0") == "1":
            headless = os.getenv("HEADLESS", "1") == "1"
            val = scrape_croma_playwright(product, headless=headless)
            if val:
                return val

        response = requests.get(url, headers=HEADERS, timeout=10)
        if response.status_code != 200:
            return None

        soup = BeautifulSoup(response.text, "lxml")

        # product cards
        product_tokens = [t.lower() for t in product.split() if t]
        card_selectors = ['div.product', 'div.product-list-item', 'div.cat-prod']
        price_selectors = ['span.price', 'span.product-final-price', 'span.final-price']

        min_price = int(os.getenv('MIN_PRICE', '1000'))

        for cs in card_selectors:
            for card in soup.select(cs):
                title = card.get_text(separator=' ').strip().lower()
                if not any(tok in title for tok in product_tokens):
                    continue
                for ps in price_selectors:
                    el = card.select_one(ps)
                    if el and el.text:
                        price = re.sub(r"[^\d]", "", el.text)
                        if price:
                            val = int(price)
                            if val >= min_price:
                                return val

        # fallback regex
        m = re.search(r"₹\s?([\d,]+)", response.text)
        if m:
            val = int(re.sub(r"[^\d]", "", m.group(1)))
            if val >= min_price:
                return val

        return None
    except Exception:
        return None


def scrape_reliance(product):
    try:
        query = product.replace(" ", "%20")
        url = f"https://www.reliancedigital.in/search?q={query}"

        if os.getenv("USE_HEADLESS", "0") == "1":
            headless = os.getenv("HEADLESS", "1") == "1"
            val = scrape_reliance_playwright(product, headless=headless)
            if val:
                return val

        response = requests.get(url, headers=HEADERS, timeout=10)
        if response.status_code != 200:
            return None

        soup = BeautifulSoup(response.text, "lxml")

        product_tokens = [t.lower() for t in product.split() if t]
        card_selectors = ['div.prod-name', 'div.plp__product-card', 'li.product-item']
        price_selectors = ['span.price', 'span.pdpPrice', 'div.price']

        min_price = int(os.getenv('MIN_PRICE', '1000'))

        for cs in card_selectors:
            for card in soup.select(cs):
                title = card.get_text(separator=' ').strip().lower()
                if not any(tok in title for tok in product_tokens):
                    continue
                for ps in price_selectors:
                    el = card.select_one(ps)
                    if el and el.text:
                        price = re.sub(r"[^\d]", "", el.text)
                        if price:
                            val = int(price)
                            if val >= min_price:
                                return val

        m = re.search(r"₹\s?([\d,]+)", response.text)
        if m:
            val = int(re.sub(r"[^\d]", "", m.group(1)))
            if val >= min_price:
                return val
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

    croma_price = scrape_croma(product)
    if croma_price:
        prices["Croma"] = croma_price

    reliance_price = scrape_reliance(product)
    if reliance_price:
        prices["RelianceDigital"] = reliance_price

    used_mock = False

    if not prices:
        # As a last attempt, try several relaxed query variants to improve coverage
        variants = []
        parts = [p for p in product.split() if p]
        if parts:
            variants.append(" ".join(parts))
        # remove 'price' token if present
        variants.append(" ".join([p for p in parts if p.lower() != 'price']))
        # first two words
        if len(parts) > 1:
            variants.append(" ".join(parts[:2]))
        # try joining with model forms
        variants.append(parts[0] if parts else product)

        tried = set()
        for v in variants:
            v = v.strip()
            if not v or v in tried:
                continue
            tried.add(v)
            if os.getenv("SCRAPER_DEBUG", "0") == "1":
                print(f"[SCRAPER] trying relaxed query: '{v}'")
            amazon_price = scrape_amazon(v)
            if amazon_price and "Amazon" not in prices:
                prices["Amazon"] = amazon_price
            flipkart_price = scrape_flipkart(v)
            if flipkart_price and "Flipkart" not in prices:
                prices["Flipkart"] = flipkart_price
            if prices:
                break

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
