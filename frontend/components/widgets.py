"""Reusable UI widgets for HospitEase (SVG logo, SOS banner, GPS locator, Folium map, Voice TTS, Slip HTML)."""

from __future__ import annotations

import html
import json
from typing import Any, Dict, List, Optional

import folium
import streamlit as st
import streamlit.components.v1 as components
from streamlit_folium import st_folium

from backend.utils.pdf_generator import generate_verification_qr_svg
from config.settings import (
    AMBULANCE_NUMBER_INDIA,
    APP_NAME,
    APP_TAGLINE,
    BCP47_LOCALE_MAP,
    EMERGENCY_NUMBER_INDIA,
)
from data.medical_knowledge import t


def clean_html(raw: str) -> str:
    """Strip indentation so Streamlit Markdown never interprets indented HTML tags as code blocks."""
    return "\n".join(line.lstrip() for line in (raw or "").splitlines() if line.strip())


def get_logo_svg(size: int = 56) -> str:
    return (
        f'<svg width="{size}" height="{size}" viewBox="0 0 64 64" fill="none" xmlns="http://www.w3.org/2000/svg">'
        '<rect x="4" y="4" width="56" height="56" rx="16" fill="#0B7499"/>'
        '<rect x="8" y="8" width="48" height="48" rx="13" fill="url(#heGrad)"/>'
        '<path d="M27 17H37V27H47V37H37V47H27V37H17V27H27V17Z" fill="#FFFFFF"/>'
        '<path d="M18 33H24L27 26L32 39L36 30L39 33H46" stroke="#0B7499" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/>'
        '<defs><linearGradient id="heGrad" x1="8" y1="8" x2="56" y2="56" gradientUnits="userSpaceOnUse">'
        '<stop stop-color="#0EA5E9"/><stop offset="1" stop-color="#0D9488"/></linearGradient></defs></svg>'
    )


def render_sos_banner(lang: str = "en") -> None:
    msg = t(lang, "sos_banner")
    st.markdown(
        clean_html(
            f"""
            <div class="he-sos-bar">
              <div style="font-weight:700;font-size:14px;">🚨 {html.escape(msg)}</div>
              <div style="display:flex;gap:8px;flex-wrap:wrap;">
                <a class="he-sos-btn" href="tel:{EMERGENCY_NUMBER_INDIA}">📞 Call {EMERGENCY_NUMBER_INDIA}</a>
                <a class="he-sos-btn" href="tel:{AMBULANCE_NUMBER_INDIA}">🚑 Call {AMBULANCE_NUMBER_INDIA} Ambulance</a>
              </div>
            </div>
            """
        ),
        unsafe_allow_html=True,
    )


def render_brand_header(subtitle: str = "") -> None:
    sub = subtitle or APP_TAGLINE
    st.markdown(
        clean_html(
            f"""
            <div class="he-hero">
              <div style="display:flex;align-items:center;gap:16px;flex-wrap:wrap;">
                <div>{get_logo_svg(56)}</div>
                <div>
                  <h1>{APP_NAME}</h1>
                  <p>{html.escape(sub)}</p>
                </div>
              </div>
            </div>
            """
        ),
        unsafe_allow_html=True,
    )


def render_gps_locator() -> None:
    """Browser GPS locator button (never leaks auth tokens in URL query parameters)."""
    components.html(
        """
        <div style="font-family:Inter,Arial,sans-serif;background:#f0f9ff;border:1px solid #bae6fd;border-radius:10px;padding:10px 14px;display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:10px;">
          <div>
            <div style="font-weight:700;color:#0369a1;font-size:14px;">📍 Browser GPS Location Detection</div>
            <div id="gps-status" style="font-size:12px;color:#475569;margin-top:2px;">Allow permission when prompted, or select State and District manually below.</div>
          </div>
          <button onclick="getHospitEaseGPS()" style="background:#0284c7;color:#fff;border:none;padding:8px 14px;border-radius:8px;font-weight:600;cursor:pointer;">
            Detect My Location
          </button>
        </div>
        <script>
        function getHospitEaseGPS() {
          var statusEl = document.getElementById('gps-status');
          if (!navigator.geolocation) {
            statusEl.innerText = 'Geolocation unsupported in this browser. Please select State/District manually.';
            return;
          }
          statusEl.innerText = 'Requesting GPS permission...';
          navigator.geolocation.getCurrentPosition(
            function(pos) {
              var lat = pos.coords.latitude.toFixed(5);
              var lon = pos.coords.longitude.toFixed(5);
              statusEl.innerText = 'Detected coordinates: ' + lat + ', ' + lon;
              try {
                var params = new URLSearchParams(window.parent.location.search);
                params.set('gps_lat', lat);
                params.set('gps_lon', lon);
                window.parent.location.search = params.toString();
              } catch (e) {
                statusEl.innerText = 'Coordinates: ' + lat + ', ' + lon;
              }
            },
            function(err) {
              statusEl.innerText = 'Location permission declined or unavailable (' + err.message + '). Use manual selection.';
            },
            { enableHighAccuracy: true, timeout: 10000 }
          );
        }
        </script>
        """,
        height=88,
    )


