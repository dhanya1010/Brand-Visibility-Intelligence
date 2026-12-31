import sqlite3
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

DB_PATH = Path(__file__).resolve().parent.parent / "sql" / "brand_data.db"
TABLE = "clean_brand_data"
RAW_PATH = DB_PATH.parent.parent / "data" / "brand_dirty_dataset.csv"

st.set_page_config(page_title="Brand Visibility Intelligence", layout="wide")


st.markdown("""<style>
.block-container {padding-top: 3.5rem; max-width: 1500px;}
h1 {letter-spacing: -0.02em; padding-bottom: .4rem;}
[data-testid="stMetricValue"] {font-weight: 700;}
</style>""", unsafe_allow_html=True)


def query(sql, params=()):
    conn = sqlite3.connect(DB_PATH)
    try:
        df = pd.read_sql(sql, conn, params=params)
    finally:
        conn.close()
    df.columns = df.columns.str.lower()
    return df


def add_features(df):
    """Create derived columns only when the table does not already have them."""
    if "discount" not in df and "raw_price" in df:
        raw = pd.to_numeric(df["raw_price"], errors="coerce")
        df["discount"] = ((raw - df["price"]) / raw * 100).clip(lower=0)
    if "visibility_score" not in df and "position" in df:
        df["visibility_score"] = 1 / df["position"].where(df["position"] > 0)
    return df


def sidebar_filters():
    """Build a parameterised WHERE clause from the sidebar choices."""
    st.subheader("Filters")
    clauses, params = [], []
    for col in ["keyword", "brand", "platform"]:
        options = query(
            f"SELECT DISTINCT {col} FROM {TABLE} WHERE {col} IS NOT NULL ORDER BY 1"
        )[col].tolist()
        chosen = st.multiselect(col.title(), options, placeholder="All")
        if chosen:
            clauses.append(f"{col} IN ({','.join('?' * len(chosen))})")
            params += chosen

    for col, label in [("price", "Price range (₹)"), ("rating", "Rating range")]:
        low, high = query(f"SELECT MIN({col}) AS a, MAX({col}) AS b FROM {TABLE}").iloc[0]
        if pd.notna(low) and low < high:
            low, high = float(low), float(high)
            a, b = st.slider(label, low, high, (low, high))
            if (a, b) != (low, high):  # keeps missing values until you narrow it
                clauses.append(f"{col} BETWEEN ? AND ?")
                params += [a, b]

    where = " WHERE " + " AND ".join(clauses) if clauses else ""
    return where, params


def kpis(items):
    for column, (label, value) in zip(st.columns(len(items)), items):
        column.metric(label, value, border=True)


def fmt(value, pattern="{:,.0f}"):
    return pattern.format(value) if pd.notna(value) else "N/A"


def show(fig):
    fig.update_layout(height=380, margin=dict(l=10, r=10, t=55, b=10))
    with st.container(border=True):
        st.plotly_chart(fig, width="stretch")


def group_bar(col, value, how, title, top=15):
    data = df.groupby(col)[value].agg(how).dropna().nlargest(top).reset_index()
    show(px.bar(data, x=col, y=value, title=title))


def top_value(col, value, how):
    result = df.groupby(col)[value].agg(how).dropna()
    return result.idxmax() if len(result) else "N/A"


def needs_position():
    if "position" in df:
        return False
    st.info("Ranking charts need a 'position' column. Keep it from the SerpApi "
            "results when you merge and save the data.")
    return True


def home():
    st.title("Brand Visibility Intelligence")
    st.write("Which brands do shoppers see most, what do they charge, "
             "and on which platforms do they compete?")
    kpis([("Products", fmt(len(df))), ("Brands", fmt(df["brand"].nunique())),
          ("Platforms", fmt(df["platform"].nunique())),
          ("Keywords", fmt(df["keyword"].nunique()))])
    st.subheader("How the data gets here")
    st.markdown(
        "1. Collect product results from the Google Shopping API (SerpApi).\n"
        "2. Merge them with the provided CSV file.\n"
        "3. Clean the data and create new columns in Python.\n"
        "4. Store it in SQLite.\n"
        "5. Explore it here. Use the filters on the right."
    )


