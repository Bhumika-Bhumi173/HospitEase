"""Prescription management and medicine adherence endpoints."""

from __future__ import annotations

from flask import Blueprint, Response, g, jsonify, request
from pydantic import ValidationError

from backend.models.schemas import MedicineLogSchema, PrescriptionCreateSchema
from backend.services.prescription_service import (
    create_doctor_prescription,
    get_medicine_tracker_data,
    get_prescription_by_id_authorized,
    get_prescriptions_for_patient,
    record_medicine_dose,
)
from backend.utils.pdf_generator import generate_prescription_pdf
from backend.utils.security import require_auth

prescription_bp = Blueprint("prescriptions", __name__, url_prefix="/api")


@prescription_bp.get("/prescriptions")
@require_auth(roles=["patient", "hospital"])
def list_prescriptions():
    role = g.current_user["role"].lower()
    if role == "patient":
        items = get_prescriptions_for_patient(int(g.current_user["id"]))
        return jsonify({"ok": True, "prescriptions": items}), 200
    pid = request.args.get("patient_id", type=int)
    if not pid:
        return jsonify({"ok": False, "error": "patient_id is required for hospital prescription lookup."}), 400
    items = get_prescriptions_for_patient(pid)
    return jsonify({"ok": True, "prescriptions": items}), 200


@prescription_bp.post("/prescriptions")
@require_auth(roles=["hospital"])
def create_prescription():
    """Only authorized hospital/doctor staff can issue prescriptions."""
    try:
        payload = PrescriptionCreateSchema.model_validate(request.get_json(force=True, silent=True) or {})
    except ValidationError as exc:
        return jsonify({"ok": False, "error": exc.errors()[0].get("msg", "Invalid prescription payload")}), 422
    ok, rx, msg, status = create_doctor_prescription(payload, g.current_user)
    return jsonify({"ok": ok, "prescription": rx, "message": msg, **({} if ok else {"error": msg})}), status


@prescription_bp.get("/prescriptions/<int:rx_id>/pdf")
@require_auth(roles=["patient", "hospital"])
def download_prescription_pdf(rx_id: int):
    ok, rx, msg, status = get_prescription_by_id_authorized(rx_id, g.current_user)
    if not ok or rx is None:
        return jsonify({"ok": False, "error": msg}), status
    pdf_bytes = generate_prescription_pdf(rx)
    return Response(
        pdf_bytes,
        mimetype="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="HospitEase_Rx_{rx_id}.pdf"'},
    )


@prescription_bp.get("/medicines")
@require_auth(roles=["patient"])
def list_medicines():
    data = get_medicine_tracker_data(int(g.current_user["id"]))
    return jsonify({"ok": True, **data}), 200


@prescription_bp.post("/medicines/log")
@require_auth(roles=["patient"])
def log_medicine():
    try:
        payload = MedicineLogSchema.model_validate(request.get_json(force=True, silent=True) or {})
    except ValidationError as exc:
        return jsonify({"ok": False, "error": exc.errors()[0].get("msg", "Invalid medicine log payload")}), 422
    ok, msg, status = record_medicine_dose(int(g.current_user["id"]), payload)
    return jsonify({"ok": ok, "message": msg, **({} if ok else {"error": msg})}), status
