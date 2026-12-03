"""Pydantic validation models for Flask REST API requests."""

from backend.models.schemas import (
    AddDoctorSchema,
    AiAskSchema,
    AppointmentStatusSchema,
    BlockSlotSchema,
    BookAppointmentSchema,
    CreateHospitalSchema,
    DoctorAvailabilitySchema,
    HospitalBedsSchema,
    LoginSchema,
    MedicineLogSchema,
    PasswordResetSchema,
    PrescriptionCreateSchema,
    ProfileUpdateSchema,
    RegisterHospitalStaffSchema,
    RegisterPatientSchema,
    RescheduleAppointmentSchema,
)

__all__ = [
    "AddDoctorSchema",
    "AiAskSchema",
    "AppointmentStatusSchema",
    "BlockSlotSchema",
    "BookAppointmentSchema",
    "CreateHospitalSchema",
    "DoctorAvailabilitySchema",
    "HospitalBedsSchema",
    "LoginSchema",
    "MedicineLogSchema",
    "PasswordResetSchema",
    "PrescriptionCreateSchema",
    "ProfileUpdateSchema",
    "RegisterHospitalStaffSchema",
    "RegisterPatientSchema",
    "RescheduleAppointmentSchema",
]
