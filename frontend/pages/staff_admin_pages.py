"""Hospital Dashboard, Doctor/Slot Management & Admin Dashboard pages."""

from __future__ import annotations

from datetime import date
from typing import Any, Dict

import streamlit as st

from data.india_locations import get_districts, get_states
from frontend.services.api_client import api


def render_hospital_dashboard_page(user: Dict[str, Any]) -> None:
    st.subheader("🏥 Hospital Dashboard & Live OPD Queue Control")
    qdate = st.date_input("OPD Date", value=date.today(), key="hosp_dash_date")

    ok, data = api.get("/api/hospital/dashboard", params={"date": qdate.isoformat()})
    if not ok:
        st.error(data.get("error", "Could not load hospital dashboard."))
        return

    hosp = data.get("hospital")
    doctors = data.get("doctors", [])
    appts = data.get("appointments", [])

    if hosp:
        st.markdown(f"**{hosp['name']}** — {hosp['city']}, {hosp['district']}, {hosp['state']}")
        b1, b2, b3, b4 = st.columns(4)
        b1.metric("General Beds Avail", f"{hosp['general_beds_avail']}/{hosp['general_beds_total']}")
        b2.metric("ICU Beds Avail", f"{hosp['icu_beds_avail']}/{hosp['icu_beds_total']}")
        b3.metric("Oxygen Beds", hosp["oxygen_beds_avail"])
        b4.metric("Today's Appointments", len(appts))

        with st.expander("Update Hospital Bed Availability"):
            with st.form("hosp_beds_form"):
                c1, c2, c3 = st.columns(3)
                g_av = c1.number_input("General Beds Available", min_value=0, max_value=5000, value=int(hosp["general_beds_avail"]))
                i_av = c2.number_input("ICU Beds Available", min_value=0, max_value=2000, value=int(hosp["icu_beds_avail"]))
                o_av = c3.number_input("Oxygen Beds Available", min_value=0, max_value=5000, value=int(hosp["oxygen_beds_avail"]))
                if st.form_submit_button("Save Bed Counts", type="primary"):
                    ok_b, b_res = api.put(
                        "/api/hospital/beds",
                        {"hospital_id": int(hosp["id"]), "general_beds_avail": int(g_av), "icu_beds_avail": int(i_av), "oxygen_beds_avail": int(o_av)},
                    )
                    st.success(b_res.get("message", "Updated")) if ok_b else st.error(b_res.get("error", "Error"))
                    if ok_b:
                        st.rerun()

    st.markdown("#### Live OPD Queue Controls")
    if doctors:
        doc_map = {f"{d['full_name']} ({d['specialization']})": int(d["id"]) for d in doctors}
        sel_doc_lbl = st.selectbox("Select Doctor Queue", list(doc_map.keys()))
        sel_doc_id = doc_map[sel_doc_lbl]
        ok_q, q_res = api.get("/api/queue/live", params={"doctor_id": sel_doc_id, "date": qdate.isoformat()})
        if ok_q:
            qd = q_res["queue"]
            c1, c2, c3, c4 = st.columns(4)
            c1.metric("Now Serving", f"#{qd['current_token']:02d}")
            c2.metric("Next Waiting Token", f"#{qd['next_token']:02d}" if qd["next_token"] else "-")
            c3.metric("Waiting", qd["waiting_count"])
            c4.metric("Completed", qd["completed_count"])
            if st.button("➡️ Call Next Patient Token", type="primary"):
                ok_adv, adv_res = api.post("/api/queue/advance", {"doctor_id": sel_doc_id, "date": qdate.isoformat()})
                st.success(adv_res.get("message", "Advanced")) if ok_adv else st.warning(adv_res.get("error", "Notice"))
                st.rerun()

    st.markdown("#### Appointments List")
    if not appts:
        st.info("No appointments scheduled on this date.")
        return
    for a in appts:
        st.markdown(
            f"<div class='he-card'><div class='he-card-title'>Token #{int(a['token_number']):02d} — {a['patient_name']} ({a['booking_code']}) "
            f"<span class='he-badge he-badge-blue'>{a['status']}</span></div>"
            f"Doctor: {a['doctor_name']} | Slot: {a['slot_time']} | Reason: {a.get('reason') or '-'}</div>",
            unsafe_allow_html=True,
        )
        c1, c2, c3, c4 = st.columns(4)
        for col, st_lbl in zip((c1, c2, c3, c4), ("Checked-In", "In Consultation", "Completed", "No-Show")):
            with col:
                if a["status"] != st_lbl and st.button(st_lbl, key=f"appt_st_{a['id']}_{st_lbl}"):
                    ok_s, s_res = api.patch(f"/api/appointments/{a['id']}/status", {"status": st_lbl})
                    st.success(s_res.get("message", "Updated")) if ok_s else st.error(s_res.get("error", "Error"))
                    st.rerun()


