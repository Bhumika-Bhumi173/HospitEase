"""Reusable UI components, custom CSS, SVG branding, GPS bridge, and Maps for HospitEase."""

from __future__ import annotations

import html as html_lib
import json
from typing import Any, Dict, List, Optional

import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

from config import APP_NAME, SPLASH_SUBTITLE, TEAM_CREDIT
from translations import t


HOSPITEASE_LOGO_SVG = (
    '<svg width="64" height="64" viewBox="0 0 64 64" fill="none" xmlns="http://www.w3.org/2000/svg">'
    '<defs><linearGradient id="heGrad" x1="0" y1="0" x2="64" y2="64" gradientUnits="userSpaceOnUse">'
    '<stop offset="0%" stop-color="#0f766e"/><stop offset="100%" stop-color="#0284c7"/>'
    '</linearGradient></defs>'
    '<rect width="64" height="64" rx="16" fill="url(#heGrad)"/>'
    '<path d="M27 14H37V27H50V37H37V50H27V37H14V27H27V14Z" fill="white" fill-opacity="0.95"/>'
    '<circle cx="49" cy="15" r="7" fill="#ef4444" stroke="white" stroke-width="2"/>'
    '<path d="M46 15H52M49 12V18" stroke="white" stroke-width="2" stroke-linecap="round"/>'
    '</svg>'
)


def render_html(raw_html: str) -> None:
    """Render HTML safely in Streamlit without CommonMark 4-space code-block escaping."""
    compact = "\n".join(line.strip() for line in raw_html.splitlines() if line.strip())
    st.markdown(compact, unsafe_allow_html=True)


def inject_global_css() -> None:
    """Apply clean, accessible, high-contrast medical portal styling."""
    render_html(
        """
        <style>
        .stApp { background-color: #f8fafc; }
        .he-hero {
            background: linear-gradient(135deg, #0f766e 0%, #0d9488 50%, #0284c7 100%);
            color: #ffffff; padding: 1.5rem 1.8rem; border-radius: 16px;
            box-shadow: 0 10px 25px rgba(15, 118, 110, 0.16); margin-bottom: 1.1rem;
        }
        .he-card {
            background: #ffffff; border: 1px solid #e2e8f0; border-radius: 14px;
            padding: 1.1rem 1.25rem; box-shadow: 0 2px 8px rgba(15, 23, 42, 0.04); margin-bottom: 0.9rem;
        }
        .he-sos-bar {
            background: linear-gradient(90deg, #991b1b 0%, #dc2626 100%);
            color: #ffffff; padding: 0.7rem 1.1rem; border-radius: 12px;
            display: flex; align-items: center; justify-content: space-between;
            flex-wrap: wrap; gap: 10px; margin-bottom: 1rem;
            box-shadow: 0 4px 14px rgba(220, 38, 38, 0.25);
        }
        .he-sos-btn {
            background: #ffffff; color: #b91c1c !important; font-weight: 800;
            padding: 0.45rem 0.95rem; border-radius: 8px; text-decoration: none !important;
            display: inline-block; font-size: 0.92rem;
        }
        .he-badge {
            display: inline-block; padding: 2px 10px; border-radius: 999px;
            font-size: 0.78rem; font-weight: 600; margin-right: 6px;
        }
        .he-badge-green { background: #dcfce7; color: #166534; }
        .he-badge-blue { background: #e0f2fe; color: #075985; }
        .he-badge-amber { background: #fef3c7; color: #92400e; }
        .he-badge-red { background: #fee2e2; color: #991b1b; }
        .he-queue-box {
            background: linear-gradient(135deg, #ecfeff 0%, #f0fdfa 100%);
            border: 2px solid #0d9488; border-radius: 14px; padding: 1rem 1.2rem; margin-bottom: 1rem;
        }
        .he-footer {
            text-align: center; color: #64748b; font-size: 0.85rem;
            margin-top: 2rem; padding-top: 1rem; border-top: 1px solid #e2e8f0;
        }
        </style>
        """
    )


def render_sos_banner(lang: str = "en") -> None:
    """Render persistent one-tap 112 & 108 Emergency SOS strip."""
    render_html(
        f"""
        <div class="he-sos-bar">
          <div><strong>🚨 {html_lib.escape(t('sos_banner', lang))}</strong></div>
          <div style="display:flex;gap:8px;flex-wrap:wrap;">
            <a class="he-sos-btn" href="tel:112">📞 {html_lib.escape(t('sos_btn', lang))}</a>
            <a class="he-sos-btn" href="tel:108">🚑 {html_lib.escape(t('amb_btn', lang))}</a>
          </div>
        </div>
        """
    )


