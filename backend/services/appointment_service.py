"""Doctor availability, slot calculation, transactional appointment booking, cancellation, and live OPD queue."""

from __future__ import annotations

import json
import logging
import secrets
from datetime import date, datetime, time, timedelta
from typing import Any, Dict, List, Optional, Tuple

from backend.models.schemas import BookAppointmentSchema, RescheduleAppointmentSchema
from config.settings import NATIONAL_HOLIDAYS_MMDD
from database.connection import db_transaction, get_db_connection

logger = logging.getLogger("hospitease.services.appointment")

ALLOWED_APPT_STATUSES = {"Booked", "Checked-In", "In Consultation", "Completed", "Cancelled", "No-Show"}


def _parse_time_range(range_str: str) -> Optional[Tuple[time, time]]:
    if not range_str or "closed" in range_str.lower() or "-" not in range_str:
        return None
    parts = [p.strip() for p in range_str.split("-", 1)]
    if len(parts) != 2:
        return None
    for fmt in ("%I:%M %p", "%I:%M%p", "%H:%M"):
        try:
            t1 = datetime.strptime(parts[0], fmt).time()
            t2 = datetime.strptime(parts[1], fmt).time()
            return t1, t2
        except ValueError:
            continue
    return None


def generate_slots_for_doctor(doc: Dict[str, Any]) -> List[str]:
    duration = max(10, int(doc.get("consultation_duration_mins") or 15))
    slots: List[str] = []
    for session_str in (str(doc.get("morning_hours") or ""), str(doc.get("evening_hours") or "")):
        parsed = _parse_time_range(session_str)
        if not parsed:
            continue
        start_t, end_t = parsed
        cur = datetime.combine(date.today(), start_t)
        end_dt = datetime.combine(date.today(), end_t)
        while cur < end_dt:
            slots.append(cur.strftime("%I:%M %p"))
            cur += timedelta(minutes=duration)
    return slots


def _doctor_works_on_date(doc: Dict[str, Any], target_date_str: str) -> Tuple[bool, str]:
    try:
        dt = date.fromisoformat(target_date_str)
    except ValueError:
        return False, "Invalid appointment date format (YYYY-MM-DD required)."
    if dt < date.today():
        return False, "Past dates cannot be booked. Please choose today or an upcoming date."
    mmdd = dt.strftime("%m-%d")
    if mmdd in NATIONAL_HOLIDAYS_MMDD:
        return False, f"{target_date_str} is a National Holiday ({NATIONAL_HOLIDAYS_MMDD[mmdd]})."
    day_abbr = dt.strftime("%a").lower()
    visiting_days = (doc.get("visiting_days") or "").lower()
    if visiting_days and day_abbr not in visiting_days and "daily" not in visiting_days and "all" not in visiting_days:
        return False, f"Doctor is not scheduled on {dt.strftime('%A')} (Visiting days: {doc.get('visiting_days')})."
    return True, ""


def compute_doctor_effective_status(doc: Dict[str, Any], target_date_str: Optional[str] = None) -> str:
    check_date = target_date_str or date.today().isoformat()
    raw_status = (doc.get("availability_status") or "Available").strip()
    if raw_status in ("Unavailable", "On Leave"):
        return "Unavailable"
    works, _ = _doctor_works_on_date(doc, check_date)
    if not works:
        return "Unavailable"
    did = int(doc["id"])
    with get_db_connection() as conn:
        blocks = conn.execute(
            "SELECT slot_time FROM blocked_slots WHERE doctor_id = %s AND blocked_date = %s",
            (did, check_date),
        ).fetchall()
        blocked_set = {r["slot_time"] for r in blocks}
        if "ALL_DAY" in blocked_set:
            return "Unavailable"
        booked_rows = conn.execute(
            "SELECT slot_time FROM appointments WHERE doctor_id = %s AND appointment_date = %s AND status != 'Cancelled'",
            (did, check_date),
        ).fetchall()
    booked_set = {r["slot_time"] for r in booked_rows}
    max_tok = int(doc.get("max_tokens_per_day") or 24)
    all_slots = generate_slots_for_doctor(doc)
    available = [s for s in all_slots if s not in booked_set and s not in blocked_set]
    if len(booked_set) >= max_tok or not available:
        return "Fully Booked"
    return "Available"


