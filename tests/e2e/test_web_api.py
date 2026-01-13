import pytest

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
