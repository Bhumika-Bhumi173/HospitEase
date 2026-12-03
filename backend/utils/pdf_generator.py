"""Professional PDF and Print-ready HTML generators for Appointment Token Slips and Digital Prescriptions."""

from __future__ import annotations

import html
import textwrap
import zlib
from typing import Any, Dict, List


def _ascii_safe(text: Any) -> str:
    """Sanitize text to Latin-1/ASCII safe characters for standard PDF Helvetica fonts."""
    s = str(text or "")
    replacements = {
        "₹": "Rs.",
        "–": "-",
        "—": "-",
        "•": "*",
        "’": "'",
        "‘": "'",
        "“": '"',
        "”": '"',
        "°": " deg",
    }
    for k, v in replacements.items():
        s = s.replace(k, v)
    return s.encode("latin-1", errors="replace").decode("latin-1")


class _PurePythonPDF:
    """Zero-dependency pure-Python PDF 1.4 generator with clean layout and multi-page support."""

    def __init__(self) -> None:
        self.pages: List[List[str]] = [[]]
        self.y = 790.0
        self.margin = 42.0
        self.width = 595.28

    def _cur(self) -> List[str]:
        return self.pages[-1]

    def _ensure_space(self, needed: float) -> None:
        if self.y - needed < 50.0:
            self.pages.append([])
            self.y = 790.0

    @staticmethod
    def _esc(text: str) -> str:
        return _ascii_safe(text).replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")

    def draw_banner(self, title: str, subtitle: str, rgb: tuple = (0.04, 0.42, 0.58)) -> None:
        r, g, b = rgb
        self._cur().append(f"{r:.3f} {g:.3f} {b:.3f} rg 36 742 523 64 re f")
        self._cur().append(f"1 1 1 rg BT /F2 18 Tf 50 780 Td ({self._esc(title)}) Tj ET")
        self._cur().append(f"0.88 0.96 1 rg BT /F1 10 Tf 50 760 Td ({self._esc(subtitle)}) Tj ET")
        self.y = 720.0

    def draw_section(self, heading: str) -> None:
        self._ensure_space(34)
        self.y -= 6
        self._cur().append("0.92 0.96 0.99 rg 40 %.2f 515 20 re f" % (self.y - 5))
        self._cur().append(f"0.05 0.32 0.48 rg BT /F2 11 Tf 46 {self.y:.2f} Td ({self._esc(heading)}) Tj ET")
        self.y -= 22

    def draw_kv(self, label: str, value: str) -> None:
        wrapped = textwrap.wrap(_ascii_safe(value), width=74) or ["-"]
        self._ensure_space(16 * len(wrapped) + 4)
        self._cur().append(f"0.15 0.18 0.22 rg BT /F2 10 Tf 46 {self.y:.2f} Td ({self._esc(label + ':')}) Tj ET")
        for idx, line in enumerate(wrapped):
            x = 175 if idx == 0 else 175
            self._cur().append(f"0.10 0.12 0.15 rg BT /F1 10 Tf {x} {self.y:.2f} Td ({self._esc(line)}) Tj ET")
            self.y -= 14

    def draw_paragraph(self, text: str, font_size: int = 10, indent: int = 46, width_chars: int = 92) -> None:
        for para in _ascii_safe(text).splitlines() or [""]:
            lines = textwrap.wrap(para, width=width_chars) or [""]
            for line in lines:
                self._ensure_space(15)
                self._cur().append(f"0.12 0.14 0.18 rg BT /F1 {font_size} Tf {indent} {self.y:.2f} Td ({self._esc(line)}) Tj ET")
                self.y -= 14

    def draw_table(self, headers: List[str], rows: List[List[str]], col_widths: List[int]) -> None:
        total_w = sum(col_widths)
        self._ensure_space(28)
        self._cur().append(f"0.05 0.38 0.55 rg 40 {self.y - 5:.2f} {total_w} 20 re f")
        cx = 44.0
        for h, w in zip(headers, col_widths):
            self._cur().append(f"1 1 1 rg BT /F2 9 Tf {cx:.2f} {self.y:.2f} Td ({self._esc(h)}) Tj ET")
            cx += w
        self.y -= 20

        for r_idx, row in enumerate(rows):
            wrapped_cols = [
                textwrap.wrap(_ascii_safe(val), width=max(8, int(w / 5.4))) or ["-"]
                for val, w in zip(row, col_widths)
            ]
            max_lines = max(len(c) for c in wrapped_cols)
            row_h = max_lines * 13 + 8
            self._ensure_space(row_h + 4)

            if r_idx % 2 == 0:
                self._cur().append(f"0.97 0.98 0.99 rg 40 {self.y - row_h + 12:.2f} {total_w} {row_h} re f")
            self._cur().append(
                f"0.82 0.86 0.90 RG 0.5 w 40 {self.y - row_h + 12:.2f} {total_w} {row_h} re S"
            )

            for line_i in range(max_lines):
                cx = 44.0
                ly = self.y - (line_i * 13)
                for col_lines, w in zip(wrapped_cols, col_widths):
                    txt = col_lines[line_i] if line_i < len(col_lines) else ""
                    if txt:
                        self._cur().append(f"0.12 0.14 0.18 rg BT /F1 8.5 Tf {cx:.2f} {ly:.2f} Td ({self._esc(txt)}) Tj ET")
                    cx += w
            self.y -= row_h

    def draw_footer(self, footer_text: str) -> None:
        for p in self.pages:
            p.append("0.75 0.80 0.85 RG 0.5 w 40 36 m 555 36 l S")
            p.append(f"0.40 0.45 0.50 rg BT /F1 8 Tf 42 22 Td ({self._esc(footer_text)}) Tj ET")

    def to_bytes(self) -> bytes:
        objects: List[bytes] = []

        def add_obj(body: bytes) -> int:
            objects.append(body)
            return len(objects)

        f1_id = add_obj(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>")
        f2_id = add_obj(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold >>")

        page_ids: List[int] = []
        pages_placeholder_idx = add_obj(b"")  # placeholder for /Pages

        for cmds in self.pages:
            stream_data = "\n".join(cmds).encode("latin-1", errors="replace")
            compressed = zlib.compress(stream_data)
            content_id = add_obj(
                b"<< /Length " + str(len(compressed)).encode("ascii") + b" /Filter /FlateDecode >>\nstream\n"
                + compressed + b"\nendstream"
            )
            page_id = add_obj(
                f"<< /Type /Page /Parent {pages_placeholder_idx} 0 R "
                f"/MediaBox [0 0 595.28 841.89] "
                f"/Resources << /Font << /F1 {f1_id} 0 R /F2 {f2_id} 0 R >> >> "
                f"/Contents {content_id} 0 R >>".encode("ascii")
            )
            page_ids.append(page_id)

        kids = " ".join(f"{pid} 0 R" for pid in page_ids)
        objects[pages_placeholder_idx - 1] = f"<< /Type /Pages /Kids [{kids}] /Count {len(page_ids)} >>".encode("ascii")
        catalog_id = add_obj(f"<< /Type /Catalog /Pages {pages_placeholder_idx} 0 R >>".encode("ascii"))

        out = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
        offsets = [0]
        for idx, obj in enumerate(objects, start=1):
            offsets.append(len(out))
            out.extend(f"{idx} 0 obj\n".encode("ascii"))
            out.extend(obj)
            out.extend(b"\nendobj\n")

        xref_pos = len(out)
        out.extend(f"xref\n0 {len(objects) + 1}\n0000000000 65535 f \n".encode("ascii"))
        for off in offsets[1:]:
            out.extend(f"{off:010d} 00000 n \n".encode("ascii"))
        out.extend(
            f"trailer\n<< /Size {len(objects) + 1} /Root {catalog_id} 0 R >>\nstartxref\n{xref_pos}\n%%EOF".encode("ascii")
        )
        return bytes(out)


def generate_token_slip_pdf(appt: Dict[str, Any], patient: Dict[str, Any]) -> bytes:
    """Generate a downloadable PDF appointment token slip."""
    pdf = _PurePythonPDF()
    pdf.draw_banner(
        "HospitEase - Digital OPD Appointment Token",
        "Find hospitals. Book doctors. Skip queues. | Smart Healthcare Portal",
        rgb=(0.05, 0.39, 0.56),
    )
    pdf.draw_section("CONFIRMED TOKEN & VISIT WINDOW")
    pdf.draw_kv("OPD Token Number", f"TOKEN #{appt.get('token_number', 1):02d}")
    pdf.draw_kv("Booking Reference", str(appt.get("booking_code", "")))
    pdf.draw_kv("Status", str(appt.get("status", "Booked")))
    pdf.draw_kv("Consultation Date", str(appt.get("appointment_date", "")))
    pdf.draw_kv("Reporting Time", f"{appt.get('reporting_time', appt.get('slot_time', ''))} (arrive 15 mins early)")
    pdf.draw_kv("Est. Consult Time", f"{appt.get('estimated_consult_time', appt.get('slot_time', ''))} (Estimated only - not guaranteed)")
    if appt.get("visiting_hours"):
        pdf.draw_kv("Doctor Visiting Hours", str(appt.get("visiting_hours", "")))
    if appt.get("queue_position") is not None:
        pdf.draw_kv("Queue Position", f"Position #{appt.get('queue_position')} ({appt.get('patients_ahead', 0)} ahead)")
    pdf.draw_kv("Est. Visit Duration", f"{appt.get('estimated_duration_mins', 15)} mins consultation")
    pdf.draw_kv("Visit Mode", str(appt.get("visit_type", "In-Person OPD")))

    pdf.draw_section("PATIENT DETAILS")
    pdf.draw_kv("Patient Name & ID", f"{patient.get('full_name', '')} (Patient ID: #{patient.get('id', '')})")
    pdf.draw_kv("Age / Gender", f"{patient.get('age', '')} yrs / {patient.get('gender', '')}")
    pdf.draw_kv("Phone", str(patient.get("phone", "")))
    if patient.get("abha_number"):
        pdf.draw_kv("ABHA Health ID", f"{patient['abha_number']} ({patient.get('abha_address', '')})")
    pdf.draw_kv("Record Consent", "Shared with doctor" if appt.get("share_records") else "Private (Not shared)")

    pdf.draw_section("HOSPITAL & DOCTOR DETAILS")
    pdf.draw_kv("Hospital", str(appt.get("hospital_name", "")))
    pdf.draw_kv("Address", str(appt.get("hospital_address", "")))
    pdf.draw_kv("Hospital Phone", str(appt.get("hospital_phone", "")))
    pdf.draw_kv("Consulting Doctor", f"{appt.get('doctor_name', '')} ({appt.get('qualification', '')})")
    pdf.draw_kv("Specialization", str(appt.get("specialization", "")))
    pdf.draw_kv("NMC Reg. No.", str(appt.get("nmc_reg_no", "")))
    pdf.draw_kv("Consultation Fee", f"Rs. {appt.get('consultation_fee', 0)}")
    pdf.draw_kv("Visit Reason", str(appt.get("reason", "")))

    pdf.draw_footer("Please arrive 15 minutes before your slot. Track live OPD queue on HospitEase | Emergency Helpline: 112 / 108")
    return pdf.to_bytes()


def generate_prescription_pdf(rx: Dict[str, Any]) -> bytes:
    """Generate a clean, professional, hospital-grade PDF prescription with simple-English explanation."""
    pdf = _PurePythonPDF()
    pdf.draw_banner(
        f"HospitEase Digital Prescription | {rx.get('hospital_name', 'Hospital')}",
        f"{rx.get('hospital_address', '')} | Ph: {rx.get('hospital_phone', '')}",
        rgb=(0.04, 0.35, 0.52),
    )

    pdf.draw_section("DOCTOR & PATIENT INFORMATION")
    pdf.draw_kv("Doctor", f"{rx.get('doctor_name', '')} ({rx.get('qualification', '')}) - {rx.get('specialization', '')}")
    pdf.draw_kv("Registration No.", str(rx.get("nmc_reg_no", "")))
    pdf.draw_kv("Patient Name", f"{rx.get('patient_name', '')} | {rx.get('patient_age', '')} yrs / {rx.get('patient_gender', '')}")
    if rx.get("patient_abha"):
        pdf.draw_kv("ABHA Health ID", str(rx["patient_abha"]))
    pdf.draw_kv("Consultation Date", str(rx.get("visit_date", "")))

    vitals = rx.get("vitals") or {}
    if vitals:
        vitals_str = " | ".join(f"{k}: {v}" for k, v in vitals.items() if v)
        if vitals_str:
            pdf.draw_kv("Recorded Vitals", vitals_str)

    if rx.get("symptoms"):
        pdf.draw_kv("Reported Symptoms", str(rx["symptoms"]))
    if rx.get("clinical_notes"):
        pdf.draw_kv("Clinical Notes", str(rx["clinical_notes"]))

    pdf.draw_section("DIAGNOSIS")
    pdf.draw_paragraph(str(rx.get("diagnosis", "")), font_size=11)

    pdf.draw_section("PRESCRIBED MEDICINES (Rx)")
    med_rows: List[List[str]] = []
    for idx, m in enumerate(rx.get("medicines") or [], start=1):
        med_rows.append(
            [
                f"{idx}. {m.get('name', '')}",
                str(m.get("dosage", "")),
                str(m.get("timings", "")),
                f"{m.get('duration_days', 5)} days",
                str(m.get("instructions", "")),
            ]
        )
    if med_rows:
        pdf.draw_table(
            headers=["Medicine Name", "Dosage", "Timings", "Duration", "Instructions"],
            rows=med_rows,
            col_widths=[145, 70, 110, 58, 132],
        )

    if rx.get("simple_english_summary"):
        pdf.draw_section("SIMPLE-ENGLISH EXPLANATION (EASY PATIENT GUIDE)")
        pdf.draw_paragraph(str(rx["simple_english_summary"]), font_size=10)

    if rx.get("general_advice"):
        pdf.draw_section("MEDICAL ADVICE & RECOVERY INSTRUCTIONS")
        pdf.draw_paragraph(str(rx["general_advice"]), font_size=10)

    if rx.get("follow_up_date"):
        pdf.draw_kv("Next Follow-Up Date", str(rx["follow_up_date"]))

    pdf.draw_footer("Digitally issued on HospitEase by a registered doctor. Not valid without doctor verification. Emergency: 112")
    return pdf.to_bytes()


def generate_verification_qr_svg(payload: str, size: int = 92) -> str:
    """Generate a crisp deterministic 21x21 verification QR-matrix SVG for OPD tokens."""
    import hashlib

    digest = hashlib.sha256((payload or "HospitEase").encode("utf-8")).digest()
    n = 21
    cells: List[str] = []

    def in_finder(r: int, c: int, fr: int, fc: int) -> Optional[bool]:
        dr, dc = r - fr, c - fc
        if 0 <= dr < 7 and 0 <= dc < 7:
            if dr in (0, 6) or dc in (0, 6) or (2 <= dr <= 4 and 2 <= dc <= 4):
                return True
            return False
        return None

    bit_idx = 0
    for r in range(n):
        for c in range(n):
            val = (
                in_finder(r, c, 0, 0)
                if in_finder(r, c, 0, 0) is not None
                else (
                    in_finder(r, c, 0, n - 7)
                    if in_finder(r, c, 0, n - 7) is not None
                    else in_finder(r, c, n - 7, 0)
                )
            )
            if val is None:
                if (r < 8 and c < 8) or (r < 8 and c >= n - 8) or (r >= n - 8 and c < 8):
                    val = False
                elif r == 6 or c == 6:
                    val = ((r + c) % 2 == 0)
                else:
                    b = digest[(bit_idx // 8) % len(digest)]
                    val = bool((b >> (bit_idx % 8)) & 1)
                    bit_idx += 1
            if val:
                cells.append(f"<rect x='{c}' y='{r}' width='1' height='1' fill='#064e6e'/>")

    return (
        f"<svg width='{size}' height='{size}' viewBox='0 0 {n} {n}' "
        f"style='background:#fff;border:1px solid #cbd5e1;border-radius:6px;padding:4px;' "
        f"xmlns='http://www.w3.org/2000/svg'>{''.join(cells)}</svg>"
    )


def build_prescription_html(rx: Dict[str, Any], printable: bool = True) -> str:
    """Build clean, professional, print-ready HTML slip for prescriptions."""
    esc = html.escape
    vitals = rx.get("vitals") or {}
    vitals_badges = "".join(
        f"<span style='background:#eef6fb;border:1px solid #cce3f2;padding:3px 9px;border-radius:14px;font-size:12px;margin-right:6px;'><b>{esc(str(k))}:</b> {esc(str(v))}</span>"
        for k, v in vitals.items()
        if v
    )

    med_rows_html = ""
    for i, m in enumerate(rx.get("medicines") or [], start=1):
        tim_raw = str(m.get("timings", ""))
        freq = tim_raw.split("(")[0].strip() if "(" in tim_raw else tim_raw
        timing_note = tim_raw.split("(", 1)[1].rstrip(")") if "(" in tim_raw else str(m.get("instructions", ""))
        med_rows_html += (
            f"<tr>"
            f"<td>{i}</td>"
            f"<td><b>{esc(str(m.get('name', '')))}</b></td>"
            f"<td>{esc(str(m.get('dosage', '')))}</td>"
            f"<td>{esc(freq)}</td>"
            f"<td>{esc(timing_note)}</td>"
            f"<td>{esc(str(m.get('duration_days', 5)))} days</td>"
            f"<td>{esc(str(m.get('instructions', '')))}</td>"
            f"</tr>"
        )

    print_btn = (
        "<div class='no-print' style='text-align:right;margin-bottom:10px;'>"
        "<button onclick='window.print()' style='background:#0b6e99;color:#fff;border:none;padding:8px 16px;border-radius:8px;cursor:pointer;font-weight:600;'>Print Prescription Slip</button>"
        "</div>"
        if printable
        else ""
    )

    return f"""
    <div style="font-family:'Segoe UI',Arial,sans-serif;background:#ffffff;color:#1b2631;border:1px solid #d5e3ee;border-radius:12px;padding:20px;max-width:860px;margin:auto;">
      <style>
        @media print {{ .no-print {{ display:none !important; }} }}
        .rx-table {{ width:100%; border-collapse:collapse; margin-top:10px; font-size:13px; }}
        .rx-table th {{ background:#0b6e99; color:#fff; padding:8px 10px; text-align:left; }}
        .rx-table td {{ border-bottom:1px solid #e2ecf3; padding:8px 10px; vertical-align:top; }}
      </style>
      {print_btn}
      <div style="display:flex;justify-content:space-between;align-items:center;border-bottom:2px solid #0b6e99;padding-bottom:12px;">
        <div>
          <div style="font-size:20px;font-weight:800;color:#0b6e99;">HospitEase Digital Rx</div>
          <div style="font-size:14px;font-weight:600;color:#2c3e50;">{esc(str(rx.get('hospital_name', '')))}</div>
          <div style="font-size:12px;color:#5d6d7e;">{esc(str(rx.get('hospital_address', '')))} | {esc(str(rx.get('hospital_phone', '')))}</div>
        </div>
        <div style="text-align:right;">
          <div style="font-size:15px;font-weight:700;color:#154360;">{esc(str(rx.get('doctor_name', '')))}</div>
          <div style="font-size:12px;color:#34495e;">{esc(str(rx.get('qualification', '')))} &bull; {esc(str(rx.get('specialization', '')))}</div>
          <div style="font-size:11px;color:#5d6d7e;">Reg No: {esc(str(rx.get('nmc_reg_no', '')))}</div>
        </div>
      </div>

      <div style="display:flex;flex-wrap:wrap;justify-content:space-between;background:#f7fbfe;padding:10px 14px;border-radius:8px;margin-top:12px;font-size:13px;">
        <div><b>Patient:</b> {esc(str(rx.get('patient_name', '')))} (ID: #{esc(str(rx.get('patient_id', '')))}, {esc(str(rx.get('patient_age', '')))} yrs, {esc(str(rx.get('patient_gender', '')))})</div>
        <div><b>Visit Date:</b> {esc(str(rx.get('visit_date', '')))}</div>
        <div><b>ABHA ID:</b> {esc(str(rx.get('patient_abha') or 'Not Linked'))}</div>
      </div>

      {f"<div style='margin-top:10px;'>{vitals_badges}</div>" if vitals_badges else ""}

      <div style="margin-top:14px;padding:10px 14px;border-left:4px solid #0b6e99;background:#f4f9fc;">
        <div style="font-size:11px;text-transform:uppercase;color:#0b6e99;font-weight:700;">Diagnosis / Clinical Assessment</div>
        <div style="font-size:15px;font-weight:700;margin-top:2px;">{esc(str(rx.get('diagnosis', '')))}</div>
      </div>

      <table class="rx-table">
        <thead>
          <tr><th>Sl. No.</th><th>Medicine Name</th><th>Dosage</th><th>Frequency</th><th>Timing</th><th>Duration</th><th>Special Instructions</th></tr>
        </thead>
        <tbody>{med_rows_html}</tbody>
      </table>

      <div style="margin-top:14px;padding:12px 14px;background:#eef9f1;border:1px solid #b7e4c7;border-radius:8px;">
        <div style="font-size:12px;font-weight:700;color:#1e7e34;">Understand Your Prescription in Simple English</div>
        <div style="font-size:13px;margin-top:4px;line-height:1.5;">{esc(str(rx.get('simple_english_summary', '')))}</div>
      </div>

      <div style="margin-top:12px;display:flex;justify-content:space-between;align-items:flex-end;font-size:13px;color:#2c3e50;">
        <div>
          <b>General Instructions:</b> {esc(str(rx.get('general_advice', '')))}<br/>
          <b>Follow-Up Date:</b> {esc(str(rx.get('follow_up_date') or 'As advised'))}
        </div>
        <div style="text-align:right;border-top:1px solid #94a3b8;padding-top:4px;min-width:190px;font-size:12px;">
          <b>Authorized Digital Signature</b><br/>
          {esc(str(rx.get('doctor_name', '')))} ({esc(str(rx.get('nmc_reg_no', '')))})
        </div>
      </div>
    </div>
    """


def build_token_slip_html(appt: Dict[str, Any], patient: Dict[str, Any]) -> str:
    """Build print-ready HTML OPD Appointment Token Slip with QR verification."""
    esc = html.escape
    qr_payload = f"HOSPITEASE|{appt.get('booking_code', '')}|TOK#{appt.get('token_number', 1)}|PID:{patient.get('id', '')}"
    qr_svg = generate_verification_qr_svg(qr_payload, size=90)
    return f"""
    <div style="font-family:'Segoe UI',Arial,sans-serif;background:#ffffff;color:#1b2631;border:2px dashed #0b6e99;border-radius:14px;padding:18px;max-width:680px;margin:auto;">
      <div style="text-align:right;margin-bottom:8px;">
        <button onclick="window.print()" style="background:#0b6e99;color:#fff;border:none;padding:6px 14px;border-radius:6px;cursor:pointer;font-weight:600;">Print Token Slip</button>
      </div>
      <div style="display:flex;justify-content:space-between;align-items:center;border-bottom:1px solid #d5e3ee;padding-bottom:10px;gap:12px;">
        <div>
          <div style="font-size:18px;font-weight:800;color:#0b6e99;">HospitEase Digital OPD Token</div>
          <div style="font-size:12px;color:#5d6d7e;">Booking ID: <b>{esc(str(appt.get('booking_code', '')))}</b> &bull; Status: <b>{esc(str(appt.get('status', 'Booked')))}</b></div>
        </div>
        <div style="display:flex;align-items:center;gap:10px;">
          {qr_svg}
          <div style="background:#0b6e99;color:#fff;padding:8px 16px;border-radius:10px;text-align:center;">
            <div style="font-size:10px;letter-spacing:1px;">TOKEN NO</div>
            <div style="font-size:24px;font-weight:800;">#{int(appt.get('token_number', 1)):02d}</div>
          </div>
        </div>
      </div>
      <div style="margin-top:12px;font-size:13px;line-height:1.7;">
        <b>Patient:</b> {esc(str(patient.get('full_name', '')))} (ID: #{esc(str(patient.get('id', '')))}) &bull; <b>ABHA:</b> {esc(str(patient.get('abha_number') or 'N/A'))}<br/>
        <b>Hospital:</b> {esc(str(appt.get('hospital_name', '')))} &mdash; {esc(str(appt.get('hospital_address', '')))}<br/>
        <b>Department &amp; Doctor:</b> {esc(str(appt.get('specialization', '')))} &bull; {esc(str(appt.get('doctor_name', '')))}<br/>
        <b>Doctor Visiting Hours:</b> {esc(str(appt.get('visiting_hours') or appt.get('morning_hours') or 'OPD Hours'))}<br/>
        <b>Date &amp; Reporting Time:</b> {esc(str(appt.get('appointment_date', '')))} &bull; Report by <b>{esc(str(appt.get('reporting_time') or appt.get('slot_time', '')))}</b><br/>
        <b>Estimated Consultation Time:</b> <b>{esc(str(appt.get('estimated_consult_time') or appt.get('slot_time', '')))}</b> <i>(Estimated only — not guaranteed)</i><br/>
        <b>Visit Duration &amp; Mode:</b> {esc(str(appt.get('estimated_duration_mins', 15)))} mins ({esc(str(appt.get('visit_type', 'In-Person OPD')))})<br/>
        <b>Medical Record Sharing:</b> {'Enabled (Shared with doctor)' if appt.get('share_records') else 'Private (Not shared)'}
      </div>
    </div>
    """