def get_doctor_schedule_summary(doctor_id: int) -> Dict[str, Any]:
    with get_db_connection() as conn:
        doc = conn.execute(
            """
            SELECT d.*, h.name AS hospital_name, h.city, h.district, h.state
            FROM doctors d JOIN hospitals h ON h.id = d.hospital_id
            WHERE d.id = %s
            """,
            (doctor_id,),
        ).fetchone()
    if not doc:
        return {}
    all_slots = generate_slots_for_doctor(doc)
    today_d = date.today()
    today_s = today_d.isoformat()
    tomorrow_s = (today_d + timedelta(days=1)).isoformat()
    today_status = compute_doctor_effective_status(doc, today_s)
    tomorrow_status = compute_doctor_effective_status(doc, tomorrow_s)

    next_date = ""
    next_slot = ""
    for offset in range(0, 14):
        cand = (today_d + timedelta(days=offset)).isoformat()
        works, _ = _doctor_works_on_date(doc, cand)
        if not works or (doc.get("availability_status") in ("Unavailable", "On Leave")):
            continue
        slots_info = get_slots_for_date(doctor_id, cand)
        if slots_info.get("available_slots"):
            next_date = cand
            next_slot = slots_info["available_slots"][0]
            break

    return {
        **doc,
        "today_status": today_status,
        "tomorrow_status": tomorrow_status,
        "next_available_date": next_date,
        "next_available_slot": next_slot,
        "total_daily_slots": len(all_slots),
    }


def get_slots_for_date(doctor_id: int, target_date_str: str) -> Dict[str, Any]:
    with get_db_connection() as conn:
        doc = conn.execute("SELECT * FROM doctors WHERE id = %s", (doctor_id,)).fetchone()
        if not doc:
            return {"ok": False, "error": "Doctor not found."}
        booked_rows = conn.execute(
            "SELECT slot_time FROM appointments WHERE doctor_id = %s AND appointment_date = %s AND status != 'Cancelled'",
            (doctor_id, target_date_str),
        ).fetchall()
        blocked_rows = conn.execute(
            "SELECT slot_time, reason FROM blocked_slots WHERE doctor_id = %s AND blocked_date = %s",
            (doctor_id, target_date_str),
        ).fetchall()

    works, works_msg = _doctor_works_on_date(doc, target_date_str)
    all_slots = generate_slots_for_doctor(doc)
    booked = [r["slot_time"] for r in booked_rows]
    blocked_map = {r["slot_time"]: r.get("reason", "Blocked") for r in blocked_rows}
    if "ALL_DAY" in blocked_map:
        works = False
        works_msg = f"Doctor blocked all slots on {target_date_str} ({blocked_map['ALL_DAY']})."

    if doc.get("availability_status") in ("Unavailable", "On Leave"):
        works = False
        works_msg = "Doctor is currently marked Unavailable."

    booked_set = set(booked)
    avail = [s for s in all_slots if s not in booked_set and s not in blocked_map] if works else []
    return {
        "ok": True,
        "doctor_id": doctor_id,
        "date": target_date_str,
        "is_open": works and bool(avail),
        "reason": works_msg if not works else ("" if avail else "All appointment slots are booked for this date."),
        "all_slots": all_slots,
        "available_slots": avail,
        "booked_slots": booked,
        "blocked_slots": list(blocked_map.keys()),
        "effective_status": compute_doctor_effective_status(doc, target_date_str),
    }


