"""Public & authentication pages: Home / Landing Page, Patient Registration, Patient Login, Staff/Admin Login, AI & SOS."""

from __future__ import annotations

import base64
from typing import Any, Dict

import streamlit as st

from config.settings import APP_MOTTO, APP_NAME, APP_TAGLINE, SUPPORTED_LANGUAGES
from data.india_locations import get_districts, get_states
from data.medical_knowledge import t
from frontend.components.widgets import (
    clean_html,
    get_logo_svg,
    render_browser_speech_dictation,
    render_gps_locator,
    render_voice_tts_controls,
)
from frontend.services.api_client import api


def _complete_login(data: Dict[str, Any], default_page: str) -> None:
    user = data.get("user") or {}
    token = data.get("token") or ""
    st.session_state["auth_user"] = user
    st.session_state["auth_token"] = token
    st.session_state["ui_lang"] = user.get("preferred_language", "en")
    st.session_state["pending_nav"] = default_page
    st.rerun()


def render_home_landing_page(lang: str = "en") -> None:
    if not st.session_state.get("splash_boot_seen"):
        st.progress(100, text="HospitEase Smart Healthcare Platform Ready")
        st.session_state["splash_boot_seen"] = True
    col_l, col_r = st.columns([1.45, 1])
    with col_l:
        st.markdown(
            clean_html(
                f"""
                <div class="he-card" style="background:linear-gradient(135deg,#f0f9ff 0%,#ffffff 100%);border:1.5px solid #bae6fd;">
                  <div style="display:flex;align-items:center;gap:14px;margin-bottom:10px;">
                    {get_logo_svg(60)}
                    <div>
                      <h2 style="margin:0;color:#064e6e;">{APP_NAME}</h2>
                      <div style="color:#0f766e;font-weight:700;">{t(lang, 'tagline')} &bull; {APP_MOTTO}</div>
                    </div>
                  </div>
                  <p style="color:#334155;font-size:15px;line-height:1.6;">
                    Unified Indian hospital discovery, verified doctor directory, concurrency-safe OPD appointment booking,
                    digital token tracking, and private ABHA-linked patient health records.
                  </p>
                </div>
                """
            ),
            unsafe_allow_html=True,
        )
        c1, c2, c3 = st.columns(3)
        with c1:
            if st.button("🔑 Patient Login", type="primary", width="stretch"):
                st.session_state["pending_public_nav"] = "Patient Login"
                st.rerun()
        with c2:
            if st.button("📝 Patient Registration", width="stretch"):
                st.session_state["pending_public_nav"] = "Patient Registration"
                st.rerun()
        with c3:
            if st.button("🏥 Hospital / Admin Login", width="stretch"):
                st.session_state["pending_public_nav"] = "Hospital & Admin Login"
                st.rerun()

    with col_r:
        st.markdown("#### Quick Capabilities")
        st.info(
            "- **Hospital Discovery:** State, district & GPS location filtering.\n"
            "- **Real-Time Slots:** Transactional MySQL booking prevents double-booking.\n"
            "- **Private Health Vault:** Consent-enforced reports & prescriptions.\n"
            "- **Emergency Help:** Instant 112 / 108 triage without login."
        )
        b1, b2 = st.columns(2)
        with b1:
            if st.button("🎙️ AI Assistant", width="stretch"):
                st.session_state["pending_public_nav"] = "AI Health Assistant"
                st.rerun()
        with b2:
            if st.button("🚨 Emergency 112 SOS", width="stretch"):
                st.session_state["pending_public_nav"] = "Emergency 112 SOS"
                st.rerun()


def render_patient_registration_page(lang: str = "en") -> None:
    st.subheader("📝 Patient Registration")
    st.caption("Create your secure patient account to discover hospitals, book OPD tokens, and store medical records privately.")

    states = get_states()
    sel_state = st.selectbox("State / UT *", states, index=states.index("Karnataka") if "Karnataka" in states else 0, key="reg_p_state")
    districts = get_districts(sel_state)
    sel_dist = st.selectbox("District *", districts, index=districts.index("Ballari") if "Ballari" in districts else 0, key="reg_p_dist")

    with st.form("patient_registration_form"):
        c1, c2 = st.columns(2)
        with c1:
            full_name = st.text_input("Full Name *")
            email = st.text_input("Email Address *", placeholder="name@example.com")
            password = st.text_input("Password (min 6 characters) *", type="password")
            phone = st.text_input("Mobile Number *", placeholder="+91-98XXXXXXXX")
        with c2:
            city = st.text_input("City / Town / Area", value=sel_dist)
            age = st.number_input("Age", min_value=0, max_value=120, value=28)
            gender = st.selectbox("Gender", ["Female", "Male", "Other", "Prefer not to say"])
            pref_lang = st.selectbox(
                "Preferred Language",
                list(SUPPORTED_LANGUAGES.keys()),
                format_func=lambda k: SUPPORTED_LANGUAGES[k],
            )
        abha_number = st.text_input("14-Digit ABHA Number (Optional)", placeholder="91-1234-5678-9012")
        submit = st.form_submit_button("Create Patient Account", type="primary")
        if submit:
            if not full_name.strip() or not email.strip() or len(password) < 6 or not phone.strip():
                st.error("Please fill all required fields cleanly (password at least 6 characters).")
                return
            with st.spinner("Creating your HospitEase account securely..."):
                ok, data = api.post(
                    "/api/auth/register/patient",
                    {
                        "full_name": full_name,
                        "email": email,
                        "password": password,
                        "phone": phone,
                        "age": int(age),
                        "gender": gender,
                        "state": sel_state,
                        "district": sel_dist,
                        "city": city,
                        "preferred_language": pref_lang,
                        "abha_number": abha_number,
                    },
                )
            if ok:
                st.success(data.get("message", "Account created!"))
                _complete_login(data, "Hospital Discovery")
            else:
                st.error(data.get("error", "Registration failed."))


