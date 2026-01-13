import os
import sys
import pytest

# make project root importable
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

try:
    from src.web import app
except Exception:
    from web import app


def test_api_search_client():
    client = app.test_client()
    resp = client.get('/api/search?q=test')
    assert resp.status_code == 200
    data = resp.get_json()
    assert 'results' in data
    assert isinstance(data['results'], list)
