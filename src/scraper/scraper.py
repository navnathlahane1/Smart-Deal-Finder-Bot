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
import logging
from difflib import SequenceMatcher
from urllib.parse import urljoin, urlparse, urlunparse


# logging: enable debug via SCRAPER_DEBUG=1
logger = logging.getLogger(__name__)
if os.getenv('SCRAPER_DEBUG', '0') == '1':
    logging.basicConfig(level=logging.DEBUG)
else:
    logging.basicConfig(level=logging.INFO)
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


def _choose_product_anchor(card, product_tokens, price_tag=None, preferred_paths=None):
    """Return the best href from anchors inside `card`.
    Preference order:
    - anchors whose text contains any product token
    - anchors whose href contains preferred path segments
    - anchors that are ancestors of the price_tag
    - anchors nearest to the price_tag (same parent or previous sibling)
    - first anchor fallback
    """
    anchors = card.select('a')
    if not anchors:
        return None

    # 1) anchors with product token in text
    for a in anchors:
        text = (a.get_text(separator=' ').strip() or '').lower()
        if any(tok in text for tok in product_tokens):
            href = a.get('href')
            if href:
                return href

    # 2) anchors with preferred path segments in href
    if preferred_paths:
        for a in anchors:
            href = a.get('href')
            if href and any(p in href for p in preferred_paths):
                return href

    # 3) anchor that contains the price_tag
    if price_tag is not None:
        for a in anchors:
            try:
                if price_tag in a.descendants:
                    href = a.get('href')
                    if href:
                        return href
            except Exception:
                continue

    # 4) nearest anchor heuristic: same parent as price_tag or nearby
    if price_tag is not None:
        p_parent = getattr(price_tag, 'parent', None)
        if p_parent:
            for a in anchors:
                if a.parent == p_parent:
                    href = a.get('href')
                    if href:
                        return href

    # 5) fallback: first anchor with href
    for a in anchors:
        href = a.get('href')
        if href:
            return href

    return None


def _parse_price(text, prefer_currency=True):
    """Parse a price string like '₹12,499.00' or '12,499' into an integer rupee amount.
    If `prefer_currency` is True, prefer numbers prefixed with '₹'.
    Returns None if parsing fails.
    """
    if not text:
        return None
    # prefer currency-prefixed numbers
    if prefer_currency:
        m = re.search(r"₹\s*([\d,]+(?:\.\d+)?)", text)
        if not m:
            # do not fall back to non-currency numbers when currency is preferred
            return None
        s = m.group(1).replace(',', '')
        try:
            val = float(s)
            return int(round(val))
        except Exception:
            return None
    # fallback: first numeric group with optional decimals
    m = re.search(r"[\d,]+(?:\.\d+)?", text)
    if not m:
        return None
    s = m.group(0).replace(',', '')
    try:
        val = float(s)
        return int(round(val))
    except Exception:
        return None

