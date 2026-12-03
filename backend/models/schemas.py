"""Pydantic request/payload schemas enforcing strict input validation."""

from __future__ import annotations

from datetime import date
from typing import Dict, List, Optional

from pydantic import BaseModel, Field, field_validator


def _clean_str(v: Optional[str]) -> str:
    return (v or "").strip()


class RegisterPatientSchema(BaseModel):
    email: str = Field(..., min_length=5, max_length=190)
    password: str = Field(..., min_length=6, max_length=128)
    full_name: str = Field(..., min_length=2, max_length=150)
    phone: str = Field(..., min_length=7, max_length=40)
    age: int = Field(default=28, ge=0, le=120)
    gender: str = Field(default="Prefer not to say", max_length=32)
    state: str = Field(..., min_length=2, max_length=100)
    district: str = Field(..., min_length=2, max_length=100)
    city: str = Field(default="", max_length=100)
    preferred_language: str = Field(default="en", max_length=12)
    abha_number: str = Field(default="", max_length=32)

    @field_validator("email")
    @classmethod
    def check_email(cls, v: str) -> str:
        val = v.strip().lower()
        if "@" not in val or "." not in val.split("@")[-1]:
            raise ValueError("Please provide a valid email address.")
        return val


class RegisterHospitalStaffSchema(BaseModel):
    email: str = Field(..., min_length=5, max_length=190)
    password: str = Field(..., min_length=6, max_length=128)
    full_name: str = Field(..., min_length=2, max_length=150)
    phone: str = Field(..., min_length=7, max_length=40)
    hospital_id: int = Field(..., ge=1)
    qualification: str = Field(default="MBBS", max_length=150)
    nmc_reg_no: str = Field(..., min_length=3, max_length=80)
    specialization: str = Field(..., min_length=2, max_length=120)
    experience_years: int = Field(default=5, ge=0, le=75)
    consultation_fee: int = Field(default=250, ge=0, le=50000)
    consultation_duration_mins: int = Field(default=15, ge=5, le=120)
    visiting_days: str = Field(default="Mon, Tue, Wed, Thu, Fri, Sat", max_length=140)
    morning_hours: str = Field(default="09:30 AM - 01:00 PM", max_length=60)
    evening_hours: str = Field(default="05:00 PM - 08:00 PM", max_length=60)
    languages_csv: str = Field(default="English", max_length=200)

    @field_validator("email")
    @classmethod
    def check_email(cls, v: str) -> str:
        val = v.strip().lower()
        if "@" not in val or "." not in val.split("@")[-1]:
            raise ValueError("Please provide a valid email address.")
        return val


class LoginSchema(BaseModel):
    email: str = Field(..., min_length=3, max_length=190)
    password: str = Field(..., min_length=1, max_length=128)
    portal: Optional[str] = Field(default=None)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, v: str) -> str:
        return v.strip().lower()


class PasswordResetSchema(BaseModel):
    email: str = Field(..., min_length=3, max_length=190)
    phone: str = Field(..., min_length=6, max_length=40)
    new_password: str = Field(..., min_length=6, max_length=128)
    role: str = Field(default="patient")

    @field_validator("email")
    @classmethod
    def normalize_email(cls, v: str) -> str:
        return v.strip().lower()


class BookAppointmentSchema(BaseModel):
    hospital_id: int = Field(..., ge=1)
    doctor_id: int = Field(..., ge=1)
    appointment_date: str = Field(..., min_length=10, max_length=16)
    slot_time: str = Field(..., min_length=4, max_length=24)
    visit_type: str = Field(default="In-Person OPD", max_length=32)
    reason: str = Field(default="", max_length=1000)
    share_records: bool = Field(default=False)

    @field_validator("appointment_date")
    @classmethod
    def check_iso_date(cls, v: str) -> str:
        date.fromisoformat(v.strip())
        return v.strip()


class RescheduleAppointmentSchema(BaseModel):
    new_date: str = Field(..., min_length=10, max_length=16)
    new_slot: str = Field(..., min_length=4, max_length=24)

    @field_validator("new_date")
    @classmethod
    def check_iso_date(cls, v: str) -> str:
        date.fromisoformat(v.strip())
        return v.strip()


class AppointmentStatusSchema(BaseModel):
    status: str = Field(..., min_length=3, max_length=32)


class DoctorAvailabilitySchema(BaseModel):
    doctor_id: int = Field(..., ge=1)
    availability_status: str = Field(..., min_length=3, max_length=40)
    visiting_days: str = Field(..., min_length=2, max_length=140)
    morning_hours: str = Field(..., min_length=2, max_length=60)
    evening_hours: str = Field(..., min_length=2, max_length=60)
    consultation_duration_mins: int = Field(default=15, ge=5, le=120)
    max_tokens_per_day: int = Field(default=24, ge=1, le=200)
    queue_paused: bool = Field(default=False)


class BlockSlotSchema(BaseModel):
    blocked_date: str = Field(..., min_length=10, max_length=16)
    slot_time: str = Field(default="ALL_DAY", max_length=32)
    reason: str = Field(default="Doctor Unavailable", max_length=200)

    @field_validator("blocked_date")
    @classmethod
    def check_iso_date(cls, v: str) -> str:
        date.fromisoformat(v.strip())
        return v.strip()


