import numpy as np
import pandas as pd
from core.ai_engines import calc_health_score


def simulate_site_action(site_row: pd.Series, action_name: str) -> dict:
    sim_prb = float(site_row["PRB_Utilization_Pct"])
    sim_lat = float(site_row["Latency_ms"])
    sim_thr = float(site_row["Throughput_Mbps"])
    sim_diesel = float(site_row["Diesel_Liters_Day"])

    if "CIO" in action_name:
        sim_prb = float(np.clip(sim_prb - 14.0, 15.0, 99.0))
        sim_lat = float(np.clip(sim_lat * 0.78, 8.0, 130.0))
        sim_thr = float(np.clip(sim_thr * 1.18, 10.0, 450.0))
    elif "RET Tilt" in action_name:
        sim_prb = float(np.clip(sim_prb - 9.0, 15.0, 99.0))
        sim_lat = float(np.clip(sim_lat * 0.86, 8.0, 130.0))
        sim_thr = float(np.clip(sim_thr * 1.12, 10.0, 450.0))
    elif "MIMO Micro-Sleep" in action_name:
        sim_diesel = float(np.round(sim_diesel * 0.82, 1))
        sim_prb = float(np.clip(sim_prb + 4.0, 10.0, 99.0))

    sim_health = calc_health_score(
        sim_prb,
        sim_lat,
        float(site_row["Battery_SOH_Pct"]),
        float(site_row["BBU_Temp_C"]),
    )

    guardrail_blocked = (float(site_row["Battery_SOH_Pct"]) < 58.0) or (
        float(site_row["BBU_Temp_C"]) >= 72.0
    )

    return {
        "sim_prb": sim_prb,
        "sim_lat": sim_lat,
        "sim_thr": sim_thr,
        "sim_diesel": sim_diesel,
        "sim_health": sim_health,
        "guardrail_blocked": guardrail_blocked,
    }
  
