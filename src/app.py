from chatbot.chatbot import get_user_query
from nlp.nlp_processor import extract_keywords
from scraper.scraper import fetch_prices
from ml.price_model import find_best_deal
from database.db_manager import init_db, save_price, fetch_price_history
from visualization.price_graph import plot_price_history

def main():
    init_db()

    query = get_user_query()
    keywords = extract_keywords(query)
    product = " ".join(keywords)

    try:
        result = fetch_prices(product)
    except Exception as e:
        print("Error fetching prices:", e)
        return

    # fetch_prices may return a dict or a (dict, used_mock) tuple
    if isinstance(result, tuple) and len(result) == 2:
        prices, used_mock = result
    else:
        prices, used_mock = result, False

    if not prices:
        print("Error: No prices found. Try a different product name.")
        return

    for platform, price in prices.items():
        save_price(product, platform, price)

    best_platform, best_price = find_best_deal(prices)

    print("\nBest Deal Found:")
    print(f"Product: {product}")
    print(f"Platform: {best_platform}")
    print(f"Price: ₹{best_price}")

    print("\nGenerating price history graph...")
    history = fetch_price_history(product)
    plot_price_history(history, product)

if __name__ == "__main__":
    main()