class AddDoctorSchema(BaseModel):
    hospital_id: Optional[int] = Field(default=None, ge=1)
    full_name: str = Field(..., min_length=2, max_length=150)
    qualification: str = Field(default="MBBS", max_length=150)
    nmc_reg_no: str = Field(..., min_length=3, max_length=80)
    specialization: str = Field(..., min_length=2, max_length=120)
    experience_years: int = Field(default=5, ge=0, le=75)
    consultation_fee: int = Field(default=300, ge=0, le=50000)
    consultation_duration_mins: int = Field(default=15, ge=5, le=120)
    visiting_days: str = Field(default="Mon, Tue, Wed, Thu, Fri, Sat", max_length=140)
    morning_hours: str = Field(default="09:30 AM - 01:00 PM", max_length=60)
    evening_hours: str = Field(default="05:00 PM - 08:00 PM", max_length=60)
    languages_csv: str = Field(default="English", max_length=200)


class HospitalBedsSchema(BaseModel):
    hospital_id: Optional[int] = Field(default=None, ge=1)
    general_beds_avail: int = Field(..., ge=0, le=10000)
    icu_beds_avail: int = Field(..., ge=0, le=5000)
    oxygen_beds_avail: int = Field(..., ge=0, le=10000)


class CreateHospitalSchema(BaseModel):
    name: str = Field(..., min_length=3, max_length=200)
    hospital_type: str = Field(default="Multi-Specialty", max_length=100)
    state: str = Field(..., min_length=2, max_length=100)
    district: str = Field(..., min_length=2, max_length=100)
    city: str = Field(..., min_length=2, max_length=100)
    address: str = Field(..., min_length=5, max_length=500)
    phone: str = Field(default="Information Unavailable", max_length=60)
    emergency_phone: str = Field(default="112 / 108", max_length=60)
    facilities: List[str] = Field(default_factory=list)
    specialities: List[str] = Field(default_factory=lambda: ["General Medicine"])
    pmjay_empanelled: bool = Field(default=False)
    emergency_24x7: bool = Field(default=True)
    lat: float = Field(default=15.14, ge=-90.0, le=90.0)
    lon: float = Field(default=76.92, ge=-180.0, le=180.0)
    general_beds_total: int = Field(default=50, ge=0, le=10000)
    icu_beds_total: int = Field(default=10, ge=0, le=5000)


class MedicineItemSchema(BaseModel):
    name: str = Field(..., min_length=1, max_length=160)
    dosage: str = Field(..., min_length=1, max_length=120)
    timings: str = Field(default="1-0-1 (Morning & Night)", max_length=120)
    duration_days: int = Field(default=5, ge=1, le=365)
    instructions: str = Field(default="After food", max_length=300)


class PrescriptionCreateSchema(BaseModel):
    appointment_id: Optional[int] = Field(default=None, ge=1)
    patient_id: int = Field(..., ge=1)
    doctor_id: Optional[int] = Field(default=None, ge=1)
    diagnosis: str = Field(..., min_length=2, max_length=1000)
    symptoms: str = Field(default="", max_length=1000)
    clinical_notes: str = Field(default="", max_length=2000)
    vitals: Dict[str, str] = Field(default_factory=dict)
    medicines: List[MedicineItemSchema] = Field(..., min_length=1)
    advice: str = Field(default="", max_length=2000)
    follow_up_date: str = Field(default="", max_length=20)


class MedicineLogSchema(BaseModel):
    schedule_id: int = Field(..., ge=1)
    scheduled_time: str = Field(..., min_length=2, max_length=24)
    action: str = Field(..., pattern="^(Taken|Missed|Snoozed)$")


class ProfileUpdateSchema(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=150)
    phone: str = Field(default="", max_length=40)
    age: int = Field(default=28, ge=0, le=120)
    gender: str = Field(default="Prefer not to say", max_length=32)
    state: str = Field(default="Karnataka", max_length=100)
    district: str = Field(default="Ballari", max_length=100)
    city: str = Field(default="", max_length=100)
    preferred_language: str = Field(default="en", max_length=12)
    abha_number: str = Field(default="", max_length=32)
    blood_group: str = Field(default="", max_length=16)
    allergies: str = Field(default="", max_length=1000)
    chronic_conditions: str = Field(default="", max_length=1000)
    emergency_contact: str = Field(default="", max_length=120)


class AiAskSchema(BaseModel):
    query: str = Field(default="", max_length=2000)
    language: str = Field(default="en", max_length=12)
    state: Optional[str] = Field(default=None, max_length=100)
    district: Optional[str] = Field(default=None, max_length=100)
    lat: Optional[float] = Field(default=None)
    lon: Optional[float] = Field(default=None)
    session_key: str = Field(default="guest", max_length=120)
    audio_b64: Optional[str] = Field(default=None)
    audio_mime: str = Field(default="audio/wav", max_length=40)