def list_doctors(
    hospital_id: Optional[int] = None,
    state: Optional[str] = None,
    district: Optional[str] = None,
    specialization: Optional[str] = None,
    search: str = "",
) -> List[Dict[str, Any]]:
    sql = """
        SELECT d.*, h.name AS hospital_name, h.city, h.district, h.state, h.address AS hospital_address
        FROM doctors d
        JOIN hospitals h ON h.id = d.hospital_id
        WHERE 1=1
    """
    params: List[Any] = []
    if hospital_id:
        sql += " AND d.hospital_id = %s"
        params.append(hospital_id)
    if state and state != "All":
        sql += " AND LOWER(h.state) = LOWER(%s)"
        params.append(state.strip())
    if district and district != "All":
        sql += " AND LOWER(h.district) = LOWER(%s)"
        params.append(district.strip())
    if specialization and specialization != "All":
        sql += " AND LOWER(d.specialization) LIKE LOWER(%s)"
        params.append(f"%{specialization.strip()}%")

    with get_db_connection() as conn:
        rows = conn.execute(sql + " ORDER BY d.verified DESC, d.full_name ASC", params).fetchall()

    q = (search or "").strip().lower()
    out: List[Dict[str, Any]] = []
    today_s = date.today().isoformat()
    for r in rows:
        d = dict(r)
        try:
            d["languages"] = json.loads(d.get("languages_json") or "[]")
        except Exception:
            d["languages"] = ["English"]
        if q:
            hay = f"{d['full_name']} {d['specialization']} {d['qualification']} {d['hospital_name']}".lower()
            if q not in hay:
                continue
        d["effective_status"] = compute_doctor_effective_status(d, today_s)
        out.append(d)
    return out


def _compute_reporting_time(slot_time_str: str) -> str:
    """Return recommended check-in time 15 minutes before the slot."""
    for fmt in ("%I:%M %p", "%I:%M%p", "%H:%M"):
        try:
            dt = datetime.strptime((slot_time_str or "").strip(), fmt) - timedelta(minutes=15)
            return dt.strftime("%I:%M %p")
        except ValueError:
            continue
    return slot_time_str or ""


def _enrich_token_row(row: Dict[str, Any]) -> Dict[str, Any]:
    r = dict(row)
    r["reporting_time"] = r.get("reporting_time") or _compute_reporting_time(str(r.get("slot_time") or ""))
    r["estimated_consult_time"] = r.get("estimated_consult_time") or str(r.get("slot_time") or "")
    mh = r.get("morning_hours") or ""
    eh = r.get("evening_hours") or ""
    r["visiting_hours"] = f"{mh}" + (f" | {eh}" if eh and "closed" not in eh.lower() else "")
    r["qr_payload"] = r.get("qr_payload") or f"HOSPITEASE|{r.get('booking_code', '')}|TOK#{r.get('token_number', 1)}|PID:{r.get('patient_id', '')}"
    return r


