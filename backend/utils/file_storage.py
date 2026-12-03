"""Content-based file validation and private, non-public file storage for patient medical records."""

from __future__ import annotations

import hashlib
import re
import uuid
from pathlib import Path
from typing import Tuple

from config.settings import MAX_UPLOAD_BYTES, get_upload_dir

ALLOWED_RECORD_TYPES = [
    "Lab Report",
    "Prescription",
    "Scan / X-Ray",
    "Discharge Summary",
    "Vaccination",
    "Other Medical Document",
]

EXTENSION_TO_MIME = {
    ".pdf": "application/pdf",
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".txt": "text/plain",
}


def detect_mime_from_bytes(data: bytes) -> Tuple[bool, str, str]:
    """Validate file type strictly by magic bytes / content."""
    if not data:
        return False, "", "The uploaded file is empty (0 bytes)."
    if len(data) > MAX_UPLOAD_BYTES:
        mb = round(len(data) / (1024 * 1024), 2)
        return False, "", f"File size ({mb} MB) exceeds the 10 MB safety limit."

    if data[:5] == b"%PDF-":
        return True, "application/pdf", "Valid PDF document detected."
    if data[:8] == b"\x89PNG\r\n\x1a\n":
        return True, "image/png", "Valid PNG image detected."
    if data[:3] == b"\xff\xd8\xff":
        return True, "image/jpeg", "Valid JPEG image detected."

    if b"\x00" not in data[:4096]:
        try:
            decoded = data.decode("utf-8")
            sample = decoded[:2000]
            if sample:
                printable = sum(1 for ch in sample if ch.isprintable() or ch in "\r\n\t")
                if printable / len(sample) >= 0.90:
                    lowered = sample.lstrip().lower()
                    if lowered.startswith("<!doctype html") or lowered.startswith("<html") or "<script" in lowered:
                        return False, "", "HTML or script content is not allowed as a medical text record."
                    return True, "text/plain", "Valid plain-text report detected."
        except UnicodeDecodeError:
            pass

    return (
        False,
        "",
        "Unsupported or invalid file content. Only genuine PDF, PNG, JPG/JPEG, or TXT medical files are accepted.",
    )


def validate_upload(filename: str, data: bytes) -> Tuple[bool, str, str]:
    """Validate both magic bytes and filename extension consistency."""
    try:
        ext = Path(filename or "").suffix.lower()
        ok, detected_mime, msg = detect_mime_from_bytes(data)
        if not ok:
            return False, "", msg
        expected_mime = EXTENSION_TO_MIME.get(ext)
        if expected_mime and expected_mime != detected_mime:
            return (
                False,
                "",
                f"Security check failed: file extension '{ext}' does not match actual content ({detected_mime}).",
            )
        if not expected_mime:
            return (
                False,
                "",
                f"Extension '{ext or 'none'}' is not supported. Please upload PDF, PNG, JPG, or TXT.",
            )
        return True, detected_mime, msg
    except Exception as exc:
        return False, "", f"Could not validate uploaded file: {exc}"


def save_validated_record_file(patient_id: int, original_filename: str, data: bytes) -> Tuple[bool, dict, str]:
    """Validate content and store file inside private non-public patient-scoped directory."""
    try:
        ok, detected_mime, msg = validate_upload(original_filename, data)
        if not ok:
            return False, {}, msg

        safe_stem = re.sub(r"[^A-Za-z0-9._-]+", "_", Path(original_filename).stem)[:40] or "record"
        ext = Path(original_filename).suffix.lower()
        stored_name = f"p{patient_id}_{uuid.uuid4().hex[:12]}_{safe_stem}{ext}"

        patient_dir = get_upload_dir() / f"patient_{patient_id}"
        patient_dir.mkdir(parents=True, exist_ok=True)
        dest = patient_dir / stored_name
        dest.write_bytes(data)

        sha256 = hashlib.sha256(data).hexdigest()
        return (
            True,
            {
                "stored_filename": stored_name,
                "mime_type": detected_mime,
                "file_size_bytes": len(data),
                "sha256_hash": sha256,
            },
            msg,
        )
    except Exception as exc:
        return False, {}, f"Unable to save medical record securely: {exc}"


def read_record_bytes(patient_id: int, stored_filename: str) -> Tuple[bool, bytes, str]:
    """Read file bytes only from the patient's private directory."""
    try:
        safe_name = Path(stored_filename).name
        target = get_upload_dir() / f"patient_{patient_id}" / safe_name
        if not target.exists():
            return False, b"", "Record file was not found in private storage."
        return True, target.read_bytes(), ""
    except Exception as exc:
        return False, b"", f"Error reading medical record file: {exc}"


def delete_record_file(patient_id: int, stored_filename: str) -> None:
    """Safely delete a private medical record file."""
    try:
        safe_name = Path(stored_filename).name
        target = get_upload_dir() / f"patient_{patient_id}" / safe_name
        if target.exists():
            target.unlink()
    except Exception:
        pass
