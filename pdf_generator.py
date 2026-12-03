"""PDF and Print-ready HTML generators for Appointment Token Slips and Prescription Slips."""

from __future__ import annotations

import html as html_lib
import io
import json
import tempfile
from pathlib import Path
from typing import Any, Dict, List

import qrcode
from fpdf import FPDF


def _latin1_safe(text: Any) -> str:
    """Ensure text renders safely in standard FPDF core fonts without crashing on symbols."""
    raw = str(text or "")
    replacements = {
        "₹": "Rs.",
        "—": "-",
        "–": "-",
        "•": "*",
        "’": "'",
        "‘": "'",
        "“": '"',
        "”": '"',
        "°": " deg ",
        "➜": "->",
    }
    for src, dst in replacements.items():
        raw = raw.replace(src, dst)
    return raw.encode("latin-1", "replace").decode("latin-1")


def _make_qr_png_path(payload: str) -> str:
    qr = qrcode.QRCode(version=1, box_size=5, border=2)
    qr.add_data(payload)
    qr.make(fit=True)
    img = qr.make_image(fill_color="#0f172a", back_color="white")
    tmp = tempfile.NamedTemporaryFile(suffix=".png", delete=False)
    img.save(tmp.name)
    tmp.close()
    return tmp.name


def generate_token_slip_pdf(appt: Dict[str, Any]) -> bytes:
    """Generate a clean downloadable Digital Appointment Token Slip PDF."""
    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=14)
    pdf.add_page()

    # Header banner
    pdf.set_fill_color(13, 148, 136)
    pdf.rect(0, 0, 210, 32, style="F")
    pdf.set_text_color(255, 255, 255)
    pdf.set_font("Helvetica", "B", 18)
    pdf.set_xy(14, 8)
    pdf.cell(140, 8, "HospitEase - Digital OPD Token Slip")
    pdf.set_font("Helvetica", "", 10)
    pdf.set_xy(14, 18)
    pdf.cell(140, 6, "Smart Hospital Discovery & Remote Consultation Booking")

    # Token Badge
    pdf.set_fill_color(240, 253, 250)
    pdf.set_draw_color(13, 148, 136)
    pdf.rect(14, 40, 125, 28, style="FD")
    pdf.set_text_color(15, 118, 110)
    pdf.set_font("Helvetica", "B", 11)
    pdf.set_xy(18, 44)
    pdf.cell(115, 6, f"BOOKING ID: {_latin1_safe(appt.get('booking_code'))}")
    pdf.set_font("Helvetica", "B", 22)
    pdf.set_xy(18, 52)
    pdf.cell(115, 11, f"OPD TOKEN: {_latin1_safe(appt.get('token_number'))}")

    # QR code
    qr_payload = (
        f"HospitEase|{appt.get('booking_code')}|{appt.get('token_number')}|"
        f"{appt.get('appt_date')}|{appt.get('time_slot')}"
    )
    qr_path = _make_qr_png_path(qr_payload)
    try:
        pdf.image(qr_path, x=152, y=38, w=42, h=42)
    finally:
        try:
            Path(qr_path).unlink(missing_ok=True)
        except Exception:
            pass

    pdf.set_text_color(15, 23, 42)
    pdf.set_xy(14, 76)
    pdf.set_font("Helvetica", "B", 12)
    pdf.cell(0, 8, "Appointment & Visit Duration Summary", ln=True)
    pdf.set_draw_color(203, 213, 225)
    pdf.line(14, pdf.get_y(), 196, pdf.get_y())
    pdf.ln(3)

    rows = [
        ("Hospital", f"{appt.get('hospital_name', '')}"),
        ("Hospital Address", f"{appt.get('hospital_address', '')}"),
        ("Doctor", f"{appt.get('doctor_name', '')} ({appt.get('specialization', '')})"),
        ("Qualification / Reg", f"{appt.get('qualification', '')} | {appt.get('reg_number', '')}"),
        ("Patient Name", f"{appt.get('patient_name', '')} (Age: {appt.get('patient_age', '-')}, {appt.get('patient_gender', '-')})"),
        ("ABHA Health ID", f"{appt.get('patient_abha') or 'Not Linked'}"),
        ("Date & Time Slot", f"{appt.get('appt_date', '')} at {appt.get('time_slot', '')}"),
        ("Estimated Wait Time", f"~{appt.get('est_wait_mins', 15)} minutes"),
        ("Consultation Duration", f"~{appt.get('est_duration_mins', 15)} minutes"),
        ("Total Est. Hospital Visit", f"~{appt.get('visit_duration_mins', 30)} minutes"),
        ("Consultation Fee", f"Rs. {appt.get('consultation_fee', 0)}"),
        ("Reason for Visit", f"{appt.get('reason', 'General Consultation')}"),
        ("Record Sharing Consent", "Granted by Patient" if appt.get("share_records") else "Private (Not Shared)"),
    ]

    for label, val in rows:
        pdf.set_font("Helvetica", "B", 10)
        pdf.set_text_color(71, 85, 105)
        pdf.cell(52, 7, _latin1_safe(label + ":"), border=0)
        pdf.set_font("Helvetica", "", 10)
        pdf.set_text_color(15, 23, 42)
        pdf.multi_cell(130, 7, _latin1_safe(val), border=0)

    pdf.ln(6)
    pdf.set_fill_color(248, 250, 252)
    pdf.set_font("Helvetica", "I", 9)
    pdf.set_text_color(71, 85, 105)
    pdf.multi_cell(
        182,
        5.5,
        "Please arrive 10 minutes before your slot. Track your live OPD queue number on HospitEase to avoid waiting in hospital corridors. Emergency Helpline: 112 / 108.",
        border=1,
        fill=True,
    )
    return bytes(pdf.output())