def book_appointment_tx(patient_id: int, payload: BookAppointmentSchema) -> Tuple[bool, Optional[Dict[str, Any]], str, int]:
    """Concurrency-safe transactional appointment booking with strict slot validation."""
    now = datetime.now().isoformat()
    with db_transaction() as conn:
        doc = conn.execute(
            "SELECT * FROM doctors WHERE id = %s AND hospital_id = %s FOR UPDATE",
            (payload.doctor_id, payload.hospital_id),
        ).fetchone()
        if not doc:
            return False, None, "Selected doctor or hospital does not match.", 404
        if doc.get("availability_status") in ("Unavailable", "On Leave"):
            return False, None, "Selected doctor is currently marked Unavailable.", 409

        works, works_msg = _doctor_works_on_date(doc, payload.appointment_date)
        if not works:
            return False, None, works_msg, 400

        valid_slots = generate_slots_for_doctor(doc)
        if valid_slots and payload.slot_time not in valid_slots:
            return False, None, f"Invalid slot '{payload.slot_time}' for this doctor's OPD schedule.", 400

        if payload.appointment_date == date.today().isoformat():
            try:
                slot_t = datetime.strptime(payload.slot_time, "%I:%M %p").time()
                if datetime.combine(date.today(), slot_t) < datetime.now() - timedelta(minutes=15):
                    return False, None, "Selected time slot has already passed today. Choose an upcoming slot.", 400
            except ValueError:
                pass

        blocked = conn.execute(
            """
            SELECT reason FROM blocked_slots
            WHERE doctor_id = %s AND blocked_date = %s AND (slot_time = 'ALL_DAY' OR slot_time = %s)
            """,
            (payload.doctor_id, payload.appointment_date, payload.slot_time),
        ).fetchone()
        if blocked:
            return False, None, f"This slot is blocked by the hospital ({blocked.get('reason', 'Unavailable')}).", 409

        # Prevent duplicate booking by the same patient on same doctor+date (active)
        dup = conn.execute(
            """
            SELECT id, booking_code FROM appointments
            WHERE patient_id = %s AND doctor_id = %s AND appointment_date = %s AND status != 'Cancelled'
            """,
            (patient_id, payload.doctor_id, payload.appointment_date),
        ).fetchone()
        if dup:
            return False, None, f"You already have an active booking ({dup['booking_code']}) with this doctor on {payload.appointment_date}.", 409

        # Check active slot lock
        taken = conn.execute(
            """
            SELECT id FROM appointments
            WHERE doctor_id = %s AND appointment_date = %s AND slot_time = %s AND status != 'Cancelled'
            FOR UPDATE
            """,
            (payload.doctor_id, payload.appointment_date, payload.slot_time),
        ).fetchone()
        if taken:
            return False, None, "This slot was just booked by another patient. Please pick another available slot.", 409

        # Check daily token limit
        cnt_row = conn.execute(
            """
            SELECT COUNT(*) AS cnt, COALESCE(MAX(token_number), 0) AS max_tok
            FROM appointments WHERE doctor_id = %s AND appointment_date = %s AND status != 'Cancelled'
            """,
            (payload.doctor_id, payload.appointment_date),
        ).fetchone()
        if int(cnt_row["cnt"]) >= int(doc.get("max_tokens_per_day") or 24):
            return False, None, "All tokens for this doctor on the selected date are full.", 409

        tok_row = conn.execute(
            "SELECT COALESCE(MAX(token_number), 0) AS m FROM appointments WHERE doctor_id = %s AND appointment_date = %s",
            (payload.doctor_id, payload.appointment_date),
        ).fetchone()
        next_token = int(tok_row["m"]) + 1
        booking_code = f"HE-{secrets.token_hex(3).upper()}"
        est_mins = int(doc.get("consultation_duration_mins") or 15)

        cur = conn.execute(
            """
            INSERT INTO appointments(
                booking_code, patient_id, hospital_id, doctor_id, department_name, appointment_date,
                slot_time, token_number, status, visit_type, estimated_duration_mins, share_records,
                reason, created_at, updated_at
            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, 'Booked', %s, %s, %s, %s, %s, %s)
            """,
            (
                booking_code,
                patient_id,
                payload.hospital_id,
                payload.doctor_id,
                doc["specialization"],
                payload.appointment_date,
                payload.slot_time,
                next_token,
                payload.visit_type,
                est_mins,
                1 if payload.share_records else 0,
                payload.reason.strip(),
                now,
                now,
            ),
        )
        appt_id = int(cur.lastrowid)

        existing_slot = conn.execute(
            "SELECT id FROM appointment_slots WHERE doctor_id = %s AND slot_date = %s AND slot_time = %s",
            (payload.doctor_id, payload.appointment_date, payload.slot_time),
        ).fetchone()
        if existing_slot:
            conn.execute(
                "UPDATE appointment_slots SET status = 'Booked', updated_at = %s WHERE id = %s",
                (now, int(existing_slot["id"])),
            )
        else:
            conn.execute(
                "INSERT INTO appointment_slots(doctor_id, slot_date, slot_time, status, updated_at) VALUES (%s, %s, %s, 'Booked', %s)",
                (payload.doctor_id, payload.appointment_date, payload.slot_time, now),
            )

        conn.execute(
            "INSERT INTO notifications(user_id, event_type, title, message, is_read, created_at) VALUES (%s, 'booking', %s, %s, 0, %s)",
            (
                patient_id,
                f"Booking Confirmed: Token #{next_token:02d}",
                f"Booking {booking_code} confirmed with {doc['full_name']} on {payload.appointment_date} at {payload.slot_time}. Please report 15 mins early.",
                now,
            ),
        )

        rep_time = _compute_reporting_time(payload.slot_time)
        qr_payload = f"HOSPITEASE|{booking_code}|TOK#{next_token}|PID:{patient_id}"
        conn.execute(
            """
            INSERT INTO tokens(
                appointment_id, token_number, booking_code, patient_id, doctor_id, hospital_id,
                appointment_date, reporting_time, estimated_consult_time, qr_payload, status, created_at, updated_at
            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, 'Booked', %s, %s)
            """,
            (appt_id, next_token, booking_code, patient_id, payload.doctor_id, payload.hospital_id, payload.appointment_date, rep_time, payload.slot_time, qr_payload, now, now),
        )

        row = conn.execute(
            """
            SELECT a.*, d.full_name AS doctor_name, d.qualification, d.specialization, d.nmc_reg_no, d.consultation_fee,
                   d.morning_hours, d.evening_hours,
                   h.name AS hospital_name, h.address AS hospital_address, h.phone AS hospital_phone, h.city, h.district
            FROM appointments a
            JOIN doctors d ON d.id = a.doctor_id
            JOIN hospitals h ON h.id = a.hospital_id
            WHERE a.id = %s
            """,
            (appt_id,),
        ).fetchone()

    return True, _enrich_token_row(row), f"Appointment confirmed! Booking ID: {booking_code} | Token #{next_token:02d}", 201


