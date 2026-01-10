"""
NLP Processor
Extracts keywords from user query
"""

import nltk
from nltk.corpus import stopwords
from nltk.tokenize import word_tokenize

# ensure required NLTK resources are available
nltk.download('punkt')
# some environments require the "punkt_tab" tokenizer for language-specific punkt data
nltk.download('punkt_tab')
nltk.download('stopwords')

def extract_keywords(query):
    stop_words = set(stopwords.words('english'))
    words = word_tokenize(query.lower())
    keywords = [w for w in words if w.isalnum() and w not in stop_words]
    return keywords
