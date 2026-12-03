"""Unified local launcher for HospitEase (MySQL Init + Flask REST API + Streamlit Frontend)."""

from __future__ import annotations

import logging
import os
import subprocess
import sys
import time
from urllib.parse import urlparse

import requests

from config.settings import BASE_DIR, load_settings
from database.init_db import init_database

logging.basicConfig(level=logging.INFO, format="[%(levelname)s] %(name)s: %(message)s")
logger = logging.getLogger("hospitease.run")


def main() -> int:
    cfg = load_settings()
    logger.info("Starting HospitEase...")

    child_env = os.environ.copy()
    existing_pp = child_env.get("PYTHONPATH", "")
    child_env["PYTHONPATH"] = f"{BASE_DIR}{os.pathsep}{existing_pp}" if existing_pp else str(BASE_DIR)

    if cfg.is_db_configured:
        ok_db, msg_db = init_database(seed_demo=True)
        logger.info("Database init: %s", msg_db)
        if not ok_db:
            logger.warning("MySQL could not be initialized automatically. API endpoints will return 503 until MySQL is reachable.")
    else:
        missing = ", ".join(cfg.missing_db_vars())
        logger.warning(
            "MySQL credentials missing (%s). Add them to .env (see .env.example) before using authenticated features.",
            missing,
        )

    parsed = urlparse(cfg.BACKEND_URL)
    host = parsed.hostname or "127.0.0.1"
    port = parsed.port or 5000

    backend_cmd = [
        sys.executable,
        "-m",
        "flask",
        "--app",
        "backend.app:app",
        "run",
        "--host",
        host,
        "--port",
        str(port),
    ]
    logger.info("Launching Flask REST API on %s:%s ...", host, port)
    backend_proc = subprocess.Popen(backend_cmd, cwd=str(BASE_DIR), env=child_env)

    health_url = f"http://{host}:{port}/api/health"
    for _ in range(20):
        try:
            r = requests.get(health_url, timeout=1.5)
            logger.info("Flask API ready (HTTP %s).", r.status_code)
            break
        except Exception:
            if backend_proc.poll() is not None:
                logger.error("Flask backend exited unexpectedly with code %s.", backend_proc.returncode)
                return int(backend_proc.returncode or 1)
            time.sleep(0.4)

    frontend_cmd = [sys.executable, "-m", "streamlit", "run", str(BASE_DIR / "frontend" / "app.py")]
    logger.info("Launching Streamlit Frontend ...")
    try:
        return subprocess.call(frontend_cmd, cwd=str(BASE_DIR), env=child_env)
    except KeyboardInterrupt:
        return 0
    finally:
        if backend_proc.poll() is None:
            backend_proc.terminate()
            try:
                backend_proc.wait(timeout=5)
            except Exception:
                backend_proc.kill()


if __name__ == "__main__":
    raise SystemExit(main())
