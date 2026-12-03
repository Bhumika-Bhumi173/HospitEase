"""HospitEase Flask REST API Application Factory with restricted CORS, rate limiting, and health diagnostics."""

from __future__ import annotations

import logging
import os
import sys
import time
from collections import defaultdict, deque
from pathlib import Path
from threading import Lock

_PROJECT_ROOT = str(Path(__file__).resolve().parent.parent)
if _PROJECT_ROOT not in sys.path:
    sys.path.insert(0, _PROJECT_ROOT)

from flask import Flask, jsonify, request

from backend.routes.admin_routes import admin_bp
from backend.routes.appointment_routes import appointment_bp
from backend.routes.auth_routes import auth_bp
from backend.routes.doctor_routes import doctor_bp
from backend.routes.hospital_routes import hospital_bp
from backend.routes.prescription_routes import prescription_bp
from backend.routes.record_routes import record_bp
from config.settings import MAX_UPLOAD_BYTES, load_settings
from database.connection import DatabaseError, DatabaseNotConfiguredError, check_mysql_connection, is_test_db_active
from database.init_db import init_database

logger = logging.getLogger("hospitease.backend")


def create_app() -> Flask:
    cfg = load_settings()
    app = Flask("hospitease_backend")
    app.config["SECRET_KEY"] = cfg.FLASK_SECRET_KEY
    app.config["MAX_CONTENT_LENGTH"] = MAX_UPLOAD_BYTES

    _rate_buckets: dict[str, deque[float]] = defaultdict(deque)
    _rate_lock = Lock()
    _db_ready_flag = {"done": False}

    for bp in (auth_bp, hospital_bp, doctor_bp, appointment_bp, record_bp, prescription_bp, admin_bp):
        app.register_blueprint(bp)

    @app.before_request
    def _ensure_init_and_rate_limit():
        if not _db_ready_flag["done"] and not is_test_db_active():
            ok_init, _ = init_database(seed_demo=True)
            _db_ready_flag["done"] = ok_init

        if request.method == "OPTIONS":
            return ("", 204)

        if request.path.startswith("/api/auth/") or request.path.startswith("/api/ai/"):
            limit = int(os.environ.get("RATE_LIMIT_MAX_PER_MIN", "120"))
            ip = request.remote_addr or "local"
            key = f"{ip}:{request.path.split('/')[2]}"
            now_t = time.monotonic()
            with _rate_lock:
                dq = _rate_buckets[key]
                while dq and now_t - dq[0] > 60.0:
                    dq.popleft()
                if len(dq) >= limit:
                    return jsonify({"ok": False, "error": "Too many requests. Please wait a moment before retrying."}), 429
                dq.append(now_t)

    @app.after_request
    def _apply_restricted_cors(response):
        origin = request.headers.get("Origin", "")
        allowed = load_settings().ALLOWED_ORIGINS
        if origin and origin in allowed:
            response.headers["Access-Control-Allow-Origin"] = origin
            response.headers["Vary"] = "Origin"
            response.headers["Access-Control-Allow-Headers"] = "Content-Type, Authorization"
            response.headers["Access-Control-Allow-Methods"] = "GET, POST, PUT, PATCH, DELETE, OPTIONS"
        return response

    @app.get("/api/health")
    def health():
        ok_db, db_info = check_mysql_connection()
        runtime_cfg = load_settings()
        return jsonify(
            {
                "ok": ok_db,
                "service": "HospitEase Flask REST API",
                "database": db_info,
                "features": {
                    "maps_api_configured": bool(runtime_cfg.MAPS_API_KEY),
                    "gemini_ai_configured": bool(runtime_cfg.GEMINI_API_KEY),
                    "email_api_configured": bool(runtime_cfg.EMAIL_API_KEY),
                    "warnings": runtime_cfg.missing_optional_features(),
                },
            }
        ), (200 if ok_db else 503)

    @app.errorhandler(DatabaseNotConfiguredError)
    def handle_db_unconfigured(exc: DatabaseNotConfiguredError):
        return jsonify({"ok": False, "error": str(exc), "code": "DB_NOT_CONFIGURED"}), 503

    @app.errorhandler(DatabaseError)
    def handle_db_error(exc: DatabaseError):
        return jsonify({"ok": False, "error": str(exc), "code": "DB_ERROR"}), 503

    @app.errorhandler(404)
    def handle_404(_):
        return jsonify({"ok": False, "error": "Requested API endpoint was not found."}), 404

    @app.errorhandler(405)
    def handle_405(_):
        return jsonify({"ok": False, "error": "HTTP method is not allowed on this endpoint."}), 405

    @app.errorhandler(413)
    def handle_413(_):
        return jsonify({"ok": False, "error": "Uploaded payload exceeds the 10 MB safety limit."}), 413

    @app.errorhandler(Exception)
    def handle_unexpected(exc: Exception):
        logger.exception("Unhandled Flask API error")
        return jsonify({"ok": False, "error": "An internal server error occurred. Please try again later."}), 500

    return app


app = create_app()

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    app.run(host="127.0.0.1", port=5000, debug=False)
