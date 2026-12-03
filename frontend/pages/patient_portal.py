"""Patient Portal pages: Patient Dashboard, Hospital Discovery, Hospital Details, Doctor Directory, Booking & My Appointments."""

from __future__ import annotations

from datetime import date, timedelta
from typing import Any, Dict

import streamlit as st
import streamlit.components.v1 as components

from backend.utils.pdf_generator import build_token_slip_html
from data.india_locations import POPULAR_CITIES, get_districts, get_location_coords, get_states
from data.medical_knowledge import SPECIALIZATION_DETAILS
from frontend.components.widgets import (
    clean_html,
    render_gps_locator,
    render_hospitals_map,
    render_token_slip_card_html,
)
from frontend.services.api_client import api


def _status_badge(status: str) -> str:
    if status == "Available":
        return "<span class='he-badge he-badge-green'>Available</span>"
    if status == "Fully Booked":
        return "<span class='he-badge he-badge-amber'>Fully Booked</span>"
    return "<span class='he-badge he-badge-red'>Unavailable</span>"


def render_patient_dashboard_page(user: Dict[str, Any]) -> None:
    st.subheader(f"🏠 Patient Dashboard — Welcome, {user.get('full_name', '')}")

    ok_a, appt_res = api.get("/api/appointments")
    appts = appt_res.get("appointments", []) if ok_a else []
    ok_r, rec_res = api.get("/api/records")
    docs = rec_res.get("documents", []) if ok_r else []
    ok_rx, rx_res = api.get("/api/prescriptions")
    rxs = rx_res.get("prescriptions", []) if ok_rx else []
    ok_n, notif_res = api.get("/api/notifications")
    notifs = notif_res.get("notifications", []) if ok_n else []

    active = [a for a in appts if a["status"] not in ("Cancelled", "Completed", "No-Show")]
    unread = [n for n in notifs if not n.get("is_read")]

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Active Bookings", len(active))
    m2.metric("Health Records", len(docs))
    m3.metric("Prescriptions", len(rxs))
    m4.metric("Unread Alerts", len(unread))

    if notifs:
        with st.expander(f"🔔 Notifications ({len(unread)} unread)", expanded=bool(unread)):
            for n in notifs[:8]:
                st.markdown(f"- **{n['title']}**: {n['message']} `{(n.get('created_at') or '')[:16]}`")
            if unread and st.button("Mark All Notifications Read"):
                api.post("/api/notifications/read-all", {})
                st.rerun()

    st.markdown("#### Quick Actions")
    q1, q2, q3 = st.columns(3)
    with q1:
        if st.button("🏥 Discover Hospitals", type="primary", width="stretch"):
            st.session_state["pending_nav"] = "Hospital Discovery"
            st.rerun()
    with q2:
        if st.button("📅 Book Appointment", width="stretch"):
            st.session_state["pending_nav"] = "Appointment Booking"
            st.rerun()
    with q3:
        if st.button("📁 Upload Health Record", width="stretch"):
            st.session_state["pending_nav"] = "My Health Records"
            st.rerun()

    if active:
        st.markdown("#### Active OPD Token & Live Queue")
        latest = active[0]
        ok_q, q_res = api.get(
            "/api/queue/live",
            params={"doctor_id": latest["doctor_id"], "date": latest["appointment_date"], "patient_token": latest["token_number"]},
        )
        qd = q_res.get("queue", {}) if ok_q else {}
        c_left, c_right = st.columns([1.4, 1])
        with c_left:
            st.markdown(render_token_slip_card_html(latest, user, queue_info=qd), unsafe_allow_html=True)
        with c_right:
            st.markdown(
                clean_html(
                    f"""
                    <div class='he-queue-box'>
                      <div style='font-size:12px;font-weight:700;color:#0b6e99;'>YOUR TOKEN</div>
                      <div class='he-token-num'>#{int(latest['token_number']):02d}</div>
                      <div style='margin-top:6px;font-size:13px;'>
                        Now Serving: <b>#{int(qd.get('current_token', 0)):02d}</b> &bull;
                        Ahead: <b>{int(qd.get('patients_ahead', 0))}</b><br/>
                        Est. Wait: <b>~{int(qd.get('estimated_wait_mins', 0))} mins</b> <i>(est.)</i>
                      </div>
                    </div>
                    """
                ),
                unsafe_allow_html=True,
            )