def generate_prescription_pdf(rx: Dict[str, Any]) -> bytes:
    """Generate a clean, professional, human-readable Prescription Slip PDF with Simple-English guide."""
    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=14)
    pdf.add_page()

    # Header Letterhead
    pdf.set_fill_color(15, 118, 110)
    pdf.rect(0, 0, 210, 34, style="F")
    pdf.set_text_color(255, 255, 255)
    pdf.set_font("Helvetica", "B", 16)
    pdf.set_xy(14, 7)
    pdf.cell(145, 8, _latin1_safe(rx.get("hospital_name", "HospitEase Partner Hospital")))
    pdf.set_font("Helvetica", "", 9.5)
    pdf.set_xy(14, 16)
    pdf.cell(145, 5, _latin1_safe(rx.get("hospital_address", "")))
    pdf.set_xy(14, 22)
    pdf.cell(145, 5, _latin1_safe(f"Phone: {rx.get('hospital_phone', '')} | Rx ID: {rx.get('prescription_code', '')}"))

    # Doctor & Patient Metadata Box
    pdf.set_text_color(15, 23, 42)
    pdf.set_xy(14, 40)
    pdf.set_fill_color(248, 250, 252)
    pdf.set_draw_color(203, 213, 225)
    pdf.rect(14, 40, 182, 32, style="FD")

    pdf.set_font("Helvetica", "B", 11)
    pdf.set_xy(18, 43)
    pdf.cell(90, 6, _latin1_safe(rx.get("doctor_name", "")))
    pdf.set_font("Helvetica", "", 9.5)
    pdf.set_xy(18, 49)
    pdf.cell(90, 5, _latin1_safe(f"{rx.get('specialization', '')} | {rx.get('qualification', '')}"))
    pdf.set_xy(18, 55)
    pdf.cell(90, 5, _latin1_safe(f"NMC/State Reg: {rx.get('reg_number', '')}"))
    pdf.set_xy(18, 61)
    pdf.cell(90, 5, _latin1_safe(f"Consultation Date: {rx.get('appt_date', '')}"))

    pdf.set_font("Helvetica", "B", 10.5)
    pdf.set_xy(114, 43)
    pdf.cell(78, 6, _latin1_safe(f"Patient: {rx.get('patient_name', '')}"))
    pdf.set_font("Helvetica", "", 9.5)
    pdf.set_xy(114, 49)
    pdf.cell(78, 5, _latin1_safe(f"Age/Gender: {rx.get('patient_age', '-')} yrs / {rx.get('patient_gender', '-')}"))
    pdf.set_xy(114, 55)
    pdf.cell(78, 5, _latin1_safe(f"ABHA ID: {rx.get('patient_abha') or 'Not Linked'}"))
    pdf.set_xy(114, 61)
    pdf.cell(78, 5, _latin1_safe(f"Booking Ref: {rx.get('booking_code', '')}"))

    # Diagnosis & Vitals
    pdf.set_xy(14, 78)
    pdf.set_font("Helvetica", "B", 11)
    pdf.set_text_color(15, 118, 110)
    pdf.cell(0, 7, "Diagnosis & Clinical Vitals", ln=True)
    pdf.set_text_color(15, 23, 42)
    pdf.set_font("Helvetica", "B", 10)
    pdf.multi_cell(182, 6, _latin1_safe(f"Diagnosis: {rx.get('diagnosis', '')}"))

    vitals: Dict[str, Any] = rx.get("vitals") or {}
    if isinstance(vitals, str):
        try:
            vitals = json.loads(vitals)
        except Exception:
            vitals = {}
    if vitals:
        vitals_str = " | ".join(f"{k}: {v}" for k, v in vitals.items() if v)
        pdf.set_font("Helvetica", "", 9.5)
        pdf.set_text_color(71, 85, 105)
        pdf.multi_cell(182, 6, _latin1_safe(f"Vitals: {vitals_str}"))

    pdf.ln(3)

    # Prescribed Medicines Table
    pdf.set_font("Helvetica", "B", 11)
    pdf.set_text_color(15, 118, 110)
    pdf.cell(0, 7, "Prescribed Medicines (Rx)", ln=True)

    col_widths = [48, 22, 42, 20, 50]
    headers = ["Medicine", "Dosage", "Timings & Meal", "Days", "Instructions"]
    pdf.set_fill_color(13, 148, 136)
    pdf.set_text_color(255, 255, 255)
    pdf.set_font("Helvetica", "B", 9)
    for w, h_txt in zip(col_widths, headers):
        pdf.cell(w, 7.5, h_txt, border=1, fill=True)
    pdf.ln()

    medicines: List[Dict[str, Any]] = rx.get("medicines") or []
    pdf.set_text_color(15, 23, 42)
    pdf.set_font("Helvetica", "", 8.8)
    for idx, med in enumerate(medicines):
        fill = idx % 2 == 1
        pdf.set_fill_color(248, 250, 252)
        name = _latin1_safe(med.get("name", ""))[:32]
        dosage = _latin1_safe(med.get("dosage", ""))[:16]
        timings = _latin1_safe(f"{med.get('timings', '')} ({med.get('meal', 'After Food')})")[:30]
        days = _latin1_safe(f"{med.get('duration_days', '')} d")
        instr = _latin1_safe(med.get("instructions", "") or med.get("purpose", ""))[:38]
        pdf.cell(col_widths[0], 7, name, border=1, fill=fill)
        pdf.cell(col_widths[1], 7, dosage, border=1, fill=fill)
        pdf.cell(col_widths[2], 7, timings, border=1, fill=fill)
        pdf.cell(col_widths[3], 7, days, border=1, fill=fill)
        pdf.cell(col_widths[4], 7, instr, border=1, fill=fill)
        pdf.ln()

    pdf.ln(4)

    # Doctor General Instructions & Follow-Up
    if rx.get("instructions"):
        pdf.set_font("Helvetica", "B", 10)
        pdf.set_text_color(15, 23, 42)
        pdf.cell(0, 6, "Doctor's Medical Instructions:", ln=True)
        pdf.set_font("Helvetica", "", 9.5)
        pdf.multi_cell(182, 5.5, _latin1_safe(rx["instructions"]))
        pdf.ln(2)

    if rx.get("follow_up_date"):
        pdf.set_font("Helvetica", "B", 10)
        pdf.set_text_color(180, 83, 9)
        pdf.cell(0, 6, _latin1_safe(f"Follow-Up Appointment Date: {rx['follow_up_date']}"), ln=True)
        pdf.ln(2)

    # Simple-English Explanation Box
    simple_exp = rx.get("simple_explanation") or ""
    if simple_exp:
        pdf.set_fill_color(240, 253, 250)
        pdf.set_draw_color(13, 148, 136)
        pdf.set_font("Helvetica", "B", 10)
        pdf.set_text_color(15, 118, 110)
        pdf.cell(182, 7, "Simple-English Guide (How to Follow This Prescription)", border="LTR", ln=True, fill=True)
        pdf.set_font("Helvetica", "", 9.2)
        pdf.set_text_color(15, 23, 42)
        pdf.multi_cell(182, 5.2, _latin1_safe(simple_exp), border="LBR", fill=True)
        pdf.ln(4)

    # QR & Signature Footer
    qr_path = _make_qr_png_path(f"HospitEaseRx|{rx.get('prescription_code')}|{rx.get('doctor_name')}")
    y_now = pdf.get_y()
    if y_now < 245:
        try:
            pdf.image(qr_path, x=14, y=y_now, w=24, h=24)
        finally:
            try:
                Path(qr_path).unlink(missing_ok=True)
            except Exception:
                pass
        pdf.set_xy(130, y_now + 8)
        pdf.set_font("Helvetica", "B", 10)
        pdf.cell(66, 6, _latin1_safe(rx.get("doctor_name", "")), align="R", ln=True)
        pdf.set_x(130)
        pdf.set_font("Helvetica", "", 8.5)
        pdf.cell(66, 5, _latin1_safe(f"Reg: {rx.get('reg_number', '')} (Digitally Issued)"), align="R")

    return bytes(pdf.output())


