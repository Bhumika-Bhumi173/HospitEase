"""HospitEase — AI-Powered Smart Hospitalization & Rural Healthcare Platform.

Run with:
    streamlit run app.py
"""

from __future__ import annotations

import time
import streamlit as st

st.set_page_config(
    page_title="HospitEase | Smart Hospital Discovery & Healthcare",
    page_icon="🏥",
    layout="wide",
    initial_sidebar_state="expanded",
)

from auth import login_doctor, login_patient, register_doctor, register_patient
from config import APP_NAME
from database import get_hospitals_by_location, init_db, upsert_hospital
from hospital_discovery import discover_hospitals
from india_locations import get_all_states, get_districts_for_state
from seed_data import ensure_seed_data
from specializations import SPECIALIZATIONS
from translations import LANG_OPTIONS
from ui_components import (
    inject_global_css,
    render_footer,
    render_sos_banner,
    render_splash_page,
)
from views.doctor_portal import render_doctor_portal
from views.emergency_public import render_emergency_center
from views.patient_portal import render_patient_portal


def _bootstrap_app() -> None:
    """Initialize DB and seed verified data safely on first run."""
    if not st.session_state.get("_db_bootstrapped"):
        ok, msg = init_db()
        if not ok:
            st.error(msg)
            st.stop()
        ensure_seed_data()
        st.session_state["_db_bootstrapped"] = True


def _render_loading_transition() -> None:
    """Show a brief, attractive initial loading splash animation once per session."""
    if st.session_state.get("_splash_loaded"):
        return
    render_splash_page()
    prog = st.progress(0, text="Initializing HospitEase / Hospicare Smart Health Services...")
    for pct, label in [
        (30, "Loading All Indian States & District Directories..."),
        (65, "Connecting Live OPD Queue & ABHA Consent Engine..."),
        (100, "Ready! Welcome to HospitEase."),
    ]:
        time.sleep(0.18)
        prog.progress(pct, text=label)
    prog.empty()
    st.session_state["_splash_loaded"] = True


def _render_patient_auth() -> None:
    st.subheader("👤 Patient Portal — Login or Create New Account")
    tab_login, tab_reg = st.tabs(["🔑 Patient Login", "📝 New Patient Registration"])

    with tab_login:
        with st.form("pat_login_form"):
            email = st.text_input("Email Address", placeholder="patient@hospitease.in")
            pwd = st.text_input("Password", type="password", placeholder="Enter your password")
            sub = st.form_submit_button("Login as Patient", type="primary", use_container_width=True)
        if sub:
            ok, res = login_patient(email, pwd)
            if ok:
                st.session_state["user_role"] = "patient"
                st.session_state["user"] = res
                st.session_state["lang"] = res.get("preferred_lang", "en")
                st.rerun()
            else:
                st.error(str(res))

        with st.expander("Demo Patient Credentials (For Quick Evaluation)"):
            st.code("Email: patient@hospitease.in\nPassword: Patient@123")

    with tab_reg:
        states = get_all_states()
        default_s_idx = states.index("Karnataka") if "Karnataka" in states else 0
        c_loc1, c_loc2 = st.columns(2)
        with c_loc1:
            r_state = st.selectbox("State / UT", states, index=default_s_idx, key="reg_pat_state")
        dists = get_districts_for_state(r_state)
        default_d_idx = dists.index("Ballari") if "Ballari" in dists else 0
        with c_loc2:
            r_dist = st.selectbox("District / City", dists, index=default_d_idx, key="reg_pat_dist")

        with st.form("pat_reg_form"):
            c1, c2 = st.columns(2)
            name = c1.text_input("Full Name *")
            phone = c2.text_input("Mobile Number (10 digits) *")
            email = c1.text_input("Email Address *")
            pwd = c2.text_input("Create Password (min 6 chars) *", type="password")
            c3, c4, c5 = st.columns(3)
            age = c3.number_input("Age", min_value=0, max_value=120, value=28)
            gender = c4.selectbox("Gender", ["Female", "Male", "Other", "Prefer not to say"])
            blood = c5.selectbox("Blood Group", ["O+", "O-", "A+", "A-", "B+", "B-", "AB+", "AB-"])
            c6, c7 = st.columns(2)
            abha = c6.text_input("14-Digit ABHA ID (Optional)", placeholder="91-1234-5678-9012")
            pref_lang = c7.selectbox(
                "Preferred Language",
                options=list(LANG_OPTIONS.keys()),
                format_func=lambda k: LANG_OPTIONS[k],
            )
            allergies = st.text_input("Known Allergies (Optional)", value="None reported")
            reg_btn = st.form_submit_button("✅ Create Patient Account", type="primary", use_container_width=True)

        if reg_btn:
            ok, res = register_patient(
                {
                    "name": name,
                    "email": email,
                    "phone": phone,
                    "password": pwd,
                    "age": age,
                    "gender": gender,
                    "blood_group": blood,
                    "allergies": allergies,
                    "state": r_state,
                    "district": r_dist,
                    "abha_id": abha,
                    "preferred_lang": pref_lang,
                }
            )
            if ok:
                st.success("🎉 Patient account created! Logging you in...")
                _, pat = login_patient(email, pwd)
                st.session_state["user_role"] = "patient"
                st.session_state["user"] = pat
                st.session_state["lang"] = pref_lang
                st.rerun()
            else:
                st.error(str(res))