def render_patient_login_page(lang: str = "en") -> None:
    st.subheader("🔑 Patient Login")
    tab_login, tab_reset = st.tabs(["Sign In", "Forgot Password"])

    with tab_login:
        with st.form("patient_login_form"):
            email = st.text_input("Email Address", placeholder="patient@hospitease.in")
            password = st.text_input("Password", type="password")
            submitted = st.form_submit_button("Login to Patient Portal", type="primary")
            if submitted:
                if not email.strip() or not password:
                    st.error("Please enter both email and password.")
                else:
                    with st.spinner("Authenticating..."):
                        ok, data = api.post(
                            "/api/auth/login",
                            {"email": email, "password": password, "portal": "patient"},
                        )
                    if ok:
                        _complete_login(data, "Patient Dashboard")
                    else:
                        st.error(data.get("error", "Login failed."))

        with st.expander("Demo Patient Credentials (For Evaluation)"):
            st.caption("Email: `patient@hospitease.in` | Password: `patient123`")
            if st.button("Demo Patient Sign In"):
                ok, data = api.post(
                    "/api/auth/login",
                    {"email": "patient@hospitease.in", "password": "patient123", "portal": "patient"},
                )
                if ok:
                    _complete_login(data, "Patient Dashboard")
                else:
                    st.error(data.get("error", "Demo login failed."))

    with tab_reset:
        with st.form("patient_forgot_pw"):
            r_email = st.text_input("Registered Email *")
            r_phone = st.text_input("Registered Mobile Number *")
            r_pw = st.text_input("New Password (min 6 chars) *", type="password")
            if st.form_submit_button("Reset Password", type="primary"):
                ok, data = api.post(
                    "/api/auth/reset-password",
                    {"email": r_email, "phone": r_phone, "new_password": r_pw, "role": "patient"},
                )
                st.success(data.get("message", "Password updated.")) if ok else st.error(data.get("error", "Reset failed."))


