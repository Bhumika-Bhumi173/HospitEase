"""Multilingual AI Healthcare Assistant, Symptom Safety Engine, DB-Grounded Lookup & 112 Triage."""

from __future__ import annotations

import base64
import logging
import os
import platform
import subprocess
import tempfile
from datetime import date, datetime
from typing import Any, Dict, List, Optional, Tuple

from backend.services.appointment_service import (
    compute_doctor_effective_status,
    get_opd_queue_status,
    get_patient_appointments_list,
    get_slots_for_date,
    list_doctors,
)
from backend.services.hospital_service import discover_hospitals
from backend.services.prescription_service import get_prescriptions_for_patient
from backend.services.record_service import list_patient_documents
from config.settings import get_gemini_key
from database.connection import get_db_connection

logger = logging.getLogger("hospitease.services.ai")

LANG_NAMES = {
    "en": "English",
    "kn": "Kannada (ಕನ್ನಡ)",
    "te": "Telugu (తెలుగు)",
    "hi": "Hindi (हिन्दी)",
    "ta": "Tamil (தமிழ்)",
    "ml": "Malayalam (മലയാളം)",
    "mr": "Marathi (मराठी)",
    "bn": "Bengali (বাংলা)",
}

SPECIALTY_SYNONYMS = {
    "cardiolog": "Cardiology",
    "heart": "Cardiology",
    "general physician": "General Medicine",
    "physician": "General Medicine",
    "general medicine": "General Medicine",
    "pediatric": "Pediatrics",
    "child": "Pediatrics",
    "orthoped": "Orthopedics",
    "bone": "Orthopedics",
    "gynec": "Gynecology & Obstetrics",
    "obstetric": "Gynecology & Obstetrics",
    "neurolog": "Neurology",
    "pulmonolog": "Pulmonology",
    "lung": "Pulmonology",
}

MINOR_INJURY_INDICATORS = [
    "minor", "small", "tiny", "kitchen burn", "paper cut", "superficial", "scrape",
    "scratch", "mild burn", "slight burn", "little cut", "vegetable cut", "finger nick",
    "ಸಣ್ಣ", "छोटा", "मामूली", "हल्का", "చిన్న", "స్వల్ప",
]

SEVERE_TRAUMA_KEYWORDS = [
    "severe bleeding", "heavy bleeding", "uncontrolled bleeding", "won't stop bleeding",
    "blood loss", "deep cut", "deep wound", "arterial", "amputation",
    "road accident", "car accident", "bike accident", "major accident",
    "fracture", "broken bone", "major burn", "large burn", "severe burn",
    "chemical burn", "electrical burn", "third degree",
]

