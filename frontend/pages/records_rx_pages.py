"""Patient Health Records, Prescription Management & Profile/Settings pages."""

from __future__ import annotations

import base64
from datetime import date
from typing import Any, Dict

import streamlit as st
import streamlit.components.v1 as components

from backend.utils.file_storage import ALLOWED_RECORD_TYPES
from backend.utils.pdf_generator import build_prescription_html
from config.settings import SUPPORTED_LANGUAGES
from data.india_locations import get_districts, get_states
from data.medical_knowledge import explain_medicine
from frontend.components.widgets import render_prescription_slip_card_html
from frontend.services.api_client import api


def render_health_records_page(user: Dict[str, Any]) -> None:
    st.subheader("📁 My Health Records & Visit Timeline")
    st.caption("Private storage: only you can access these documents unless you explicitly consent during booking.")

    with st.expander("➕ Upload Previous Report / Discharge Summary / Document", expanded=True):
        with st.form("upload_record_form"):
            c1, c2 = st.columns(2)
            with c1:
                rec_type = st.selectbox("Document Category", ALLOWED_RECORD_TYPES)
                title = st.text_input("Document Title *", placeholder="e.g. Complete Blood Count Report")
                rec_date = st.date_input("Report Date", value=date.today())
            with c2:
                hosp_name = st.text_input("Hospital / Lab Name")
                doc_name = st.text_input("Doctor Name")
                notes = st.text_input("Notes / Remarks")
            up_file = st.file_uploader("Select File (PDF, PNG, JPG, TXT — max 10 MB)", type=["pdf", "png", "jpg", "jpeg", "txt"])
            if st.form_submit_button("Validate & Save Privately", type="primary"):
                if not up_file:
                    st.error("Please select a file to upload.")
                else:
                    raw = up_file.getvalue()
                    ok, res = api.upload_file(
                        "/api/records/upload",
                        {
                            "record_type": rec_type,
                            "title": title or up_file.name,
                            "record_date": rec_date.isoformat(),
                            "hospital_name": hosp_name,
                            "doctor_name": doc_name,
                            "notes": notes,
                        },
                        up_file.name,
                        raw,
                    )
                    st.success(res.get("message", "Saved!")) if ok else st.error(res.get("error", "Upload rejected."))
                    if ok:
                        st.rerun()

    st.markdown("#### Filter Records")
    f1, f2, f3 = st.columns(3)
    with f1:
        f_type = st.selectbox("Type Filter", ["All"] + ALLOWED_RECORD_TYPES)
    with f2:
        f_start = st.text_input("From Date (YYYY-MM-DD)", value="")
    with f3:
        f_end = st.text_input("To Date (YYYY-MM-DD)", value="")

    params: Dict[str, Any] = {}
    if f_type != "All":
        params["record_type"] = f_type
    if f_start.strip():
        params["start_date"] = f_start.strip()
    if f_end.strip():
        params["end_date"] = f_end.strip()

    ok, res = api.get("/api/records", params=params)
    if not ok:
        st.error(res.get("error", "Could not load medical records."))
        return
    docs = res.get("documents", [])
    visits = res.get("visit_records", [])

    tab_docs, tab_timeline = st.tabs([f"Uploaded Documents ({len(docs)})", f"Visit & Record Timeline ({len(visits)})"])
    with tab_docs:
        if not docs:
            st.info("No uploaded documents match your filter.")
        for d in docs:
            st.markdown(
                f"<div class='he-card'><div class='he-card-title'>{d['title']} "
                f"<span class='he-badge he-badge-blue'>{d['record_type']}</span></div>"
                f"Date: <b>{d['record_date']}</b> &bull; File: `{d['original_filename']}` ({round(int(d['file_size_bytes'])/1024, 1)} KB)<br/>"
                f"Hospital: {d.get('hospital_name') or '-'} &bull; Doctor: {d.get('doctor_name') or '-'}</div>",
                unsafe_allow_html=True,
            )
            c1, c2, c3 = st.columns(3)
            ok_dl, raw_b, mime = api.download_bytes(f"/api/records/{d['id']}/download")
            with c1:
                if ok_dl:
                    st.download_button("Download File", data=raw_b, file_name=d["original_filename"], mime=mime, key=f"dl_doc_{d['id']}")
            with c2:
                if ok_dl and st.button("Preview Report", key=f"prev_doc_{d['id']}"):
                    st.session_state[f"show_prev_{d['id']}"] = not st.session_state.get(f"show_prev_{d['id']}", False)
            with c3:
                if st.button("Delete Document", key=f"del_doc_{d['id']}"):
                    ok_del, d_res = api.delete(f"/api/records/{d['id']}")
                    st.success(d_res.get("message", "Deleted.")) if ok_del else st.error(d_res.get("error", "Delete failed."))
                    st.rerun()

            if ok_dl and st.session_state.get(f"show_prev_{d['id']}"):
                with st.expander(f"📄 Inline Preview — {d['original_filename']}", expanded=True):
                    if mime.startswith("image/"):
                        st.image(raw_b, caption=d["title"], use_container_width=True)
                    elif mime == "text/plain":
                        st.code(raw_b.decode("utf-8", errors="replace"), language="text")
                    elif mime == "application/pdf":
                        b64_pdf = base64.b64encode(raw_b).decode("ascii")
                        st.markdown(
                            f'<iframe src="data:application/pdf;base64,{b64_pdf}" width="100%" height="440" type="application/pdf"></iframe>',
                            unsafe_allow_html=True,
                        )
                    else:
                        st.info("Preview not available for this format; use Download File above.")

    with tab_timeline:
        if not visits:
            st.info("Your visit history timeline will appear here as visits and records are added.")
        for v in visits:
            st.markdown(
                f"- **{v['record_date']}** — **{v['title']}** (`{v['record_type']}`) "
                f"| {v.get('hospital_name') or ''} {v.get('doctor_name') or ''} — {v.get('notes') or ''}"
            )


