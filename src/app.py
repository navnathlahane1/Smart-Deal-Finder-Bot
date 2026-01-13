try:
    # when imported as package in tests
    from src.chatbot.chatbot import get_user_query
    from src.nlp.nlp_processor import extract_keywords
    from src.scraper.scraper import fetch_prices
    from src.ml.price_model import find_best_deal
    from src.database.db_manager import init_db, save_price, fetch_price_history
    from src.visualization.price_graph import plot_price_history
except Exception:
    # when run as a script (python3 src/app.py)
    from chatbot.chatbot import get_user_query
    from nlp.nlp_processor import extract_keywords
    from scraper.scraper import fetch_prices
    from ml.price_model import find_best_deal
    from database.db_manager import init_db, save_price, fetch_price_history
    from visualization.price_graph import plot_price_history
import os
 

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

    # result is (list_of_results, used_mock)
    if isinstance(result, tuple) and len(result) == 2:
        results, used_mock = result
    else:
        results, used_mock = result, False

    if not results:
        print("Error: No prices found. Try a different product name.")
        return

    # Save prices and print returned websites and links
    prices_for_model = {}
    top_n = int(os.getenv('TOP_N', '3'))
    print(f"\nFound prices (top {top_n}) from the following sites:")
    for r in results[:top_n]:
        platform = r.get('platform')
        price = r.get('price')
        url = r.get('url')
        print(f"- {platform}: ₹{price} -> {url}")
        save_price(product, platform, price, url=url)
        prices_for_model[platform] = price

    best_platform, best_price = find_best_deal(results)

    print("\nBest Deal Found:")
    print(f"Product: {product}")
    print(f"Platform: {best_platform}")
    print(f"Price: ₹{best_price}")

    print("\nGenerating price history graph...")
    history = fetch_price_history(product)
    plot_price_history(history, product)

if __name__ == "__main__":
    main()
