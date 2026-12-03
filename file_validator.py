"""Content-based medical file validation (magic-byte verification) and safe storage."""

from __future__ import annotations

import hashlib
import re
import uuid
from pathlib import Path
from typing import Tuple

from config import MAX_UPLOAD_BYTES, UPLOAD_DIR, ensure_directories


SIGNATURES = {
    "application/pdf": [b"%PDF-"],
    "image/png": [b"\x89PNG\r\n\x1a\n"],
    "image/jpeg": [b"\xff\xd8\xff"],
}

ALLOWED_EXTENSIONS = {
    "application/pdf": ".pdf",
    "image/png": ".png",
    "image/jpeg": ".jpg",
}


def detect_mime_from_bytes(data: bytes) -> str:
    """Inspect magic bytes at the start of the file buffer to determine true file type."""
    if not data:
        return ""
    head = data[:16]
    for mime, prefixes in SIGNATURES.items():
        for prefix in prefixes:
            if head.startswith(prefix):
                return mime
    # Some PDFs have leading whitespace/BOM before %PDF-
    if b"%PDF-" in data[:1024]:
        return "application/pdf"
    return ""


def validate_and_save_record(
    patient_id: int,
    original_filename: str,
    file_bytes: bytes,
) -> Tuple[bool, str, dict]:
    """Validate uploaded file strictly by content bytes, size, and safe filename.

    Returns:
        (ok, message, metadata_dict)
    """
    if not file_bytes:
        return False, "The uploaded file is empty.", {}

    if len(file_bytes) > MAX_UPLOAD_BYTES:
        mb = MAX_UPLOAD_BYTES // (1024 * 1024)
        return False, f"File exceeds the maximum allowed size of {mb} MB.", {}

    detected_mime = detect_mime_from_bytes(file_bytes)
    if detected_mime not in ALLOWED_EXTENSIONS:
        return (
            False,
            "Unsupported or invalid file content. Only genuine PDF, PNG, and JPG/JPEG files are accepted (verified by file content, not extension).",
            {},
        )

    # Double-check extension matches detected content if extension is present
    ext = Path(original_filename or "").suffix.lower()
    if ext:
        expected_exts = {
            "application/pdf": {".pdf"},
            "image/png": {".png"},
            "image/jpeg": {".jpg", ".jpeg"},
        }[detected_mime]
        if ext not in expected_exts:
            return (
                False,
                f"File extension '{ext}' does not match the actual file content ({detected_mime}). Upload rejected for security.",
                {},
            )

    ensure_directories()
    patient_dir = UPLOAD_DIR / f"patient_{patient_id}"
    patient_dir.mkdir(parents=True, exist_ok=True)

    safe_stem = re.sub(r"[^A-Za-z0-9_-]", "_", Path(original_filename or "record").stem)[:40] or "record"
    canonical_ext = ALLOWED_EXTENSIONS[detected_mime]
    stored_name = f"{safe_stem}_{uuid.uuid4().hex[:8]}{canonical_ext}"
    target_path = patient_dir / stored_name

    try:
        target_path.write_bytes(file_bytes)
    except Exception as exc:
        return False, f"Could not store the uploaded file safely: {exc}", {}

    sha256_hash = hashlib.sha256(file_bytes).hexdigest()
    return (
        True,
        "File validated by content and stored securely.",
        {
            "file_name": f"{safe_stem}{canonical_ext}",
            "mime_type": detected_mime,
            "file_size": len(file_bytes),
            "file_path": str(target_path),
            "sha256": sha256_hash,
        },
    )