def render_hospital_discovery_page(user: Dict[str, Any]) -> None:
    st.subheader("🏥 Hospital Discovery Across India")
    render_gps_locator()

    qp = st.query_params
    if "gps_lat" in qp and "gps_lon" in qp:
        try:
            lat_v = float(qp["gps_lat"])
            lon_v = float(qp["gps_lon"])
            if (st.session_state.get("gps_lat"), st.session_state.get("gps_lon")) != (lat_v, lon_v):
                st.session_state["gps_lat"] = lat_v
                st.session_state["gps_lon"] = lon_v
                ok_rg, rg = api.post("/api/hospitals/reverse-geocode", {"lat": lat_v, "lon": lon_v})
                if ok_rg:
                    st.session_state["disc_state"] = rg.get("state", "Karnataka")
                    st.session_state["disc_district"] = rg.get("district", "Ballari")
                    st.session_state["gps_source_note"] = rg.get("source", "GPS")
        except Exception:
            pass

    city_options = ["Custom (Use State & District below)"] + list(POPULAR_CITIES.keys())
    quick_city = st.selectbox("Quick City Discovery (or choose any Indian State & District below)", city_options)
    if quick_city != "Custom (Use State & District below)":
        st.session_state["disc_state"], st.session_state["disc_district"] = POPULAR_CITIES[quick_city]

    states = ["All"] + get_states()
    def_state = st.session_state.get("disc_state") or user.get("state") or "Karnataka"
    if def_state not in states:
        def_state = "Karnataka"

    c1, c2, c3, c4 = st.columns([1.2, 1.2, 1, 1])
    with c1:
        sel_state = st.selectbox("State / UT", states, index=states.index(def_state))
    with c2:
        dists = ["All"] + (get_districts(sel_state) if sel_state != "All" else [])
        def_dist = st.session_state.get("disc_district") or user.get("district") or "All"
        if def_dist not in dists:
            def_dist = dists[0]
        sel_dist = st.selectbox("District", dists, index=dists.index(def_dist))
    with c3:
        sel_type = st.selectbox("Hospital Category", ["All", "Government", "Private", "Multi-Specialty"])
    with c4:
        sel_spec = st.selectbox("Speciality", ["All", "General Medicine", "Cardiology", "Pediatrics", "Orthopedics", "Gynecology & Obstetrics", "Neurology", "Pulmonology"])

    if sel_spec != "All" and sel_spec in SPECIALIZATION_DETAILS:
        sp_meta = SPECIALIZATION_DETAILS[sel_spec]
        st.info(f"**{sel_spec} ({sp_meta['field']}):** Treats {sp_meta['treats']} *When to visit:* {sp_meta['when_to_visit']}")

    f1, f2, f3 = st.columns([2, 1, 1])
    with f1:
        search_q = st.text_input("Search hospital name, area, city, or facility", placeholder="e.g. VIMS, Jayadeva, Ballari...")
    with f2:
        pmjay_only = st.checkbox("PM-JAY Empanelled Only")
    with f3:
        emerg_only = st.checkbox("24x7 Emergency Only")

    params: Dict[str, Any] = {
        "type": sel_type,
        "speciality": sel_spec,
        "q": search_q,
        "pmjay": "1" if pmjay_only else "0",
        "emergency": "1" if emerg_only else "0",
    }
    if sel_state != "All":
        params["state"] = sel_state
    if sel_dist != "All":
        params["district"] = sel_dist
    if st.session_state.get("gps_lat") is not None:
        params["lat"] = st.session_state["gps_lat"]
        params["lon"] = st.session_state["gps_lon"]

    with st.spinner("Searching hospitals..."):
        ok, res = api.get("/api/hospitals", params=params)

    if not ok:
        st.error(res.get("error", "Could not load hospitals."))
        return

    st.caption(f"Location source: `{res.get('source_note', '')}` | Matches found: **{res.get('count', 0)}**")
    hospitals = res.get("hospitals", [])
    if not hospitals:
        st.info("No hospitals matched these filters. Try selecting 'All' districts or broadening search criteria.")
        return

    center_lat, center_lon = (
        (st.session_state["gps_lat"], st.session_state["gps_lon"])
        if st.session_state.get("gps_lat") is not None
        else (
            get_location_coords(sel_state, sel_dist)
            if (sel_state != "All" and sel_dist != "All")
            else (float(hospitals[0]["lat"]), float(hospitals[0]["lon"]))
        )
    )
    render_hospitals_map(hospitals, center_lat, center_lon, user_gps=st.session_state.get("gps_lat") is not None)

    for h in hospitals:
        dist_txt = f"📍 {h['distance_km']} km (~{h['estimated_travel_mins']} min)" if h.get("distance_km") is not None else ""
        depts = ", ".join(h.get("departments") or ["General Medicine"])
        pmjay_badge = "<span class='he-badge he-badge-green'>PM-JAY</span>" if h.get("pmjay_empanelled") else ""
        emerg_badge = "<span class='he-badge he-badge-red'>24x7 Emergency</span>" if h.get("emergency_24x7") else ""
        beds_txt = (
            f"General Beds: {h.get('general_beds_avail', 0)}/{h.get('general_beds_total', 0)} | ICU: {h.get('icu_beds_avail', 0)}/{h.get('icu_beds_total', 0)}"
            if int(h.get("general_beds_total") or 0) > 0
            else "Bed availability: Information Unavailable"
        )
        st.markdown(
            clean_html(
                f"""
                <div class='he-card'>
                  <div class='he-card-title'>{h['name']} {dist_txt}</div>
                  <div><span class='he-badge he-badge-blue'>{h['hospital_type']}</span>{pmjay_badge}{emerg_badge}
                       <span class='he-badge he-badge-blue'>{h['source']}</span></div>
                  <div style='margin-top:6px;font-size:13.5px;color:#334155;'>
                    <b>Address:</b> {h['address']} &bull; <b>Phone:</b> {h['phone']}<br/>
                    <b>Departments:</b> {depts} &bull; <b>Doctors:</b> {h.get('doctor_count', 0)} &bull; {beds_txt}
                  </div>
                </div>
                """
            ),
            unsafe_allow_html=True,
        )
        b1, b2, b3 = st.columns([1, 1, 2])
        with b1:
            if st.button("View Details", key=f"hdet_{h['id']}", width="stretch"):
                st.session_state["selected_hospital_id"] = int(h["id"])
                st.session_state["pending_nav"] = "Hospital Details"
                st.rerun()
        with b2:
            if st.button("Book Doctor", key=f"hbook_{h['id']}", type="primary", width="stretch"):
                st.session_state["booking_hospital_id"] = int(h["id"])
                st.session_state["pending_nav"] = "Appointment Booking"
                st.rerun()
        with b3:
            st.link_button("Google Maps Directions", f"https://www.google.com/maps/search/?api=1&query={h['lat']},{h['lon']}")