def get_patient_appointments_list(patient_id: int) -> List[Dict[str, Any]]:
    with get_db_connection() as conn:
        rows = conn.execute(
            """
            SELECT a.*, d.full_name AS doctor_name, d.qualification, d.specialization, d.nmc_reg_no,
                   d.consultation_fee, d.consultation_duration_mins, d.morning_hours, d.evening_hours,
                   h.name AS hospital_name, h.address AS hospital_address, h.phone AS hospital_phone,
                   h.city, h.district, h.state,
                   t.reporting_time, t.estimated_consult_time, t.qr_payload
            FROM appointments a
            JOIN doctors d ON d.id = a.doctor_id
            JOIN hospitals h ON h.id = a.hospital_id
            LEFT JOIN tokens t ON t.appointment_id = a.id
            WHERE a.patient_id = %s
            ORDER BY a.appointment_date DESC, a.token_number DESC
            """,
            (patient_id,),
        ).fetchall()
    return [_enrich_token_row(r) for r in rows]


def cancel_patient_appointment(appointment_id: int, patient_id: int) -> Tuple[bool, str, int]:
    now = datetime.now().isoformat()
    with db_transaction() as conn:
        appt = conn.execute(
            "SELECT * FROM appointments WHERE id = %s AND patient_id = %s FOR UPDATE",
            (appointment_id, patient_id),
        ).fetchone()
        if not appt:
            return False, "Appointment not found.", 404
        if appt["status"] in ("Completed", "Cancelled"):
            return False, f"Cannot cancel an appointment with status '{appt['status']}'.", 409
        conn.execute(
            "UPDATE appointments SET status = 'Cancelled', updated_at = %s WHERE id = %s",
            (now, appointment_id),
        )
        conn.execute("UPDATE tokens SET status = 'Cancelled', updated_at = %s WHERE appointment_id = %s", (now, appointment_id))
        conn.execute(
            "UPDATE appointment_slots SET status = 'Available', updated_at = %s WHERE doctor_id = %s AND slot_date = %s AND slot_time = %s",
            (now, int(appt["doctor_id"]), appt["appointment_date"], appt["slot_time"]),
        )
        conn.execute(
            "INSERT INTO notifications(user_id, event_type, title, message, is_read, created_at) VALUES (%s, 'cancelled', %s, %s, 0, %s)",
            (
                patient_id,
                "Appointment Cancelled",
                f"Booking {appt['booking_code']} on {appt['appointment_date']} at {appt['slot_time']} has been cancelled and the slot released.",
                now,
            ),
        )
    return True, "Appointment cancelled and time slot released.", 200


