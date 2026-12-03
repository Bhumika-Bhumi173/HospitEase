"""End-to-end Streamlit UI verification wired cleanly to Flask REST API test_client."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, Tuple

import pytest
from streamlit.testing.v1 import AppTest

from backend.app import create_app
from config.settings import BASE_DIR
from database.connection import use_isolated_test_db
from database.init_db import init_database
from frontend.services.api_client import set_custom_dispatcher


def _build_wsgi_dispatcher(flask_app):
    def dispatch(
        method: str,
        path: str,
        headers: Dict[str, str] | None = None,
        json_data: Dict[str, Any] | None = None,
        params: Dict[str, Any] | None = None,
        files: Any = None,
        form_data: Dict[str, Any] | None = None,
    ) -> Tuple[int, Dict[str, Any], bytes, str]:
        with flask_app.test_client() as client:
            kwargs: Dict[str, Any] = {"headers": headers or {}, "query_string": params or {}}
            if files is not None:
                import io

                form = dict(form_data or {})
                fname, fbytes = files["file"]
                form["file"] = (io.BytesIO(fbytes), fname)
                kwargs["data"] = form
                kwargs["content_type"] = "multipart/form-data"
            elif json_data is not None:
                kwargs["json"] = json_data
            resp = client.open(path, method=method.upper(), **kwargs)
            raw = resp.get_data()
            ctype = resp.headers.get("Content-Type", "application/json")
            if "application/json" in ctype:
                try:
                    return resp.status_code, json.loads(raw.decode("utf-8")), raw, ctype
                except Exception:
                    return resp.status_code, {"ok": False, "error": "Invalid JSON"}, raw, ctype
            return resp.status_code, {"ok": resp.status_code == 200}, raw, ctype

    return dispatch


def _assert_clean(at: AppTest, label: str) -> None:
    if at.exception:
        raise AssertionError(f"[{label}] Unhandled exception: {[e.value for e in at.exception]}")
    unexpected_errors = [e.value for e in at.error if "life-threatening symptoms" not in str(e.value)]
    if unexpected_errors:
        raise AssertionError(f"[{label}] Unexpected st.error: {unexpected_errors}")
    for md in at.markdown:
        for ln in str(md.value or "").splitlines():
            if ln.startswith("    <") or ln.startswith("\t<"):
                raise AssertionError(f"[{label}] Indented HTML line will render as plain code text: {ln[:80]}")


def test_streamlit_all_portals_and_pages(monkeypatch: pytest.MonkeyPatch, tmp_path: Path):
    """Walk through all Public, Patient, Hospital, and Admin Streamlit pages end-to-end."""
    upload_dir = tmp_path / "private_uploads"
    upload_dir.mkdir(parents=True, exist_ok=True)
    monkeypatch.setenv("HOSPITEASE_UPLOAD_DIR", str(upload_dir))
    monkeypatch.setenv("FLASK_SECRET_KEY", "test-streamlit-secret-key")

    use_isolated_test_db(tmp_path / "ui_test.db")
    ok, msg = init_database(seed_demo=True)
    assert ok, msg

    flask_app = create_app()
    flask_app.config["TESTING"] = True
    set_custom_dispatcher(_build_wsgi_dispatcher(flask_app))

    try:
        # Verify root app.py (Streamlit Community Cloud Main file path) boots cleanly
        at_root = AppTest.from_file(str(BASE_DIR / "app.py"), default_timeout=25)
        at_root.run()
        _assert_clean(at_root, "Root app.py Landing Page")

        at = AppTest.from_file(str(BASE_DIR / "frontend" / "app.py"), default_timeout=25)
        at.run()
        _assert_clean(at, "Landing Page")

        # Walk all public pages
        pub_radio = [r for r in at.sidebar.radio if r.key == "public_nav_radio"][0]
        for page_name in list(pub_radio.options):
            [r for r in at.sidebar.radio if r.key == "public_nav_radio"][0].set_value(page_name).run()
            _assert_clean(at, f"Public: {page_name}")

        # Sign in as Patient via Patient Login form
        [r for r in at.sidebar.radio if r.key == "public_nav_radio"][0].set_value("Patient Login").run()
        [ti for ti in at.text_input if ti.label == "Email Address"][0].set_value("patient@hospitease.in")
        [ti for ti in at.text_input if ti.label == "Password"][0].set_value("patient123")
        [b for b in at.button if "Login to Patient Portal" in (b.label or "")][0].click().run()
        _assert_clean(at, "Patient Login Success")

        pat_radio = [r for r in at.sidebar.radio if r.key == "auth_nav_radio"][0]
        for page_name in list(pat_radio.options):
            [r for r in at.sidebar.radio if r.key == "auth_nav_radio"][0].set_value(page_name).run()
            _assert_clean(at, f"Patient Page: {page_name}")

        # Language switch test (English -> Kannada -> English)
        [sb for sb in at.sidebar.selectbox if sb.key == "sidebar_lang_select"][0].set_value("kn").run()
        _assert_clean(at, "Language switch to Kannada")
        [sb for sb in at.sidebar.selectbox if sb.key == "sidebar_lang_select"][0].set_value("en").run()
        _assert_clean(at, "Language switch back to English")

        # Logout
        [b for b in at.sidebar.button if "🚪" in (b.label or "")][0].click().run()
        _assert_clean(at, "Patient Logout")

        # Sign in as Hospital Staff
        [r for r in at.sidebar.radio if r.key == "public_nav_radio"][0].set_value("Hospital & Admin Login").run()
        [b for b in at.button if "Demo Hospital Sign In" in (b.label or "")][0].click().run()
        _assert_clean(at, "Hospital Login Success")

        hosp_radio = [r for r in at.sidebar.radio if r.key == "auth_nav_radio"][0]
        for page_name in list(hosp_radio.options):
            [r for r in at.sidebar.radio if r.key == "auth_nav_radio"][0].set_value(page_name).run()
            _assert_clean(at, f"Hospital Page: {page_name}")

        # Logout and Sign in as Platform Admin
        [b for b in at.sidebar.button if "🚪" in (b.label or "")][0].click().run()
        [r for r in at.sidebar.radio if r.key == "public_nav_radio"][0].set_value("Hospital & Admin Login").run()
        [b for b in at.button if "Demo Admin Sign In" in (b.label or "")][0].click().run()
        _assert_clean(at, "Admin Login Success")

        adm_radio = [r for r in at.sidebar.radio if r.key == "auth_nav_radio"][0]
        for page_name in list(adm_radio.options):
            [r for r in at.sidebar.radio if r.key == "auth_nav_radio"][0].set_value(page_name).run()
            _assert_clean(at, f"Admin Page: {page_name}")
    finally:
        set_custom_dispatcher(None)
        use_isolated_test_db(None)