def overview():
    st.title("Overview")
    kpis([("Total products", fmt(len(df))),
          ("Average price", fmt(df["price"].mean(), "₹{:,.0f}")),
          ("Average rating", fmt(df["rating"].mean(), "{:.2f}")),
          ("Total reviews", fmt(df["reviews"].sum()))])
    show(px.histogram(df, x="price", nbins=40, title="Price distribution"))
    left, right = st.columns(2)
    with left:
        group_bar("keyword", "title", "size", "Products per keyword")
    with right:
        show(px.pie(df, names="platform", title="Platform share", hole=0.55))


def brands():
    st.title("Brand insights")
    score = df["visibility_score"].mean() if "visibility_score" in df else None
    kpis([("Top brand", top_value("brand", "title", "size")),
          ("Average visibility score", fmt(score, "{:.3f}"))])
    group_bar("brand", "title", "size", "Products per brand")
    group_bar("brand", "rating", "mean", "Average rating per brand")
    if not needs_position():
        top10 = df[df["position"] <= 10].groupby("brand").size().nlargest(10)
        show(px.bar(top10.reset_index(name="products"), x="brand", y="products",
                    title="Brands in the top 10 positions"))
    share = df.groupby(["keyword", "brand"]).size().reset_index(name="listings")
    share["share_pct"] = share["listings"] / share.groupby("keyword")["listings"].transform("sum") * 100
    show(px.bar(share, x="keyword", y="share_pct", color="brand",
                title="Share of voice by keyword (%)"))


def pricing():
    st.title("Pricing analysis")
    discounted = (df["discount"] > 0).mean() * 100 if "discount" in df else None
    kpis([("Average price", fmt(df["price"].mean(), "₹{:,.0f}")),
          ("Highest price", fmt(df["price"].max(), "₹{:,.0f}")),
          ("Discounted products", fmt(discounted, "{:.1f}%"))])
    show(px.box(df, x="brand", y="price", title="Price spread by brand"))
    show(px.scatter(df, x="price", y="rating", color="brand", hover_name="title",
                    title="Price vs rating"))
    if not needs_position():
        show(px.scatter(df, x="position", y="price", color="brand",
                        hover_name="title", title="Price vs ranking"))
    if "discount" in df:
        group_bar("brand", "discount", "mean", "Average discount by brand (%)")


def platforms():
    st.title("Platform analysis")
    kpis([("Total platforms", fmt(df["platform"].nunique())),
          ("Highest rated platform", top_value("platform", "rating", "mean"))])
    group_bar("platform", "title", "size", "Products per platform")
    left, right = st.columns(2)
    with left:
        group_bar("platform", "price", "mean", "Average price (₹)")
    with right:
        group_bar("platform", "rating", "mean", "Average rating")
    mix = df.groupby(["platform", "brand"]).size().reset_index(name="products")
    show(px.bar(mix, x="platform", y="products", color="brand",
                title="Brand mix per platform"))


def visibility():
    st.title("Visibility and ranking")
    score = df["visibility_score"].mean() if "visibility_score" in df else None
    kpis([("Average rating", fmt(df["rating"].mean(), "{:.2f}")),
          ("Average visibility score", fmt(score, "{:.3f}"))])
    if needs_position():
        return
    show(px.histogram(df, x="position", title="Ranking distribution"))
    show(px.scatter(df, x="position", y="rating", color="brand",
                    hover_name="title", title="Rating vs ranking"))
    bubbles = df.dropna(subset=["position", "rating", "reviews"])
    show(px.scatter(bubbles, x="position", y="rating", size="reviews", color="brand",
                    hover_name="title", title="Reviews vs ranking (bubble size = reviews)"))
    group_bar("brand", "visibility_score", "mean", "Visibility score by brand")