def reschedule_patient_appointment(appointment_id: int, patient_id: int, payload: RescheduleAppointmentSchema) -> Tuple[bool, str, int]:
    now = datetime.now().isoformat()
    with db_transaction() as conn:
        appt = conn.execute(
            "SELECT * FROM appointments WHERE id = %s AND patient_id = %s FOR UPDATE",
            (appointment_id, patient_id),
        ).fetchone()
        if not appt:
            return False, "Appointment not found.", 404
        if appt["status"] in ("Completed", "Cancelled"):
            return False, f"Cannot reschedule an appointment with status '{appt['status']}'.", 409
        did = int(appt["doctor_id"])
        doc = conn.execute("SELECT * FROM doctors WHERE id = %s FOR UPDATE", (did,)).fetchone()
        if not doc:
            return False, "Doctor not found.", 404

        works, works_msg = _doctor_works_on_date(doc, payload.new_date)
        if not works:
            return False, works_msg, 400

        blocked = conn.execute(
            "SELECT reason FROM blocked_slots WHERE doctor_id = %s AND blocked_date = %s AND (slot_time = 'ALL_DAY' OR slot_time = %s)",
            (did, payload.new_date, payload.new_slot),
        ).fetchone()
        if blocked:
            return False, f"Requested slot is blocked ({blocked.get('reason', 'Unavailable')}).", 409

        conflict = conn.execute(
            """
            SELECT id FROM appointments
            WHERE doctor_id = %s AND appointment_date = %s AND slot_time = %s AND status != 'Cancelled' AND id != %s
            FOR UPDATE
            """,
            (did, payload.new_date, payload.new_slot, appointment_id),
        ).fetchone()
        if conflict:
            return False, "Selected slot is already taken.", 409

        new_tok = int(appt["token_number"])
        if payload.new_date != appt["appointment_date"]:
            m = conn.execute(
                "SELECT COALESCE(MAX(token_number), 0) AS mx FROM appointments WHERE doctor_id = %s AND appointment_date = %s",
                (did, payload.new_date),
            ).fetchone()["mx"]
            new_tok = int(m) + 1

        # Release old slot, claim new slot
        conn.execute(
            "UPDATE appointment_slots SET status = 'Available', updated_at = %s WHERE doctor_id = %s AND slot_date = %s AND slot_time = %s",
            (now, did, appt["appointment_date"], appt["slot_time"]),
        )
        ex_new = conn.execute(
            "SELECT id FROM appointment_slots WHERE doctor_id = %s AND slot_date = %s AND slot_time = %s",
            (did, payload.new_date, payload.new_slot),
        ).fetchone()
        if ex_new:
            conn.execute("UPDATE appointment_slots SET status = 'Booked', updated_at = %s WHERE id = %s", (now, int(ex_new["id"])))
        else:
            conn.execute(
                "INSERT INTO appointment_slots(doctor_id, slot_date, slot_time, status, updated_at) VALUES (%s, %s, %s, 'Booked', %s)",
                (did, payload.new_date, payload.new_slot, now),
            )

        conn.execute(
            "UPDATE appointments SET appointment_date=%s, slot_time=%s, token_number=%s, status='Booked', updated_at=%s WHERE id=%s",
            (payload.new_date, payload.new_slot, new_tok, now, appointment_id),
        )
    return True, f"Rescheduled to {payload.new_date} at {payload.new_slot} (Token #{new_tok:02d}).", 200