def render_staff_admin_login_page() -> None:
    st.subheader("🏥 Hospital & Administrator Portal")
    tab_login, tab_reg = st.tabs(["Hospital / Admin Login", "Register Hospital Doctor Profile"])

    with tab_login:
        with st.form("staff_admin_login_form"):
            portal_choice = st.selectbox("Account Role", ["hospital", "admin"], format_func=lambda r: "Hospital / Doctor Staff" if r == "hospital" else "Platform Administrator")
            email = st.text_input("Official Email", placeholder="doctor@hospitease.in or admin@hospitease.in")
            password = st.text_input("Password", type="password")
            if st.form_submit_button("Sign In to Portal", type="primary"):
                with st.spinner("Verifying credentials..."):
                    ok, data = api.post(
                        "/api/auth/login",
                        {"email": email, "password": password, "portal": portal_choice},
                    )
                if ok:
                    target = "Admin Dashboard" if (data.get("user") or {}).get("role") == "admin" else "Hospital Dashboard"
                    _complete_login(data, target)
                else:
                    st.error(data.get("error", "Authentication failed."))

        with st.expander("Demo Hospital & Admin Credentials (For Evaluation)"):
            st.caption("Hospital Staff: `doctor@hospitease.in` / `doctor123` | Admin: `admin@hospitease.in` / `admin123`")
            c1, c2 = st.columns(2)
            with c1:
                if st.button("Demo Hospital Sign In"):
                    ok, data = api.post("/api/auth/login", {"email": "doctor@hospitease.in", "password": "doctor123", "portal": "hospital"})
                    _complete_login(data, "Hospital Dashboard") if ok else st.error(data.get("error", "Login failed."))
            with c2:
                if st.button("Demo Admin Sign In"):
                    ok, data = api.post("/api/auth/login", {"email": "admin@hospitease.in", "password": "admin123", "portal": "admin"})
                    _complete_login(data, "Admin Dashboard") if ok else st.error(data.get("error", "Login failed."))

    with tab_reg:
        ok_h, h_data = api.get("/api/hospitals", params={"external": "0"})
        hosp_list = h_data.get("hospitals", []) if ok_h else []
        if not hosp_list:
            st.warning("Connect MySQL and initialize the database first to load hospitals for staff registration.")
            return
        hosp_map = {f"{h['name']} ({h['city']}, {h['state']})": int(h["id"]) for h in hosp_list}
        with st.form("hospital_staff_reg_form"):
            hosp_lbl = st.selectbox("Affiliated Hospital *", list(hosp_map.keys()))
            c1, c2 = st.columns(2)
            with c1:
                full_name = st.text_input("Doctor / Staff Name *")
                email = st.text_input("Official Email *")
                pw = st.text_input("Password (min 6 chars) *", type="password")
                phone = st.text_input("Phone *")
                qual = st.text_input("Qualification *", value="MBBS, MD")
            with c2:
                nmc = st.text_input("NMC / State Medical Reg No. *", placeholder="KMC-XXXXX")
                spec = st.selectbox("Department / Specialization", ["General Medicine", "Cardiology", "Pediatrics", "Orthopedics", "Gynecology & Obstetrics", "Neurology", "Pulmonology", "Dermatology"])
                exp = st.number_input("Experience (Years)", min_value=0, max_value=70, value=6)
                fee = st.number_input("Consultation Fee (INR)", min_value=0, max_value=10000, value=300)
                dur = st.selectbox("Duration (mins)", [10, 15, 20, 30], index=1)
            if st.form_submit_button("Register Hospital Staff Profile", type="primary"):
                ok, data = api.post(
                    "/api/auth/register/hospital",
                    {
                        "hospital_id": hosp_map[hosp_lbl],
                        "full_name": full_name,
                        "email": email,
                        "password": pw,
                        "phone": phone,
                        "qualification": qual,
                        "nmc_reg_no": nmc,
                        "specialization": spec,
                        "experience_years": int(exp),
                        "consultation_fee": int(fee),
                        "consultation_duration_mins": int(dur),
                    },
                )
                if ok:
                    st.success(data.get("message", "Registered!"))
                    _complete_login(data, "Hospital Dashboard")
                else:
                    st.error(data.get("error", "Registration failed."))


def render_ai_assistant_page(lang: str = "en") -> None:
    st.subheader(f"🎙️ {t(lang, 'ai_assistant')}")
    st.caption("Ask by typing or speaking in Kannada, Telugu, Hindi, English, and more. Educational guidance only — never diagnoses or writes prescriptions.")

    render_browser_speech_dictation(lang)
    qp = st.query_params
    if qp.get("voice_q"):
        st.session_state["ai_prefill_text"] = str(qp["voice_q"])

    audio_val = st.audio_input("🎤 Or Record Voice Message (All Supported Languages)", key="ai_voice_recorder")
    if audio_val is not None and len(audio_val.getvalue()) > 44:
        st.audio(audio_val.getvalue(), format="audio/wav")

    query = st.text_area(
        "Ask about symptoms, nearby hospitals, available doctors, appointments, or prescriptions",
        value=st.session_state.get("ai_prefill_text", ""),
        placeholder="e.g. Is a cardiologist available today? / Mild fever for 2 days...",
        height=100,
    )
    if st.button("Ask HospitEase AI", type="primary"):
        raw_audio = audio_val.getvalue() if (audio_val is not None and len(audio_val.getvalue()) > 44) else None
        if not query.strip() and not raw_audio:
            st.warning("Please enter a question or record a voice message first.")
        else:
            user = st.session_state.get("auth_user") or {}
            payload: Dict[str, Any] = {
                "query": query.strip(),
                "language": lang,
                "state": user.get("state"),
                "district": user.get("district"),
                "lat": st.session_state.get("gps_lat"),
                "lon": st.session_state.get("gps_lon"),
                "session_key": str(user.get("id") or "guest"),
            }
            if raw_audio:
                payload["audio_b64"] = base64.b64encode(raw_audio).decode("ascii")
                payload["audio_mime"] = "audio/wav"
            with st.spinner("Consulting HospitEase records & safety guidance..."):
                ok, data = api.post("/api/ai/ask", payload)
            if ok:
                st.session_state["last_ai_res"] = data
            else:
                st.error(data.get("error", "AI service unavailable."))

    res = st.session_state.get("last_ai_res")
    if res:
        if res.get("is_urgent"):
            st.error(res.get("answer", ""))
        else:
            st.info(res.get("answer", ""))
        st.caption(f"Suggested Department: **{res.get('recommended_department', 'General Medicine')}** | Source: `{res.get('source', '')}`")
        if res.get("voice_b64"):
            try:
                st.audio(base64.b64decode(res["voice_b64"]), format=res.get("voice_mime", "audio/mp3"))
            except Exception:
                pass
        render_voice_tts_controls(res.get("answer", ""), lang)


