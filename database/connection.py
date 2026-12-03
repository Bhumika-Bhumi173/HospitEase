"""MySQL connection and transaction manager using PyMySQL with parameterized SQL."""

from __future__ import annotations

import logging
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Dict, Generator, Iterable, List, Optional, Tuple

import pymysql
from pymysql.cursors import DictCursor

from config.settings import load_settings

logger = logging.getLogger("hospitease.database")

_TEST_SQLITE_PATH: Optional[Path] = None


class DatabaseError(RuntimeError):
    """Safe database error that never leaks credentials or low-level secrets."""


class DatabaseNotConfiguredError(DatabaseError):
    """Raised when required MySQL credentials are missing or server is unreachable."""


def use_isolated_test_db(sqlite_path: Optional[Path]) -> None:
    """Enable or disable an isolated temporary test DB solely for automated test execution."""
    global _TEST_SQLITE_PATH
    _TEST_SQLITE_PATH = Path(sqlite_path) if sqlite_path else None


def is_test_db_active() -> bool:
    return _TEST_SQLITE_PATH is not None


class _CompatCursor:
    """Thin DB-API wrapper unifying %s parameterized SQL across PyMySQL and isolated test DB."""

    def __init__(self, raw_cursor: Any, is_sqlite: bool = False) -> None:
        self._cur = raw_cursor
        self._is_sqlite = is_sqlite

    @property
    def lastrowid(self) -> int:
        return int(self._cur.lastrowid or 0)

    @property
    def rowcount(self) -> int:
        return int(self._cur.rowcount or 0)

    def _rewrite_sql(self, sql: str) -> str:
        if not self._is_sqlite:
            return sql
        # Translate MySQL-specific syntax inside isolated test fixtures cleanly
        q = sql.replace("%s", "?")
        q = q.replace(" FOR UPDATE", "")
        q = q.replace("INSERT IGNORE INTO ", "INSERT OR IGNORE INTO ")
        return q

    def execute(self, sql: str, params: Optional[Iterable[Any]] = None) -> "_CompatCursor":
        rewritten = self._rewrite_sql(sql)
        if params is None:
            self._cur.execute(rewritten)
        else:
            self._cur.execute(rewritten, tuple(params))
        return self

    def fetchone(self) -> Optional[Dict[str, Any]]:
        row = self._cur.fetchone()
        if row is None:
            return None
        return dict(row)

    def fetchall(self) -> List[Dict[str, Any]]:
        rows = self._cur.fetchall()
        return [dict(r) for r in rows]


class _CompatConnection:
    """Unified transactional connection wrapper."""

    def __init__(self, raw_conn: Any, is_sqlite: bool = False) -> None:
        self._conn = raw_conn
        self._is_sqlite = is_sqlite

    def cursor(self) -> _CompatCursor:
        return _CompatCursor(self._conn.cursor(), is_sqlite=self._is_sqlite)

    def execute(self, sql: str, params: Optional[Iterable[Any]] = None) -> _CompatCursor:
        cur = self.cursor()
        return cur.execute(sql, params)

    def commit(self) -> None:
        self._conn.commit()

    def rollback(self) -> None:
        self._conn.rollback()

    def close(self) -> None:
        self._conn.close()


def _connect_mysql(select_database: bool = True) -> _CompatConnection:
    cfg = load_settings()
    if not cfg.is_db_configured:
        missing = ", ".join(cfg.missing_db_vars())
        raise DatabaseNotConfiguredError(
            f"MySQL database is not configured. Missing environment variables: {missing}. "
            "Configure them in your local .env file (see .env.example)."
        )
    try:
        kwargs: Dict[str, Any] = {
            "host": cfg.DATABASE_HOST,
            "port": cfg.DATABASE_PORT,
            "user": cfg.DATABASE_USER,
            "password": cfg.DATABASE_PASSWORD,
            "charset": "utf8mb4",
            "cursorclass": DictCursor,
            "autocommit": False,
            "connect_timeout": 5,
            "read_timeout": 15,
            "write_timeout": 15,
        }
        if select_database:
            kwargs["database"] = cfg.DATABASE_NAME
        raw = pymysql.connect(**kwargs)
        return _CompatConnection(raw, is_sqlite=False)
    except pymysql.MySQLError as exc:
        logger.error("MySQL connection failed (%s:%s/%s): %s", cfg.DATABASE_HOST, cfg.DATABASE_PORT, cfg.DATABASE_NAME, exc.__class__.__name__)
        raise DatabaseError(
            "Unable to connect to the MySQL server. Verify MySQL 8.0 is running and credentials in .env are valid."
        ) from exc


