import pandas as pd
import streamlit as st


def render_kpi_cards(filtered_sites: pd.DataFrame, filtered_cdr: pd.DataFrame) -> float:
    c1, c2, c3, c4, c5, c6 = st.columns(6)

    congested_count = int((filtered_sites["PRB_Utilization_Pct"] > 85).sum())
    maintenance_count = int(
        ((filtered_sites["BBU_Temp_C"] >= 68) | (filtered_sites["Battery_SOH_Pct"] < 62)).sum()
    )
    avg_health = float(filtered_sites["Health_Score"].mean()) if len(filtered_sites) > 0 else 0.0
    fraud_count = int((filtered_cdr["Fraud_Status"] == "اشتباه SIM Box 🚨").sum())
    high_churn_count = int((filtered_cdr["Churn_Risk_Pct"] >= 70).sum())
    saved_revenue_monthly = float(filtered_cdr["Estimated_Daily_Loss_USD"].sum() * 30)

    c1.metric("🩺 صحة الشبكة (SHI)", f"{avg_health:.1f}/100", "مؤشر موحد")
    c2.metric("📶 خلايا مزدحمة", f"{congested_count}", ">85% PRB")
    c3.metric("🔋 صيانة تنبؤية", f"{maintenance_count} برج", "إنذار 48 ساعة")
    c4.metric("🚨 شرائح SIM Box", f"{fraud_count}", "حظر فوري")
    c5.metric("📉 خطر Churn", f"{high_churn_count}", "مغادرة محتملة")
    c6.metric("💰 الإيراد المحمي/شهر", f"${saved_revenue_monthly:,.0f}", "+ وفورات وقود")

    return saved_revenue_monthly
  