def _local_offline_emergency_triage(desc: str) -> Dict[str, Any]:
    """Immediate zero-dependency emergency first-aid triage even if backend/Gemini/login are unavailable."""
    q = (desc or "").lower()
    if any(k in q for k in ("chest pain", "heart attack", "left arm pain", "jaw pain", "ಎದೆ ನೋವು", "सीने में दर्द", "ఛాతీ నొప్పి")):
        return {
            "title": "CRITICAL: Possible Cardiac Emergency",
            "department": "Cardiology / Emergency Medicine",
            "steps": [
                "Call 112 or 108 ambulance IMMEDIATELY — do not drive yourself.",
                "Sit upright or semi-reclined, loosen tight clothing, and stay calm.",
                "Do not let the person walk or exert themselves.",
            ],
        }
    if any(k in q for k in ("breathing", "choking", "can't breathe", "shortness of breath", "ಉಸಿರಾಟ", "सांस", "శ్వాస")):
        return {
            "title": "CRITICAL: Breathing Difficulty",
            "department": "Pulmonology / Emergency Medicine",
            "steps": [
                "Call 112 / 108 immediately.",
                "Sit the person upright in fresh air; assist with a prescribed inhaler if available.",
            ],
        }
    if any(k in q for k in ("snake", "venom", "ಹಾವು", "सांप", "పాము")):
        return {
            "title": "CRITICAL: Snake Bite Emergency",
            "department": "Emergency Medicine (Anti-Venom Center)",
            "steps": [
                "Call 108 / 112 immediately and go to the nearest government/emergency hospital.",
                "Keep the bitten limb still and below heart level. Never cut or tie a tight tourniquet.",
            ],
        }
    return {
        "title": "Urgent Medical Attention Recommended",
        "department": "Emergency Medicine",
        "steps": [
            "Call 112 (National Emergency) or 108 (Ambulance) immediately for severe pain, heavy bleeding, seizures, or unconsciousness.",
            "Keep the person resting comfortably and keep patient ID/medicines ready.",
        ],
    }


def render_emergency_sos_page(lang: str = "en") -> None:
    st.subheader(f"🚨 {t(lang, 'emergency_sos')}")
    st.error("For life-threatening symptoms (chest pain, breathing difficulty, unconsciousness, severe bleeding), call **112** or **108** immediately. Emergency dialing does not depend on login, AI, or backend availability.")

    c1, c2 = st.columns(2)
    with c1:
        st.link_button("📞 Call 112 (National Emergency — India)", "tel:112", type="primary", width="stretch")
    with c2:
        st.link_button("🚑 Call 108 (Emergency Ambulance)", "tel:108", width="stretch")

    render_gps_locator()
    if st.session_state.get("gps_lat") is not None:
        st.info(f"📍 Shareable GPS Coordinates: `{st.session_state['gps_lat']}, {st.session_state['gps_lon']}`")

    desc = st.text_input("Describe the urgent symptom for immediate first-aid steps", placeholder="e.g. Chest pain, snake bite, difficulty breathing...")
    if st.button("Get Emergency First-Aid Steps", type="primary"):
        ok, data = api.post("/api/ai/triage", {"description": desc, "language": lang})
        triage = data if ok else _local_offline_emergency_triage(desc)
        st.warning(f"**{triage.get('title', '')}** (Department: {triage.get('department', 'Emergency Medicine')})")
        for step in triage.get("steps", []):
            st.markdown(f"- {step}")
        st.caption("Disclaimer: Calling 112/108 initiates a direct phone call on your device; HospitEase does not claim automatic ambulance dispatch confirmation.")

    st.markdown("#### Emergency Helpline Contacts & Nearby 24x7 Hospitals")
    st.markdown("- **National Emergency (Police/Fire/Medical):** `112` | **National Ambulance:** `108` | **Women Helpline:** `181`")
    ok_h, h_data = api.get("/api/hospitals", params={"emergency": "1", "external": "0"})
    if ok_h and h_data.get("hospitals"):
        for h in h_data["hospitals"][:6]:
            st.markdown(
                clean_html(
                    f"<div class='he-card'><div class='he-card-title'>{h['name']}</div>"
                    f"{h['address']} | Emergency Ph: <b>{h.get('emergency_phone', '112 / 108')}</b></div>"
                ),
                unsafe_allow_html=True,
            )
