import uuid
from datetime import datetime, date
from decimal import Decimal
from sqlalchemy import String, Integer, Boolean, DateTime, Date, Text, Numeric, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import UUID
from app.database import Base


APPLICATION_STATUSES = [
    "interested",
    "networking",
    "referral_requested",
    "referral_received",
    "applied",
    "oa_received",
    "interview",
    "offer",
    "rejected",
    "withdrawn",
]


class Application(Base):
    __tablename__ = "applications"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    company_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("companies.id"), nullable=False)
    job_listing_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("job_listings.id"))
    role: Mapped[str] = mapped_column(String(255), nullable=False)
    role_type: Mapped[str | None] = mapped_column(String(100))  # ML, SWE, DS, TA, QT
    applied_date: Mapped[date | None] = mapped_column(Date)
    status: Mapped[str] = mapped_column(String(50), default="interested", index=True)
    recruiter_contact_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("contacts.id"))
    referral_contact_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("contacts.id"))
    interview_date: Mapped[datetime | None] = mapped_column(DateTime)
    offer_amount: Mapped[Decimal | None] = mapped_column(Numeric(10, 2))
    resume_version: Mapped[str | None] = mapped_column(String(100))
    cover_letter_used: Mapped[bool] = mapped_column(Boolean, default=False)
    referral_used: Mapped[bool] = mapped_column(Boolean, default=False)
    notes: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    company: Mapped["Company"] = relationship("Company", back_populates="applications")
    job_listing: Mapped["JobListing"] = relationship("JobListing", back_populates="applications")
    recruiter_contact: Mapped["Contact"] = relationship("Contact", foreign_keys=[recruiter_contact_id])
    referral_contact: Mapped["Contact"] = relationship("Contact", foreign_keys=[referral_contact_id])
    follow_ups: Mapped[list["FollowUp"]] = relationship("FollowUp", back_populates="application")