def render_hospital_doctor_slot_mgmt_page(user: Dict[str, Any]) -> None:
    st.subheader("👨‍⚕️ Hospital Doctor, Slot & Prescription Management")

    ok, data = api.get("/api/hospital/dashboard")
    if not ok:
        st.error(data.get("error", "Could not load hospital resources."))
        return
    doctors = data.get("doctors", [])
    blocked = data.get("blocked_slots", [])
    appts = data.get("appointments", [])

    tab_docs, tab_blocks, tab_rx, tab_rec = st.tabs(
        ["Doctors & Schedules", "Block Dates / Slots", "Issue Digital Prescription", "Consented Patient Records"]
    )

    with tab_docs:
        with st.expander("➕ Add Doctor to Hospital Directory"):
            with st.form("add_doc_form"):
                c1, c2 = st.columns(2)
                with c1:
                    d_name = st.text_input("Doctor Full Name *", placeholder="Dr. Ramesh Rao")
                    d_qual = st.text_input("Qualification *", value="MBBS, MD")
                    d_nmc = st.text_input("NMC Reg No. *", placeholder="KMC-90123")
                    d_spec = st.text_input("Specialization *", value="General Medicine")
                with c2:
                    d_exp = st.number_input("Experience (Years)", min_value=0, max_value=70, value=8)
                    d_fee = st.number_input("Fee (INR)", min_value=0, max_value=10000, value=300)
                    d_dur = st.selectbox("Duration (mins)", [10, 15, 20, 30], index=1)
                    d_days = st.text_input("Visiting Days", value="Mon, Tue, Wed, Thu, Fri, Sat")
                m_hrs = st.text_input("Morning Hours", value="09:30 AM - 01:00 PM")
                e_hrs = st.text_input("Evening Hours", value="05:00 PM - 08:00 PM")
                if st.form_submit_button("Add Doctor", type="primary"):
                    ok_a, a_res = api.post(
                        "/api/hospital/doctors",
                        {
                            "hospital_id": user.get("hospital_id"),
                            "full_name": d_name,
                            "qualification": d_qual,
                            "nmc_reg_no": d_nmc,
                            "specialization": d_spec,
                            "experience_years": int(d_exp),
                            "consultation_fee": int(d_fee),
                            "consultation_duration_mins": int(d_dur),
                            "visiting_days": d_days,
                            "morning_hours": m_hrs,
                            "evening_hours": e_hrs,
                        },
                    )
                    st.success(a_res.get("message", "Added!")) if ok_a else st.error(a_res.get("error", "Error"))
                    if ok_a:
                        st.rerun()

        for d in doctors:
            with st.expander(f"{d['full_name']} ({d['specialization']}) — {d['availability_status']}"):
                with st.form(f"upd_doc_{d['id']}"):
                    avail = st.selectbox(
                        "Availability Status",
                        ["Available", "Unavailable"],
                        index=0 if d["availability_status"] == "Available" else 1,
                    )
                    v_days = st.text_input("Visiting Days", value=d["visiting_days"])
                    m_h = st.text_input("Morning Hours", value=d["morning_hours"])
                    e_h = st.text_input("Evening Hours", value=d["evening_hours"])
                    dur = st.number_input("Duration (mins)", min_value=5, max_value=120, value=int(d["consultation_duration_mins"]))
                    paused = st.checkbox("Pause OPD Queue", value=bool(d.get("queue_paused")))
                    if st.form_submit_button("Save Schedule"):
                        ok_u, u_res = api.put(
                            f"/api/doctors/{d['id']}/availability",
                            {
                                "availability_status": avail,
                                "visiting_days": v_days,
                                "morning_hours": m_h,
                                "evening_hours": e_h,
                                "consultation_duration_mins": int(dur),
                                "max_tokens_per_day": int(d["max_tokens_per_day"]),
                                "queue_paused": paused,
                            },
                        )
                        st.success(u_res.get("message", "Updated")) if ok_u else st.error(u_res.get("error", "Failed"))
                        if ok_u:
                            st.rerun()

    with tab_blocks:
        if doctors:
            d_map = {f"{d['full_name']} ({d['specialization']})": int(d["id"]) for d in doctors}
            with st.form("block_slot_form"):
                sel_d = st.selectbox("Doctor", list(d_map.keys()))
                b_date = st.date_input("Date to Block", value=date.today(), min_value=date.today())
                b_slot = st.text_input("Slot Time (leave 'ALL_DAY' for full day leave)", value="ALL_DAY")
                b_reason = st.text_input("Reason", value="OPD Leave / Conference")
                if st.form_submit_button("Block Date / Slot", type="primary"):
                    ok_bl, bl_res = api.post(
                        f"/api/doctors/{d_map[sel_d]}/block-slot",
                        {"blocked_date": b_date.isoformat(), "slot_time": b_slot, "reason": b_reason},
                    )
                    st.success(bl_res.get("message", "Blocked")) if ok_bl else st.error(bl_res.get("error", "Error"))
                    if ok_bl:
                        st.rerun()
        for blk in blocked:
            c1, c2 = st.columns([3, 1])
            c1.write(f"Doctor ID #{blk['doctor_id']} | **{blk['blocked_date']}** | Slot: `{blk['slot_time']}` — {blk.get('reason', '')}")
            if c2.button("Unblock", key=f"unblk_{blk['id']}"):
                api.delete(f"/api/doctors/blocked-slots/{blk['id']}")
                st.rerun()

    with tab_rx:
        if not appts:
            st.info("Book or select today's active patient appointments from Hospital Dashboard to issue digital prescriptions.")
        else:
            appt_map = {f"Token #{a['token_number']:02d} — {a['patient_name']} ({a['booking_code']})": a for a in appts}
            sel_a_lbl = st.selectbox("Select Consultation", list(appt_map.keys()))
            sel_a = appt_map[sel_a_lbl]
            with st.form("issue_rx_form"):
                diag = st.text_input("Diagnosis / Clinical Assessment *", placeholder="e.g. Acute Upper Respiratory Tract Infection")
                symptoms = st.text_input("Symptoms Reported", placeholder="e.g. Fever 100.4 F, dry cough since 2 days")
                clin_notes = st.text_area("Clinical Notes / Examination", placeholder="e.g. Throat mild congestion, lungs clear, hydration advised", height=70)
                med_name = st.text_input("Medicine Name *", placeholder="e.g. Paracetamol 500mg")
                c1, c2, c3 = st.columns(3)
                dosage = c1.text_input("Dosage", value="1 tablet")
                timings = c2.text_input("Timings", value="1-0-1 (Morning & Night)")
                days = c3.number_input("Duration (Days)", min_value=1, max_value=90, value=5)
                instr = st.text_input("Instructions", value="After food with water")
                advice = st.text_area("Medical Advice", value="Stay hydrated and rest well.")
                if st.form_submit_button("Issue Authorized Prescription", type="primary"):
                    ok_rx, rx_res = api.post(
                        "/api/prescriptions",
                        {
                            "appointment_id": int(sel_a["id"]),
                            "patient_id": int(sel_a["patient_id"]),
                            "doctor_id": int(sel_a["doctor_id"]),
                            "diagnosis": diag,
                            "symptoms": symptoms,
                            "clinical_notes": clin_notes,
                            "medicines": [
                                {"name": med_name, "dosage": dosage, "timings": timings, "duration_days": int(days), "instructions": instr}
                            ],
                            "advice": advice,
                        },
                    )
                    st.success(rx_res.get("message", "Prescription issued!")) if ok_rx else st.error(rx_res.get("error", "Error"))

    with tab_rec:
        consented_appts = [a for a in appts if a.get("share_records")]
        if not consented_appts:
            st.info("No patients on today's schedule have enabled record-sharing consent.")
        else:
            p_map = {f"{a['patient_name']} (Booking {a['booking_code']})": int(a["patient_id"]) for a in consented_appts}
            sel_p = st.selectbox("Select Consented Patient", list(p_map.keys()))
            ok_pr, pr_res = api.get("/api/records", params={"patient_id": p_map[sel_p]})
            if ok_pr:
                for doc in pr_res.get("documents", []):
                    st.write(f"- **{doc['title']}** ({doc['record_type']}, {doc['record_date']}) — `{doc['original_filename']}`")
            else:
                st.warning(pr_res.get("error", "Access restricted."))


