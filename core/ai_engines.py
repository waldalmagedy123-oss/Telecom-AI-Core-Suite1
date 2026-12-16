import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest


def calc_health_score(prb: float, latency: float, soh: float, temp: float) -> float:
    prb_penalty = np.clip((prb - 50) * 0.55, 0, 30)
    lat_penalty = np.clip((latency - 25) * 0.45, 0, 25)
    bat_penalty = np.clip((85 - soh) * 0.65, 0, 25)
    temp_penalty = np.clip((temp - 50) * 0.85, 0, 20)
    return float(
        np.round(
            np.clip(100 - (prb_penalty + lat_penalty + bat_penalty + temp_penalty), 5, 100),
            1,
        )
    )


def _detect_rca(r: pd.Series) -> str:
    reasons = []
    if r["PRB_Utilization_Pct"] > 85:
        reasons.append("تشبّع موارد الراديو (High PRB)")
    if r["Latency_ms"] > 50:
        reasons.append("ارتفاع زمن التأخير (Backhaul/RAN Latency)")
    if r["SINR_dB"] < 5:
        reasons.append("تداخل إشارة أو ضعف جودة راديوية (Low SINR)")
    if r["BBU_Temp_C"] >= 68:
        reasons.append("إجهاد حراري لوحدة BBU")
    if r["Battery_SOH_Pct"] < 62:
        reasons.append("تراجع صحة البطاريات (Battery SOH)")
    return " | ".join(reasons) if reasons else "لا يوجد سبب جذري حرج"


def _compute_son_parameters(r: pd.Series) -> str:
    if r["PRB_Utilization_Pct"] > 90:
        return "CIO: +4 dB | RET Tilt: +2° | Offload F2"
    if r["PRB_Utilization_Pct"] > 85:
        return "CIO: +2 dB | RET Tilt: +1° | Load Balance"
    if r["SINR_dB"] < 5:
        return "PCI Mod3 Check | Power Boost +1.5 dB"
    if r["PRB_Utilization_Pct"] < 35:
        return "MIMO Micro-Sleep (2T2R) | Save ~18% Power"
    return "Optimal RF Parameters (No Change)"


def _decide_composite_action(r: pd.Series) -> str:
    actions = []
    if r["BBU_Temp_C"] >= 68 or r["Battery_SOH_Pct"] < 62:
        actions.append("صيانة تنبؤية عاجلة (بطارية/تبريد)")
    if r["PRB_Utilization_Pct"] > 85 and r["Latency_ms"] > 50:
        actions.append("توجيه ترافيك آلي (SON Load Balancing)")
    elif r["PRB_Utilization_Pct"] < 35:
        actions.append("توفير طاقة ليلي (MIMO Micro-Sleep)")
    return " + ".join(actions) if actions else "تشغيل مثالي مستقر"


def enrich_sites_dataframe(df: pd.DataFrame, seed: int = 42) -> pd.DataFrame:
    out = df.copy()

    iso = IsolationForest(contamination=0.08, random_state=seed)
    features = ["PRB_Utilization_Pct", "Latency_ms", "Battery_SOH_Pct", "BBU_Temp_C"]
    out["Anomaly_Flag"] = np.where(
        iso.fit_predict(out[features]) == -1, "شذوذ حرج ⚠️", "طبيعي ✅"
    )

    out["Health_Score"] = [
        calc_health_score(p, l, s, t)
        for p, l, s, t in zip(
            out["PRB_Utilization_Pct"],
            out["Latency_ms"],
            out["Battery_SOH_Pct"],
            out["BBU_Temp_C"],
        )
    ]

    out["Root_Cause_RCA"] = out.apply(_detect_rca, axis=1)
    out["SON_RF_Tuning"] = out.apply(_compute_son_parameters, axis=1)
    out["MAPK_Agent_Decision"] = out.apply(_decide_composite_action, axis=1)
    return out


def enrich_cdr_dataframe(df: pd.DataFrame, seed: int = 42) -> pd.DataFrame:
    out = df.copy()
    out["Out_In_Ratio"] = np.round(
        out["Outgoing_Calls_Hr"] / (out["Incoming_Calls_Hr"] + 0.5), 2
    )
    cdr_iso = IsolationForest(contamination=0.04, random_state=seed)
    cdr_feats = [
        "Outgoing_Calls_Hr",
        "Incoming_Calls_Hr",
        "Unique_Cells_24h",
        "Out_In_Ratio",
    ]
    out["Fraud_Status"] = np.where(
        cdr_iso.fit_predict(out[cdr_feats]) == -1,
        "اشتباه SIM Box 🚨",
        "مشترك طبيعي",
    )
    out["Estimated_Daily_Loss_USD"] = np.where(
        out["Fraud_Status"] == "اشتباه SIM Box 🚨",
        np.round(out["Outgoing_Calls_Hr"] * 2.4, 2),
        0.0,
    )
    out["Churn_Risk_Pct"] = np.clip(
        np.round(out["Complaints_30d"] * 18 + out["Usage_Drop_Pct"] * 0.75, 1),
        2,
        98,
    )
    return out
  