def render_hospitals_map(
    hospitals: List[Dict[str, Any]],
    center_lat: float,
    center_lon: float,
    user_gps: bool = False,
) -> None:
    try:
        m = folium.Map(location=[center_lat, center_lon], zoom_start=12, control_scale=True)
        folium.Marker(
            location=[center_lat, center_lon],
            popup="Your Current Location" if user_gps else "Selected District Center",
            tooltip="Your Location",
            icon=folium.Icon(color="red", icon="user", prefix="fa"),
        ).add_to(m)

        for h in hospitals[:30]:
            lat = float(h.get("lat") or center_lat)
            lon = float(h.get("lon") or center_lon)
            dist_km = h.get("distance_km")
            beds_txt = (
                f"Beds (Registry): Gen {h.get('general_beds_avail', 0)} | ICU {h.get('icu_beds_avail', 0)}"
                if int(h.get("general_beds_total") or 0) > 0
                else "Beds: Information Unavailable"
            )
            popup_html = (
                f"<b>{html.escape(str(h.get('name', '')))}</b><br>"
                f"{html.escape(str(h.get('hospital_type', '')))}<br>"
                f"{beds_txt}<br>"
                f"Ph: {html.escape(str(h.get('phone', 'Information Unavailable')))}<br>"
                f"<a href='https://www.google.com/maps/search/?api=1&query={lat},{lon}' target='_blank'>Directions in Google Maps</a>"
            )
            color = "green" if h.get("pmjay_empanelled") else "blue"
            folium.Marker(
                location=[lat, lon],
                popup=folium.Popup(popup_html, max_width=280),
                tooltip=f"{h.get('name', '')}" + (f" ({dist_km} km)" if dist_km is not None else ""),
                icon=folium.Icon(color=color, icon="plus-sign"),
            ).add_to(m)

        st_folium(m, width=None, height=360, returned_objects=[])
    except Exception as exc:
        st.warning(f"Map preview unavailable ({exc}). Hospital addresses and directions links remain available below.")


def render_voice_tts_controls(text_to_speak: str, lang: str = "en") -> None:
    bcp47 = BCP47_LOCALE_MAP.get(lang, "en-IN")
    clean_txt = json.dumps((text_to_speak or "").replace("*", "").replace("#", "")[:1200])
    components.html(
        f"""
        <div style="display:flex;gap:8px;align-items:center;flex-wrap:wrap;font-family:Inter,Arial,sans-serif;">
          <button onclick="speakResp()" style="background:#0f766e;color:#fff;border:none;padding:7px 14px;border-radius:8px;font-weight:600;cursor:pointer;font-size:13px;">▶ Play Voice ({bcp47})</button>
          <button onclick="stopResp()" style="background:#e2e8f0;color:#1e293b;border:none;padding:7px 12px;border-radius:8px;font-weight:600;cursor:pointer;font-size:13px;">⏹ Stop</button>
          <span id="tts-status" style="font-size:12px;color:#475569;"></span>
        </div>
        <script>
        function speakResp() {{
          var stEl = document.getElementById('tts-status');
          if (!('speechSynthesis' in window)) {{ stEl.innerText = 'Voice playback unsupported in this browser.'; return; }}
          window.speechSynthesis.cancel();
          var u = new SpeechSynthesisUtterance({clean_txt});
          u.lang = '{bcp47}';
          window.speechSynthesis.speak(u);
          stEl.innerText = 'Speaking...';
        }}
        function stopResp() {{
          if ('speechSynthesis' in window) window.speechSynthesis.cancel();
          document.getElementById('tts-status').innerText = 'Stopped.';
        }}
        </script>
        """,
        height=48,
    )


