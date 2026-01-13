"""
NLP Processor
Extracts keywords from user query
"""

import nltk
from nltk.corpus import stopwords
from nltk.tokenize import word_tokenize


# NOTE: NLTK downloads were moved to scripts/setup_nltk.py to avoid runtime
# network calls. If resources are missing, raise a clear error directing the
# developer to run the bootstrap script.
_NLTK_INITED = False


def _ensure_nltk_available():
    """Ensure required NLTK resources are available.

    Tries to find the resources and will attempt a one-time automatic
    download if they are missing. If automatic download fails, a
    RuntimeError is raised instructing the developer to run the
    bootstrap script.
    """
    global _NLTK_INITED
    if _NLTK_INITED:
        return

    try:
        nltk.data.find('tokenizers/punkt')
        nltk.data.find('corpora/stopwords')
        _NLTK_INITED = True
        return
    except LookupError:
        # Attempt a limited automatic download to improve developer UX.
        try:
            nltk.download('punkt', quiet=True)
            nltk.download('stopwords', quiet=True)
            # Some environments may require punkt_tab as well.
            try:
                nltk.data.find('tokenizers/punkt_tab')
            except LookupError:
                nltk.download('punkt_tab', quiet=True)

            # verify
            nltk.data.find('tokenizers/punkt')
            nltk.data.find('corpora/stopwords')
            _NLTK_INITED = True
            return
        except Exception as e:
            raise RuntimeError(
                "Missing NLTK resources and automatic download failed. Run: python3 scripts/setup_nltk.py"
            ) from e


_ensure_nltk_available()

def extract_keywords(query):
    stop_words = set(stopwords.words('english'))
    words = word_tokenize(query.lower())
    keywords = [w for w in words if w.isalnum() and w not in stop_words]

    # Fallback: if tokenization removed everything (e.g., unusual punctuation
    # or single-token queries), fall back to a permissive regex-based split
    # so we still have something to search for.
    if not keywords:
        import re
        tokens = re.findall(r"\w+", query.lower())
        keywords = [t for t in tokens if t not in stop_words]

    # As a last resort, return the stripped original query so callers have
    # something to search for instead of an empty product string.
    if not keywords and query and query.strip():
        return [query.strip()]

    return keywords
