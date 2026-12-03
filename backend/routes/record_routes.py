"""Privacy-enforced health records and private document upload/download routes."""

from __future__ import annotations

from datetime import date

from flask import Blueprint, Response, g, jsonify, request

from backend.services.record_service import (
    delete_patient_document,
    get_document_download,
    list_consented_documents_for_hospital,
    list_patient_documents,
    upload_patient_document,
)
from backend.utils.security import require_auth

record_bp = Blueprint("records", __name__, url_prefix="/api/records")


@record_bp.get("")
@require_auth(roles=["patient", "hospital"])
def get_records():
    role = g.current_user["role"].lower()
    if role == "patient":
        rec_type = request.args.get("record_type")
        start_d = request.args.get("start_date")
        end_d = request.args.get("end_date")
        res = list_patient_documents(int(g.current_user["id"]), rec_type, start_d, end_d)
        return jsonify({"ok": True, **res}), 200

    patient_id = request.args.get("patient_id", type=int)
    if not patient_id:
        return jsonify({"ok": False, "error": "patient_id query parameter is required for hospital record lookup."}), 400
    hosp_id = int(g.current_user.get("hospital_id") or 0)
    ok, docs, msg, status = list_consented_documents_for_hospital(patient_id, hosp_id)
    return jsonify({"ok": ok, "documents": docs, "message": msg, **({} if ok else {"error": msg})}), status


@record_bp.post("/upload")
@require_auth(roles=["patient"])
def upload_record():
    if "file" not in request.files:
        return jsonify({"ok": False, "error": "No file attached in request."}), 400
    f = request.files["file"]
    raw_bytes = f.read()
    record_type = request.form.get("record_type", "Lab Report")
    title = request.form.get("title", f.filename or "Medical Document")
    rec_date = request.form.get("record_date") or date.today().isoformat()
    hosp_name = request.form.get("hospital_name", "")
    doc_name = request.form.get("doctor_name", "")
    notes = request.form.get("notes", "")

    ok, doc, msg, status = upload_patient_document(
        patient_id=int(g.current_user["id"]),
        record_type=record_type,
        title=title,
        record_date=rec_date,
        hospital_name=hosp_name,
        doctor_name=doc_name,
        notes=notes,
        original_filename=f.filename or "upload.pdf",
        raw_bytes=raw_bytes,
    )
    return jsonify({"ok": ok, "document": doc, "message": msg, **({} if ok else {"error": msg})}), status


@record_bp.get("/<int:doc_id>/download")
@require_auth(roles=["patient", "hospital"])
def download_record(doc_id: int):
    ok, doc, raw_bytes, msg, status = get_document_download(doc_id, g.current_user)
    if not ok or doc is None:
        return jsonify({"ok": False, "error": msg}), status
    return Response(
        raw_bytes,
        mimetype=doc["mime_type"],
        headers={"Content-Disposition": f'attachment; filename="{doc["original_filename"]}"'},
    )


@record_bp.delete("/<int:doc_id>")
@require_auth(roles=["patient"])
def delete_record(doc_id: int):
    ok, msg, status = delete_patient_document(doc_id, int(g.current_user["id"]))
    return jsonify({"ok": ok, "message": msg, **({} if ok else {"error": msg})}), status
