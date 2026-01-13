import os
from src.scraper.scraper import fetch_prices


def test_fetch_prices_returns_urls(monkeypatch):
    # Use mock prices to keep the test deterministic in CI
    monkeypatch.setenv("USE_MOCK_PRICES", "1")
    results, used_mock = fetch_prices("example product")
    assert results, "fetch_prices returned no results"
    for r in results:
        assert "url" in r and r["url"], f"Missing url for platform {r.get('platform')}: {r}"
        assert r["url"].startswith("http"), f"Invalid url format: {r['url']}"
