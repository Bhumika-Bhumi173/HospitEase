"""SQLite database layer for HospitEase.

All database calls are wrapped in `try/except` blocks and return friendly
error messages instead of raising unhandled exceptions to the UI.
Privacy rules (such as patient-only record isolation and consent-gated doctor
access) are enforced directly in the data access layer.
"""

from __future__ import annotations

import json
import sqlite3
from contextlib import contextmanager
from datetime import date, datetime
from pathlib import Path
from typing import Any, Dict, Generator, List, Optional, Tuple

from config import DB_PATH, ensure_directories


class DatabaseError(Exception):
    """Friendly wrapper for SQLite operational failures."""


@contextmanager
def get_connection() -> Generator[sqlite3.Connection, None, None]:
    """Yield a configured SQLite connection with row_factory and foreign keys."""
    ensure_directories()
    conn = sqlite3.connect(str(DB_PATH), timeout=15.0, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    try:
        conn.execute("PRAGMA foreign_keys = ON;")
        conn.execute("PRAGMA journal_mode = WAL;")
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db() -> Tuple[bool, str]:
    """Create all required tables and indexes if they do not exist."""
    schema_sql = """
    CREATE TABLE IF NOT EXISTS patients (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        email TEXT UNIQUE NOT NULL,
        phone TEXT NOT NULL,
        password_hash TEXT NOT NULL,
        age INTEGER DEFAULT 30,
        gender TEXT DEFAULT 'Prefer not to say',
        blood_group TEXT DEFAULT 'O+',
        allergies TEXT DEFAULT 'None reported',
        medical_history TEXT DEFAULT '',
        state TEXT DEFAULT 'Karnataka',
        district TEXT DEFAULT 'Ballari',
        abha_id TEXT DEFAULT '',
        abha_address TEXT DEFAULT '',
        abha_verified INTEGER DEFAULT 0,
        preferred_lang TEXT DEFAULT 'en',
        created_at TEXT DEFAULT CURRENT_TIMESTAMP
    );

    CREATE TABLE IF NOT EXISTS hospitals (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        hospital_type TEXT DEFAULT 'Multi-Specialty Hospital',
        state TEXT NOT NULL,
        district TEXT NOT NULL,
        city TEXT NOT NULL,
        address TEXT NOT NULL,
        phone TEXT DEFAULT '',
        emergency_phone TEXT DEFAULT '108',
        email TEXT DEFAULT '',
        lat REAL DEFAULT 15.1394,
        lon REAL DEFAULT 76.9214,
        facilities TEXT DEFAULT 'OPD, Emergency, Pharmacy, Lab',
        specialties TEXT DEFAULT 'General Medicine',
        ab_pmjay_empanelled INTEGER DEFAULT 1,
        emergency_24x7 INTEGER DEFAULT 1,
        total_beds INTEGER DEFAULT 100,
        general_beds_avail INTEGER DEFAULT 24,
        icu_beds_avail INTEGER DEFAULT 6,
        oxygen_beds_avail INTEGER DEFAULT 12,
        source TEXT DEFAULT 'verified_directory',
        place_id TEXT DEFAULT '',
        updated_at TEXT DEFAULT CURRENT_TIMESTAMP
    );

    CREATE TABLE IF NOT EXISTS doctors (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        email TEXT UNIQUE NOT NULL,
        phone TEXT DEFAULT '',
        password_hash TEXT NOT NULL,
        hospital_id INTEGER NOT NULL,
        specialization TEXT NOT NULL,
        qualification TEXT DEFAULT 'MBBS, MD',
        reg_number TEXT DEFAULT 'NMC-REG-0001',
        experience_years INTEGER DEFAULT 8,
        languages TEXT DEFAULT 'English, Kannada, Telugu',
        consultation_fee INTEGER DEFAULT 300,
        avg_duration_mins INTEGER DEFAULT 15,
        available_days TEXT DEFAULT 'Mon,Tue,Wed,Thu,Fri,Sat',
        start_time TEXT DEFAULT '09:00',
        end_time TEXT DEFAULT '17:00',
        max_tokens_per_day INTEGER DEFAULT 25,
        is_available INTEGER DEFAULT 1,
        bio TEXT DEFAULT '',
        created_at TEXT DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (hospital_id) REFERENCES hospitals(id) ON DELETE CASCADE
    );

    CREATE TABLE IF NOT EXISTS appointments (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        booking_code TEXT UNIQUE NOT NULL,
        token_number TEXT NOT NULL,
        token_num_int INTEGER NOT NULL,
        patient_id INTEGER NOT NULL,
        doctor_id INTEGER NOT NULL,
        hospital_id INTEGER NOT NULL,
        appt_date TEXT NOT NULL,
        time_slot TEXT NOT NULL,
        est_wait_mins INTEGER DEFAULT 15,
        est_duration_mins INTEGER DEFAULT 15,
        visit_duration_mins INTEGER DEFAULT 30,
        reason TEXT DEFAULT 'General Consultation',
        share_records INTEGER DEFAULT 0,
        abha_shared INTEGER DEFAULT 0,
        status TEXT DEFAULT 'Confirmed',
        queue_status TEXT DEFAULT 'Waiting',
        created_at TEXT DEFAULT CURRENT_TIMESTAMP,
        updated_at TEXT DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (patient_id) REFERENCES patients(id) ON DELETE CASCADE,
        FOREIGN KEY (doctor_id) REFERENCES doctors(id) ON DELETE CASCADE,
        FOREIGN KEY (hospital_id) REFERENCES hospitals(id) ON DELETE CASCADE
    );

    CREATE TABLE IF NOT EXISTS prescriptions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        prescription_code TEXT UNIQUE NOT NULL,
        appointment_id INTEGER NOT NULL,
        patient_id INTEGER NOT NULL,
        doctor_id INTEGER NOT NULL,
        hospital_id INTEGER NOT NULL,
        diagnosis TEXT NOT NULL,
        vitals_json TEXT DEFAULT '{}',
        medicines_json TEXT NOT NULL,
        instructions TEXT DEFAULT '',
        simple_explanation TEXT DEFAULT '',
        follow_up_date TEXT DEFAULT '',
        created_at TEXT DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (appointment_id) REFERENCES appointments(id) ON DELETE CASCADE,
        FOREIGN KEY (patient_id) REFERENCES patients(id) ON DELETE CASCADE,
        FOREIGN KEY (doctor_id) REFERENCES doctors(id) ON DELETE CASCADE,
        FOREIGN KEY (hospital_id) REFERENCES hospitals(id) ON DELETE CASCADE
    );

    CREATE TABLE IF NOT EXISTS medical_records (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        patient_id INTEGER NOT NULL,
        title TEXT NOT NULL,
        record_type TEXT NOT NULL,
        record_date TEXT NOT NULL,
        notes TEXT DEFAULT '',
        file_name TEXT NOT NULL,
        mime_type TEXT NOT NULL,
        file_size INTEGER NOT NULL,
        file_path TEXT NOT NULL,
        sha256 TEXT DEFAULT '',
        created_at TEXT DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (patient_id) REFERENCES patients(id) ON DELETE CASCADE
    );

    CREATE TABLE IF NOT EXISTS medicine_schedules (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        patient_id INTEGER NOT NULL,
        prescription_id INTEGER,
        medicine_name TEXT NOT NULL,
        dosage TEXT NOT NULL,
        purpose TEXT DEFAULT '',
        timing_slots TEXT NOT NULL,
        meal_instruction TEXT DEFAULT 'After Food',
        start_date TEXT NOT NULL,
        end_date TEXT NOT NULL,
        active INTEGER DEFAULT 1,
        created_at TEXT DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (patient_id) REFERENCES patients(id) ON DELETE CASCADE
    );

    CREATE TABLE IF NOT EXISTS medicine_logs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        schedule_id INTEGER NOT NULL,
        patient_id INTEGER NOT NULL,
        log_date TEXT NOT NULL,
        timing_slot TEXT NOT NULL,
        status TEXT NOT NULL,
        logged_at TEXT DEFAULT CURRENT_TIMESTAMP,
        UNIQUE(schedule_id, log_date, timing_slot),
        FOREIGN KEY (schedule_id) REFERENCES medicine_schedules(id) ON DELETE CASCADE,
        FOREIGN KEY (patient_id) REFERENCES patients(id) ON DELETE CASCADE
    );

    CREATE TABLE IF NOT EXISTS notifications (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_role TEXT NOT NULL,
        user_id INTEGER NOT NULL,
        title TEXT NOT NULL,
        message TEXT NOT NULL,
        notif_type TEXT DEFAULT 'info',
        is_read INTEGER DEFAULT 0,
        created_at TEXT DEFAULT CURRENT_TIMESTAMP
    );

    CREATE INDEX IF NOT EXISTS idx_hospitals_loc ON hospitals(state, district);
    CREATE INDEX IF NOT EXISTS idx_doctors_hosp ON doctors(hospital_id);
    CREATE INDEX IF NOT EXISTS idx_appt_doc_date ON appointments(doctor_id, appt_date);
    CREATE INDEX IF NOT EXISTS idx_appt_patient ON appointments(patient_id);
    CREATE INDEX IF NOT EXISTS idx_records_patient ON medical_records(patient_id);
    """
    try:
        with get_connection() as conn:
            conn.executescript(schema_sql)
        return True, "Database initialized."
    except Exception as exc:
        return False, f"Could not initialize the database safely: {exc}"


# ---------------------------------------------------------------------------
# Generic query helpers
# ---------------------------------------------------------------------------

def _rows_to_dicts(rows: List[sqlite3.Row]) -> List[Dict[str, Any]]:
    return [dict(r) for r in rows]


# ---------------------------------------------------------------------------
# Patient operations
# ---------------------------------------------------------------------------

def create_patient(data: Dict[str, Any]) -> Tuple[bool, Any]:
    try:
        with get_connection() as conn:
            cur = conn.execute(
                """
                INSERT INTO patients (
                    name, email, phone, password_hash, age, gender, blood_group,
                    allergies, medical_history, state, district, abha_id,
                    abha_address, abha_verified, preferred_lang
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    data["name"],
                    data["email"].lower().strip(),
                    data["phone"].strip(),
                    data["password_hash"],
                    int(data.get("age", 30)),
                    data.get("gender", "Prefer not to say"),
                    data.get("blood_group", "O+"),
                    data.get("allergies", "None reported"),
                    data.get("medical_history", ""),
                    data.get("state", "Karnataka"),
                    data.get("district", "Ballari"),
                    data.get("abha_id", ""),
                    data.get("abha_address", ""),
                    int(data.get("abha_verified", 0)),
                    data.get("preferred_lang", "en"),
                ),
            )
            return True, cur.lastrowid
    except sqlite3.IntegrityError:
        return False, "An account with this email already exists. Please log in instead."
    except Exception as exc:
        return False, f"Unable to create patient account right now: {exc}"


def get_patient_by_email(email: str) -> Tuple[bool, Optional[Dict[str, Any]]]:
    try:
        with get_connection() as conn:
            row = conn.execute(
                "SELECT * FROM patients WHERE lower(email) = lower(?)",
                (email.strip(),),
            ).fetchone()
            return True, dict(row) if row else None
    except Exception as exc:
        return False, None


def get_patient_by_id(patient_id: int) -> Optional[Dict[str, Any]]:
    try:
        with get_connection() as conn:
            row = conn.execute("SELECT * FROM patients WHERE id = ?", (patient_id,)).fetchone()
            return dict(row) if row else None
    except Exception:
        return None


def update_patient_profile(patient_id: int, updates: Dict[str, Any]) -> Tuple[bool, str]:
    allowed = {
        "name", "phone", "age", "gender", "blood_group", "allergies",
        "medical_history", "state", "district", "abha_id", "abha_address",
        "abha_verified", "preferred_lang",
    }
    filtered = {k: v for k, v in updates.items() if k in allowed}
    if not filtered:
        return False, "No valid profile fields supplied."
    set_clause = ", ".join(f"{k} = ?" for k in filtered)
    values = list(filtered.values()) + [patient_id]
    try:
        with get_connection() as conn:
            conn.execute(f"UPDATE patients SET {set_clause} WHERE id = ?", values)
        return True, "Profile updated successfully."
    except Exception as exc:
        return False, f"Failed to update profile: {exc}"


# ---------------------------------------------------------------------------
# Hospital & Doctor operations
# ---------------------------------------------------------------------------

def upsert_hospital(data: Dict[str, Any]) -> Tuple[bool, Any]:
    try:
        with get_connection() as conn:
            place_id = (data.get("place_id") or "").strip()
            existing = None
            if place_id:
                existing = conn.execute(
                    "SELECT id FROM hospitals WHERE place_id = ?", (place_id,)
                ).fetchone()
            if not existing:
                existing = conn.execute(
                    "SELECT id FROM hospitals WHERE lower(name) = lower(?) AND lower(district) = lower(?)",
                    (data["name"].strip(), data["district"].strip()),
                ).fetchone()
            if existing:
                return True, existing["id"]
            cur = conn.execute(
                """
                INSERT INTO hospitals (
                    name, hospital_type, state, district, city, address, phone,
                    emergency_phone, email, lat, lon, facilities, specialties,
                    ab_pmjay_empanelled, emergency_24x7, total_beds,
                    general_beds_avail, icu_beds_avail, oxygen_beds_avail,
                    source, place_id
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    data["name"].strip(),
                    data.get("hospital_type", "Multi-Specialty Hospital"),
                    data["state"].strip(),
                    data["district"].strip(),
                    data.get("city", data["district"]).strip(),
                    data.get("address", f"{data['district']}, {data['state']}"),
                    data.get("phone", "+91-8392-272000"),
                    data.get("emergency_phone", "108"),
                    data.get("email", ""),
                    float(data.get("lat", 15.1394)),
                    float(data.get("lon", 76.9214)),
                    data.get("facilities", "OPD, Emergency, Pharmacy, Diagnostics"),
                    data.get("specialties", "General Medicine, Pediatrics, Orthopedics"),
                    int(data.get("ab_pmjay_empanelled", 1)),
                    int(data.get("emergency_24x7", 1)),
                    int(data.get("total_beds", 120)),
                    int(data.get("general_beds_avail", 28)),
                    int(data.get("icu_beds_avail", 6)),
                    int(data.get("oxygen_beds_avail", 14)),
                    data.get("source", "verified_directory"),
                    place_id,
                ),
            )
            return True, cur.lastrowid
    except Exception as exc:
        return False, f"Could not save hospital details: {exc}"


def get_hospitals_by_location(state: str = "", district: str = "", city: str = "") -> Tuple[bool, List[Dict[str, Any]]]:
    try:
        with get_connection() as conn:
            query = "SELECT * FROM hospitals WHERE 1=1"
            params: List[Any] = []
            if state:
                query += " AND lower(state) = lower(?)"
                params.append(state.strip())
            if district:
                query += " AND (lower(district) = lower(?) OR lower(city) = lower(?))"
                params.extend([district.strip(), district.strip()])
            if city and city.lower() != district.lower():
                query += " AND (lower(city) LIKE lower(?) OR lower(address) LIKE lower(?))"
                params.extend([f"%{city.strip()}%", f"%{city.strip()}%"])
            query += " ORDER BY ab_pmjay_empanelled DESC, emergency_24x7 DESC, name ASC"
            rows = conn.execute(query, params).fetchall()
            return True, _rows_to_dicts(rows)
    except Exception as exc:
        return False, []


def get_all_hospitals() -> List[Dict[str, Any]]:
    try:
        with get_connection() as conn:
            rows = conn.execute("SELECT * FROM hospitals ORDER BY state, district, name").fetchall()
            return _rows_to_dicts(rows)
    except Exception:
        return []


def get_hospital_by_id(hospital_id: int) -> Optional[Dict[str, Any]]:
    try:
        with get_connection() as conn:
            row = conn.execute("SELECT * FROM hospitals WHERE id = ?", (hospital_id,)).fetchone()
            return dict(row) if row else None
    except Exception:
        return None


def update_hospital_beds(
    hospital_id: int,
    general_avail: int,
    icu_avail: int,
    oxygen_avail: int,
    total_beds: Optional[int] = None,
) -> Tuple[bool, str]:
    try:
        with get_connection() as conn:
            if total_beds is not None:
                conn.execute(
                    """
                    UPDATE hospitals
                    SET total_beds = ?, general_beds_avail = ?, icu_beds_avail = ?,
                        oxygen_beds_avail = ?, updated_at = CURRENT_TIMESTAMP
                    WHERE id = ?
                    """,
                    (total_beds, general_avail, icu_avail, oxygen_avail, hospital_id),
                )
            else:
                conn.execute(
                    """
                    UPDATE hospitals
                    SET general_beds_avail = ?, icu_beds_avail = ?,
                        oxygen_beds_avail = ?, updated_at = CURRENT_TIMESTAMP
                    WHERE id = ?
                    """,
                    (general_avail, icu_avail, oxygen_avail, hospital_id),
                )
        return True, "Hospital bed availability updated."
    except Exception as exc:
        return False, f"Could not update hospital beds: {exc}"


def create_doctor(data: Dict[str, Any]) -> Tuple[bool, Any]:
    try:
        with get_connection() as conn:
            cur = conn.execute(
                """
                INSERT INTO doctors (
                    name, email, phone, password_hash, hospital_id, specialization,
                    qualification, reg_number, experience_years, languages,
                    consultation_fee, avg_duration_mins, available_days,
                    start_time, end_time, max_tokens_per_day, is_available, bio
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    data["name"].strip(),
                    data["email"].lower().strip(),
                    data.get("phone", ""),
                    data["password_hash"],
                    int(data["hospital_id"]),
                    data["specialization"],
                    data.get("qualification", "MBBS, MD"),
                    data.get("reg_number", "NMC-2024-8821"),
                    int(data.get("experience_years", 8)),
                    data.get("languages", "English, Kannada, Telugu"),
                    int(data.get("consultation_fee", 300)),
                    int(data.get("avg_duration_mins", 15)),
                    data.get("available_days", "Mon,Tue,Wed,Thu,Fri,Sat"),
                    data.get("start_time", "09:00"),
                    data.get("end_time", "17:00"),
                    int(data.get("max_tokens_per_day", 25)),
                    int(data.get("is_available", 1)),
                    data.get("bio", ""),
                ),
            )
            return True, cur.lastrowid
    except sqlite3.IntegrityError:
        return False, "A doctor account with this email already exists."
    except Exception as exc:
        return False, f"Failed to create doctor account: {exc}"


def get_doctor_by_email(email: str) -> Tuple[bool, Optional[Dict[str, Any]]]:
    try:
        with get_connection() as conn:
            row = conn.execute(
                """
                SELECT d.*, h.name AS hospital_name, h.district AS hospital_district,
                       h.state AS hospital_state, h.address AS hospital_address,
                       h.phone AS hospital_phone, h.ab_pmjay_empanelled
                FROM doctors d
                JOIN hospitals h ON h.id = d.hospital_id
                WHERE lower(d.email) = lower(?)
                """,
                (email.strip(),),
            ).fetchone()
            return True, dict(row) if row else None
    except Exception:
        return False, None


def get_doctor_by_id(doctor_id: int) -> Optional[Dict[str, Any]]:
    try:
        with get_connection() as conn:
            row = conn.execute(
                """
                SELECT d.*, h.name AS hospital_name, h.district AS hospital_district,
                       h.state AS hospital_state, h.address AS hospital_address,
                       h.phone AS hospital_phone, h.ab_pmjay_empanelled
                FROM doctors d
                JOIN hospitals h ON h.id = d.hospital_id
                WHERE d.id = ?
                """,
                (doctor_id,),
            ).fetchone()
            return dict(row) if row else None
    except Exception:
        return None


def get_doctors_for_hospital(hospital_id: int) -> List[Dict[str, Any]]:
    try:
        with get_connection() as conn:
            rows = conn.execute(
                """
                SELECT d.*, h.name AS hospital_name, h.city AS hospital_city,
                       h.district AS hospital_district, h.state AS hospital_state
                FROM doctors d
                JOIN hospitals h ON h.id = d.hospital_id
                WHERE d.hospital_id = ?
                ORDER BY d.is_available DESC, d.name ASC
                """,
                (hospital_id,),
            ).fetchall()
            return _rows_to_dicts(rows)
    except Exception:
        return []


def get_doctors_by_location(
    state: str = "",
    district: str = "",
    specialization: str = "",
) -> List[Dict[str, Any]]:
    try:
        with get_connection() as conn:
            query = """
                SELECT d.*, h.name AS hospital_name, h.hospital_type,
                       h.city AS hospital_city, h.district AS hospital_district,
                       h.state AS hospital_state, h.address AS hospital_address,
                       h.ab_pmjay_empanelled, h.emergency_24x7
                FROM doctors d
                JOIN hospitals h ON h.id = d.hospital_id
                WHERE 1=1
            """
            params: List[Any] = []
            if state:
                query += " AND lower(h.state) = lower(?)"
                params.append(state.strip())
            if district:
                query += " AND (lower(h.district) = lower(?) OR lower(h.city) = lower(?))"
                params.extend([district.strip(), district.strip()])
            if specialization and specialization != "All":
                query += " AND lower(d.specialization) = lower(?)"
                params.append(specialization.strip())
            query += " ORDER BY d.is_available DESC, d.experience_years DESC"
            rows = conn.execute(query, params).fetchall()
            return _rows_to_dicts(rows)
    except Exception:
        return []


def update_doctor_availability(
    doctor_id: int,
    is_available: int,
    available_days: str,
    start_time: str,
    end_time: str,
    avg_duration_mins: int,
    max_tokens_per_day: int,
) -> Tuple[bool, str]:
    try:
        with get_connection() as conn:
            conn.execute(
                """
                UPDATE doctors
                SET is_available = ?, available_days = ?, start_time = ?,
                    end_time = ?, avg_duration_mins = ?, max_tokens_per_day = ?
                WHERE id = ?
                """,
                (
                    int(is_available),
                    available_days,
                    start_time,
                    end_time,
                    int(avg_duration_mins),
                    int(max_tokens_per_day),
                    doctor_id,
                ),
            )
        return True, "Doctor availability and OPD slot settings updated."
    except Exception as exc:
        return False, f"Could not update availability: {exc}"


# ---------------------------------------------------------------------------
# Appointment & Live OPD Queue operations
# ---------------------------------------------------------------------------

def get_booked_slots(doctor_id: int, appt_date: str) -> List[str]:
    try:
        with get_connection() as conn:
            rows = conn.execute(
                """
                SELECT time_slot FROM appointments
                WHERE doctor_id = ? AND appt_date = ? AND status != 'Cancelled'
                """,
                (doctor_id, appt_date),
            ).fetchall()
            return [r["time_slot"] for r in rows]
    except Exception:
        return []


def book_appointment(data: Dict[str, Any]) -> Tuple[bool, Any]:
    """Book an appointment atomically, assigning sequential OPD token & wait estimate."""
    try:
        with get_connection() as conn:
            doc = conn.execute(
                "SELECT * FROM doctors WHERE id = ?", (data["doctor_id"],)
            ).fetchone()
            if not doc:
                return False, "Selected doctor could not be found."
            if not doc["is_available"]:
                return False, "This doctor is currently marked unavailable. Please choose another doctor or date."

            # Prevent double-booking of the exact slot
            conflict = conn.execute(
                """
                SELECT id FROM appointments
                WHERE doctor_id = ? AND appt_date = ? AND time_slot = ? AND status != 'Cancelled'
                """,
                (data["doctor_id"], data["appt_date"], data["time_slot"]),
            ).fetchone()
            if conflict:
                return False, "This time slot was just booked. Please pick another available slot."

            # Sequential token calculation for doctor + date
            max_row = conn.execute(
                """
                SELECT COALESCE(MAX(token_num_int), 0) AS max_tok,
                       SUM(CASE WHEN queue_status IN ('Waiting', 'In Consultation') THEN 1 ELSE 0 END) AS active_q
                FROM appointments
                WHERE doctor_id = ? AND appt_date = ? AND status != 'Cancelled'
                """,
                (data["doctor_id"], data["appt_date"]),
            ).fetchone()

            next_num = int(max_row["max_tok"] or 0) + 1
            if next_num > int(doc["max_tokens_per_day"]):
                return False, f"All {doc['max_tokens_per_day']} OPD tokens for this date are full."

            token_number = f"TKN-{next_num:03d}"
            active_ahead = int(max_row["active_q"] or 0)
            avg_dur = int(doc["avg_duration_mins"] or 15)
            est_wait = active_ahead * avg_dur
            visit_dur = est_wait + avg_dur + 10  # waiting + consultation + registration/pharmacy buffer
            booking_code = f"HE-{data['appt_date'].replace('-', '')[-4:]}-{data['doctor_id']:02d}{next_num:03d}"

            cur = conn.execute(
                """
                INSERT INTO appointments (
                    booking_code, token_number, token_num_int, patient_id, doctor_id,
                    hospital_id, appt_date, time_slot, est_wait_mins, est_duration_mins,
                    visit_duration_mins, reason, share_records, abha_shared,
                    status, queue_status
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'Confirmed', 'Waiting')
                """,
                (
                    booking_code,
                    token_number,
                    next_num,
                    data["patient_id"],
                    data["doctor_id"],
                    data["hospital_id"],
                    data["appt_date"],
                    data["time_slot"],
                    est_wait,
                    avg_dur,
                    visit_dur,
                    data.get("reason", "General Consultation"),
                    int(bool(data.get("share_records", False))),
                    int(bool(data.get("abha_shared", False))),
                ),
            )
            appt_id = cur.lastrowid

            # Notification for patient and doctor
            conn.execute(
                """
                INSERT INTO notifications (user_role, user_id, title, message, notif_type)
                VALUES ('patient', ?, ?, ?, 'appointment')
                """,
                (
                    data["patient_id"],
                    f"Appointment Confirmed ({token_number})",
                    f"Booked with {doc['name']} on {data['appt_date']} at {data['time_slot']}. Est. wait: {est_wait} mins.",
                ),
            )
            conn.execute(
                """
                INSERT INTO notifications (user_role, user_id, title, message, notif_type)
                VALUES ('doctor', ?, ?, ?, 'appointment')
                """,
                (
                    data["doctor_id"],
                    f"New OPD Token {token_number}",
                    f"New booking on {data['appt_date']} at {data['time_slot']} ({booking_code}).",
                ),
            )

            row = conn.execute(
                """
                SELECT a.*, p.name AS patient_name, p.phone AS patient_phone,
                       p.age AS patient_age, p.gender AS patient_gender, p.abha_id AS patient_abha,
                       d.name AS doctor_name, d.specialization, d.qualification, d.reg_number,
                       d.consultation_fee, h.name AS hospital_name, h.address AS hospital_address,
                       h.phone AS hospital_phone, h.district AS hospital_district, h.state AS hospital_state
                FROM appointments a
                JOIN patients p ON p.id = a.patient_id
                JOIN doctors d ON d.id = a.doctor_id
                JOIN hospitals h ON h.id = a.hospital_id
                WHERE a.id = ?
                """,
                (appt_id,),
            ).fetchone()
            return True, dict(row)
    except Exception as exc:
        return False, f"Could not complete appointment booking: {exc}"


def get_patient_appointments(patient_id: int) -> List[Dict[str, Any]]:
    try:
        with get_connection() as conn:
            rows = conn.execute(
                """
                SELECT a.*, d.name AS doctor_name, d.specialization, d.qualification,
                       d.reg_number, d.consultation_fee, d.avg_duration_mins,
                       h.name AS hospital_name, h.address AS hospital_address,
                       h.phone AS hospital_phone, h.district AS hospital_district,
                       h.state AS hospital_state, h.ab_pmjay_empanelled
                FROM appointments a
                JOIN doctors d ON d.id = a.doctor_id
                JOIN hospitals h ON h.id = a.hospital_id
                WHERE a.patient_id = ?
                ORDER BY a.appt_date DESC, a.token_num_int DESC
                """,
                (patient_id,),
            ).fetchall()
            return _rows_to_dicts(rows)
    except Exception:
        return []


def get_doctor_appointments(doctor_id: int, appt_date: Optional[str] = None) -> List[Dict[str, Any]]:
    try:
        with get_connection() as conn:
            query = """
                SELECT a.*, p.name AS patient_name, p.phone AS patient_phone,
                       p.age AS patient_age, p.gender AS patient_gender,
                       p.blood_group AS patient_blood_group, p.allergies AS patient_allergies,
                       p.abha_id AS patient_abha, p.abha_verified AS patient_abha_verified,
                       h.name AS hospital_name
                FROM appointments a
                JOIN patients p ON p.id = a.patient_id
                JOIN hospitals h ON h.id = a.hospital_id
                WHERE a.doctor_id = ?
            """
            params: List[Any] = [doctor_id]
            if appt_date:
                query += " AND a.appt_date = ?"
                params.append(appt_date)
            query += " ORDER BY a.appt_date ASC, a.token_num_int ASC"
            rows = conn.execute(query, params).fetchall()
            return _rows_to_dicts(rows)
    except Exception:
        return []


def get_live_opd_queue(doctor_id: int, appt_date: str) -> Dict[str, Any]:
    """Return live OPD queue metrics and ordered entries for a doctor on a given date."""
    try:
        with get_connection() as conn:
            rows = conn.execute(
                """
                SELECT a.id, a.booking_code, a.token_number, a.token_num_int,
                       a.time_slot, a.queue_status, a.status, a.est_duration_mins,
                       a.patient_id, p.name AS patient_name, d.name AS doctor_name,
                       d.specialization, d.avg_duration_mins, h.name AS hospital_name
                FROM appointments a
                JOIN patients p ON p.id = a.patient_id
                JOIN doctors d ON d.id = a.doctor_id
                JOIN hospitals h ON h.id = a.hospital_id
                WHERE a.doctor_id = ? AND a.appt_date = ? AND a.status != 'Cancelled'
                ORDER BY a.token_num_int ASC
                """,
                (doctor_id, appt_date),
            ).fetchall()
            entries = _rows_to_dicts(rows)
            now_serving = next((e for e in entries if e["queue_status"] == "In Consultation"), None)
            waiting = [e for e in entries if e["queue_status"] == "Waiting"]
            completed = [e for e in entries if e["queue_status"] == "Completed"]
            avg_mins = entries[0]["avg_duration_mins"] if entries else 15
            return {
                "entries": entries,
                "now_serving": now_serving,
                "waiting_count": len(waiting),
                "completed_count": len(completed),
                "total_count": len(entries),
                "avg_duration_mins": avg_mins,
                "next_token": waiting[0] if waiting else None,
            }
    except Exception:
        return {
            "entries": [],
            "now_serving": None,
            "waiting_count": 0,
            "completed_count": 0,
            "total_count": 0,
            "avg_duration_mins": 15,
            "next_token": None,
        }


def update_queue_status(appointment_id: int, doctor_id: int, new_queue_status: str) -> Tuple[bool, str]:
    valid = {"Waiting", "In Consultation", "Completed", "No-Show", "Cancelled"}
    if new_queue_status not in valid:
        return False, "Invalid queue state."
    try:
        with get_connection() as conn:
            appt = conn.execute(
                "SELECT * FROM appointments WHERE id = ? AND doctor_id = ?",
                (appointment_id, doctor_id),
            ).fetchone()
            if not appt:
                return False, "Appointment not found for this doctor."

            # If starting consultation, complete any currently active consultation for this doctor/date
            if new_queue_status == "In Consultation":
                conn.execute(
                    """
                    UPDATE appointments
                    SET queue_status = 'Completed', status = 'Completed', updated_at = CURRENT_TIMESTAMP
                    WHERE doctor_id = ? AND appt_date = ? AND queue_status = 'In Consultation' AND id != ?
                    """,
                    (doctor_id, appt["appt_date"], appointment_id),
                )

            appt_status = "Completed" if new_queue_status == "Completed" else (
                "Cancelled" if new_queue_status == "Cancelled" else "Confirmed"
            )
            conn.execute(
                """
                UPDATE appointments
                SET queue_status = ?, status = ?, updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
                """,
                (new_queue_status, appt_status, appointment_id),
            )
            return True, f"Token {appt['token_number']} marked as {new_queue_status}."
    except Exception as exc:
        return False, f"Failed to update OPD queue: {exc}"


def cancel_patient_appointment(appointment_id: int, patient_id: int) -> Tuple[bool, str]:
    try:
        with get_connection() as conn:
            row = conn.execute(
                "SELECT id FROM appointments WHERE id = ? AND patient_id = ?",
                (appointment_id, patient_id),
            ).fetchone()
            if not row:
                return False, "Appointment not found for your account."
            conn.execute(
                """
                UPDATE appointments
                SET status = 'Cancelled', queue_status = 'Cancelled', updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
                """,
                (appointment_id,),
            )
        return True, "Appointment cancelled."
    except Exception as exc:
        return False, f"Could not cancel appointment: {exc}"


# ---------------------------------------------------------------------------
# Prescriptions & Smart Medicine Management
# ---------------------------------------------------------------------------

def save_prescription(data: Dict[str, Any]) -> Tuple[bool, Any]:
    """Create a prescription and automatically create patient medicine schedules."""
    try:
        with get_connection() as conn:
            appt = conn.execute(
                "SELECT * FROM appointments WHERE id = ? AND doctor_id = ?",
                (data["appointment_id"], data["doctor_id"]),
            ).fetchone()
            if not appt:
                return False, "Appointment not found for this doctor."

            rx_code = f"RX-{datetime.now().strftime('%Y%m%d')}-{data['appointment_id']:04d}"
            medicines = data.get("medicines", [])
            vitals = data.get("vitals", {})

            # Avoid duplicate prescription for same appointment by updating if present
            existing = conn.execute(
                "SELECT id, prescription_code FROM prescriptions WHERE appointment_id = ?",
                (data["appointment_id"],),
            ).fetchone()

            if existing:
                rx_id = existing["id"]
                rx_code = existing["prescription_code"]
                conn.execute(
                    """
                    UPDATE prescriptions
                    SET diagnosis = ?, vitals_json = ?, medicines_json = ?,
                        instructions = ?, simple_explanation = ?, follow_up_date = ?
                    WHERE id = ?
                    """,
                    (
                        data["diagnosis"],
                        json.dumps(vitals),
                        json.dumps(medicines),
                        data.get("instructions", ""),
                        data.get("simple_explanation", ""),
                        data.get("follow_up_date", ""),
                        rx_id,
                    ),
                )
                conn.execute("DELETE FROM medicine_schedules WHERE prescription_id = ?", (rx_id,))
            else:
                cur = conn.execute(
                    """
                    INSERT INTO prescriptions (
                        prescription_code, appointment_id, patient_id, doctor_id,
                        hospital_id, diagnosis, vitals_json, medicines_json,
                        instructions, simple_explanation, follow_up_date
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        rx_code,
                        data["appointment_id"],
                        appt["patient_id"],
                        data["doctor_id"],
                        appt["hospital_id"],
                        data["diagnosis"],
                        json.dumps(vitals),
                        json.dumps(medicines),
                        data.get("instructions", ""),
                        data.get("simple_explanation", ""),
                        data.get("follow_up_date", ""),
                    ),
                )
                rx_id = cur.lastrowid

            # Mark appointment as completed
            conn.execute(
                """
                UPDATE appointments
                SET status = 'Completed', queue_status = 'Completed', updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
                """,
                (data["appointment_id"],),
            )

            # Auto-populate smart medicine schedules
            today_str = date.today().isoformat()
            for med in medicines:
                days = max(1, int(med.get("duration_days", 5)))
                end_dt = date.fromordinal(date.today().toordinal() + days - 1).isoformat()
                timings = med.get("timings", "Morning, Night")
                conn.execute(
                    """
                    INSERT INTO medicine_schedules (
                        patient_id, prescription_id, medicine_name, dosage, purpose,
                        timing_slots, meal_instruction, start_date, end_date, active
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 1)
                    """,
                    (
                        appt["patient_id"],
                        rx_id,
                        med.get("name", "Medicine"),
                        med.get("dosage", "1 tablet"),
                        med.get("purpose", "Prescribed by doctor for recovery"),
                        timings,
                        med.get("meal", "After Food"),
                        today_str,
                        end_dt,
                    ),
                )

            # Notify patient
            msg = f"Your digital prescription ({rx_code}) is ready. Medicine reminders have been scheduled."
            if data.get("follow_up_date"):
                msg += f" Follow-up on {data['follow_up_date']}."
            conn.execute(
                """
                INSERT INTO notifications (user_role, user_id, title, message, notif_type)
                VALUES ('patient', ?, ?, ?, 'prescription')
                """,
                (appt["patient_id"], f"New Prescription {rx_code}", msg),
            )
            return True, rx_id
    except Exception as exc:
        return False, f"Unable to save prescription: {exc}"


def get_patient_prescriptions(patient_id: int) -> List[Dict[str, Any]]:
    try:
        with get_connection() as conn:
            rows = conn.execute(
                """
                SELECT pr.*, d.name AS doctor_name, d.specialization, d.qualification,
                       d.reg_number, h.name AS hospital_name, h.address AS hospital_address,
                       h.phone AS hospital_phone, p.name AS patient_name,
                       p.age AS patient_age, p.gender AS patient_gender,
                       p.abha_id AS patient_abha, a.appt_date, a.booking_code
                FROM prescriptions pr
                JOIN doctors d ON d.id = pr.doctor_id
                JOIN hospitals h ON h.id = pr.hospital_id
                JOIN patients p ON p.id = pr.patient_id
                JOIN appointments a ON a.id = pr.appointment_id
                WHERE pr.patient_id = ?
                ORDER BY pr.created_at DESC
                """,
                (patient_id,),
            ).fetchall()
            result = []
            for r in rows:
                item = dict(r)
                item["vitals"] = json.loads(item.get("vitals_json") or "{}")
                item["medicines"] = json.loads(item.get("medicines_json") or "[]")
                result.append(item)
            return result
    except Exception:
        return []


def get_doctor_prescriptions(doctor_id: int) -> List[Dict[str, Any]]:
    try:
        with get_connection() as conn:
            rows = conn.execute(
                """
                SELECT pr.*, d.name AS doctor_name, d.specialization, d.qualification,
                       d.reg_number, h.name AS hospital_name, h.address AS hospital_address,
                       h.phone AS hospital_phone, p.name AS patient_name,
                       p.age AS patient_age, p.gender AS patient_gender,
                       p.abha_id AS patient_abha, a.appt_date, a.booking_code
                FROM prescriptions pr
                JOIN doctors d ON d.id = pr.doctor_id
                JOIN hospitals h ON h.id = pr.hospital_id
                JOIN patients p ON p.id = pr.patient_id
                JOIN appointments a ON a.id = pr.appointment_id
                WHERE pr.doctor_id = ?
                ORDER BY pr.created_at DESC
                """,
                (doctor_id,),
            ).fetchall()
            result = []
            for r in rows:
                item = dict(r)
                item["vitals"] = json.loads(item.get("vitals_json") or "{}")
                item["medicines"] = json.loads(item.get("medicines_json") or "[]")
                result.append(item)
            return result
    except Exception:
        return []


def get_patient_medicine_schedules(patient_id: int) -> List[Dict[str, Any]]:
    try:
        with get_connection() as conn:
            rows = conn.execute(
                """
                SELECT * FROM medicine_schedules
                WHERE patient_id = ? AND active = 1
                ORDER BY created_at DESC
                """,
                (patient_id,),
            ).fetchall()
            return _rows_to_dicts(rows)
    except Exception:
        return []


def log_medicine_intake(
    schedule_id: int, patient_id: int, log_date: str, timing_slot: str, status: str
) -> Tuple[bool, str]:
    if status not in ("Taken", "Missed"):
        return False, "Invalid status."
    try:
        with get_connection() as conn:
            sched = conn.execute(
                "SELECT id FROM medicine_schedules WHERE id = ? AND patient_id = ?",
                (schedule_id, patient_id),
            ).fetchone()
            if not sched:
                return False, "Medicine schedule not found for your account."
            conn.execute(
                """
                INSERT INTO medicine_logs (schedule_id, patient_id, log_date, timing_slot, status)
                VALUES (?, ?, ?, ?, ?)
                ON CONFLICT(schedule_id, log_date, timing_slot)
                DO UPDATE SET status = excluded.status, logged_at = CURRENT_TIMESTAMP
                """,
                (schedule_id, patient_id, log_date, timing_slot, status),
            )
        return True, f"Marked as {status}."
    except Exception as exc:
        return False, f"Could not save medicine log: {exc}"


def get_medicine_logs(patient_id: int, log_date: Optional[str] = None) -> List[Dict[str, Any]]:
    try:
        with get_connection() as conn:
            query = """
                SELECT ml.*, ms.medicine_name, ms.dosage, ms.meal_instruction
                FROM medicine_logs ml
                JOIN medicine_schedules ms ON ms.id = ml.schedule_id
                WHERE ml.patient_id = ?
            """
            params: List[Any] = [patient_id]
            if log_date:
                query += " AND ml.log_date = ?"
                params.append(log_date)
            query += " ORDER BY ml.log_date DESC, ml.logged_at DESC"
            rows = conn.execute(query, params).fetchall()
            return _rows_to_dicts(rows)
    except Exception:
        return []


# ---------------------------------------------------------------------------
# Medical Records (Strict Privacy & Consent Isolation)
# ---------------------------------------------------------------------------

def add_medical_record(data: Dict[str, Any]) -> Tuple[bool, Any]:
    try:
        with get_connection() as conn:
            cur = conn.execute(
                """
                INSERT INTO medical_records (
                    patient_id, title, record_type, record_date, notes,
                    file_name, mime_type, file_size, file_path, sha256
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    data["patient_id"],
                    data["title"].strip(),
                    data["record_type"],
                    data["record_date"],
                    data.get("notes", ""),
                    data["file_name"],
                    data["mime_type"],
                    int(data["file_size"]),
                    data["file_path"],
                    data.get("sha256", ""),
                ),
            )
            return True, cur.lastrowid
    except Exception as exc:
        return False, f"Failed to save medical record: {exc}"


def get_patient_records(
    patient_id: int,
    record_type: str = "All",
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
) -> List[Dict[str, Any]]:
    """Return ONLY the authenticated patient's own health records."""
    try:
        with get_connection() as conn:
            query = "SELECT * FROM medical_records WHERE patient_id = ?"
            params: List[Any] = [patient_id]
            if record_type and record_type != "All":
                query += " AND record_type = ?"
                params.append(record_type)
            if date_from:
                query += " AND record_date >= ?"
                params.append(date_from)
            if date_to:
                query += " AND record_date <= ?"
                params.append(date_to)
            query += " ORDER BY record_date DESC, created_at DESC"
            rows = conn.execute(query, params).fetchall()
            return _rows_to_dicts(rows)
    except Exception:
        return []


def delete_patient_record(record_id: int, patient_id: int) -> Tuple[bool, str]:
    """Delete a record only if owned by the requesting patient."""
    try:
        with get_connection() as conn:
            row = conn.execute(
                "SELECT file_path FROM medical_records WHERE id = ? AND patient_id = ?",
                (record_id, patient_id),
            ).fetchone()
            if not row:
                return False, "Record not found or access denied."
            conn.execute(
                "DELETE FROM medical_records WHERE id = ? AND patient_id = ?",
                (record_id, patient_id),
            )
        file_path = Path(row["file_path"])
        if file_path.exists():
            try:
                file_path.unlink()
            except Exception:
                pass
        return True, "Medical record deleted."
    except Exception as exc:
        return False, f"Could not delete record: {exc}"


def get_records_for_doctor_appointment(
    doctor_id: int, appointment_id: int
) -> Tuple[bool, str, List[Dict[str, Any]]]:
    """Strictly enforce patient consent (`share_records = 1`) before exposing files to a doctor."""
    try:
        with get_connection() as conn:
            appt = conn.execute(
                "SELECT patient_id, share_records FROM appointments WHERE id = ? AND doctor_id = ?",
                (appointment_id, doctor_id),
            ).fetchone()
            if not appt:
                return False, "Appointment not found for your account.", []
            if not int(appt["share_records"] or 0):
                return (
                    False,
                    "Privacy Protected: The patient did not tick 'Share my health records' during this booking.",
                    [],
                )
            rows = conn.execute(
                """
                SELECT * FROM medical_records
                WHERE patient_id = ?
                ORDER BY record_date DESC, created_at DESC
                """,
                (appt["patient_id"],),
            ).fetchall()
            return True, "Patient consent verified.", _rows_to_dicts(rows)
    except Exception as exc:
        return False, f"Unable to verify record access: {exc}", []


# ---------------------------------------------------------------------------
# Notifications
# ---------------------------------------------------------------------------

def get_notifications(user_role: str, user_id: int) -> List[Dict[str, Any]]:
    try:
        with get_connection() as conn:
            rows = conn.execute(
                """
                SELECT * FROM notifications
                WHERE user_role = ? AND user_id = ?
                ORDER BY created_at DESC LIMIT 20
                """,
                (user_role, user_id),
            ).fetchall()
            return _rows_to_dicts(rows)
    except Exception:
        return []
