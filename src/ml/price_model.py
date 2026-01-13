"""
ML Module
Compares prices and finds best deal
"""

def find_best_deal(prices):
    # `prices` may be a list of result dicts (platform, price, url)
    if isinstance(prices, dict):
        best_platform = min(prices, key=prices.get)
        return best_platform, prices[best_platform]

    if isinstance(prices, list):
        best = min(prices, key=lambda r: r.get('price', float('inf')))
        return best.get('platform'), best.get('price')

    raise ValueError("Unsupported prices format for find_best_deal")
