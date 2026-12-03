"""Idempotent database seeder for HospitEase.

Seeds verified Indian hospitals across key districts (including Ballari, Bengaluru,
Hyderabad, Visakhapatnam, Chennai, Mumbai, New Delhi), realistic specialist doctors,
demo patient and doctor accounts, today's live OPD queue, and a sample prescription
with smart medicine schedules.
"""

from __future__ import annotations

from datetime import date
from typing import Dict, List

from auth import hash_password
from database import (
    book_appointment,
    create_doctor,
    create_patient,
    get_all_hospitals,
    get_connection,
    get_doctor_by_email,
    get_patient_by_email,
    save_prescription,
    update_queue_status,
    upsert_hospital,
)


SEED_HOSPITALS: List[Dict] = [
    {
        "name": "Vijayanagara Institute of Medical Sciences (VIMS)",
        "hospital_type": "Government Medical College & Hospital",
        "state": "Karnataka",
        "district": "Ballari",
        "city": "Ballari",
        "address": "Cantonment Area, Ballari, Karnataka 583104",
        "phone": "+91-8392-235202",
        "emergency_phone": "108",
        "lat": 15.1512,
        "lon": 76.9059,
        "facilities": "24x7 Trauma & Emergency, ICU, NICU, Blood Bank, CT/MRI, Jan Aushadhi Pharmacy, AB-PMJAY Desk",
        "specialties": "General Medicine, Cardiology, Pediatrics, Orthopedics, Gynecology & Obstetrics, Emergency Medicine",
        "ab_pmjay_empanelled": 1,
        "emergency_24x7": 1,
        "total_beds": 650,
        "general_beds_avail": 74,
        "icu_beds_avail": 9,
        "oxygen_beds_avail": 32,
        "source": "verified_directory",
    },
    {
        "name": "Ballari District Government Hospital",
        "hospital_type": "Government District Hospital",
        "state": "Karnataka",
        "district": "Ballari",
        "city": "Ballari",
        "address": "Station Road, Gandhi Nagar, Ballari, Karnataka 583103",
        "phone": "+91-8392-272450",
        "emergency_phone": "108",
        "lat": 15.1394,
        "lon": 76.9214,
        "facilities": "24x7 Emergency, General OPD, Maternal & Child Care, TB Unit, Pharmacy, Lab",
        "specialties": "General Medicine, Pediatrics, Gynecology & Obstetrics, ENT (Ear, Nose & Throat), Ophthalmology",
        "ab_pmjay_empanelled": 1,
        "emergency_24x7": 1,
        "total_beds": 300,
        "general_beds_avail": 45,
        "icu_beds_avail": 6,
        "oxygen_beds_avail": 18,
        "source": "verified_directory",
    },
    {
        "name": "Sanjeevini Multi-Specialty Hospital & Clinic",
        "hospital_type": "Multi-Specialty Hospital",
        "state": "Karnataka",
        "district": "Ballari",
        "city": "Ballari",
        "address": "Infantry Road, Near RYMEC Campus, Ballari, Karnataka 583104",
        "phone": "+91-8392-244800",
        "emergency_phone": "112",
        "lat": 15.1460,
        "lon": 76.9355,
        "facilities": "24x7 Emergency, Cath Lab, ICU, Digital X-Ray, Ultrasound, Pharmacy",
        "specialties": "Cardiology, Orthopedics, General Medicine, Neurology, Dermatology",
        "ab_pmjay_empanelled": 1,
        "emergency_24x7": 1,
        "total_beds": 140,
        "general_beds_avail": 22,
        "icu_beds_avail": 4,
        "oxygen_beds_avail": 11,
        "source": "verified_directory",
    },
    {
        "name": "Victoria Hospital (BMCRI)",
        "hospital_type": "Government Teaching Hospital",
        "state": "Karnataka",
        "district": "Bengaluru Urban",
        "city": "Bengaluru",
        "address": "Fort Road, K.R. Market, Bengaluru, Karnataka 560002",
        "phone": "+91-80-26701150",
        "emergency_phone": "108",
        "lat": 12.9636,
        "lon": 77.5742,
        "facilities": "24x7 Trauma Center, ICU, Burns Ward, Dialysis, Blood Bank, AB-PMJAY Counter",
        "specialties": "General Medicine, Cardiology, Neurology, Orthopedics, Emergency Medicine",
        "ab_pmjay_empanelled": 1,
        "emergency_24x7": 1,
        "total_beds": 1000,
        "general_beds_avail": 92,
        "icu_beds_avail": 11,
        "oxygen_beds_avail": 40,
        "source": "verified_directory",
    },
    {
        "name": "Manipal Hospital Old Airport Road",
        "hospital_type": "Multi-Specialty Hospital",
        "state": "Karnataka",
        "district": "Bengaluru Urban",
        "city": "Bengaluru",
        "address": "98, HAL Old Airport Road, Bengaluru, Karnataka 560017",
        "phone": "+91-80-25024444",
        "emergency_phone": "112",
        "lat": 12.9585,
        "lon": 77.6488,
        "facilities": "24x7 Emergency, Cardiac Care, NICU, Oncology, Robotic Surgery, Lab",
        "specialties": "Cardiology, Pulmonology, Gastroenterology, Pediatrics, Orthopedics",
        "ab_pmjay_empanelled": 1,
        "emergency_24x7": 1,
        "total_beds": 600,
        "general_beds_avail": 55,
        "icu_beds_avail": 8,
        "oxygen_beds_avail": 25,
        "source": "verified_directory",
    },
    {
        "name": "Osmania General Hospital",
        "hospital_type": "Government Teaching Hospital",
        "state": "Telangana",
        "district": "Hyderabad",
        "city": "Hyderabad",
        "address": "Afzal Gunj, Hyderabad, Telangana 500012",
        "phone": "+91-40-24600146",
        "emergency_phone": "108",
        "lat": 17.3753,
        "lon": 78.4744,
        "facilities": "24x7 Emergency, ICU, Aarogyasri & AB-PMJAY Desk, Blood Bank, Diagnostics",
        "specialties": "General Medicine, Orthopedics, Neurology, Pulmonology, Emergency Medicine",
        "ab_pmjay_empanelled": 1,
        "emergency_24x7": 1,
        "total_beds": 1100,
        "general_beds_avail": 88,
        "icu_beds_avail": 10,
        "oxygen_beds_avail": 36,
        "source": "verified_directory",
    },
    {
        "name": "Apollo Jubilee Hills Clinic & Hospital",
        "hospital_type": "Multi-Specialty Hospital",
        "state": "Telangana",
        "district": "Hyderabad",
        "city": "Hyderabad",
        "address": "Film Nagar, Jubilee Hills, Hyderabad, Telangana 500033",
        "phone": "+91-40-23607777",
        "emergency_phone": "1066",
        "lat": 17.4156,
        "lon": 78.4126,
        "facilities": "24x7 Emergency, Heart Institute, Diagnostics, Telemedicine, Pharmacy",
        "specialties": "Cardiology, Gastroenterology, Pediatrics, Gynecology & Obstetrics",
        "ab_pmjay_empanelled": 1,
        "emergency_24x7": 1,
        "total_beds": 550,
        "general_beds_avail": 44,
        "icu_beds_avail": 7,
        "oxygen_beds_avail": 20,
        "source": "verified_directory",
    },
    {
        "name": "King George Hospital (KGH)",
        "hospital_type": "Government Teaching Hospital",
        "state": "Andhra Pradesh",
        "district": "Visakhapatnam",
        "city": "Visakhapatnam",
        "address": "Maharanipeta, Visakhapatnam, Andhra Pradesh 530002",
        "phone": "+91-891-2564891",
        "emergency_phone": "108",
        "lat": 17.7069,
        "lon": 83.3045,
        "facilities": "24x7 Casualty, ICU, Maternal Ward, Blood Bank, Jan Aushadhi",
        "specialties": "General Medicine, Pediatrics, Cardiology, Gynecology & Obstetrics",
        "ab_pmjay_empanelled": 1,
        "emergency_24x7": 1,
        "total_beds": 1000,
        "general_beds_avail": 80,
        "icu_beds_avail": 12,
        "oxygen_beds_avail": 35,
        "source": "verified_directory",
    },
    {
        "name": "Rajiv Gandhi Government General Hospital",
        "hospital_type": "Government Teaching Hospital",
        "state": "Tamil Nadu",
        "district": "Chennai",
        "city": "Chennai",
        "address": "Poonamallee High Road, Park Town, Chennai, Tamil Nadu 600003",
        "phone": "+91-44-25305000",
        "emergency_phone": "108",
        "lat": 13.0815,
        "lon": 80.2772,
        "facilities": "24x7 Trauma, ICU, CMCHIS & AB-PMJAY Counter, MRI/CT, Blood Bank",
        "specialties": "General Medicine, Cardiology, Neurology, Orthopedics",
        "ab_pmjay_empanelled": 1,
        "emergency_24x7": 1,
        "total_beds": 1500,
        "general_beds_avail": 110,
        "icu_beds_avail": 14,
        "oxygen_beds_avail": 48,
        "source": "verified_directory",
    },
    {
        "name": "KEM Hospital & Seth GS Medical College",
        "hospital_type": "Government Teaching Hospital",
        "state": "Maharashtra",
        "district": "Mumbai City",
        "city": "Mumbai",
        "address": "Acharya Donde Marg, Parel, Mumbai, Maharashtra 400012",
        "phone": "+91-22-24107000",
        "emergency_phone": "108",
        "lat": 19.0024,
        "lon": 72.8414,
        "facilities": "24x7 Emergency, ICU, Blood Bank, Diagnostics, Pharmacy",
        "specialties": "General Medicine, Cardiology, Pediatrics, Orthopedics",
        "ab_pmjay_empanelled": 1,
        "emergency_24x7": 1,
        "total_beds": 1800,
        "general_beds_avail": 120,
        "icu_beds_avail": 15,
        "oxygen_beds_avail": 50,
        "source": "verified_directory",
    },
    {
        "name": "AIIMS New Delhi",
        "hospital_type": "Central Government Institute",
        "state": "Delhi (NCT)",
        "district": "New Delhi",
        "city": "New Delhi",
        "address": "Sri Aurobindo Marg, Ansari Nagar, New Delhi 110029",
        "phone": "+91-11-26588500",
        "emergency_phone": "112",
        "lat": 28.5672,
        "lon": 77.2100,
        "facilities": "24x7 Trauma & Emergency, Super-Specialty OPD, ICU, ABHA Digital Desk",
        "specialties": "General Medicine, Cardiology, Neurology, Pediatrics, Pulmonology, Emergency Medicine",
        "ab_pmjay_empanelled": 1,
        "emergency_24x7": 1,
        "total_beds": 2400,
        "general_beds_avail": 95,
        "icu_beds_avail": 12,
        "oxygen_beds_avail": 45,
        "source": "verified_directory",
    },
]


