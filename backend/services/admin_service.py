"""Hospital staff management, slot blocking, admin platform analytics, and notifications."""

from __future__ import annotations

import json
import logging
from datetime import date, datetime, timedelta
from typing import Any, Dict, List, Optional, Tuple

from backend.models.schemas import (
    AddDoctorSchema,
    BlockSlotSchema,
    CreateHospitalSchema,
    DoctorAvailabilitySchema,
    HospitalBedsSchema,
)
from database.connection import db_transaction, get_db_connection

logger = logging.getLogger("hospitease.services.admin")


def get_hospital_dashboard_data(actor: Dict[str, Any], queue_date: Optional[str] = None) -> Dict[str, Any]:
    qdate = queue_date or date.today().isoformat()
    hosp_id = actor.get("hospital_id")
    with get_db_connection() as conn:
        if hosp_id:
            hospitals = conn.execute("SELECT * FROM hospitals WHERE id = %s", (int(hosp_id),)).fetchall()
            doctors = conn.execute("SELECT * FROM doctors WHERE hospital_id = %s ORDER BY full_name ASC", (int(hosp_id),)).fetchall()
            appointments = conn.execute(
                """
                SELECT a.*, u.full_name AS patient_name, u.phone AS patient_phone, u.abha_number,
                       d.full_name AS doctor_name, d.specialization
                FROM appointments a
                JOIN users u ON u.id = a.patient_id
                JOIN doctors d ON d.id = a.doctor_id
                WHERE a.hospital_id = %s AND a.appointment_date = %s
                ORDER BY a.doctor_id ASC, a.token_number ASC
                """,
                (int(hosp_id), qdate),
            ).fetchall()
        else:
            hospitals = conn.execute("SELECT * FROM hospitals ORDER BY name ASC").fetchall()
            doctors = conn.execute("SELECT * FROM doctors ORDER BY full_name ASC").fetchall()
            appointments = conn.execute(
                """
                SELECT a.*, u.full_name AS patient_name, u.phone AS patient_phone, u.abha_number,
                       d.full_name AS doctor_name, d.specialization
                FROM appointments a
                JOIN users u ON u.id = a.patient_id
                JOIN doctors d ON d.id = a.doctor_id
                WHERE a.appointment_date = %s
                ORDER BY a.doctor_id ASC, a.token_number ASC
                """,
                (qdate,),
            ).fetchall()

        doc_ids = [int(d["id"]) for d in doctors]
        blocked: List[Dict[str, Any]] = []
        if doc_ids:
            placeholders = ",".join(["%s"] * len(doc_ids))
            blocked = conn.execute(
                f"SELECT * FROM blocked_slots WHERE doctor_id IN ({placeholders}) ORDER BY blocked_date ASC",
                doc_ids,
            ).fetchall()

    return {
        "hospital": hospitals[0] if hospitals else None,
        "doctors": doctors,
        "appointments": appointments,
        "blocked_slots": blocked,
        "queue_date": qdate,
    }


def add_doctor_to_hospital(payload: AddDoctorSchema, actor: Dict[str, Any]) -> Tuple[bool, Optional[Dict[str, Any]], str, int]:
    role = (actor.get("role") or "").lower()
    hosp_id = payload.hospital_id if (role == "admin" and payload.hospital_id) else actor.get("hospital_id")
    if not hosp_id:
        return False, None, "Hospital ID is required.", 400
    langs = [x.strip() for x in (payload.languages_csv or "English").split(",") if x.strip()]

    with db_transaction() as conn:
        hosp = conn.execute("SELECT id FROM hospitals WHERE id = %s", (int(hosp_id),)).fetchone()
        if not hosp:
            return False, None, "Target hospital not found.", 404
        conn.execute(
            "INSERT IGNORE INTO departments(hospital_id, name, description, floor_info, is_active) VALUES (%s, %s, %s, 'OPD Block', 1)",
            (int(hosp_id), payload.specialization.strip(), f"{payload.specialization.strip()} OPD"),
        )
        dept = conn.execute(
            "SELECT id FROM departments WHERE hospital_id = %s AND name = %s",
            (int(hosp_id), payload.specialization.strip()),
        ).fetchone()
        dept_id = int(dept["id"]) if dept else None
        cur = conn.execute(
            """
            INSERT INTO doctors(
                hospital_id, department_id, full_name, qualification, nmc_reg_no, specialization,
                languages_json, experience_years, consultation_fee, consultation_duration_mins,
                visiting_days, morning_hours, evening_hours, max_tokens_per_day,
                availability_status, bio, verified, is_demo_profile
            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, 24, 'Available', %s, 1, 0)
            """,
            (
                int(hosp_id),
                dept_id,
                payload.full_name.strip(),
                payload.qualification.strip(),
                payload.nmc_reg_no.strip(),
                payload.specialization.strip(),
                json.dumps(langs),
                payload.experience_years,
                payload.consultation_fee,
                payload.consultation_duration_mins,
                payload.visiting_days.strip(),
                payload.morning_hours.strip(),
                payload.evening_hours.strip(),
                f"{payload.qualification.strip()} — {payload.specialization.strip()}",
            ),
        )
        doc_row = conn.execute("SELECT * FROM doctors WHERE id = %s", (int(cur.lastrowid),)).fetchone()
    return True, doc_row, f"Added {payload.full_name.strip()} to hospital directory.", 201


