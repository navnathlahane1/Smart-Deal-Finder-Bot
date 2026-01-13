import os
import sys

# make project root importable so `src` package can be found
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from src.nlp.nlp_processor import extract_keywords


def test_extract_keywords_basic():
    q = "What is the price of iPhone 14?"
    kws = extract_keywords(q)
    # expect 'iphone' and '14' to appear
    assert 'iphone' in kws
    assert '14' in kws
