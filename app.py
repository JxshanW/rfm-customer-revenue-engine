import os
import sqlite3
import pandas as pd
import plotly.express as px
import streamlit as st
from src.pipeline import run_etl_pipeline

st.set_page_config(page_title="RFM Segmentation & Data Quality Engine", layout="wide")

if not os.path.exists("data/ecommerce_rfm.db"):
    run_etl_pipeline()

@st.cache_data
def run_sql(query):
    conn = sqlite3.connect("data/ecommerce_rfm.db")
    df = pd.read_sql_query(query, conn)
    conn.close()
    return df

st.title("🛍️ Customer RFM Segmentation & Data Quality Analytics Engine")
st.markdown("**End-to-End Business & Data Analytics Solution** | `SQLite (Multi-Table Joins & NTILE)` · `Python ETL` · `Plotly` · `Streamlit`")

# Load RFM Master Table via SQL
rfm_query = """
WITH customer_rfm AS (
    SELECT 
        c.customer_id,
        c.city,
        c.acquisition_channel,
        CAST(julianday('2026-11-01') - julianday(MAX(o.order_date)) AS INTEGER) AS recency_days,
        COUNT(o.order_id) AS frequency,
        ROUND(SUM(o.net_revenue_inr), 2) AS monetary_inr
    FROM customers c
    INNER JOIN orders o ON c.customer_id = o.customer_id
    WHERE o.order_status = 'Completed'
    GROUP BY c.customer_id, c.city, c.acquisition_channel
),
rfm_scores AS (
    SELECT 
        *,
        NTILE(4) OVER (ORDER BY recency_days DESC) AS r_score,
        NTILE(4) OVER (ORDER BY frequency ASC) AS f_score,
        NTILE(4) OVER (ORDER BY monetary_inr ASC) AS m_score
    FROM customer_rfm
)
SELECT 
    customer_id, city, acquisition_channel, recency_days, frequency, monetary_inr,
    (r_score + f_score + m_score) AS total_rfm_score,
    CASE 
        WHEN r_score >= 3 AND f_score >= 3 AND m_score >= 3 THEN 'Champions (VIP)'
        WHEN f_score >= 3 AND m_score >= 2 THEN 'Loyal Customers'
        WHEN r_score <= 2 AND m_score >= 3 THEN 'At-Risk High Spenders'
        ELSE 'Regular / Hibernating'
    END AS customer_segment
FROM rfm_scores;
"""
rfm_df = run_sql(rfm_query)
audit_df = run_sql("SELECT * FROM data_quality_audit;").iloc[0]

# Top Executive KPIs
c1, c2, c3, c4 = st.columns(4)
c1.metric("Active Buying Customers", f"{len(rfm_df):,}")
c2.metric("Total Net Revenue", f"₹{int(rfm_df['monetary_inr'].sum()):,}")
c3.metric("Avg Customer Lifetime Value", f"₹{int(rfm_df['monetary_inr'].mean()):,}")
c4.metric("Dirty Records Cleaned", f"{int(audit_df['duplicates_removed'] + audit_df['corrupt_rows_removed'] + audit_df['missing_cities_imputed']):,}")

st.divider()

tab1, tab2, tab3, tab4 = st.tabs([
    "🎯 RFM Customer Segments",
    "🧹 Data Quality Audit Log",
    "💸 Discount & City Performance",
    "📥 Actionable Target List"
])

with tab1:
    st.subheader("Customer Segmentation by Recency, Frequency & Monetary Value (SQL NTILE)")
    seg_summary = rfm_df.groupby("customer_segment", as_index=False).agg(
        customers=("customer_id", "count"),
        total_revenue_inr=("monetary_inr", "sum"),
        avg_spend_inr=("monetary_inr", "mean"),
        avg_days_since_order=("recency_days", "mean")
    ).round(1)

    col1, col2 = st.columns(2)
    with col1:
        fig_rev = px.bar(
            seg_summary, x="customer_segment", y="total_revenue_inr", color="customer_segment",
            text_auto=True, title="Total Net Revenue Contribution by Segment (₹)"
        )
        st.plotly_chart(fig_rev, use_container_width=True)
    with col2:
        fig_cnt = px.pie(
            seg_summary, names="customer_segment", values="customers",
            title="Customer Base Distribution (%)", hole=0.4
        )
        st.plotly_chart(fig_cnt, use_container_width=True)

    st.dataframe(seg_summary, use_container_width=True)

with tab2:
    st.subheader("Automated ETL Data Cleaning & Integrity Report")
    st.info("Raw transactional data contained duplicate order IDs, corrupted negative prices, and missing city tags. All anomalies were isolated before loading into SQLite.")
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Raw Order Rows Ingested", f"{int(audit_df['raw_orders']):,}")
    m2.metric("Duplicate Orders Removed", f"{int(audit_df['duplicates_removed'])}")
    m3.metric("Negative/Corrupt Prices Dropped", f"{int(audit_df['corrupt_rows_removed'])}")
    m4.metric("Missing City Values Imputed", f"{int(audit_df['missing_cities_imputed'])}")

with tab3:
    col_a, col_b = st.columns(2)
    with col_a:
        st.subheader("Impact of Discount Tiers on Net Revenue")
        disc_df = run_sql("""
        SELECT discount_pct || '%' AS discount_tier, COUNT(order_id) AS completed_orders,
               ROUND(AVG(net_revenue_inr), 0) AS avg_order_value_inr,
               ROUND(SUM(net_revenue_inr), 0) AS total_net_revenue_inr
        FROM orders WHERE order_status = 'Completed'
        GROUP BY discount_pct ORDER BY discount_pct;
        """)
        fig_disc = px.bar(disc_df, x="discount_tier", y="total_net_revenue_inr", color="avg_order_value_inr", text_auto=True)
        st.plotly_chart(fig_disc, use_container_width=True)

    with col_b:
        st.subheader("City-Level Revenue & Support Ticket Volume")
        city_df = run_sql("""
        SELECT c.city, COUNT(DISTINCT c.customer_id) AS customers,
               COUNT(DISTINCT t.ticket_id) AS support_tickets,
               ROUND(SUM(CASE WHEN o.order_status = 'Completed' THEN o.net_revenue_inr ELSE 0 END), 0) AS net_revenue_inr
        FROM customers c
        LEFT JOIN orders o ON c.customer_id = o.customer_id
        LEFT JOIN support_logs t ON c.customer_id = t.customer_id
        GROUP BY c.city ORDER BY net_revenue_inr DESC;
        """)
        st.dataframe(city_df, use_container_width=True)

with tab4:
    st.subheader("Export Targeted Marketing & Retention Lists")
    selected_seg = st.selectbox("Select Customer Segment to Export:", rfm_df["customer_segment"].unique())
    filtered = rfm_df[rfm_df["customer_segment"] == selected_seg].sort_values(by="monetary_inr", ascending=False)
    st.write(f"Showing **{len(filtered)}** customers in **{selected_seg}**:")
    st.dataframe(filtered.head(50), use_container_width=True)
    csv = filtered.to_csv(index=False).encode("utf-8")
    st.download_button("⬇️ Download Full Segment CSV", data=csv, file_name=f"{selected_seg.lower().replace(' ', '_')}.csv", mime="text/csv")