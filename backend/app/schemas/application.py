from uuid import UUID
from datetime import datetime, date
from decimal import Decimal
from pydantic import BaseModel


class ApplicationBase(BaseModel):
    company_id: UUID
    job_listing_id: UUID | None = None
    role: str
    role_type: str | None = None
    applied_date: date | None = None
    status: str = "interested"
    recruiter_contact_id: UUID | None = None
    referral_contact_id: UUID | None = None
    interview_date: datetime | None = None
    offer_amount: Decimal | None = None
    resume_version: str | None = None
    cover_letter_used: bool = False
    referral_used: bool = False
    notes: str | None = None


class ApplicationCreate(ApplicationBase):
    pass


class ApplicationUpdate(BaseModel):
    status: str | None = None
    applied_date: date | None = None
    recruiter_contact_id: UUID | None = None
    referral_contact_id: UUID | None = None
    interview_date: datetime | None = None
    offer_amount: Decimal | None = None
    notes: str | None = None
    referral_used: bool | None = None


class ApplicationRead(ApplicationBase):
    id: UUID
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class JobListingRead(BaseModel):
    id: UUID
    company_id: UUID
    title: str
    location: str | None
    remote_type: str | None
    role_type: str | None
    sponsorship_available: bool | None
    application_url: str | None
    deadline: date | None
    source: str | None
    match_score: float | None
    match_reasons: str | None
    is_active: bool
    is_flagged: bool
    discovered_at: datetime

    model_config = {"from_attributes": True}


class JobListingCreate(BaseModel):
    company_id: UUID
    title: str
    location: str | None = None
    remote_type: str | None = None
    role_type: str | None = None
    sponsorship_available: bool | None = None
    application_url: str | None = None
    deadline: date | None = None
    source: str | None = None
    raw_description: str | None = None