def scrape_amazon(product):
    try:
        query = product.replace(" ", "+")
        url = f"https://www.amazon.in/s?k={query}"
        # if enabled, prefer headless browser scraping to render JS-heavy pages
        if os.getenv("USE_HEADLESS", "0") == "1":
            headless = os.getenv("HEADLESS", "1") == "1"
            logger.info("Attempting headless Amazon scrape (headless=%s)", headless)
            val = scrape_amazon_playwright(product, headless=headless)
            if val:
                return val
            logger.debug("Headless Amazon scrape returned no result, falling back to requests-based scraping")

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
        min_price = int(os.getenv("MIN_PRICE", "1"))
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
                val = _parse_price(price_el.text, prefer_currency=True)
                if val is not None and val >= min_price:
                        # try to extract product link from anchors in the result
                        url = None
                        try:
                            pref = ['/dp/', '/gp/product/']
                            chosen = _choose_product_anchor(r, product_tokens, price_tag=price_el, preferred_paths=pref)
                            if chosen:
                                full = urljoin('https://www.amazon.in', chosen)
                                p = urlparse(full)
                                url = urlunparse((p.scheme, p.netloc, p.path, '', '', ''))
                        except Exception:
                            url = None
                        if os.getenv("SCRAPER_DEBUG", "0") == "1":
                            print(f"[AMAZON] matched title='{title}' sim={sim} price={val} url={url}")
                        return (val, url) if url else val

        # fallback: global regex but enforce min_price
        text = soup.get_text()
        val = _parse_price(text, prefer_currency=True)
        if val is not None and val >= min_price:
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
            logger.info("Attempting headless Flipkart scrape (headless=%s)", headless)
            val = scrape_flipkart_playwright(product, headless=headless)
            if val:
                return val
            logger.debug("Headless Flipkart scrape returned no result, falling back to requests-based scraping")

        for _ in range(2):
            response = requests.get(url, headers=HEADERS, timeout=10)
            if response.status_code == 200 and response.text:
                break
            time.sleep(1)

        if response.status_code != 200:
            return None

        soup = BeautifulSoup(response.text, "lxml")

        # Try to locate product cards and extract price from the most relevant card
        min_price = int(os.getenv("MIN_PRICE", "1"))
        product_tokens = [t.lower() for t in product.split() if t]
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

                if os.getenv("SCRAPER_DEBUG", "0") == "1":
                    print(f"[FLIPKART] card title='{title}' sim={sim} has_token={has_token} has_numeric_match={has_numeric_match}")

                if not has_token and not has_numeric_match:
                    continue

                if sim < min_similarity and not has_numeric_match and not has_token:
                    # not similar enough (allow match if product token is present)
                    continue

                # look for price inside this card
                for ps in price_selectors:
                    price_tag = card.select_one(ps)
                    if price_tag and price_tag.text:
                        if os.getenv("SCRAPER_DEBUG", "0") == "1":
                            print(f"[FLIPKART] found price_tag selector={ps} text={price_tag.text}")
                        val = _parse_price(price_tag.text, prefer_currency=True)
                        if val is not None and val >= min_price:
                            # try to extract product link; prefer product-like paths
                            url = None
                            try:
                                pref = ['/p/', '/itm', '/product']
                                chosen = _choose_product_anchor(card, product_tokens, price_tag=price_tag, preferred_paths=pref)
                                if chosen:
                                    full = urljoin('https://www.flipkart.com', chosen)
                                    p = urlparse(full)
                                    url = urlunparse((p.scheme, p.netloc, p.path, '', '', ''))
                            except Exception:
                                url = None
                            if os.getenv("SCRAPER_DEBUG", "0") == "1":
                                print(f"[SCRAPER] matched card title='{title}' sim={sim} price={val} url={url}")
                            return (val, url) if url else val

        # fallback: global regex but enforce min_price
        text = soup.get_text()
        val = _parse_price(text)
        if val is not None and val >= min_price:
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
            logger.info("Attempting headless Croma scrape (headless=%s)", headless)
            val = scrape_croma_playwright(product, headless=headless)
            if val:
                return val
            logger.debug("Headless Croma scrape returned no result, falling back to requests-based scraping")

        response = requests.get(url, headers=HEADERS, timeout=10)
        if response.status_code != 200:
            return None

        soup = BeautifulSoup(response.text, "lxml")

        # product cards
        product_tokens = [t.lower() for t in product.split() if t]
        card_selectors = ['div.product', 'div.product-list-item', 'div.cat-prod']
        price_selectors = ['span.price', 'span.product-final-price', 'span.final-price']

        min_price = int(os.getenv('MIN_PRICE', '1'))

        for cs in card_selectors:
            for card in soup.select(cs):
                title = card.get_text(separator=' ').strip().lower()
                if not any(tok in title for tok in product_tokens):
                    continue
                for ps in price_selectors:
                    el = card.select_one(ps)
                    if el and el.text:
                        if os.getenv("SCRAPER_DEBUG", "0") == "1":
                            print(f"[CROMA] selector={ps} text={el.text}")
                        val = _parse_price(el.text, prefer_currency=True)
                        if val is not None and val >= min_price:
                                # try to get link
                                url = None
                                try:
                                    chosen = _choose_product_anchor(card, product_tokens, price_tag=el, preferred_paths=['/product/', '/prd/'])
                                    if chosen:
                                        url = urljoin('https://www.croma.com', chosen)
                                except Exception:
                                    url = None
                                return (val, url) if url else val

        # fallback regex
        m_val = _parse_price(response.text, prefer_currency=True)
        if m_val is not None and m_val >= min_price:
            return m_val

        return None
    except Exception:
        return None


