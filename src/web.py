from flask import Flask, render_template, request, jsonify
import os

try:
    from src.scraper.scraper import fetch_prices
    from src.database.db_manager import init_db, save_price
except Exception:
    from scraper.scraper import fetch_prices
    from database.db_manager import init_db, save_price


app = Flask(__name__, static_folder="static", template_folder="templates")

# initialize DB at import-time; avoid using app.before_first_request for older Flask
try:
    init_db()
except Exception:
    # ignore init errors in test environments
    pass


@app.route("/", methods=["GET"])
def index():
    return render_template("index.html")


@app.route("/search", methods=["POST"])
def search():
    q = request.form.get("q", "").strip()
    if not q:
        return render_template("index.html", error="Please provide a product name")

    results, used_mock = fetch_prices(q)
    # persist top results
    top_n = int(os.getenv("TOP_N", "3"))
    for r in results[:top_n]:
        save_price(q, r.get("platform"), r.get("price"), url=r.get("url"))

    return render_template("results.html", query=q, results=results[:top_n], used_mock=used_mock)


@app.route("/api/search")
def api_search():
    q = request.args.get("q", "").strip()
    if not q:
        return jsonify({"error": "missing query"}), 400
    results, used_mock = fetch_prices(q)
    return jsonify({"query": q, "results": results, "used_mock": used_mock})


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.getenv("PORT", "5000")))
