"""Central, secret-safe configuration loader for HospitEase (Flask + Streamlit + MySQL)."""

from __future__ import annotations

import logging
import os
import secrets
import tempfile
from pathlib import Path
from typing import Dict, List, Optional

from dotenv import load_dotenv
from pydantic import BaseModel, Field

logger = logging.getLogger("hospitease.config")

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "hospitease_data"
try:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    _test_probe = DATA_DIR / ".write_probe"
    _test_probe.write_text("ok", encoding="utf-8")
    _test_probe.unlink(missing_ok=True)
except Exception:
    DATA_DIR = Path(tempfile.gettempdir()) / "hospitease_data"
    DATA_DIR.mkdir(parents=True, exist_ok=True)

PRIVATE_UPLOAD_DIR = DATA_DIR / "private_uploads"
LEGACY_UPLOAD_DIR = DATA_DIR / "uploads"
LEGACY_SQLITE_DB_PATH = DATA_DIR / "hospitease.db"

load_dotenv(dotenv_path=BASE_DIR / ".env", override=False)

for _dir in (DATA_DIR, PRIVATE_UPLOAD_DIR):
    try:
        _dir.mkdir(parents=True, exist_ok=True)
    except Exception as exc:
        logger.error("Failed creating private directory %s: %s", _dir, exc)

_EPHEMERAL_FLASK_SECRET = secrets.token_hex(32)


def _read_st_secret(key: str) -> Optional[str]:
    """Read a key from Streamlit st.secrets safely if available, without crashing Flask/CLI/sandbox."""
    try:
        import streamlit as st  # type: ignore

        if hasattr(st, "secrets") and key in st.secrets:
            val = st.secrets[key]
            return str(val).strip() if val is not None else ""
    except Exception:
        return None
    return None


def get_secret(key: str, default: str = "") -> str:
    """Resolve configuration value strictly from environment variables or st.secrets (never hardcoded)."""
    env_val = os.environ.get(key)
    if env_val is not None and env_val.strip() != "":
        return env_val.strip()
    sec_val = _read_st_secret(key)
    if sec_val is not None and sec_val != "":
        return sec_val
    return default


def _parse_int(val: str, fallback: int) -> int:
    try:
        return int(val)
    except (TypeError, ValueError):
        return fallback


class Settings(BaseModel):
    """Pydantic-validated runtime settings loaded cleanly from environment and secrets."""

    DATABASE_HOST: str = Field(default="")
    DATABASE_PORT: int = Field(default=3306)
    DATABASE_NAME: str = Field(default="")
    DATABASE_USER: str = Field(default="")
    DATABASE_PASSWORD: str = Field(default="")
    REQUIRE_MYSQL: bool = Field(default=False)
    LOCAL_SQLITE_PATH: Path = Field(default=DATA_DIR / "hospitease_local.db")
    BACKEND_URL: str = Field(default="http://127.0.0.1:5000")
    ALLOWED_ORIGINS: List[str] = Field(
        default_factory=lambda: [
            "http://localhost:8501",
            "http://localhost:8513",
            "http://127.0.0.1:8501",
            "http://127.0.0.1:8513",
        ]
    )
    FLASK_SECRET_KEY: str = Field(default="")
    USING_EPHEMERAL_SECRET: bool = Field(default=False)
    MAPS_API_KEY: str = Field(default="")
    GEMINI_API_KEY: str = Field(default="")
    EMAIL_API_KEY: str = Field(default="")
    PRIVATE_UPLOADS_PATH: Path = Field(default=PRIVATE_UPLOAD_DIR)

    @property
    def is_db_configured(self) -> bool:
        return bool(
            self.DATABASE_HOST
            and self.DATABASE_NAME
            and self.DATABASE_USER
            and self.DATABASE_PASSWORD
        )

    def missing_db_vars(self) -> List[str]:
        missing: List[str] = []
        if not self.DATABASE_HOST:
            missing.append("DATABASE_HOST")
        if not self.DATABASE_NAME:
            missing.append("DATABASE_NAME")
        if not self.DATABASE_USER:
            missing.append("DATABASE_USER")
        if not self.DATABASE_PASSWORD:
            missing.append("DATABASE_PASSWORD")
        return missing

    def missing_optional_features(self) -> Dict[str, str]:
        warnings: Dict[str, str] = {}
        if not self.MAPS_API_KEY:
            warnings["MAPS_API_KEY"] = "Google Maps/Places API key not configured; manual State/District & OpenStreetMap fallback active."
        if not self.GEMINI_API_KEY:
            warnings["GEMINI_API_KEY"] = "Gemini API key not configured; built-in clinical safety AI fallback active."
        if not self.EMAIL_API_KEY:
            warnings["EMAIL_API_KEY"] = "Email notification API key not configured; email alerts disabled (in-app notifications remain active)."
        if self.USING_EPHEMERAL_SECRET:
            warnings["FLASK_SECRET_KEY"] = "FLASK_SECRET_KEY is not set in .env; an ephemeral random session key is active for this run."
        return warnings


