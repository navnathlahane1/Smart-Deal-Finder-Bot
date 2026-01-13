import os
import sys
from io import StringIO

# make project root importable
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import src.app as app_module


def test_app_shows_top_n(monkeypatch, capsys):
    # prepare fake results (unsorted)
    fake_results = [
        {"platform": "A", "price": 3000, "url": "http://a"},
        {"platform": "B", "price": 1000, "url": "http://b"},
        {"platform": "C", "price": 2000, "url": "http://c"},
        {"platform": "D", "price": 4000, "url": "http://d"},
    ]

    # monkeypatch fetch_prices to return sorted list and used_mock flag
    monkeypatch.setattr(app_module, 'fetch_prices', lambda q: (fake_results, False))

    # avoid DB writes and plotting — patch functions used by app_module
    monkeypatch.setattr(app_module, 'save_price', lambda *a, **k: None)
    monkeypatch.setattr(app_module, 'plot_price_history', lambda *a, **k: None)

    # force TOP_N=3
    monkeypatch.setenv('TOP_N', '3')

    # monkeypatch input to provide product name (patch function used by app_module)
    monkeypatch.setattr(app_module, 'get_user_query', lambda: 'test product')

    # run main
    app_module.main()

    captured = capsys.readouterr()
    out = captured.out

    # should list only top 3 by price (B=1000, C=2000, A=3000)
    assert "B: ₹1000" in out
    assert "C: ₹2000" in out
    assert "A: ₹3000" in out
    assert "D: ₹4000" not in out

    # best deal should be B
    assert "Platform: B" in out
