"""Doctor directory, slot availability, schedule updates, and blocked-slot routes."""

from __future__ import annotations

from datetime import date

from flask import Blueprint, g, jsonify, request
from pydantic import ValidationError

from backend.models.schemas import BlockSlotSchema, DoctorAvailabilitySchema
from backend.services.admin_service import (
    block_doctor_date_slot,
    unblock_doctor_slot,
    update_doctor_schedule,
)
from backend.services.appointment_service import (
    get_doctor_schedule_summary,
    get_slots_for_date,
    list_doctors,
)
from backend.utils.security import require_auth

doctor_bp = Blueprint("doctors", __name__, url_prefix="/api/doctors")


@doctor_bp.get("")
def get_doctors():
    hospital_id = request.args.get("hospital_id", type=int)
    state = request.args.get("state")
    district = request.args.get("district")
    specialization = request.args.get("specialization")
    q = request.args.get("q", "")
    docs = list_doctors(hospital_id=hospital_id, state=state, district=district, specialization=specialization, search=q)
    return jsonify({"ok": True, "doctors": docs}), 200


@doctor_bp.get("/<int:doctor_id>")
def get_doctor(doctor_id: int):
    summary = get_doctor_schedule_summary(doctor_id)
    if not summary:
        return jsonify({"ok": False, "error": "Doctor not found."}), 404
    return jsonify({"ok": True, "doctor": summary}), 200


@doctor_bp.get("/<int:doctor_id>/slots")
def get_doctor_slots(doctor_id: int):
    dt = request.args.get("date") or date.today().isoformat()
    res = get_slots_for_date(doctor_id, dt)
    if not res.get("ok"):
        return jsonify(res), 404
    return jsonify(res), 200


@doctor_bp.put("/<int:doctor_id>/availability")
@require_auth(roles=["hospital", "admin"])
def update_availability(doctor_id: int):
    raw = request.get_json(force=True, silent=True) or {}
    raw["doctor_id"] = doctor_id
    try:
        payload = DoctorAvailabilitySchema.model_validate(raw)
    except ValidationError as exc:
        return jsonify({"ok": False, "error": exc.errors()[0].get("msg", "Invalid schedule payload")}), 422
    ok, msg, status = update_doctor_schedule(payload, g.current_user)
    return jsonify({"ok": ok, "message": msg, **({} if ok else {"error": msg})}), status


@doctor_bp.post("/<int:doctor_id>/block-slot")
@require_auth(roles=["hospital", "admin"])
def block_slot(doctor_id: int):
    try:
        payload = BlockSlotSchema.model_validate(request.get_json(force=True, silent=True) or {})
    except ValidationError as exc:
        return jsonify({"ok": False, "error": exc.errors()[0].get("msg", "Invalid block payload")}), 422
    ok, msg, status = block_doctor_date_slot(doctor_id, payload, g.current_user)
    return jsonify({"ok": ok, "message": msg, **({} if ok else {"error": msg})}), status


@doctor_bp.delete("/blocked-slots/<int:block_id>")
@require_auth(roles=["hospital", "admin"])
def delete_block(block_id: int):
    ok, msg, status = unblock_doctor_slot(block_id, g.current_user)
    return jsonify({"ok": ok, "message": msg, **({} if ok else {"error": msg})}), status