def explorer():
    st.title("Product explorer")
    search = st.text_input("Search product titles")
    data = df[df["title"].str.contains(search, case=False, na=False, regex=False)]
    kpis([("Products", fmt(len(data))),
          ("Average price", fmt(data["price"].mean(), "₹{:,.0f}")),
          ("Average rating", fmt(data["rating"].mean(), "{:.2f}"))])
    cols = ["title", "brand", "price", "rating", "reviews", "platform", "discount"]
    data = data.sort_values(["rating", "reviews"], ascending=False)
    table = data[[c for c in cols if c in data]]
    st.caption("Sorted by rating, then reviews. Select a column header to re-sort.")
    st.dataframe(table, width="stretch", hide_index=True)
    st.download_button("Download these products", table.to_csv(index=False),
                       "filtered_products.csv", "text/csv")


def insights():
    st.title("Business insights")
    st.write("These update with your filters.")
    st.markdown(
        f"- **Most listed brand:** {top_value('brand', 'title', 'size')}\n"
        f"- **Highest average rating:** {top_value('brand', 'rating', 'mean')}\n"
        f"- **Platform with most products:** {top_value('platform', 'title', 'size')}\n"
        f"- **Highest average price:** {top_value('brand', 'price', 'mean')}"
    )
    st.caption("A high average from only a few products can mislead. Check the counts.")


def cleaning():
    st.title("Data cleaning")
    st.caption("Compares the raw CSV with the clean table. Filters do not apply here.")
    if not RAW_PATH.exists():
        st.info(f"Raw file not found at {RAW_PATH}.")
        return
    raw = pd.read_csv(RAW_PATH)
    raw.columns = raw.columns.str.strip().str.lower()
    for name, data in [("Raw CSV", raw), ("Clean table", query(f"SELECT * FROM {TABLE}"))]:
        st.subheader(name)
        kpis([("Rows", fmt(len(data))), ("Columns", fmt(data.shape[1])),
              ("Exact duplicate rows", fmt(data.duplicated().sum()))])
        st.dataframe(pd.DataFrame({
            "type": data.dtypes.astype(str),
            "missing": data.isna().sum(),
            "missing %": (data.isna().mean() * 100).round(1),
        }), width="stretch")
        if "platform" in data:
            st.write("Platform names:", ", ".join(sorted(data["platform"].dropna().astype(str).unique())))


def by(col, value, how, ascending=False):
    return df.groupby(col)[value].agg(how).sort_values(ascending=ascending).head(15)


def corr(a, b):
    return f"Correlation between {a} and {b}: {df[a].corr(df[b]):.2f} (near 0 means little linear relationship)."


def top(col):
    return df.nlargest(10, col)[["title", "brand", "platform", col]]


def eda():
    st.title("EDA questions")
    st.caption("Answers update with the filters. Position 1 is the best rank.")
    questions = {
        "1. Products per keyword": lambda: df["keyword"].value_counts(),
        "2. Overall average price": lambda: f"₹{df['price'].mean():,.2f}",
        "3. Price distribution": lambda: df["price"].describe(),
        "4. Average rating": lambda: f"{df['rating'].mean():.2f}",
        "5. Review distribution": lambda: df["reviews"].describe(),
        "6. Most frequent brand": lambda: df["brand"].value_counts().head(10),
        "7. Visibility score by brand": lambda: by("brand", "visibility_score", "mean"),
        "8. Average rating and position by brand": lambda: df.groupby("brand")[[c for c in ["rating", "position"] if c in df]].mean(),
        "9. Brands in the top 10 positions": lambda: df[df["position"] <= 10]["brand"].value_counts(),
        "10. Highest rated brands": lambda: by("brand", "rating", "mean"),
        "11. Price by brand": lambda: df.groupby("brand")["price"].describe(),
        "12. Products per price range": lambda: df["price_range"].value_counts(),
        "13. Price and rating": lambda: corr("price", "rating"),
        "14. Average price per platform": lambda: by("platform", "price", "mean"),
        "15. Highest priced product per keyword": lambda: df.sort_values("price", ascending=False).drop_duplicates("keyword")[["keyword", "title", "price"]],
        "16. Share of discounted products": lambda: f"{(df['discount'] > 0).mean() * 100:.1f}%",
        "17. Rating: discounted vs not": lambda: df.groupby(df["discount"].gt(0).map({True: "Discounted", False: "No discount"}))["rating"].mean(),
        "18. Average discount by brand": lambda: by("brand", "discount", "mean"),
        "19. Average discount by platform": lambda: by("platform", "discount", "mean"),
        "20. Discount and rating": lambda: corr("discount", "rating"),
        "21. Products per platform": lambda: df["platform"].value_counts(),
        "22. Highest rated platform": lambda: by("platform", "rating", "mean"),
        "23. Lowest priced platform": lambda: by("platform", "price", "mean", True),
        "24. Average rating and position by platform": lambda: df.groupby("platform")[[c for c in ["rating", "position"] if c in df]].mean(),
        "25. Brand listings per platform": lambda: pd.crosstab(df["platform"], df["brand"]),
        "26. Rating distribution": lambda: df["rating"].value_counts().sort_index(),
        "27. Highest visibility products": lambda: top("visibility_score"),
        "28. Rating and position": lambda: corr("rating", "position"),
        "29. Reviews and position": lambda: corr("reviews", "position"),
        "30. Factors in top 10 products": lambda: df.dropna(subset=["position"]).groupby(df["position"].dropna().le(10).map({True: "Top 10", False: "Others"}))[["price", "rating", "reviews"]].mean(),
    }
    choice = st.selectbox("Question", list(questions))
    try:
        answer = questions[choice]()
    except KeyError as missing:
        st.info(f"This question needs the column {missing} in your clean data.")
        return
    if isinstance(answer, str):
        st.write(answer)
    else:
        st.dataframe(answer, width="stretch")


