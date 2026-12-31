"""Fetch Google Shopping results and add them, with search position, to the clean table."""
import os
import sqlite3
import sys
from pathlib import Path

import pandas as pd
import requests

ROOT = Path(__file__).resolve().parent.parent
DB_PATH = ROOT / "sql" / "brand_data.db"
API_CSV = ROOT / "data" / "api_products.csv"
CLEAN_CSV = ROOT / "data" / "clean_brand_data.csv"
TABLE = "clean_brand_data"
API_KEY = os.environ.get("SERPAPI_KEY")


def match_name(text, known):
    """Return the existing name found inside the text, so spellings stay consistent."""
    for name in sorted(known, key=len, reverse=True):
        if name.lower() in text.lower():
            return name
    return None


def fetch(keyword):
    response = requests.get("https://serpapi.com/search.json", timeout=60, params={
        "engine": "google_shopping", "q": keyword, "gl": "in", "hl": "en",
        "google_domain": "google.co.in", "api_key": API_KEY,
    })
    data = response.json()
    if "error" in data:
        print(f"{keyword}: {data['error']}")
    return data.get("shopping_results", [])


def main():
    if not API_KEY:
        sys.exit('Set your key first: export SERPAPI_KEY="your_key"')

    conn = sqlite3.connect(DB_PATH)
    existing = pd.read_sql(f"SELECT * FROM {TABLE}", conn)
    if "data_source" in existing:  # replace API rows from an earlier run
        existing = existing[existing["data_source"] != "api"]
    existing["data_source"] = "csv"

    brands = existing["brand"].dropna().unique()
    platforms = existing["platform"].dropna().unique()
    rows = []
    for keyword in existing["keyword"].dropna().unique():
        for item in fetch(keyword):
            title = item.get("title", "").strip()
            price = item.get("extracted_price")
            if not title or not price or "/mo" in item.get("price", ""):
                continue
            source = item.get("source", "Unknown")
            rows.append({
                "keyword": keyword,
                "title": title,
                "price": price,
                "raw_price": item.get("extracted_old_price", price),
                "rating": item.get("rating"),
                "reviews": item.get("reviews"),
                "platform": match_name(source, platforms) or source,
                "delivery": item.get("delivery", "Unknown"),
                "price_missing": 0,
                "brand": match_name(title, brands) or title.split()[0].title(),
                "position": item.get("position"),
                "data_source": "api",
            })

    if not rows:
        conn.close()
        sys.exit("No API results, so nothing was changed. Check the messages above.")

    api = pd.DataFrame(rows).drop_duplicates(["title", "price", "platform"])
    api["discount"] = ((api["raw_price"] - api["price"]) / api["raw_price"] * 100).clip(lower=0)
    api.to_csv(API_CSV, index=False)

    combined = pd.concat([existing, api], ignore_index=True)
    combined["visibility_score"] = 1 / combined["position"]
    combined["price_range"] = pd.qcut(
        combined["price"].rank(method="first"), 3, labels=["Budget", "Mid", "Premium"]
    ).astype(object)
    combined.to_sql(TABLE, conn, if_exists="replace", index=False)
    combined.to_csv(CLEAN_CSV, index=False)
    conn.close()
    print(f"Added {len(api)} API products. The table now has {len(combined)} rows.")


if __name__ == "__main__":
    main()