"""
NLP Processor
Extracts keywords from user query
"""

import nltk
from nltk.corpus import stopwords
from nltk.tokenize import word_tokenize


def _ensure_nltk_resource(resource_path):
    try:
        nltk.data.find(resource_path)
    except LookupError:
        nltk.download(resource_path.split('/')[-1])


# ensure required NLTK resources are available (no-op if already present)
_ensure_nltk_resource('tokenizers/punkt')
# some environments require the "punkt_tab" tokenizer for language-specific punkt data
_ensure_nltk_resource('tokenizers/punkt_tab')
_ensure_nltk_resource('corpora/stopwords')

def extract_keywords(query):
    stop_words = set(stopwords.words('english'))
    words = word_tokenize(query.lower())
    keywords = [w for w in words if w.isalnum() and w not in stop_words]
    return keywords
