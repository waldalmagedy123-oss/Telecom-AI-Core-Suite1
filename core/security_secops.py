import hashlib
import numpy as np
import pandas as pd


def mask_msisdn(msisdn: str) -> str:
    s = str(msisdn)
    if len(s) >= 6:
        return f"{s[:3]}****{s[-2:]}"
    return "***MASKED***"


def hash_identifier(value: str) -> str:
    return hashlib.sha256(str(value).encode("utf-8")).hexdigest()[:16]


def generate_siem_security_logs(seed: int = 42) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    n_events = 120

    users = [
        "eng_noc_01",
        "eng_ran_02",
        "admin_core_01",
        "billing_op_04",
        "vendor_support_02",
        "unknown_ext_ip",
    ]
    systems = [
        "OSS_RAN_Controller",
        "Core_HLR_HSS",
        "Billing_CDR_DB",
        "Tower_Power_SCADA",
        "API_Gateway",
    ]
    event_types = [
        "Normal_KPI_Query",
        "SON_Parameter_Update",
        "Failed_SSH_Login_Burst",
        "Bulk_CDR_Export_OffHours",
        "Privilege_Escalation_Attempt",
        "Config_Checksum_Mismatch",
    ]

    user_col = rng.choice(users, n_events, p=[0.28, 0.25, 0.15, 0.18, 0.09, 0.05])
    sys_col = rng.choice(systems, n_events)
    ev_col = rng.choice(event_types, n_events, p=[0.48, 0.24, 0.10, 0.08, 0.05, 0.05])
    records_accessed = rng.integers(10, 500, n_events)
    off_hours = rng.choice([0, 1], n_events, p=[0.82, 0.18])

    # حقن حوادث أمنية واضحة (تهديد داخلي + هجوم خارجي + تلاعب بالإعدادات)
    for idx in [5, 19, 34, 52, 77, 95, 108]:
        if idx % 2 == 0:
            user_col[idx] = "billing_op_04"
            sys_col[idx] = "Billing_CDR_DB"
            ev_col[idx] = "Bulk_CDR_Export_OffHours"
            records_accessed[idx] = int(rng.integers(25000, 90000))
            off_hours[idx] = 1
        else:
            user_col[idx] = "unknown_ext_ip"
            sys_col[idx] = "Core_HLR_HSS"
            ev_col[idx] = "Failed_SSH_Login_Burst"
            records_accessed[idx] = int(rng.integers(120, 400))
            off_hours[idx] = 1

    df = pd.DataFrame(
        {
            "Event_ID": [f"SEC-{1000 + i}" for i in range(n_events)],
            "User_Account": user_col,
            "Target_System": sys_col,
            "Event_Type": ev_col,
            "Records_Accessed": records_accessed,
            "Off_Hours": off_hours,
        }
    )

    def classify_threat(r):
        if r["Event_Type"] == "Bulk_CDR_Export_OffHours" or r["Records_Accessed"] > 10000:
            return "تهديد داخلي (Insider Data Exfiltration) 🚨"
        if r["Event_Type"] in ["Failed_SSH_Login_Burst", "Privilege_Escalation_Attempt"]:
            return "تهديد خارجي / محاولة اختراق (IDS Alert) 🔴"
        if r["Event_Type"] == "Config_Checksum_Mismatch":
            return "انتهاك النزاهة (Integrity Tampering) ⚠️"
        return "نشاط طبيعي ✅"

    def map_cia_pillar(r):
        if "تهديد داخلي" in r["Threat_Category"]:
            return "Confidentiality (السرية)"
        if "انتهاك النزاهة" in r["Threat_Category"]:
            return "Integrity (النزاهة)"
        if "تهديد خارجي" in r["Threat_Category"]:
            return "Availability & Access (التوافر والوصول)"
        return "Compliant"

    def ir_playbook(r):
        if "تهديد داخلي" in r["Threat_Category"]:
            return "1. تعليق الحساب فوراً | 2. إيقاف جلسة التصدير | 3. حفظ لقطة أدلة جنائية (Forensics)"
        if "تهديد خارجي" in r["Threat_Category"]:
            return "1. حظر عنوان IP على الجدار الناري | 2. تفعيل MFA الإلزامي | 3. فحص سجلات المصادقة"
        if "انتهاك النزاهة" in r["Threat_Category"]:
            return "1. استعادة النسخة الموثوقة (Golden Config) | 2. التحقق من بصمة SHA-256"
        return "مراقبة مستمرة (SIEM Normal)"

    df["Threat_Category"] = df.apply(classify_threat, axis=1)
    df["CIA_Pillar"] = df.apply(map_cia_pillar, axis=1)
    df["IR_Containment_Action"] = df.apply(ir_playbook, axis=1)
    df["Forensic_Hash"] = [
        hash_identifier(f"{e}|{u}|{s}|{rec}")
        for e, u, s, rec in zip(
            df["Event_ID"], df["User_Account"], df["Target_System"], df["Records_Accessed"]
        )
    ]
    return df
