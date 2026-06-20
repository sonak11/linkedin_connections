import uuid
from datetime import datetime
from sqlalchemy import String, Integer, DateTime, Text, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import UUID
from app.database import Base


FOLLOW_UP_TYPES = [
    "thank_you",       # Day 0
    "career_question", # Day 3
    "share_project",   # Day 7
    "mention_application", # Day 14
    "referral_request", # Day 21
]

FOLLOW_UP_STATUSES = ["scheduled", "draft", "sent", "responded", "skipped"]


class FollowUp(Base):
    __tablename__ = "follow_ups"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    contact_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("contacts.id"), nullable=False)
    application_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("applications.id"))
    follow_up_type: Mapped[str] = mapped_column(String(50))
    day_offset: Mapped[int | None] = mapped_column(Integer)  # 0, 3, 7, 14, 21
    scheduled_date: Mapped[datetime | None] = mapped_column(DateTime)
    message: Mapped[str | None] = mapped_column(Text)
    ai_generated_draft: Mapped[str | None] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(50), default="scheduled")
    sent_at: Mapped[datetime | None] = mapped_column(DateTime)
    response_received_at: Mapped[datetime | None] = mapped_column(DateTime)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    contact: Mapped["Contact"] = relationship("Contact", back_populates="follow_ups")
    application: Mapped["Application"] = relationship("Application", back_populates="follow_ups")