def build_printable_prescription_html(rx: Dict[str, Any]) -> str:
    """Build a crisp print-ready HTML slip with one-click Print button."""
    e = html_lib.escape
    vitals = rx.get("vitals") or {}
    vitals_html = " | ".join(f"<strong>{e(str(k))}:</strong> {e(str(v))}" for k, v in vitals.items() if v)
    meds_rows = ""
    for m in rx.get("medicines") or []:
        meds_rows += f"""
        <tr>
          <td><strong>{e(str(m.get('name', '')))}</strong></td>
          <td>{e(str(m.get('dosage', '')))}</td>
          <td>{e(str(m.get('timings', '')))}<br><small>{e(str(m.get('meal', 'After Food')))}</small></td>
          <td>{e(str(m.get('duration_days', '')))} days</td>
          <td>{e(str(m.get('instructions', '') or m.get('purpose', '')))}</td>
        </tr>
        """
    simple_exp = e(str(rx.get("simple_explanation", ""))).replace("\n", "<br>")
    return f"""
    <div id="rx-slip" style="font-family:'Segoe UI',Arial,sans-serif;border:1px solid #cbd5e1;border-radius:12px;overflow:hidden;background:#ffffff;color:#0f172a;">
      <div style="background:linear-gradient(135deg,#0f766e,#0d9488);color:white;padding:16px 20px;display:flex;justify-content:space-between;align-items:center;">
        <div>
          <div style="font-size:19px;font-weight:700;">{e(str(rx.get('hospital_name', '')))}</div>
          <div style="font-size:12px;opacity:0.9;">{e(str(rx.get('hospital_address', '')))} • Tel: {e(str(rx.get('hospital_phone', '')))}</div>
        </div>
        <div style="text-align:right;">
          <div style="font-size:12px;opacity:0.9;">PRESCRIPTION ID</div>
          <div style="font-size:15px;font-weight:700;">{e(str(rx.get('prescription_code', '')))}</div>
        </div>
      </div>
      <div style="padding:16px 20px;">
        <div style="display:flex;justify-content:space-between;flex-wrap:wrap;gap:12px;background:#f8fafc;padding:12px;border-radius:8px;border:1px solid #e2e8f0;margin-bottom:14px;">
          <div>
            <strong>{e(str(rx.get('doctor_name', '')))}</strong><br>
            <span style="font-size:13px;color:#475569;">{e(str(rx.get('specialization', '')))} • {e(str(rx.get('qualification', '')))}</span><br>
            <span style="font-size:12px;color:#64748b;">Reg No: {e(str(rx.get('reg_number', '')))}</span>
          </div>
          <div style="text-align:right;">
            <strong>Patient: {e(str(rx.get('patient_name', '')))}</strong><br>
            <span style="font-size:13px;color:#475569;">Age/Gender: {e(str(rx.get('patient_age', '-')))} / {e(str(rx.get('patient_gender', '-')))}</span><br>
            <span style="font-size:12px;color:#64748b;">Date: {e(str(rx.get('appt_date', '')))} • ABHA: {e(str(rx.get('patient_abha') or 'N/A'))}</span>
          </div>
        </div>

        <div style="margin-bottom:12px;">
          <div style="font-size:14px;"><strong>Diagnosis:</strong> {e(str(rx.get('diagnosis', '')))}</div>
          <div style="font-size:13px;color:#475569;margin-top:4px;">{vitals_html}</div>
        </div>

        <table style="width:100%;border-collapse:collapse;font-size:13px;margin-bottom:14px;">
          <thead>
            <tr style="background:#0f766e;color:white;text-align:left;">
              <th style="padding:8px;border:1px solid #0f766e;">Medicine</th>
              <th style="padding:8px;border:1px solid #0f766e;">Dosage</th>
              <th style="padding:8px;border:1px solid #0f766e;">Timings</th>
              <th style="padding:8px;border:1px solid #0f766e;">Duration</th>
              <th style="padding:8px;border:1px solid #0f766e;">Instructions</th>
            </tr>
          </thead>
          <tbody>{meds_rows}</tbody>
        </table>

        <div style="font-size:13px;margin-bottom:12px;">
          <strong>Medical Advice:</strong> {e(str(rx.get('instructions', 'None')))}<br>
          <strong>Follow-Up Date:</strong> <span style="color:#b45309;font-weight:600;">{e(str(rx.get('follow_up_date') or 'As advised'))}</span>
        </div>

        <div style="background:#f0fdfa;border:1px solid #99f6e4;border-radius:8px;padding:12px;font-size:13px;margin-bottom:12px;">
          <strong style="color:#0f766e;">Simple-English Explanation for Patient:</strong><br>
          <div style="margin-top:4px;line-height:1.5;">{simple_exp}</div>
        </div>

        <button onclick="const w=window.open('','','width=850,height=700');w.document.write(document.getElementById('rx-slip').outerHTML);w.document.close();w.focus();w.print();"
          style="background:#0284c7;color:white;border:none;padding:9px 18px;border-radius:8px;font-weight:600;cursor:pointer;font-size:13px;">
          🖨️ Print Prescription Slip
        </button>
      </div>
    </div>
    """


