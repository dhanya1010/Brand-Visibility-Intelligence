import streamlit as st
import pandas as pd
import sqlite3

st.set_page_config(page_title="Brand Visibility Intelligence", layout="wide")
st.title("Brand Visibility Intelligence Dashboard")

conn = sqlite3.connect("../sql/brand_data.db")

summary = pd.read_sql("""
    SELECT brand, COUNT(*) AS total_listings, AVG(price) AS avg_price,
           AVG(rating) AS avg_rating, SUM(reviews) AS total_reviews,
           COUNT(DISTINCT platform) AS platforms_present
    FROM clean_brand_data
    GROUP BY brand
    ORDER BY total_listings DESC
""", conn)

visibility = pd.read_sql("""
    SELECT keyword, brand, COUNT(*) AS listing_count,
           COUNT(*) * 100.0 / SUM(COUNT(*)) OVER (PARTITION BY keyword) AS share_pct
    FROM clean_brand_data
    GROUP BY keyword, brand
""", conn)

conn.close()

st.subheader("Brand Summary")
st.dataframe(summary, use_container_width=True)

st.subheader("Total Listings by Brand")
st.bar_chart(summary.set_index("brand")["total_listings"])

st.subheader("Average Rating by Brand")
st.bar_chart(summary.set_index("brand")["avg_rating"])

st.subheader("Share of Voice by Keyword")
pivot = visibility.pivot(index="keyword", columns="brand", values="share_pct").fillna(0)
st.bar_chart(pivot)