def _render_doctor_auth() -> None:
    st.subheader("👨‍⚕️ Doctor & Hospital Portal — Login or Register")
    tab_login, tab_reg = st.tabs(["🔑 Doctor Login", "📝 Register New Doctor"])

    with tab_login:
        with st.form("doc_login_form"):
            email = st.text_input("Doctor Email Address", placeholder="doctor@hospitease.in")
            pwd = st.text_input("Password", type="password", placeholder="Enter your password")
            sub = st.form_submit_button("Login as Doctor", type="primary", use_container_width=True)
        if sub:
            ok, res = login_doctor(email, pwd)
            if ok:
                st.session_state["user_role"] = "doctor"
                st.session_state["user"] = res
                st.rerun()
            else:
                st.error(str(res))

        with st.expander("Demo Doctor Credentials (For Quick Evaluation)"):
            st.code("Email: doctor@hospitease.in\nPassword: Doctor@123")

    with tab_reg:
        states = get_all_states()
        default_s_idx = states.index("Karnataka") if "Karnataka" in states else 0
        dc1, dc2 = st.columns(2)
        with dc1:
            d_state = st.selectbox("Hospital State / UT", states, index=default_s_idx, key="reg_doc_state")
        dists = get_districts_for_state(d_state)
        default_d_idx = dists.index("Ballari") if "Ballari" in dists else 0
        with dc2:
            d_dist = st.selectbox("Hospital District / City", dists, index=default_d_idx, key="reg_doc_dist")

        hosps, _ = discover_hospitals(d_state, d_dist, fetch_live=False)
        hosp_opts = {f"{h['name']} ({h['hospital_type']})": h["id"] for h in hosps}
        hosp_opts["➕ Register a New Hospital / Clinic"] = -1

        sel_hosp_lbl = st.selectbox("Select Affiliated Hospital / Clinic", list(hosp_opts.keys()))
        sel_hid = hosp_opts[sel_hosp_lbl]

        new_hosp_name = ""
        new_hosp_addr = ""
        if sel_hid == -1:
            nh1, nh2 = st.columns(2)
            new_hosp_name = nh1.text_input("New Hospital / Clinic Name *")
            new_hosp_addr = nh2.text_input("Hospital Full Address *")

        with st.form("doc_reg_form"):
            c1, c2 = st.columns(2)
            d_name = c1.text_input("Doctor Full Name *", placeholder="Dr. Rajesh Sharma")
            d_phone = c2.text_input("Contact Mobile *")
            d_email = c1.text_input("Doctor Email *")
            d_pwd = c2.text_input("Create Password (min 6 chars) *", type="password")
            c3, c4, c5 = st.columns(3)
            spec = c3.selectbox("Specialization", list(SPECIALIZATIONS.keys()))
            qual = c4.text_input("Qualification", value="MBBS, MD")
            reg_no = c5.text_input("NMC / State Reg No.", value="NMC-2024-7712")
            c6, c7, c8 = st.columns(3)
            exp = c6.number_input("Experience (Years)", min_value=1, max_value=60, value=6)
            fee = c7.number_input("Consultation Fee (₹)", min_value=0, max_value=5000, value=300)
            langs = c8.text_input("Languages Spoken", value="English, Kannada, Telugu")
            reg_btn = st.form_submit_button("✅ Register Doctor Account", type="primary", use_container_width=True)

        if reg_btn:
            target_hid = sel_hid
            if target_hid == -1:
                if not new_hosp_name.strip():
                    st.error("Please enter the new hospital or clinic name.")
                    return
                ok_h, hid_or_err = upsert_hospital(
                    {
                        "name": new_hosp_name.strip(),
                        "hospital_type": "Clinic / Hospital",
                        "state": d_state,
                        "district": d_dist,
                        "city": d_dist.split("(")[0].strip(),
                        "address": new_hosp_addr.strip() or f"{d_dist}, {d_state}",
                        "phone": d_phone,
                    }
                )
                if not ok_h:
                    st.error(str(hid_or_err))
                    return
                target_hid = hid_or_err

            ok, res = register_doctor(
                {
                    "name": d_name,
                    "email": d_email,
                    "phone": d_phone,
                    "password": d_pwd,
                    "hospital_id": target_hid,
                    "specialization": spec,
                    "qualification": qual,
                    "reg_number": reg_no,
                    "experience_years": exp,
                    "consultation_fee": fee,
                    "languages": langs,
                }
            )
            if ok:
                st.success("🎉 Doctor account created! Logging into Doctor Portal...")
                _, doc = login_doctor(d_email, d_pwd)
                st.session_state["user_role"] = "doctor"
                st.session_state["user"] = doc
                st.rerun()
            else:
                st.error(str(res))