def render_prescriptions_page(user: Dict[str, Any]) -> None:
    st.subheader("💊 Prescription Management & Medicine Tracker")
    st.caption("Prescriptions are issued strictly by authorized doctors. Use the tracker below to log adherence safely.")

    ok_rx, rx_res = api.get("/api/prescriptions")
    rxs = rx_res.get("prescriptions", []) if ok_rx else []
    ok_m, m_res = api.get("/api/medicines")
    scheds = m_res.get("schedules", []) if ok_m else []
    logs = m_res.get("logs", []) if ok_m else []

    tab_rx, tab_meds = st.tabs([f"Doctor-Issued Prescriptions ({len(rxs)})", f"Active Medicine Schedule ({len(scheds)})"])
    with tab_rx:
        if not rxs:
            st.info("No prescriptions issued yet.")
        for rx in rxs:
            st.markdown(render_prescription_slip_card_html(rx), unsafe_allow_html=True)
            st.info(f"**Patient-Friendly Summary:** {rx.get('simple_english_summary', '')}")
            ok_pdf, pdf_bytes, _ = api.download_bytes(f"/api/prescriptions/{rx['id']}/pdf")
            if ok_pdf:
                st.download_button(
                    "Download Prescription PDF",
                    data=pdf_bytes,
                    file_name=f"HospitEase_Rx_{rx['id']}.pdf",
                    mime="application/pdf",
                    key=f"rx_pdf_{rx['id']}",
                )
            with st.expander(f"🖨️ Print-Ready Prescription Slip (#{rx['id']})"):
                components.html(build_prescription_html(rx, printable=True), height=460, scrolling=True)

    with tab_meds:
        if not scheds:
            st.info("No active medicine schedules right now.")
        else:
            st.info(f"⏰ Active Reminder: You have **{len(scheds)}** active medicine schedule(s) due today. Mark each dose below after taking it.")
        lang = user.get("preferred_language", "en")
        for s in scheds:
            info = explain_medicine(s["medicine_name"], lang)
            st.markdown(
                f"<div class='he-card'><div class='he-card-title'>{s['medicine_name']} ({s['dosage']}) "
                f"<span class='he-badge he-badge-green'>{info['category']}</span></div>"
                f"Frequency: <b>{s['frequency']}</b> | Window: {s['start_date']} to {s['end_date']}<br/>"
                f"<b>Purpose:</b> {info['purpose']}<br/>"
                f"<b>How to take:</b> {info['how_to_take']} | <b>Precautions:</b> {info['precautions']}<br/>"
                f"<span style='font-size:12px;color:#0f766e;'><b>If missed:</b> {info['missed_dose']}</span></div>",
                unsafe_allow_html=True,
            )
            c1, c2, c3 = st.columns(3)
            slot_lbl = (s.get("schedule_times") or ["Morning"])[0]
            with c1:
                if st.button("✅ Mark Taken", key=f"med_t_{s['id']}"):
                    ok_l, l_res = api.post("/api/medicines/log", {"schedule_id": int(s["id"]), "scheduled_time": slot_lbl, "action": "Taken"})
                    st.success(l_res.get("message", "Logged")) if ok_l else st.error(l_res.get("error", "Error"))
                    st.rerun()
            with c2:
                if st.button("⏰ Snooze", key=f"med_s_{s['id']}"):
                    api.post("/api/medicines/log", {"schedule_id": int(s["id"]), "scheduled_time": slot_lbl, "action": "Snoozed"})
                    st.rerun()
            with c3:
                if st.button("⚠️ Missed", key=f"med_m_{s['id']}"):
                    api.post("/api/medicines/log", {"schedule_id": int(s["id"]), "scheduled_time": slot_lbl, "action": "Missed"})
                    st.rerun()

        if logs:
            st.markdown("#### Recent Dose Adherence Logs")
            for lg in logs[:10]:
                st.caption(f"• {lg['log_date']} ({lg['scheduled_time']}): **{lg['action']}**")


