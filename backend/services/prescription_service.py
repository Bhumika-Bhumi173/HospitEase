"""Doctor-issued prescription management, medicine adherence schedules, and PDF generation."""

from __future__ import annotations

import json
import logging
from datetime import date, datetime, timedelta
from typing import Any, Dict, List, Optional, Tuple

from backend.models.schemas import MedicineLogSchema, PrescriptionCreateSchema
from database.connection import db_transaction, get_db_connection

logger = logging.getLogger("hospitease.services.prescriptions")


def create_doctor_prescription(payload: PrescriptionCreateSchema, actor: Dict[str, Any]) -> Tuple[bool, Optional[Dict[str, Any]], str, int]:
    """Issue a verified clinical prescription exclusively by authorized hospital/doctor staff."""
    doctor_id = payload.doctor_id or actor.get("doctor_id")
    hospital_id = actor.get("hospital_id")
    now = datetime.now().isoformat()

    with db_transaction() as conn:
        pat = conn.execute("SELECT id, full_name FROM users WHERE id = %s AND role = 'patient'", (payload.patient_id,)).fetchone()
        if not pat:
            return False, None, "Patient account not found.", 404

        if doctor_id:
            doc = conn.execute("SELECT id, hospital_id, full_name FROM doctors WHERE id = %s", (int(doctor_id),)).fetchone()
            if doc:
                hospital_id = int(doc["hospital_id"])

        meds_dicts = [m.model_dump() for m in payload.medicines]
        cur = conn.execute(
            """
            INSERT INTO prescriptions(
                appointment_id, patient_id, doctor_id, hospital_id, diagnosis, symptoms, clinical_notes,
                vitals_json, medicines_json, advice, follow_up_date, source_type, created_at
            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, 'Doctor Issued', %s)
            """,
            (
                payload.appointment_id,
                payload.patient_id,
                doctor_id,
                hospital_id,
                payload.diagnosis.strip(),
                payload.symptoms.strip(),
                payload.clinical_notes.strip(),
                json.dumps(payload.vitals),
                json.dumps(meds_dicts),
                payload.advice.strip(),
                payload.follow_up_date.strip(),
                now,
            ),
        )
        rx_id = int(cur.lastrowid)

        today_d = date.today()
        for m in meds_dicts:
            timings = m.get("timings", "")
            times = ["08:00 AM", "09:00 PM"] if "1-0-1" in timings else (
                ["08:00 AM", "02:00 PM", "09:00 PM"] if "1-1-1" in timings else ["09:00 AM"]
            )
            dur_days = int(m.get("duration_days") or 5)
            conn.execute(
                """
                INSERT INTO medicine_schedules(
                    patient_id, prescription_id, medicine_name, dosage, frequency,
                    schedule_times_json, start_date, end_date, instructions, active, created_at
                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, 1, %s)
                """,
                (
                    payload.patient_id,
                    rx_id,
                    m["name"],
                    m["dosage"],
                    timings,
                    json.dumps(times),
                    today_d.isoformat(),
                    (today_d + timedelta(days=max(0, dur_days - 1))).isoformat(),
                    m.get("instructions", ""),
                    now,
                ),
            )

        if payload.appointment_id:
            conn.execute(
                "UPDATE appointments SET status = 'Completed', updated_at = %s WHERE id = %s",
                (now, payload.appointment_id),
            )

        conn.execute(
            "INSERT INTO notifications(user_id, event_type, title, message, is_read, created_at) VALUES (%s, 'prescription', %s, %s, 0, %s)",
            (
                payload.patient_id,
                "New Digital Prescription Issued",
                f"Diagnosis: {payload.diagnosis.strip()}. Medicine schedules added to your tracker.",
                now,
            ),
        )
        rx_row = _fetch_prescription_by_id(conn, rx_id)

    return True, rx_row, "Digital prescription issued and medicine tracker updated.", 201


def _hydrate_rx(row: Dict[str, Any]) -> Dict[str, Any]:
    r = dict(row)
    try:
        r["vitals"] = json.loads(r.get("vitals_json") or "{}")
    except Exception:
        r["vitals"] = {}
    try:
        r["medicines"] = json.loads(r.get("medicines_json") or "[]")
    except Exception:
        r["medicines"] = []
    r["visit_date"] = (r.get("created_at") or "")[:10]
    r["general_advice"] = r.get("advice") or ""
    med_summaries = [
        f"{idx}) {m.get('name', '')}: {m.get('dosage', '')}, {m.get('timings', '')} ({m.get('instructions', '')})"
        for idx, m in enumerate(r["medicines"], start=1)
    ]
    r["simple_english_summary"] = " | ".join(med_summaries)
    return r