def build_printable_token_html(appt: Dict[str, Any]) -> str:
    """Build a print-ready HTML OPD Token Slip."""
    e = html_lib.escape
    return f"""
    <div id="token-slip" style="font-family:'Segoe UI',Arial,sans-serif;border:2px solid #0d9488;border-radius:12px;padding:18px;background:#ffffff;color:#0f172a;">
      <div style="display:flex;justify-content:space-between;align-items:center;border-bottom:1px solid #e2e8f0;padding-bottom:10px;margin-bottom:12px;">
        <div>
          <div style="font-size:18px;font-weight:700;color:#0f766e;">HospitEase OPD Token Slip</div>
          <div style="font-size:12px;color:#64748b;">Booking Ref: {e(str(appt.get('booking_code', '')))}</div>
        </div>
        <div style="background:#ccfbf1;color:#0f766e;padding:8px 14px;border-radius:8px;font-size:20px;font-weight:800;">
          {e(str(appt.get('token_number', '')))}
        </div>
      </div>
      <div style="font-size:13px;line-height:1.7;">
        <strong>Hospital:</strong> {e(str(appt.get('hospital_name', '')))}<br>
        <strong>Doctor:</strong> {e(str(appt.get('doctor_name', '')))} ({e(str(appt.get('specialization', '')))})<br>
        <strong>Patient:</strong> {e(str(appt.get('patient_name', '')))} • ABHA: {e(str(appt.get('patient_abha') or 'Not Linked'))}<br>
        <strong>Date & Slot:</strong> {e(str(appt.get('appt_date', '')))} at {e(str(appt.get('time_slot', '')))}<br>
        <strong>Est. Wait:</strong> ~{e(str(appt.get('est_wait_mins', 15)))} mins • <strong>Consultation:</strong> ~{e(str(appt.get('est_duration_mins', 15)))} mins • <strong>Total Visit Duration:</strong> ~{e(str(appt.get('visit_duration_mins', 30)))} mins
      </div>
      <button onclick="const w=window.open('','','width=700,height=550');w.document.write(document.getElementById('token-slip').outerHTML);w.document.close();w.focus();w.print();"
        style="margin-top:12px;background:#0f766e;color:white;border:none;padding:8px 16px;border-radius:8px;font-weight:600;cursor:pointer;font-size:13px;">
        🖨️ Print Token Slip
      </button>
    </div>
    """