def render_profile_settings_page(user: Dict[str, Any]) -> None:
    st.subheader("⚙️ Profile, ABHA & Settings")
    states = get_states()
    cur_state = user.get("state") if user.get("state") in states else "Karnataka"

    with st.form("profile_settings_form"):
        c1, c2 = st.columns(2)
        with c1:
            full_name = st.text_input("Full Name *", value=user.get("full_name", ""))
            phone = st.text_input("Mobile Number", value=user.get("phone", ""))
            age = st.number_input("Age", min_value=0, max_value=120, value=int(user.get("age") or 28))
            gender = st.selectbox(
                "Gender",
                ["Female", "Male", "Other", "Prefer not to say"],
                index=["Female", "Male", "Other", "Prefer not to say"].index(user.get("gender"))
                if user.get("gender") in ["Female", "Male", "Other", "Prefer not to say"]
                else 3,
            )
            abha = st.text_input("14-Digit ABHA Number", value=user.get("abha_number", ""), placeholder="91-1234-5678-9012")
        with c2:
            sel_state = st.selectbox("State / UT", states, index=states.index(cur_state))
            dists = get_districts(sel_state)
            cur_dist = user.get("district") if user.get("district") in dists else dists[0]
            sel_dist = st.selectbox("District", dists, index=dists.index(cur_dist))
            city = st.text_input("City / Area", value=user.get("city", sel_dist))
            pref_lang = st.selectbox(
                "Preferred Language",
                list(SUPPORTED_LANGUAGES.keys()),
                index=list(SUPPORTED_LANGUAGES.keys()).index(user.get("preferred_language", "en"))
                if user.get("preferred_language", "en") in SUPPORTED_LANGUAGES
                else 0,
                format_func=lambda k: SUPPORTED_LANGUAGES[k],
            )
            blood_group = st.text_input("Blood Group", value=user.get("blood_group", ""))
        allergies = st.text_input("Known Allergies", value=user.get("allergies", ""))
        chronic = st.text_input("Chronic Conditions", value=user.get("chronic_conditions", ""))
        emerg_contact = st.text_input("Emergency Contact", value=user.get("emergency_contact", ""))

        if st.form_submit_button("Save Profile & Settings", type="primary"):
            ok, res = api.put(
                "/api/auth/profile",
                {
                    "full_name": full_name,
                    "phone": phone,
                    "age": int(age),
                    "gender": gender,
                    "state": sel_state,
                    "district": sel_dist,
                    "city": city,
                    "preferred_language": pref_lang,
                    "abha_number": abha,
                    "blood_group": blood_group,
                    "allergies": allergies,
                    "chronic_conditions": chronic,
                    "emergency_contact": emerg_contact,
                },
            )
            if ok:
                st.session_state["auth_user"] = res["user"]
                st.session_state["ui_lang"] = res["user"].get("preferred_language", "en")
                st.success(res.get("message", "Profile updated."))
                st.rerun()
            else:
                st.error(res.get("error", "Could not update profile."))