def load_settings() -> Settings:
    """Build current Settings instance from .env / environment / st.secrets."""
    db_host = get_secret("DATABASE_HOST", "localhost")
    db_port = _parse_int(get_secret("DATABASE_PORT", "3306"), 3306)
    db_name = get_secret("DATABASE_NAME", "hospitease")
    db_user = get_secret("DATABASE_USER", "")
    db_password = get_secret("DATABASE_PASSWORD", "")

    raw_flask_secret = get_secret("FLASK_SECRET_KEY", "")
    using_ephemeral = not bool(raw_flask_secret)
    flask_secret = raw_flask_secret or _EPHEMERAL_FLASK_SECRET

    maps_key = get_secret("MAPS_API_KEY", "") or get_secret("GOOGLE_PLACES_API_KEY", "")
    gemini_key = get_secret("GEMINI_API_KEY", "")
    email_key = get_secret("EMAIL_API_KEY", "")
    backend_url = get_secret("BACKEND_URL", "http://127.0.0.1:5000").rstrip("/")
    req_mysql = get_secret("REQUIRE_MYSQL", "").lower() in ("1", "true", "yes")
    origins_raw = get_secret("ALLOWED_ORIGINS", "")
    allowed_origins = (
        [o.strip() for o in origins_raw.split(",") if o.strip()]
        if origins_raw
        else [
            "http://localhost:8501",
            "http://localhost:8513",
            "http://127.0.0.1:8501",
            "http://127.0.0.1:8513",
        ]
    )
    local_sqlite = Path(get_secret("HOSPITEASE_DB_PATH", "") or (DATA_DIR / "hospitease_local.db"))

    upload_override = get_secret("HOSPITEASE_UPLOAD_DIR", "")
    upload_path = Path(upload_override) if upload_override else PRIVATE_UPLOAD_DIR
    upload_path.mkdir(parents=True, exist_ok=True)

    return Settings(
        DATABASE_HOST=db_host,
        DATABASE_PORT=db_port,
        DATABASE_NAME=db_name,
        DATABASE_USER=db_user,
        DATABASE_PASSWORD=db_password,
        REQUIRE_MYSQL=req_mysql,
        LOCAL_SQLITE_PATH=local_sqlite,
        BACKEND_URL=backend_url,
        ALLOWED_ORIGINS=allowed_origins,
        FLASK_SECRET_KEY=flask_secret,
        USING_EPHEMERAL_SECRET=using_ephemeral,
        MAPS_API_KEY=maps_key,
        GEMINI_API_KEY=gemini_key,
        EMAIL_API_KEY=email_key,
        PRIVATE_UPLOADS_PATH=upload_path,
    )


settings = load_settings()


def get_env(key: str, default: str = "") -> str:
    return get_secret(key, default)


def get_google_places_key() -> str:
    return load_settings().MAPS_API_KEY


def get_gemini_key() -> str:
    return load_settings().GEMINI_API_KEY


def get_upload_dir() -> Path:
    return load_settings().PRIVATE_UPLOADS_PATH


def get_backend_url() -> str:
    return load_settings().BACKEND_URL


APP_NAME = "HospitEase"
APP_TAGLINE = "Smart Healthcare Platform"
APP_MOTTO = "Find hospitals. Book doctors. Skip queues."
APP_SUBTITLE = "Hospital Discovery, Live OPD Queue Tracking & Secure Health Records Platform"
EMERGENCY_NUMBER_INDIA = "112"
AMBULANCE_NUMBER_INDIA = "108"
MAX_UPLOAD_BYTES = 10 * 1024 * 1024  # 10 MB

SUPPORTED_LANGUAGES = {
    "en": "English",
    "kn": "ಕನ್ನಡ (Kannada)",
    "te": "తెలుగు (Telugu)",
    "hi": "हिन्दी (Hindi)",
    "ta": "தமிழ் (Tamil)",
    "ml": "മലയാളം (Malayalam)",
    "mr": "मराठी (Marathi)",
    "bn": "বাংলা (Bengali)",
}

BCP47_LOCALE_MAP = {
    "en": "en-IN",
    "kn": "kn-IN",
    "te": "te-IN",
    "hi": "hi-IN",
    "ta": "ta-IN",
    "ml": "ml-IN",
    "mr": "mr-IN",
    "bn": "bn-IN",
}

NATIONAL_HOLIDAYS_MMDD = {
    "01-26": "Republic Day",
    "08-15": "Independence Day",
    "10-02": "Gandhi Jayanti",
    "12-25": "Christmas Day",
}
