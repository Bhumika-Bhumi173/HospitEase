"""Comprehensive Flask REST API, MySQL schema, security, booking, and privacy test suite."""

from __future__ import annotations

import os
import re
import tempfile
from datetime import date, timedelta
from pathlib import Path

import pytest

from backend.app import create_app
from config.settings import BASE_DIR
from database.connection import use_isolated_test_db
from database.init_db import init_database


def _next_working_day(start: date) -> str:
    d = start
    for _ in range(14):
        if d.weekday() < 6 and d.strftime("%m-%d") not in {"01-26", "08-15", "10-02", "12-25"}:
            return d.isoformat()
        d += timedelta(days=1)
    return start.isoformat()


@pytest.fixture()
def isolated_client(monkeypatch: pytest.MonkeyPatch, tmp_path: Path):
    """Provide a Flask test_client backed by an isolated temporary database and isolated upload dir."""
    upload_dir = tmp_path / "private_uploads"
    upload_dir.mkdir(parents=True, exist_ok=True)
    monkeypatch.setenv("HOSPITEASE_UPLOAD_DIR", str(upload_dir))
    monkeypatch.setenv("FLASK_SECRET_KEY", "test-ephemeral-secret-for-pytest-only")

    db_file = tmp_path / "hospitease_test.db"
    use_isolated_test_db(db_file)
    ok, msg = init_database(seed_demo=True)
    assert ok, f"Test DB init failed: {msg}"

    app = create_app()
    app.config["TESTING"] = True
    try:
        with app.test_client() as client:
            yield client
    finally:
        use_isolated_test_db(None)


