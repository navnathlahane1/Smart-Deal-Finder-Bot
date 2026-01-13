"""
Real-time scraper using Playwright (headless browser).

This module is optional — it is only used when `USE_HEADLESS=1` is set.
It requires `playwright` to be installed and browsers to be installed via
`playwright install --with-deps` (see `scripts/setup_playwright.sh`).
"""
from typing import Optional
import os
import re
import logging


# configure logger for scraper modules; debug mode enabled via SCRAPER_DEBUG=1
logger = logging.getLogger(__name__)
if os.getenv('SCRAPER_DEBUG', '0') == '1':
    logging.basicConfig(level=logging.DEBUG)
else:
    logging.basicConfig(level=logging.INFO)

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
            # Try multiple selectors to account for different page structures
            sels = [
                'span.a-price-whole',
                'span.a-offscreen',
                'span.a-price span.a-offscreen',
            ]
            for s in sels:
                try:
                    page.wait_for_selector(s, timeout=4000)
                    el = page.query_selector(s)
                    text = el.inner_text() if el else None
                    val = _extract_digits(text)
                    if val:
                        # basic sanity: ensure price isn't unreasonably low
                        min_price = int(os.getenv('MIN_PRICE', '1000'))
                        # brand-specific minimums
                        product_tokens = [t.lower() for t in product.split() if t]
                        brand_mins = {
                            'iphone': 20000,
                            'samsung': 8000,
                            'oneplus': 10000,
                            'pixel': 15000,
                        }
                        for b, v in brand_mins.items():
                            if b in product_tokens:
                                min_price = max(min_price, v)
                                break
                        if val >= min_price:
                            return val
                except Exception:
                    continue

            # fallback: inspect product cards and match title similarity
            from difflib import SequenceMatcher
            product_tokens = [t.lower() for t in product.split() if t]
            min_similarity = float(os.getenv('MIN_SIMILARITY', '0.45'))
            card_selectors = ['div._1AtVbE', 'div._13oc-S', 'div._2kHMtA']
            price_selectors = ['div._30jeq3', 'div._25b18c', 'div._1vC4OE']
            for cs in card_selectors:
                cards = page.query_selector_all(cs)
                for card in cards:
                    try:
                        title = card.inner_text().lower()
                    except Exception:
                        continue
                    if not title:
                        continue
                    sim = SequenceMatcher(None, " ".join(product_tokens), title).ratio()
                    numeric_tokens = [t for t in product_tokens if t.isdigit()]
                    has_numeric_match = all(nt in title for nt in numeric_tokens) if numeric_tokens else True
                    has_token = any(tok in title for tok in product_tokens)
                    if not has_token and not has_numeric_match:
                        continue
                    if sim < min_similarity and not has_numeric_match:
                        continue
                    for ps in price_selectors:
                        try:
                            el = card.query_selector(ps)
                            text = el.inner_text() if el else None
                            val = _extract_digits(text)
                            if val and val >= int(os.getenv('MIN_PRICE', '1000')):
                                if os.getenv('SCRAPER_DEBUG', '0') == '1':
                                    print(f"[PLAYWRIGHT] matched title='{title}' sim={sim} price={val}")
                                return val
                        except Exception:
                            continue
            text = page.content()
            m = re.search(r"₹\s?([\d,]+)", text)
            if m:
                val = int(re.sub(r"[^\d]", "", m.group(1)))
                if val >= int(os.getenv('MIN_PRICE', '1000')):
                    return val
            return None
        except Exception as e:
            logger.debug("scrape_amazon_playwright failed", exc_info=True)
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
            sels = [
                'div._30jeq3',
                'div._25b18c',
                'div._1vC4OE',
            ]
            for s in sels:
                try:
                    page.wait_for_selector(s, timeout=4000)
                    el = page.query_selector(s)
                    text = el.inner_text() if el else None
                    val = _extract_digits(text)
                    if val:
                        min_price = int(os.getenv('MIN_PRICE', '1000'))
                        if val >= min_price:
                            return val
                except Exception:
                    continue

            # fallback: look for cards and match product tokens
            product_tokens = [t.lower() for t in product.split() if t]
            card_selectors = ['div._1AtVbE', 'div._13oc-S', 'div._2kHMtA']
            price_selectors = ['div._30jeq3', 'div._25b18c', 'div._1vC4OE']
            for cs in card_selectors:
                cards = page.query_selector_all(cs)
                for card in cards:
                    try:
                        text = card.inner_text().lower()
                    except Exception:
                        continue
                    if not any(tok in text for tok in product_tokens):
                        continue
                    for ps in price_selectors:
                        try:
                            el = card.query_selector(ps)
                            text = el.inner_text() if el else None
                            val = _extract_digits(text)
                            if val and val >= int(os.getenv('MIN_PRICE', '1000')):
                                return val
                        except Exception:
                            continue
            text = page.content()
            m = re.search(r"₹\s?([\d,]+)", text)
            if m:
                val = int(re.sub(r"[^\d]", "", m.group(1)))
                if val >= int(os.getenv('MIN_PRICE', '1000')):
                    return val
            return None
        except Exception:
            logger.debug("scrape_flipkart_playwright failed", exc_info=True)
            return None
        finally:
            browser.close()


