"""Hospital operations, platform administration, notifications, and AI endpoints."""

from __future__ import annotations

from flask import Blueprint, g, jsonify, request
from pydantic import ValidationError

from backend.models.schemas import (
    AddDoctorSchema,
    AiAskSchema,
    CreateHospitalSchema,
    HospitalBedsSchema,
)
from backend.services.admin_service import (
    add_doctor_to_hospital,
    create_hospital_admin,
    get_admin_platform_overview,
    get_hospital_dashboard_data,
    get_user_notifications_list,
    mark_all_notifications_read,
    update_hospital_beds,
)
from backend.services.ai_service import ask_ai_assistant, get_ai_history, triage_emergency
from backend.utils.security import extract_bearer_token, get_session_user, require_auth

admin_bp = Blueprint("admin_ops", __name__, url_prefix="/api")


@admin_bp.get("/hospital/dashboard")
@require_auth(roles=["hospital", "admin"])
def hospital_dashboard():
    qdate = request.args.get("date")
    data = get_hospital_dashboard_data(g.current_user, qdate)
    return jsonify({"ok": True, **data}), 200


@admin_bp.post("/hospital/doctors")
@require_auth(roles=["hospital", "admin"])
def add_doctor():
    try:
        payload = AddDoctorSchema.model_validate(request.get_json(force=True, silent=True) or {})
    except ValidationError as exc:
        return jsonify({"ok": False, "error": exc.errors()[0].get("msg", "Invalid doctor payload")}), 422
    ok, doc, msg, status = add_doctor_to_hospital(payload, g.current_user)
    return jsonify({"ok": ok, "doctor": doc, "message": msg, **({} if ok else {"error": msg})}), status


@admin_bp.put("/hospital/beds")
@require_auth(roles=["hospital", "admin"])
def update_beds():
    try:
        payload = HospitalBedsSchema.model_validate(request.get_json(force=True, silent=True) or {})
    except ValidationError as exc:
        return jsonify({"ok": False, "error": exc.errors()[0].get("msg", "Invalid bed counts")}), 422
    ok, msg, status = update_hospital_beds(payload, g.current_user)
    return jsonify({"ok": ok, "message": msg, **({} if ok else {"error": msg})}), status


@admin_bp.get("/admin/overview")
@require_auth(roles=["admin"])
def admin_overview():
    data = get_admin_platform_overview()
    return jsonify({"ok": True, **data}), 200


@admin_bp.post("/admin/hospitals")
@require_auth(roles=["admin"])
def admin_create_hospital():
    try:
        payload = CreateHospitalSchema.model_validate(request.get_json(force=True, silent=True) or {})
    except ValidationError as exc:
        return jsonify({"ok": False, "error": exc.errors()[0].get("msg", "Invalid hospital payload")}), 422
    ok, hosp, msg, status = create_hospital_admin(payload)
    return jsonify({"ok": ok, "hospital": hosp, "message": msg, **({} if ok else {"error": msg})}), status


@admin_bp.get("/notifications")
@require_auth()
def list_notifications():
    items = get_user_notifications_list(int(g.current_user["id"]))
    return jsonify({"ok": True, "notifications": items}), 200


@admin_bp.post("/notifications/read-all")
@require_auth()
def read_all_notifications():
    mark_all_notifications_read(int(g.current_user["id"]))
    return jsonify({"ok": True, "message": "All notifications marked read."}), 200


@admin_bp.post("/ai/ask")
def ai_ask():
    try:
        payload = AiAskSchema.model_validate(request.get_json(force=True, silent=True) or {})
    except ValidationError as exc:
        return jsonify({"ok": False, "error": exc.errors()[0].get("msg", "Invalid AI query")}), 422
    tok = extract_bearer_token()
    user = get_session_user(tok) if tok else None
    res = ask_ai_assistant(
        query=payload.query,
        lang=payload.language,
        user_id=int(user["id"]) if user else None,
        user_state=payload.state or (user.get("state") if user else None),
        user_district=payload.district or (user.get("district") if user else None),
        gps_lat=payload.lat,
        gps_lon=payload.lon,
        session_key=payload.session_key,
        audio_b64=payload.audio_b64,
        audio_mime=payload.audio_mime,
    )
    return jsonify({"ok": True, **res}), 200


@admin_bp.get("/ai/history")
def ai_history():
    tok = extract_bearer_token()
    user = get_session_user(tok) if tok else None
    sess_key = request.args.get("session_key", "guest")
    items = get_ai_history(int(user["id"]) if user else None, sess_key)
    return jsonify({"ok": True, "history": items}), 200


@admin_bp.post("/ai/triage")
def ai_triage():
    data = request.get_json(force=True, silent=True) or {}
    res = triage_emergency(str(data.get("description") or ""), str(data.get("language") or "en"))
    return jsonify({"ok": True, **res}), 200
