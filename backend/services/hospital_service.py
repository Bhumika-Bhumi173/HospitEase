"""Location-aware hospital discovery, Google Places/OSM integration, and hospital details queries."""

from __future__ import annotations

import json
import logging
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple

import requests

from config.settings import load_settings
from data.india_locations import (
    find_state_for_district,
    get_location_coords,
    haversine_km,
    nearest_known_district,
)
from database.connection import get_db_connection

logger = logging.getLogger("hospitease.services.hospital")
OSM_HEADERS = {"User-Agent": "HospitEase-SmartHealthcare/2.0 (contact@hospitease.in)"}


def _hydrate_hospital_row(row: Dict[str, Any], user_lat: Optional[float] = None, user_lon: Optional[float] = None) -> Dict[str, Any]:
    h = dict(row)
    try:
        h["facilities"] = json.loads(h.get("facilities_json") or "[]")
    except Exception:
        h["facilities"] = []
    try:
        h["specialities"] = json.loads(h.get("specialities_json") or "[]")
    except Exception:
        h["specialities"] = []
    if user_lat is not None and user_lon is not None and h.get("lat") is not None and h.get("lon") is not None:
        dkm = round(haversine_km(float(user_lat), float(user_lon), float(h["lat"]), float(h["lon"])), 1)
        h["distance_km"] = dkm
        h["estimated_travel_mins"] = max(5, int(round(dkm * 2.4 + 4)))
    else:
        h["distance_km"] = None
        h["estimated_travel_mins"] = None
    h["beds_data_source"] = "Verified Hospital Registry" if h.get("is_verified") else "Information Unavailable (External Map Source)"
    return h


def reverse_geocode_coords(lat: float, lon: float) -> Tuple[str, str, str, str]:
    """Resolve GPS (lat, lon) to (state, district, city, source_note) using Maps API, OSM Nominatim, or offline district lookup."""
    cfg = load_settings()
    if cfg.MAPS_API_KEY:
        try:
            resp = requests.get(
                "https://maps.googleapis.com/maps/api/geocode/json",
                params={"latlng": f"{lat},{lon}", "key": cfg.MAPS_API_KEY},
                timeout=6,
            )
            data = resp.json()
            if data.get("status") == "OK" and data.get("results"):
                state, district, city = "", "", ""
                for comp in data["results"][0].get("address_components", []):
                    types = comp.get("types", [])
                    if "administrative_area_level_1" in types:
                        state = comp.get("long_name", "")
                    elif "administrative_area_level_3" in types or "administrative_area_level_2" in types:
                        district = district or comp.get("long_name", "")
                    elif "locality" in types:
                        city = comp.get("long_name", "")
                if state:
                    return state, district or city or "Unknown", city or district, "Google Geocoding API"
        except Exception as exc:
            logger.warning("Google Geocoding failed: %s", exc)

    try:
        resp = requests.get(
            "https://nominatim.openstreetmap.org/reverse",
            params={"lat": lat, "lon": lon, "format": "jsonv2", "zoom": 10},
            headers=OSM_HEADERS,
            timeout=5,
        )
        if resp.status_code == 200:
            addr = resp.json().get("address", {})
            state = addr.get("state", "")
            district = (addr.get("state_district") or addr.get("county") or addr.get("city") or "").replace(" District", "").strip()
            city = addr.get("city") or addr.get("town") or addr.get("village") or district
            if state:
                return find_state_for_district(district) or state, district or city, city or district, "OpenStreetMap Nominatim"
    except Exception as exc:
        logger.warning("Nominatim reverse geocode unavailable: %s", exc)

    state, district, dist_km = nearest_known_district(lat, lon)
    return state, district, district, f"Offline Nearest-District Match (~{dist_km} km)"


def _fetch_google_places(city: str, district: str, state: str, lat: Optional[float], lon: Optional[float]) -> List[Dict[str, Any]]:
    cfg = load_settings()
    if not cfg.MAPS_API_KEY:
        return []
    try:
        resp = requests.get(
            "https://maps.googleapis.com/maps/api/place/textsearch/json",
            params={
                "query": f"hospitals and clinics in {city or district}, {state}, India",
                "type": "hospital",
                "key": cfg.MAPS_API_KEY,
            },
            timeout=8,
        )
        data = resp.json()
        if data.get("status") != "OK":
            return []
        out: List[Dict[str, Any]] = []
        for item in data.get("results", [])[:15]:
            loc = item.get("geometry", {}).get("location", {})
            if "lat" not in loc or "lng" not in loc:
                continue
            out.append(
                {
                    "name": item.get("name", "Hospital"),
                    "hospital_type": "Multi-Specialty",
                    "state": state,
                    "district": district,
                    "city": city or district,
                    "address": item.get("formatted_address") or f"{city or district}, {state}",
                    "phone": "Information Unavailable",
                    "emergency_phone": "112 / 108",
                    "facilities": ["General OPD", "External Map Verified Location"],
                    "specialities": ["General Medicine"],
                    "pmjay_empanelled": 0,
                    "emergency_24x7": 0,
                    "lat": float(loc["lat"]),
                    "lon": float(loc["lng"]),
                    "general_beds_total": 0,
                    "general_beds_avail": 0,
                    "icu_beds_total": 0,
                    "icu_beds_avail": 0,
                    "oxygen_beds_avail": 0,
                    "rating": float(item.get("rating") or 0.0),
                    "source": "Google Places API",
                    "external_id": item.get("place_id", ""),
                    "is_verified": 0,
                }
            )
        return out
    except Exception as exc:
        logger.warning("Google Places fetch error: %s", exc)
        return []