def main() -> None:
    try:
        inject_global_css()
        _bootstrap_app()

        role = st.session_state.get("user_role")
        user = st.session_state.get("user")

        if role == "patient" and user:
            render_patient_portal(user)
            render_footer()
            return

        if role == "doctor" and user:
            render_doctor_portal(user)
            render_footer()
            return

        # Unauthenticated Landing / Splash + Role Switcher + Emergency 112 Access
        _render_loading_transition()
        if st.session_state.get("_splash_loaded"):
            render_splash_page()

        lang = st.session_state.get("lang", "en")
        top_c1, top_c2 = st.columns([3, 1])
        with top_c2:
            sel_lang = st.selectbox(
                "🌐 Language",
                options=list(LANG_OPTIONS.keys()),
                format_func=lambda k: LANG_OPTIONS[k],
                index=list(LANG_OPTIONS.keys()).index(lang) if lang in LANG_OPTIONS else 0,
                key="landing_lang",
            )
            st.session_state["lang"] = sel_lang
            lang = sel_lang

        render_sos_banner(lang)

        mode_tab1, mode_tab2, mode_tab3 = st.tabs(
            [
                "👤 Patient Login / Sign Up",
                "👨‍⚕️ Doctor Login / Sign Up",
                "🚨 Emergency SOS 112 & AI Triage (No Login Needed)",
            ]
        )
        with mode_tab1:
            _render_patient_auth()
        with mode_tab2:
            _render_doctor_auth()
        with mode_tab3:
            render_emergency_center()

        render_footer()
    except Exception as exc:
        st.error(f"An unexpected error occurred safely: {exc}. Please refresh or try again.")


if __name__ == "__main__":
    main()

