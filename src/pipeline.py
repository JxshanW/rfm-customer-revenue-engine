import os
import sqlite3
import numpy as np
import pandas as pd

def run_etl_pipeline():
    os.makedirs("data", exist_ok=True)
    np.random.seed(42)

    # 1. Generate Customers Table (3,000 customers)
    n_customers = 3000
    cities = ["Bengaluru", "Mumbai", "Delhi NCR", "Hyderabad", "Pune", "Chandigarh", None]
    channels = ["Organic", "Instagram Ads", "Google Search", "Referral"]

    raw_customers = pd.DataFrame({
        "customer_id": [f"CUST_{1000 + i}" for i in range(n_customers)],
        "city": np.random.choice(cities, size=n_customers, p=[0.24, 0.22, 0.20, 0.14, 0.10, 0.06, 0.04]),
        "signup_date": pd.to_datetime("2026-01-01") + pd.to_timedelta(np.random.randint(0, 180, size=n_customers), unit="D"),
        "acquisition_channel": np.random.choice(channels, size=n_customers, p=[0.35, 0.25, 0.25, 0.15])
    })

    # 2. Generate Orders Table (12,000 transactions + injected messy rows)
    n_orders = 12000
    categories = ["Electronics", "Fashion", "Home & Kitchen", "Beauty & Care"]
    statuses = ["Completed", "Completed", "Completed", "Cancelled", "Refunded"]

    raw_orders = pd.DataFrame({
        "order_id": [f"ORD_{50000 + i}" for i in range(n_orders)],
        "customer_id": np.random.choice(raw_customers["customer_id"], size=n_orders),
        "order_date": pd.to_datetime("2026-04-01") + pd.to_timedelta(np.random.randint(0, 210, size=n_orders), unit="D"),
        "category": np.random.choice(categories, size=n_orders),
        "discount_pct": np.random.choice([0, 5, 10, 20, 30], size=n_orders, p=[0.35, 0.25, 0.20, 0.15, 0.05]),
        "gross_amount_inr": np.random.randint(450, 8500, size=n_orders),
        "order_status": np.random.choice(statuses, size=n_orders, p=[0.78, 0.05, 0.05, 0.07, 0.05])
    })

    # Inject 350 duplicate order rows & 80 corrupted negative amounts
    duplicates = raw_orders.sample(350, random_state=42)
    raw_orders = pd.concat([raw_orders, duplicates], ignore_index=True)
    corrupt_idx = np.random.choice(raw_orders.index, size=80, replace=False)
    raw_orders.loc[corrupt_idx, "gross_amount_inr"] = -999

    # 3. Generate Support Logs Table (2,200 tickets)
    n_tickets = 2200
    raw_tickets = pd.DataFrame({
        "ticket_id": [f"TKT_{8000 + i}" for i in range(n_tickets)],
        "customer_id": np.random.choice(raw_customers["customer_id"], size=n_tickets),
        "issue_type": np.random.choice(["Delivery Delay", "Refund Query", "Product Defect", "Payment Issue"], size=n_tickets),
        "resolution_hours": np.random.randint(2, 72, size=n_tickets)
    })

    # --- DATA CLEANING & QUALITY AUDIT ---
    raw_order_count = len(raw_orders)
    missing_cities_fixed = int(raw_customers["city"].isna().sum())

    # Clean Customers
    clean_customers = raw_customers.copy()
    clean_customers["city"] = clean_customers["city"].fillna("Unknown / Tier-2")
    clean_customers["signup_date"] = clean_customers["signup_date"].dt.strftime("%Y-%m-%d")

    # Clean Orders: remove duplicates, remove corrupted amounts, calculate net revenue
    clean_orders = raw_orders.drop_duplicates(subset=["order_id"]).copy()
    duplicates_removed = raw_order_count - len(clean_orders)

    corrupt_removed = int((clean_orders["gross_amount_inr"] <= 0).sum())
    clean_orders = clean_orders[clean_orders["gross_amount_inr"] > 0].copy()

    clean_orders["net_revenue_inr"] = (
        clean_orders["gross_amount_inr"] * (1 - clean_orders["discount_pct"] / 100.0)
    ).round(2)
    clean_orders["order_date"] = clean_orders["order_date"].dt.strftime("%Y-%m-%d")

    audit_log = pd.DataFrame([{
        "raw_orders": raw_order_count,
        "clean_orders": len(clean_orders),
        "duplicates_removed": duplicates_removed,
        "corrupt_rows_removed": corrupt_removed,
        "missing_cities_imputed": missing_cities_fixed
    }])

    # Save all clean tables to SQLite
    conn = sqlite3.connect("data/ecommerce_rfm.db")
    clean_customers.to_sql("customers", conn, if_exists="replace", index=False)
    clean_orders.to_sql("orders", conn, if_exists="replace", index=False)
    raw_tickets.to_sql("support_logs", conn, if_exists="replace", index=False)
    audit_log.to_sql("data_quality_audit", conn, if_exists="replace", index=False)
    conn.close()
    print("ETL Pipeline complete: data/ecommerce_rfm.db built successfully.")

if __name__ == "__main__":
    run_etl_pipeline()