def _fetch_osm_overpass(city: str, district: str, state: str, lat: Optional[float], lon: Optional[float]) -> List[Dict[str, Any]]:
    """Fallback real-source hospital/clinic fetch via OpenStreetMap Overpass when MAPS_API_KEY is unset."""
    c_lat, c_lon = (lat, lon) if (lat is not None and lon is not None) else get_location_coords(state, district)
    try:
        q = (
            f'[out:json][timeout:6];(node["amenity"~"hospital|clinic"](around:15000,{c_lat},{c_lon});'
            f'way["amenity"~"hospital|clinic"](around:15000,{c_lat},{c_lon}););out center 12;'
        )
        resp = requests.post("https://overpass-api.de/api/interpreter", data={"data": q}, headers=OSM_HEADERS, timeout=6)
        if resp.status_code != 200:
            return []
        out: List[Dict[str, Any]] = []
        for el in resp.json().get("elements", [])[:12]:
            tags = el.get("tags", {})
            name = (tags.get("name") or "").strip()
            if not name:
                continue
            lt = el.get("lat") or el.get("center", {}).get("lat")
            ln = el.get("lon") or el.get("center", {}).get("lon")
            if lt is None or ln is None:
                continue
            addr = ", ".join(filter(None, [tags.get("addr:street"), tags.get("addr:city") or city or district, state]))
            out.append(
                {
                    "name": name,
                    "hospital_type": "Clinic" if tags.get("amenity") == "clinic" else "Multi-Specialty",
                    "state": state,
                    "district": district,
                    "city": city or district,
                    "address": addr or f"{city or district}, {state}",
                    "phone": tags.get("phone") or tags.get("contact:phone") or "Information Unavailable",
                    "emergency_phone": "112 / 108",
                    "facilities": ["General OPD", "OpenStreetMap Verified Location"],
                    "specialities": ["General Medicine"],
                    "pmjay_empanelled": 0,
                    "emergency_24x7": 1 if tags.get("emergency") == "yes" else 0,
                    "lat": float(lt),
                    "lon": float(ln),
                    "general_beds_total": 0,
                    "general_beds_avail": 0,
                    "icu_beds_total": 0,
                    "icu_beds_avail": 0,
                    "oxygen_beds_avail": 0,
                    "rating": 0.0,
                    "source": "OpenStreetMap Overpass",
                    "external_id": f"osm-{el.get('id', '')}",
                    "is_verified": 0,
                }
            )
        return out
    except Exception as exc:
        logger.warning("OSM Overpass unavailable: %s", exc)
        return []


def _persist_discovered_hospitals(items: List[Dict[str, Any]]) -> None:
    if not items:
        return
    now = datetime.now().isoformat()
    with get_db_connection() as conn:
        for h in items:
            conn.execute(
                """
                INSERT IGNORE INTO hospitals(
                    name, hospital_type, state, district, city, address, phone, emergency_phone,
                    facilities_json, specialities_json, pmjay_empanelled, emergency_24x7, lat, lon,
                    general_beds_total, general_beds_avail, icu_beds_total, icu_beds_avail,
                    oxygen_beds_avail, rating, source, external_id, is_verified, updated_at
                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, 0, 0, 0, 0, 0, %s, %s, %s, 0, %s)
                """,
                (
                    h["name"],
                    h["hospital_type"],
                    h["state"],
                    h["district"],
                    h["city"],
                    h["address"],
                    h["phone"],
                    h["emergency_phone"],
                    json.dumps(h["facilities"]),
                    json.dumps(h["specialities"]),
                    h["pmjay_empanelled"],
                    h["emergency_24x7"],
                    h["lat"],
                    h["lon"],
                    h["rating"],
                    h["source"],
                    h["external_id"],
                    now,
                ),
            )


