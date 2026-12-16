import numpy as np
import pandas as pd


def enrich_customer_experience(
    cdr_df: pd.DataFrame, sites_df: pd.DataFrame, seed: int = 42
) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    out = cdr_df.copy()

    # ربط متوسط صحة الشبكة والتأخير في محافظة كل مشترك (QoS -> QoE Bridge)
    if len(sites_df) > 0:
        gov_qos = (
            sites_df.groupby("Governorate")
            .agg(
                Gov_Avg_SHI=("Health_Score", "mean"),
                Gov_Avg_Latency=("Latency_ms", "mean"),
                Gov_Avg_Throughput=("Throughput_Mbps", "mean"),
            )
            .reset_index()
        )
        out = out.merge(gov_qos, on="Governorate", how="left")
        out["Gov_Avg_SHI"] = out["Gov_Avg_SHI"].fillna(75.0)
        out["Gov_Avg_Latency"] = out["Gov_Avg_Latency"].fillna(35.0)
        out["Gov_Avg_Throughput"] = out["Gov_Avg_Throughput"].fillna(120.0)
    else:
        out["Gov_Avg_SHI"] = 75.0
        out["Gov_Avg_Latency"] = 35.0
        out["Gov_Avg_Throughput"] = 120.0

    # حساب مؤشر جودة تجربة العميل (Customer Experience Index: 0 - 100)
    complaint_penalty = np.clip(out["Complaints_30d"] * 12.0, 0, 42)
    drop_penalty = np.clip(out["Usage_Drop_Pct"] * 0.45, 0, 28)
    network_bonus = np.clip((out["Gov_Avg_SHI"] - 50.0) * 0.4, -15, 20)
    out["CXI_Score"] = np.round(
        np.clip(88.0 - complaint_penalty - drop_penalty + network_bonus, 5.0, 100.0), 1
    )

    # تصنيف موضوع الشكوى ومشاعر العميل (NLP / Rule-based Sentiment & Topic)
    def classify_complaint_topic(r: pd.Series) -> str:
        if r["Fraud_Status"] == "اشتباه SIM Box 🚨":
            return "حساب محظور أمنياً (Fraud Exclusion)"
        if r["Complaints_30d"] >= 3 and r["Gov_Avg_Latency"] > 42:
            return "بطء الإنترنت وازدحام الشبكة (Data/RAN QoE)"
        if r["Complaints_30d"] >= 2 and r["Usage_Drop_Pct"] > 35:
            return "تكرار انقطاع الخدمة وتراجع الاستهلاك"
        if r["Complaints_30d"] >= 1:
            return "استفسار باقات أو فوترة (Billing/Service)"
        return "تجربة مستقرة (بدون شكاوى)"

    def classify_sentiment(r: pd.Series) -> str:
        if r["Fraud_Status"] == "اشتباه SIM Box 🚨":
            return "مستبعد (Fraud)"
        if r["CXI_Score"] < 45:
            return "سلبي حرج 😡"
        if r["CXI_Score"] < 70:
            return "محايد / متذبذب 😐"
        return "إيجابي راضٍ 😊"

    # محرك التوصية بالعرض الأنسب (Next Best Offer - NBO)
    def recommend_next_best_offer(r: pd.Series) -> str:
        if r["Fraud_Status"] == "اشتباه SIM Box 🚨":
            return "⛔ لا يُمنح أي عرض — تحويل للحظر الأمني"
        if r["Churn_Risk_Pct"] >= 70:
            if r["Gov_Avg_Latency"] > 42 or r["Complaints_30d"] >= 3:
                return "🎁 باقة بيانات تعويضية 5GB + أولوية دعم فني"
            if r["Usage_Drop_Pct"] > 40:
                return "💎 خصم 30% على تجديد الباقة الشهرية (عرض استعادة)"
            return "📞 اتصال استباقي من فريق العناية بالعملاء + 200 دقيقة مجانية"
        if r["Churn_Risk_Pct"] >= 45:
            return "✨ ترقية باقة ذكية بنقاط ولاء مضاعفة"
        return "✅ إبقاء على الخطة الحالية (مشترك مستقر)"

    out["Complaint_Topic"] = out.apply(classify_complaint_topic, axis=1)
    out["Customer_Sentiment"] = out.apply(classify_sentiment, axis=1)
    out["Next_Best_Offer"] = out.apply(recommend_next_best_offer, axis=1)

    # تقدير القيمة الشهرية للعميل (ARPU USD) لحساب الإيراد المعرض للخطر
    out["Est_ARPU_USD"] = np.round(rng.uniform(4.5, 22.0, len(out)), 2)
    return out
  