def render_browser_speech_dictation(lang: str = "en") -> None:
    """Browser Web Speech API live microphone dictation without touching auth tokens or URL secrets."""
    bcp47 = BCP47_LOCALE_MAP.get(lang, "en-IN")
    components.html(
        f"""
        <div style="font-family:Inter,Arial,sans-serif;background:linear-gradient(135deg,#ecfeff,#f0f9ff);border:1.5px solid #0ea5e9;border-radius:12px;padding:10px 14px;">
          <div style="display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:10px;">
            <div>
              <div style="font-size:14px;font-weight:700;color:#0369a1;">🎙️ Live Speech-to-Text Microphone ({bcp47})</div>
              <div id="dict-out" style="margin-top:2px;font-size:12px;color:#334155;">Click Start Recording and speak in English, ಕನ್ನಡ, हिन्दी, or తెలుగు.</div>
            </div>
            <div style="display:flex;gap:8px;align-items:center;">
              <span id="rec-timer" style="font-family:monospace;font-size:13px;font-weight:700;background:#fff;padding:4px 8px;border-radius:6px;border:1px solid #cbd5e1;">00:00</span>
              <button onclick="startDictation()" style="background:#0284c7;color:#fff;border:none;padding:7px 12px;border-radius:8px;font-weight:700;cursor:pointer;font-size:12px;">🎙️ Start</button>
              <button onclick="stopDictation()" style="background:#dc2626;color:#fff;border:none;padding:7px 12px;border-radius:8px;font-weight:700;cursor:pointer;font-size:12px;">⏹ Stop</button>
            </div>
          </div>
        </div>
        <script>
        var activeRec = null, timerId = null, secs = 0;
        function startDictation() {{
          var out = document.getElementById('dict-out');
          var SR = window.SpeechRecognition || window.webkitSpeechRecognition;
          if (!SR) {{ out.innerText = 'Web Speech API unsupported in this browser. Use Audio Recorder or type below.'; return; }}
          activeRec = new SR();
          activeRec.lang = '{bcp47}';
          secs = 0;
          timerId = setInterval(function(){{ secs += 1; document.getElementById('rec-timer').innerText = String(Math.floor(secs/60)).padStart(2,'0')+':'+String(secs%60).padStart(2,'0'); }}, 1000);
          out.innerText = 'Recording (' + '{bcp47}' + ')... Speak now.';
          activeRec.onresult = function(e) {{
            clearInterval(timerId);
            var text = (e.results[0][0].transcript || '').trim();
            out.innerText = 'Recognized: ' + text;
            try {{
              var params = new URLSearchParams(window.parent.location.search);
              params.set('voice_q', text);
              window.parent.location.search = params.toString();
            }} catch(err) {{}}
          }};
          activeRec.onerror = function() {{ clearInterval(timerId); out.innerText = 'Microphone blocked or no speech detected.'; }};
          activeRec.start();
        }}
        function stopDictation() {{ clearInterval(timerId); if (activeRec) try {{ activeRec.stop(); }} catch(e) {{}} }}
        </script>
        """,
        height=76,
    )