def discover_hospitals(
    state: Optional[str] = None,
    district: Optional[str] = None,
    city: Optional[str] = None,
    query: str = "",
    hospital_type: str = "All",
    speciality: str = "All",
    pmjay_only: bool = False,
    emergency_only: bool = False,
    user_lat: Optional[float] = None,
    user_lon: Optional[float] = None,
    fetch_external: bool = True,
) -> Dict[str, Any]:
    """Query MySQL hospitals filtered cleanly, optionally enriching from Google Places if MAPS_API_KEY is configured."""
    cfg = load_settings()
    external_note = (
        "Google Maps / Places API active."
        if cfg.MAPS_API_KEY
        else "MAPS_API_KEY not configured in .env; OpenStreetMap Overpass + verified MySQL hospital directory active."
    )
    if fetch_external and state and district:
        if cfg.MAPS_API_KEY:
            live_items = _fetch_google_places(city or district, district, state, user_lat, user_lon)
        else:
            live_items = _fetch_osm_overpass(city or district, district, state, user_lat, user_lon)
        if live_items:
            _persist_discovered_hospitals(live_items)

    sql = "SELECT * FROM hospitals WHERE 1=1"
    params: List[Any] = []
    if state and state != "All":
        sql += " AND LOWER(state) = LOWER(%s)"
        params.append(state.strip())
    if district and district != "All":
        sql += " AND LOWER(district) = LOWER(%s)"
        params.append(district.strip())
    if pmjay_only:
        sql += " AND pmjay_empanelled = 1"
    if emergency_only:
        sql += " AND emergency_24x7 = 1"

    with get_db_connection() as conn:
        rows = conn.execute(sql, params).fetchall()
        dept_rows = conn.execute("SELECT hospital_id, name FROM departments WHERE is_active = 1").fetchall()
        doc_counts = conn.execute("SELECT hospital_id, COUNT(*) AS cnt FROM doctors GROUP BY hospital_id").fetchall()

    dept_by_hosp: Dict[int, List[str]] = {}
    for dr in dept_rows:
        dept_by_hosp.setdefault(int(dr["hospital_id"]), []).append(dr["name"])
    cnt_by_hosp = {int(r["hospital_id"]): int(r["cnt"]) for r in doc_counts}

    ref_lat = user_lat
    ref_lon = user_lon
    if (ref_lat is None or ref_lon is None) and state and district and state != "All" and district != "All":
        ref_lat, ref_lon = get_location_coords(state, district)

    q_lower = (query or "").strip().lower()
    htype_lower = (hospital_type or "All").strip().lower()
    spec_lower = (speciality or "All").strip().lower()

    results: List[Dict[str, Any]] = []
    for row in rows:
        h = _hydrate_hospital_row(row, ref_lat, ref_lon)
        hid = int(h["id"])
        depts = dept_by_hosp.get(hid) or h.get("specialities") or []
        h["departments"] = sorted(set(depts))
        h["doctor_count"] = cnt_by_hosp.get(hid, 0)

        if htype_lower and htype_lower != "all":
            if htype_lower == "government" and "government" not in h["hospital_type"].lower():
                continue
            elif htype_lower == "private" and "government" in h["hospital_type"].lower():
                continue
            elif htype_lower not in ("government", "private") and htype_lower not in h["hospital_type"].lower():
                continue

        if spec_lower and spec_lower != "all":
            if not any(spec_lower in s.lower() for s in h["departments"]):
                continue

        if q_lower:
            hay = f"{h['name']} {h['city']} {h['district']} {h['state']} {h['address']} {' '.join(h['departments'])} {' '.join(h['facilities'])}".lower()
            if q_lower not in hay:
                continue

        results.append(h)

    results.sort(
        key=lambda x: (
            x["distance_km"] if x.get("distance_km") is not None else 9999.0,
            -int(x.get("doctor_count", 0)),
            x.get("name", ""),
        )
    )
    return {
        "hospitals": results,
        "count": len(results),
        "maps_configured": bool(cfg.MAPS_API_KEY),
        "source_note": external_note,
    }


def get_hospital_details(hospital_id: int) -> Optional[Dict[str, Any]]:
    with get_db_connection() as conn:
        row = conn.execute("SELECT * FROM hospitals WHERE id = %s", (hospital_id,)).fetchone()
        if not row:
            return None
        depts = conn.execute("SELECT * FROM departments WHERE hospital_id = %s AND is_active = 1 ORDER BY name ASC", (hospital_id,)).fetchall()
        docs = conn.execute("SELECT * FROM doctors WHERE hospital_id = %s ORDER BY verified DESC, full_name ASC", (hospital_id,)).fetchall()
    h = _hydrate_hospital_row(row)
    h["department_details"] = depts
    h["departments"] = [d["name"] for d in depts] or h.get("specialities", [])
    h["doctors"] = docs
    return h