def get_opd_queue_status(doctor_id: int, appt_date: str, patient_token: Optional[int] = None) -> Dict[str, Any]:
    with get_db_connection() as conn:
        doc = conn.execute(
            "SELECT consultation_duration_mins, full_name, queue_paused FROM doctors WHERE id = %s",
            (doctor_id,),
        ).fetchone()
        rows = conn.execute(
            """
            SELECT id, token_number, status, slot_time, checked_in_at, created_at, updated_at
            FROM appointments
            WHERE doctor_id = %s AND appointment_date = %s
            ORDER BY token_number ASC
            """,
            (doctor_id, appt_date),
        ).fetchall()

    avg_dur = max(5, int((doc or {}).get("consultation_duration_mins") or 15))
    active = [r for r in rows if r["status"] != "Cancelled"]
    in_c = [r for r in active if r["status"] == "In Consultation"]
    checked_in = [r for r in active if r["status"] == "Checked-In"]
    booked = [r for r in active if r["status"] == "Booked"]
    completed = [r for r in active if r["status"] == "Completed"]
    cancelled = [r for r in rows if r["status"] == "Cancelled"]

    current_tok = int(in_c[-1]["token_number"]) if in_c else (int(completed[-1]["token_number"]) if completed else 0)
    waiting_pool = sorted(checked_in + booked, key=lambda r: int(r["token_number"]))
    next_tok = int(waiting_pool[0]["token_number"]) if waiting_pool else 0

    patients_ahead = 0
    est_wait = 0
    if patient_token is not None:
        patients_ahead = sum(1 for r in active if r["status"] in ("Booked", "Checked-In") and int(r["token_number"]) < int(patient_token))
        if current_tok == int(patient_token) and in_c:
            patients_ahead = 0
        est_wait = max(0, patients_ahead * avg_dur)
    else:
        est_wait = max(0, len(waiting_pool) * avg_dur)

    return {
        "doctor_name": (doc or {}).get("full_name", "Doctor"),
        "date": appt_date,
        "queue_paused": bool((doc or {}).get("queue_paused")),
        "avg_consult_mins": avg_dur,
        "total_appointments": len(rows),
        "total_tokens": len(active),
        "checked_in_count": len(checked_in),
        "waiting_count": len(waiting_pool),
        "in_consultation_count": len(in_c),
        "completed_count": len(completed),
        "cancelled_count": len(cancelled),
        "current_token": current_tok,
        "next_token": next_tok,
        "patients_ahead": patients_ahead,
        "estimated_wait_mins": est_wait,
        "progress_pct": round((len(completed) / len(active)) * 100) if active else 0,
    }


def get_public_live_queues(state: Optional[str] = None, district: Optional[str] = None, queue_date: Optional[str] = None) -> List[Dict[str, Any]]:
    qdate = queue_date or date.today().isoformat()
    docs = list_doctors(state=state, district=district)
    summaries: List[Dict[str, Any]] = []
    for d in docs[:25]:
        q = get_opd_queue_status(int(d["id"]), qdate)
        summaries.append({**d, **q})
    return summaries


def advance_queue(doctor_id: int, appt_date: str) -> Tuple[bool, str]:
    now = datetime.now().isoformat()
    with db_transaction() as conn:
        doc = conn.execute("SELECT queue_paused FROM doctors WHERE id = %s FOR UPDATE", (doctor_id,)).fetchone()
        if not doc:
            return False, "Doctor not found."
        if doc.get("queue_paused"):
            return False, "OPD queue is currently paused. Resume queue before calling next token."
        conn.execute(
            "UPDATE appointments SET status = 'Completed', updated_at = %s WHERE doctor_id = %s AND appointment_date = %s AND status = 'In Consultation'",
            (now, doctor_id, appt_date),
        )
        conn.execute(
            "UPDATE tokens SET status = 'Completed', updated_at = %s WHERE doctor_id = %s AND appointment_date = %s AND status = 'In Consultation'",
            (now, doctor_id, appt_date),
        )
        nxt = conn.execute(
            """
            SELECT id, patient_id, token_number, booking_code FROM appointments
            WHERE doctor_id = %s AND appointment_date = %s AND status IN ('Checked-In', 'Booked')
            ORDER BY CASE WHEN status = 'Checked-In' THEN 0 ELSE 1 END, token_number ASC
            LIMIT 1
            """,
            (doctor_id, appt_date),
        ).fetchone()
        if not nxt:
            return True, "Active consultation completed. No waiting patients remain."
        conn.execute(
            "UPDATE appointments SET status = 'In Consultation', updated_at = %s WHERE id = %s",
            (now, int(nxt["id"])),
        )
        conn.execute("UPDATE tokens SET status = 'In Consultation', updated_at = %s WHERE appointment_id = %s", (now, int(nxt["id"])))
        conn.execute("UPDATE doctors SET current_token = %s WHERE id = %s", (int(nxt["token_number"]), doctor_id))
        conn.execute(
            "INSERT INTO notifications(user_id, event_type, title, message, is_read, created_at) VALUES (%s, 'queue_called', %s, %s, 0, %s)",
            (
                int(nxt["patient_id"]),
                f"Your Token #{int(nxt['token_number']):02d} is Now Being Called",
                f"Please proceed to the consultation room for booking {nxt['booking_code']}.",
                now,
            ),
        )
    return True, f"Now serving Token #{int(nxt['token_number']):02d}."


