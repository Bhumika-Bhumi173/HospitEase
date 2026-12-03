"""HospitEase Streamlit Frontend Entrypoint (communicates exclusively with Flask REST API)."""

from __future__ import annotations

import logging
import sys
import threading
import time
from pathlib import Path
from urllib.parse import urlparse

_PROJECT_ROOT = str(Path(__file__).resolve().parent.parent)
if _PROJECT_ROOT not in sys.path:
    sys.path.insert(0, _PROJECT_ROOT)

import requests
import streamlit as st

from config.settings import APP_MOTTO, APP_NAME, SUPPORTED_LANGUAGES, get_backend_url
from data.medical_knowledge import t
from frontend.components.styles import inject_global_css
from frontend.components.widgets import clean_html, get_logo_svg, render_brand_header, render_sos_banner
from frontend.pages.patient_portal import (
    render_appointment_booking_page,
    render_doctor_directory_page,
    render_hospital_details_page,
    render_hospital_discovery_page,
    render_my_appointments_page,
    render_patient_dashboard_page,
)
from frontend.pages.public_pages import (
    render_ai_assistant_page,
    render_emergency_sos_page,
    render_home_landing_page,
    render_patient_login_page,
    render_patient_registration_page,
    render_staff_admin_login_page,
)
from frontend.pages.records_rx_pages import (
    render_health_records_page,
    render_prescriptions_page,
    render_profile_settings_page,
)
from frontend.pages.staff_admin_pages import (
    render_admin_dashboard_page,
    render_hospital_dashboard_page,
    render_hospital_doctor_slot_mgmt_page,
)
from frontend.services.api_client import api, has_custom_dispatcher

logger = logging.getLogger("hospitease.frontend")

_NAV_KEYS = {
    "Home / Landing Page": "nav_home",
    "Patient Registration": "nav_register",
    "Patient Login": "nav_login",
    "Hospital & Admin Login": "nav_staff_login",
    "AI Health Assistant": "nav_ai",
    "Emergency 112 SOS": "nav_sos",
    "Patient Dashboard": "nav_pat_dash",
    "Hospital Discovery": "nav_hosp_disc",
    "Hospital Details": "nav_hosp_det",
    "Doctor Directory": "nav_doc_dir",
    "Appointment Booking": "nav_booking",
    "My Appointments": "nav_my_appts",
    "My Health Records": "nav_records",
    "Prescription Management": "nav_rx",
    "Profile and Settings": "nav_profile",
    "Hospital Dashboard": "nav_hosp_dash",
    "Hospital Doctor and Slot Management": "nav_hosp_mgmt",
    "Admin Dashboard": "nav_admin_dash",
}


@st.cache_resource
def _ensure_local_backend_running(backend_url: str) -> bool:
    """Start local Flask API cleanly if running Streamlit standalone against localhost backend."""
    if has_custom_dispatcher():
        return True
    parsed = urlparse(backend_url)
    host = parsed.hostname or "127.0.0.1"
    port = parsed.port or 5000
    if host not in ("127.0.0.1", "localhost"):
        return False
    try:
        r = requests.get(f"{backend_url.rstrip('/')}/api/health", timeout=1.0)
        if r.status_code in (200, 503):
            return True
    except Exception:
        pass

    try:
        import os
        from werkzeug.serving import make_server

        from backend.app import create_app

        flask_app = create_app()
        try:
            srv = make_server(host, port, flask_app, threaded=True)
        except OSError:
            srv = make_server(host, 0, flask_app, threaded=True)
        actual_port = srv.server_port
        os.environ["BACKEND_URL"] = f"http://{host}:{actual_port}"
        thread = threading.Thread(target=srv.serve_forever, daemon=True)
        thread.start()
        for _ in range(15):
            try:
                requests.get(f"http://{host}:{actual_port}/api/health", timeout=0.5)
                return True
            except Exception:
                time.sleep(0.15)
        return True
    except Exception as exc:
        logger.warning("Could not auto-start local Flask backend: %s", exc)
        return False


