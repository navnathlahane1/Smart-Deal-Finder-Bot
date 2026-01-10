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

        price_tag = soup.select_one("span.a-price-whole")
        if price_tag:
            price = re.sub(r"[^\d]", "", price_tag.text)
            return int(price)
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

        price_tag = soup.select_one("div._30jeq3")
        if price_tag:
            price = re.sub(r"[^\d]", "", price_tag.text)
            return int(price)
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
