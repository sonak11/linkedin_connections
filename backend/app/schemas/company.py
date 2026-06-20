from uuid import UUID
from datetime import datetime
from pydantic import BaseModel, HttpUrl


class CompanyBase(BaseModel):
    name: str
    domain: str | None = None
    industry: str | None = None
    size: str | None = None
    linkedin_url: str | None = None
    careers_url: str | None = None
    description: str | None = None
    priority_score: int = 0
    is_target: bool = True


class CompanyCreate(CompanyBase):
    pass


class CompanyUpdate(CompanyBase):
    name: str | None = None


class CompanyRead(CompanyBase):
    id: UUID
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
