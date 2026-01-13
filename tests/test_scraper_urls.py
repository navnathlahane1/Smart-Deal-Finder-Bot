import os
import sys

# make project root importable so `src` package can be found
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from types import SimpleNamespace


def _make_resp(text):
    resp = SimpleNamespace()
    resp.status_code = 200
    resp.text = text
    return resp


def test_amazon_returns_product_url(monkeypatch):
    html = '''
    <div class="s-main-slot">
      <div class="s-result-item">
        <h2><a href="/dp/B123"><span>Test Product</span></a></h2>
        <span class="a-offscreen">₹12,345</span>
      </div>
    </div>
    '''
    monkeypatch.setenv('USE_HEADLESS', '0')
    monkeypatch.setenv('SCRAPER_DEBUG', '0')
    monkeypatch.setattr('src.scraper.scraper.requests.get', lambda *a, **k: _make_resp(html))
    from src.scraper.scraper import scrape_amazon

    res = scrape_amazon('test product')
    assert isinstance(res, tuple), "Expected (price, url) tuple"
    price, url = res
    assert price == 12345
    assert url.endswith('/dp/B123')


def test_flipkart_returns_product_url(monkeypatch):
    html = '''
    <div class="_1AtVbE">
      <a href="/p/itm123">
        <div class="_3pLy-4">
          <div class="_30jeq3">₹2,345</div>
        </div>
      </a>
    </div>
    '''
    monkeypatch.setenv('USE_HEADLESS', '0')
    monkeypatch.setattr('src.scraper.scraper.requests.get', lambda *a, **k: _make_resp(html))
    from src.scraper.scraper import scrape_flipkart

    res = scrape_flipkart('test product')
    assert isinstance(res, tuple), "Expected (price, url) tuple"
    price, url = res
    assert price == 2345
    assert url.endswith('/p/itm123')


def test_croma_returns_product_url(monkeypatch):
    html = '''
    <div class="product">
      <a href="/product/123">Test</a>
      <span class="price">₹3,499</span>
    </div>
    '''
    monkeypatch.setenv('USE_HEADLESS', '0')
    monkeypatch.setattr('src.scraper.scraper.requests.get', lambda *a, **k: _make_resp(html))
    from src.scraper.scraper import scrape_croma

    res = scrape_croma('test product')
    assert isinstance(res, tuple), "Expected (price, url) tuple"
    price, url = res
    assert price == 3499
    assert url.endswith('/product/123')


def test_reliance_returns_product_url(monkeypatch):
    html = '''
    <div class="prod-name">
      <a href="/prd/456">Test</a>
      <span class="price">₹4,599</span>
    </div>
    '''
    monkeypatch.setenv('USE_HEADLESS', '0')
    monkeypatch.setattr('src.scraper.scraper.requests.get', lambda *a, **k: _make_resp(html))
    from src.scraper.scraper import scrape_reliance

    res = scrape_reliance('test product')
    assert isinstance(res, tuple), "Expected (price, url) tuple"
    price, url = res
    assert price == 4599
    assert url.endswith('/prd/456')
