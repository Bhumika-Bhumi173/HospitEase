# HospitEase — AI-Powered Smart Hospitalization & Rural Healthcare Platform

> **Find hospitals. Book doctors. Skip queues.**
> Built by **Team PRISM** (Poojitha, Nayana, Bhumika — RYMEC, Ballari)

HospitEase (with the **Hospicare Smart Rural & National Healthcare Portal** splash experience) is an end-to-end Python & Streamlit healthcare platform designed to connect patients, doctors, and hospitals across **all 28 Indian States & 8 Union Territories**.

---

## Key Features Implemented

### 1. National-Level Flagship Capabilities
- **Live Actual OPD Queue & Token System**: Sequential OPD token generation (`TKN-001`, `TKN-002`...), live "Now Serving" status, patients-ahead counter, estimated waiting time, consultation duration, and expected total hospital visit duration. Doctors advance the live queue in real time.
- **Ayushman Bharat Health Account (ABHA) & National Policy Integration**: 14-digit ABHA ID linking & validation, PHR `@abdm` address, visual ABHA Health Card, AB-PMJAY (₹5 Lakh cashless coverage) empanelled hospital indicators, and per-booking digital record-sharing consent.
- **Multilingual Voice & Text AI Assistant (Kannada, Telugu, English)**: Supports English (`en-IN`), Kannada (`kn-IN` / ಕನ್ನಡ), and Telugu (`te-IN` / తెలుగు) with browser live voice dictation (`Web Speech API`), Streamlit audio recording (`st.audio_input`), and Text-to-Speech ("Listen Aloud") playback.

### 2. City-Wise Discovery, Browser GPS & Mapping
- Complete dataset of **all Indian States, Union Territories, and Districts**.
- One-click **Browser GPS Geolocation** (`navigator.geolocation`) with reverse geocoding to auto-detect your district.
- Live hospital/clinic lookup via **Google Places API (New)** when `GOOGLE_PLACES_API_KEY` is configured in `.env`, with automatic **OpenStreetMap Overpass API** & verified district registry fallback.
- Interactive map pins, distance calculation, 24x7 emergency badges, live bed availability (General, ICU, Oxygen), and complete specialist doctor details (qualifications, NMC registration, languages, visiting hours, consultation duration, and patient-friendly specialization descriptions).

### 3. Secure Patient & Doctor Portals + Privacy-First Health Records
- Separate **Patient Login/Registration** and **Doctor Login/Registration** using salted PBKDF2-HMAC-SHA256 password hashing.
- **Personal Health Records Vault**: Upload lab reports, scans, prescriptions, and discharge summaries (PDF, PNG, JPG/JPEG) validated strictly by **magic bytes (file content)**—not file extension. Filter by record type & date range, preview inline, download, delete, and view a chronological **Timeline of Visits**.
- **Strict Consent Privacy**: Patients only see their own files. Doctors can view a patient's uploaded records **only** if the patient explicitly ticked **"Share with this record"** when booking that appointment.

### 4. Redesigned Prescriptions, PDF/Print & Smart Medicine Manager
- Clean, structured clinical prescription table (diagnosis, vitals, medicine, dosage, timings, duration, instructions) with a **Simple-English (and Kannada/Telugu) Explanation** and **Listen Aloud** audio.
- Downloadable **Digital Appointment Token Slip PDF** (with QR code) and **Prescription Slip PDF**, plus one-click browser **Print Slip**.
- **Smart Medicine Management**: Explains tablet purpose in EN/KN/TE, triggers due-slot reminders, lets patients mark doses **Taken** or **Missed**, tracks adherence %, and displays follow-up appointment alerts.

### 5. Dedicated AI Emergency Assistant & 112 / 108 SOS
- Accessible **immediately without login** via the top SOS bar or Emergency tab.
- One-tap call links to **112** (National Emergency), **108** (Ambulance), **102** (Maternal/Child), and **104** (Health Helpline).
- Identifies emergency red flags (chest pain, breathing difficulty, stroke, heavy bleeding, snakebite, poisoning, seizures), gives immediate safe first-aid guidance, and lists nearby 24x7 emergency hospitals with bed availability and Google Maps navigation.