def update_doctor_schedule(payload: DoctorAvailabilitySchema, actor: Dict[str, Any]) -> Tuple[bool, str, int]:
    role = (actor.get("role") or "").lower()
    with db_transaction() as conn:
        doc = conn.execute("SELECT id, hospital_id FROM doctors WHERE id = %s", (payload.doctor_id,)).fetchone()
        if not doc:
            return False, "Doctor not found.", 404
        if role in ("hospital", "doctor") and actor.get("hospital_id") and int(doc["hospital_id"]) != int(actor["hospital_id"]):
            return False, "Cannot edit doctors belonging to another hospital.", 403
        conn.execute(
            """
            UPDATE doctors
            SET availability_status=%s, visiting_days=%s, morning_hours=%s, evening_hours=%s,
                consultation_duration_mins=%s, max_tokens_per_day=%s, queue_paused=%s
            WHERE id=%s
            """,
            (
                payload.availability_status,
                payload.visiting_days.strip(),
                payload.morning_hours.strip(),
                payload.evening_hours.strip(),
                payload.consultation_duration_mins,
                payload.max_tokens_per_day,
                1 if payload.queue_paused else 0,
                payload.doctor_id,
            ),
        )
    return True, "Doctor schedule and availability updated.", 200


def block_doctor_date_slot(doctor_id: int, payload: BlockSlotSchema, actor: Dict[str, Any]) -> Tuple[bool, str, int]:
    role = (actor.get("role") or "").lower()
    now = datetime.now().isoformat()
    with db_transaction() as conn:
        doc = conn.execute("SELECT id, hospital_id FROM doctors WHERE id = %s", (doctor_id,)).fetchone()
        if not doc:
            return False, "Doctor not found.", 404
        if role in ("hospital", "doctor") and actor.get("hospital_id") and int(doc["hospital_id"]) != int(actor["hospital_id"]):
            return False, "Cannot block slots for another hospital.", 403
        slot_val = payload.slot_time.strip() or "ALL_DAY"
        conn.execute(
            """
            INSERT IGNORE INTO blocked_slots(doctor_id, blocked_date, slot_time, reason, created_at)
            VALUES (%s, %s, %s, %s, %s)
            """,
            (doctor_id, payload.blocked_date, slot_val, payload.reason.strip(), now),
        )
    return True, f"Blocked {slot_val} on {payload.blocked_date}.", 201


def unblock_doctor_slot(block_id: int, actor: Dict[str, Any]) -> Tuple[bool, str, int]:
    role = (actor.get("role") or "").lower()
    with db_transaction() as conn:
        blk = conn.execute(
            "SELECT b.id, d.hospital_id FROM blocked_slots b JOIN doctors d ON d.id = b.doctor_id WHERE b.id = %s",
            (block_id,),
        ).fetchone()
        if not blk:
            return False, "Blocked slot entry not found.", 404
        if role in ("hospital", "doctor") and actor.get("hospital_id") and int(blk["hospital_id"]) != int(actor["hospital_id"]):
            return False, "Cannot modify another hospital's schedule.", 403
        conn.execute("DELETE FROM blocked_slots WHERE id = %s", (block_id,))
    return True, "Slot block removed.", 200


def update_hospital_beds(payload: HospitalBedsSchema, actor: Dict[str, Any]) -> Tuple[bool, str, int]:
    role = (actor.get("role") or "").lower()
    hosp_id = payload.hospital_id if (role == "admin" and payload.hospital_id) else actor.get("hospital_id")
    if not hosp_id:
        return False, "Hospital ID is required.", 400
    now = datetime.now().isoformat()
    with db_transaction() as conn:
        hosp = conn.execute("SELECT id FROM hospitals WHERE id = %s", (int(hosp_id),)).fetchone()
        if not hosp:
            return False, "Hospital not found.", 404
        conn.execute(
            "UPDATE hospitals SET general_beds_avail=%s, icu_beds_avail=%s, oxygen_beds_avail=%s, updated_at=%s WHERE id=%s",
            (payload.general_beds_avail, payload.icu_beds_avail, payload.oxygen_beds_avail, now, int(hosp_id)),
        )
    return True, "Hospital bed availability updated.", 200