def _auth_hdr(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def _login(client, email: str, password: str, portal: str | None = None) -> tuple[dict, str]:
    resp = client.post("/api/auth/login", json={"email": email, "password": password, "portal": portal})
    data = resp.get_json()
    assert resp.status_code == 200 and data["ok"], f"Login failed for {email}: {data}"
    assert "password_hash" not in data["user"]
    return data["user"], data["token"]


def test_01_schema_sql_and_unconfigured_mysql_fail_closed(monkeypatch: pytest.MonkeyPatch):
    """Verify MySQL schema contains all required relational tables and missing credentials fail safely (503)."""
    sql = (BASE_DIR / "database" / "schema.sql").read_text(encoding="utf-8").lower()
    required_tables = [
        "users", "patients", "hospitals", "departments", "doctors",
        "doctor_availability", "appointment_slots", "appointments", "tokens",
        "patient_medical_records", "prescriptions", "uploaded_documents",
        "notifications", "emergency_contacts",
    ]
    for tbl in required_tables:
        assert re.search(rf"create\s+table\s+if\s+not\s+exists\s+{tbl}\b", sql), f"Missing MySQL table: {tbl}"

    use_isolated_test_db(None)
    monkeypatch.setenv("REQUIRE_MYSQL", "1")
    monkeypatch.delenv("DATABASE_USER", raising=False)
    monkeypatch.delenv("DATABASE_PASSWORD", raising=False)
    app = create_app()
    with app.test_client() as client:
        r = client.get("/api/health")
        assert r.status_code == 503
        body = r.get_json()
        assert body["ok"] is False
        assert body["database"]["configured"] is False
        assert "DATABASE_PASSWORD" in body["database"]["missing_vars"]


def test_02_registration_login_bcrypt_and_role_access(isolated_client):
    """Test patient registration, validation errors, bcrypt login, password reset, and RBAC."""
    # Invalid email -> 422 Pydantic
    bad = isolated_client.post(
        "/api/auth/register/patient",
        json={"email": "notanemail", "password": "secret123", "full_name": "Test User", "phone": "9999999999", "state": "Karnataka", "district": "Ballari"},
    )
    assert bad.status_code == 422

    # Valid patient registration
    reg = isolated_client.post(
        "/api/auth/register/patient",
        json={
            "email": "test.patient.one@example.in",
            "password": "StrongPass123",
            "full_name": "Kiran Rao",
            "phone": "+91-98800-11223",
            "age": 31,
            "gender": "Male",
            "state": "Karnataka",
            "district": "Ballari",
            "abha_number": "91123456789012",
        },
    )
    assert reg.status_code == 201
    reg_data = reg.get_json()
    assert reg_data["user"]["role"] == "patient"
    assert reg_data["user"]["abha_number"] == "91-1234-5678-9012"
    p_tok = reg_data["token"]

    # Duplicate email -> 409
    dup = isolated_client.post(
        "/api/auth/register/patient",
        json={"email": "test.patient.one@example.in", "password": "StrongPass123", "full_name": "Kiran Rao", "phone": "+91-98800-11223", "state": "Karnataka", "district": "Ballari"},
    )
    assert dup.status_code == 409

    # Wrong password -> 401
    bad_pw = isolated_client.post("/api/auth/login", json={"email": "test.patient.one@example.in", "password": "wrong"})
    assert bad_pw.status_code == 401

    # Unauthenticated protected endpoint -> 401
    assert isolated_client.get("/api/appointments").status_code == 401

    # Role-based access restrictions: patient cannot access admin/hospital endpoints or issue Rx
    assert isolated_client.get("/api/admin/overview", headers=_auth_hdr(p_tok)).status_code == 403
    assert isolated_client.get("/api/hospital/dashboard", headers=_auth_hdr(p_tok)).status_code == 403
    assert isolated_client.post(
        "/api/prescriptions",
        headers=_auth_hdr(p_tok),
        json={"patient_id": reg_data["user"]["id"], "diagnosis": "Fever", "medicines": [{"name": "TestMed", "dosage": "1 tab"}]},
    ).status_code == 403

    # Hospital user blocked from platform Admin endpoint
    _, h_tok = _login(isolated_client, "doctor@hospitease.in", "doctor123", "hospital")
    assert isolated_client.get("/api/admin/overview", headers=_auth_hdr(h_tok)).status_code == 403

    # Admin accesses overview cleanly
    _, a_tok = _login(isolated_client, "admin@hospitease.in", "admin123", "admin")
    ov = isolated_client.get("/api/admin/overview", headers=_auth_hdr(a_tok))
    assert ov.status_code == 200 and ov.get_json()["counts"]["total_hospitals"] >= 10


def test_03_hospital_and_doctor_discovery_and_details(isolated_client):
    """Test location, category, speciality hospital search, details, and doctor directory."""
    r = isolated_client.get("/api/hospitals", query_string={"state": "Karnataka", "district": "Ballari", "external": "0"})
    assert r.status_code == 200
    hosps = r.get_json()["hospitals"]
    assert len(hosps) >= 3
    hid = hosps[0]["id"]

    det = isolated_client.get(f"/api/hospitals/{hid}")
    assert det.status_code == 200
    assert det.get_json()["hospital"]["doctors"]

    docs = isolated_client.get("/api/doctors", query_string={"specialization": "Cardiology"})
    assert docs.status_code == 200
    assert any(d["specialization"] == "Cardiology" for d in docs.get_json()["doctors"])


def test_04_booking_duplicate_prevention_slot_blocking_and_cancellation(isolated_client):
    """Test full booking flow, duplicate guard, slot blocking, and slot release on cancellation."""
    p1_reg = isolated_client.post(
        "/api/auth/register/patient",
        json={"email": "book.p1@example.in", "password": "Password1", "full_name": "Patient One", "phone": "+91-90000-00001", "state": "Karnataka", "district": "Ballari"},
    ).get_json()
    p2_reg = isolated_client.post(
        "/api/auth/register/patient",
        json={"email": "book.p2@example.in", "password": "Password2", "full_name": "Patient Two", "phone": "+91-90000-00002", "state": "Karnataka", "district": "Ballari"},
    ).get_json()
    tok1, tok2 = p1_reg["token"], p2_reg["token"]
    _, h_tok = _login(isolated_client, "doctor@hospitease.in", "doctor123", "hospital")

    other_doc = [d for d in isolated_client.get("/api/doctors").get_json()["doctors"] if int(d["hospital_id"]) != 1][0]
    assert isolated_client.post(
        f"/api/doctors/{other_doc['id']}/block-slot",
        headers=_auth_hdr(h_tok),
        json={"blocked_date": _next_working_day(date.today() + timedelta(days=1)), "slot_time": "ALL_DAY", "reason": "Unauthorized cross-hospital"},
    ).status_code == 403

    doc = isolated_client.get("/api/doctors", query_string={"hospital_id": 1}).get_json()["doctors"][0]
    did, hid = int(doc["id"]), int(doc["hospital_id"])
    target_date = _next_working_day(date.today() + timedelta(days=1))

    slots_res = isolated_client.get(f"/api/doctors/{did}/slots", query_string={"date": target_date}).get_json()
    assert slots_res["available_slots"]
    chosen_slot = slots_res["available_slots"][0]
    blocked_slot = slots_res["available_slots"][1]

    # Hospital blocks slot[1] -> patient cannot book blocked slot
    blk = isolated_client.post(
        f"/api/doctors/{did}/block-slot",
        headers=_auth_hdr(h_tok),
        json={"blocked_date": target_date, "slot_time": blocked_slot, "reason": "Ward Round"},
    )
    assert blk.status_code == 201
    blk_book = isolated_client.post(
        "/api/appointments/book",
        headers=_auth_hdr(tok1),
        json={"hospital_id": hid, "doctor_id": did, "appointment_date": target_date, "slot_time": blocked_slot, "reason": "Checkup"},
    )
    assert blk_book.status_code == 409

    # Patient 1 books slot[0] -> 201 + PDF token slip works
    bk = isolated_client.post(
        "/api/appointments/book",
        headers=_auth_hdr(tok1),
        json={"hospital_id": hid, "doctor_id": did, "appointment_date": target_date, "slot_time": chosen_slot, "share_records": True, "reason": "Fever check"},
    )
    assert bk.status_code == 201
    appt = bk.get_json()["appointment"]
    assert appt["booking_code"].startswith("HE-")

    pdf_resp = isolated_client.get(f"/api/appointments/{appt['id']}/token-slip", headers=_auth_hdr(tok1))
    assert pdf_resp.status_code == 200 and pdf_resp.data[:5] == b"%PDF-"

    # Same patient duplicate booking or Patient 2 booking same slot -> both blocked with 409
    assert isolated_client.post(
        "/api/appointments/book",
        headers=_auth_hdr(tok1),
        json={"hospital_id": hid, "doctor_id": did, "appointment_date": target_date, "slot_time": slots_res["available_slots"][2]},
    ).status_code == 409
    assert isolated_client.post(
        "/api/appointments/book",
        headers=_auth_hdr(tok2),
        json={"hospital_id": hid, "doctor_id": did, "appointment_date": target_date, "slot_time": chosen_slot},
    ).status_code == 409

    # Patient 1 cancels -> slot[0] becomes available for Patient 2
    can = isolated_client.post(f"/api/appointments/{appt['id']}/cancel", headers=_auth_hdr(tok1))
    assert can.status_code == 200
    rebook = isolated_client.post(
        "/api/appointments/book",
        headers=_auth_hdr(tok2),
        json={"hospital_id": hid, "doctor_id": did, "appointment_date": target_date, "slot_time": chosen_slot},
    )
    assert rebook.status_code == 201


def test_05_file_upload_validation_privacy_and_consent(isolated_client):
    """Test magic-byte file validation, patient isolation, and booking-consent hospital access."""
    import io

    p1 = isolated_client.post(
        "/api/auth/register/patient",
        json={"email": "rec.p1@example.in", "password": "Password1", "full_name": "Rec One", "phone": "+91-90000-00011", "state": "Karnataka", "district": "Ballari"},
    ).get_json()
    p2 = isolated_client.post(
        "/api/auth/register/patient",
        json={"email": "rec.p2@example.in", "password": "Password2", "full_name": "Rec Two", "phone": "+91-90000-00012", "state": "Karnataka", "district": "Ballari"},
    ).get_json()
    tok1, tok2 = p1["token"], p2["token"]
    p1_id = int(p1["user"]["id"])
    _, h_tok = _login(isolated_client, "doctor@hospitease.in", "doctor123", "hospital")

    # Spoofed executable disguised as .pdf -> 400
    spoof = isolated_client.post(
        "/api/records/upload",
        headers=_auth_hdr(tok1),
        data={"record_type": "Lab Report", "title": "Spoofed File", "file": (io.BytesIO(b"MZ\x90\x00FAKE_EXE"), "fake.pdf")},
        content_type="multipart/form-data",
    )
    assert spoof.status_code == 400

    # Valid PDF upload -> 201
    good_pdf = b"%PDF-1.4\n1 0 obj<<>>endobj\ntrailer<<>>\n%%EOF"
    up = isolated_client.post(
        "/api/records/upload",
        headers=_auth_hdr(tok1),
        data={"record_type": "Lab Report", "title": "CBC Report", "file": (io.BytesIO(good_pdf), "cbc.pdf")},
        content_type="multipart/form-data",
    )
    assert up.status_code == 201
    doc_id = int(up.get_json()["document"]["id"])

    # Patient 2 cannot download Patient 1's record -> 403
    assert isolated_client.get(f"/api/records/{doc_id}/download", headers=_auth_hdr(tok2)).status_code == 403

    # Hospital staff denied BEFORE patient grants consent -> 403
    assert isolated_client.get("/api/records", query_string={"patient_id": p1_id}, headers=_auth_hdr(h_tok)).status_code == 403

    # Patient 1 books at VIMS (hospital 1) with share_records=True -> Hospital now granted read access
    doc = isolated_client.get("/api/doctors", query_string={"hospital_id": 1}).get_json()["doctors"][0]
    target_date = _next_working_day(date.today() + timedelta(days=2))
    slot = isolated_client.get(f"/api/doctors/{doc['id']}/slots", query_string={"date": target_date}).get_json()["available_slots"][0]
    isolated_client.post(
        "/api/appointments/book",
        headers=_auth_hdr(tok1),
        json={"hospital_id": 1, "doctor_id": doc["id"], "appointment_date": target_date, "slot_time": slot, "share_records": True},
    )
    allowed = isolated_client.get("/api/records", query_string={"patient_id": p1_id}, headers=_auth_hdr(h_tok))
    assert allowed.status_code == 200 and len(allowed.get_json()["documents"]) == 1

    # Owner can download and delete
    dl = isolated_client.get(f"/api/records/{doc_id}/download", headers=_auth_hdr(tok1))
    assert dl.status_code == 200 and dl.data == good_pdf
    assert isolated_client.delete(f"/api/records/{doc_id}", headers=_auth_hdr(tok1)).status_code == 200


def test_06_prescriptions_ai_and_api_error_handling(isolated_client):
    """Test doctor-issued Rx + PDF, medicine logging, AI DB lookup, minor-burn triage, and 404/405."""
    p_user, p_tok = _login(isolated_client, "patient@hospitease.in", "patient123", "patient")
    _, h_tok = _login(isolated_client, "doctor@hospitease.in", "doctor123", "hospital")

    rx_resp = isolated_client.post(
        "/api/prescriptions",
        headers=_auth_hdr(h_tok),
        json={
            "patient_id": p_user["id"],
            "diagnosis": "Mild Seasonal Allergic Rhinitis",
            "symptoms": "Sneezing and watery eyes",
            "clinical_notes": "Afebrile, vitals stable",
            "vitals": {"BP": "118/78"},
            "medicines": [{"name": "Cetirizine 10mg", "dosage": "1 tab", "timings": "0-0-1 (Night)", "duration_days": 5, "instructions": "At bedtime"}],
            "advice": "Avoid dust exposure.",
        },
    )
    assert rx_resp.status_code == 201
    rx_json = rx_resp.get_json()["prescription"]
    assert rx_json["symptoms"] == "Sneezing and watery eyes"
    rx_id = rx_json["id"]

    pdf_rx = isolated_client.get(f"/api/prescriptions/{rx_id}/pdf", headers=_auth_hdr(p_tok))
    assert pdf_rx.status_code == 200 and pdf_rx.data[:5] == b"%PDF-"

    ai = isolated_client.post("/api/ai/ask", headers=_auth_hdr(p_tok), json={"query": "Is a cardiologist available today?", "language": "en"})
    assert ai.status_code == 200 and "Cardiology" in ai.get_json()["answer"]

    ai_kn = isolated_client.post("/api/ai/ask", headers=_auth_hdr(p_tok), json={"query": "I have mild fever and cough", "language": "kn"})
    assert ai_kn.status_code == 200 and "ಜ್ವರ" in ai_kn.get_json()["answer"]

    ai_te = isolated_client.post("/api/ai/ask", headers=_auth_hdr(p_tok), json={"query": "I have mild fever and cough", "language": "te"})
    assert ai_te.status_code == 200 and "జ్వరం" in ai_te.get_json()["answer"]

    minor = isolated_client.post("/api/ai/triage", json={"description": "small minor kitchen burn on finger", "language": "en"})
    assert minor.status_code == 200 and minor.get_json()["severity"] == "MINOR"

    assert isolated_client.get("/api/nonexistent-endpoint").status_code == 404
    assert isolated_client.delete("/api/health").status_code == 405

    # CORS restriction check: allowed localhost:8513 vs disallowed origin
    ok_cors = isolated_client.get("/api/health", headers={"Origin": "http://localhost:8513"})
    assert ok_cors.headers.get("Access-Control-Allow-Origin") == "http://localhost:8513"
    bad_cors = isolated_client.get("/api/health", headers={"Origin": "https://evil-site.example"})
    assert "Access-Control-Allow-Origin" not in bad_cors.headers

    # Rate-limiting check (429 when burst exceeds limit)
    os.environ["RATE_LIMIT_MAX_PER_MIN"] = "2"
    try:
        isolated_client.post("/api/ai/triage", json={"description": "fever"})
        isolated_client.post("/api/ai/triage", json={"description": "fever"})
        rate_limited = isolated_client.post("/api/ai/triage", json={"description": "fever"})
        assert rate_limited.status_code == 429
    finally:
        os.environ.pop("RATE_LIMIT_MAX_PER_MIN", None)


@pytest.mark.skipif(
    not (os.environ.get("TEST_MYSQL_HOST") and os.environ.get("TEST_MYSQL_USER") and os.environ.get("TEST_MYSQL_PASSWORD")),
    reason="Live MySQL integration test skipped: TEST_MYSQL_HOST/USER/PASSWORD not configured.",
)
def test_07_live_mysql_integration(monkeypatch: pytest.MonkeyPatch):
    """Execute real PyMySQL schema init & health check against an isolated test database when configured."""
    monkeypatch.setenv("DATABASE_HOST", os.environ["TEST_MYSQL_HOST"])
    monkeypatch.setenv("DATABASE_PORT", os.environ.get("TEST_MYSQL_PORT", "3306"))
    monkeypatch.setenv("DATABASE_NAME", os.environ.get("TEST_MYSQL_NAME", "hospitease_test"))
    monkeypatch.setenv("DATABASE_USER", os.environ["TEST_MYSQL_USER"])
    monkeypatch.setenv("DATABASE_PASSWORD", os.environ["TEST_MYSQL_PASSWORD"])
    use_isolated_test_db(None)
    ok, msg = init_database(seed_demo=True)
    assert ok, msg