def render_hospital_details_page() -> None:
    st.subheader("🏢 Hospital Details & Departments")
    ok_all, list_res = api.get("/api/hospitals", params={"external": "0"})
    hosp_list = list_res.get("hospitals", []) if ok_all else []
    if not hosp_list:
        st.warning("No hospitals loaded.")
        return

    hosp_ids = [int(h["id"]) for h in hosp_list]
    sel_id = st.session_state.get("selected_hospital_id")
    idx = hosp_ids.index(sel_id) if sel_id in hosp_ids else 0
    chosen_id = st.selectbox(
        "Select Hospital",
        hosp_ids,
        index=idx,
        format_func=lambda hid: next((f"{h['name']} ({h['city']}, {h['state']})" for h in hosp_list if int(h["id"]) == hid), str(hid)),
    )
    st.session_state["selected_hospital_id"] = chosen_id

    ok, res = api.get(f"/api/hospitals/{chosen_id}")
    if not ok:
        st.error(res.get("error", "Could not load hospital details."))
        return
    h = res["hospital"]

    st.markdown(f"### {h['name']}")
    st.caption(f"{h['hospital_type']} | {h['city']}, {h['district']}, {h['state']} | Source: `{h['source']}`")
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("General Beds", f"{h['general_beds_avail']}/{h['general_beds_total']}")
    c2.metric("ICU Beds", f"{h['icu_beds_avail']}/{h['icu_beds_total']}")
    c3.metric("Oxygen Beds", h["oxygen_beds_avail"])
    c4.metric("Doctors Listed", len(h.get("doctors", [])))

    st.write(f"**Address:** {h['address']}")
    st.write(f"**Contact:** {h['phone']} | **Emergency Helpline:** {h['emergency_phone']}")
    st.write(f"**Departments:** {', '.join(h.get('departments') or ['General Medicine'])}")
    st.write(f"**Facilities:** {', '.join(h.get('facilities') or ['OPD'])}")

    st.markdown("#### Doctors at This Hospital")
    docs = h.get("doctors") or []
    if not docs:
        st.info("No doctors are registered for this hospital yet.")
    else:
        for d in docs:
            st.markdown(
                f"<div class='he-card'><div class='he-card-title'>{d['full_name']} ({d['specialization']})</div>"
                f"{d['qualification']} &bull; Reg: {d['nmc_reg_no']} &bull; Exp: {d['experience_years']} yrs &bull; Fee: Rs. {d['consultation_fee']}<br/>"
                f"Visiting Days: {d['visiting_days']} | Morning: {d['morning_hours']} | Evening: {d['evening_hours']}</div>",
                unsafe_allow_html=True,
            )
            if st.button("Book Appointment with Doctor", key=f"det_bk_{d['id']}"):
                st.session_state["booking_hospital_id"] = int(h["id"])
                st.session_state["booking_doctor_id"] = int(d["id"])
                st.session_state["pending_nav"] = "Appointment Booking"
                st.rerun()