def ensure_seed_data() -> None:
    """Populate initial verified hospitals, doctors, demo users, and sample OPD data once."""
    try:
        with get_connection() as conn:
            count_h = conn.execute("SELECT COUNT(*) FROM hospitals").fetchone()[0]
            count_p = conn.execute("SELECT COUNT(*) FROM patients").fetchone()[0]
            if count_h > 0 and count_p > 0:
                return
    except Exception:
        return

    hospital_ids: Dict[str, int] = {}
    for h in SEED_HOSPITALS:
        ok, hid = upsert_hospital(h)
        if ok and isinstance(hid, int):
            hospital_ids[h["name"]] = hid

    vims_id = hospital_ids.get("Vijayanagara Institute of Medical Sciences (VIMS)")
    if not vims_id:
        all_h = get_all_hospitals()
        if not all_h:
            return
        vims_id = all_h[0]["id"]

    ballari_hosp_id = hospital_ids.get("Ballari District Government Hospital", vims_id)
    sanjeevini_id = hospital_ids.get("Sanjeevini Multi-Specialty Hospital & Clinic", vims_id)

    doc_pwd = hash_password("Doctor@123")
    seed_doctors = [
        {
            "name": "Dr. Meera Kulkarni",
            "email": "doctor@hospitease.in",
            "phone": "+91-9845098765",
            "password_hash": doc_pwd,
            "hospital_id": vims_id,
            "specialization": "General Medicine",
            "qualification": "MBBS, MD (General Medicine)",
            "reg_number": "KMC-2016-45812",
            "experience_years": 12,
            "languages": "Kannada, Telugu, English, Hindi",
            "consultation_fee": 100,
            "avg_duration_mins": 15,
            "available_days": "Mon,Tue,Wed,Thu,Fri,Sat",
            "start_time": "09:00",
            "end_time": "17:00",
            "max_tokens_per_day": 30,
            "is_available": 1,
            "bio": "Senior General Physician at VIMS Ballari specializing in rural primary care, diabetes, hypertension, and seasonal fevers.",
        },
        {
            "name": "Dr. Karthik Reddy",
            "email": "karthik.cardio@hospitease.in",
            "phone": "+91-9886011223",
            "password_hash": doc_pwd,
            "hospital_id": sanjeevini_id,
            "specialization": "Cardiology",
            "qualification": "MBBS, MD, DM (Cardiology)",
            "reg_number": "KMC-2014-33219",
            "experience_years": 14,
            "languages": "Telugu, Kannada, English",
            "consultation_fee": 500,
            "avg_duration_mins": 20,
            "available_days": "Mon,Tue,Wed,Thu,Fri,Sat",
            "start_time": "10:00",
            "end_time": "18:00",
            "max_tokens_per_day": 20,
            "is_available": 1,
            "bio": "Interventional Cardiologist experienced in ECG/Echo evaluation, chest pain triage, and hypertension management.",
        },
        {
            "name": "Dr. Ananya Gowda",
            "email": "ananya.pediatrics@hospitease.in",
            "phone": "+91-9448099887",
            "password_hash": doc_pwd,
            "hospital_id": ballari_hosp_id,
            "specialization": "Pediatrics",
            "qualification": "MBBS, MD (Pediatrics)",
            "reg_number": "KMC-2018-55102",
            "experience_years": 9,
            "languages": "Kannada, English, Telugu",
            "consultation_fee": 50,
            "avg_duration_mins": 15,
            "available_days": "Mon,Tue,Wed,Thu,Fri,Sat",
            "start_time": "09:00",
            "end_time": "16:00",
            "max_tokens_per_day": 30,
            "is_available": 1,
            "bio": "Pediatrician focused on child immunization, newborn care, nutrition, and childhood respiratory care.",
        },
        {
            "name": "Dr. Suresh Deshmukh",
            "email": "suresh.ortho@hospitease.in",
            "phone": "+91-9900112233",
            "password_hash": doc_pwd,
            "hospital_id": vims_id,
            "specialization": "Orthopedics",
            "qualification": "MBBS, MS (Orthopedics)",
            "reg_number": "KMC-2015-40129",
            "experience_years": 11,
            "languages": "Kannada, English, Hindi",
            "consultation_fee": 100,
            "avg_duration_mins": 15,
            "available_days": "Mon,Tue,Wed,Thu,Fri,Sat",
            "start_time": "09:30",
            "end_time": "16:30",
            "max_tokens_per_day": 25,
            "is_available": 1,
            "bio": "Orthopedic specialist treating fractures, joint pain, arthritis, and rural trauma recovery.",
        },
    ]

    for doc in seed_doctors:
        create_doctor(doc)

    # Seed demo patient + secondary patient for live queue realism
    pat_pwd = hash_password("Patient@123")
    create_patient(
        {
            "name": "Ramesh Kumar",
            "email": "patient@hospitease.in",
            "phone": "+91-9845011223",
            "password_hash": pat_pwd,
            "age": 42,
            "gender": "Male",
            "blood_group": "B+",
            "allergies": "Penicillin (mild rash)",
            "medical_history": "Mild hypertension (managed on diet & medication)",
            "state": "Karnataka",
            "district": "Ballari",
            "abha_id": "91-4821-7390-1124",
            "abha_address": "ramesh4821@abdm",
            "abha_verified": 1,
            "preferred_lang": "en",
        }
    )
    create_patient(
        {
            "name": "Lakshmi Devi",
            "email": "lakshmi@hospitease.in",
            "phone": "+91-9449012345",
            "password_hash": pat_pwd,
            "age": 56,
            "gender": "Female",
            "blood_group": "O+",
            "allergies": "None reported",
            "medical_history": "Type 2 Diabetes",
            "state": "Karnataka",
            "district": "Ballari",
            "abha_id": "91-7712-3045-8812",
            "abha_address": "lakshmi7712@abdm",
            "abha_verified": 1,
            "preferred_lang": "kn",
        }
    )

    _, demo_doc = get_doctor_by_email("doctor@hospitease.in")
    _, demo_pat1 = get_patient_by_email("patient@hospitease.in")
    _, demo_pat2 = get_patient_by_email("lakshmi@hospitease.in")

    if demo_doc and demo_pat1 and demo_pat2:
        today_str = date.today().isoformat()
        # TKN-001 completed with a rich sample prescription
        ok1, appt1 = book_appointment(
            {
                "patient_id": demo_pat2["id"],
                "doctor_id": demo_doc["id"],
                "hospital_id": demo_doc["hospital_id"],
                "appt_date": today_str,
                "time_slot": "09:00 AM",
                "reason": "Routine blood sugar & blood pressure follow-up",
                "share_records": True,
                "abha_shared": True,
            }
        )
        if ok1 and isinstance(appt1, dict):
            update_queue_status(appt1["id"], demo_doc["id"], "Completed")

        # TKN-002 currently in consultation
        ok2, appt2 = book_appointment(
            {
                "patient_id": demo_pat1["id"],
                "doctor_id": demo_doc["id"],
                "hospital_id": demo_doc["hospital_id"],
                "appt_date": today_str,
                "time_slot": "09:30 AM",
                "reason": "Seasonal fever, mild cough, and body ache since 2 days",
                "share_records": True,
                "abha_shared": True,
            }
        )
        if ok2 and isinstance(appt2, dict):
            save_prescription(
                {
                    "appointment_id": appt2["id"],
                    "doctor_id": demo_doc["id"],
                    "diagnosis": "Acute Viral Upper Respiratory Infection (Viral Fever)",
                    "vitals": {"BP": "124/80 mmHg", "Temp": "100.4 F", "SpO2": "98%", "Pulse": "84 bpm"},
                    "medicines": [
                        {
                            "name": "Paracetamol 500mg (Dolo)",
                            "dosage": "1 Tablet",
                            "timings": "Morning, Afternoon, Night",
                            "meal": "After Food",
                            "duration_days": 3,
                            "purpose": "Reduces fever and relieves body pain or headache",
                            "instructions": "Take every 8 hours only if fever/pain persists; drink plenty of warm water.",
                        },
                        {
                            "name": "Cetirizine 10mg",
                            "dosage": "1 Tablet",
                            "timings": "Night",
                            "meal": "After Food",
                            "duration_days": 5,
                            "purpose": "Relieves sneezing, runny nose, and throat irritation",
                            "instructions": "Take at bedtime as it may cause mild drowsiness.",
                        },
                        {
                            "name": "Vitamin C + Zinc Chewable",
                            "dosage": "1 Tablet",
                            "timings": "Morning",
                            "meal": "After Food",
                            "duration_days": 7,
                            "purpose": "Supports immunity and faster recovery",
                            "instructions": "Chew after breakfast.",
                        },
                    ],
                    "instructions": "Rest well, drink 2.5-3 liters of fluids daily, avoid cold beverages. Return immediately if fever exceeds 102 F or breathing feels difficult.",
                    "simple_explanation": (
                        "You have a common viral fever and mild throat cold. "
                        "1) Take Paracetamol 500mg after food (Morning, Afternoon, Night) for 3 days to bring down fever and body ache. "
                        "2) Take Cetirizine 10mg at night after food for 5 days to stop sneezing and runny nose. "
                        "3) Chew 1 Vitamin C + Zinc tablet every morning after breakfast for 7 days to help your body recover. "
                        "Drink warm fluids and rest. Come back for a follow-up in 5 days if symptoms do not improve."
                    ),
                    "follow_up_date": date.fromordinal(date.today().toordinal() + 5).isoformat(),
                }
            )
            # Also book a fresh active waiting slot for demo patient so they see live queue & upcoming booking!
            book_appointment(
                {
                    "patient_id": demo_pat1["id"],
                    "doctor_id": demo_doc["id"],
                    "hospital_id": demo_doc["hospital_id"],
                    "appt_date": today_str,
                    "time_slot": "11:00 AM",
                    "reason": "Follow-up temperature & hydration check",
                    "share_records": True,
                    "abha_shared": True,
                }
            )