def render_token_slip_card_html(appt: Dict[str, Any], user: Dict[str, Any], queue_info: Optional[Dict[str, Any]] = None) -> str:
    esc = html.escape
    qr_payload = str(appt.get("qr_payload") or f"HOSPITEASE|{appt.get('booking_code', '')}|TOK#{appt.get('token_number', 1)}|PID:{user.get('id', '')}")
    qr_svg = generate_verification_qr_svg(qr_payload, size=76)
    pos_txt = (
        f"Position #{int(queue_info.get('patients_ahead', 0)) + 1} ({int(queue_info.get('patients_ahead', 0))} ahead)"
        if queue_info
        else "Check live queue"
    )
    return clean_html(
        f"""
        <div style="font-family:'Segoe UI',Arial,sans-serif;background:#fff;border:2px dashed #0b6e99;border-radius:12px;padding:16px;margin:8px 0;">
          <div style="display:flex;justify-content:space-between;align-items:center;border-bottom:1px solid #dceaf3;padding-bottom:8px;gap:10px;flex-wrap:wrap;">
            <div>
              <div style="font-size:17px;font-weight:800;color:#0b6e99;">HospitEase Digital OPD Token</div>
              <div style="font-size:12px;color:#475569;">Booking ID: <b>{esc(str(appt.get('booking_code', '')))}</b> &bull; Status: <b>{esc(str(appt.get('status', '')))}</b></div>
            </div>
            <div style="display:flex;align-items:center;gap:10px;">
              {qr_svg}
              <div style="background:#0b6e99;color:#fff;padding:6px 14px;border-radius:8px;text-align:center;">
                <div style="font-size:10px;">TOKEN</div>
                <div style="font-size:22px;font-weight:800;">#{int(appt.get('token_number', 1)):02d}</div>
              </div>
            </div>
          </div>
          <div style="margin-top:10px;font-size:13px;line-height:1.6;color:#1e293b;">
            <b>Patient:</b> {esc(str(user.get('full_name', '')))} (Patient ID: #{esc(str(user.get('id', '')))}) &bull; <b>ABHA:</b> {esc(str(user.get('abha_number') or 'Not Linked'))}<br/>
            <b>Hospital:</b> {esc(str(appt.get('hospital_name', '')))} &mdash; {esc(str(appt.get('hospital_address', '')))}<br/>
            <b>Doctor &amp; Speciality:</b> {esc(str(appt.get('doctor_name', '')))} ({esc(str(appt.get('specialization', '')))})<br/>
            <b>Visiting Hours:</b> {esc(str(appt.get('visiting_hours') or appt.get('morning_hours') or 'OPD Schedule'))} &bull; <b>Duration:</b> {esc(str(appt.get('estimated_duration_mins', 15)))} mins<br/>
            <b>Appointment Date:</b> {esc(str(appt.get('appointment_date', '')))} &bull; <b>Reporting Time:</b> {esc(str(appt.get('reporting_time') or appt.get('slot_time', '')))}<br/>
            <b>Est. Consult Time:</b> {esc(str(appt.get('estimated_consult_time') or appt.get('slot_time', '')))} <i>(Estimated only — not guaranteed)</i> &bull; <b>Queue Position:</b> {esc(pos_txt)}
          </div>
        </div>
        """
    )


def render_prescription_slip_card_html(rx: Dict[str, Any]) -> str:
    esc = html.escape
    rows = "".join(
        f"<tr><td>{i}</td><td><b>{esc(str(m.get('name', '')))}</b></td><td>{esc(str(m.get('dosage', '')))}</td>"
        f"<td>{esc(str(m.get('timings', '')))}</td><td>{esc(str(m.get('duration_days', 5)))} days</td><td>{esc(str(m.get('instructions', '')))}</td></tr>"
        for i, m in enumerate(rx.get("medicines") or [], start=1)
    )
    return clean_html(
        f"""
        <div style="font-family:'Segoe UI',Arial,sans-serif;background:#fff;border:1px solid #d7e7f2;border-radius:12px;padding:16px;margin:8px 0;">
          <div style="display:flex;justify-content:space-between;border-bottom:2px solid #0b6e99;padding-bottom:8px;">
            <div><b>{esc(str(rx.get('hospital_name', '')))}</b><br><span style="font-size:12px;color:#475569;">Date: {esc(str(rx.get('visit_date', '')))}</span></div>
            <div style="text-align:right;"><b>{esc(str(rx.get('doctor_name', '')))}</b><br><span style="font-size:12px;color:#475569;">{esc(str(rx.get('specialization', '')))} (Reg: {esc(str(rx.get('nmc_reg_no', '')))})</span></div>
          </div>
          <div style="margin:10px 0;padding:8px 12px;background:#f4f9fc;border-left:4px solid #0b6e99;">
            <b>Diagnosis:</b> {esc(str(rx.get('diagnosis', '')))}
            {f"<br/><b>Symptoms:</b> {esc(str(rx.get('symptoms', '')))}" if rx.get("symptoms") else ""}
            {f"<br/><b>Clinical Notes:</b> {esc(str(rx.get('clinical_notes', '')))}" if rx.get("clinical_notes") else ""}
          </div>
          <table style="width:100%;border-collapse:collapse;font-size:13px;">
            <thead><tr style="background:#0b6e99;color:#fff;text-align:left;"><th style="padding:6px;">#</th><th>Medicine</th><th>Dosage</th><th>Timings</th><th>Duration</th><th>Instructions</th></tr></thead>
            <tbody>{rows}</tbody>
          </table>
          <div style="margin-top:10px;font-size:13px;color:#1e293b;"><b>Advice:</b> {esc(str(rx.get('general_advice', '')))}</div>
        </div>
        """
    )
