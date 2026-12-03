"""Curated sample/demo hospitals, departments, doctors, and role demo accounts (kept isolated from production patient records)."""

from __future__ import annotations

import json
import logging
from datetime import date, datetime, timedelta
from typing import Any, Dict, List

import bcrypt

logger = logging.getLogger("hospitease.seed")

SEED_HOSPITALS: List[Dict[str, Any]] = [
    {
        "name": "Vijayanagara Institute of Medical Sciences (VIMS)",
        "hospital_type": "Government Medical College Hospital",
        "state": "Karnataka",
        "district": "Ballari",
        "city": "Ballari",
        "address": "Cantonment Area, Contonment Rd, Ballari, Karnataka 583104",
        "phone": "08392-235202",
        "emergency_phone": "108 / 08392-235204",
        "facilities": ["24x7 Trauma & Emergency", "ICU & NICU", "Blood Bank", "PM-JAY Ayushman Bharat", "CT/MRI Scan", "Dialysis", "Generic Pharmacy"],
        "specialities": ["General Medicine", "Cardiology", "Gynecology & Obstetrics", "Pediatrics", "Orthopedics"],
        "pmjay_empanelled": 1,
        "emergency_24x7": 1,
        "lat": 15.1489,
        "lon": 76.9125,
        "general_beds_total": 450,
        "general_beds_avail": 112,
        "icu_beds_total": 40,
        "icu_beds_avail": 9,
        "oxygen_beds_avail": 64,
        "rating": 4.4,
    },
    {
        "name": "District Government Hospital Ballari",
        "hospital_type": "Government",
        "state": "Karnataka",
        "district": "Ballari",
        "city": "Ballari",
        "address": "Station Road, Gandhi Nagar, Ballari, Karnataka 583101",
        "phone": "08392-272310",
        "emergency_phone": "108",
        "facilities": ["24x7 Emergency", "Maternity & Pediatrics", "Ayushman Bharat Arogya Karnataka", "X-Ray & Lab", "Ambulance"],
        "specialities": ["Pediatrics", "General Medicine", "Gynecology & Obstetrics"],
        "pmjay_empanelled": 1,
        "emergency_24x7": 1,
        "lat": 15.1376,
        "lon": 76.9244,
        "general_beds_total": 180,
        "general_beds_avail": 48,
        "icu_beds_total": 16,
        "icu_beds_avail": 5,
        "oxygen_beds_avail": 28,
        "rating": 4.2,
    },
    {
        "name": "St. Mary's Multi-Specialty Hospital",
        "hospital_type": "Multi-Specialty",
        "state": "Karnataka",
        "district": "Ballari",
        "city": "Ballari",
        "address": "Infantry Road, Near SP Circle, Ballari, Karnataka 583104",
        "phone": "08392-244550",
        "emergency_phone": "08392-244555",
        "facilities": ["Cardiology Cath Lab", "Orthopedics", "24x7 Casualty", "ICU", "Pharmacy", "PM-JAY Empanelled"],
        "specialities": ["Orthopedics", "Cardiology", "General Medicine"],
        "pmjay_empanelled": 1,
        "emergency_24x7": 1,
        "lat": 15.1445,
        "lon": 76.9068,
        "general_beds_total": 90,
        "general_beds_avail": 26,
        "icu_beds_total": 14,
        "icu_beds_avail": 4,
        "oxygen_beds_avail": 18,
        "rating": 4.5,
    },
    {
        "name": "Victoria Hospital (BMCRI)",
        "hospital_type": "Government",
        "state": "Karnataka",
        "district": "Bengaluru Urban",
        "city": "Bengaluru",
        "address": "Fort Road, Near City Market, Bengaluru, Karnataka 560002",
        "phone": "080-26701150",
        "emergency_phone": "108 / 080-26701151",
        "facilities": ["24x7 Trauma Center", "Burns & Critical Care", "PM-JAY Cashless", "MRI/CT", "Blood Bank"],
        "specialities": ["Pulmonology", "General Medicine", "Orthopedics"],
        "pmjay_empanelled": 1,
        "emergency_24x7": 1,
        "lat": 12.9634,
        "lon": 77.5738,
        "general_beds_total": 600,
        "general_beds_avail": 140,
        "icu_beds_total": 60,
        "icu_beds_avail": 12,
        "oxygen_beds_avail": 80,
        "rating": 4.4,
    },
    {
        "name": "Sri Jayadeva Institute of Cardiovascular Sciences",
        "hospital_type": "Government Super-Specialty",
        "state": "Karnataka",
        "district": "Bengaluru Urban",
        "city": "Bengaluru",
        "address": "Bannerghatta Main Rd, Jayanagar 9th Block, Bengaluru 560069",
        "phone": "080-22977400",
        "emergency_phone": "080-22977444",
        "facilities": ["24x7 Cardiac Emergency", "Cath Lab", "Cardiothoracic ICU", "PM-JAY / Yeshasvini", "ECG/Echo"],
        "specialities": ["Cardiology"],
        "pmjay_empanelled": 1,
        "emergency_24x7": 1,
        "lat": 12.9183,
        "lon": 77.5999,
        "general_beds_total": 500,
        "general_beds_avail": 95,
        "icu_beds_total": 85,
        "icu_beds_avail": 14,
        "oxygen_beds_avail": 70,
        "rating": 4.8,
    },
    {
        "name": "Manipal Hospital Old Airport Road",
        "hospital_type": "Multi-Specialty",
        "state": "Karnataka",
        "district": "Bengaluru Urban",
        "city": "Bengaluru",
        "address": "98, HAL Old Airport Rd, Bengaluru, Karnataka 560017",
        "phone": "080-25024444",
        "emergency_phone": "080-25023333",
        "facilities": ["24x7 Emergency & Ambulance", "Neurology", "Cardiology", "Oncology", "Robotic Surgery"],
        "specialities": ["Cardiology", "Neurology", "General Medicine"],
        "pmjay_empanelled": 0,
        "emergency_24x7": 1,
        "lat": 12.9585,
        "lon": 77.6489,
        "general_beds_total": 350,
        "general_beds_avail": 78,
        "icu_beds_total": 55,
        "icu_beds_avail": 11,
        "oxygen_beds_avail": 45,
        "rating": 4.7,
    },
    {
        "name": "K.R. Hospital (Mysuru Medical College)",
        "hospital_type": "Government",
        "state": "Karnataka",
        "district": "Mysuru",
        "city": "Mysuru",
        "address": "Irwin Road, Lashkar Mohalla, Mysuru, Karnataka 570001",
        "phone": "0821-2440511",
        "emergency_phone": "108",
        "facilities": ["24x7 Trauma", "Pediatrics", "PM-JAY Empanelled", "Lab & X-Ray", "Blood Bank"],
        "specialities": ["General Medicine", "Pediatrics"],
        "pmjay_empanelled": 1,
        "emergency_24x7": 1,
        "lat": 12.3136,
        "lon": 76.6512,
        "general_beds_total": 400,
        "general_beds_avail": 104,
        "icu_beds_total": 32,
        "icu_beds_avail": 8,
        "oxygen_beds_avail": 50,
        "rating": 4.3,
    },
    {
        "name": "Wenlock District Hospital",
        "hospital_type": "Government",
        "state": "Karnataka",
        "district": "Dakshina Kannada",
        "city": "Mangaluru",
        "address": "Hampankatta, Mangaluru, Karnataka 575001",
        "phone": "0824-2425051",
        "emergency_phone": "108",
        "facilities": ["24x7 Emergency", "Dialysis", "PM-JAY", "Orthopedics", "Pharmacy"],
        "specialities": ["General Medicine", "Orthopedics"],
        "pmjay_empanelled": 1,
        "emergency_24x7": 1,
        "lat": 12.8664,
        "lon": 74.8432,
        "general_beds_total": 300,
        "general_beds_avail": 76,
        "icu_beds_total": 24,
        "icu_beds_avail": 6,
        "oxygen_beds_avail": 35,
        "rating": 4.3,
    },
    {
        "name": "Nizam's Institute of Medical Sciences (NIMS)",
        "hospital_type": "Government Super-Specialty",
        "state": "Telangana",
        "district": "Hyderabad",
        "city": "Hyderabad",
        "address": "Punjagutta, Hyderabad, Telangana 500082",
        "phone": "040-23489000",
        "emergency_phone": "108 / 040-23489244",
        "facilities": ["24x7 Trauma", "Cardiology", "Neurology", "Aarogyasri & PM-JAY", "Organ Transplant"],
        "specialities": ["Neurology", "Cardiology", "General Medicine"],
        "pmjay_empanelled": 1,
        "emergency_24x7": 1,
        "lat": 17.4225,
        "lon": 78.4521,
        "general_beds_total": 700,
        "general_beds_avail": 150,
        "icu_beds_total": 70,
        "icu_beds_avail": 15,
        "oxygen_beds_avail": 90,
        "rating": 4.6,
    },
    {
        "name": "King George Hospital (KGH)",
        "hospital_type": "Government",
        "state": "Andhra Pradesh",
        "district": "Visakhapatnam",
        "city": "Visakhapatnam",
        "address": "Maharanipeta, Jagadamba Junction, Visakhapatnam, AP 530002",
        "phone": "0891-2564891",
        "emergency_phone": "108",
        "facilities": ["24x7 Emergency", "ICU & NICU", "PM-JAY & Dr. YSR Aarogyasri", "Blood Bank", "CT Scan"],
        "specialities": ["General Medicine", "Pediatrics"],
        "pmjay_empanelled": 1,
        "emergency_24x7": 1,
        "lat": 17.7072,
        "lon": 83.3046,
        "general_beds_total": 650,
        "general_beds_avail": 165,
        "icu_beds_total": 50,
        "icu_beds_avail": 10,
        "oxygen_beds_avail": 75,
        "rating": 4.4,
    },
    {
        "name": "SVIMS Super Specialty Hospital",
        "hospital_type": "Government Super-Specialty",
        "state": "Andhra Pradesh",
        "district": "Tirupati",
        "city": "Tirupati",
        "address": "Alipiri Road, Tirupati, Andhra Pradesh 517507",
        "phone": "0877-2287777",
        "emergency_phone": "108 / 0877-2286126",
        "facilities": ["Cardiology", "Neurology", "PM-JAY", "24x7 Emergency", "Dialysis"],
        "specialities": ["Cardiology", "Neurology", "General Medicine"],
        "pmjay_empanelled": 1,
        "emergency_24x7": 1,
        "lat": 13.6373,
        "lon": 79.4036,
        "general_beds_total": 450,
        "general_beds_avail": 120,
        "icu_beds_total": 45,
        "icu_beds_avail": 11,
        "oxygen_beds_avail": 55,
        "rating": 4.7,
    },
    {
        "name": "Government General Hospital Kurnool",
        "hospital_type": "Government",
        "state": "Andhra Pradesh",
        "district": "Kurnool",
        "city": "Kurnool",
        "address": "Budhawara Peta, Kurnool, Andhra Pradesh 518002",
        "phone": "08518-255102",
        "emergency_phone": "108",
        "facilities": ["24x7 Casualty", "Maternity", "Pediatrics", "PM-JAY Empanelled", "Pharmacy"],
        "specialities": ["General Medicine", "Pediatrics", "Gynecology & Obstetrics"],
        "pmjay_empanelled": 1,
        "emergency_24x7": 1,
        "lat": 15.8235,
        "lon": 78.0414,
        "general_beds_total": 380,
        "general_beds_avail": 92,
        "icu_beds_total": 30,
        "icu_beds_avail": 7,
        "oxygen_beds_avail": 42,
        "rating": 4.2,
    },
    {
        "name": "AIIMS New Delhi",
        "hospital_type": "Government Apex Institute",
        "state": "Delhi",
        "district": "New Delhi",
        "city": "New Delhi",
        "address": "Sri Aurobindo Marg, Ansari Nagar, New Delhi 110029",
        "phone": "011-26588500",
        "emergency_phone": "112 / 011-26594405",
        "facilities": ["24x7 Trauma Center", "All Super-Specialties", "PM-JAY", "ABHA Digital OPD", "Blood Bank"],
        "specialities": ["General Medicine", "Cardiology", "Neurology", "Pediatrics", "Orthopedics"],
        "pmjay_empanelled": 1,
        "emergency_24x7": 1,
        "lat": 28.5672,
        "lon": 77.2100,
        "general_beds_total": 1200,
        "general_beds_avail": 190,
        "icu_beds_total": 120,
        "icu_beds_avail": 18,
        "oxygen_beds_avail": 140,
        "rating": 4.8,
    },
    {
        "name": "KEM Hospital (King Edward Memorial)",
        "hospital_type": "Government",
        "state": "Maharashtra",
        "district": "Mumbai City",
        "city": "Mumbai",
        "address": "Acharya Donde Marg, Parel, Mumbai, Maharashtra 400012",
        "phone": "022-24107000",
        "emergency_phone": "108 / 022-24107001",
        "facilities": ["24x7 Emergency", "Cardiology", "Neurology", "PM-JAY / MJPJAY", "NICU"],
        "specialities": ["General Medicine", "Cardiology"],
        "pmjay_empanelled": 1,
        "emergency_24x7": 1,
        "lat": 19.0022,
        "lon": 72.8421,
        "general_beds_total": 850,
        "general_beds_avail": 175,
        "icu_beds_total": 75,
        "icu_beds_avail": 14,
        "oxygen_beds_avail": 95,
        "rating": 4.5,
    },
    {
        "name": "Rajiv Gandhi Government General Hospital",
        "hospital_type": "Government",
        "state": "Tamil Nadu",
        "district": "Chennai",
        "city": "Chennai",
        "address": "E.V.R. Periyar Salai, Park Town, Chennai, Tamil Nadu 600003",
        "phone": "044-25305000",
        "emergency_phone": "108",
        "facilities": ["24x7 Trauma", "CMCHIS & PM-JAY", "Cardiology", "CT/MRI", "Pharmacy"],
        "specialities": ["General Medicine", "Cardiology"],
        "pmjay_empanelled": 1,
        "emergency_24x7": 1,
        "lat": 13.0815,
        "lon": 80.2768,
        "general_beds_total": 900,
        "general_beds_avail": 210,
        "icu_beds_total": 80,
        "icu_beds_avail": 16,
        "oxygen_beds_avail": 100,
        "rating": 4.5,
    },
]