def render_admin_dashboard_page(user: Dict[str, Any]) -> None:
    st.subheader("🛡️ Admin Dashboard & System Oversight")
    ok, data = api.get("/api/admin/overview")
    if not ok:
        st.error(data.get("error", "Could not load admin overview."))
        return

    counts = data.get("counts", {})
    c1, c2, c3, c4, c5 = st.columns(5)
    c1.metric("Users", counts.get("total_users", 0))
    c2.metric("Patients", counts.get("total_patients", 0))
    c3.metric("Hospitals", counts.get("total_hospitals", 0))
    c4.metric("Doctors", counts.get("total_doctors", 0))
    c5.metric("Bookings", counts.get("total_appointments", 0))

    tab_hosp, tab_users, tab_sys = st.tabs(["Hospital Registry", "User Accounts", "System & Config Health"])
    with tab_hosp:
        with st.expander("➕ Register Verified Hospital"):
            states = get_states()
            st_val = st.selectbox("State / UT", states, key="adm_h_state")
            dists = get_districts(st_val)
            dist_val = st.selectbox("District", dists, key="adm_h_dist")
            with st.form("admin_create_hosp_form"):
                h_name = st.text_input("Hospital Name *")
                h_type = st.selectbox("Type", ["Government", "Private", "Multi-Specialty", "Government Super-Specialty"])
                h_city = st.text_input("City *", value=dist_val)
                h_addr = st.text_input("Full Address *")
                h_phone = st.text_input("Contact Number", value="Information Unavailable")
                pmjay = st.checkbox("PM-JAY Empanelled", value=True)
                emerg = st.checkbox("24x7 Emergency", value=True)
                if st.form_submit_button("Register Hospital", type="primary"):
                    ok_ch, ch_res = api.post(
                        "/api/admin/hospitals",
                        {
                            "name": h_name,
                            "hospital_type": h_type,
                            "state": st_val,
                            "district": dist_val,
                            "city": h_city,
                            "address": h_addr,
                            "phone": h_phone,
                            "pmjay_empanelled": pmjay,
                            "emergency_24x7": emerg,
                        },
                    )
                    st.success(ch_res.get("message", "Added")) if ok_ch else st.error(ch_res.get("error", "Failed"))
                    if ok_ch:
                        st.rerun()

        for h in data.get("hospitals", []):
            st.markdown(f"- **{h['name']}** ({h['hospital_type']}) — {h['city']}, {h['district']}, {h['state']} `[{h['source']}]`")

    with tab_users:
        for u in data.get("users", []):
            st.markdown(f"- #{u['id']} **{u['full_name']}** (`{u['role']}`) — {u['email']} | {u.get('district', '')}, {u.get('state', '')}")

    with tab_sys:
        _, hlt = api.health()
        db_info = hlt.get("database", {})
        feats = hlt.get("features", {})
        st.json({"database_engine": db_info.get("engine"), "mysql_connected": db_info.get("connected"), "maps_api": feats.get("maps_api_configured"), "gemini_ai": feats.get("gemini_ai_configured")})
