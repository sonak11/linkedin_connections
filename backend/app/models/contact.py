import uuid
from datetime import datetime
from sqlalchemy import String, Integer, Boolean, DateTime, Float, Text, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import UUID
from app.database import Base


class Contact(Base):
    __tablename__ = "contacts"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    company_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("companies.id"), nullable=False)
    first_name: Mapped[str | None] = mapped_column(String(100))
    last_name: Mapped[str | None] = mapped_column(String(100))
    full_name: Mapped[str] = mapped_column(String(200), nullable=False)
    role: Mapped[str | None] = mapped_column(String(255))
    team: Mapped[str | None] = mapped_column(String(255))
    linkedin_url: Mapped[str | None] = mapped_column(String(500), unique=True)
    email: Mapped[str | None] = mapped_column(String(255))
    university: Mapped[str | None] = mapped_column(String(255))
    graduation_year: Mapped[int | None] = mapped_column(Integer)
    is_rutgers_alum: Mapped[bool] = mapped_column(Boolean, default=False)
    is_recruiter: Mapped[bool] = mapped_column(Boolean, default=False)
    is_engineering_manager: Mapped[bool] = mapped_column(Boolean, default=False)
    is_director: Mapped[bool] = mapped_column(Boolean, default=False)
    tenure_years: Mapped[float | None] = mapped_column(Float)
    mutual_connections: Mapped[int] = mapped_column(Integer, default=0)
    is_active_poster: Mapped[bool] = mapped_column(Boolean, default=False)
    ai_ml_team: Mapped[bool] = mapped_column(Boolean, default=False)
    # Connection states: not_connected | pending | connected | rejected
    connection_status: Mapped[str] = mapped_column(String(50), default="not_connected")
    priority_score: Mapped[int] = mapped_column(Integer, default=0)
    profile_headline: Mapped[str | None] = mapped_column(Text)
    profile_summary: Mapped[str | None] = mapped_column(Text)
    last_post_content: Mapped[str | None] = mapped_column(Text)
    notes: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    company: Mapped["Company"] = relationship("Company", back_populates="contacts")
    connection_requests: Mapped[list["ConnectionRequest"]] = relationship("ConnectionRequest", back_populates="contact")
    follow_ups: Mapped[list["FollowUp"]] = relationship("FollowUp", back_populates="contact")
    messages: Mapped[list["Message"]] = relationship("Message", back_populates="contact")
