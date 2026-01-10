from chatbot.chatbot import get_user_query
from nlp.nlp_processor import extract_keywords
from scraper.scraper import fetch_prices
from ml.price_model import find_best_deal
from database.db_manager import init_db, save_deal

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

    # fetch_prices now returns (prices, used_mock) or ({}, False) when none found
    if isinstance(result, tuple) and len(result) == 2:
        prices, used_mock = result
    else:
        # backwards compatibility: older fetchers returning dict only
        prices, used_mock = result, False

    if not prices:
        print("Error: No prices found. Try a different product name.")
        return

    platform, price = find_best_deal(prices)

    if platform is None or price is None:
        print("Error: Could not determine best deal from fetched prices.")
        return

    save_deal(product, platform, price)

    print("\nBest Deal Found:")
    print(f"Product: {product}")
    print(f"Platform: {platform}")
    print(f"Price: ₹{price}")
    if used_mock:
        print("Note: These are mock prices (USE_MOCK_PRICES=1).")

if __name__ == "__main__":
    main()
