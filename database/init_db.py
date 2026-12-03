"""Idempotent database initializer for MySQL schema, demo seed data, and legacy SQLite migration."""

from __future__ import annotations

import logging
import re
import sqlite3
from pathlib import Path
from typing import Tuple

from config.settings import LEGACY_SQLITE_DB_PATH, load_settings
from database.connection import DatabaseError, get_db_connection, is_test_db_active
from database.seed_data import seed_demo_data

logger = logging.getLogger("hospitease.init_db")

SCHEMA_FILE = Path(__file__).resolve().parent / "schema.sql"


def _sqlite_schema_statements(raw_sql: str) -> list[str]:
    """Translate MySQL schema DDL cleanly for isolated test-DB execution only."""
    cleaned_lines = [line for line in raw_sql.splitlines() if not line.strip().startswith("--")]
    joined = "\n".join(cleaned_lines)
    joined = re.sub(r"CREATE\s+DATABASE\s+IF\s+NOT\s+EXISTS[^;]*;", "", joined, flags=re.IGNORECASE | re.DOTALL)
    joined = re.sub(r"USE\s+`?[A-Za-z0-9_]+`?\s*;", "", joined, flags=re.IGNORECASE)
    joined = re.sub(r"\bINT AUTO_INCREMENT PRIMARY KEY\b", "INTEGER PRIMARY KEY AUTOINCREMENT", joined, flags=re.IGNORECASE)
    joined = re.sub(r"\bTINYINT\(1\)\b", "INTEGER", joined, flags=re.IGNORECASE)
    joined = re.sub(r"\bDOUBLE\b", "REAL", joined, flags=re.IGNORECASE)
    joined = re.sub(r"\bLONGTEXT\b", "TEXT", joined, flags=re.IGNORECASE)
    joined = re.sub(r",\s*INDEX\s+[A-Za-z0-9_]+\s*\([^)]+\)", "", joined, flags=re.IGNORECASE)
    joined = re.sub(r",\s*UNIQUE KEY\s+[A-Za-z0-9_]+\s*\(([^)]+)\)", r", UNIQUE(\1)", joined, flags=re.IGNORECASE)
    joined = re.sub(r"\)\s*ENGINE=InnoDB[^;]*;", ");", joined, flags=re.IGNORECASE)
    return [stmt.strip() for stmt in joined.split(";") if stmt.strip()]


def _ensure_mysql_database_exists() -> None:
    cfg = load_settings()
    if is_test_db_active():
        return
    if not re.fullmatch(r"[A-Za-z0-9_]+", cfg.DATABASE_NAME):
        raise DatabaseError("Invalid DATABASE_NAME format; only alphanumeric and underscores are allowed.")
    with get_db_connection(select_database=False) as conn:
        conn.execute(
            f"CREATE DATABASE IF NOT EXISTS `{cfg.DATABASE_NAME}` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
        )


def init_database(seed_demo: bool = True) -> Tuple[bool, str]:
    """
    Create schema idempotently without dropping existing tables or records.
    Uses MySQL when configured; falls back cleanly to local SQLite when REQUIRE_MYSQL is False.
    """
    try:
        raw_sql = SCHEMA_FILE.read_text(encoding="utf-8")
        cfg = load_settings()

        if is_test_db_active() or (not cfg.is_db_configured and not cfg.REQUIRE_MYSQL):
            stmts = _sqlite_schema_statements(raw_sql)
            with get_db_connection(select_database=True) as conn:
                for stmt in stmts:
                    conn.execute(stmt)
                for col_sql in (
                    "ALTER TABLE prescriptions ADD COLUMN symptoms TEXT",
                    "ALTER TABLE prescriptions ADD COLUMN clinical_notes TEXT",
                ):
                    try:
                        conn.execute(col_sql)
                    except Exception:
                        pass
                if seed_demo:
                    seed_demo_data(conn)
            label = "Isolated test database initialized." if is_test_db_active() else f"Local SQLite database initialized ({cfg.LOCAL_SQLITE_PATH.name})."
            return True, label

        if not cfg.is_db_configured:
            missing = ", ".join(cfg.missing_db_vars())
            return False, f"MySQL database is not configured. Missing environment variables: {missing}."

        _ensure_mysql_database_exists()
        cleaned_mysql = "\n".join(line for line in raw_sql.splitlines() if not line.strip().startswith("--"))
        cleaned_mysql = re.sub(r"CREATE\s+DATABASE\s+IF\s+NOT\s+EXISTS[^;]*;", "", cleaned_mysql, flags=re.IGNORECASE | re.DOTALL)
        cleaned_mysql = re.sub(r"USE\s+`?[A-Za-z0-9_]+`?\s*;", "", cleaned_mysql, flags=re.IGNORECASE)
        with get_db_connection(select_database=True) as conn:
            for stmt in cleaned_mysql.split(";"):
                s = stmt.strip()
                if not s:
                    continue
                conn.execute(s)
            if seed_demo:
                seed_demo_data(conn)
        return True, f"MySQL database '{cfg.DATABASE_NAME}' initialized safely."
    except DatabaseError as exc:
        return False, str(exc)
    except Exception as exc:
        logger.error("init_database failed: %s", exc)
        return False, f"Database initialization error: {exc}"


def migrate_legacy_sqlite_non_destructive() -> Tuple[bool, str]:
    """Safely copy existing legacy SQLite hospitals/users into MySQL without touching legacy data."""
    if is_test_db_active() or not LEGACY_SQLITE_DB_PATH.exists():
        return True, "No legacy SQLite migration needed."
    try:
        src = sqlite3.connect(f"file:{LEGACY_SQLITE_DB_PATH}?mode=ro", uri=True)
        src.row_factory = sqlite3.Row
        copied_users = 0
        with get_db_connection(select_database=True) as conn:
            for u in src.execute("SELECT * FROM users").fetchall():
                exists = conn.execute("SELECT id FROM users WHERE email=%s", (u["email"],)).fetchone()
                if exists:
                    continue
                role_mapped = "hospital" if u["role"] == "doctor" else u["role"]
                conn.execute(
                    """
                    INSERT IGNORE INTO users(
                        role, email, password_hash, salt, full_name, phone, age, gender,
                        state, district, city, preferred_language, abha_number, abha_address,
                        abha_verified, is_active, created_at
                    ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, 1, %s)
                    """,
                    (
                        role_mapped,
                        u["email"],
                        u["password_hash"],
                        u["salt"] or "",
                        u["full_name"],
                        u["phone"] or "",
                        int(u["age"] or 28),
                        u["gender"] or "Not Specified",
                        u["state"] or "",
                        u["district"] or "",
                        u["city"] or "",
                        u["preferred_language"] or "en",
                        u["abha_number"] or "",
                        u["abha_address"] or "",
                        int(u["abha_verified"] or 0),
                        u["created_at"],
                    ),
                )
                copied_users += 1
        src.close()
        return True, f"Migrated {copied_users} non-duplicate user account(s) from legacy SQLite safely."
    except Exception as exc:
        logger.warning("Non-destructive SQLite migration skipped/partial: %s", exc)
        return False, f"Legacy migration warning: {exc}"


if __name__ == "__main__":
    import sys

    logging.basicConfig(level=logging.INFO)
    ok, msg = init_database(seed_demo=True)
    print(("OK: " if ok else "ERROR: ") + msg)
    sys.exit(0 if ok else 1)
