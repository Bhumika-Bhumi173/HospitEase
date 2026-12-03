-- HospitEase MySQL 8.0 Relational Schema
-- Safe, idempotent creation script (never drops or deletes existing records).

CREATE DATABASE IF NOT EXISTS `hospitease`
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE `hospitease`;

CREATE TABLE IF NOT EXISTS users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    role VARCHAR(24) NOT NULL DEFAULT 'patient',
    email VARCHAR(190) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    salt VARCHAR(128) DEFAULT '',
    full_name VARCHAR(150) NOT NULL,
    phone VARCHAR(40) DEFAULT '',
    age INT DEFAULT 28,
    gender VARCHAR(32) DEFAULT 'Not Specified',
    state VARCHAR(100) DEFAULT '',
    district VARCHAR(100) DEFAULT '',
    city VARCHAR(100) DEFAULT '',
    preferred_language VARCHAR(12) NOT NULL DEFAULT 'en',
    abha_number VARCHAR(32) DEFAULT '',
    abha_address VARCHAR(120) DEFAULT '',
    abha_verified TINYINT(1) NOT NULL DEFAULT 0,
    hospital_id INT NULL,
    doctor_id INT NULL,
    is_active TINYINT(1) NOT NULL DEFAULT 1,
    created_at VARCHAR(40) NOT NULL,
    INDEX idx_users_role (role),
    INDEX idx_users_hospital (hospital_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS user_sessions (
    token VARCHAR(128) PRIMARY KEY,
    user_id INT NOT NULL,
    role VARCHAR(24) NOT NULL,
    created_at VARCHAR(40) NOT NULL,
    expires_at VARCHAR(40) NOT NULL,
    INDEX idx_sessions_user (user_id),
    CONSTRAINT fk_sessions_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS patients (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL UNIQUE,
    blood_group VARCHAR(16) DEFAULT '',
    allergies TEXT,
    chronic_conditions TEXT,
    emergency_contact VARCHAR(120) DEFAULT '',
    updated_at VARCHAR(40) NOT NULL,
    CONSTRAINT fk_patients_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS hospitals (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(200) NOT NULL,
    hospital_type VARCHAR(100) NOT NULL DEFAULT 'Multi-Specialty',
    state VARCHAR(100) NOT NULL,
    district VARCHAR(100) NOT NULL,
    city VARCHAR(100) NOT NULL,
    address TEXT NOT NULL,
    phone VARCHAR(60) DEFAULT 'Information Unavailable',
    emergency_phone VARCHAR(60) DEFAULT '112 / 108',
    facilities_json TEXT,
    specialities_json TEXT,
    pmjay_empanelled TINYINT(1) NOT NULL DEFAULT 0,
    emergency_24x7 TINYINT(1) NOT NULL DEFAULT 0,
    lat DOUBLE NOT NULL,
    lon DOUBLE NOT NULL,
    general_beds_total INT NOT NULL DEFAULT 0,
    general_beds_avail INT NOT NULL DEFAULT 0,
    icu_beds_total INT NOT NULL DEFAULT 0,
    icu_beds_avail INT NOT NULL DEFAULT 0,
    oxygen_beds_avail INT NOT NULL DEFAULT 0,
    rating DOUBLE NOT NULL DEFAULT 0.0,
    source VARCHAR(80) NOT NULL DEFAULT 'Curated Demo Registry',
    external_id VARCHAR(160) DEFAULT '',
    is_verified TINYINT(1) NOT NULL DEFAULT 0,
    updated_at VARCHAR(40) NOT NULL,
    UNIQUE KEY uq_hosp_name_dist (name, district),
    INDEX idx_hosp_state_dist (state, district),
    INDEX idx_hosp_type (hospital_type)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS departments (
    id INT AUTO_INCREMENT PRIMARY KEY,
    hospital_id INT NOT NULL,
    name VARCHAR(120) NOT NULL,
    description TEXT,
    floor_info VARCHAR(80) DEFAULT 'Ground Floor OPD',
    is_active TINYINT(1) NOT NULL DEFAULT 1,
    UNIQUE KEY uq_dept_hosp_name (hospital_id, name),
    CONSTRAINT fk_dept_hospital FOREIGN KEY (hospital_id) REFERENCES hospitals(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS doctors (
    id INT AUTO_INCREMENT PRIMARY KEY,
    hospital_id INT NOT NULL,
    department_id INT NULL,
    full_name VARCHAR(150) NOT NULL,
    qualification VARCHAR(150) NOT NULL,
    nmc_reg_no VARCHAR(80) NOT NULL,
    specialization VARCHAR(120) NOT NULL,
    languages_json TEXT,
    experience_years INT NOT NULL DEFAULT 5,
    consultation_fee INT NOT NULL DEFAULT 300,
    consultation_duration_mins INT NOT NULL DEFAULT 15,
    visiting_days VARCHAR(140) NOT NULL DEFAULT 'Mon, Tue, Wed, Thu, Fri, Sat',
    morning_hours VARCHAR(60) NOT NULL DEFAULT '09:30 AM - 01:00 PM',
    evening_hours VARCHAR(60) NOT NULL DEFAULT '05:00 PM - 08:00 PM',
    max_tokens_per_day INT NOT NULL DEFAULT 24,
    availability_status VARCHAR(40) NOT NULL DEFAULT 'Available',
    current_token INT NOT NULL DEFAULT 0,
    queue_paused TINYINT(1) NOT NULL DEFAULT 0,
    bio TEXT,
    verified TINYINT(1) NOT NULL DEFAULT 0,
    is_demo_profile TINYINT(1) NOT NULL DEFAULT 0,
    INDEX idx_doc_hosp (hospital_id),
    INDEX idx_doc_spec (specialization),
    CONSTRAINT fk_doc_hospital FOREIGN KEY (hospital_id) REFERENCES hospitals(id) ON DELETE CASCADE,
    CONSTRAINT fk_doc_department FOREIGN KEY (department_id) REFERENCES departments(id) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS doctor_availability (
    id INT AUTO_INCREMENT PRIMARY KEY,
    doctor_id INT NOT NULL,
    day_of_week VARCHAR(16) NOT NULL,
    session_name VARCHAR(24) NOT NULL DEFAULT 'Morning',
    start_time VARCHAR(24) NOT NULL,
    end_time VARCHAR(24) NOT NULL,
    slot_minutes INT NOT NULL DEFAULT 15,
    is_active TINYINT(1) NOT NULL DEFAULT 1,
    UNIQUE KEY uq_doc_day_sess (doctor_id, day_of_week, session_name),
    CONSTRAINT fk_avail_doctor FOREIGN KEY (doctor_id) REFERENCES doctors(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS blocked_slots (
    id INT AUTO_INCREMENT PRIMARY KEY,
    doctor_id INT NOT NULL,
    blocked_date VARCHAR(16) NOT NULL,
    slot_time VARCHAR(32) NOT NULL DEFAULT 'ALL_DAY',
    reason VARCHAR(200) DEFAULT 'Doctor Unavailable',
    created_at VARCHAR(40) NOT NULL,
    UNIQUE KEY uq_blocked_doc_dt_slot (doctor_id, blocked_date, slot_time),
    CONSTRAINT fk_blocked_doctor FOREIGN KEY (doctor_id) REFERENCES doctors(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS appointment_slots (
    id INT AUTO_INCREMENT PRIMARY KEY,
    doctor_id INT NOT NULL,
    slot_date VARCHAR(16) NOT NULL,
    slot_time VARCHAR(24) NOT NULL,
    status VARCHAR(24) NOT NULL DEFAULT 'Available',
    updated_at VARCHAR(40) NOT NULL,
    UNIQUE KEY uq_slot_doc_dt_time (doctor_id, slot_date, slot_time),
    INDEX idx_slots_lookup (doctor_id, slot_date, status),
    CONSTRAINT fk_slots_doctor FOREIGN KEY (doctor_id) REFERENCES doctors(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS appointments (
    id INT AUTO_INCREMENT PRIMARY KEY,
    booking_code VARCHAR(32) NOT NULL UNIQUE,
    patient_id INT NOT NULL,
    hospital_id INT NOT NULL,
    doctor_id INT NOT NULL,
    department_name VARCHAR(120) DEFAULT '',
    appointment_date VARCHAR(16) NOT NULL,
    slot_time VARCHAR(24) NOT NULL,
    token_number INT NOT NULL,
    status VARCHAR(32) NOT NULL DEFAULT 'Booked',
    visit_type VARCHAR(32) NOT NULL DEFAULT 'In-Person OPD',
    estimated_duration_mins INT NOT NULL DEFAULT 15,
    share_records TINYINT(1) NOT NULL DEFAULT 0,
    reason TEXT,
    notes TEXT,
    checked_in_at VARCHAR(40) DEFAULT '',
    created_at VARCHAR(40) NOT NULL,
    updated_at VARCHAR(40) NOT NULL,
    INDEX idx_appt_doc_date (doctor_id, appointment_date, token_number),
    INDEX idx_appt_patient (patient_id, appointment_date),
    INDEX idx_appt_hosp (hospital_id),
    CONSTRAINT fk_appt_patient FOREIGN KEY (patient_id) REFERENCES users(id) ON DELETE CASCADE,
    CONSTRAINT fk_appt_hospital FOREIGN KEY (hospital_id) REFERENCES hospitals(id) ON DELETE CASCADE,
    CONSTRAINT fk_appt_doctor FOREIGN KEY (doctor_id) REFERENCES doctors(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS patient_medical_records (
    id INT AUTO_INCREMENT PRIMARY KEY,
    patient_id INT NOT NULL,
    appointment_id INT NULL,
    record_type VARCHAR(64) NOT NULL DEFAULT 'Visit Summary',
    title VARCHAR(200) NOT NULL,
    record_date VARCHAR(16) NOT NULL,
    hospital_name VARCHAR(200) DEFAULT '',
    doctor_name VARCHAR(150) DEFAULT '',
    notes TEXT,
    created_at VARCHAR(40) NOT NULL,
    INDEX idx_medrec_patient (patient_id, record_date),
    CONSTRAINT fk_medrec_patient FOREIGN KEY (patient_id) REFERENCES users(id) ON DELETE CASCADE,
    CONSTRAINT fk_medrec_appt FOREIGN KEY (appointment_id) REFERENCES appointments(id) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS uploaded_documents (
    id INT AUTO_INCREMENT PRIMARY KEY,
    patient_id INT NOT NULL,
    medical_record_id INT NULL,
    record_type VARCHAR(64) NOT NULL,
    title VARCHAR(200) NOT NULL,
    record_date VARCHAR(16) NOT NULL,
    hospital_name VARCHAR(200) DEFAULT '',
    doctor_name VARCHAR(150) DEFAULT '',
    notes TEXT,
    original_filename VARCHAR(255) NOT NULL,
    stored_filename VARCHAR(255) NOT NULL,
    mime_type VARCHAR(80) NOT NULL,
    file_size_bytes INT NOT NULL,
    sha256_hash VARCHAR(64) NOT NULL,
    created_at VARCHAR(40) NOT NULL,
    INDEX idx_docs_patient (patient_id, record_date),
    CONSTRAINT fk_docs_patient FOREIGN KEY (patient_id) REFERENCES users(id) ON DELETE CASCADE,
    CONSTRAINT fk_docs_medrec FOREIGN KEY (medical_record_id) REFERENCES patient_medical_records(id) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS prescriptions (
    id INT AUTO_INCREMENT PRIMARY KEY,
    appointment_id INT NULL,
    patient_id INT NOT NULL,
    doctor_id INT NULL,
    hospital_id INT NULL,
    diagnosis TEXT NOT NULL,
    symptoms TEXT,
    clinical_notes TEXT,
    vitals_json TEXT,
    medicines_json TEXT NOT NULL,
    advice TEXT,
    follow_up_date VARCHAR(20) DEFAULT '',
    source_type VARCHAR(32) NOT NULL DEFAULT 'Doctor Issued',
    created_at VARCHAR(40) NOT NULL,
    INDEX idx_rx_patient (patient_id, created_at),
    CONSTRAINT fk_rx_appt FOREIGN KEY (appointment_id) REFERENCES appointments(id) ON DELETE SET NULL,
    CONSTRAINT fk_rx_patient FOREIGN KEY (patient_id) REFERENCES users(id) ON DELETE CASCADE,
    CONSTRAINT fk_rx_doctor FOREIGN KEY (doctor_id) REFERENCES doctors(id) ON DELETE SET NULL,
    CONSTRAINT fk_rx_hospital FOREIGN KEY (hospital_id) REFERENCES hospitals(id) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS medicine_schedules (
    id INT AUTO_INCREMENT PRIMARY KEY,
    patient_id INT NOT NULL,
    prescription_id INT NULL,
    medicine_name VARCHAR(160) NOT NULL,
    dosage VARCHAR(120) NOT NULL,
    frequency VARCHAR(120) NOT NULL,
    schedule_times_json TEXT NOT NULL,
    start_date VARCHAR(16) NOT NULL,
    end_date VARCHAR(16) NOT NULL,
    instructions TEXT,
    active TINYINT(1) NOT NULL DEFAULT 1,
    created_at VARCHAR(40) NOT NULL,
    INDEX idx_meds_patient (patient_id),
    CONSTRAINT fk_meds_patient FOREIGN KEY (patient_id) REFERENCES users(id) ON DELETE CASCADE,
    CONSTRAINT fk_meds_rx FOREIGN KEY (prescription_id) REFERENCES prescriptions(id) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS medicine_logs (
    id INT AUTO_INCREMENT PRIMARY KEY,
    schedule_id INT NOT NULL,
    patient_id INT NOT NULL,
    log_date VARCHAR(16) NOT NULL,
    scheduled_time VARCHAR(24) NOT NULL,
    action VARCHAR(24) NOT NULL,
    logged_at VARCHAR(40) NOT NULL,
    INDEX idx_medlogs_patient (patient_id, log_date),
    CONSTRAINT fk_medlogs_sched FOREIGN KEY (schedule_id) REFERENCES medicine_schedules(id) ON DELETE CASCADE,
    CONSTRAINT fk_medlogs_patient FOREIGN KEY (patient_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS notifications (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    event_type VARCHAR(40) NOT NULL,
    title VARCHAR(200) NOT NULL,
    message TEXT NOT NULL,
    is_read TINYINT(1) NOT NULL DEFAULT 0,
    created_at VARCHAR(40) NOT NULL,
    INDEX idx_notif_user (user_id, is_read),
    CONSTRAINT fk_notif_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS ai_conversations (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NULL,
    session_key VARCHAR(120) NOT NULL,
    language VARCHAR(12) NOT NULL DEFAULT 'en',
    query_text TEXT NOT NULL,
    response_text TEXT NOT NULL,
    severity_level VARCHAR(24) DEFAULT 'Routine',
    recommended_department VARCHAR(120) DEFAULT 'General Medicine',
    created_at VARCHAR(40) NOT NULL,
    INDEX idx_ai_user (user_id, session_key)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS discovery_cache (
    cache_key VARCHAR(190) PRIMARY KEY,
    payload_json LONGTEXT NOT NULL,
    fetched_at VARCHAR(40) NOT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS tokens (
    id INT AUTO_INCREMENT PRIMARY KEY,
    appointment_id INT NOT NULL UNIQUE,
    token_number INT NOT NULL,
    booking_code VARCHAR(32) NOT NULL UNIQUE,
    patient_id INT NOT NULL,
    doctor_id INT NOT NULL,
    hospital_id INT NOT NULL,
    appointment_date VARCHAR(16) NOT NULL,
    reporting_time VARCHAR(32) DEFAULT '',
    estimated_consult_time VARCHAR(32) DEFAULT '',
    qr_payload VARCHAR(255) NOT NULL,
    status VARCHAR(32) NOT NULL DEFAULT 'Booked',
    created_at VARCHAR(40) NOT NULL,
    updated_at VARCHAR(40) NOT NULL,
    INDEX idx_tokens_doc_date (doctor_id, appointment_date),
    CONSTRAINT fk_tokens_appt FOREIGN KEY (appointment_id) REFERENCES appointments(id) ON DELETE CASCADE,
    CONSTRAINT fk_tokens_patient FOREIGN KEY (patient_id) REFERENCES users(id) ON DELETE CASCADE,
    CONSTRAINT fk_tokens_doctor FOREIGN KEY (doctor_id) REFERENCES doctors(id) ON DELETE CASCADE,
    CONSTRAINT fk_tokens_hospital FOREIGN KEY (hospital_id) REFERENCES hospitals(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS emergency_contacts (
    id INT AUTO_INCREMENT PRIMARY KEY,
    hospital_id INT NULL,
    service_name VARCHAR(160) NOT NULL,
    category VARCHAR(64) NOT NULL,
    phone VARCHAR(60) NOT NULL,
    state VARCHAR(100) DEFAULT 'All India',
    district VARCHAR(100) DEFAULT 'All',
    is_24x7 TINYINT(1) NOT NULL DEFAULT 1,
    notes VARCHAR(255) DEFAULT '',
    INDEX idx_emerg_loc (state, district),
    CONSTRAINT fk_emerg_hosp FOREIGN KEY (hospital_id) REFERENCES hospitals(id) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