EMERGENCY_RULES: List[Dict[str, Any]] = [
    {
        "id": "cardiac",
        "keywords": ["chest pain", "heart attack", "chest tightness", "left arm pain", "jaw pain", "crushing chest", "ಎದೆ ನೋವು", "सीने में दर्द", "ఛాతీ నొప్పి"],
        "severity": "CRITICAL",
        "department": "Cardiology / Emergency Medicine",
        "title": {"en": "Possible Cardiac Emergency (Chest Pain)"},
        "steps": {
            "en": [
                "Call 112 or 108 ambulance IMMEDIATELY — do not drive yourself.",
                "Have the person sit upright or semi-reclined and loosen tight clothing.",
                "Do NOT let the person walk or exert themselves.",
            ]
        },
    },
    {
        "id": "breathing",
        "keywords": ["breathing trouble", "difficulty breathing", "shortness of breath", "can't breathe", "choking", "suffocating", "ಉಸಿರಾಟ", "सांस लेने में तकलीफ", "శ్వాస"],
        "severity": "CRITICAL",
        "department": "Pulmonology / Emergency Medicine",
        "title": {"en": "Severe Breathing Difficulty"},
        "steps": {
            "en": [
                "Call 112 / 108 immediately if lips look bluish or speaking is difficult.",
                "Keep the person sitting upright in fresh air.",
                "Assist with a prescribed rescue inhaler if available; do not lay flat.",
            ]
        },
    },
    {
        "id": "snake_bite",
        "keywords": ["snake", "snake bite", "venom", "ಹಾವು", "सांप", "పాము"],
        "severity": "CRITICAL",
        "department": "Emergency Medicine (Anti-Venom Center)",
        "title": {"en": "Snake Bite Emergency"},
        "steps": {
            "en": [
                "Call 108 / 112 immediately and proceed to the nearest hospital with anti-snake venom.",
                "Keep the bitten limb completely still and below heart level.",
                "Do NOT cut the wound, suck venom, or apply tight tourniquets.",
            ]
        },
    },
    {
        "id": "stroke",
        "keywords": ["stroke", "face droop", "slurred speech", "paralysis", "unconscious", "not waking up", "ಪಾರ್ಶ್ವವಾಯು", "लकवा", "పక్షవాతం"],
        "severity": "CRITICAL",
        "department": "Neurology / Emergency Medicine",
        "title": {"en": "Possible Stroke / Unconsciousness Emergency"},
        "steps": {
            "en": [
                "Call 112 / 108 immediately — stroke treatment is time-critical.",
                "Note the exact time symptoms started for emergency staff.",
                "Do NOT give food, water, or pills if drowsy or unable to swallow.",
            ]
        },
    },
    {
        "id": "bleeding",
        "keywords": SEVERE_TRAUMA_KEYWORDS,
        "severity": "CRITICAL",
        "department": "Orthopedics / Emergency Trauma",
        "title": {"en": "Severe Bleeding / Major Trauma Injury"},
        "steps": {
            "en": [
                "Call 112 / 108 immediately for road accidents, fractures, or heavy bleeding.",
                "Apply firm, continuous pressure over a bleeding wound with a clean cloth.",
                "Do NOT try to straighten a suspected fracture.",
            ]
        },
    },
]


def _is_minor_injury_query(q_lower: str) -> bool:
    has_minor = any(m in q_lower for m in MINOR_INJURY_INDICATORS)
    has_severe = any(s in q_lower for s in SEVERE_TRAUMA_KEYWORDS)
    if has_severe:
        return False
    if has_minor and any(w in q_lower for w in ["burn", "cut", "scrape", "wound", "kitchen", "finger", "ಗಾಯ", "ಸುಟ್ಟ", "जलन", "कट", "గాయం"]):
        return True
    return ("kitchen burn" in q_lower or "paper cut" in q_lower) and not has_severe


def _detect_urgent_rule(q_lower: str) -> Optional[Dict[str, Any]]:
    if _is_minor_injury_query(q_lower):
        return None
    for rule in EMERGENCY_RULES:
        if any(kw in q_lower for kw in rule["keywords"]):
            return rule
    return None


def _call_gemini_text(prompt: str, system_instruction: str) -> Optional[str]:
    key = get_gemini_key()
    if not key:
        return None
    try:
        from google import genai  # type: ignore
        from google.genai import types  # type: ignore

        client = genai.Client(api_key=key)
        resp = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=prompt,
            config=types.GenerateContentConfig(system_instruction=system_instruction, temperature=0.3),
        )
        return (resp.text or "").strip() or None
    except Exception as exc:
        logger.warning("Gemini text fallback active: %s", exc)
        return None


def save_ai_conversation(
    user_id: Optional[int],
    session_key: str,
    lang: str,
    query_text: str,
    response_text: str,
    severity_level: str,
    dept: str,
) -> None:
    try:
        with get_db_connection() as conn:
            conn.execute(
                """
                INSERT INTO ai_conversations(
                    user_id, session_key, language, query_text, response_text, severity_level, recommended_department, created_at
                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                """,
                (user_id, session_key, lang, query_text, response_text, severity_level, dept, datetime.now().isoformat()),
            )
    except Exception as exc:
        logger.warning("Could not persist AI conversation: %s", exc)


