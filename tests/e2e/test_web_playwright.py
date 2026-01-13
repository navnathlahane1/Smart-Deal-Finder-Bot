import pytest


def test_playwright_smoke():
    pytest.importorskip('playwright')
    # This test expects the dev server to be running at http://127.0.0.1:5000
    from playwright.sync_api import sync_playwright

    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page()
        page.goto('http://127.0.0.1:5000', timeout=5000)
        assert 'Smart Deal Finder' in page.content()
        browser.close()
