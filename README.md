# Smart-Deal-Finder-Bot

## Quickstart

Install dependencies:

```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

Run the web UI (development):

```bash
# starts Flask on http://0.0.0.0:5000
python -m src.web
```

Run the CLI:

```bash
python src/app.py
```

Run the test suite:

```bash
pytest -q
```

E2E Playwright test (optional):

1. Start the web server:

```bash
python -m src.web
```

2. In another terminal, install Playwright browsers and run the playwright test:

```bash
pip install playwright
npx playwright install --with-deps
pytest tests/e2e/test_web_playwright.py -q
```

Note: The repository includes a lightweight Playwright E2E test which is skipped when Playwright is not installed; install the browsers to run it in CI or locally.