def scrape_reliance(product):
    try:
        query = product.replace(" ", "%20")
        url = f"https://www.reliancedigital.in/search?q={query}"

        if os.getenv("USE_HEADLESS", "0") == "1":
            headless = os.getenv("HEADLESS", "1") == "1"
            logger.info("Attempting headless Reliance scrape (headless=%s)", headless)
            val = scrape_reliance_playwright(product, headless=headless)
            if val:
                return val
            logger.debug("Headless Reliance scrape returned no result, falling back to requests-based scraping")

        response = requests.get(url, headers=HEADERS, timeout=10)
        if response.status_code != 200:
            return None

        soup = BeautifulSoup(response.text, "lxml")

        product_tokens = [t.lower() for t in product.split() if t]
        card_selectors = ['div.prod-name', 'div.plp__product-card', 'li.product-item']
        price_selectors = ['span.price', 'span.pdpPrice', 'div.price']

        min_price = int(os.getenv('MIN_PRICE', '1'))

        for cs in card_selectors:
            for card in soup.select(cs):
                title = card.get_text(separator=' ').strip().lower()
                if not any(tok in title for tok in product_tokens):
                    continue
                for ps in price_selectors:
                    el = card.select_one(ps)
                    if el and el.text:
                        val = _parse_price(el.text, prefer_currency=True)
                        if val is not None and val >= min_price:
                                # try to get link; prefer product-like anchors for Croma
                                url = None
                                try:
                                    pref = ['/product/', '/prd/']
                                    chosen = _choose_product_anchor(card, product_tokens, price_tag=el, preferred_paths=pref)
                                    if chosen:
                                        full = urljoin('https://www.reliancedigital.in', chosen)
                                        p = urlparse(full)
                                        url = urlunparse((p.scheme, p.netloc, p.path, '', '', ''))
                                except Exception:
                                    url = None
                                return (val, url) if url else val

        # fallback: try to parse any price in the page text
        m_val = _parse_price(response.text, prefer_currency=True)
        if m_val is not None and m_val >= min_price:
            return m_val

        return None
    except Exception:
        return None


def _make_search_url(platform, query):
    q = query.replace(" ", "+")
    if platform == "Amazon":
        return f"https://www.amazon.in/s?k={q}"
    if platform == "Flipkart":
        return f"https://www.flipkart.com/search?q={query.replace(' ', '%20')}"
    if platform == "Croma":
        return f"https://www.croma.com/search/?text={q}"
    if platform == "RelianceDigital":
        return f"https://www.reliancedigital.in/search?q={query.replace(' ', '%20')}"
    return ""


def fetch_prices(product):
    results = []

    def _normalize_scrape(res, platform):
        # scrape functions may return int(price) or (price, url)
        if not res:
            return None
        if isinstance(res, tuple) and len(res) == 2:
            price, url = res
        else:
            price, url = res, None
        return {"platform": platform, "price": price, "url": url or _make_search_url(platform, product)}

    amazon_price = scrape_amazon(product)
    a = _normalize_scrape(amazon_price, "Amazon")
    if a:
        results.append(a)

    flipkart_price = scrape_flipkart(product)
    f = _normalize_scrape(flipkart_price, "Flipkart")
    if f:
        results.append(f)

    croma_price = scrape_croma(product)
    c = _normalize_scrape(croma_price, "Croma")
    if c:
        results.append(c)

    reliance_price = scrape_reliance(product)
    r = _normalize_scrape(reliance_price, "RelianceDigital")
    if r:
        results.append(r)

    used_mock = False

    if not results:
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
            a = _normalize_scrape(amazon_price, "Amazon")
            if a and not any(x['platform'] == 'Amazon' for x in results):
                results.append(a)
            flipkart_price = scrape_flipkart(v)
            f = _normalize_scrape(flipkart_price, "Flipkart")
            if f and not any(x['platform'] == 'Flipkart' for x in results):
                results.append(f)
            if results:
                break

    if not results:
        # If running in a development environment, allow a mock fallback
        if os.getenv("USE_MOCK_PRICES", "0") == "1":
            results = [
                {"platform": "Amazon", "price": 49999, "url": _make_search_url("Amazon", product)},
                {"platform": "Flipkart", "price": 47999, "url": _make_search_url("Flipkart", product)},
            ]
            used_mock = True
        else:
            logger.info("No prices found for '%s' and USE_MOCK_PRICES is not set", product)
            return [], False

    # sort results by price ascending so callers can easily pick top-N
    try:
        results = sorted(results, key=lambda r: r.get('price', float('inf')))
    except Exception:
        pass

    return results, used_mock
