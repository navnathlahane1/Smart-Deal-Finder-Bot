"""
Bootstrap script to download required NLTK resources.
Run: python3 scripts/setup_nltk.py
"""
import nltk

REQUIRED = ["punkt", "punkt_tab", "stopwords"]

if __name__ == "__main__":
    for pkg in REQUIRED:
        print(f"Ensuring NLTK resource: {pkg}")
        nltk.download(pkg)
    print("Done.")