def get_ai_history(user_id: Optional[int], session_key: str, limit: int = 12) -> List[Dict[str, Any]]:
    with get_db_connection() as conn:
        if user_id:
            return conn.execute(
                "SELECT * FROM ai_conversations WHERE user_id = %s ORDER BY id DESC LIMIT %s",
                (user_id, limit),
            ).fetchall()
        return conn.execute(
            "SELECT * FROM ai_conversations WHERE session_key = %s ORDER BY id DESC LIMIT %s",
            (session_key, limit),
        ).fetchall()


def _build_db_grounded_answer(
    question: str,
    lang: str,
    user_id: Optional[int] = None,
    user_state: Optional[str] = None,
    user_district: Optional[str] = None,
    gps_lat: Optional[float] = None,
    gps_lon: Optional[float] = None,
) -> Optional[Dict[str, Any]]:
    q = (question or "").lower()
    is_appt_q = any(w in q for w in ["my appointment", "my token", "token number", "how many patients", "waiting", "queue"])
    is_hosp_doc_q = any(w in q for w in ["hospital", "clinic", "near me", "closest", "doctor", "available", "specialist", "today"]) or any(
        kw in q for kw in SPECIALTY_SYNONYMS
    )
    is_rx_q = any(w in q for w in ["my prescription", "explain prescription", "uploaded report", "my report"])
    if not (is_appt_q or is_hosp_doc_q or is_rx_q):
        return None

    facts: List[str] = []
    dept = next((sp for kw, sp in SPECIALTY_SYNONYMS.items() if kw in q), "General Medicine")

    if is_appt_q:
        if user_id is None:
            facts.append("Please log in as a patient to view your appointment booking ID, OPD token, and live queue wait time.")
        else:
            appts = [a for a in get_patient_appointments_list(int(user_id)) if a["status"] not in ("Cancelled", "Completed", "No-Show")]
            if not appts:
                facts.append("You currently have no active upcoming appointments.")
            else:
                for a in appts[:3]:
                    qd = get_opd_queue_status(int(a["doctor_id"]), a["appointment_date"], int(a["token_number"]))
                    facts.append(
                        f"- **Booking {a['booking_code']}** — {a['doctor_name']} ({a['specialization']}) at **{a['hospital_name']}** on {a['appointment_date']} ({a['slot_time']}). "
                        f"Your Token: **#{int(a['token_number']):02d}** (`{a['status']}`) | Now Serving: **#{qd['current_token']:02d}** | Waiting ahead: **{qd['patients_ahead']}** (~{qd['estimated_wait_mins']} mins estimate)."
                    )

    if is_rx_q:
        if user_id is None:
            facts.append("Please log in to view your prescriptions and uploaded records.")
        else:
            rxs = get_prescriptions_for_patient(int(user_id))
            docs = list_patient_documents(int(user_id))["documents"]
            if rxs:
                rx0 = rxs[0]
                facts.append(f"- **Latest Prescription ({rx0['visit_date']}):** {rx0['doctor_name']} — *{rx0['diagnosis']}* | Summary: {rx0.get('simple_english_summary')}")
            facts.append(f"- **Uploaded Records:** {len(docs)} document(s) stored in your Health Vault.")

    if is_hosp_doc_q:
        disc = discover_hospitals(state=user_state, district=user_district, user_lat=gps_lat, user_lon=gps_lon, fetch_external=False)
        hosps = disc["hospitals"][:4]
        if hosps:
            lines = [f"- **{h['name']}** ({h['city']}, {h['state']}) — Ph: {h['phone']}" + (f" ({h['distance_km']} km)" if h.get("distance_km") is not None else "") for h in hosps]
            facts.append("**Hospitals in Directory:**\n" + "\n".join(lines))
        spec_filter = next((sp for kw, sp in SPECIALTY_SYNONYMS.items() if kw in q), None)
        docs = list_doctors(state=user_state, district=user_district, specialization=spec_filter)
        today_s = date.today().isoformat()
        if docs:
            dlines = []
            for d in docs[:5]:
                eff = compute_doctor_effective_status(d, today_s)
                slots = get_slots_for_date(int(d["id"]), today_s).get("available_slots", [])
                nxt = slots[0] if slots else "Check upcoming dates"
                dlines.append(f"- **{d['full_name']}** ({d['specialization']}) at *{d['hospital_name']}* — Status Today: **{eff}** ({len(slots)} open slots, next: {nxt})")
            facts.append("**Available Doctors:**\n" + "\n".join(dlines))
        else:
            facts.append("No matching doctors found for the selected location/specialization filter.")

    if not facts:
        return None
    text = "\n\n".join(facts)
    if lang != "en" and get_gemini_key():
        tname = LANG_NAMES.get(lang, "English")
        translated = _call_gemini_text(
            f"Translate these exact HospitEase database results cleanly into {tname} without changing any numbers or names:\n\n{text}",
            f"Translate strictly into {tname}.",
        )
        if translated:
            text = translated
    return {"answer": text, "recommended_department": dept, "is_urgent": False, "severity_level": "Database Grounded", "source": "HospitEase MySQL + AI"}


