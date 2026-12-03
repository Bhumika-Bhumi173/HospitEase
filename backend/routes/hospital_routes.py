"""Hospital discovery, details, and Indian state/district location endpoints."""

from __future__ import annotations

from flask import Blueprint, jsonify, request

from backend.services.hospital_service import (
    discover_hospitals,
    get_hospital_details,
    reverse_geocode_coords,
)
from data.india_locations import get_districts, get_states

hospital_bp = Blueprint("hospitals", __name__, url_prefix="/api/hospitals")


@hospital_bp.get("")
def list_hospitals():
    state = request.args.get("state")
    district = request.args.get("district")
    city = request.args.get("city")
    query = request.args.get("q", "")
    hospital_type = request.args.get("type", "All")
    speciality = request.args.get("speciality", "All")
    pmjay_only = request.args.get("pmjay", "0") in ("1", "true", "True")
    emergency_only = request.args.get("emergency", "0") in ("1", "true", "True")
    fetch_ext = request.args.get("external", "1") in ("1", "true", "True")
    lat = request.args.get("lat", type=float)
    lon = request.args.get("lon", type=float)

    res = discover_hospitals(
        state=state,
        district=district,
        city=city,
        query=query,
        hospital_type=hospital_type,
        speciality=speciality,
        pmjay_only=pmjay_only,
        emergency_only=emergency_only,
        user_lat=lat,
        user_lon=lon,
        fetch_external=fetch_ext,
    )
    return jsonify({"ok": True, **res}), 200


@hospital_bp.get("/<int:hospital_id>")
def hospital_detail(hospital_id: int):
    h = get_hospital_details(hospital_id)
    if not h:
        return jsonify({"ok": False, "error": "Hospital not found."}), 404
    return jsonify({"ok": True, "hospital": h}), 200


@hospital_bp.get("/locations/states")
def states():
    return jsonify({"ok": True, "states": get_states()}), 200


@hospital_bp.get("/locations/districts")
def districts():
    state = request.args.get("state", "Karnataka")
    return jsonify({"ok": True, "state": state, "districts": get_districts(state)}), 200


@hospital_bp.post("/reverse-geocode")
def reverse_geocode():
    data = request.get_json(force=True, silent=True) or {}
    try:
        lat = float(data["lat"])
        lon = float(data["lon"])
    except (KeyError, TypeError, ValueError):
        return jsonify({"ok": False, "error": "Valid numeric lat and lon are required."}), 400
    state, district, city, source = reverse_geocode_coords(lat, lon)
    return jsonify({"ok": True, "state": state, "district": district, "city": city, "source": source}), 200