def render_splash_page() -> None:
    """Attractive loading / welcome splash page displaying HospitEase & Hospicare logo."""
    render_html(
        f"""
        <div style="background:linear-gradient(135deg,#0f766e 0%,#0d9488 45%,#0284c7 100%);color:white;border-radius:20px;padding:2.4rem 2rem;text-align:center;box-shadow:0 16px 36px rgba(15,118,110,0.22);margin-bottom:1.5rem;">
          <div style="display:flex;justify-content:center;margin-bottom:0.8rem;">{HOSPITEASE_LOGO_SVG}</div>
          <h1 style="margin:0;font-size:2.5rem;font-weight:800;letter-spacing:-0.5px;color:white;">{APP_NAME}</h1>
          <div style="font-size:1.05rem;opacity:0.95;margin-top:4px;font-weight:600;">{SPLASH_SUBTITLE}</div>
          <p style="font-size:1.15rem;margin-top:0.8rem;opacity:0.95;">Find hospitals • Book doctors • Live OPD Queue • ABHA Integrated • Kannada / Telugu / English Voice AI</p>
          <div style="display:flex;justify-content:center;gap:10px;flex-wrap:wrap;margin-top:1rem;">
            <span style="background:rgba(255,255,255,0.18);padding:6px 14px;border-radius:999px;font-size:0.88rem;">🏥 All Indian States & Districts</span>
            <span style="background:rgba(255,255,255,0.18);padding:6px 14px;border-radius:999px;font-size:0.88rem;">🎫 Live OPD Token Queue</span>
            <span style="background:rgba(255,255,255,0.18);padding:6px 14px;border-radius:999px;font-size:0.88rem;">🪪 ABHA & PM-JAY Ready</span>
            <span style="background:rgba(255,255,255,0.18);padding:6px 14px;border-radius:999px;font-size:0.88rem;">🚨 24x7 Emergency 112 SOS</span>
          </div>
        </div>
        """
    )


def render_browser_gps_widget() -> Optional[Dict[str, float]]:
    """Provide Browser GPS Geolocation via HTML5 Geolocation API & Streamlit query params."""
    # Check if browser just redirected back with GPS query params
    qp = st.query_params
    if "gps_lat" in qp and "gps_lon" in qp:
        try:
            lat = float(qp["gps_lat"])
            lon = float(qp["gps_lon"])
            st.session_state["gps_coords"] = {"lat": lat, "lon": lon}
        except Exception:
            pass

    components.html(
        """
        <div style="display:flex;align-items:center;gap:10px;flex-wrap:wrap;font-family:sans-serif;">
          <button onclick="detectGPS()" style="
            background:#0284c7;color:white;border:none;padding:9px 16px;border-radius:8px;
            font-weight:600;cursor:pointer;font-size:13px;">
            📍 Use My Current Browser GPS Location
          </button>
          <span id="gps_msg" style="font-size:12px;color:#475569;">
            Grants one-time location permission to auto-detect your district & nearest hospitals.
          </span>
        </div>
        <script>
          function detectGPS() {
            const msg = document.getElementById('gps_msg');
            if (!navigator.geolocation) {
              msg.innerText = 'Geolocation is not supported by this browser.';
              return;
            }
            msg.innerText = 'Requesting GPS permission...';
            navigator.geolocation.getCurrentPosition(
              (pos) => {
                const lat = pos.coords.latitude.toFixed(6);
                const lon = pos.coords.longitude.toFixed(6);
                msg.innerText = 'Detected: ' + lat + ', ' + lon + ' — loading nearby hospitals...';
                try {
                  const url = new URL(window.parent.location.href);
                  url.searchParams.set('gps_lat', lat);
                  url.searchParams.set('gps_lon', lon);
                  window.parent.location.href = url.toString();
                } catch (e) {
                  msg.innerText = 'Coordinates: ' + lat + ', ' + lon + ' (enter below if popup blocked).';
                }
              },
              (err) => {
                msg.innerText = 'Location permission denied or unavailable (' + err.message + '). You can select State & District manually.';
              },
              { enableHighAccuracy: true, timeout: 8000 }
            );
          }
        </script>
        """,
        height=54,
    )
    return st.session_state.get("gps_coords")


