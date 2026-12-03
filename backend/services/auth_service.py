"""Authentication, registration, profile update, and password reset business logic."""

from __future__ import annotations

import json
import logging
from datetime import datetime
from typing import Any, Dict, Optional, Tuple

from backend.models.schemas import (
    LoginSchema,
    PasswordResetSchema,
    ProfileUpdateSchema,
    RegisterHospitalStaffSchema,
    RegisterPatientSchema,
)
from backend.utils.security import (
    create_user_session,
    hash_password,
    normalize_roles,
    revoke_user_session,
    sanitize_user_dict,
    validate_abha_number,
    verify_password,
)
from database.connection import db_transaction, get_db_connection

logger = logging.getLogger("hospitease.services.auth")


def register_patient_account(payload: RegisterPatientSchema) -> Tuple[bool, Optional[Dict[str, Any]], Optional[str], str, int]:
    ok_abha, formatted_abha, abha_msg = validate_abha_number(payload.abha_number)
    if not ok_abha:
        return False, None, None, abha_msg, 400

    pw_hash = hash_password(payload.password)
    now = datetime.now().isoformat()
    abha_addr = f"{payload.email.split('@')[0]}@abdm" if formatted_abha else ""

    with db_transaction() as conn:
        exists = conn.execute("SELECT id FROM users WHERE email = %s", (payload.email,)).fetchone()
        if exists:
            return False, None, None, "An account with this email already exists. Please log in.", 409

        cur = conn.execute(
            """
            INSERT INTO users(
                role, email, password_hash, salt, full_name, phone, age, gender,
                state, district, city, preferred_language, abha_number, abha_address,
                abha_verified, is_active, created_at
            ) VALUES ('patient', %s, %s, '', %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, 1, %s)
            """,
            (
                payload.email,
                pw_hash,
                payload.full_name.strip(),
                payload.phone.strip(),
                payload.age,
                payload.gender,
                payload.state,
                payload.district,
                payload.city.strip() or payload.district,
                payload.preferred_language,
                formatted_abha,
                abha_addr,
                1 if formatted_abha else 0,
                now,
            ),
        )
        uid = int(cur.lastrowid)
        conn.execute(
            """
            INSERT INTO patients(user_id, blood_group, allergies, chronic_conditions, emergency_contact, updated_at)
            VALUES (%s, '', '', '', '', %s)
            """,
            (uid, now),
        )
        user_row = conn.execute(
            """
            SELECT u.*, p.blood_group, p.allergies, p.chronic_conditions, p.emergency_contact
            FROM users u LEFT JOIN patients p ON p.user_id = u.id
            WHERE u.id = %s
            """,
            (uid,),
        ).fetchone()
    token = create_user_session(uid, "patient")
    return True, sanitize_user_dict(user_row), token, "Patient account created successfully.", 201


def register_hospital_staff_account(payload: RegisterHospitalStaffSchema) -> Tuple[bool, Optional[Dict[str, Any]], Optional[str], str, int]:
    pw_hash = hash_password(payload.password)
    now = datetime.now().isoformat()
    langs = [x.strip() for x in (payload.languages_csv or "English").split(",") if x.strip()]

    with db_transaction() as conn:
        exists = conn.execute("SELECT id FROM users WHERE email = %s", (payload.email,)).fetchone()
        if exists:
            return False, None, None, "An account with this email already exists.", 409

        hosp = conn.execute("SELECT id, state, district, city FROM hospitals WHERE id = %s", (payload.hospital_id,)).fetchone()
        if not hosp:
            return False, None, None, "Selected hospital was not found.", 404

        conn.execute(
            "INSERT IGNORE INTO departments(hospital_id, name, description, floor_info, is_active) VALUES (%s, %s, %s, 'OPD Block', 1)",
            (payload.hospital_id, payload.specialization, f"{payload.specialization} OPD"),
        )
        dept = conn.execute(
            "SELECT id FROM departments WHERE hospital_id = %s AND name = %s",
            (payload.hospital_id, payload.specialization),
        ).fetchone()
        dept_id = int(dept["id"]) if dept else None

        cur_doc = conn.execute(
            """
            INSERT INTO doctors(
                hospital_id, department_id, full_name, qualification, nmc_reg_no, specialization,
                languages_json, experience_years, consultation_fee, consultation_duration_mins,
                visiting_days, morning_hours, evening_hours, max_tokens_per_day,
                availability_status, bio, verified, is_demo_profile
            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, 24, 'Available', %s, 0, 0)
            """,
            (
                payload.hospital_id,
                dept_id,
                payload.full_name.strip(),
                payload.qualification.strip() or "MBBS",
                payload.nmc_reg_no.strip(),
                payload.specialization,
                json.dumps(langs),
                payload.experience_years,
                payload.consultation_fee,
                payload.consultation_duration_mins,
                payload.visiting_days.strip(),
                payload.morning_hours.strip(),
                payload.evening_hours.strip(),
                f"{payload.qualification.strip()} — {payload.specialization}",
            ),
        )
        doctor_id = int(cur_doc.lastrowid)

        cur_user = conn.execute(
            """
            INSERT INTO users(
                role, email, password_hash, salt, full_name, phone,
                state, district, city, preferred_language, hospital_id, doctor_id, is_active, created_at
            ) VALUES ('hospital', %s, %s, '', %s, %s, %s, %s, %s, 'en', %s, %s, 1, %s)
            """,
            (
                payload.email,
                pw_hash,
                payload.full_name.strip(),
                payload.phone.strip(),
                hosp["state"],
                hosp["district"],
                hosp["city"],
                payload.hospital_id,
                doctor_id,
                now,
            ),
        )
        uid = int(cur_user.lastrowid)
        user_row = conn.execute("SELECT * FROM users WHERE id = %s", (uid,)).fetchone()
    token = create_user_session(uid, "hospital")
    return True, sanitize_user_dict(user_row), token, "Hospital & doctor staff account registered successfully.", 201


