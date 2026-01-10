"""
ML Module
Compares prices and finds best deal
"""

def find_best_deal(prices):
    best_platform = min(prices, key=prices.get)
    best_price = prices[best_platform]
    return best_platform, best_price