def _bcrypt_hash(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def seed_demo_data(conn: Any) -> None:
    """Seed realistic sample/demo hospitals, departments, doctors, and role accounts idempotently."""
    existing_h = conn.execute("SELECT COUNT(*) AS c FROM hospitals").fetchone()
    if existing_h and int(existing_h["c"]) > 0:
        return

    now = datetime.now().isoformat()
    hosp_ids: List[int] = []
    dept_map: Dict[tuple, int] = {}

    for h in SEED_HOSPITALS:
        cur = conn.execute(
            """
            INSERT INTO hospitals(
                name, hospital_type, state, district, city, address, phone, emergency_phone,
                facilities_json, specialities_json, pmjay_empanelled, emergency_24x7, lat, lon,
                general_beds_total, general_beds_avail, icu_beds_total, icu_beds_avail,
                oxygen_beds_avail, rating, source, is_verified, updated_at
            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, 'Curated Demo Registry', 1, %s)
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
                h["general_beds_total"],
                h["general_beds_avail"],
                h["icu_beds_total"],
                h["icu_beds_avail"],
                h["oxygen_beds_avail"],
                h["rating"],
                now,
            ),
        )
        hid = int(cur.lastrowid)
        hosp_ids.append(hid)
        for dept_name in h["specialities"]:
            dcur = conn.execute(
                """
                INSERT IGNORE INTO departments(hospital_id, name, description, floor_info, is_active)
                VALUES (%s, %s, %s, 'OPD Block', 1)
                """,
                (hid, dept_name, f"{dept_name} Outpatient & Consultation Wing"),
            )
            if dcur.lastrowid:
                dept_map[(hid, dept_name)] = int(dcur.lastrowid)

    doctors_seed = [
        (hosp_ids[0], "Dr. Meera Kulkarni", "MBBS, MD (General Medicine)", "KMC-54821", "General Medicine", ["English", "Kannada", "Telugu", "Hindi"], 12, 100, 15, "Mon, Tue, Wed, Thu, Fri, Sat", "09:30 AM - 01:30 PM", "05:00 PM - 07:30 PM", 25, "Senior Consultant Physician at VIMS Ballari specializing in primary care, fever, diabetes, and hypertension."),
        (hosp_ids[0], "Dr. Raghavendra Naik", "MBBS, MD, DM (Cardiology)", "KMC-49102", "Cardiology", ["English", "Kannada", "Telugu"], 15, 250, 20, "Mon, Wed, Fri, Sat", "10:00 AM - 01:30 PM", "Closed", 18, "Interventional Cardiologist managing hypertension, chest pain, ECG/Echo screening, and heart failure."),
        (hosp_ids[0], "Dr. Kavitha Reddy", "MBBS, MS (OBG)", "KMC-61209", "Gynecology & Obstetrics", ["English", "Kannada", "Telugu"], 11, 150, 15, "Mon, Tue, Thu, Fri, Sat", "09:30 AM - 01:00 PM", "04:30 PM - 06:30 PM", 22, "Maternal health specialist focusing on safe antenatal checkups and obstetric care."),
        (hosp_ids[1], "Dr. Basavaraj Patil", "MBBS, MD (Pediatrics)", "KMC-58310", "Pediatrics", ["English", "Kannada", "Hindi"], 14, 50, 15, "Mon, Tue, Wed, Thu, Fri, Sat", "09:00 AM - 01:00 PM", "04:00 PM - 06:00 PM", 30, "District Pediatrician overseeing child immunizations, nutrition, and childhood respiratory illnesses."),
        (hosp_ids[2], "Dr. Siddharth Deshmukh", "MBBS, MS (Orthopedics)", "KMC-64018", "Orthopedics", ["English", "Kannada", "Telugu", "Marathi"], 10, 450, 15, "Mon, Tue, Wed, Thu, Fri, Sat", "10:00 AM - 01:30 PM", "05:30 PM - 08:30 PM", 20, "Joint & fracture trauma surgeon with expertise in arthritis and sports injuries."),
        (hosp_ids[3], "Dr. Aravind Gowda", "MBBS, MD (Pulmonology)", "KMC-51290", "Pulmonology", ["English", "Kannada", "Tamil"], 13, 150, 15, "Mon, Tue, Wed, Thu, Fri", "09:30 AM - 01:00 PM", "Closed", 24, "Respiratory specialist treating asthma, COPD, and tuberculosis care."),
        (hosp_ids[4], "Dr. Nandini Rao", "MBBS, MD, DM (Cardiology)", "KMC-43892", "Cardiology", ["English", "Kannada", "Telugu"], 18, 300, 20, "Mon, Tue, Wed, Thu, Fri, Sat", "09:00 AM - 01:00 PM", "03:00 PM - 05:30 PM", 20, "Senior Cardiologist at Sri Jayadeva Institute specializing in preventive and acute cardiac care."),
        (hosp_ids[8], "Dr. Srinivasulu Varma", "MBBS, MD, DM (Neurology)", "TSMC-39104", "Neurology", ["English", "Telugu", "Hindi"], 16, 300, 20, "Mon, Tue, Thu, Fri, Sat", "09:30 AM - 01:30 PM", "Closed", 18, "Neurologist specializing in stroke recovery, migraine, and epilepsy management."),
        (hosp_ids[9], "Dr. Padmavathi Devi", "MBBS, MD (General Medicine)", "APMC-44918", "General Medicine", ["English", "Telugu"], 14, 100, 15, "Mon, Tue, Wed, Thu, Fri, Sat", "09:00 AM - 01:00 PM", "04:30 PM - 07:00 PM", 28, "Internal medicine specialist for infectious fevers, diabetes, and geriatric care."),
        (hosp_ids[12], "Dr. Rajeshwar Malhotra", "MBBS, MD (General Medicine)", "DMC-29104", "General Medicine", ["English", "Hindi"], 20, 100, 15, "Mon, Tue, Wed, Thu, Fri", "09:00 AM - 01:00 PM", "Closed", 30, "Senior Physician coordinating ABDM digital OPD and general internal medicine."),
    ]

    doc_ids: List[int] = []
    for hid, name, qual, nmc, spec, langs, exp, fee, dur, vdays, morn, even, max_tok, bio in doctors_seed:
        did_dept = dept_map.get((hid, spec))
        dcur = conn.execute(
            """
            INSERT INTO doctors(
                hospital_id, department_id, full_name, qualification, nmc_reg_no, specialization,
                languages_json, experience_years, consultation_fee, consultation_duration_mins,
                visiting_days, morning_hours, evening_hours, max_tokens_per_day,
                availability_status, bio, verified, is_demo_profile
            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, 'Available', %s, 1, 1)
            """,
            (hid, did_dept, name, qual, nmc, spec, json.dumps(langs), exp, fee, dur, vdays, morn, even, max_tok, bio),
        )
        doc_id = int(dcur.lastrowid)
        doc_ids.append(doc_id)
        for day_tok in [x.strip() for x in vdays.split(",") if x.strip()]:
            conn.execute(
                """
                INSERT IGNORE INTO doctor_availability(doctor_id, day_of_week, session_name, start_time, end_time, slot_minutes, is_active)
                VALUES (%s, %s, 'Morning', %s, %s, %s, 1)
                """,
                (doc_id, day_tok, morn.split("-")[0].strip(), morn.split("-")[-1].strip(), dur),
            )

    # Demo Patient
    pcur = conn.execute(
        """
        INSERT INTO users(
            role, email, password_hash, salt, full_name, phone, age, gender,
            state, district, city, preferred_language, abha_number, abha_address,
            abha_verified, is_active, created_at
        ) VALUES ('patient', 'patient@hospitease.in', %s, '', 'Ananya Sharma', '+91-98450-11223',
                  29, 'Female', 'Karnataka', 'Ballari', 'Ballari', 'en',
                  '91-4821-7734-1092', 'ananya.sharma@abdm', 1, 1, %s)
        """,
        (_bcrypt_hash("patient123"), now),
    )
    demo_patient_id = int(pcur.lastrowid)
    conn.execute(
        """
        INSERT INTO patients(user_id, blood_group, allergies, chronic_conditions, emergency_contact, updated_at)
        VALUES (%s, 'B+', 'Sulfa drugs (mild rash)', 'Mild Seasonal Asthma', '+91-98450-11220', %s)
        """,
        (demo_patient_id, now),
    )

    # Demo Hospital Account (manages VIMS Ballari + Dr. Meera Kulkarni queue)
    conn.execute(
        """
        INSERT INTO users(
            role, email, password_hash, salt, full_name, phone,
            state, district, city, preferred_language, hospital_id, doctor_id, is_active, created_at
        ) VALUES ('hospital', 'doctor@hospitease.in', %s, '', 'Dr. Meera Kulkarni (VIMS OPD)', '+91-94481-55667',
                  'Karnataka', 'Ballari', 'Ballari', 'en', %s, %s, 1, %s)
        """,
        (_bcrypt_hash("doctor123"), hosp_ids[0], doc_ids[0], now),
    )

    # Demo Administrator Account
    conn.execute(
        """
        INSERT INTO users(
            role, email, password_hash, salt, full_name, phone,
            state, district, city, preferred_language, is_active, created_at
        ) VALUES ('admin', 'admin@hospitease.in', %s, '', 'HospitEase Platform Admin', '+91-80-2222-0000',
                  'Karnataka', 'Bengaluru Urban', 'Bengaluru', 'en', 1, %s)
        """,
        (_bcrypt_hash("admin123"), now),
    )

    # Demo Appointments + Prescription + Medicine Tracker
    today_str = date.today().isoformat()
    past_str = (date.today() - timedelta(days=14)).isoformat()

    past_appt = conn.execute(
        """
        INSERT INTO appointments(
            booking_code, patient_id, hospital_id, doctor_id, department_name, appointment_date,
            slot_time, token_number, status, visit_type, estimated_duration_mins, share_records,
            reason, created_at, updated_at
        ) VALUES ('HE-PAST-001', %s, %s, %s, 'General Medicine', %s, '10:00 AM', 4, 'Completed',
                  'In-Person OPD', 15, 1, 'Seasonal fever, cough and mild throat pain', %s, %s)
        """,
        (demo_patient_id, hosp_ids[0], doc_ids[0], past_str, now, now),
    )
    past_appt_id = int(past_appt.lastrowid)

    today_appt = conn.execute(
        """
        INSERT INTO appointments(
            booking_code, patient_id, hospital_id, doctor_id, department_name, appointment_date,
            slot_time, token_number, status, visit_type, estimated_duration_mins, share_records,
            reason, created_at, updated_at
        ) VALUES ('HE-TODAY-001', %s, %s, %s, 'General Medicine', %s, '10:15 AM', 1, 'In Consultation',
                  'In-Person OPD', 15, 1, 'Follow-up fever & blood pressure check', %s, %s)
        """,
        (demo_patient_id, hosp_ids[0], doc_ids[0], today_str, now, now),
    )
    today_appt_id = int(today_appt.lastrowid)
    conn.execute(
        """
        INSERT IGNORE INTO tokens(
            appointment_id, token_number, booking_code, patient_id, doctor_id, hospital_id,
            appointment_date, reporting_time, estimated_consult_time, qr_payload, status, created_at, updated_at
        ) VALUES (%s, 1, 'HE-TODAY-001', %s, %s, %s, %s, '10:00 AM', '10:15 AM', %s, 'In Consultation', %s, %s)
        """,
        (today_appt_id, demo_patient_id, doc_ids[0], hosp_ids[0], today_str, f"HOSPITEASE|HE-TODAY-001|TOK#1|PID:{demo_patient_id}", now, now),
    )
    conn.execute(
        """
        INSERT IGNORE INTO appointment_slots(doctor_id, slot_date, slot_time, status, updated_at)
        VALUES (%s, %s, '10:15 AM', 'Booked', %s)
        """,
        (doc_ids[0], today_str, now),
    )

    meds = [
        {"name": "Paracetamol 500mg", "dosage": "1 tablet", "timings": "1-0-1 (Morning & Night)", "duration_days": 5, "instructions": "Take after food with warm water"},
        {"name": "Pantoprazole 40mg", "dosage": "1 tablet", "timings": "1-0-0 (Morning)", "duration_days": 5, "instructions": "Take 30 mins before breakfast"},
        {"name": "Cetirizine 10mg", "dosage": "1 tablet", "timings": "0-0-1 (Night)", "duration_days": 5, "instructions": "Take before sleep; may cause mild drowsiness"},
    ]
    follow_up = (date.today() + timedelta(days=3)).isoformat()
    rx_cur = conn.execute(
        """
        INSERT INTO prescriptions(
            appointment_id, patient_id, doctor_id, hospital_id, diagnosis,
            vitals_json, medicines_json, advice, follow_up_date, source_type, created_at
        ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, 'Doctor Issued', %s)
        """,
        (
            past_appt_id,
            demo_patient_id,
            doc_ids[0],
            hosp_ids[0],
            "Acute Viral Upper Respiratory Infection (Viral Fever)",
            json.dumps({"BP": "118/76 mmHg", "Temp": "100.4 F", "SpO2": "98%", "Pulse": "84 bpm"}),
            json.dumps(meds),
            "Drink 2.5L warm fluids daily, take adequate rest, avoid cold beverages, and monitor temperature.",
            follow_up,
            now,
        ),
    )
    rx_id = int(rx_cur.lastrowid)

    conn.execute(
        """
        INSERT INTO patient_medical_records(patient_id, appointment_id, record_type, title, record_date, hospital_name, doctor_name, notes, created_at)
        VALUES (%s, %s, 'Visit Summary', 'General Medicine OPD Consultation - Viral Fever', %s, %s, %s, %s, %s)
        """,
        (
            demo_patient_id,
            past_appt_id,
            past_str,
            "Vijayanagara Institute of Medical Sciences (VIMS)",
            "Dr. Meera Kulkarni",
            "Vitals stable. Prescribed symptomatic viral fever relief for 5 days.",
            now,
        ),
    )

    for m in meds:
        times = ["08:00 AM", "09:00 PM"] if "1-0-1" in m["timings"] else (["08:00 AM"] if "1-0-0" in m["timings"] else ["09:00 PM"])
        conn.execute(
            """
            INSERT INTO medicine_schedules(
                patient_id, prescription_id, medicine_name, dosage, frequency,
                schedule_times_json, start_date, end_date, instructions, active, created_at
            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, 1, %s)
            """,
            (
                demo_patient_id,
                rx_id,
                m["name"],
                m["dosage"],
                m["timings"],
                json.dumps(times),
                today_str,
                (date.today() + timedelta(days=4)).isoformat(),
                m["instructions"],
                now,
            ),
        )

    emerg_seeds = [
        (None, "National Emergency Response System (India)", "National SOS", "112", "All India", "All", "24x7 police, fire & medical emergency helpline"),
        (None, "National Ambulance Service (EMRI / 108)", "Ambulance", "108", "All India", "All", "Free emergency ambulance dispatch across Indian states"),
        (hosp_ids[0], "VIMS Ballari 24x7 Casualty & Trauma", "Hospital Trauma", "08392-235204", "Karnataka", "Ballari", "Government Medical College emergency care"),
        (hosp_ids[4], "Sri Jayadeva Cardiac Emergency Helpline", "Cardiac Emergency", "080-22977444", "Karnataka", "Bengaluru Urban", "24x7 Acute Chest Pain & Cardiac Care"),
        (hosp_ids[12], "AIIMS New Delhi Emergency & Trauma", "Hospital Trauma", "011-26594405", "Delhi", "New Delhi", "Apex National Trauma Center"),
    ]
    for hid_e, sname, cat, ph, st_e, dist_e, note in emerg_seeds:
        conn.execute(
            """
            INSERT INTO emergency_contacts(hospital_id, service_name, category, phone, state, district, is_24x7, notes)
            VALUES (%s, %s, %s, %s, %s, %s, 1, %s)
            """,
            (hid_e, sname, cat, ph, st_e, dist_e, note),
        )