def render_doctor_directory_page() -> None:
    st.subheader("👨‍⚕️ Doctor Directory & Availability")
    c1, c2, c3 = st.columns(3)
    with c1:
        spec = st.selectbox("Department / Specialization", ["All", "General Medicine", "Cardiology", "Pediatrics", "Orthopedics", "Gynecology & Obstetrics", "Neurology", "Pulmonology", "Dermatology"])
    with c2:
        states = ["All"] + get_states()
        sel_state = st.selectbox("Filter by State", states)
    with c3:
        q = st.text_input("Search doctor or hospital name")

    params: Dict[str, Any] = {"q": q}
    if spec != "All":
        params["specialization"] = spec
    if sel_state != "All":
        params["state"] = sel_state

    ok, res = api.get("/api/doctors", params=params)
    if not ok:
        st.error(res.get("error", "Could not fetch doctors."))
        return
    docs = res.get("doctors", [])
    if not docs:
        st.info("No doctors matched your criteria.")
        return

    for d in docs:
        eff = d.get("effective_status", "Available")
        badge = _status_badge(eff)
        sp_info = SPECIALIZATION_DETAILS.get(d["specialization"], {})
        treats_txt = f"<br/><b>Specialty Scope:</b> {sp_info['field']} — {sp_info['treats']}" if sp_info else ""
        st.markdown(
            clean_html(
                f"""
                <div class='he-card'>
                  <div class='he-card-title'>{d['full_name']} — {d['specialization']} {badge}</div>
                  <div style='font-size:13.5px;color:#334155;'>
                    <b>Hospital:</b> {d['hospital_name']} ({d['city']}, {d['state']})<br/>
                    <b>Qualification:</b> {d['qualification']} &bull; <b>Reg No:</b> {d['nmc_reg_no']} &bull; <b>Experience:</b> {d['experience_years']} yrs<br/>
                    <b>Fee:</b> Rs. {d['consultation_fee']} &bull; <b>Visit Duration:</b> {d['consultation_duration_mins']} mins &bull;
                    <b>Schedule:</b> {d['visiting_days']} | Morning: {d['morning_hours']} | Evening: {d['evening_hours']}
                    {treats_txt}
                  </div>
                </div>
                """
            ),
            unsafe_allow_html=True,
        )
        if st.button("Book Slot", key=f"dir_bk_{d['id']}", type="primary"):
            st.session_state["booking_hospital_id"] = int(d["hospital_id"])
            st.session_state["booking_doctor_id"] = int(d["id"])
            st.session_state["pending_nav"] = "Appointment Booking"
            st.rerun()