def _call_gemini_audio(audio_bytes: bytes, mime_type: str, prompt: str, system_instruction: str) -> Optional[str]:
    key = get_gemini_key()
    if not key or not audio_bytes:
        return None
    try:
        from google import genai  # type: ignore
        from google.genai import types  # type: ignore

        client = genai.Client(api_key=key)
        audio_part = types.Part.from_bytes(data=audio_bytes, mime_type=mime_type)
        resp = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=[audio_part, prompt],
            config=types.GenerateContentConfig(system_instruction=system_instruction, temperature=0.3),
        )
        return (resp.text or "").strip() or None
    except Exception as exc:
        logger.warning("Gemini audio call failed: %s", exc)
        return None


def _offline_guidance(question: str, lang: str) -> Dict[str, Any]:
    q = (question or "").lower()
    if _is_minor_injury_query(q):
        answers = {
            "en": (
                "**Injury Assessment:** Minor Injury (Safe Home First-Aid)\n\n"
                "- **Minor burn:** Cool under running tap water for 10–15 minutes; do not apply toothpaste, butter, or ice.\n"
                "- **Minor cut:** Wash gently with clean water, press cleanly for 3–5 minutes, and cover.\n"
                "- **See a Doctor if:** Spreading redness, pus, deep wound, or bleeding continues past 10 minutes."
            ),
            "kn": (
                "**ಗಾಯದ ಮಟ್ಟ:** ಸಣ್ಣ ಗಾಯ (ಸುರಕ್ಷಿತ ಮನೆ ಪ್ರಥಮ ಚಿಕಿತ್ಸೆ)\n\n"
                "- **ಸಣ್ಣ ಸುಟ್ಟ ಗಾಯ:** 10–15 ನಿಮಿಷ ತಣ್ಣನೆಯ ಶುದ್ಧ ನೀರಿನ ಕೆಳಗೆ ಹಿಡಿಯಿರಿ. ಟೂತ್‌ಪೇಸ್ಟ್, ಬೆಣ್ಣೆ ಅಥವಾ ಐಸ್ ಹಚ್ಚಬೇಡಿ.\n"
                "- **ಸಣ್ಣ ಕಟ್ ಗಾಯ:** ಶುದ್ಧ ನೀರಿನಿಂದ ತೊಳೆದು ಸ್ವಚ್ಛ ಬಟ್ಟೆಯಿಂದ 3–5 ನಿಮಿಷ ಒತ್ತಿ ಬ್ಯಾಂಡೇಜ್ ಹಾಕಿ."
            ),
            "hi": (
                "**चोट का स्तर:** मामूली चोट (सुरक्षित घरेलू प्राथमिक उपचार)\n\n"
                "- **हल्की जलन:** 10–15 मिनट ठंडे बहते पानी के नीचे रखें। टूथपेस्ट, मक्खन या बर्फ न लगाएं।\n"
                "- **छोटा कट:** साफ पानी से धोकर साफ कपड़े से 3–5 मिनट दबाव दें और पट्टी लगाएं।"
            ),
            "te": (
                "**గాయం స్థాయి:** చిన్న గాయం (సురక్షితమైన ఇంటి ప్రథమ చికిత్స)\n\n"
                "- **చిన్న కాలిన గాయం:** 10–15 నిమిషాలు చల్లని శుభ్రమైన నీటి క్రింద ఉంచండి. టూత్‌పేస్ట్, వెన్న లేదా ఐస్ పెట్టవద్దు.\n"
                "- **చిన్న కోత:** శుభ్రమైన నీటితో కడిగి శుభ్రమైన గుడ్డతో 3–5 నిమిషాలు నొక్కి పట్టి బ్యాండేజ్ వేయండి."
            ),
        }
        return {
            "answer": answers.get(lang, answers["en"]),
            "recommended_department": "General Medicine",
            "is_urgent": False,
            "severity_level": "Minor",
            "source": "HospitEase Clinical Safety Engine",
        }
    rule = _detect_urgent_rule(q)
    if rule:
        steps = "\n".join(f"- {s}" for s in rule["steps"]["en"])
        return {
            "answer": f"**{rule['severity']} Alert: {rule['title']['en']}**\n\n{steps}\n\nCall **112 / 108** immediately.\nDepartment: {rule['department']}",
            "recommended_department": rule["department"].split("/")[0].strip(),
            "is_urgent": True,
            "severity_level": rule["severity"],
            "source": "HospitEase Clinical Safety Engine",
        }
    if any(w in q for w in ["fever", "cold", "cough", "throat", "बुखार", "जुकाम", "खांसी", "ಜ್ವರ", "ಕೆಮ್ಮು", "జ్వరం", "దగ్గు"]):
        fever_answers = {
            "en": "**Fever / Viral Guidance:** Rest well, sip warm fluids/ORS, monitor temperature every 6 hours, and consult **General Medicine** if fever lasts >3 days or exceeds 103°F. Never self-start antibiotics.",
            "kn": "**ಜ್ವರ / ಶೀತ ಸಲಹೆ:** ವಿಶ್ರಾಂತಿ ಪಡೆಯಿರಿ, ಬೆಚ್ಚಗಿನ ನೀರು/ORS ಕುಡಿಯಿರಿ. 3 ದಿನಕ್ಕಿಂತ ಹೆಚ್ಚು ಜ್ವರ ಇದ್ದರೆ **ಜನರಲ್ ಮೆಡಿಸಿನ್** ವೈದ್ಯರನ್ನು ಭೇಟಿ ಮಾಡಿ.",
            "hi": "**बुखार / खांसी देखभाल:** आराम करें, गुनगुना पानी व ORS पिएं। 3 दिन से अधिक बुखार रहने पर **जनरल मेडिसिन** डॉक्टर से मिलें।",
            "te": "**జ్వరం / దగ్గు సలహా:** విశ్రాంతి తీసుకోండి, గోరువెచ్చని నీరు/ORS త్రాగండి. 3 రోజులకు మించి జ్వరం ఉంటే **జనరల్ మెడిసిన్** డాక్టర్‌ను కలవండి.",
        }
        return {
            "answer": fever_answers.get(lang, fever_answers["en"]),
            "recommended_department": "General Medicine",
            "is_urgent": False,
            "severity_level": "General",
            "source": "HospitEase Multilingual Knowledge Engine",
        }
    general_answers = {
        "en": (
            "**HospitEase Health Information (Educational Only):**\n"
            "- Stay hydrated, rest, and avoid self-medicating with antibiotics or prescription drugs.\n"
            "- Book an OPD consultation in **Appointment Booking** to consult a verified doctor.\n"
            "- This assistant never confirms medical diagnoses or writes prescriptions."
        ),
        "kn": (
            "**HospitEase ಆರೋಗ್ಯ ಮಾಹಿತಿ (ಶೈಕ್ಷಣಿಕ ಮಾಹಿತಿ ಮಾತ್ರ):**\n"
            "- ಸಾಕಷ್ಟು ನೀರು ಕುಡಿಯಿರಿ, ವಿಶ್ರಾಂತಿ ಪಡೆಯಿರಿ ಮತ್ತು ವೈದ್ಯರ ಸಲಹೆಯಿಲ್ಲದೆ ಮಾತ್ರೆಗಳನ್ನು ಸೇವಿಸಬೇಡಿ.\n"
            "- ನಿಖರ ತಪಾಸಣೆಗಾಗಿ **Appointment Booking** ನಲ್ಲಿ ವೈದ್ಯರನ್ನು ಬುಕ್ ಮಾಡಿ."
        ),
        "hi": (
            "**HospitEase स्वास्थ्य जानकारी (केवल शैक्षिक मार्गदर्शन):**\n"
            "- पर्याप्त पानी पिएं, आराम करें और बिना डॉक्टर की सलाह के दवा न लें।\n"
            "- सही जांच के लिए **Appointment Booking** से डॉक्टर का स्लॉट बुक करें।"
        ),
        "te": (
            "**HospitEase ఆరోగ్య సమాచారం (అవగాహన కోసం మాత్రమే):**\n"
            "- తగినంత నీరు త్రాగండి, విశ్రాంతి తీసుకోండి మరియు డాక్టర్ సలహా లేకుండా మందులు వాడవద్దు.\n"
            "- ఖచ్చితమైన పరీక్ష కోసం **Appointment Booking** ద్వారా డాక్టర్‌ను బుక్ చేయండి."
        ),
    }
    return {
        "answer": general_answers.get(lang, general_answers["en"]),
        "recommended_department": "General Medicine",
        "is_urgent": False,
        "severity_level": "General",
        "source": "HospitEase Multilingual Knowledge Engine",
    }


