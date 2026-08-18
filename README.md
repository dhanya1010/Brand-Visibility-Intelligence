# Brand Visibility Intelligence

## Overview
A short description of what this project does — e.g. cleaning and analyzing product listing data 
across e-commerce platforms (Amazon, Flipkart, Croma, Reliance Digital) to measure brand visibility 
and ranking performance for a set of search keywords.

## Project Structure
- `data/` — raw and cleaned datasets
- `notebooks/` — Jupyter notebooks for cleaning, EDA, and analysis
- `sql/` — SQL queries for reporting
- `dashboard/` — dashboard files/configs
- `reports/` — generated reports and outputs
- `src/` — reusable Python scripts/modules

## Data
- `brand_dirty_dataset.csv` — raw scraped product data
- `clean_brand_data.csv` — cleaned dataset (output of `01_data_cleaning.ipynb`)
- `api_products.csv` — supplementary product data from API

## Cleaning Steps (01_data_cleaning.ipynb)
- Removed duplicate rows
- Standardized `platform` and `delivery` text
- Converted `price`, `rating`, `reviews` to numeric
- Handled missing values (see notebook for details)

## Next Steps
- Exploratory data analysis
- Brand visibility scoring
- Dashboard/report generation

# Brand Visibility Intelligence

A data pipeline analyzing brand visibility across e-commerce platforms (Amazon, Flipkart, 
Croma, Reliance Digital) for 5 product categories, using cleaned listing data to measure 
each brand's market presence, pricing, and customer sentiment.

## Project Structure
- `data/` — raw and cleaned datasets
- `notebooks/` — data cleaning and EDA notebooks
- `sql/` — SQLite database and validation queries
- `dashboard/` — Streamlit dashboard app
- `reports/` — exported summary tables and charts

## Pipeline

### 1. Data Cleaning (`notebooks/01_data_cleaning.ipynb`)
- Removed 34 exact duplicate rows
- Standardized `platform` and `delivery` text
- Converted `price`, `rating`, `reviews` to numeric
- Fixed corrupted price values (-999 placeholders, unrealistic outliers >100,000)
- Filled missing `reviews` with 0, missing `rating` with keyword-level median
- Left genuinely missing `price` as NaN with a `price_missing` flag
- Output: `data/clean_brand_data.csv`

### 2. Exploratory Analysis (`notebooks/02_eda.ipynb`)
- Extracted `brand` from product titles
- Computed brand-level summary (listings, avg