import os
import sys

# make project root importable
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from types import SimpleNamespace


def _make_resp(text):
    resp = SimpleNamespace()
    resp.status_code = 200
    resp.text = text
    return resp


def test_amazon_variations(monkeypatch):
    # variation 1: /dp/ style
    html1 = '<div class="s-result-item"><h2><a href="/dp/ABC"><span>Prod</span></a></h2><span class="a-offscreen">₹1,000</span></div>'
    # variation 2: /gp/product/ style
    html2 = '<div class="s-result-item"><h2><a href="/gp/product/XYZ"><span>Prod</span></a></h2><span class="a-offscreen">₹2,000</span></div>'

    monkeypatch.setattr('src.scraper.scraper.requests.get', lambda *a, **k: _make_resp(html1))
    from src.scraper.scraper import scrape_amazon
    price, url = scrape_amazon('p')
    assert price == 1000
    assert '/dp/ABC' in url

    monkeypatch.setattr('src.scraper.scraper.requests.get', lambda *a, **k: _make_resp(html2))
    price, url = scrape_amazon('p')
    assert price == 2000
    assert '/gp/product/XYZ' in url


def test_flipkart_variations(monkeypatch):
    html1 = '<div class="_1AtVbE"><a href="/p/itm1"><div class="_3pLy-4"><h2>p</h2><div class="_30jeq3">₹500</div></div></a></div>'
    html2 = '<div class="_1AtVbE"><div class="_3pLy-4"><a href="/itm2"><h2>p</h2><div class="_30jeq3">₹600</div></a></div></div>'

    monkeypatch.setattr('src.scraper.scraper.requests.get', lambda *a, **k: _make_resp(html1))
    from src.scraper.scraper import scrape_flipkart
    price, url = scrape_flipkart('p')
    assert price == 500
    assert '/p/itm1' in url

    monkeypatch.setattr('src.scraper.scraper.requests.get', lambda *a, **k: _make_resp(html2))
    price, url = scrape_flipkart('p')
    assert price == 600
    assert '/itm2' in url


def test_croma_variations(monkeypatch):
    html1 = '<div class="product"><a href="/product/11">p</a><span class="price">₹700</span></div>'
    html2 = '<div class="product"><a href="/prd/22">p</a><span class="price">₹800</span></div>'

    monkeypatch.setattr('src.scraper.scraper.requests.get', lambda *a, **k: _make_resp(html1))
    from src.scraper.scraper import scrape_croma
    price, url = scrape_croma('p')
    assert price == 700
    assert '/product/11' in url

    monkeypatch.setattr('src.scraper.scraper.requests.get', lambda *a, **k: _make_resp(html2))
    price, url = scrape_croma('p')
    assert price == 800
    assert '/prd/22' in url


def test_reliance_variations(monkeypatch):
    html1 = '<div class="prod-name"><a href="/prd/1">p</a><span class="price">₹900</span></div>'
    html2 = '<div class="prod-name"><a href="/product/2">p</a><span class="price">₹1000</span></div>'

    monkeypatch.setattr('src.scraper.scraper.requests.get', lambda *a, **k: _make_resp(html1))
    from src.scraper.scraper import scrape_reliance
    price, url = scrape_reliance('p')
    assert price == 900
    assert '/prd/1' in url

    monkeypatch.setattr('src.scraper.scraper.requests.get', lambda *a, **k: _make_resp(html2))
    price, url = scrape_reliance('p')
    assert price == 1000
    assert '/product/2' in url
