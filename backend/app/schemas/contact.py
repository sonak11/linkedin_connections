from uuid import UUID
from datetime import datetime
from pydantic import BaseModel


class ContactBase(BaseModel):
    company_id: UUID
    first_name: str | None = None
    last_name: str | None = None
    full_name: str
    role: str | None = None
    team: str | None = None
    linkedin_url: str | None = None
    email: str | None = None
    university: str | None = None
    graduation_year: int | None = None
    is_rutgers_alum: bool = False
    is_recruiter: bool = False
    is_engineering_manager: bool = False
    is_director: bool = False
    tenure_years: float | None = None
    mutual_connections: int = 0
    is_active_poster: bool = False
    ai_ml_team: bool = False
    connection_status: str = "not_connected"
    priority_score: int = 0
    profile_headline: str | None = None
    profile_summary: str | None = None
    last_post_content: str | None = None
    notes: str | None = None


class ContactCreate(ContactBase):
    pass


class ContactUpdate(BaseModel):
    full_name: str | None = None
    role: str | None = None
    team: str | None = None
    connection_status: str | None = None
    priority_score: int | None = None
    notes: str | None = None
    profile_headline: str | None = None
    last_post_content: str | None = None


class ContactRead(ContactBase):
    id: UUID
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class ConnectionRequestCreate(BaseModel):
    contact_id: UUID
    message: str
    character_count: int | None = None
    ai_confidence_score: float | None = None
    personalization_factors: str | None = None


class ConnectionRequestRead(BaseModel):
    id: UUID
    contact_id: UUID
    message: str | None
    character_count: int | None
    status: str
    ai_confidence_score: float | None
    sent_at: datetime | None
    accepted_at: datetime | None
    created_at: datetime
    contact: ContactRead | None = None

    model_config = {"from_attributes": True}


class ProspectScore(BaseModel):
    contact: ContactRead
    score: int
    score_breakdown: dict[str, int]
    generated_note: str
    character_count: int
    confidence: float
