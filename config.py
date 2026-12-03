"""Configuration loader for HospitEase.

All API keys and runtime settings are loaded strictly from environment
variables / `.env` file. No secrets are hardcoded anywhere in the codebase.
"""

from __future__ import annotations

import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
UPLOAD_DIR = DATA_DIR / "uploads"

try:
    from dotenv import load_dotenv

    load_dotenv(BASE_DIR / ".env", override=False)
except Exception:
    # Fallback lightweight .env parser if python-dotenv is unavailable
    env_file = BASE_DIR / ".env"
    if env_file.exists():
        try:
            for raw_line in env_file.read_text(encoding="utf-8").splitlines():
                line = raw_line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))
        except Exception:
            pass


def get_env(key: str, default: str = "") -> str:
    """Safely fetch an environment variable with whitespace trimmed."""
    return os.environ.get(key, default).strip()


GOOGLE_PLACES_API_KEY: str = get_env("GOOGLE_PLACES_API_KEY")
GEMINI_API_KEY: str = get_env("GEMINI_API_KEY")
GEMINI_MODEL: str = get_env("GEMINI_MODEL", "gemini-2.5-flash")

_raw_db_path = get_env("HOSPITEASE_DB_PATH", "data/hospitease.db")
DB_PATH: Path = (BASE_DIR / _raw_db_path) if not Path(_raw_db_path).is_absolute() else Path(_raw_db_path)

MAX_UPLOAD_BYTES: int = 10 * 1024 * 1024  # 10 MB max per medical document
DEFAULT_CONSULTATION_MINS: int = 15
APP_NAME: str = "HospitEase"
SPLASH_SUBTITLE: str = "Hospicare Smart Rural & National Healthcare Portal"
TEAM_CREDIT: str = "Team PRISM • Poojitha, Nayana, Bhumika • RYMEC Ballari"

EMERGENCY_NUMBERS = {
    "national_emergency": "112",
    "ambulance": "108",
    "maternal_child": "102",
    "health_helpline": "104",
    "pmjay_helpline": "14555",
}


def ensure_directories() -> None:
    """Create required local storage directories safely."""
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