def login_account(payload: LoginSchema) -> Tuple[bool, Optional[Dict[str, Any]], Optional[str], str, int]:
    with get_db_connection() as conn:
        user_row = conn.execute(
            """
            SELECT u.*, p.blood_group, p.allergies, p.chronic_conditions, p.emergency_contact
            FROM users u LEFT JOIN patients p ON p.user_id = u.id
            WHERE u.email = %s AND u.is_active = 1
            """,
            (payload.email,),
        ).fetchone()
        if not user_row:
            return False, None, None, "Invalid email or password.", 401

        ok_pw, needs_upgrade = verify_password(payload.password, user_row["password_hash"], user_row.get("salt") or "")
        if not ok_pw:
            return False, None, None, "Invalid email or password.", 401

        actual_role = (user_row.get("role") or "").lower()
        if payload.portal:
            allowed = normalize_roles([payload.portal])
            if allowed and actual_role not in allowed:
                return False, None, None, f"This account is registered under '{actual_role}'. Please select the matching portal.", 403

        if needs_upgrade:
            new_bcrypt = hash_password(payload.password)
            conn.execute("UPDATE users SET password_hash = %s, salt = '' WHERE id = %s", (new_bcrypt, int(user_row["id"])))

    token = create_user_session(int(user_row["id"]), actual_role)
    return True, sanitize_user_dict(user_row), token, f"Welcome back, {user_row['full_name']}!", 200


def reset_password_verified(payload: PasswordResetSchema) -> Tuple[bool, str, int]:
    allowed = normalize_roles([payload.role]) if payload.role else None
    with get_db_connection() as conn:
        row = conn.execute("SELECT id, role, phone FROM users WHERE email = %s AND is_active = 1", (payload.email,)).fetchone()
        if not row:
            return False, "No active account found for that email address.", 404
        if allowed and row["role"].lower() not in allowed:
            return False, "Account role does not match selected portal.", 403
        reg_digits = "".join(ch for ch in (row.get("phone") or "") if ch.isdigit())[-6:]
        inp_digits = "".join(ch for ch in payload.phone if ch.isdigit())[-6:]
        if not reg_digits or reg_digits != inp_digits:
            return False, "Phone verification failed. Enter the mobile number linked to your account.", 400
        conn.execute(
            "UPDATE users SET password_hash = %s, salt = '' WHERE id = %s",
            (hash_password(payload.new_password), int(row["id"])),
        )
        conn.execute("DELETE FROM user_sessions WHERE user_id = %s", (int(row["id"]),))
    return True, "Password updated securely. Please log in with your new password.", 200


def update_user_profile(user_id: int, payload: ProfileUpdateSchema) -> Tuple[bool, Optional[Dict[str, Any]], str, int]:
    ok_abha, formatted_abha, abha_msg = validate_abha_number(payload.abha_number)
    if not ok_abha:
        return False, None, abha_msg, 400
    now = datetime.now().isoformat()
    with db_transaction() as conn:
        existing = conn.execute("SELECT email FROM users WHERE id = %s", (user_id,)).fetchone()
        if not existing:
            return False, None, "User profile not found.", 404
        abha_addr = f"{existing['email'].split('@')[0]}@abdm" if formatted_abha else ""
        conn.execute(
            """
            UPDATE users
            SET full_name=%s, phone=%s, age=%s, gender=%s, state=%s, district=%s, city=%s,
                preferred_language=%s, abha_number=%s, abha_address=%s, abha_verified=%s
            WHERE id=%s
            """,
            (
                payload.full_name.strip(),
                payload.phone.strip(),
                payload.age,
                payload.gender,
                payload.state,
                payload.district,
                payload.city.strip() or payload.district,
                payload.preferred_language,
                formatted_abha,
                abha_addr,
                1 if formatted_abha else 0,
                user_id,
            ),
        )
        p_row = conn.execute("SELECT id FROM patients WHERE user_id = %s", (user_id,)).fetchone()
        if p_row:
            conn.execute(
                "UPDATE patients SET blood_group=%s, allergies=%s, chronic_conditions=%s, emergency_contact=%s, updated_at=%s WHERE user_id=%s",
                (
                    payload.blood_group.strip(),
                    payload.allergies.strip(),
                    payload.chronic_conditions.strip(),
                    payload.emergency_contact.strip(),
                    now,
                    user_id,
                ),
            )
        else:
            conn.execute(
                "INSERT INTO patients(user_id, blood_group, allergies, chronic_conditions, emergency_contact, updated_at) VALUES (%s, %s, %s, %s, %s, %s)",
                (
                    user_id,
                    payload.blood_group.strip(),
                    payload.allergies.strip(),
                    payload.chronic_conditions.strip(),
                    payload.emergency_contact.strip(),
                    now,
                ),
            )
        updated = conn.execute(
            """
            SELECT u.*, p.blood_group, p.allergies, p.chronic_conditions, p.emergency_contact
            FROM users u LEFT JOIN patients p ON p.user_id = u.id
            WHERE u.id = %s
            """,
            (user_id,),
        ).fetchone()
    return True, sanitize_user_dict(updated), "Profile & health preferences updated.", 200


def update_language_preference(user_id: int, language: str) -> None:
    with get_db_connection() as conn:
        conn.execute("UPDATE users SET preferred_language = %s WHERE id = %s", (language, user_id))


def logout_session(token: str) -> None:
    revoke_user_session(token)