def render_appointment_booking_page(user: Dict[str, Any]) -> None:
    st.subheader("📅 Appointment Booking")
    st.caption("Location -> Hospital -> Department -> Doctor -> Date -> Time Slot -> Confirm Booking")

    ok_h, h_res = api.get("/api/hospitals", params={"external": "0"})
    hosp_list = h_res.get("hospitals", []) if ok_h else []
    if not hosp_list:
        st.warning("No hospitals available for booking.")
        return

    # Optional state filter helper
    states = ["All"] + sorted({h["state"] for h in hosp_list})
    sel_st = st.selectbox("Step 1: Filter Location (State)", states, index=0)
    filtered_h = [h for h in hosp_list if sel_st == "All" or h["state"] == sel_st]
    if not filtered_h:
        filtered_h = hosp_list

    hosp_ids = [int(h["id"]) for h in filtered_h]
    pref_hid = st.session_state.get("booking_hospital_id")
    h_idx = hosp_ids.index(pref_hid) if pref_hid in hosp_ids else 0
    sel_hid = st.selectbox(
        "Step 2: Select Hospital",
        hosp_ids,
        index=h_idx,
        format_func=lambda hid: next((f"{h['name']} ({h['city']}, {h['state']})" for h in filtered_h if int(h["id"]) == hid), str(hid)),
    )

    ok_d, d_res = api.get("/api/doctors", params={"hospital_id": sel_hid})
    docs = d_res.get("doctors", []) if ok_d else []
    if not docs:
        st.info("No doctors are currently registered under this hospital.")
        return

    depts = ["All"] + sorted({d["specialization"] for d in docs})
    sel_dept = st.selectbox("Step 3: Select Department", depts)
    dept_docs = [d for d in docs if sel_dept == "All" or d["specialization"] == sel_dept]

    doc_ids = [int(d["id"]) for d in dept_docs]
    pref_did = st.session_state.get("booking_doctor_id")
    d_idx = doc_ids.index(pref_did) if pref_did in doc_ids else 0
    sel_did = st.selectbox(
        "Step 4: Select Doctor",
        doc_ids,
        index=d_idx,
        format_func=lambda did: next((f"{d['full_name']} ({d['specialization']} | Rs. {d['consultation_fee']})" for d in dept_docs if int(d["id"]) == did), str(did)),
    )
    sel_doc = next(d for d in dept_docs if int(d["id"]) == sel_did)

    st.info(
        f"**{sel_doc['full_name']}** ({sel_doc['qualification']}) | Reg: {sel_doc['nmc_reg_no']} | "
        f"Visiting Days: {sel_doc['visiting_days']} | Morning: {sel_doc['morning_hours']} | Evening: {sel_doc['evening_hours']}"
    )

    c_date, c_mode = st.columns(2)
    with c_date:
        appt_date = st.date_input("Step 5: Appointment Date", value=date.today(), min_value=date.today(), max_value=date.today() + timedelta(days=30))
    with c_mode:
        visit_type = st.radio("Consultation Mode", ["In-Person OPD", "Online Video Consultation"], horizontal=True)

    ok_s, s_res = api.get(f"/api/doctors/{sel_did}/slots", params={"date": appt_date.isoformat()})
    if not ok_s:
        st.error(s_res.get("error", "Could not check slots."))
        return

    avail_slots = s_res.get("available_slots", [])
    booked_slots = s_res.get("booked_slots", [])
    st.caption(f"Available slots: **{len(avail_slots)}** | Booked slots: **{len(booked_slots)}** | Status: **{s_res.get('effective_status', '')}**")

    if not avail_slots:
        st.warning(s_res.get("reason") or "No open appointment slots on this date. Please choose another date.")
        return

    slot_time = st.selectbox("Step 6: Select Available Time Slot", avail_slots)
    reason = st.text_input("Reason for Visit / Chief Complaint", placeholder="e.g. Fever since 2 days, BP follow-up...")
    share_records = st.checkbox("Share my uploaded medical records with this hospital/doctor for this consultation")

    if st.button("Step 7: Confirm Appointment Booking", type="primary"):
        with st.spinner("Confirming booking transaction in MySQL..."):
            ok_b, b_res = api.post(
                "/api/appointments/book",
                {
                    "hospital_id": sel_hid,
                    "doctor_id": sel_did,
                    "appointment_date": appt_date.isoformat(),
                    "slot_time": slot_time,
                    "visit_type": visit_type,
                    "reason": reason,
                    "share_records": share_records,
                },
            )
        if ok_b:
            appt = b_res["appointment"]
            st.success(b_res.get("message", "Appointment booked!"))
            st.markdown(render_token_slip_card_html(appt, user), unsafe_allow_html=True)
            ok_pdf, pdf_bytes, _ = api.download_bytes(f"/api/appointments/{appt['id']}/token-slip")
            if ok_pdf:
                st.download_button(
                    "Download OPD Token Slip (PDF)",
                    data=pdf_bytes,
                    file_name=f"HospitEase_Token_{appt['booking_code']}.pdf",
                    mime="application/pdf",
                )
        else:
            st.error(b_res.get("error", "Could not confirm booking."))


