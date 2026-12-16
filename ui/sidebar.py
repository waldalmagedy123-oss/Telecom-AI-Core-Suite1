import pandas as pd
import streamlit as st
from core.ai_engines import enrich_cdr_dataframe, enrich_sites_dataframe

REQUIRED_KPI_COLS = {
    "Site_ID",
    "Governorate",
    "PRB_Utilization_Pct",
    "SINR_dB",
    "Latency_ms",
    "Throughput_Mbps",
    "Battery_SOH_Pct",
    "BBU_Temp_C",
    "Diesel_Liters_Day",
    "Solar_Share_Pct",
}

REQUIRED_CDR_COLS = {
    "MSISDN",
    "Governorate",
    "Outgoing_Calls_Hr",
    "Incoming_Calls_Hr",
    "Unique_Cells_24h",
    "Avg_Call_Sec",
    "Complaints_30d",
    "Usage_Drop_Pct",
}


def render_sidebar(sites_df: pd.DataFrame, cdr_df: pd.DataFrame):
    st.sidebar.header("⚙️ مركز التحكم والبيانات الحية")
    selected_gov = st.sidebar.multiselect(
        "تصفية النطاق الجغرافي (المحافظات):",
        options=sites_df["Governorate"].unique(),
        default=sites_df["Governorate"].unique(),
    )

    uploaded_kpi = st.sidebar.file_uploader("📂 رفع ملف KPIs الشبكة والطاقة (CSV)", type=["csv"])
    if uploaded_kpi is not None:
        try:
            custom_kpi = pd.read_csv(uploaded_kpi)
            if REQUIRED_KPI_COLS.issubset(set(custom_kpi.columns)):
                sites_df = enrich_sites_dataframe(custom_kpi, seed=42)
                st.sidebar.success("تم تحليل ملف KPIs الحقيقي بنجاح!")
            else:
                missing = sorted(list(REQUIRED_KPI_COLS - set(custom_kpi.columns)))
                st.sidebar.error(f"أعمدة ناقصة في ملف KPIs: {', '.join(missing)}")
        except Exception as exc:
            st.sidebar.error(f"تعذر قراءة ملف KPIs: {exc}")

    uploaded_cdr = st.sidebar.file_uploader("📂 رفع ملف CDR للمشتركين (CSV)", type=["csv"])
    if uploaded_cdr is not None:
        try:
            custom_cdr = pd.read_csv(uploaded_cdr)
            if REQUIRED_CDR_COLS.issubset(set(custom_cdr.columns)):
                cdr_df = enrich_cdr_dataframe(custom_cdr, seed=42)
                st.sidebar.success("تم تحليل ملف CDR الحقيقي بنجاح!")
            else:
                missing = sorted(list(REQUIRED_CDR_COLS - set(custom_cdr.columns)))
                st.sidebar.error(f"أعمدة ناقصة في ملف CDR: {', '.join(missing)}")
        except Exception as exc:
            st.sidebar.error(f"تعذر قراءة ملف CDR: {exc}")

    return selected_gov, sites_df, cdr_df
          
