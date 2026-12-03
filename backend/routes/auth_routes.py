"""Authentication, profile, and language routes."""

from __future__ import annotations

from flask import Blueprint, g, jsonify, request
from pydantic import ValidationError

from backend.models.schemas import (
    LoginSchema,
    PasswordResetSchema,
    ProfileUpdateSchema,
    RegisterHospitalStaffSchema,
    RegisterPatientSchema,
)
from backend.services.auth_service import (
    login_account,
    logout_session,
    register_hospital_staff_account,
    register_patient_account,
    reset_password_verified,
    update_language_preference,
    update_user_profile,
)
from backend.utils.security import require_auth

auth_bp = Blueprint("auth", __name__, url_prefix="/api/auth")


@auth_bp.post("/register/patient")
def register_patient():
    try:
        payload = RegisterPatientSchema.model_validate(request.get_json(force=True, silent=True) or {})
    except ValidationError as exc:
        return jsonify({"ok": False, "error": exc.errors()[0].get("msg", "Invalid registration data")}), 422
    ok, user, token, msg, status = register_patient_account(payload)
    return jsonify({"ok": ok, "user": user, "token": token, "message": msg, **({} if ok else {"error": msg})}), status


@auth_bp.post("/register/hospital")
def register_hospital_staff():
    try:
        payload = RegisterHospitalStaffSchema.model_validate(request.get_json(force=True, silent=True) or {})
    except ValidationError as exc:
        return jsonify({"ok": False, "error": exc.errors()[0].get("msg", "Invalid hospital registration data")}), 422
    ok, user, token, msg, status = register_hospital_staff_account(payload)
    return jsonify({"ok": ok, "user": user, "token": token, "message": msg, **({} if ok else {"error": msg})}), status


@auth_bp.post("/login")
def login():
    try:
        payload = LoginSchema.model_validate(request.get_json(force=True, silent=True) or {})
    except ValidationError as exc:
        return jsonify({"ok": False, "error": exc.errors()[0].get("msg", "Invalid login credentials")}), 422
    ok, user, token, msg, status = login_account(payload)
    return jsonify({"ok": ok, "user": user, "token": token, "message": msg, **({} if ok else {"error": msg})}), status


@auth_bp.post("/logout")
@require_auth()
def logout():
    logout_session(g.auth_token)
    return jsonify({"ok": True, "message": "Signed out safely."}), 200


@auth_bp.get("/me")
@require_auth()
def me():
    return jsonify({"ok": True, "user": g.current_user}), 200


@auth_bp.put("/profile")
@require_auth()
def update_profile():
    try:
        payload = ProfileUpdateSchema.model_validate(request.get_json(force=True, silent=True) or {})
    except ValidationError as exc:
        return jsonify({"ok": False, "error": exc.errors()[0].get("msg", "Invalid profile fields")}), 422
    ok, user, msg, status = update_user_profile(int(g.current_user["id"]), payload)
    return jsonify({"ok": ok, "user": user, "message": msg, **({} if ok else {"error": msg})}), status


@auth_bp.put("/language")
@require_auth()
def update_language():
    data = request.get_json(force=True, silent=True) or {}
    lang = str(data.get("language") or "en").strip()
    update_language_preference(int(g.current_user["id"]), lang)
    return jsonify({"ok": True, "language": lang}), 200


@auth_bp.post("/reset-password")
def reset_password():
    try:
        payload = PasswordResetSchema.model_validate(request.get_json(force=True, silent=True) or {})
    except ValidationError as exc:
        return jsonify({"ok": False, "error": exc.errors()[0].get("msg", "Invalid reset request")}), 422
    ok, msg, status = reset_password_verified(payload)
    return jsonify({"ok": ok, "message": msg, **({} if ok else {"error": msg})}), status
