import numpy as np
import pandas as pd
import streamlit as st
from core.ai_engines import enrich_cdr_dataframe, enrich_sites_dataframe


def generate_24h_forecast(seed: int = 42) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    hours = np.arange(0, 24)
    base_curve = (
        42
        + 28 * np.sin((hours - 8) * np.pi / 12) ** 2
        + 18 * np.sin((hours - 19) * np.pi / 5) ** 2
    )
    return pd.DataFrame(
        {
            "Hour": [f"{h:02d}:00" for h in hours],
            "Hour_Num": hours,
            "Historical_Avg_PRB": np.round(base_curve + rng.normal(0, 2, 24), 1),
            "AI_Predicted_PRB": np.round(
                np.clip(base_curve + 3.5 + rng.normal(0, 1.5, 24), 15, 99), 1
            ),
            "Predicted_Latency_ms": np.round(14 + (base_curve / 100) ** 3 * 65, 1),
        }
    )


@st.cache_data
def generate_enterprise_telecom_data(seed: int = 42):
    rng = np.random.default_rng(seed)
    governorates = ["صنعاء", "إب", "تعز", "عدن", "الحديدة"]
    n_sites = 200

    gov_list = rng.choice(governorates, n_sites)
    site_ids = [f"SITE_{gov[:2]}_{100 + i}" for i, gov in enumerate(gov_list)]

    prb_util = np.round(rng.uniform(22, 98, n_sites), 1)
    sinr_db = np.round(
        np.clip(24 - prb_util * 0.16 + rng.normal(0, 2, n_sites), -3, 28), 1
    )
    latency_ms = np.round(
        np.clip(12 + (prb_util / 100) ** 3 * 70 + rng.normal(0, 3, n_sites), 10, 130),
        1,
    )
    throughput_mbps = np.round(
        np.clip((100 - prb_util * 0.5) * (sinr_db / 10) * 6, 8, 420), 1
    )
    battery_soh = np.round(rng.uniform(50, 99, n_sites), 1)
    bbu_temp = np.round(rng.uniform(34, 77, n_sites), 1)
    diesel_liters_day = np.round(rng.uniform(7, 46, n_sites), 1)
    solar_share_pct = np.round(rng.uniform(20, 88, n_sites), 1)

    raw_sites = pd.DataFrame(
        {
            "Site_ID": site_ids,
            "Governorate": gov_list,
            "PRB_Utilization_Pct": prb_util,
            "SINR_dB": sinr_db,
            "Latency_ms": latency_ms,
            "Throughput_Mbps": throughput_mbps,
            "Battery_SOH_Pct": battery_soh,
            "BBU_Temp_C": bbu_temp,
            "Diesel_Liters_Day": diesel_liters_day,
            "Solar_Share_Pct": solar_share_pct,
        }
    )
    sites_df = enrich_sites_dataframe(raw_sites, seed=seed)
    forecast_df = generate_24h_forecast(seed=seed)

    n_subs = 500
    sub_ids = [f"77{rng.integers(1000000, 9999999)}" for _ in range(n_subs)]
    outgoing_calls_hr = rng.poisson(3, n_subs)
    incoming_calls_hr = rng.poisson(3, n_subs)
    unique_cells_visited = rng.integers(1, 15, n_subs)
    call_duration_avg_sec = rng.uniform(40, 240, n_subs)
    complaint_tickets_30d = rng.choice([0, 0, 0, 1, 2, 3, 4], n_subs)
    usage_drop_pct = np.round(rng.uniform(-10, 65, n_subs), 1)

    fraud_indices = rng.choice(n_subs, 20, replace=False)
    outgoing_calls_hr[fraud_indices] = rng.integers(48, 110, 20)
    incoming_calls_hr[fraud_indices] = rng.choice([0, 1], 20)
    unique_cells_visited[fraud_indices] = 1
    call_duration_avg_sec[fraud_indices] = rng.uniform(180, 420, 20)

    raw_cdr = pd.DataFrame(
        {
            "MSISDN": sub_ids,
            "Governorate": rng.choice(governorates, n_subs),
            "Outgoing_Calls_Hr": outgoing_calls_hr,
            "Incoming_Calls_Hr": incoming_calls_hr,
            "Unique_Cells_24h": unique_cells_visited,
            "Avg_Call_Sec": np.round(call_duration_avg_sec, 1),
            "Complaints_30d": complaint_tickets_30d,
            "Usage_Drop_Pct": usage_drop_pct,
        }
    )
    cdr_df = enrich_cdr_dataframe(raw_cdr, seed=seed)

    return sites_df, forecast_df, cdr_df
  
