"""Appointment booking, cancellation, rescheduling, token slip PDF, and live OPD queue endpoints."""

from __future__ import annotations

from datetime import date

from flask import Blueprint, Response, g, jsonify, request
from pydantic import ValidationError

from backend.models.schemas import (
    AppointmentStatusSchema,
    BookAppointmentSchema,
    RescheduleAppointmentSchema,
)
from backend.services.appointment_service import (
    advance_queue,
    book_appointment_tx,
    cancel_patient_appointment,
    get_opd_queue_status,
    get_patient_appointments_list,
    get_public_live_queues,
    reschedule_patient_appointment,
    sync_upcoming_appointment_reminders,
    update_appointment_status_tx,
)
from backend.utils.pdf_generator import generate_token_slip_pdf
from backend.utils.security import require_auth
from database.connection import get_db_connection

appointment_bp = Blueprint("appointments", __name__, url_prefix="/api")


@appointment_bp.get("/appointments")
@require_auth(roles=["patient"])
def my_appointments():
    sync_upcoming_appointment_reminders(int(g.current_user["id"]))
    items = get_patient_appointments_list(int(g.current_user["id"]))
    return jsonify({"ok": True, "appointments": items}), 200


@appointment_bp.post("/appointments/book")
@require_auth(roles=["patient"])
def book_appointment():
    try:
        payload = BookAppointmentSchema.model_validate(request.get_json(force=True, silent=True) or {})
    except ValidationError as exc:
        return jsonify({"ok": False, "error": exc.errors()[0].get("msg", "Invalid booking details")}), 422
    ok, appt, msg, status = book_appointment_tx(int(g.current_user["id"]), payload)
    return jsonify({"ok": ok, "appointment": appt, "message": msg, **({} if ok else {"error": msg})}), status


@appointment_bp.post("/appointments/<int:appointment_id>/cancel")
@require_auth(roles=["patient"])
def cancel_appointment(appointment_id: int):
    ok, msg, status = cancel_patient_appointment(appointment_id, int(g.current_user["id"]))
    return jsonify({"ok": ok, "message": msg, **({} if ok else {"error": msg})}), status


@appointment_bp.post("/appointments/<int:appointment_id>/reschedule")
@require_auth(roles=["patient"])
def reschedule_appointment(appointment_id: int):
    try:
        payload = RescheduleAppointmentSchema.model_validate(request.get_json(force=True, silent=True) or {})
    except ValidationError as exc:
        return jsonify({"ok": False, "error": exc.errors()[0].get("msg", "Invalid reschedule payload")}), 422
    ok, msg, status = reschedule_patient_appointment(appointment_id, int(g.current_user["id"]), payload)
    return jsonify({"ok": ok, "message": msg, **({} if ok else {"error": msg})}), status


@appointment_bp.patch("/appointments/<int:appointment_id>/status")
@require_auth(roles=["patient", "hospital", "admin"])
def update_status(appointment_id: int):
    try:
        payload = AppointmentStatusSchema.model_validate(request.get_json(force=True, silent=True) or {})
    except ValidationError as exc:
        return jsonify({"ok": False, "error": exc.errors()[0].get("msg", "Invalid status payload")}), 422
    ok, msg, status = update_appointment_status_tx(appointment_id, payload.status, g.current_user)
    return jsonify({"ok": ok, "message": msg, **({} if ok else {"error": msg})}), status


@appointment_bp.get("/appointments/<int:appointment_id>/token-slip")
@require_auth(roles=["patient", "hospital", "admin"])
def token_slip_pdf(appointment_id: int):
    with get_db_connection() as conn:
        appt = conn.execute(
            """
            SELECT a.*, d.full_name AS doctor_name, d.qualification, d.specialization, d.nmc_reg_no, d.consultation_fee,
                   h.name AS hospital_name, h.address AS hospital_address, h.phone AS hospital_phone
            FROM appointments a
            JOIN doctors d ON d.id = a.doctor_id
            JOIN hospitals h ON h.id = a.hospital_id
            WHERE a.id = %s
            """,
            (appointment_id,),
        ).fetchone()
        if not appt:
            return jsonify({"ok": False, "error": "Appointment not found."}), 404
        role = g.current_user["role"].lower()
        if role == "patient" and int(appt["patient_id"]) != int(g.current_user["id"]):
            return jsonify({"ok": False, "error": "Access denied."}), 403
        if role in ("hospital", "doctor") and g.current_user.get("hospital_id") and int(appt["hospital_id"]) != int(g.current_user["hospital_id"]):
            return jsonify({"ok": False, "error": "Access denied."}), 403
        pat = conn.execute("SELECT id, full_name, age, gender, phone, abha_number, abha_address FROM users WHERE id = %s", (int(appt["patient_id"]),)).fetchone()
    pdf_bytes = generate_token_slip_pdf(appt, pat or {})
    return Response(
        pdf_bytes,
        mimetype="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="HospitEase_Token_{appt["booking_code"]}.pdf"'},
    )


@appointment_bp.get("/queue/live")
def live_queue():
    doctor_id = request.args.get("doctor_id", type=int)
    qdate = request.args.get("date") or date.today().isoformat()
    patient_token = request.args.get("patient_token", type=int)
    if doctor_id:
        return jsonify({"ok": True, "queue": get_opd_queue_status(doctor_id, qdate, patient_token)}), 200
    state = request.args.get("state")
    district = request.args.get("district")
    return jsonify({"ok": True, "queues": get_public_live_queues(state=state, district=district, queue_date=qdate)}), 200


@appointment_bp.post("/queue/advance")
@require_auth(roles=["hospital", "admin"])
def call_next_token():
    data = request.get_json(force=True, silent=True) or {}
    doctor_id = data.get("doctor_id") or g.current_user.get("doctor_id")
    qdate = data.get("date") or date.today().isoformat()
    if not doctor_id:
        return jsonify({"ok": False, "error": "doctor_id is required."}), 400
    ok, msg = advance_queue(int(doctor_id), qdate)
    return jsonify({"ok": ok, "message": msg, **({} if ok else {"error": msg})}), (200 if ok else 409)