def synthesize_speech_audio(text: str, lang: str = "en") -> Tuple[Optional[bytes], str]:
    plain = " ".join((text or "").replace("**", "").replace("*", "").replace("#", "").split())[:900]
    if not plain:
        return None, ""
    try:
        import io
        from gtts import gTTS  # type: ignore

        buf = io.BytesIO()
        gTTS(text=plain, lang=lang if lang in LANG_NAMES else "en").write_to_fp(buf)
        data = buf.getvalue()
        if data:
            return data, "audio/mp3"
    except Exception:
        pass
    if platform.system() == "Windows":
        try:
            with tempfile.TemporaryDirectory() as tmpd:
                txt_p = os.path.join(tmpd, "s.txt")
                wav_p = os.path.join(tmpd, "s.wav")
                with open(txt_p, "w", encoding="utf-8") as fh:
                    fh.write(plain)
                subprocess.run(
                    [
                        "powershell",
                        "-NoProfile",
                        "-Command",
                        f"Add-Type -AssemblyName System.Speech; $s=New-Object System.Speech.Synthesis.SpeechSynthesizer; $s.SetOutputToWaveFile('{wav_p}'); $s.Speak((Get-Content -Raw -Encoding UTF8 '{txt_p}')); $s.Dispose()",
                    ],
                    check=True,
                    capture_output=True,
                    timeout=8,
                )
                if os.path.exists(wav_p):
                    wb = open(wav_p, "rb").read()
                    if len(wb) > 44:
                        return wb, "audio/wav"
        except Exception:
            pass
    return None, ""


