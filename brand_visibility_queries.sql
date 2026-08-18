-- Total listings, avg price, avg rating per brand
SELECT
    brand,
    COUNT(*) AS total_listings,
    AVG(price) AS avg_price,
    AVG(rating) AS avg_rating,
    SUM(reviews) AS total_reviews,
    COUNT(DISTINCT platform) AS platforms_present
FROM clean_brand_data
GROUP BY brand
ORDER BY total_listings DESC;

-- Brand share of voice per keyword
SELECT
    keyword,
    brand,
    COUNT(*) AS listing_count,
    COUNT(*) * 100.0 / SUM(COUNT(*)) OVER (PARTITION BY keyword) AS share_pct
FROM clean_brand_data
GROUP BY keyword, brand
ORDER BY keyword, share_pct DESC;

conn = sqlite3.connect("../sql/brand_data.db")

brand_summary_sql = pd.read_sql("""
SELECT
    brand,
    COUNT(*) AS total_listings,
    AVG(price) AS avg_price,
    AVG(rating) AS avg_rating,
    SUM(reviews) AS total_reviews,
    COUNT(DISTINCT platform) AS platforms_present
FROM clean_brand_data
GROUP BY brand
ORDER BY total_listings DESC
""", conn)

brand_summary_sql

visibility_sql = pd.read_sql("""
SELECT
    keyword,
    brand,
    COUNT(*) AS listing_count,
    COUNT(*) * 100.0 / SUM(COUNT(*)) OVER (PARTITION BY keyword) AS share_pct
FROM clean_brand_data
GROUP BY keyword, brand
ORDER BY keyword, share_pct DESC
""", conn)

visibility_sql
conn.close()

visibility_sql = pd.read_sql("""
SELECT
    keyword,
    brand,
    COUNT(*) AS listing_count,
    COUNT(*) * 100.0 / SUM(COUNT(*)) OVER (PARTITION BY keyword) AS share_pct
FROM clean_brand_data
GROUP BY keyword, brand
ORDER BY keyword, share_pct DESC
""", conn)

visibility_sql
conn.close()