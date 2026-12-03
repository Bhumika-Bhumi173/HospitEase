"""Security helpers: bcrypt password hashing, ABHA validation, and role-based session guards."""

from __future__ import annotations

import functools
import hashlib
import hmac
import re
import secrets
from datetime import datetime, timedelta
from typing import Any, Callable, Dict, Iterable, Optional, Tuple

import bcrypt
from flask import g, jsonify, request

from database.connection import DatabaseError, get_db_connection

HOSPITAL_ROLES = {"hospital", "doctor"}
ALL_ROLES = {"patient", "hospital", "doctor", "admin"}


def hash_password(password: str) -> str:
    """Hash a password cleanly with bcrypt."""
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def verify_password(password: str, stored_hash: str, legacy_salt: str = "") -> Tuple[bool, bool]:
    """
    Verify password against bcrypt hash (or legacy PBKDF2 hash).
    Returns (is_valid, needs_bcrypt_upgrade).
    """
    if not stored_hash:
        return False, False
    if stored_hash.startswith(("$2a$", "$2b$", "$2y$")):
        try:
            ok = bcrypt.checkpw(password.encode("utf-8"), stored_hash.encode("utf-8"))
            return ok, False
        except Exception:
            return False, False
    if legacy_salt:
        try:
            dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), bytes.fromhex(legacy_salt), 120_000)
            return hmac.compare_digest(dk.hex(), stored_hash), True
        except Exception:
            return False, False
    return False, False


def validate_abha_number(abha_raw: str) -> Tuple[bool, str, str]:
    """Validate 14-digit Ayushman Bharat Health Account (ABHA) format."""
    digits = re.sub(r"\D", "", abha_raw or "")
    if not digits:
        return True, "", ""
    if len(digits) != 14:
        return False, abha_raw, "ABHA Number must contain exactly 14 digits (e.g., 91-1234-5678-9012)."
    formatted = f"{digits[:2]}-{digits[2:6]}-{digits[6:10]}-{digits[10:]}"
    return True, formatted, "ABHA format verified (14-digit ABDM compliant)."


def sanitize_user_dict(row: Dict[str, Any]) -> Dict[str, Any]:
    """Strip sensitive credential fields before serializing user profiles."""
    safe = dict(row)
    safe.pop("password_hash", None)
    safe.pop("salt", None)
    return safe


def create_user_session(user_id: int, role: str, ttl_days: int = 7) -> str:
    token = secrets.token_urlsafe(32)
    now = datetime.now()
    expires = (now + timedelta(days=ttl_days)).isoformat()
    with get_db_connection() as conn:
        conn.execute(
            "INSERT INTO user_sessions(token, user_id, role, created_at, expires_at) VALUES (%s, %s, %s, %s, %s)",
            (token, user_id, role, now.isoformat(), expires),
        )
    return token


def revoke_user_session(token: str) -> None:
    if not token:
        return
    with get_db_connection() as conn:
        conn.execute("DELETE FROM user_sessions WHERE token = %s", (token,))


def get_session_user(token: str) -> Optional[Dict[str, Any]]:
    if not token:
        return None
    now = datetime.now().isoformat()
    with get_db_connection() as conn:
        row = conn.execute(
            """
            SELECT u.*, p.blood_group, p.allergies, p.chronic_conditions, p.emergency_contact
            FROM user_sessions s
            JOIN users u ON u.id = s.user_id
            LEFT JOIN patients p ON p.user_id = u.id
            WHERE s.token = %s AND s.expires_at > %s AND u.is_active = 1
            """,
            (token, now),
        ).fetchone()
        return sanitize_user_dict(row) if row else None


def extract_bearer_token() -> str:
    auth_hdr = request.headers.get("Authorization", "")
    if auth_hdr.lower().startswith("bearer "):
        return auth_hdr[7:].strip()
    return ""


def normalize_roles(allowed: Optional[Iterable[str]]) -> Optional[set[str]]:
    if not allowed:
        return None
    out = set()
    for r in allowed:
        rl = r.lower().strip()
        if rl == "administrator":
            rl = "admin"
        if rl in HOSPITAL_ROLES:
            out.update(HOSPITAL_ROLES)
        else:
            out.add(rl)
    return out


def require_auth(roles: Optional[Iterable[str]] = None) -> Callable:
    """Flask endpoint decorator enforcing valid session authentication & role permissions."""
    allowed_set = normalize_roles(roles)

    def decorator(fn: Callable) -> Callable:
        @functools.wraps(fn)
        def wrapper(*args: Any, **kwargs: Any):
            token = extract_bearer_token()
            if not token:
                return jsonify({"ok": False, "error": "Authentication required."}), 401
            try:
                user = get_session_user(token)
            except DatabaseError as exc:
                return jsonify({"ok": False, "error": str(exc)}), 503
            if not user:
                return jsonify({"ok": False, "error": "Session expired or invalid. Please log in again."}), 401
            if allowed_set and user.get("role", "").lower() not in allowed_set:
                return jsonify({"ok": False, "error": "You do not have permission to perform this action."}), 403
            g.current_user = user
            g.auth_token = token
            return fn(*args, **kwargs)

        return wrapper

    return decorator