def _fetch_prescription_by_id(conn: Any, rx_id: int) -> Optional[Dict[str, Any]]:
    row = conn.execute(
        """
        SELECT p.*, u.full_name AS patient_name, u.age AS patient_age, u.gender AS patient_gender,
               u.abha_number AS patient_abha,
               COALESCE(d.full_name, 'Hospital Physician') AS doctor_name,
               COALESCE(d.qualification, 'MBBS') AS qualification,
               COALESCE(d.specialization, 'General Medicine') AS specialization,
               COALESCE(d.nmc_reg_no, 'Verified') AS nmc_reg_no,
               COALESCE(h.name, 'HospitEase Partner Hospital') AS hospital_name,
               COALESCE(h.address, '') AS hospital_address,
               COALESCE(h.phone, '') AS hospital_phone
        FROM prescriptions p
        JOIN users u ON u.id = p.patient_id
        LEFT JOIN doctors d ON d.id = p.doctor_id
        LEFT JOIN hospitals h ON h.id = p.hospital_id
        WHERE p.id = %s
        """,
        (rx_id,),
    ).fetchone()
    return _hydrate_rx(row) if row else None


def get_prescriptions_for_patient(patient_id: int) -> List[Dict[str, Any]]:
    with get_db_connection() as conn:
        rows = conn.execute(
            """
            SELECT p.*, u.full_name AS patient_name, u.age AS patient_age, u.gender AS patient_gender,
                   u.abha_number AS patient_abha,
                   COALESCE(d.full_name, 'Hospital Physician') AS doctor_name,
                   COALESCE(d.qualification, 'MBBS') AS qualification,
                   COALESCE(d.specialization, 'General Medicine') AS specialization,
                   COALESCE(d.nmc_reg_no, 'Verified') AS nmc_reg_no,
                   COALESCE(h.name, 'HospitEase Partner Hospital') AS hospital_name,
                   COALESCE(h.address, '') AS hospital_address,
                   COALESCE(h.phone, '') AS hospital_phone
            FROM prescriptions p
            JOIN users u ON u.id = p.patient_id
            LEFT JOIN doctors d ON d.id = p.doctor_id
            LEFT JOIN hospitals h ON h.id = p.hospital_id
            WHERE p.patient_id = %s
            ORDER BY p.created_at DESC
            """,
            (patient_id,),
        ).fetchall()
    return [_hydrate_rx(r) for r in rows]


def get_prescription_by_id_authorized(rx_id: int, actor: Dict[str, Any]) -> Tuple[bool, Optional[Dict[str, Any]], str, int]:
    with get_db_connection() as conn:
        rx = _fetch_prescription_by_id(conn, rx_id)
    if not rx:
        return False, None, "Prescription not found.", 404
    role = (actor.get("role") or "").lower()
    if role == "patient" and int(rx["patient_id"]) != int(actor["id"]):
        return False, None, "Access denied.", 403
    if role in ("hospital", "doctor") and actor.get("hospital_id") and rx.get("hospital_id"):
        if int(rx["hospital_id"]) != int(actor["hospital_id"]):
            return False, None, "Cannot access prescriptions from another hospital.", 403
    return True, rx, "", 200


def get_medicine_tracker_data(patient_id: int) -> Dict[str, Any]:
    with get_db_connection() as conn:
        schedules = conn.execute(
            "SELECT * FROM medicine_schedules WHERE patient_id = %s AND active = 1 ORDER BY created_at DESC",
            (patient_id,),
        ).fetchall()
        logs = conn.execute(
            "SELECT * FROM medicine_logs WHERE patient_id = %s ORDER BY logged_at DESC LIMIT 60",
            (patient_id,),
        ).fetchall()
    for s in schedules:
        try:
            s["schedule_times"] = json.loads(s.get("schedule_times_json") or "[]")
        except Exception:
            s["schedule_times"] = []
    return {"schedules": schedules, "logs": logs}


def record_medicine_dose(patient_id: int, payload: MedicineLogSchema) -> Tuple[bool, str, int]:
    now = datetime.now().isoformat()
    today_s = date.today().isoformat()
    with get_db_connection() as conn:
        sched = conn.execute(
            "SELECT id FROM medicine_schedules WHERE id = %s AND patient_id = %s",
            (payload.schedule_id, patient_id),
        ).fetchone()
        if not sched:
            return False, "Medicine schedule not found.", 404
        conn.execute(
            """
            INSERT INTO medicine_logs(schedule_id, patient_id, log_date, scheduled_time, action, logged_at)
            VALUES (%s, %s, %s, %s, %s, %s)
            """,
            (payload.schedule_id, patient_id, today_s, payload.scheduled_time, payload.action, now),
        )
    return True, f"Dose marked as {payload.action}.", 201
