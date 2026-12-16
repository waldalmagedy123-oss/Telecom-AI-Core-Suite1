import streamlit as st
from core.data_generator import generate_enterprise_telecom_data
from ui.kpi_cards import render_kpi_cards
from ui.sidebar import render_sidebar
from ui.tabs_view import render_tabs

st.set_page_config(
    page_title="Telecom AI-Core Suite v2.2 | Autonomous Network & Revenue Platform",
    page_icon="🛰️",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
        .main-header {
            background: linear-gradient(135deg, #09151e 0%, #163245 50%, #1f4e68 100%);
            padding: 22px;
            border-radius: 14px;
            color: white;
            margin-bottom: 18px;
            border: 1px solid rgba(255,255,255,0.12);
        }
        .badge {
            background-color: #00c896;
            color: #06211a;
            padding: 3px 10px;
            border-radius: 20px;
            font-size: 12px;
            font-weight: bold;
        }
    </style>
    <div class="main-header">
        <span class="badge">ENTERPRISE AUTONOMOUS EDITION v2.2</span>
        <h2 style="margin-top:8px;">🛰️ Telecom AI-Core Suite — منصة التشغيل الذاتي للشبكات والطاقة وحماية الإيرادات</h2>
        <p style="margin-bottom:0;">التنبؤ الزمني بالازدحام، الضبط الذاتي SON، تحليل السبب الجذري RCA، التوأم الرقمي والـ Audit Log، وكشف SIM Box والـ Churn</p>
    </div>
    """,
    unsafe_allow_html=True,
)

if "audit_log" not in st.session_state:
    st.session_state["audit_log"] = []


def main():
    sites_df, forecast_df, cdr_df = generate_enterprise_telecom_data()
    selected_gov, sites_df, cdr_df = render_sidebar(sites_df, cdr_df)

    filtered_sites = sites_df[sites_df["Governorate"].isin(selected_gov)]
    filtered_cdr = cdr_df[cdr_df["Governorate"].isin(selected_gov)]

    saved_revenue_monthly = render_kpi_cards(filtered_sites, filtered_cdr)

    fraud_count = int((filtered_cdr["Fraud_Status"] == "اشتباه SIM Box 🚨").sum())
    high_churn_count = int((filtered_cdr["Churn_Risk_Pct"] >= 70).sum())

    render_tabs(
        filtered_sites=filtered_sites,
        forecast_df=forecast_df,
        filtered_cdr=filtered_cdr,
        fraud_count=fraud_count,
        high_churn_count=high_churn_count,
        saved_revenue_monthly=saved_revenue_monthly,
    )


if __name__ == "__main__":
    main()
  
