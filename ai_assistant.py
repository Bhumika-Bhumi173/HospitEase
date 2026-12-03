"""AI Healthcare Assistant, AI Emergency Triage, and Plain-Language Medicine Explainer.

Uses Google Gemini (`google-genai`) when `GEMINI_API_KEY` is provided in `.env`,
and falls back gracefully to a medically-safe multilingual clinical knowledge engine
for English, Kannada, and Telugu when offline or unconfigured.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple

from config import GEMINI_API_KEY, GEMINI_MODEL

EMERGENCY_KEYWORDS = [
    "chest pain", "heart attack", "can't breathe", "cannot breathe", "breathing difficulty",
    "shortness of breath", "unconscious", "fainted", "seizure", "fits", "stroke",
    "paralysis", "face drooping", "slurred speech", "heavy bleeding", "severe bleeding",
    "accident", "snakebite", "snake bite", "poison", "overdose", "choking",
    "severe burn", "suicide", "labor pain", "pregnancy bleeding",
    # Kannada transliterations & script
    "ಎದೆ ನೋವು", "ಉಸಿರಾಟ", "ಪ್ರಜ್ಞೆ", "ರಕ್ತಸ್ರಾವ", "ಹಾವು", "ಅಪಘಾತ", "ವಿಷ",
    # Telugu transliterations & script
    "ఛాతీ నొప్పి", "శ్వాస", "స్పృహ", "రక్తస్రావం", "పాము", "ప్రమాదం", "విషం",
]

MEDICINE_KNOWLEDGE_BASE: Dict[str, Dict[str, str]] = {
    "paracetamol": {
        "en": "Reduces fever and relieves mild-to-moderate pain (headache, body ache). Always take after food and do not exceed doctor-advised daily dose.",
        "kn": "ಜ್ವರವನ್ನು ಕಡಿಮೆ ಮಾಡುತ್ತದೆ ಮತ್ತು ತಲೆನೋವು/ಮೈಕೈ ನೋವನ್ನು ಶಮನಗೊಳಿಸುತ್ತದೆ. ಆಹಾರದ ನಂತರ ಸೇವಿಸಿ.",
        "te": "జ్వరాన్ని తగ్గిస్తుంది మరియు తలనొప్పి/ఒళ్ళు నొప్పులను తగ్గిస్తుంది. ఆహారం తర్వాత వేసుకోండి.",
    },
    "dolo": {
        "en": "Contains Paracetamol to bring down fever and ease body pain. Take with water after meals.",
        "kn": "ಜ್ವರ ಮತ್ತು ದೇಹದ ನೋವನ್ನು ಕಡಿಮೆ ಮಾಡುವ ಪ್ಯಾರಸಿಟಮಾಲ್ ಮಾತ್ರೆ. ಊಟದ ನಂತರ ನೀರಿನೊಂದಿಗೆ ತೆಗೆದುಕೊಳ್ಳಿ.",
        "te": "జ్వరం మరియు శరీర నొప్పిని తగ్గించే పారాసెటమాల్ మాత్ర. భోజనం తర్వాత నీటితో వేసుకోండి.",
    },
    "cetirizine": {
        "en": "Antihistamine that relieves sneezing, runny nose, watery eyes, and skin itching/allergy. Best taken at night as it may cause mild sleepiness.",
        "kn": "ಸೀನು, ಮೂಗು ಸೋರುವಿಕೆ ಮತ್ತು ಚರ್ಮದ ಅಲರ್ಜಿಯನ್ನು ಕಡಿಮೆ ಮಾಡುತ್ತದೆ. ಸ್ವಲ್ಪ ನಿದ್ದೆ ಬರಬಹುದಾದ್ದರಿಂದ ರಾತ್ರಿ ತೆಗೆದುಕೊಳ್ಳುವುದು ಉತ್ತಮ.",
        "te": "తుమ్ములు, ముక్కు కారడం మరియు చర్మ అలర్జీని తగ్గిస్తుంది. రాత్రిపూట వేసుకోవడం మంచిది (కొంచెం నిద్ర రావచ్చు).",
    },
    "amoxicillin": {
        "en": "Antibiotic used to treat bacterial infections (throat, ear, chest, or urinary infection). Complete the full prescribed course even if you feel better early.",
        "kn": "ಬ್ಯಾಕ್ಟೀರಿಯಾ ಸೋಂಕುಗಳನ್ನು ಗುಣಪಡಿಸುವ ಆಂಟಿಬಯೋಟಿಕ್. ಹುಷಾರಾದರೂ ವೈದ್ಯರು ಹೇಳಿದ ಪೂರ್ಣ ದಿನಗಳ ಕೋರ್ಸ್ ಮುಗಿಸಿ.",
        "te": "బాక్టీరియా ఇన్ఫెక్షన్లను తగ్గించే యాంటీబయాటిక్. త్వరగా తగ్గినా డాక్టర్ చెప్పిన పూర్తి కోర్సు వాడాలి.",
    },
    "azithromycin": {
        "en": "Antibiotic for respiratory, throat, or bacterial infections. Finish the full course as prescribed.",
        "kn": "ಗಂಟಲು ಮತ್ತು ಉಸಿರಾಟದ ಬ್ಯಾಕ್ಟೀರಿಯಾ ಸೋಂಕಿಗೆ ಆಂಟಿಬಯೋಟಿಕ್. ಪೂರ್ಣ ಕೋರ್ಸ್ ಮುಗಿಸಿ.",
        "te": "గొంతు మరియు శ్వాసకోశ బాక్టీరియా ఇన్ఫెక్షన్లకు యాంటీబయాటిక్. పూర్తి కోర్సు వేసుకోండి.",
    },
    "pantoprazole": {
        "en": "Reduces stomach acid and prevents acidity, heartburn, or gastritis. Usually taken 30 minutes before breakfast.",
        "kn": "ಹೊಟ್ಟೆಯ ಆಮ್ಲೀಯತೆ (ಅಸಿಡಿಟಿ) ಮತ್ತು ಎದೆಯುರಿ ಕಡಿಮೆ ಮಾಡುತ್ತದೆ. ಸಾಮಾನ್ಯವಾಗಿ ಬೆಳಗಿನ ಉಪಹಾರಕ್ಕೆ 30 ನಿಮಿಷ ಮೊದಲು ತೆಗೆದುಕೊಳ್ಳಬೇಕು.",
        "te": "కడుపులో ఆమ్లాన్ని తగ్గించి ఎసిడిటీ, గ్యాస్ మరియు ఛాతీ మంటను తగ్గిస్తుంది. ఉదయం అల్పాహారానికి 30 నిమిషాల ముందు వేసుకోవాలి.",
    },
    "metformin": {
        "en": "Helps control blood sugar levels in Type 2 diabetes. Take with or right after meals and never skip doses without medical advice.",
        "kn": "ಸಕ್ಕರೆ ಕಾಯಿಲೆ (ಮಧುಮೇಹ) ನಿಯಂತ್ರಿಸಲು ಸಹಾಯ ಮಾಡುತ್ತದೆ. ಊಟದೊಂದಿಗೆ ಅಥವಾ ಊಟದ ನಂತರ ತೆಗೆದುಕೊಳ್ಳಿ.",
        "te": "టైప్ 2 షుగర్ (మధుమేహం) నియంత్రణకు సహాయపడుతుంది. భోజనంతో పాటు లేదా భోజనం తర్వాత వేసుకోండి.",
    },
    "amlodipine": {
        "en": "Lowers high blood pressure (hypertension) and protects your heart and kidneys. Take at the same time every day.",
        "kn": "ಹೆಚ್ಚಿದ ರಕ್ತದೊತ್ತಡವನ್ನು (ಬಿಪಿ) ನಿಯಂತ್ರಿಸುತ್ತದೆ. ಪ್ರತಿದಿನ ಒಂದೇ ಸಮಯಕ್ಕೆ ತೆಗೆದುಕೊಳ್ಳಿ.",
        "te": "అధిక రక్తపోటు (బీపీ) ను నియంత్రిస్తుంది. ప్రతిరోజూ ఒకే సమయానికి వేసుకోండి.",
    },
    "vitamin": {
        "en": "Nutritional supplement supporting immunity, energy, and tissue recovery.",
        "kn": "ರೋಗನಿರೋಧಕ ಶಕ್ತಿ ಮತ್ತು ದೇಹದ ಚೇತರಿಕೆಗೆ ಸಹಾಯ ಮಾಡುವ ವಿಟಮಿನ್ ಪೂರಕ.",
        "te": "రోగనిరోధక శక్తి మరియు శరీరం త్వరగా కోలుకోవడానికి సహాయపడే విటమిన్ సప్లిమెంట్.",
    },
    "ors": {
        "en": "Oral Rehydration Salts restore water and essential minerals lost due to diarrhea, vomiting, or dehydration.",
        "kn": "ಭೇದಿ, ವಾಂತಿ ಅಥವಾ ನಿರ್ಜಲೀಕರಣದಿಂದ ಕಳೆದುಹೋದ ನೀರು ಮತ್ತು ಲವಣಗಳನ್ನು ಮರುಪೂರಣ ಮಾಡುತ್ತದೆ.",
        "te": "విరేచనాలు, వాంతులు లేదా డీహైడ్రేషన్ వల్ల కోల్పోయిన నీరు మరియు లవణాలను తిరిగి అందిస్తుంది.",
    },
}


def explain_medicine_purpose(medicine_name: str, lang: str = "en", custom_purpose: str = "") -> str:
    """Return a clear, patient-friendly explanation of a tablet/medicine in EN/KN/TE."""
    low = (medicine_name or "").lower()
    for key, translations in MEDICINE_KNOWLEDGE_BASE.items():
        if key in low:
            return translations.get(lang, translations["en"])
    if custom_purpose:
        if lang == "kn":
            return f"ವೈದ್ಯರ ಸೂಚನೆ: {custom_purpose}"
        if lang == "te":
            return f"డాక్టర్ సూచన: {custom_purpose}"
        return custom_purpose
    defaults = {
        "en": "Prescribed by your doctor to aid recovery. Follow the exact dosage and meal instructions on your prescription.",
        "kn": "ನಿಮ್ಮ ಚೇತರಿಕೆಗಾಗಿ ವೈದ್ಯರು ಸೂಚಿಸಿದ ಔಷಧಿ. ಪ್ರಿಸ್ಕ್ರಿಪ್ಷನ್‌ನಲ್ಲಿರುವ ಪ್ರಮಾಣ ಮತ್ತು ಸಮಯವನ್ನು ಅನುಸರಿಸಿ.",
        "te": "మీరు త్వరగా కోలుకోవడానికి డాక్టర్ సూచించిన మందు. ప్రిస్క్రిప్షన్‌లోని మోతాదు మరియు సమయాన్ని పాటించండి.",
    }
    return defaults.get(lang, defaults["en"])


def build_simple_prescription_explanation(
    diagnosis: str,
    medicines: List[Dict[str, Any]],
    instructions: str = "",
    follow_up_date: str = "",
    lang: str = "en",
) -> str:
    """Generate a clean, plain-language explanation of a prescription for rural & general patients."""
    if GEMINI_API_KEY:
        try:
            from google import genai

            client = genai.Client(api_key=GEMINI_API_KEY)
            lang_name = {"en": "simple, warm English", "kn": "simple Kannada (ಕನ್ನಡ)", "te": "simple Telugu (తెలుగు)"}.get(lang, "simple English")
            prompt = (
                f"Explain this doctor prescription in {lang_name} so a rural patient with limited medical knowledge "
                "can easily understand what condition they have, what each medicine is for, and how/when to take it safely. "
                "Do NOT invent new medicines or change dosages.\n"
                f"Diagnosis: {diagnosis}\n"
                f"Medicines: {medicines}\n"
                f"Doctor Instructions: {instructions}\n"
                f"Follow-up Date: {follow_up_date or 'As needed'}"
            )
            resp = client.models.generate_content(model=GEMINI_MODEL, contents=prompt)
            if resp and resp.text:
                return resp.text.strip()
        except Exception:
            pass

    lines = []
    if lang == "kn":
        lines.append(f"ರೋಗನಿರ್ಣಯ: {diagnosis}.")
        for i, m in enumerate(medicines, 1):
            purpose = explain_medicine_purpose(m.get("name", ""), "kn", m.get("purpose", ""))
            lines.append(
                f"{i}) {m.get('name')} ({m.get('dosage')}) — ಸಮಯ: {m.get('timings')} ({m.get('meal', 'After Food')}) "
                f"{m.get('duration_days', 5)} ದಿನಗಳು. ಉದ್ದೇಶ: {purpose}"
            )
        if instructions:
            lines.append(f"ಮುಖ್ಯ ಸಲಹೆ: {instructions}")
        if follow_up_date:
            lines.append(f"ಮುಂದಿನ ಭೇಟಿ ದಿನಾಂಕ: {follow_up_date}")
    elif lang == "te":
        lines.append(f"రోగ నిర్ధారణ: {diagnosis}.")
        for i, m in enumerate(medicines, 1):
            purpose = explain_medicine_purpose(m.get("name", ""), "te", m.get("purpose", ""))
            lines.append(
                f"{i}) {m.get('name')} ({m.get('dosage')}) — సమయం: {m.get('timings')} ({m.get('meal', 'After Food')}) "
                f"{m.get('duration_days', 5)} రోజులు. ఉపయోగం: {purpose}"
            )
        if instructions:
            lines.append(f"ముఖ్య సూచనలు: {instructions}")
        if follow_up_date:
            lines.append(f"తదుపరి డాక్టర్ సందర్శన తేదీ: {follow_up_date}")
    else:
        lines.append(f"Condition diagnosed: {diagnosis}.")
        for i, m in enumerate(medicines, 1):
            purpose = explain_medicine_purpose(m.get("name", ""), "en", m.get("purpose", ""))
            lines.append(
                f"{i}) Take {m.get('name')} ({m.get('dosage')}) at {m.get('timings')} "
                f"({m.get('meal', 'After Food')}) for {m.get('duration_days', 5)} days. "
                f"What it does: {purpose}"
            )
        if instructions:
            lines.append(f"Care Advice: {instructions}")
        if follow_up_date:
            lines.append(f"Follow-up Visit: Please return on {follow_up_date}.")
    return "\n".join(lines)


def detect_emergency_red_flags(text: str) -> bool:
    low = (text or "").lower()
    return any(kw in low for kw in EMERGENCY_KEYWORDS)


def _offline_health_guidance(query: str, lang: str) -> Tuple[str, str]:
    """Provide safe, structured offline clinical guidance and recommended specialist."""
    q = (query or "").lower()

    if any(w in q for w in ["fever", "temperature", "chills", "ಜ್ವರ", "జ్వరం"]):
        spec = "General Medicine"
        reply = {
            "en": (
                "**Possible Guidance (Fever / Viral Illness):**\n"
                "- Rest adequately and drink plenty of clean fluids (water, ORS, warm soup, coconut water).\n"
                "- Use a lukewarm wet cloth sponge on the forehead if temperature feels high.\n"
                "- Monitor temperature every 4–6 hours. Seek urgent hospital care if fever exceeds 103°F, lasts >3 days, or causes confusion/breathing trouble.\n"
                "- **Suggested Department:** General Medicine (or Pediatrics for children)."
            ),
            "kn": (
                "**ಜ್ವರಕ್ಕೆ ಪ್ರಾಥಮಿಕ ಮಾರ್ಗದರ್ಶನ:**\n"
                "- ಸಾಕಷ್ಟು ವಿಶ್ರಾಂತಿ ಪಡೆಯಿರಿ ಮತ್ತು ಶುದ್ಧ ನೀರು, ORS, ಬಿಸಿ ಸೂಪ್ ಕುಡಿಯಿರಿ.\n"
                "- ಉಗುರುಬೆಚ್ಚಗಿನ ನೀರಿನ ಬಟ್ಟೆಯಿಂದ ಹಣೆ ಒರೆಸಿ.\n"
                "- ಜ್ವರ 103°F ದಾಟಿದರೆ ಅಥವಾ 3 ದಿನಕ್ಕಿಂತ ಹೆಚ್ಚು ಇದ್ದರೆ ತಕ್ಷಣ ವೈದ್ಯರನ್ನು ಭೇಟಿ ಮಾಡಿ.\n"
                "- **ಶಿಫಾರಸು ಮಾಡಿದ ವಿಭಾಗ:** ಸಾಮಾನ್ಯ ವೈದ್ಯಕೀಯ (General Medicine)."
            ),
            "te": (
                "**జ్వరానికి ప్రాథమిక ఆరోగ్య సూచనలు:**\n"
                "- తగినంత విశ్రాంతి తీసుకోండి మరియు నీరు, ORS, గోరువెచ్చని ద్రవాలు ఎక్కువగా తాగండి.\n"
                "- జ్వరం ఎక్కువగా ఉంటే గోరువెచ్చని నీటిలో తడిపిన గుడ్డతో నుదుటిని తుడవండి.\n"
                "- జ్వరం 103°F దాటినా లేదా 3 రోజులకు మించి ఉన్నా వెంటనే డాక్టర్‌ను కలవండి.\n"
                "- **సూచించిన విభాగం:** జనరల్ మెడిసిన్ (General Medicine)."
            ),
        }
    elif any(w in q for w in ["cough", "cold", "throat", "asthma", "ಕೆಮ್ಮು", "ಶೀತ", "దగ్గు", "జలుబు"]):
        spec = "Pulmonology" if ("asthma" in q or "breath" in q) else "General Medicine"
        reply = {
            "en": (
                "**Possible Guidance (Cough / Cold / Throat Irritation):**\n"
                "- Sip warm water and do lukewarm salt-water gargles 2–3 times a day.\n"
                "- Avoid cold drinks, dust, and smoke; steam inhalation can ease nasal congestion.\n"
                "- Seek immediate emergency care if you feel chest tightness, wheezing, or shortness of breath.\n"
                f"- **Suggested Department:** {spec}."
            ),
            "kn": (
                "**ಕೆಮ್ಮು ಮತ್ತು ಗಂಟಲು ನೋವಿಗೆ ಸಲಹೆ:**\n"
                "- ಬಿಸಿ ನೀರು ಕುಡಿಯಿರಿ ಮತ್ತು ಉಪ್ಪು ನೀರಿನಿಂದ ಗಂಟಲು ಮುಕ್ಕಳಿಸಿ.\n"
                "- ಧೂಳು, ಹೊಗೆ ಮತ್ತು ತಂಪು ಪಾನೀಯಗಳಿಂದ ದೂರವಿರಿ.\n"
                "- ಉಸಿರಾಟದ ತೊಂದರೆ ಕಂಡುಬಂದರೆ ತಕ್ಷಣ ತುರ್ತು ಆಸ್ಪತ್ರೆಗೆ ಭೇಟಿ ನೀಡಿ.\n"
                f"- **ಶಿಫಾರಸು ಮಾಡಿದ ವಿಭಾಗ:** {spec}."
            ),
            "te": (
                "**దగ్గు మరియు గొంతు నొప్పికి సూచనలు:**\n"
                "- గోరువెచ్చని నీరు తాగండి మరియు ఉప్పు నీటితో గొంతు పుక్కిలించండి.\n"
                "- దుమ్ము, పొగ మరియు చల్లని పానీయాలకు దూరంగా ఉండండి.\n"
                "- శ్వాస తీసుకోవడంలో ఇబ్బంది ఉంటే వెంటనే అత్యవసర వైద్య సహాయం పొందండి.\n"
                f"- **సూచించిన విభాగం:** {spec}."
            ),
        }
    elif any(w in q for w in ["stomach", "acidity", "vomit", "diarrhea", "loose motion", "ಹೊಟ್ಟೆ", "ವಾಂತಿ", "కడుపు", "వాంతులు"]):
        spec = "Gastroenterology"
        reply = {
            "en": (
                "**Possible Guidance (Stomach / Digestion / Hydration):**\n"
                "- Take small, frequent sips of ORS (Oral Rehydration Solution) or clean water to prevent dehydration.\n"
                "- Eat light, bland foods (rice kanji, curd rice, banana); avoid spicy/oily street food.\n"
                "- Visit a doctor urgently if there is severe abdominal pain, blood in stool, or persistent vomiting.\n"
                "- **Suggested Department:** General Medicine / Gastroenterology."
            ),
            "kn": (
                "**ಹೊಟ್ಟೆ ನೋವು / ವಾಂತಿ-ಭೇದಿಗೆ ಪ್ರಾಥಮಿಕ ಸಲಹೆ:**\n"
                "- ನಿರ್ಜಲೀಕರಣ ತಡೆಯಲು ಸ್ವಲ್ಪ ಸ್ವಲ್ಪ ORS ಅಥವಾ ಶುದ್ಧ ನೀರು ಕುಡಿಯಿರಿ.\n"
                "- ಗಂಜಿ, ಮೊಸರನ್ನದಂತಹ ಹಗುರ ಆಹಾರ ಸೇವಿಸಿ; ಖಾರ ಮತ್ತು ಎಣ್ಣೆ ಪದಾರ್ಥ ತಪ್ಪಿಸಿ.\n"
                "- ತೀವ್ರ ಹೊಟ್ಟೆ ನೋವು ಇದ್ದರೆ ತಕ್ಷಣ ವೈದ್ಯರನ್ನು ಭೇಟಿ ಮಾಡಿ.\n"
                "- **ಶಿಫಾರಸು ಮಾಡಿದ ವಿಭಾಗ:** Gastroenterology / General Medicine."
            ),
            "te": (
                "**కడుపు నొప్పి / వాంతులు-విరేచనాలకు సూచనలు:**\n"
                "- డీహైడ్రేషన్ రాకుండా కొద్దికొద్దిగా ORS లేదా శుభ్రమైన నీరు తాగండి.\n"
                "- గంజి, పెరుగు అన్నం వంటి తేలికపాటి ఆహారం తీసుకోండి.\n"
                "- తీవ్రమైన కడుపు నొప్పి ఉంటే వెంటనే డాక్టర్‌ను సంప్రదించండి.\n"
                "- **సూచించిన విభాగం:** Gastroenterology / General Medicine."
            ),
        }
    elif any(w in q for w in ["joint", "knee", "back pain", "bone", "sprain", "ಮೂಳೆ", "ಬೆನ್ನು", "కీళ్ల", "నడుము"]):
        spec = "Orthopedics"
        reply = {
            "en": (
                "**Possible Guidance (Joint / Back / Sprain Care):**\n"
                "- Rest the affected joint and avoid lifting heavy weights.\n"
                "- Apply an ice pack wrapped in cloth for 15 minutes if there is fresh swelling or sprain.\n"
                "- Book an Orthopedic consultation if pain follows a fall, swelling persists, or walking is difficult.\n"
                "- **Suggested Department:** Orthopedics."
            ),
            "kn": (
                "**ಮೂಳೆ ಮತ್ತು ಕೀಲು ನೋವಿಗೆ ಸಲಹೆ:**\n"
                "- ನೋವಿರುವ ಭಾಗಕ್ಕೆ ವಿಶ್ರಾಂತಿ ನೀಡಿ ಮತ್ತು ಭಾರ ಎತ್ತಬೇಡಿ.\n"
                "- ಹೊಸ ಊತವಿದ್ದರೆ ಬಟ್ಟೆಯಲ್ಲಿ ಸುತ್ತಿದ ಐಸ್ ಪ್ಯಾಕ್ ಇಡಿ.\n"
                "- **ಶಿಫಾರಸು ಮಾಡಿದ ವಿಭಾಗ:** ಮೂಳೆ ತಜ್ಞರು (Orthopedics)."
            ),
            "te": (
                "**కీళ్ల మరియు నడుము నొప్పికి సూచనలు:**\n"
                "- నొప్పి ఉన్న భాగానికి విశ్రాంతి ఇవ్వండి, బరువులు ఎత్తకండి.\n"
                "- వాపు ఉంటే గుడ్డలో చుట్టిన ఐస్ ప్యాక్ పెట్టండి.\n"
                "- **సూచించిన విభాగం:** ఆర్థోపెడిక్స్ (Orthopedics)."
            ),
        }
    else:
        spec = "General Medicine"
        reply = {
            "en": (
                "**General Health & Recovery Guidance:**\n"
                "- Stay well hydrated, rest adequately, and keep a note of when your symptoms started and any temperature/BP readings.\n"
                "- Please avoid self-medicating with antibiotics or unknown tablets.\n"
                "- Book an OPD token in HospitEase with a General Physician so a doctor can examine you properly.\n"
                "- **Suggested Department:** General Medicine."
            ),
            "kn": (
                "**ಸಾಮಾನ್ಯ ಆರೋಗ್ಯ ಮಾರ್ಗದರ್ಶನ:**\n"
                "- ಸಾಕಷ್ಟು ನೀರು ಕುಡಿಯಿರಿ, ವಿಶ್ರಾಂತಿ ಪಡೆಯಿರಿ ಮತ್ತು ನಿಮ್ಮ ಲಕ್ಷಣಗಳು ಯಾವಾಗ ಪ್ರಾರಂಭವಾದವು ಎಂಬುದನ್ನು ಗಮನಿಸಿ.\n"
                "- ಸ್ವಂತವಾಗಿ ಆಂಟಿಬಯೋಟಿಕ್ ಮಾತ್ರೆಗಳನ್ನು ತೆಗೆದುಕೊಳ್ಳಬೇಡಿ.\n"
                "- ಹಾಸ್ಪಿಟೀಸ್ ಮೂಲಕ ಹತ್ತಿರದ ವೈದ್ಯರ OPD ಟೋಕನ್ ಬುಕ್ ಮಾಡಿ ತಪಾಸಣೆ ಮಾಡಿಸಿ."
            ),
            "te": (
                "**సాధారణ ఆరోగ్య సూచనలు:**\n"
                "- తగినంత నీరు తాగండి, విశ్రాంతి తీసుకోండి మరియు మీ లక్షణాలు ఎప్పుడు మొదలయ్యాయో గుర్తుంచుకోండి.\n"
                "- డాక్టర్ సలహా లేకుండా యాంటీబయాటిక్స్ వాడకండి.\n"
                "- HospitEase ద్వారా సమీపంలోని డాక్టర్ OPD టోకెన్ బుక్ చేసి పరీక్ష చేయించుకోండి."
            ),
        }

    return reply.get(lang, reply["en"]), spec


def ask_health_assistant(
    user_message: str,
    lang: str = "en",
    audio_bytes: Optional[bytes] = None,
    audio_mime: str = "audio/wav",
) -> Dict[str, Any]:
    """Multilingual AI Healthcare Assistant (supports text & audio input).

    Strict safety rule: never generates prescriptions or replaces a doctor.
    """
    is_emergency = detect_emergency_red_flags(user_message)
    lang_label = {"en": "English", "kn": "Kannada (ಕನ್ನಡ)", "te": "Telugu (తెలుగు)"}.get(lang, "English")

    if GEMINI_API_KEY:
        try:
            from google import genai
            from google.genai import types

            client = genai.Client(api_key=GEMINI_API_KEY)
            system_prompt = (
                "You are HospitEase AI Health Companion for rural & urban patients in India. "
                f"Respond clearly, compassionately, and simply in {lang_label}. "
                "STRICT SAFETY RULES:\n"
                "1) NEVER prescribe specific prescription medications, doses, or replace a licensed doctor.\n"
                "2) Provide understandable general health awareness, safe home recovery/hydration/rest tips, basic first-aid, "
                "and suggest which hospital department/specialist to book (e.g., General Medicine, Cardiology, Pediatrics, Orthopedics).\n"
                "3) If symptoms sound urgent (chest pain, breathlessness, stroke, severe bleeding, snakebite, unconsciousness), "
                "immediately advise calling 112 / 108 Ambulance and visiting the nearest 24x7 emergency hospital."
            )
            contents: List[Any] = [system_prompt]
            if audio_bytes:
                contents.append(types.Part.from_bytes(data=audio_bytes, mime_type=audio_mime))
                contents.append(
                    f"Listen to the patient's spoken audio (which may be in Kannada, Telugu, or English) "
                    f"and also consider their note: '{user_message or 'No extra text'}'. "
                    f"Reply in {lang_label}."
                )
            else:
                contents.append(f"Patient question/symptoms: {user_message}")

            resp = client.models.generate_content(model=GEMINI_MODEL, contents=contents)
            if resp and resp.text:
                text = resp.text.strip()
                emergency_flag = is_emergency or detect_emergency_red_flags(text)
                return {
                    "ok": True,
                    "response": text,
                    "is_emergency": emergency_flag,
                    "recommended_specialty": "Emergency Medicine" if emergency_flag else "General Medicine",
                    "source": "Gemini AI",
                }
        except Exception:
            pass

    if audio_bytes and not user_message.strip():
        msg = {
            "en": "Voice recording received! To transcribe live audio automatically, add `GEMINI_API_KEY` in `.env`, or use the Live Browser Mic above / type your symptoms below.",
            "kn": "ಧ್ವನಿ ರೆಕಾರ್ಡಿಂಗ್ ಸ್ವೀಕರಿಸಲಾಗಿದೆ! ಸ್ವಯಂಚಾಲಿತ ಆಡಿಯೋ ವಿಶ್ಲೇಷಣೆಗಾಗಿ `.env` ನಲ್ಲಿ `GEMINI_API_KEY` ಸೇರಿಸಿ, ಅಥವಾ ಮೇಲಿನ ಲೈವ್ ಮೈಕ್ ಬಳಸಿ.",
            "te": "వాయిస్ రికార్డింగ్ అందింది! ఆడియో విశ్లేషణ కోసం `.env` లో `GEMINI_API_KEY` చేర్చండి లేదా పైనున్న లైవ్ మైక్‌ను ఉపయోగించండి.",
        }
        return {
            "ok": True,
            "response": msg.get(lang, msg["en"]),
            "is_emergency": False,
            "recommended_specialty": "General Medicine",
            "source": "Offline Guidance",
        }

    offline_reply, spec = _offline_health_guidance(user_message, lang)
    if is_emergency:
        offline_reply = emergency_triage_assistant(user_message, lang)["guidance"]
        spec = "Emergency Medicine"
    return {
        "ok": True,
        "response": offline_reply,
        "is_emergency": is_emergency,
        "recommended_specialty": spec,
        "source": "Offline Clinical Guidance",
    }


def emergency_triage_assistant(
    symptoms: str,
    lang: str = "en",
    audio_bytes: Optional[bytes] = None,
    audio_mime: str = "audio/wav",
) -> Dict[str, Any]:
    """Dedicated AI Emergency Assistant for urgent symptoms & immediate 112/108 guidance."""
    low = (symptoms or "").lower()
    lang_label = {"en": "English", "kn": "Kannada (ಕನ್ನಡ)", "te": "Telugu (తెలుగు)"}.get(lang, "English")

    # Determine immediate structured first-aid category
    category = "General Medical Emergency"
    if any(w in low for w in ["chest", "heart", "ಎದೆ", "ఛాతీ"]):
        category = "Cardiac / Chest Pain Alert"
    elif any(w in low for w in ["breath", "chok", "asthma", "ಉಸಿರಾಟ", "శ్వాస"]):
        category = "Breathing / Airway Emergency"
    elif any(w in low for w in ["bleed", "accident", "fracture", "burn", "ರಕ್ತ", "ಅಪಘಾತ", "రక్త", "ప్రమాదం"]):
        category = "Trauma / Bleeding Emergency"
    elif any(w in low for w in ["snake", "bite", "poison", "ಹಾವು", "ವಿಷ", "పాము", "విషం"]):
        category = "Snakebite / Poisoning Emergency"
    elif any(w in low for w in ["unconscious", "faint", "seizure", "fits", "stroke", "ಪ್ರಜ್ಞೆ", "స్పృహ"]):
        category = "Neurological / Unconsciousness Alert"

    if GEMINI_API_KEY:
        try:
            from google import genai
            from google.genai import types

            client = genai.Client(api_key=GEMINI_API_KEY)
            prompt = (
                f"You are an Emergency First-Aid Triage Assistant in India. Reply immediately in {lang_label}. "
                "Give:\n"
                "1) Clear severity alert (advise calling 112 / 108 Ambulance immediately).\n"
                "2) 4-5 safe, immediate first-aid steps (what TO DO and what NOT to do) while waiting for the ambulance.\n"
                "3) NEVER prescribe medications.\n"
                f"Patient emergency description: {symptoms}"
            )
            contents: List[Any] = [prompt]
            if audio_bytes:
                contents.append(types.Part.from_bytes(data=audio_bytes, mime_type=audio_mime))
            resp = client.models.generate_content(model=GEMINI_MODEL, contents=contents)
            if resp and resp.text:
                return {
                    "category": category,
                    "severity": "HIGH — CALL 112 / 108 NOW",
                    "guidance": resp.text.strip(),
                    "source": "Gemini Emergency AI",
                }
        except Exception:
            pass

    offline_guides = {
        "Cardiac / Chest Pain Alert": {
            "en": (
                "🚨 **URGENT: Possible Heart / Chest Emergency — Call 112 or 108 Immediately!**\n"
                "- **DO:** Help the person sit upright calmly and loosen tight collar/clothes.\n"
                "- **DO:** Keep them completely still—do NOT let them walk, climb stairs, or drive themselves.\n"
                "- **DO:** If unconscious and not breathing, start chest compressions (CPR) if trained.\n"
                "- **DO NOT:** Give heavy food, water if drowsy, or ignore pain spreading to arm/jaw/back."
            ),
            "kn": (
                "🚨 **ತುರ್ತು ಎಚ್ಚರಿಕೆ: ತಕ್ಷಣ 112 ಅಥವಾ 108 ಆಂಬ್ಯುಲೆನ್ಸ್‌ಗೆ ಕರೆ ಮಾಡಿ!**\n"
                "- ರೋಗಿಯನ್ನು ಶಾಂತವಾಗಿ ಕುಳಿತುಕೊಳ್ಳುವಂತೆ ಮಾಡಿ, ಬಿಗಿಯಾದ ಬಟ್ಟೆ ಸಡಿಲಗೊಳಿಸಿ.\n"
                "- ನಡೆಯಲು ಅಥವಾ ಶ್ರಮ ಪಡಲು ಬಿಡಬೇಡಿ.\n"
                "- ತಕ್ಷಣ ಹತ್ತಿರದ 24x7 ಆಸ್ಪತ್ರೆಗೆ ಕರೆದೊಯ್ಯಿರಿ."
            ),
            "te": (
                "🚨 **అత్యవసర హెచ్చరిక: వెంటనే 112 లేదా 108 అంబులెన్స్‌కు కాల్ చేయండి!**\n"
                "- రోగిని ప్రశాంతంగా కూర్చోబెట్టి, బిగుతుగా ఉన్న బట్టలు వదులు చేయండి.\n"
                "- నడవనివ్వకండి లేదా శ్రమ పడనివ్వకండి.\n"
                "- వెంటనే సమీపంలోని 24x7 అత్యవసర ఆసుపత్రికి తీసుకెళ్లండి."
            ),
        },
        "Snakebite / Poisoning Emergency": {
            "en": (
                "🚨 **URGENT: Snakebite / Poisoning — Call 112 or 108 Immediately!**\n"
                "- **DO:** Keep the person calm and keep the bitten limb still and below heart level.\n"
                "- **DO:** Remove rings, bangles, or tight shoes near the bite before swelling starts.\n"
                "- **DO NOT:** Cut the wound, suck out venom, apply ice, or tie a tight tourniquet.\n"
                "- **DO:** Rush to the nearest Government District Hospital / 24x7 Hospital for Anti-Snake Venom (ASV)."
            ),
            "kn": (
                "🚨 **ತುರ್ತು: ಹಾವು ಕಡಿತ / ವಿಷ — ತಕ್ಷಣ 112 ಅಥವಾ 108 ಕರೆ ಮಾಡಿ!**\n"
                "- ಕಡಿತಕ್ಕೊಳಗಾದ ಕೈ/ಕಾಲನ್ನು ಅಲ್ಲಾಡಿಸದೆ ಸ್ಥಿರವಾಗಿ ಇರಿಸಿ ಮತ್ತು ಉಂಗುರ/ಬಳೆ ತೆಗೆಯಿರಿ.\n"
                "- ಗಾಯವನ್ನು ಕತ್ತರಿಸಬೇಡಿ, ಬಾಯಿಂದ ವಿಷ ಹೀರಬೇಡಿ, ಬಿಗಿಯಾಗಿ ಕಟ್ಟಬೇಡಿ.\n"
                "- ತಕ್ಷಣ ಸರ್ಕಾರಿ ಜಿಲ್ಲಾ ಆಸ್ಪತ್ರೆಗೆ ಕರೆದೊಯ್ಯಿರಿ."
            ),
            "te": (
                "🚨 **అత్యవసర: పాము కాటు / విషం — వెంటనే 112 లేదా 108 కాల్ చేయండి!**\n"
                "- కాటు వేసిన అవయవాన్ని కదలకుండా ఉంచి, ఉంగరాలు/గాజులు తీసివేయండి.\n"
                "- గాయాన్ని కోయకండి, విషాన్ని నోటితో పీల్చకండి, గట్టిగా కట్టకండి.\n"
                "- వెంటనే ప్రభుత్వ జిల్లా ఆసుపత్రికి తీసుకెళ్లండి."
            ),
        },
        "Trauma / Bleeding Emergency": {
            "en": (
                "🚨 **URGENT: Accident / Bleeding — Call 112 or 108 Immediately!**\n"
                "- **DO:** Apply firm, direct pressure on the bleeding wound using a clean cloth or sterile gauze.\n"
                "- **DO:** Keep the injured person lying flat; do NOT move neck/spine if a road accident occurred.\n"
                "- **DO NOT:** Remove any deeply embedded object from a wound."
            ),
            "kn": (
                "🚨 **ತುರ್ತು: ಅಪಘಾತ / ರಕ್ತಸ್ರಾವ — ತಕ್ಷಣ 112 ಅಥವಾ 108 ಕರೆ ಮಾಡಿ!**\n"
                "- ಶುದ್ಧ ಬಟ್ಟೆಯಿಂದ ರಕ್ತಸ್ರಾವವಾಗುವ ಜಾಗವನ್ನು ಗಟ್ಟಿಯಾಗಿ ಒತ್ತಿ ಹಿಡಿಯಿರಿ.\n"
                "- ಅಪಘಾತವಾಗಿದ್ದರೆ ಕುತ್ತಿಗೆ ಮತ್ತು ಬೆನ್ನನ್ನು ಅಲ್ಲಾಡಿಸಬೇಡಿ."
            ),
            "te": (
                "🚨 **అత్యవసర: ప్రమాదం / రక్తస్రావం — వెంటనే 112 లేదా 108 కాల్ చేయండి!**\n"
                "- శుభ్రమైన గుడ్డతో గాయంపై గట్టిగా నొక్కి పట్టి రక్తస్రావాన్ని ఆపండి.\n"
                "- రోడ్డు ప్రమాదంలో మెడ లేదా వెన్నెముకను కదపకండి."
            ),
        },
    }

    default_guide = {
        "en": (
            "🚨 **URGENT MEDICAL ALERT — Call 112 (Emergency) or 108 (Ambulance) Now!**\n"
            "- **DO:** Stay calm, place the patient in a safe, well-ventilated position (recovery side-lying position if drowsy/vomiting).\n"
            "- **DO:** Loosen tight clothing and monitor breathing continuously.\n"
            "- **DO NOT:** Give food, drinks, or unprescribed pills to an unconscious or severely breathless person.\n"
            "- **DO:** Head immediately to the nearest 24x7 emergency hospital listed below."
        ),
        "kn": (
            "🚨 **ತುರ್ತು ವೈದ್ಯಕೀಯ ಎಚ್ಚರಿಕೆ — ಈಗಲೇ 112 ಅಥವಾ 108 ಕರೆ ಮಾಡಿ!**\n"
            "- ರೋಗಿಯನ್ನು ಸುರಕ್ಷಿತ ಮತ್ತು ಗಾಳಿಯಾಡುವ ಸ್ಥಳದಲ್ಲಿ ಮಲಗಿಸಿ (ವಾಂತಿ ಇದ್ದರೆ ಪಕ್ಕಕ್ಕೆ ತಿರುಗಿಸಿ).\n"
            "- ಪ್ರಜ್ಞೆ ಇಲ್ಲದಿದ್ದರೆ ಅಥವಾ ಉಸಿರಾಟ ಕಷ್ಟವಿದ್ದರೆ ನೀರು/ಆಹಾರ ನೀಡಬೇಡಿ.\n"
            "- ತಕ್ಷಣ ಕೆಳಗಿನ 24x7 ತುರ್ತು ಆಸ್ಪತ್ರೆಗೆ ತೆರಳಿ."
        ),
        "te": (
            "🚨 **అత్యవసర వైద్య హెచ్చరిక — ఇప్పుడే 112 లేదా 108 కాల్ చేయండి!**\n"
            "- రోగిని సురక్షితమైన, గాలి వచ్చే చోట ఉంచండి (వాంతులు/మగతగా ఉంటే పక్కకు తిప్పండి).\n"
            "- స్పృహ లేకుంటే లేదా శ్వాస ఇబ్బంది ఉంటే నీరు/ఆహారం ఇవ్వకండి.\n"
            "- వెంటనే కింద ఉన్న 24x7 అత్యవసర ఆసుపత్రికి వెళ్ళండి."
        ),
    }

    selected = offline_guides.get(category, default_guide)
    return {
        "category": category,
        "severity": "HIGH — CALL 112 / 108 NOW",
        "guidance": selected.get(lang, selected["en"]),
        "source": "Offline Emergency First-Aid Protocol",
    }
