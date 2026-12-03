"""Accurate medical specialization reference for patients and doctors."""

from __future__ import annotations

from typing import Dict

SPECIALIZATIONS: Dict[str, Dict[str, str]] = {
    "General Medicine": {
        "short": "Primary care, fever, infections, diabetes, BP & general illness",
        "details": (
            "General Physicians diagnose and treat common acute and chronic adult illnesses "
            "including viral/bacterial fevers, typhoid, dengue, diabetes, hypertension (high BP), "
            "thyroid disorders, respiratory infections, and preventive health checkups."
        ),
        "conditions": "Fever, Cold & Cough, Diabetes, High BP, Weakness, Typhoid, Infections",
        "qualification_guide": "MBBS, MD (General Medicine)",
        "kn": "ಸಾಮಾನ್ಯ ವೈದ್ಯಕೀಯ (ಜ್ವರ, ಸಕ್ಕರೆ ಕಾಯಿಲೆ, ಬಿಪಿ, ಸೋಂಕುಗಳು)",
        "te": "జనరల్ మెడిసిన్ (జ్వరం, షుగర్, బీపీ, ఇన్ఫెక్షన్లు)",
    },
    "Cardiology": {
        "short": "Heart diseases, chest pain, blood pressure & ECG/Echo care",
        "details": (
            "Cardiologists specialize in diagnosing and treating disorders of the heart and "
            "blood vessels, including coronary artery disease, arrhythmias, heart failure, "
            "hypertension, chest pain evaluation, ECG, Echocardiography, and post-heart-attack care."
        ),
        "conditions": "Chest Pain, Palpitations, High Blood Pressure, Heart Blockage, Breathlessness",
        "qualification_guide": "MBBS, MD (Medicine), DM (Cardiology)",
        "kn": "ಹೃದ್ರೋಗ ತಜ್ಞರು (ಎದೆನೋವು, ಹೃದಯ ಸಮಸ್ಯೆ, ರಕ್ತದೊತ್ತಡ)",
        "te": "కార్డియాలజీ (గుండె జబ్బులు, ఛాతీ నొప్పి, రక్తపోటు)",
    },
    "Pediatrics": {
        "short": "Newborn, infant, child & adolescent health and vaccinations",
        "details": (
            "Pediatricians care for the physical, behavioral, and developmental health of babies, "
            "children, and teenagers—covering immunization schedules, childhood fevers, nutrition, "
            "growth monitoring, asthma, and newborn care."
        ),
        "conditions": "Child Fever, Cough, Vaccinations, Growth Check, Diarrhea, Ear Infections",
        "qualification_guide": "MBBS, MD (Pediatrics) / DCH",
        "kn": "ಮಕ್ಕಳ ತಜ್ಞರು (ಮಕ್ಕಳ ಆರೋಗ್ಯ, ಲಸಿಕೆಗಳು, ಜ್ವರ)",
        "te": "పీడియాట్రిక్స్ (పిల్లల వైద్యం, టీకాలు, జ్వరం)",
    },
    "Gynecology & Obstetrics": {
        "short": "Women's health, pregnancy care, delivery & menstrual disorders",
        "details": (
            "Obstetricians and Gynecologists (OB-GYN) manage pregnancy, antenatal checkups, safe "
            "deliveries, PCOS/PCOD, menstrual irregularities, anemia in women, fertility, and "
            "reproductive health."
        ),
        "conditions": "Pregnancy Care, Antenatal Checkup, PCOS, Irregular Periods, Maternal Health",
        "qualification_guide": "MBBS, MS / MD (OBG)",
        "kn": "ಸ್ತ್ರೀರೋಗ ಮತ್ತು ಪ್ರಸೂತಿ ತಜ್ಞರು (ಗರ್ಭಧಾರಣೆ, ಮಹಿಳೆಯರ ಆರೋಗ್ಯ)",
        "te": "గైనకాలజీ (గర్భధారణ సంరక్షణ, మహిళల ఆరోగ్యం)",
    },
    "Orthopedics": {
        "short": "Bones, joints, fractures, back pain & arthritis treatment",
        "details": (
            "Orthopedic Surgeons diagnose and treat injuries and conditions of the musculoskeletal "
            "system—bones, joints, ligaments, tendons, and spine—including fractures, knee pain, "
            "arthritis, slip disc, and sports injuries."
        ),
        "conditions": "Fractures, Joint & Knee Pain, Back Pain, Arthritis, Sprains, Spine Care",
        "qualification_guide": "MBBS, MS (Orthopedics) / DNB",
        "kn": "ಮೂಳೆ ಮತ್ತು ಕೀಲು ತಜ್ಞರು (ಮೂಳೆ ಮುರಿತ, ಮೊಣಕಾಲು ನೋವು, ಬೆನ್ನು ನೋವು)",
        "te": "ఆర్థోపెడిక్స్ (ఎముకలు, కీళ్ల నొప్పులు, ఫ్రాక్చర్లు)",
    },
    "Dermatology": {
        "short": "Skin, hair, nail conditions, allergies & rashes",
        "details": (
            "Dermatologists treat skin allergies, fungal infections, eczema, acne, psoriasis, "
            "rashes, vitiligo, hair fall, and nail disorders."
        ),
        "conditions": "Skin Rashes, Fungal Infection, Acne, Eczema, Hair Fall, Allergies",
        "qualification_guide": "MBBS, MD (Dermatology / DVL)",
        "kn": "ಚರ್ಮರೋಗ ತಜ್ಞರು (ಚರ್ಮದ ಅಲರ್ಜಿ, ದದ್ದುಗಳು, ಕೂದಲು ಉದುರುವಿಕೆ)",
        "te": "డెర్మటాలజీ (చర్మ వ్యాధులు, దద్దుర్లు, జుట్టు రాలడం)",
    },
    "ENT (Ear, Nose & Throat)": {
        "short": "Ear infections, hearing, sinusitis, tonsils & throat issues",
        "details": (
            "ENT Specialists (Otorhinolaryngologists) treat ear pain, hearing loss, sinusitis, "
            "blocked nose, allergies, tonsillitis, throat infections, and vertigo."
        ),
        "conditions": "Ear Pain, Sinusitis, Tonsillitis, Sore Throat, Hearing Loss, Vertigo",
        "qualification_guide": "MBBS, MS (ENT)",
        "kn": "ಕಿವಿ, ಮೂಗು ಮತ್ತು ಗಂಟಲು ತಜ್ಞರು",
        "te": "ఈఎన్టీ (చెవి, ముక్కు మరియు గొంతు వైద్యులు)",
    },
    "Ophthalmology": {
        "short": "Eye checkups, cataract, vision correction & eye infections",
        "details": (
            "Ophthalmologists provide comprehensive eye exams, cataract surgery, glaucoma care, "
            "diabetic retinopathy screening, conjunctivitis treatment, and vision prescriptions."
        ),
        "conditions": "Blurred Vision, Cataract, Eye Redness, Eye Injury, Diabetic Eye Check",
        "qualification_guide": "MBBS, MS (Ophthalmology)",
        "kn": "ನೇತ್ರ ತಜ್ಞರು (ಕಣ್ಣಿನ ತಪಾಸಣೆ, ಕಣ್ಣಿನ ಪೊರೆ)",
        "te": "ఆఫ్తాల్మాలజీ (కంటి పరీక్షలు, కంటిశుక్లం)",
    },
    "Neurology": {
        "short": "Brain, nerves, stroke, migraine, epilepsy & paralysis care",
        "details": (
            "Neurologists manage disorders of the brain, spinal cord, and nerves, including "
            "migraines, seizures/epilepsy, stroke recovery, neuropathy, and Parkinson's disease."
        ),
        "conditions": "Severe Headache/Migraine, Seizures, Stroke, Nerve Weakness, Tremors",
        "qualification_guide": "MBBS, MD, DM (Neurology)",
        "kn": "ನರರೋಗ ತಜ್ಞರು (ತಲೆನೋವು, ಪಾರ್ಶ್ವವಾಯು, ಮೂರ್ಛೆ ರೋಗ)",
        "te": "న్యూరాలజీ (మెదడు, నరాల వ్యాధులు, పక్షవాతం, మైగ్రేన్)",
    },
    "Pulmonology": {
        "short": "Lungs, asthma, TB, COPD, chronic cough & breathing issues",
        "details": (
            "Pulmonologists specialize in respiratory and lung health, treating asthma, bronchitis, "
            "COPD, tuberculosis (TB), pneumonia, and sleep-related breathing problems."
        ),
        "conditions": "Asthma, Chronic Cough, Breathlessness, Pneumonia, TB Care, COPD",
        "qualification_guide": "MBBS, MD (Pulmonary Medicine)",
        "kn": "ಶ್ವಾಸಕೋಶ ತಜ್ಞರು (ಅಸ್ತಮಾ, ಉಸಿರಾಟದ ತೊಂದರೆ, ದೀರ್ಘಕಾಲದ ಕೆಮ್ಮು)",
        "te": "పల్మనాలజీ (ఆస్తమా, శ్వాసకోశ సమస్యలు, దగ్గు)",
    },
    "Gastroenterology": {
        "short": "Stomach, liver, acidity, ulcers, jaundice & digestion care",
        "details": (
            "Gastroenterologists diagnose and treat digestive tract and liver conditions "
            "including gastritis, acid reflux, jaundice, fatty liver, abdominal pain, and ulcers."
        ),
        "conditions": "Acidity, Stomach Pain, Jaundice, Liver Issues, Ulcers, Indigestion",
        "qualification_guide": "MBBS, MD, DM (Gastroenterology)",
        "kn": "ಜೀರ್ಣಾಂಗ ಮತ್ತು ಯಕೃತ್ತು ತಜ್ಞರು (ಹೊಟ್ಟೆ ನೋವು, ಅಸಿಡಿಟಿ, ಕಾಮಾಲೆ)",
        "te": "గ్యాస్ట్రోఎంటరాలజీ (కడుపు నొప్పి, ఎసిడిటీ, కామెర్లు)",
    },
    "Emergency Medicine": {
        "short": "24x7 trauma, acute chest pain, poisoning, snakebite & critical care",
        "details": (
            "Emergency Medicine specialists stabilize life-threatening emergencies including "
            "road accidents, heart attacks, strokes, acute breathlessness, poisoning, and snakebites."
        ),
        "conditions": "Trauma, Accidents, Snakebite, Acute Pain, Poisoning, Shock",
        "qualification_guide": "MBBS, MD / MEM (Emergency Medicine)",
        "kn": "ತುರ್ತು ಚಿಕಿತ್ಸಾ ವಿಭಾಗ (24x7 ಅಪಘಾತ, ಹಾವು ಕಡಿತ, ತುರ್ತು ಆರೈಕೆ)",
        "te": "అత్యవసర వైద్య విభాగం (24x7 ప్రమాదాలు, విషప్రయోగం, అత్యవసర చికిత్స)",
    },
}


def get_specialization_info(spec: str) -> Dict[str, str]:
    """Return structured specialization explanation with graceful fallback."""
    if spec in SPECIALIZATIONS:
        return SPECIALIZATIONS[spec]
    return {
        "short": f"Specialist consultation in {spec}",
        "details": f"Qualified medical specialist providing diagnosis, treatment, and follow-up care in {spec}.",
        "conditions": "Specialist evaluation and ongoing care",
        "qualification_guide": "MBBS + Postgraduate Medical Specialization",
        "kn": f"{spec} ತಜ್ಞರು",
        "te": f"{spec} నిపుణులు",
    }