def create_hospital_admin(payload: CreateHospitalSchema) -> Tuple[bool, Optional[Dict[str, Any]], str, int]:
    now = datetime.now().isoformat()
    with db_transaction() as conn:
        existing = conn.execute(
            "SELECT id FROM hospitals WHERE LOWER(name) = LOWER(%s) AND LOWER(district) = LOWER(%s)",
            (payload.name.strip(), payload.district.strip()),
        ).fetchone()
        if existing:
            return False, None, "A hospital with this name in the same district already exists.", 409
        cur = conn.execute(
            """
            INSERT INTO hospitals(
                name, hospital_type, state, district, city, address, phone, emergency_phone,
                facilities_json, specialities_json, pmjay_empanelled, emergency_24x7, lat, lon,
                general_beds_total, general_beds_avail, icu_beds_total, icu_beds_avail,
                oxygen_beds_avail, rating, source, is_verified, updated_at
            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, 0.0, 'Admin Verified Registry', 1, %s)
            """,
            (
                payload.name.strip(),
                payload.hospital_type.strip(),
                payload.state.strip(),
                payload.district.strip(),
                payload.city.strip(),
                payload.address.strip(),
                payload.phone.strip(),
                payload.emergency_phone.strip(),
                json.dumps(payload.facilities),
                json.dumps(payload.specialities),
                1 if payload.pmjay_empanelled else 0,
                1 if payload.emergency_24x7 else 0,
                payload.lat,
                payload.lon,
                payload.general_beds_total,
                payload.general_beds_total,
                payload.icu_beds_total,
                payload.icu_beds_total,
                max(0, payload.icu_beds_total),
                now,
            ),
        )
        hid = int(cur.lastrowid)
        for sp in payload.specialities:
            conn.execute(
                "INSERT IGNORE INTO departments(hospital_id, name, description, floor_info, is_active) VALUES (%s, %s, %s, 'Main OPD', 1)",
                (hid, sp.strip(), f"{sp.strip()} Department"),
            )
        row = conn.execute("SELECT * FROM hospitals WHERE id = %s", (hid,)).fetchone()
    return True, row, "Hospital registered and verified in platform directory.", 201


def get_admin_platform_overview() -> Dict[str, Any]:
    with get_db_connection() as conn:
        counts = {
            "total_users": int(conn.execute("SELECT COUNT(*) AS c FROM users").fetchone()["c"]),
            "total_patients": int(conn.execute("SELECT COUNT(*) AS c FROM users WHERE role = 'patient'").fetchone()["c"]),
            "total_hospital_staff": int(conn.execute("SELECT COUNT(*) AS c FROM users WHERE role IN ('hospital', 'doctor')").fetchone()["c"]),
            "total_hospitals": int(conn.execute("SELECT COUNT(*) AS c FROM hospitals").fetchone()["c"]),
            "total_doctors": int(conn.execute("SELECT COUNT(*) AS c FROM doctors").fetchone()["c"]),
            "total_appointments": int(conn.execute("SELECT COUNT(*) AS c FROM appointments").fetchone()["c"]),
            "today_appointments": int(
                conn.execute("SELECT COUNT(*) AS c FROM appointments WHERE appointment_date = %s", (date.today().isoformat(),)).fetchone()["c"]
            ),
            "total_prescriptions": int(conn.execute("SELECT COUNT(*) AS c FROM prescriptions").fetchone()["c"]),
            "total_documents": int(conn.execute("SELECT COUNT(*) AS c FROM uploaded_documents").fetchone()["c"]),
        }
        users = conn.execute(
            "SELECT id, role, email, full_name, state, district, hospital_id, is_active, created_at FROM users ORDER BY id DESC LIMIT 100"
        ).fetchall()
        hospitals = conn.execute("SELECT * FROM hospitals ORDER BY state ASC, name ASC").fetchall()
    return {"counts": counts, "users": users, "hospitals": hospitals}


def get_user_notifications_list(user_id: int, limit: int = 20) -> List[Dict[str, Any]]:
    with get_db_connection() as conn:
        return conn.execute(
            "SELECT * FROM notifications WHERE user_id = %s ORDER BY created_at DESC LIMIT %s",
            (user_id, limit),
        ).fetchall()


def mark_all_notifications_read(user_id: int) -> None:
    with get_db_connection() as conn:
        conn.execute("UPDATE notifications SET is_read = 1 WHERE user_id = %s", (user_id,))