def update_appointment_status_tx(appointment_id: int, new_status: str, actor: Dict[str, Any]) -> Tuple[bool, str, int]:
    if new_status not in ALLOWED_APPT_STATUSES:
        return False, "Invalid appointment status.", 400
    now = datetime.now().isoformat()
    with db_transaction() as conn:
        appt = conn.execute("SELECT * FROM appointments WHERE id = %s FOR UPDATE", (appointment_id,)).fetchone()
        if not appt:
            return False, "Appointment not found.", 404
        role = (actor.get("role") or "").lower()
        if role == "patient":
            if int(appt["patient_id"]) != int(actor["id"]) or new_status not in ("Checked-In", "Cancelled"):
                return False, "Patients can only check-in or cancel their own bookings.", 403
        elif role in ("hospital", "doctor"):
            if actor.get("hospital_id") and int(appt["hospital_id"]) != int(actor["hospital_id"]):
                return False, "Cannot modify appointments belonging to another hospital.", 403
        conn.execute(
            "UPDATE appointments SET status = %s, checked_in_at = CASE WHEN %s = 'Checked-In' THEN %s ELSE checked_in_at END, updated_at = %s WHERE id = %s",
            (new_status, new_status, now, now, appointment_id),
        )
        conn.execute(
            "UPDATE tokens SET status = %s, updated_at = %s WHERE appointment_id = %s",
            (new_status, now, appointment_id),
        )
        if new_status == "Cancelled":
            conn.execute(
                "UPDATE appointment_slots SET status = 'Available', updated_at = %s WHERE doctor_id = %s AND slot_date = %s AND slot_time = %s",
                (now, int(appt["doctor_id"]), appt["appointment_date"], appt["slot_time"]),
            )
    return True, f"Appointment status updated to {new_status}.", 200


def sync_upcoming_appointment_reminders(patient_id: int) -> None:
    """Create in-app reminder notifications for today's or tomorrow's upcoming appointments idempotently."""
    today_s = date.today().isoformat()
    tomorrow_s = (date.today() + timedelta(days=1)).isoformat()
    now = datetime.now().isoformat()
    try:
        with get_db_connection() as conn:
            upcoming = conn.execute(
                """
                SELECT a.booking_code, a.appointment_date, a.slot_time, a.token_number, d.full_name AS doctor_name, h.name AS hospital_name
                FROM appointments a
                JOIN doctors d ON d.id = a.doctor_id
                JOIN hospitals h ON h.id = a.hospital_id
                WHERE a.patient_id = %s AND a.appointment_date IN (%s, %s) AND a.status IN ('Booked', 'Checked-In')
                """,
                (patient_id, today_s, tomorrow_s),
            ).fetchall()
            for u in upcoming:
                title = f"Appointment Reminder ({u['booking_code']})"
                exists = conn.execute(
                    "SELECT id FROM notifications WHERE user_id = %s AND event_type = 'reminder' AND title = %s",
                    (patient_id, title),
                ).fetchone()
                if not exists:
                    rep_t = _compute_reporting_time(u["slot_time"])
                    conn.execute(
                        "INSERT INTO notifications(user_id, event_type, title, message, is_read, created_at) VALUES (%s, 'reminder', %s, %s, 0, %s)",
                        (
                            patient_id,
                            title,
                            f"Upcoming visit with {u['doctor_name']} at {u['hospital_name']} on {u['appointment_date']} (Token #{int(u['token_number']):02d}, Report by {rep_t}).",
                            now,
                        ),
                    )
    except Exception as exc:
        logger.warning("sync_upcoming_appointment_reminders skipped: %s", exc)