def _connect_sqlite_file(db_path: Path) -> _CompatConnection:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    raw = sqlite3.connect(str(db_path), timeout=15.0, check_same_thread=False)
    raw.row_factory = sqlite3.Row
    raw.execute("PRAGMA foreign_keys = ON;")
    return _CompatConnection(raw, is_sqlite=True)


def _active_connection(select_database: bool = True) -> _CompatConnection:
    if _TEST_SQLITE_PATH is not None:
        return _connect_sqlite_file(_TEST_SQLITE_PATH)
    cfg = load_settings()
    if cfg.is_db_configured:
        return _connect_mysql(select_database=select_database)
    if cfg.REQUIRE_MYSQL:
        missing = ", ".join(cfg.missing_db_vars())
        raise DatabaseNotConfiguredError(
            f"MySQL database is required but credentials are missing: {missing}. Configure them in .env."
        )
    return _connect_sqlite_file(cfg.LOCAL_SQLITE_PATH)


@contextmanager
def get_db_connection(select_database: bool = True) -> Generator[_CompatConnection, None, None]:
    """Read-friendly connection context manager."""
    conn = _active_connection(select_database=select_database)
    try:
        yield conn
        conn.commit()
    except Exception:
        try:
            conn.rollback()
        except Exception:
            pass
        raise
    finally:
        conn.close()


@contextmanager
def db_transaction() -> Generator[_CompatConnection, None, None]:
    """Explicit transactional context manager for booking and concurrency-sensitive operations."""
    conn = _active_connection(select_database=True)
    try:
        if not conn._is_sqlite:
            conn._conn.begin()
        else:
            conn._conn.execute("BEGIN IMMEDIATE")
        yield conn
        conn.commit()
    except Exception:
        try:
            conn.rollback()
        except Exception:
            pass
        raise
    finally:
        conn.close()


def check_mysql_connection() -> Tuple[bool, Dict[str, Any]]:
    """Safe health check reporting configuration & active DB status without exposing credentials."""
    cfg = load_settings()
    info: Dict[str, Any] = {
        "engine": "mysql" if cfg.is_db_configured else ("sqlite_local" if not cfg.REQUIRE_MYSQL else "mysql"),
        "configured": cfg.is_db_configured,
        "connected": False,
        "missing_vars": cfg.missing_db_vars(),
        "host": cfg.DATABASE_HOST if cfg.is_db_configured else "",
        "database": cfg.DATABASE_NAME if cfg.is_db_configured else "",
        "message": "",
    }
    if _TEST_SQLITE_PATH is not None:
        info.update({"engine": "isolated_test_db", "configured": True, "connected": True, "message": "Isolated test DB active."})
        return True, info
    if not cfg.is_db_configured:
        if cfg.REQUIRE_MYSQL:
            info["message"] = (
                "MySQL credentials missing (" + ", ".join(cfg.missing_db_vars()) + "). "
                "Set them in .env based on .env.example."
            )
            return False, info
        try:
            with get_db_connection(select_database=True) as conn:
                row = conn.execute("SELECT 1 AS ok").fetchone()
                info["connected"] = bool(row and row.get("ok") == 1)
                info["message"] = (
                    "Local embedded SQLite database active (configure DATABASE_USER & DATABASE_PASSWORD in .env to switch to MySQL 8.0)."
                )
                return True, info
        except Exception as exc:
            info["message"] = f"Local database error: {exc}"
            return False, info
    try:
        with get_db_connection(select_database=True) as conn:
            row = conn.execute("SELECT 1 AS ok").fetchone()
            info["connected"] = bool(row and row.get("ok") == 1)
            info["message"] = "Connected to MySQL successfully."
            return True, info
    except DatabaseError as exc:
        info["message"] = str(exc)
        return False, info
