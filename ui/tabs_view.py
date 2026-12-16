from datetime import datetime
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from core.customer_experience import enrich_customer_experience
from core.security_secops import generate_siem_security_logs, hash_identifier, mask_msisdn
from core.twin_simulator import simulate_site_action


def render_tabs(
    filtered_sites: pd.DataFrame,
    forecast_df: pd.DataFrame,
    filtered_cdr: pd.DataFrame,
    fraud_count: int,
    high_churn_count: int,
    saved_revenue_monthly: float,
):
    tab1, tab2, tab3, tab4, tab5, tab6, tab7, tab8 = st.tabs(
        [
            "1️⃣ التحسين الذاتي والتنبؤ (SON & Forecast)",
            "2️⃣ طاقة الأبراج والصيانة التنبؤية (NOC Energy)",
            "3️⃣ حماية الإيرادات والعملاء (Fraud & Churn)",
            "4️⃣ مساعد العمليات الذكي (Agentic NOC Copilot)",
            "5️⃣ محاكي العائد المالي (Executive ROI)",
            "6️⃣ التوأم الرقمي وسجل التدقيق (Digital Twin & Audit)",
            "7️⃣ الأمن السيبراني وحماية البيانات (SecOps & SIEM)",
            "8️⃣ تجربة العميل والاحتفاظ (CX & Next-Best-Offer)",
        ]
    )

    with tab1:
        st.subheader("التنبؤ الزمني بحمل الشبكة (24 ساعة) والسبب الجذري RCA وضبط SON")
        col_a, col_b = st.columns([3, 2])
        with col_a:
            fig_fc = go.Figure()
            fig_fc.add_trace(
                go.Scatter(
                    x=forecast_df["Hour"],
                    y=forecast_df["Historical_Avg_PRB"],
                    name="المتوسط التاريخي PRB (%)",
                    line=dict(color="#5dade2", dash="dot"),
                )
            )
            fig_fc.add_trace(
                go.Scatter(
                    x=forecast_df["Hour"],
                    y=forecast_df["AI_Predicted_PRB"],
                    name="تنبؤ الذكاء الاصطناعي PRB (%)",
                    line=dict(color="#f39c12", width=3),
                )
            )
            fig_fc.add_hline(y=85, line_dash="dash", line_color="red", annotation_text="عتبة الاختناق 85%")
            fig_fc.update_layout(
                title="التنبؤ الاستباقي بالازدحام للـ 24 ساعة القادمة",
                xaxis_title="الساعة",
                yaxis_title="PRB (%)",
            )
            st.plotly_chart(fig_fc, use_container_width=True)

        with col_b:
            fig_ran = px.scatter(
                filtered_sites,
                x="PRB_Utilization_Pct",
                y="Latency_ms",
                color="Health_Score",
                size="Throughput_Mbps",
                hover_data=["Site_ID", "Governorate", "Root_Cause_RCA", "SON_RF_Tuning"],
                title="مؤشر صحة الموقع (SHI) مقابل الازدحام والتأخير",
            )
            st.plotly_chart(fig_ran, use_container_width=True)

        st.markdown("**جدول المواقع ذات الأولوية مع السبب الجذري (RCA) وأوامر SON:**")
        priority_sites = filtered_sites.sort_values(by="Health_Score", ascending=True).head(25)
        st.dataframe(
            priority_sites[
                [
                    "Site_ID",
                    "Governorate",
                    "Health_Score",
                    "PRB_Utilization_Pct",
                    "Latency_ms",
                    "Root_Cause_RCA",
                    "SON_RF_Tuning",
                    "MAPK_Agent_Decision",
                ]
            ],
            use_container_width=True,
        )

    with tab2:
        st.subheader("إدارة طاقة الأبراج والصيانة التنبؤية للبطاريات ووحدات البث")
        e1, e2 = st.columns(2)
        with e1:
            fig_energy = px.scatter(
                filtered_sites,
                x="Battery_SOH_Pct",
                y="BBU_Temp_C",
                color="Anomaly_Flag",
                hover_data=["Site_ID", "Governorate", "Diesel_Liters_Day", "Root_Cause_RCA"],
                title="مصفوفة الخطر الحراري وصحة البطاريات (SOH %)",
            )
            fig_energy.add_hline(y=68, line_dash="dash", line_color="crimson", annotation_text="خطر حرارة 68°C")
            fig_energy.add_vline(x=62, line_dash="dash", line_color="orange", annotation_text="استبدال بطارية <62%")
            st.plotly_chart(fig_energy, use_container_width=True)

        with e2:
            gov_diesel = (
                filtered_sites.groupby("Governorate")[["Diesel_Liters_Day", "Solar_Share_Pct"]]
                .mean()
                .reset_index()
            )
            fig_bar = px.bar(
                gov_diesel,
                x="Governorate",
                y="Diesel_Liters_Day",
                color="Solar_Share_Pct",
                title="متوسط استهلاك الديزل (لتر/يوم) مقابل نسبة الطاقة الشمسية",
            )
            st.plotly_chart(fig_bar, use_container_width=True)

        maint_orders = filtered_sites[
            (filtered_sites["BBU_Temp_C"] >= 68) | (filtered_sites["Battery_SOH_Pct"] < 62)
        ]
        st.download_button(
            label="📥 تصدير أوامر الصيانة الميدانية الاستباقية (CSV)",
            data=maint_orders.to_csv(index=False).encode("utf-8-sig"),
            file_name="NOC_Proactive_Maintenance_Orders.csv",
            mime="text/csv",
        )

    with tab3:
        st.subheader("محرك كشف احتيال SIM Box والتنبؤ بمغادرة العملاء (Churn Prediction)")
        f1, f2 = st.columns(2)
        with f1:
            fig_fraud = px.scatter(
                filtered_cdr,
                x="Outgoing_Calls_Hr",
                y="Incoming_Calls_Hr",
                color="Fraud_Status",
                size="Out_In_Ratio",
                hover_data=["MSISDN", "Governorate", "Estimated_Daily_Loss_USD"],
                title="كشف تمرير المكالمات غير الشرعي (SIM Box Behavioral Detection)",
            )
            st.plotly_chart(fig_fraud, use_container_width=True)

        with f2:
            fig_churn = px.histogram(
                filtered_cdr,
                x="Churn_Risk_Pct",
                color="Governorate",
                nbins=20,
                title="توزيع مؤشر احتمالية مغادرة المشتركين للشبكة (Churn Risk %)",
            )
            fig_churn.add_vline(x=70, line_dash="dash", line_color="red", annotation_text="عتبة التدخل 70%")
            st.plotly_chart(fig_churn, use_container_width=True)

        fraud_list = filtered_cdr[filtered_cdr["Fraud_Status"] == "اشتباه SIM Box 🚨"].sort_values(
            by="Estimated_Daily_Loss_USD", ascending=False
        )
        st.download_button(
            label="📥 تصدير قائمة أرقام SIM Box للحظر الفوري (CSV)",
            data=fraud_list.to_csv(index=False).encode("utf-8-sig"),
            file_name="Fraud_SIM_Box_Block_List.csv",
            mime="text/csv",
        )
        st.dataframe(
            fraud_list[
                [
                    "MSISDN",
                    "Governorate",
                    "Outgoing_Calls_Hr",
                    "Out_In_Ratio",
                    "Churn_Risk_Pct",
                    "Estimated_Daily_Loss_USD",
                ]
            ],
            use_container_width=True,
        )

    with tab4:
        st.subheader("🤖 مساعد عمليات الشبكة الذكي (Agentic AI NOC Copilot)")
        quick_prompt = st.selectbox(
            "اختر سيناريو تحليلي فوري:",
            [
                "ما هي أخطر 5 مواقع تحتاج تدخلاً هندسياً فورياً الآن؟",
                "ولّد أوامر تنفيذ SON (MML/CLI) لتفريغ الازدحام عن أعلى خلية",
                "اعرض ملخص خطة توفير الطاقة والوقود للمحافظات المحددة",
                "قدّم تقريراً تنفيذياً سريعاً للإدارة حول الاحتيال وحماية الإيرادات",
            ],
        )

        if st.button("⚡ تشغيل تحليل الوكيل الذكي"):
            if "أخطر 5 مواقع" in quick_prompt:
                top5 = filtered_sites.sort_values(by="Health_Score", ascending=True).head(5)
                st.warning("تقرير الأولوية القصوى لفرق الـ NOC (بناءً على مؤشر الصحة SHI):")
                st.table(
                    top5[
                        [
                            "Site_ID",
                            "Governorate",
                            "Health_Score",
                            "Root_Cause_RCA",
                            "MAPK_Agent_Decision",
                        ]
                    ]
                )
            elif "أوامر تنفيذ SON" in quick_prompt:
                worst_cell = filtered_sites.sort_values(by="PRB_Utilization_Pct", ascending=False).iloc[0]
                st.code(
                    f"""# Automated SON Execution Script for {worst_cell['Site_ID']} ({worst_cell['Governorate']})
# PRB Utilization: {worst_cell['PRB_Utilization_Pct']}% | Latency: {worst_cell['Latency_ms']} ms | Health Score: {worst_cell['Health_Score']}
MOD CELLMLB: LocalCellId=1, InterFreqLoadEvalPrd=5, LoadOffset=4;
MOD CELLHOPARACFG: LocalCellId=1, CellIndividualOffset=3;
MOD RETSUBUNIT: DevNo=1, Tilt={int(worst_cell['PRB_Utilization_Pct'] // 15)};""",
                    language="bash",
                )
            elif "توفير الطاقة" in quick_prompt:
                low_load = int((filtered_sites["PRB_Utilization_Pct"] < 35).sum())
                avg_diesel = float(filtered_sites["Diesel_Liters_Day"].mean())
                st.success(
                    f"تم تحديد **{low_load} موقعاً** مؤهلاً لتفعيل وضع السكون الليلي (`MIMO Micro-Sleep`). "
                    f"متوسط استهلاك الديزل الحالي **{avg_diesel:.1f} لتر/يوم** للبرج، وتطبيق الجدولة الذكية يوفّر ما يقدر بـ **15%–20%** من الوقود."
                )
            else:
                st.info(
                    f"تم رصد **{fraud_count} شريحة** بنمط `SIM Box` تسبب تسرباً مالياً يقدر بـ **${saved_revenue_monthly:,.0f} شهرياً**، "
                    f"بالإضافة إلى **{high_churn_count} مشتركاً** لديهم مؤشر مغادرة مرتفع (`Churn >= 70%`) يُنصح باستهدافهم بباقات ولاء."
                )

    with tab5:
        st.subheader("محاكي العائد المالي والاستثماري (Executive ROI Simulator)")
        s1, s2, s3 = st.columns(3)
        total_towers = s1.number_input("إجمالي عدد أبراج الشركة:", min_value=100, max_value=10000, value=1800, step=100)
        avg_fuel_cost_tower = s2.number_input(
            "متوسط تكلفة الوقود والصيانة للبرج شهرياً ($):", min_value=100, max_value=5000, value=650, step=50
        )
        fuel_saving_pct = s3.slider("نسبة التوفير المتوقعة بالذكاء الاصطناعي (%):", min_value=10, max_value=30, value=18)

        annual_energy_savings = total_towers * avg_fuel_cost_tower * 12 * (fuel_saving_pct / 100.0)
        annual_fraud_recovery = saved_revenue_monthly * 12 * (total_towers / 200.0)
        total_annual_value = annual_energy_savings + annual_fraud_recovery

        r1, r2, r3 = st.columns(3)
        r1.success(f"**وفورات الطاقة والصيانة سنوياً:**\n\n### ${annual_energy_savings:,.0f}")
        r2.info(f"**الإيرادات المستردة من كشف الاحتيال سنوياً:**\n\n### ${annual_fraud_recovery:,.0f}")
        r3.warning(f"**إجمالي العائد المالي السنوي للشركة:**\n\n### ${total_annual_value:,.0f}")

    with tab6:
        st.subheader("🧪 التوأم الرقمي (Digital Twin What-If Simulator) وحواجز الأمان وسجل التدقيق")
        if len(filtered_sites) > 0:
            site_options = filtered_sites["Site_ID"].tolist()
            selected_site_id = st.selectbox("اختر الموقع لمحاكاة التعديل قبل التنفيذ:", site_options)
            site_row = filtered_sites[filtered_sites["Site_ID"] == selected_site_id].iloc[0]

            sim_action = st.selectbox(
                "اختر إجراء التحسين المراد محاكاته:",
                [
                    "توجيه الأحمال وتعديل CIO (+3 dB / Offload)",
                    "إمالة الهوائي كهربائياً (RET Tilt +2°)",
                    "تفعيل السكون الليلي (MIMO Micro-Sleep)",
                ],
            )

            sim_res = simulate_site_action(site_row, sim_action)
            sim_prb = sim_res["sim_prb"]
            sim_lat = sim_res["sim_lat"]
            sim_diesel = sim_res["sim_diesel"]
            sim_health = sim_res["sim_health"]
            guardrail_blocked = sim_res["guardrail_blocked"]

            m1, m2, m3, m4 = st.columns(4)
            m1.metric("PRB بعد المحاكاة", f"{sim_prb:.1f}%", f"{sim_prb - float(site_row['PRB_Utilization_Pct']):+.1f}%")
            m2.metric("التأخير بعد المحاكاة", f"{sim_lat:.1f} ms", f"{sim_lat - float(site_row['Latency_ms']):+.1f} ms")
            m3.metric("مؤشر الصحة SHI", f"{sim_health:.1f}/100", f"{sim_health - float(site_row['Health_Score']):+.1f}")
            m4.metric("الديزل اليومي", f"{sim_diesel:.1f} L/d", f"{sim_diesel - float(site_row['Diesel_Liters_Day']):+.1f} L/d")

            if guardrail_blocked:
                st.error(
                    f"🛡️ حاجز الأمان نشط: الموقع {selected_site_id} يعاني من حالة حرجة في العتاد "
                    f"(Battery SOH: {site_row['Battery_SOH_Pct']}% | BBU Temp: {site_row['BBU_Temp_C']}°C). "
                    "يُمنع التنفيذ التلقائي للتحسين الراديوي قبل معالجة العتاد ميدانياً."
                )
            else:
                st.success("✅ فحص حواجز الأمان سليم: الموقع مؤهل لاعتماد الإجراء المقترح.")

            if st.button("📝 تسجيل واعتماد القرار في سجل التدقيق (Audit Log)"):
                status_label = (
                    "محجوب بحاجز الأمان (Guardrail Hold)"
                    if guardrail_blocked
                    else "معتمد للتنفيذ (Approved)"
                )
                st.session_state["audit_log"].append(
                    {
                        "Timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                        "Site_ID": selected_site_id,
                        "Governorate": site_row["Governorate"],
                        "Action": sim_action,
                        "SHI_Before": float(site_row["Health_Score"]),
                        "SHI_After_Sim": sim_health,
                        "Status": status_label,
                    }
                )
                st.toast("تمت إضافة العملية إلى سجل التدقيق!")

        st.markdown("**سجل التدقيق والاعتماد (Execution Audit Log):**")
        if len(st.session_state["audit_log"]) > 0:
            audit_df = pd.DataFrame(st.session_state["audit_log"])
            st.dataframe(audit_df, use_container_width=True)
            st.download_button(
                label="📥 تصدير سجل التدقيق (Audit_Log.csv)",
                data=audit_df.to_csv(index=False).encode("utf-8-sig"),
                file_name="Telecom_AI_Audit_Log.csv",
                mime="text/csv",
            )
        else:
            st.caption("لم يتم تسجيل أي عمليات في سجل التدقيق بعد خلال هذه الجلسة.")

    with tab7:
        st.subheader("🛡️ مركز العمليات الأمنية وحماية خصوصية المشتركين (Telecom SecOps & SIEM)")

        sec_df = generate_siem_security_logs(seed=42)
        threats_only = sec_df[sec_df["Threat_Category"] != "نشاط طبيعي ✅"]
        insider_count = int(sec_df["Threat_Category"].str.contains("تهديد داخلي").sum())
        external_count = int(sec_df["Threat_Category"].str.contains("تهديد خارجي").sum())
        integrity_count = int(sec_df["Threat_Category"].str.contains("انتهاك النزاهة").sum())

        s1, s2, s3, s4 = st.columns(4)
        s1.metric("🔐 السرية (Confidentiality)", f"{max(0, 100 - insider_count * 4)}%", f"{insider_count} تنبيه تسريب/تهديد داخلي")
        s2.metric("🛡️ النزاهة (Integrity)", f"{max(0, 100 - integrity_count * 5)}%", f"{integrity_count} تعديل غير مصرح")
        s3.metric("⚡ التوافر (Availability)", f"{max(0, 100 - external_count * 3)}%", f"{external_count} محاولة اختراق IDS")
        s4.metric("🧾 إجمالي الحوادث الأمنية", f"{len(threats_only)}", "جاهزة للاحتواء (Containment)")

        st.markdown("---")
        st.markdown("**1. محرك إخفاء البيانات الشخصية الحساسة (PII / SPII Anonymization):**")
        pii_mode = st.radio(
            "وضع عرض أرقام المشتركين (MSISDN) لحماية الخصوصية:",
            ["إخفاء جزئي (Masking: 774****93)", "تشفير أحادي (SHA-256 Hash)", "عرض كامل (للمصرّح لهم فقط)"],
            horizontal=True,
        )

        preview_cdr = (
            filtered_cdr[["MSISDN", "Governorate", "Fraud_Status", "Estimated_Daily_Loss_USD"]]
            .head(8)
            .copy()
        )
        if "إخفاء جزئي" in pii_mode:
            preview_cdr["MSISDN"] = preview_cdr["MSISDN"].apply(mask_msisdn)
        elif "تشفير أحادي" in pii_mode:
            preview_cdr["MSISDN"] = preview_cdr["MSISDN"].apply(hash_identifier)

        st.dataframe(preview_cdr, use_container_width=True)

        st.markdown("---")
        st.markdown("**2. تنبيهات SIEM وكشف التهديدات الداخلية (Insider Threats) وخطة الاستجابة (Incident Response):**")
        st.dataframe(
            threats_only[
                [
                    "Event_ID",
                    "User_Account",
                    "Target_System",
                    "Threat_Category",
                    "CIA_Pillar",
                    "IR_Containment_Action",
                    "Forensic_Hash",
                ]
            ],
            use_container_width=True,
        )

        st.download_button(
            label="📥 تصدير سجل الأدلة الرقمية وحوادث SIEM (Forensics_Report.csv)",
            data=threats_only.to_csv(index=False).encode("utf-8-sig"),
            file_name="Telecom_SIEM_Incident_Forensics.csv",
            mime="text/csv",
        )

    with tab8:
        st.subheader("🎯 إدارة تجربة العميل والاحتفاظ الذكي (Customer Experience & Next-Best-Offer)")

        cx_df = enrich_customer_experience(filtered_cdr, filtered_sites, seed=42)
        legit_cx = cx_df[cx_df["Fraud_Status"] != "اشتباه SIM Box 🚨"]

        avg_cxi = float(legit_cx["CXI_Score"].mean()) if len(legit_cx) > 0 else 0.0
        at_risk_legit = legit_cx[legit_cx["Churn_Risk_Pct"] >= 70]
        arpu_at_risk = float(at_risk_legit["Est_ARPU_USD"].sum())
        negative_sent = int((legit_cx["Customer_Sentiment"] == "سلبي حرج 😡").sum())

        x1, x2, x3, x4 = st.columns(4)
        x1.metric("🌟 مؤشر تجربة العميل (CXI)", f"{avg_cxi:.1f}/100", "QoS + QoE المدمج")
        x2.metric("👥 عملاء بحاجة للاحتفاظ", f"{len(at_risk_legit)}", "مستبعد منهم الاحتيال")
        x3.metric("😠 مشاعر سلبية حرجة", f"{negative_sent}", "تحتاج تدخلاً سريعاً")
        x4.metric("💵 إيراد ARPU معرض للخطر/شهر", f"${arpu_at_risk:,.1f}", "قابل للاستعادة بالعروض")

        c_left, c_right = st.columns(2)
        with c_left:
            fig_cx = px.scatter(
                legit_cx,
                x="CXI_Score",
                y="Churn_Risk_Pct",
                color="Customer_Sentiment",
                size="Est_ARPU_USD",
                hover_data=["MSISDN", "Governorate", "Complaint_Topic", "Next_Best_Offer"],
                title="العلاقة بين جودة تجربة العميل (CXI) واحتمالية المغادرة (Churn %)",
            )
            fig_cx.add_hline(y=70, line_dash="dash", line_color="red", annotation_text="عتبة التدخل 70%")
            st.plotly_chart(fig_cx, use_container_width=True)

        with c_right:
            topic_counts = legit_cx["Complaint_Topic"].value_counts().reset_index()
            topic_counts.columns = ["Complaint_Topic", "Count"]
            fig_topics = px.bar(
                topic_counts,
                x="Count",
                y="Complaint_Topic",
                orientation="h",
                color="Count",
                title="تصنيف شكاوى وتجارب المشتركين (AI Topic Classification)",
            )
            st.plotly_chart(fig_topics, use_container_width=True)

        st.markdown("**قائمة حملة الاحتفاظ الذكية (Next-Best-Offer Retention List):**")
        retention_table = at_risk_legit.sort_values(by="Est_ARPU_USD", ascending=False).copy()
        retention_table["MSISDN_Masked"] = retention_table["MSISDN"].apply(mask_msisdn)

        st.dataframe(
            retention_table[
                [
                    "MSISDN_Masked",
                    "Governorate",
                    "CXI_Score",
                    "Churn_Risk_Pct",
                    "Est_ARPU_USD",
                    "Complaint_Topic",
                    "Next_Best_Offer",
                ]
            ],
            use_container_width=True,
        )

        st.download_button(
            label="📥 تصدير قائمة حملة الاحتفاظ والعروض المخصصة (CSV)",
            data=retention_table.to_csv(index=False).encode("utf-8-sig"),
            file_name="CX_Next_Best_Offer_Campaign.csv",
            mime="text/csv",
        )