def render_hospitals_map(
    hospitals: List[Dict[str, Any]],
    user_lat: Optional[float] = None,
    user_lon: Optional[float] = None,
) -> None:
    """Render an interactive OpenStreetMap / Leaflet map showing hospitals & user GPS pin."""
    if not hospitals:
        st.info("No hospitals available to plot on the map for this selection.")
        return

    center_lat = user_lat if user_lat is not None else float(hospitals[0]["lat"])
    center_lon = user_lon if user_lon is not None else float(hospitals[0]["lon"])

    markers = []
    for h in hospitals:
        markers.append(
            {
                "name": h["name"],
                "lat": float(h["lat"]),
                "lon": float(h["lon"]),
                "type": h.get("hospital_type", "Hospital"),
                "address": h.get("address", ""),
                "phone": h.get("phone", ""),
                "beds": h.get("general_beds_avail", 0),
                "pmjay": bool(h.get("ab_pmjay_empanelled")),
            }
        )

    markers_json = json.dumps(markers)
    user_marker_js = ""
    if user_lat is not None and user_lon is not None:
        user_marker_js = f"""
        L.circleMarker([{user_lat}, {user_lon}], {{
          radius: 9, color: '#1d4ed8', fillColor: '#3b82f6', fillOpacity: 0.9, weight: 3
        }}).addTo(map).bindPopup('<b>📍 Your Current GPS Location</b>');
        """

    leaflet_html = f"""
    <!DOCTYPE html>
    <html>
    <head>
      <link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css"/>
      <script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>
      <style>html, body, #map {{ height: 370px; width: 100%; margin: 0; border-radius: 12px; }}</style>
    </head>
    <body>
      <div id="map"></div>
      <script>
        const map = L.map('map').setView([{center_lat}, {center_lon}], 12);
        L.tileLayer('https://{{s}}.tile.openstreetmap.org/{{z}}/{{x}}/{{y}}.png', {{
          maxZoom: 18,
          attribution: '&copy; OpenStreetMap contributors'
        }}).addTo(map);
        {user_marker_js}
        const hospitals = {markers_json};
        const bounds = [];
        hospitals.forEach(h => {{
          const m = L.marker([h.lat, h.lon]).addTo(map);
          const pm = h.pmjay ? '<span style="color:#166534;font-weight:600;">AB-PMJAY Empanelled</span><br>' : '';
          m.bindPopup(
            `<b>🏥 ${{h.name}}</b><br><small>${{h.type}}</small><br>${{pm}}` +
            `📍 ${{h.address}}<br>📞 ${{h.phone}} • 🛏️ ${{h.beds}} beds avail<br>` +
            `<a target="_blank" href="https://www.google.com/maps/search/?api=1&query=${{h.lat}},${{h.lon}}">Open in Google Maps ↗</a>`
          );
          bounds.push([h.lat, h.lon]);
        }});
        if (bounds.length > 1) map.fitBounds(bounds, {{ padding: [28, 28] }});
      </script>
    </body>
    </html>
    """
    components.html(leaflet_html, height=385)

    # Also provide built-in Streamlit map fallback for offline environments without CDN access
    with st.expander("View Offline Coordinate Plot (Fallback Map)"):
        df_map = pd.DataFrame(
            [{"lat": float(h["lat"]), "lon": float(h["lon"]), "name": h["name"]} for h in hospitals]
        )
        st.map(df_map, latitude="lat", longitude="lon", size=120)


def render_abha_card(patient: Dict[str, Any]) -> None:
    """Render a visual Ayushman Bharat Health Account (ABHA) digital card."""
    e = html_lib.escape
    abha_id = patient.get("abha_id") or "Not Linked Yet"
    abha_addr = patient.get("abha_address") or "Link your @abdm address"
    verified_badge = (
        "<span style='background:#dcfce7;color:#166534;padding:3px 10px;border-radius:999px;font-size:12px;font-weight:700;'>✔ ABDM Verified</span>"
        if patient.get("abha_verified")
        else "<span style='background:#fef3c7;color:#92400e;padding:3px 10px;border-radius:999px;font-size:12px;font-weight:700;'>Pending Link</span>"
    )
    render_html(
        f"""
        <div style="background:linear-gradient(135deg,#1e3a8a 0%,#0f766e 100%);color:white;border-radius:16px;padding:1.3rem 1.5rem;box-shadow:0 10px 24px rgba(30,58,138,0.2);margin-bottom:1rem;">
          <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px;">
            <div>
              <div style="font-size:0.78rem;letter-spacing:1px;opacity:0.85;">AYUSHMAN BHARAT DIGITAL MISSION (ABDM)</div>
              <div style="font-size:1.25rem;font-weight:800;">ABHA Health Card</div>
            </div>
            <div>{verified_badge}</div>
          </div>
          <hr style="border-color:rgba(255,255,255,0.2);margin:0.8rem 0;">
          <div style="display:flex;justify-content:space-between;flex-wrap:wrap;gap:16px;">
            <div>
              <div style="font-size:0.8rem;opacity:0.8;">Patient Name</div>
              <div style="font-size:1.1rem;font-weight:700;">{e(str(patient.get('name', '')))}</div>
              <div style="font-size:0.85rem;opacity:0.9;margin-top:4px;">Age: {e(str(patient.get('age', '-')))} • {e(str(patient.get('gender', '-')))} • Blood: {e(str(patient.get('blood_group', '-')))}</div>
            </div>
            <div>
              <div style="font-size:0.8rem;opacity:0.8;">14-Digit ABHA Number</div>
              <div style="font-size:1.15rem;font-weight:800;letter-spacing:1px;">{e(str(abha_id))}</div>
              <div style="font-size:0.85rem;opacity:0.9;margin-top:4px;">PHR: {e(str(abha_addr))}</div>
            </div>
          </div>
        </div>
        """
    )


def render_footer() -> None:
    render_html(
        f"""
        <div class="he-footer">
          <strong>{APP_NAME}</strong> — {SPLASH_SUBTITLE}<br>
          {TEAM_CREDIT} • Emergency Helpline: 112 / 108 • AB-PMJAY: 14555
        </div>
        """
    )