def main() -> None:
    st.set_page_config(
        page_title=f"{APP_NAME} — {t(st.session_state.get('ui_lang', 'en'), 'tagline')}",
        page_icon="🏥",
        layout="wide",
        initial_sidebar_state="expanded",
    )
    inject_global_css()

    if "ui_lang" not in st.session_state:
        st.session_state["ui_lang"] = "en"
    lang = st.session_state["ui_lang"]

    _ensure_local_backend_running(get_backend_url())

    ok_health, health_data = api.health()
    db_info = health_data.get("database", {}) if isinstance(health_data, dict) else {}

    with st.sidebar:
        st.markdown(
            clean_html(f"<div style='display:flex;align-items:center;gap:10px;'>{get_logo_svg(34)}<b>{APP_NAME}</b></div>"),
            unsafe_allow_html=True,
        )
        chosen_lang = st.selectbox(
            f"🌐 {t(lang, 'language_label')}",
            list(SUPPORTED_LANGUAGES.keys()),
            index=list(SUPPORTED_LANGUAGES.keys()).index(lang) if lang in SUPPORTED_LANGUAGES else 0,
            format_func=lambda k: SUPPORTED_LANGUAGES[k],
            key="sidebar_lang_select",
        )
        if chosen_lang != lang:
            st.session_state["ui_lang"] = chosen_lang
            lang = chosen_lang
            if st.session_state.get("auth_user"):
                api.put("/api/auth/language", {"language": chosen_lang})
                st.session_state["auth_user"]["preferred_language"] = chosen_lang

    render_brand_header(f"{t(lang, 'tagline')} • {t(lang, 'motto')}")
    render_sos_banner(lang)

    if not ok_health:
        msg = db_info.get("message") or health_data.get("error") or "Backend or database is not ready."
        st.warning(f"Configuration / Connectivity Notice: {msg}")
    elif db_info.get("engine") == "sqlite_local":
        st.caption(f"ℹ️ {db_info.get('message', '')}")

    user = st.session_state.get("auth_user")
    if not user:
        public_pages = [
            "Home / Landing Page",
            "Patient Registration",
            "Patient Login",
            "Hospital & Admin Login",
            "AI Health Assistant",
            "Emergency 112 SOS",
        ]
        if st.session_state.get("pending_public_nav") in public_pages:
            st.session_state["public_nav_radio"] = st.session_state.pop("pending_public_nav")

        with st.sidebar:
            st.markdown("### Navigation")
            choice = st.radio(
                "Go to",
                public_pages,
                key="public_nav_radio",
                format_func=lambda p: t(lang, _NAV_KEYS.get(p, "nav_home")) if p in _NAV_KEYS else p,
            )

        if choice == "Home / Landing Page":
            render_home_landing_page(lang)
        elif choice == "Patient Registration":
            render_patient_registration_page(lang)
        elif choice == "Patient Login":
            render_patient_login_page(lang)
        elif choice == "Hospital & Admin Login":
            render_staff_admin_login_page()
        elif choice == "AI Health Assistant":
            render_ai_assistant_page(lang)
        elif choice == "Emergency 112 SOS":
            render_emergency_sos_page(lang)
        return

    role = (user.get("role") or "patient").lower()
    if role == "patient":
        pages = [
            "Patient Dashboard",
            "Hospital Discovery",
            "Hospital Details",
            "Doctor Directory",
            "Appointment Booking",
            "My Appointments",
            "My Health Records",
            "Prescription Management",
            "AI Health Assistant",
            "Emergency 112 SOS",
            "Profile and Settings",
        ]
    elif role in ("hospital", "doctor"):
        pages = [
            "Hospital Dashboard",
            "Hospital Doctor and Slot Management",
            "Profile and Settings",
        ]
    else:
        pages = [
            "Admin Dashboard",
            "Hospital Dashboard",
            "Hospital Doctor and Slot Management",
            "Profile and Settings",
        ]

    if st.session_state.get("pending_nav") in pages:
        st.session_state["auth_nav_radio"] = st.session_state.pop("pending_nav")

    with st.sidebar:
        st.success(f"{t(lang, 'welcome_back')}, **{user.get('full_name', '')}** (`{role.title()}`)")
        selected_page = st.radio(
            "Workspace",
            pages,
            key="auth_nav_radio",
            format_func=lambda p: t(lang, _NAV_KEYS.get(p, "nav_home")) if p in _NAV_KEYS else p,
        )
        if st.button(f"🚪 {t(lang, 'logout')}", width="stretch"):
            api.post("/api/auth/logout", {})
            for k in ("auth_user", "auth_token", "last_ai_res", "auth_nav_radio", "pending_nav"):
                st.session_state.pop(k, None)
            st.rerun()

    if selected_page == "Patient Dashboard":
        render_patient_dashboard_page(user)
    elif selected_page == "Hospital Discovery":
        render_hospital_discovery_page(user)
    elif selected_page == "Hospital Details":
        render_hospital_details_page()
    elif selected_page == "Doctor Directory":
        render_doctor_directory_page()
    elif selected_page == "Appointment Booking":
        render_appointment_booking_page(user)
    elif selected_page == "My Appointments":
        render_my_appointments_page(user)
    elif selected_page == "My Health Records":
        render_health_records_page(user)
    elif selected_page == "Prescription Management":
        render_prescriptions_page(user)
    elif selected_page == "AI Health Assistant":
        render_ai_assistant_page(lang)
    elif selected_page == "Emergency 112 SOS":
        render_emergency_sos_page(lang)
    elif selected_page == "Hospital Dashboard":
        render_hospital_dashboard_page(user)
    elif selected_page == "Hospital Doctor and Slot Management":
        render_hospital_doctor_slot_mgmt_page(user)
    elif selected_page == "Admin Dashboard":
        render_admin_dashboard_page(user)
    elif selected_page == "Profile and Settings":
        render_profile_settings_page(user)


if __name__ == "__main__":
    main()