def render_my_appointments_page(user: Dict[str, Any]) -> None:
    st.subheader("🎫 My Appointments & Live OPD Queue")
    ok, res = api.get("/api/appointments")
    if not ok:
        st.error(res.get("error", "Could not fetch appointments."))
        return
    appts = res.get("appointments", [])
    if not appts:
        st.info("You have no appointments yet. Go to Appointment Booking to schedule one.")
        return

    for a in appts:
        qd_live = None
        if a["status"] not in ("Cancelled", "Completed", "No-Show"):
            ok_q, q_res = api.get("/api/queue/live", params={"doctor_id": a["doctor_id"], "date": a["appointment_date"], "patient_token": a["token_number"]})
            if ok_q:
                qd_live = q_res["queue"]
        st.markdown(render_token_slip_card_html(a, user, queue_info=qd_live), unsafe_allow_html=True)
        col1, col2, col3, col4 = st.columns(4)
        with col1:
            ok_pdf, pdf_bytes, _ = api.download_bytes(f"/api/appointments/{a['id']}/token-slip")
            if ok_pdf:
                st.download_button(
                    "Download Slip PDF",
                    data=pdf_bytes,
                    file_name=f"Token_{a['booking_code']}.pdf",
                    mime="application/pdf",
                    key=f"pdf_{a['id']}",
                )
        with col2:
            if a["status"] == "Booked" and st.button("Check-In (Arrived)", key=f"ci_{a['id']}"):
                ok_u, u_res = api.patch(f"/api/appointments/{a['id']}/status", {"status": "Checked-In"})
                st.success(u_res.get("message", "Checked in!")) if ok_u else st.error(u_res.get("error", "Failed"))
                st.rerun()
        with col3:
            if a["status"] in ("Booked", "Checked-In") and st.button("Cancel Booking", key=f"can_{a['id']}"):
                ok_c, c_res = api.post(f"/api/appointments/{a['id']}/cancel", {})
                st.success(c_res.get("message", "Cancelled.")) if ok_c else st.error(c_res.get("error", "Cancel failed."))
                st.rerun()
        with col4:
            if qd_live is not None:
                st.caption(f"Now Serving #{qd_live['current_token']:02d} | Ahead: {qd_live['patients_ahead']} (~{qd_live['estimated_wait_mins']}m est.)")
        with st.expander(f"🖨️ Print-Ready Token Slip ({a['booking_code']})"):
            components.html(build_token_slip_html(a, user), height=340, scrolling=True)
