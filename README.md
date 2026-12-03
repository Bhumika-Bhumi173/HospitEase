# HospitEase — Smart Hospital Discovery, Appointment Booking & Health Records Platform

> **"Find hospitals. Book doctors. Skip queues."**
> Built with **Streamlit + Flask REST API + MySQL**, Pydantic validation, bcrypt authentication, and role-based access control for **IGNITRON 2026**.

---

## 1. Problem Statement
Patients—especially in Tier-2, Tier-3, and rural districts across India—face fragmented hospital information, unverified doctor availability, long physical OPD waiting queues, and scattered paper prescriptions or diagnostic reports without privacy-safe digital access.

## 2. Proposed Solution
**HospitEase** unifies location-based hospital discovery, doctor & department schedules, atomic conflict-free OPD token booking, private patient health records with explicit booking-level consent, and hospital/administrator management behind a decoupled **Streamlit** frontend and **Flask + MySQL** REST backend.

---

## 3. Key Features
- **Location-Based Hospital Discovery**: State, district, category, speciality, 24x7 emergency, PM-JAY filters, optional browser GPS coordinates, and interactive Folium maps with manual fallback when map keys are absent.
- **Transactional Appointment Booking & Live OPD Queue**: Complete workflow (`Location → Hospital → Department → Doctor → Date → Slot → Confirm`) backed by MySQL transactions (`SELECT ... FOR UPDATE`), duplicate booking checks, unique booking IDs (`HE-XXXXXX`), PDF token slips, rescheduling, and cancellation.
- **Role-Based Authentication & Authorization**: Separate **Patient**, **Hospital** (Doctors/Staff), and **Administrator** roles with `bcrypt` password hashing and server-side session tokens.
- **Private Health Records Vault**: Magic-byte file content validation (`PDF`, `PNG`, `JPG`, `TXT` up to 10 MB), private non-public storage (`hospitease_data/private_uploads/`), chronological visit timeline, and consent-enforced doctor access (`share_records = 1`).
- **Doctor-Authorized Prescriptions & Medicine Tracker**: Only authorized hospital/doctor staff can issue digital prescriptions; patients can view explanations, download PDFs, and track medicine adherence.
- **Multilingual AI & Emergency SOS**: 8 Indian languages (`en`, `kn`, `te`, `hi`, `ta`, `ml`, `mr`, `bn`), DB-grounded lookup, educational guidance (never diagnosing/prescribing), and instant 112/108 Emergency SOS triage.

---

## 4. Technology Stack & Architecture

| Layer | Technology |
| :--- | :--- |
| **Frontend UI** | Streamlit (Python), Folium (`streamlit-folium`) |
| **Backend API** | Python Flask REST API (`/api/*` Blueprints) |
| **Database** | MySQL 8.0 (`PyMySQL`, parameterized queries, InnoDB transactions) |
| **Validation & Security** | Pydantic v2, `bcrypt`, magic-byte upload inspection, Bearer sessions |
| **API Transport** | Python `requests` (`BACKEND_URL` configurable via `.env`) |
| **Optional Integrations** | Google Maps/Places (`MAPS_API_KEY`), Gemini (`GEMINI_API_KEY`), Email (`EMAIL_API_KEY`) |

---

## 5. Folder Structure

```text
hospitalization/
├── app.py                        # Root Streamlit launcher delegating to frontend/app.py
├── run.py                        # Unified startup script (MySQL init + Flask + Streamlit)
├── requirements.txt              # Compatible Python dependencies
├── .env.example                  # Secret-free configuration template
├── .gitignore                    # Ignores .env, secrets, caches, uploads, logs, *.db
├── config/
│   ├── __init__.py
│   └── settings.py               # Central Pydantic settings loader (.env + st.secrets)
├── database/
│   ├── __init__.py
│   ├── schema.sql                # MySQL 8.0 DDL (12+ normalized tables, FKs, indexes)
│   ├── connection.py             # PyMySQL connection & transactional context managers
│   ├── seed_data.py              # Sample/demo hospitals, doctors, and evaluation accounts
│   └── init_db.py                # Idempotent MySQL setup & non-destructive migration
├── backend/
│   ├── app.py                    # Flask app factory & /api/health endpoint
│   ├── models/schemas.py         # Pydantic request validation models
│   ├── utils/                    # bcrypt security, private file storage, PDF generator
│   ├── services/                 # Auth, Hospital, Appointment, Records, Rx, Admin, AI services
│   └── routes/                   # Modular Flask Blueprints
├── frontend/
│   ├── app.py                    # Clean blue/white/green Streamlit app & page router
│   ├── services/api_client.py    # HTTP requests wrapper communicating with Flask API
│   ├── components/               # Styles, SVG logo, SOS bar, GPS, Folium map, slips
│   └── pages/                    # Public/Auth, Patient Portal, Records/Rx, Staff/Admin pages
├── data/                         # Indian States/Districts & multilingual reference dictionaries
├── uploads/                      # Placeholder directory only (private files live outside static root)
└── tests/                        # API, security, DB, booking & Streamlit AppTest test suites
```

---

## 6. Installation & Configuration

### Step 1: Install Dependencies
```bash
pip install -r requirements.txt
```

