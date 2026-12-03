"""Authentication, password hashing, and ABHA validation for HospitEase."""

from __future__ import annotations

import hashlib
import hmac
import re
import secrets
from typing import Any, Dict, Tuple

from database import (
    create_doctor,
    create_patient,
    get_doctor_by_email,
    get_patient_by_email,
)


def hash_password(password: str) -> str:
    """Hash a password with PBKDF2-HMAC-SHA256 and a random 16-byte salt."""
    salt = secrets.token_hex(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), 120_000)
    return f"pbkdf2_sha256${salt}${dk.hex()}"


def verify_password(password: str, stored_hash: str) -> bool:
    """Verify a plaintext password against a stored PBKDF2 hash."""
    try:
        parts = stored_hash.split("$")
        if len(parts) != 3 or parts[0] != "pbkdf2_sha256":
            return False
        _, salt, expected_hex = parts
        dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), 120_000)
        return hmac.compare_digest(dk.hex(), expected_hex)
    except Exception:
        return False


def validate_email(email: str) -> bool:
    return bool(re.match(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$", email.strip()))


def validate_phone(phone: str) -> bool:
    digits = re.sub(r"\D", "", phone)
    return len(digits) >= 10


def format_abha_id(raw: str) -> Tuple[bool, str]:
    """Validate and format a 14-digit Ayushman Bharat Health Account (ABHA) number."""
    digits = re.sub(r"\D", "", raw or "")
    if not digits:
        return True, ""
    if len(digits) != 14:
        return False, "ABHA Number must be 14 digits (e.g., 91-1234-5678-9012)."
    formatted = f"{digits[0:2]}-{digits[2:6]}-{digits[6:10]}-{digits[10:14]}"
    return True, formatted


def generate_demo_abha(name: str, phone: str) -> Tuple[str, str]:
    """Generate a valid-format sandbox ABHA ID and PHR address for quick ABDM onboarding."""
    seed = hashlib.sha256(f"{name}:{phone}".encode("utf-8")).hexdigest()
    digits = "".join(str(int(c, 16) % 10) for c in seed[:12])
    full_digits = "91" + digits
    abha_id = f"{full_digits[0:2]}-{full_digits[2:6]}-{full_digits[6:10]}-{full_digits[10:14]}"
    slug = re.sub(r"[^a-z0-9]", "", name.lower())[:10] or "citizen"
    abha_addr = f"{slug}{digits[:4]}@abdm"
    return abha_id, abha_addr


def register_patient(form_data: Dict[str, Any]) -> Tuple[bool, Any]:
    name = (form_data.get("name") or "").strip()
    email = (form_data.get("email") or "").strip()
    phone = (form_data.get("phone") or "").strip()
    password = form_data.get("password") or ""

    if len(name) < 2:
        return False, "Please enter your full name."
    if not validate_email(email):
        return False, "Please enter a valid email address."
    if not validate_phone(phone):
        return False, "Please enter a valid 10-digit mobile number."
    if len(password) < 6:
        return False, "Password must be at least 6 characters long."

    ok_abha, abha_formatted = format_abha_id(form_data.get("abha_id", ""))
    if not ok_abha:
        return False, abha_formatted

    payload = dict(form_data)
    payload["password_hash"] = hash_password(password)
    payload["abha_id"] = abha_formatted
    payload["abha_verified"] = 1 if abha_formatted else 0
    return create_patient(payload)


def login_patient(email: str, password: str) -> Tuple[bool, Any]:
    if not email or not password:
        return False, "Please enter both email and password."
    ok, patient = get_patient_by_email(email)
    if not ok:
        return False, "Unable to reach the patient database right now."
    if not patient or not verify_password(password, patient["password_hash"]):
        return False, "Invalid email or password."
    return True, patient


def register_doctor(form_data: Dict[str, Any]) -> Tuple[bool, Any]:
    name = (form_data.get("name") or "").strip()
    email = (form_data.get("email") or "").strip()
    phone = (form_data.get("phone") or "").strip()
    password = form_data.get("password") or ""

    if len(name) < 3:
        return False, "Please enter the doctor's full name."
    if not validate_email(email):
        return False, "Please enter a valid email address."
    if not validate_phone(phone):
        return False, "Please enter a valid 10-digit mobile number."
    if len(password) < 6:
        return False, "Password must be at least 6 characters long."
    if not form_data.get("hospital_id"):
        return False, "Please select an affiliated hospital or clinic."

    payload = dict(form_data)
    if not payload["name"].lower().startswith("dr."):
        payload["name"] = f"Dr. {payload['name']}"
    payload["password_hash"] = hash_password(password)
    return create_doctor(payload)


def login_doctor(email: str, password: str) -> Tuple[bool, Any]:
    if not email or not password:
        return False, "Please enter both email and password."
    ok, doctor = get_doctor_by_email(email)
    if not ok:
        return False, "Unable to reach the doctor database right now."
    if not doctor or not verify_password(password, doctor["password_hash"]):
        return False, "Invalid doctor email or password."
    return True, doctor