---

## Project Structure

```text
hosptiease/
├── app.py                   # Main Streamlit entry point & authentication router
├── config.py                # Loads environment variables strictly from .env
├── database.py              # SQLite database layer with friendly error handling & privacy checks
├── seed_data.py             # Idempotent seeder for Indian hospitals, doctors, demo users & OPD queue
├── auth.py                  # PBKDF2 password hashing, signup/login & ABHA validation
├── india_locations.py       # All 28 Indian States + 8 UTs and districts + coordinates
├── specializations.py       # Accurate doctor specialization details (EN/KN/TE)
├── hospital_discovery.py    # Google Places API + OpenStreetMap Overpass + GPS reverse geocoding
├── file_validator.py        # Magic-byte content validation for PDF/PNG/JPEG uploads
├── ai_assistant.py          # Gemini AI + offline multilingual clinical & emergency triage
├── translations.py          # English, Kannada, Telugu UI strings + Web Speech STT/TTS
├── pdf_generator.py         # QR-enabled PDF & print-ready HTML slips for Tokens & Prescriptions
├── ui_components.py         # Custom CSS, SVG logo, splash screen, GPS widget, Leaflet map & ABHA card
├── views/
│   ├── patient_portal.py    # Patient dashboard, discovery, booking, records, Rx, meds, ABHA, AI
│   ├── doctor_portal.py     # Doctor OPD queue controller, consent-gated records, Rx writer, beds
│   └── emergency_public.py  # Dedicated 24x7 AI Emergency & 112 SOS portal
├── requirements.txt
├── .env.example
└── README.md
```

---

## Installation & Setup

### 1. Prerequisites
- Python **3.10+** (tested on Python 3.14)
- `pip` package manager

### 2. Install Dependencies
```bash
pip install -r requirements.txt
```

### 3. Configure `.env` (API Keys Only in `.env`)
Copy `.env.example` to `.env`:
```bash
cp .env.example .env
```
*(On Windows PowerShell: `Copy-Item .env.example .env`)*

#### How to Get a Google Places API Key (`GOOGLE_PLACES_API_KEY`)
1. Go to [Google Cloud Console](https://console.cloud.google.com/).
2. Create or select a project.
3. Open **APIs & Services → Library**, search for **Places API (New)**, and click **Enable**.
4. Open **APIs & Services → Credentials → Create Credentials → API key**.
5. Copy the key and paste it into your `.env` file:
   ```env
   GOOGLE_PLACES_API_KEY=your_google_places_api_key_here
   ```
> **Note:** If `GOOGLE_PLACES_API_KEY` is left blank, HospitEase automatically uses **OpenStreetMap Overpass API** + its verified Indian hospital directory so the app works out-of-the-box without requiring paid keys.

#### How to Get a Gemini API Key (`GEMINI_API_KEY`) *(Optional)*
1. Visit [Google AI Studio](https://aistudio.google.com/apikey).
2. Click **Create API Key**.
3. Paste it into `.env`:
   ```env
   GEMINI_API_KEY=your_gemini_api_key_here
   ```
> If `GEMINI_API_KEY` is blank, HospitEase uses its built-in offline clinical guidance & multilingual emergency triage protocols.

### 4. Database Setup
No manual SQL setup is required! On startup, `app.py` automatically creates `data/hospitease.db` (SQLite with WAL mode & foreign keys) and seeds verified sample hospitals, specialist doctors, demo accounts, and today's sample OPD queue.

### 5. Run the Application
```bash
streamlit run app.py
```

---

## Demo Accounts (Pre-Seeded for Testing)

- **Patient Account**: `patient@hospitease.in` / `Patient@123`
- **Doctor Account**: `doctor@hospitease.in` / `Doctor@123`

You can also register brand-new Patient and Doctor accounts directly from the login tabs!