def scrape_croma_playwright(product: str, headless: bool = True) -> Optional[int]:
    if sync_playwright is None:
        return None

    query = product.replace(" ", "+")
    url = f"https://www.croma.com/search/?text={query}"

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=headless)
        page = browser.new_page()
        try:
            page.goto(url, timeout=15000)
            # try product card selectors
            card_sels = ['div.product', 'div.product-list-item', 'div.cat-prod']
            price_sels = ['span.price', 'span.product-final-price', 'span.final-price']
            for cs in card_sels:
                cards = page.query_selector_all(cs)
                for card in cards:
                    try:
                        title = card.inner_text().lower()
                    except Exception:
                        continue
                    if not all(t.lower() in title for t in product.split() if t):
                        continue
                    for ps in price_sels:
                        try:
                            el = card.query_selector(ps)
                            text = el.inner_text() if el else None
                            val = _extract_digits(text)
                            if val:
                                return val
                        except Exception:
                            continue
            text = page.content()
            m = re.search(r"₹\s?([\d,]+)", text)
            if m:
                return int(re.sub(r"[^\d]", "", m.group(1)))
            return None
        except Exception:
            logger.debug("scrape_croma_playwright failed", exc_info=True)
            return None
        finally:
            browser.close()


def scrape_reliance_playwright(product: str, headless: bool = True) -> Optional[int]:
    if sync_playwright is None:
        return None

    query = product.replace(" ", "%20")
    url = f"https://www.reliancedigital.in/search?q={query}"

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=headless)
        page = browser.new_page()
        try:
            page.goto(url, timeout=15000)
            card_sels = ['div.prod-name', 'div.plp__product-card', 'li.product-item']
            price_sels = ['span.price', 'span.pdpPrice', 'div.price']
            for cs in card_sels:
                cards = page.query_selector_all(cs)
                for card in cards:
                    try:
                        title = card.inner_text().lower()
                    except Exception:
                        continue
                    if not all(t.lower() in title for t in product.split() if t):
                        continue
                    for ps in price_sels:
                        try:
                            el = card.query_selector(ps)
                            text = el.inner_text() if el else None
                            val = _extract_digits(text)
                            if val:
                                return val
                        except Exception:
                            continue
            text = page.content()
            m = re.search(r"₹\s?([\d,]+)", text)
            if m:
                return int(re.sub(r"[^\d]", "", m.group(1)))
            return None
        except Exception:
            logger.debug("scrape_reliance_playwright failed", exc_info=True)
            return None
        finally:
            browser.close()