def ask_ai_assistant(
    query: str,
    lang: str = "en",
    user_id: Optional[int] = None,
    user_state: Optional[str] = None,
    user_district: Optional[str] = None,
    gps_lat: Optional[float] = None,
    gps_lon: Optional[float] = None,
    session_key: str = "guest",
    audio_b64: Optional[str] = None,
    audio_mime: str = "audio/wav",
) -> Dict[str, Any]:
    tname = LANG_NAMES.get(lang, "English")
    if audio_b64 and not (query or "").strip():
        try:
            raw_audio = base64.b64decode(audio_b64)
        except Exception:
            raw_audio = b""
        gem_audio = _call_gemini_audio(
            raw_audio,
            audio_mime or "audio/wav",
            f"Listen to this patient voice query and respond helpfully in {tname}. Never diagnose or prescribe.",
            f"You are HospitEase Voice Health Assistant. Respond strictly in {tname}.",
        )
        if gem_audio:
            res = {"answer": gem_audio, "recommended_department": "General Medicine", "is_urgent": False, "severity_level": "Voice", "source": "Gemini Voice AI"}
        else:
            fallback_voice = {
                "en": "Voice clip received, but cloud audio transcription requires `GEMINI_API_KEY` in `.env`. Use browser speech-to-text or type your question above.",
                "kn": "ಧ್ವನಿ ರೆಕಾರ್ಡಿಂಗ್ ಸ್ವೀಕರಿಸಲಾಗಿದೆ, ಆದರೆ ಕ್ಲೌಡ್ ಆಡಿಯೋ ವಿಶ್ಲೇಷಣೆಗೆ `.env` ನಲ್ಲಿ `GEMINI_API_KEY` ಅಗತ್ಯವಿದೆ.",
                "hi": "वॉयस रिकॉर्डिंग प्राप्त हुई, लेकिन क्लाउड ऑडियो ट्रांसक्रिप्शन के लिए `.env` में `GEMINI_API_KEY` आवश्यक है।",
                "te": "వాయిస్ రికార్డింగ్ అందింది, కానీ క్లౌడ్ ఆడియో కోసం `.env` లో `GEMINI_API_KEY` అవసరం.",
            }
            res = {"answer": fallback_voice.get(lang, fallback_voice["en"]), "recommended_department": "General Medicine", "is_urgent": False, "severity_level": "General", "source": "Voice Fallback"}
        save_ai_conversation(user_id, session_key, lang, "[Voice Audio]", res["answer"], res["severity_level"], res["recommended_department"])
        audio_bytes, mime = synthesize_speech_audio(res["answer"], lang)
        res["voice_b64"] = base64.b64encode(audio_bytes).decode("ascii") if audio_bytes else ""
        res["voice_mime"] = mime
        return res

    db_res = _build_db_grounded_answer(query, lang, user_id, user_state, user_district, gps_lat, gps_lon)
    if db_res is not None:
        res = db_res
    else:
        gem = _call_gemini_text(
            query.strip(),
            f"You are HospitEase Healthcare Information Assistant. Respond strictly in {tname}. Never diagnose or prescribe medicines; classify severity safely.",
        )
        if gem:
            urgent = _detect_urgent_rule(query.lower()) is not None
            res = {
                "answer": gem,
                "recommended_department": "Emergency Medicine" if urgent else "General Medicine",
                "is_urgent": urgent,
                "severity_level": "Urgent" if urgent else "General",
                "source": "Gemini Healthcare AI",
            }
        else:
            res = _offline_guidance(query, lang)

    save_ai_conversation(
        user_id,
        session_key,
        lang,
        query.strip() or "[empty]",
        res["answer"],
        res.get("severity_level", "General"),
        res.get("recommended_department", "General Medicine"),
    )
    audio_bytes, mime = synthesize_speech_audio(res["answer"], lang)
    res["voice_b64"] = base64.b64encode(audio_bytes).decode("ascii") if audio_bytes else ""
    res["voice_mime"] = mime
    return res


def triage_emergency(description: str, lang: str = "en") -> Dict[str, Any]:
    q = (description or "").lower()
    rule = _detect_urgent_rule(q)
    if rule:
        return {
            "severity": rule["severity"],
            "title": rule["title"]["en"],
            "department": rule["department"],
            "steps": rule["steps"]["en"],
        }
    if _is_minor_injury_query(q):
        return {
            "severity": "MINOR",
            "title": "Minor Injury Assessment (Not a Critical Emergency)",
            "department": "General Medicine",
            "steps": [
                "Cool minor burns under running water for 10–15 mins; clean minor cuts with soap and water.",
                "Call 112/108 only if bleeding won't stop after 10 minutes or pain/swelling worsens.",
            ],
        }
    return {
        "severity": "URGENT",
        "title": "Urgent Medical Attention Recommended",
        "department": "Emergency Medicine",
        "steps": [
            "If unconscious, chest pain, severe bleeding, or breathing trouble, call 112 or 108 immediately.",
            "Keep the person resting and proceed to the nearest 24x7 emergency hospital.",
        ],
    }