def sql_queries():
    st.title("SQL queries")
    st.caption("These run on the full table.")
    queries = {
        "Brand summary": f"""SELECT brand, COUNT(*) AS listings, AVG(price) AS avg_price,
       AVG(rating) AS avg_rating, SUM(reviews) AS total_reviews
FROM {TABLE} GROUP BY brand ORDER BY listings DESC""",
        "Share of voice": f"""SELECT keyword, brand, COUNT(*) AS listings,
       COUNT(*) * 100.0 / SUM(COUNT(*)) OVER (PARTITION BY keyword) AS share_pct
FROM {TABLE} GROUP BY keyword, brand ORDER BY keyword, share_pct DESC""",
        "Platform comparison": f"""SELECT platform, COUNT(*) AS products,
       AVG(price) AS avg_price, AVG(rating) AS avg_rating
FROM {TABLE} GROUP BY platform ORDER BY products DESC""",
    }
    choice = st.selectbox("Query", list(queries))
    st.code(queries[choice], language="sql")
    st.dataframe(query(queries[choice]), width="stretch", hide_index=True)


if not DB_PATH.exists():
    st.error(f"Database not found at {DB_PATH}. Run your notebook to create it.")
    st.stop()

page = st.navigation(
    {
        "Project": [st.Page(home, title="Home", icon=":material/home:", default=True),
                    st.Page(cleaning, title="Data cleaning", icon=":material/cleaning_services:"),
                    st.Page(sql_queries, title="SQL queries", icon=":material/database:")],
        "Dashboard": [st.Page(overview, title="Overview", icon=":material/dashboard:"),
                      st.Page(brands, title="Brand insights", icon=":material/sell:"),
                      st.Page(pricing, title="Pricing analysis", icon=":material/payments:"),
                      st.Page(platforms, title="Platform analysis", icon=":material/storefront:"),
                      st.Page(visibility, title="Visibility and ranking", icon=":material/visibility:"),
                      st.Page(explorer, title="Product explorer", icon=":material/search:")],
        "Findings": [st.Page(eda, title="EDA questions", icon=":material/query_stats:"),
                     st.Page(insights, title="Business insights", icon=":material/lightbulb:")],
    },
    position="sidebar",
)

body, panel = st.columns([4, 1.2], gap="large")

with panel, st.container(border=True):
    where, params = sidebar_filters()
df = add_features(query(f"SELECT * FROM {TABLE}{where}", params))

with body:
    if df.empty:
        st.warning("No products match these filters. Remove one on the right.")
    else:
        page.run()