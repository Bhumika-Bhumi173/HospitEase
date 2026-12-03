"""Consent-enforced patient health records, uploaded medical document validation, and visit timeline."""

from __future__ import annotations

import logging
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple

from backend.utils.file_storage import (
    ALLOWED_RECORD_TYPES,
    delete_record_file,
    read_record_bytes,
    save_validated_record_file,
)
from database.connection import db_transaction, get_db_connection

logger = logging.getLogger("hospitease.services.records")


def upload_patient_document(
    patient_id: int,
    record_type: str,
    title: str,
    record_date: str,
    hospital_name: str,
    doctor_name: str,
    notes: str,
    original_filename: str,
    raw_bytes: bytes,
) -> Tuple[bool, Optional[Dict[str, Any]], str, int]:
    if record_type not in ALLOWED_RECORD_TYPES:
        return False, None, f"Invalid record type. Allowed: {', '.join(ALLOWED_RECORD_TYPES)}", 400
    if not (title or "").strip():
        return False, None, "Document title is required.", 400

    ok_save, meta, msg = save_validated_record_file(patient_id, original_filename, raw_bytes)
    if not ok_save:
        return False, None, msg, 400

    now = datetime.now().isoformat()
    with db_transaction() as conn:
        mr = conn.execute(
            """
            INSERT INTO patient_medical_records(patient_id, record_type, title, record_date, hospital_name, doctor_name, notes, created_at)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            """,
            (patient_id, record_type, title.strip(), record_date, hospital_name.strip(), doctor_name.strip(), notes.strip(), now),
        )
        mr_id = int(mr.lastrowid)
        doc_cur = conn.execute(
            """
            INSERT INTO uploaded_documents(
                patient_id, medical_record_id, record_type, title, record_date, hospital_name,
                doctor_name, notes, original_filename, stored_filename, mime_type,
                file_size_bytes, sha256_hash, created_at
            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """,
            (
                patient_id,
                mr_id,
                record_type,
                title.strip(),
                record_date,
                hospital_name.strip(),
                doctor_name.strip(),
                notes.strip(),
                original_filename,
                meta["stored_filename"],
                meta["mime_type"],
                meta["file_size_bytes"],
                meta["sha256_hash"],
                now,
            ),
        )
        doc_id = int(doc_cur.lastrowid)
        row = conn.execute("SELECT * FROM uploaded_documents WHERE id = %s", (doc_id,)).fetchone()

    return True, row, "Medical document validated and saved privately.", 201


def list_patient_documents(
    patient_id: int,
    record_type: Optional[str] = None,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
) -> Dict[str, Any]:
    sql = "SELECT * FROM uploaded_documents WHERE patient_id = %s"
    params: List[Any] = [patient_id]
    if record_type and record_type != "All":
        sql += " AND record_type = %s"
        params.append(record_type)
    if start_date:
        sql += " AND record_date >= %s"
        params.append(start_date)
    if end_date:
        sql += " AND record_date <= %s"
        params.append(end_date)

    with get_db_connection() as conn:
        docs = conn.execute(sql + " ORDER BY record_date DESC, created_at DESC", params).fetchall()
        visits = conn.execute(
            "SELECT * FROM patient_medical_records WHERE patient_id = %s ORDER BY record_date DESC",
            (patient_id,),
        ).fetchall()
    return {"documents": docs, "visit_records": visits}


def list_consented_documents_for_hospital(patient_id: int, hospital_id: int) -> Tuple[bool, List[Dict[str, Any]], str, int]:
    """Authorized hospital/doctor staff can access patient records ONLY when share_records=1 consent exists."""
    with get_db_connection() as conn:
        consent = conn.execute(
            """
            SELECT id FROM appointments
            WHERE patient_id = %s AND hospital_id = %s AND share_records = 1 AND status != 'Cancelled'
            LIMIT 1
            """,
            (patient_id, hospital_id),
        ).fetchone()
        if not consent:
            return False, [], "Access denied: patient has not consented to share medical records with this hospital.", 403
        docs = conn.execute(
            "SELECT * FROM uploaded_documents WHERE patient_id = %s ORDER BY record_date DESC",
            (patient_id,),
        ).fetchall()
    return True, docs, "Consented patient records loaded.", 200


def get_document_download(doc_id: int, actor: Dict[str, Any]) -> Tuple[bool, Optional[Dict[str, Any]], bytes, str, int]:
    with get_db_connection() as conn:
        doc = conn.execute("SELECT * FROM uploaded_documents WHERE id = %s", (doc_id,)).fetchone()
        if not doc:
            return False, None, b"", "Document not found.", 404
        pid = int(doc["patient_id"])
        role = (actor.get("role") or "").lower()
        if role == "patient":
            if int(actor["id"]) != pid:
                return False, None, b"", "Access denied: patients may only access their own records.", 403
        elif role in ("hospital", "doctor"):
            hosp_id = int(actor.get("hospital_id") or 0)
            consent = conn.execute(
                "SELECT id FROM appointments WHERE patient_id = %s AND hospital_id = %s AND share_records = 1 AND status != 'Cancelled' LIMIT 1",
                (pid, hosp_id),
            ).fetchone()
            if not consent:
                return False, None, b"", "Access denied: no active patient record-sharing consent for this hospital.", 403
        else:
            return False, None, b"", "Access denied: administrators do not access private clinical files.", 403

    ok_read, raw_bytes, err = read_record_bytes(pid, doc["stored_filename"])
    if not ok_read:
        return False, None, b"", err, 404
    return True, doc, raw_bytes, "", 200


def delete_patient_document(doc_id: int, patient_id: int) -> Tuple[bool, str, int]:
    with db_transaction() as conn:
        doc = conn.execute(
            "SELECT * FROM uploaded_documents WHERE id = %s AND patient_id = %s FOR UPDATE",
            (doc_id, patient_id),
        ).fetchone()
        if not doc:
            return False, "Document not found or permission denied.", 404
        stored = doc["stored_filename"]
        mr_id = doc.get("medical_record_id")
        conn.execute("DELETE FROM uploaded_documents WHERE id = %s AND patient_id = %s", (doc_id, patient_id))
        if mr_id:
            conn.execute("DELETE FROM patient_medical_records WHERE id = %s AND patient_id = %s", (int(mr_id), patient_id))
    delete_record_file(patient_id, stored)
    return True, "Medical document deleted permanently.", 200
