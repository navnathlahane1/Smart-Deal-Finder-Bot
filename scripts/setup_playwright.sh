#!/usr/bin/env bash
set -euo pipefail

# Install Playwright and browsers for headless scraping
python3 -m pip install --upgrade pip
pip install playwright
# Install browsers (may require apt packages in some environments)
playwright install --with-deps

echo "Playwright and browsers installed."