### Step 2: Configure `.env` (Never Commit Real Secrets)
Copy `.env.example` to `.env`:
```bash
cp .env.example .env
```
Edit `.env` with your local MySQL credentials and a strong `FLASK_SECRET_KEY`:
```dotenv
DATABASE_HOST=localhost
DATABASE_PORT=3306
DATABASE_NAME=hospitease
DATABASE_USER=your_database_user
DATABASE_PASSWORD=your_database_password
FLASK_SECRET_KEY=replace_with_secure_random_value
BACKEND_URL=http://127.0.0.1:5000
MAPS_API_KEY=your_maps_api_key
EMAIL_API_KEY=your_email_api_key
```

> **Credential Rotation Notice:** If any API key, database password, or `.env` file is ever committed to a Git repository, **revoke and rotate those keys/passwords immediately** before pushing again.

### Optional: How to Obtain API Keys
1. **Google Places & Maps API Key (`MAPS_API_KEY` or `GOOGLE_PLACES_API_KEY`)**:
   - Open Google Cloud Console (`https://console.cloud.google.com/`), create/select a project, enable **Places API** and **Geocoding API** under **APIs & Services → Library**, create an API key under **Credentials**, and paste it into `.env`.
   - When unset, HospitEase safely uses OpenStreetMap Overpass/Nominatim and its verified MySQL directory.
2. **Google Gemini API Key (`GEMINI_API_KEY`)**:
   - Open Google AI Studio (`https://aistudio.google.com/apikey`), generate an API key, and paste it into `.env` for voice audio understanding and expanded multi-language responses.

### Step 3: Initialize Database (MySQL or Out-of-the-Box Local Mode)
- If `DATABASE_USER` and `DATABASE_PASSWORD` are set in `.env` and MySQL 8.0 is running, HospitEase initializes the MySQL schema (`hospitease`) idempotently.
- If MySQL credentials are omitted (`REQUIRE_MYSQL=0`), HospitEase safely starts in local embedded SQLite mode (`hospitease_data/hospitease_local.db`) so local testing works immediately:
```bash
python -m database.init_db
```

---

## 7. Running the Application

### Option A — Single Unified Launcher
```bash
python run.py
```

### Option B — Separate Terminals (Recommended for Debugging / Production)
**Terminal 1 (Flask REST API Backend):**
```bash
python -m flask --app backend.app:app run --host 127.0.0.1 --port 5000
```
**Terminal 2 (Streamlit Frontend):**
```bash
python -m streamlit run frontend/app.py
```

Open `http://localhost:8501` in your browser.

---

## 8. Deploying on Streamlit Community Cloud
1. Push this repository to GitHub (`main` branch).
2. On [share.streamlit.io](https://share.streamlit.io/), create a new app:
   - **Repository:** `Bhumika-Bhumi173/HospitEase`
   - **Branch:** `main`
   - **Main file path:** `app.py`
3. Under **App Settings → Secrets**, add your configuration in TOML format (missing keys fall back safely without crashing):
   ```toml
   GEMINI_API_KEY = "your_gemini_api_key"
   MAPS_API_KEY = "your_maps_api_key"
   FLASK_SECRET_KEY = "replace_with_long_random_secret"
   # Optional external MySQL (omit to use automatic local embedded SQLite mode)
   # DATABASE_HOST = "your_mysql_host"
   # DATABASE_PORT = "3306"
   # DATABASE_NAME = "hospitease"
   # DATABASE_USER = "your_mysql_user"
   # DATABASE_PASSWORD = "your_mysql_password"
   ```
4. Root `app.py` delegates cleanly to `frontend/app.py`, which automatically starts the Flask backend in-process on localhost if no external `BACKEND_URL` is configured.

### Demo Evaluation Accounts
- **Patient:** `patient@hospitease.in` / `patient123`
- **Hospital / Doctor Staff:** `doctor@hospitease.in` / `doctor123`
- **Platform Admin:** `admin@hospitease.in` / `admin123`

---

## 8. Running Tests
Automated tests use isolated test databases and never touch production patient data:
```bash
pytest -v
```
*(To also run live MySQL integration tests against an isolated MySQL schema, set `TEST_MYSQL_HOST`, `TEST_MYSQL_USER`, and `TEST_MYSQL_PASSWORD` in your test shell environment.)*

---

## 9. Security & Privacy Considerations
- Passwords hashed exclusively with **bcrypt** (automatic upgrade support for legacy hashes); plaintext passwords are never stored.
- Secrets read strictly from environment variables / `.env` / `st.secrets` — never hardcoded or printed in logs.
- Uploaded medical files undergo content magic-byte verification (`PDF`, `PNG`, `JPG`, `TXT`) and reside outside static directories.
- Patients can only view/download/delete their own documents; hospitals access patient files **only** when booking consent (`share_records = 1`) is granted.
- Every DB mutation uses parameterized SQL and atomic transactions (`START TRANSACTION` / `FOR UPDATE`).

---

## 10. Contributors — Team Prism (IGNITRON 2026)
- **Team Prism**: Poojitha, Nayana, Bhumika — Rao Bahadur Y. Mahabaleshwarappa Engineering College (RYMEC), Ballari
