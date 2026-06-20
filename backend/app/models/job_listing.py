import uuid
from datetime import datetime, date
from sqlalchemy import String, Integer, Boolean, DateTime, Date, Text, Float, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import UUID
from app.database import Base


class JobListing(Base):
    __tablename__ = "job_listings"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    company_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("companies.id"), nullable=False)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    location: Mapped[str | None] = mapped_column(String(255))
    remote_type: Mapped[str | None] = mapped_column(String(50))  # remote, hybrid, onsite
    role_type: Mapped[str | None] = mapped_column(String(100))  # ML, SWE, DS, TA, QT
    sponsorship_available: Mapped[bool | None] = mapped_column(Boolean)
    application_url: Mapped[str | None] = mapped_column(String(1000))
    deadline: Mapped[date | None] = mapped_column(Date)
    source: Mapped[str | None] = mapped_column(String(100))  # LinkedIn, Handshake, Greenhouse, etc.
    raw_description: Mapped[str | None] = mapped_column(Text)
    match_score: Mapped[float | None] = mapped_column(Float)  # 0-100 AI match score
    match_reasons: Mapped[str | None] = mapped_column(Text)  # JSON string
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    is_flagged: Mapped[bool] = mapped_column(Boolean, default=False)
    discovered_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    company: Mapped["Company"] = relationship("Company", back_populates="job_listings")
    applications: Mapped[list["Application"]] = relationship("Application", back_populates="job_listing")
