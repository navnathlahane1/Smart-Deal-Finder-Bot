"""
Price History Graph Generator
"""

import matplotlib.pyplot as plt
from collections import defaultdict

def plot_price_history(data, product):
    platform_data = defaultdict(list)

    for platform, price, date in data:
        platform_data[platform].append((date, price))

    plt.figure()

    for platform, values in platform_data.items():
        dates = [v[0] for v in values]
        prices = [v[1] for v in values]
        plt.plot(dates, prices, marker='o', label=platform)

    plt.title(f"Price History for {product}")
    plt.xlabel("Date")
    plt.ylabel("Price (INR)")
    plt.legend()
    plt.grid(True)
    plt.xticks(rotation=45)
    plt.tight_layout()
    plt.show()
