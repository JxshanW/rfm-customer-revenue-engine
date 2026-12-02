# Customer RFM Segmentation & Data Cleaning Engine

**Live Dashboard:** https://rfm-customer-revenue-engine.streamlit.app/

## About This Project
I built this project to practice solving two everyday problems in data analytics: cleaning messy raw datasets and segmenting customers based on their buying behavior. 

Instead of starting with clean CSV files, I generated three connected tables (`customers`, `orders`, and `support_logs`) with realistic data errors—like duplicate order IDs, negative prices, and missing city names—and built a Python + SQL pipeline to clean, analyze, and visualize them in an interactive Streamlit app.

## Screenshots

### RFM Customer Segments
![RFM Customer Segments](assets/rfm_segments.png)

### Data Quality Audit & Discount Analysis
![Data Quality Audit](assets/data_audit.png)

## What It Does
* **Data Cleaning & Audit (`Python` & `Pandas`):** Automatically removes duplicate orders, drops corrupted negative price rows, fills missing city values, and logs a summary of everything cleaned before saving to SQLite.
* **Customer Segmentation (`SQLite`):** Uses SQL joins, CTEs, and `NTILE(4)` window functions to score customers on **Recency** (how recently they bought), **Frequency** (how often they buy), and **Monetary** (how much they spend), grouping them into *Champions*, *Loyal Customers*, *At-Risk High Spenders*, and *Hibernating*.
* **Interactive Dashboard (`Streamlit` & `Plotly`):** Lets users explore segment revenue, check how discount tiers affect net revenue, view city-wise support tickets, and download targeted customer lists as CSV files.

## Project Structure
```text
rfm-customer-revenue-engine/
├── assets/              # Dashboard screenshots
├── sql/
│   └── rfm_queries.sql  # SQL queries (JOINs, CTEs, NTILE)
├── src/
│   └── pipeline.py      # Data generation, cleaning & SQLite setup
├── app.py               # Streamlit web app
└── requirements.txt     # Required Python libraries
