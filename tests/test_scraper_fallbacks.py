import os
import sys

# make project root importable so `src` package can be found
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from src.scraper.scraper import fetch_prices
import src.scraper.scraper as scraper


def test_fetch_prices_returns_mock(monkeypatch):
    monkeypatch.setenv('USE_MOCK_PRICES', '1')
    # ensure real scrapers do not return values so mock fallback is used
    monkeypatch.setattr(scraper, 'scrape_amazon', lambda p: None)
    monkeypatch.setattr(scraper, 'scrape_flipkart', lambda p: None)
    monkeypatch.setattr(scraper, 'scrape_croma', lambda p: None)
    monkeypatch.setattr(scraper, 'scrape_reliance', lambda p: None)
    prices, used_mock = fetch_prices('any product')
    assert used_mock is True
    assert isinstance(prices, list)
    platforms = {r['platform'] for r in prices}
    assert 'Amazon' in platforms and 'Flipkart' in platforms


def test_fetch_prices_no_results_no_mock(monkeypatch):
    # Ensure mock prices are disabled
    monkeypatch.delenv('USE_MOCK_PRICES', raising=False)

    # Patch the scraping functions to simulate no results from all sources
    monkeypatch.setattr(scraper, 'scrape_amazon', lambda p: None)
    monkeypatch.setattr(scraper, 'scrape_flipkart', lambda p: None)
    monkeypatch.setattr(scraper, 'scrape_croma', lambda p: None)
    monkeypatch.setattr(scraper, 'scrape_reliance', lambda p: None)

    prices, used_mock = fetch_prices('nonexistent product')
    assert prices == []
    assert used_mock is False
