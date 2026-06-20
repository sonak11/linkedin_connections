import uuid
from datetime import datetime
from sqlalchemy import String, Integer, Boolean, DateTime, Float, Text, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import UUID
from app.database import Base


class ConnectionRequest(Base):
    __tablename__ = "connection_requests"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    contact_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("contacts.id"), nullable=False)
    message: Mapped[str | None] = mapped_column(Text)
    character_count: Mapped[int | None] = mapped_column(Integer)
    # pending | approved | rejected_by_user | sent | accepted | declined
    status: Mapped[str] = mapped_column(String(50), default="pending")
    ai_confidence_score: Mapped[float | None] = mapped_column(Float)
    personalization_factors: Mapped[str | None] = mapped_column(Text)  # JSON
    sent_at: Mapped[datetime | None] = mapped_column(DateTime)
    accepted_at: Mapped[datetime | None] = mapped_column(DateTime)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    contact: Mapped["Contact"] = relationship("Contact", back_populates="connection_requests")
