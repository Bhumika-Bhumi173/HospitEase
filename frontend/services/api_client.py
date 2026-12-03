"""HTTP requests client connecting Streamlit frontend cleanly to Flask REST API."""

from __future__ import annotations

import logging
from typing import Any, Callable, Dict, Optional, Tuple

import requests
import streamlit as st

from config.settings import get_backend_url

logger = logging.getLogger("hospitease.frontend.api")

_CUSTOM_DISPATCHER: Optional[Callable[..., Tuple[int, Dict[str, Any], bytes, str]]] = None


def set_custom_dispatcher(fn: Optional[Callable[..., Tuple[int, Dict[str, Any], bytes, str]]]) -> None:
    """Allow automated tests to wire Flask test_client directly without binding a network port."""
    global _CUSTOM_DISPATCHER
    _CUSTOM_DISPATCHER = fn


def has_custom_dispatcher() -> bool:
    return _CUSTOM_DISPATCHER is not None


class ApiClient:
    """Stateless-friendly REST client reading token safely from Streamlit session_state."""

    def __init__(self, timeout: int = 12) -> None:
        self.timeout = timeout

    def _base_url(self) -> str:
        return get_backend_url().rstrip("/")

    def _headers(self) -> Dict[str, str]:
        hdrs: Dict[str, str] = {"Accept": "application/json"}
        token = st.session_state.get("auth_token") or ""
        if token:
            hdrs["Authorization"] = f"Bearer {token}"
        return hdrs

    def request(
        self,
        method: str,
        path: str,
        json_data: Optional[Dict[str, Any]] = None,
        params: Optional[Dict[str, Any]] = None,
        files: Any = None,
        form_data: Optional[Dict[str, Any]] = None,
        expect_bytes: bool = False,
    ) -> Tuple[bool, Dict[str, Any], int]:
        if _CUSTOM_DISPATCHER is not None:
            status, body, raw_bytes, ctype = _CUSTOM_DISPATCHER(
                method,
                path,
                headers=self._headers(),
                json_data=json_data,
                params=params,
                files=files,
                form_data=form_data,
            )
            if expect_bytes and status == 200:
                return True, {"bytes": raw_bytes, "content_type": ctype}, status
            return (200 <= status < 300 and body.get("ok", True)), body, status

        url = f"{self._base_url()}{path}"
        try:
            resp = requests.request(
                method=method.upper(),
                url=url,
                headers=self._headers(),
                json=json_data,
                params=params,
                files=files,
                data=form_data,
                timeout=self.timeout,
            )
            if expect_bytes and resp.status_code == 200:
                return True, {"bytes": resp.content, "content_type": resp.headers.get("Content-Type", "application/octet-stream")}, resp.status_code
            try:
                data = resp.json()
            except Exception:
                data = {"ok": False, "error": f"Unexpected server response (HTTP {resp.status_code})."}
            ok = (200 <= resp.status_code < 300) and bool(data.get("ok", True))
            return ok, data, resp.status_code
        except requests.ConnectionError:
            return (
                False,
                {
                    "ok": False,
                    "error": f"Cannot reach HospitEase backend API at {self._base_url()}. Start the Flask backend (`python run.py` or `python -m backend.app`).",
                },
                503,
            )
        except requests.Timeout:
            return False, {"ok": False, "error": "Backend API request timed out. Please retry."}, 504
        except Exception as exc:
            logger.error("API client failure on %s %s: %s", method, path, exc)
            return False, {"ok": False, "error": "Communication error with backend service."}, 500

    def health(self) -> Tuple[bool, Dict[str, Any]]:
        ok, data, _ = self.request("GET", "/api/health")
        return ok, data

    def get(self, path: str, params: Optional[Dict[str, Any]] = None) -> Tuple[bool, Dict[str, Any]]:
        ok, data, _ = self.request("GET", path, params=params)
        return ok, data

    def post(self, path: str, payload: Optional[Dict[str, Any]] = None) -> Tuple[bool, Dict[str, Any]]:
        ok, data, _ = self.request("POST", path, json_data=payload)
        return ok, data

    def put(self, path: str, payload: Optional[Dict[str, Any]] = None) -> Tuple[bool, Dict[str, Any]]:
        ok, data, _ = self.request("PUT", path, json_data=payload)
        return ok, data

    def patch(self, path: str, payload: Optional[Dict[str, Any]] = None) -> Tuple[bool, Dict[str, Any]]:
        ok, data, _ = self.request("PATCH", path, json_data=payload)
        return ok, data

    def delete(self, path: str) -> Tuple[bool, Dict[str, Any]]:
        ok, data, _ = self.request("DELETE", path)
        return ok, data

    def upload_file(self, path: str, form_data: Dict[str, Any], filename: str, raw_bytes: bytes) -> Tuple[bool, Dict[str, Any]]:
        ok, data, _ = self.request("POST", path, form_data=form_data, files={"file": (filename, raw_bytes)})
        return ok, data

    def download_bytes(self, path: str) -> Tuple[bool, bytes, str]:
        ok, data, _ = self.request("GET", path, expect_bytes=True)
        if not ok:
            return False, b"", str(data.get("error") or "Download failed.")
        return True, data.get("bytes", b""), str(data.get("content_type", "application/octet-stream"))


api = ApiClient()
