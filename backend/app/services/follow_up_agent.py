"""Follow-Up Agent — schedules and generates follow-up messages after connection acceptance."""
from datetime import datetime, timedelta
from uuid import UUID
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_
from loguru import logger

from app.models.contact import Contact
from app.models.follow_up import FollowUp
from app.models.message import Message
from app.models.application import Application
from app.services.ai_service import generate_follow_up_message

FOLLOW_UP_SCHEDULE = [
    {"type": "thank_you", "day_offset": 0},
    {"type": "career_question", "day_offset": 3},
    {"type": "share_project", "day_offset": 7},
    {"type": "mention_application", "day_offset": 14},
    {"type": "referral_request", "day_offset": 21},
]


async def schedule_follow_ups_for_contact(
    db: AsyncSession,
    contact_id: UUID,
    application_id: UUID | None = None,
    connection_accepted_at: datetime | None = None,
) -> list[FollowUp]:
    """Create scheduled follow-up sequence when a connection is accepted."""
    base_date = connection_accepted_at or datetime.utcnow()

    # Check if follow-ups already exist for this contact
    existing = await db.execute(
        select(FollowUp).where(FollowUp.contact_id == contact_id)
    )
    if existing.scalars().first():
        logger.info(f"Follow-ups already exist for contact {contact_id}")
        return []

    follow_ups = []
    for step in FOLLOW_UP_SCHEDULE:
        scheduled_date = base_date + timedelta(days=step["day_offset"])
        fu = FollowUp(
            contact_id=contact_id,
            application_id=application_id,
            follow_up_type=step["type"],
            day_offset=step["day_offset"],
            scheduled_date=scheduled_date,
            status="scheduled",
        )
        db.add(fu)
        follow_ups.append(fu)

    await db.commit()
    logger.info(f"Scheduled {len(follow_ups)} follow-ups for contact {contact_id}")
    return follow_ups


async def generate_drafts_for_due_follow_ups(db: AsyncSession) -> list[FollowUp]:
    """Find follow-ups due today and generate AI drafts."""
    now = datetime.utcnow()
    window_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
    window_end = now.replace(hour=23, minute=59, second=59, microsecond=999999)

    result = await db.execute(
        select(FollowUp)
        .where(
            and_(
                FollowUp.status == "scheduled",
                FollowUp.scheduled_date >= window_start,
                FollowUp.scheduled_date <= window_end,
            )
        )
    )
    due_follow_ups = list(result.scalars().all())

    for fu in due_follow_ups:
        try:
            contact_result = await db.execute(select(Contact).where(Contact.id == fu.contact_id))
            contact = contact_result.scalar_one_or_none()
            if not contact:
                continue

            # Fetch conversation history
            msgs_result = await db.execute(
                select(Message)
                .where(Message.contact_id == fu.contact_id)
                .order_by(Message.sent_at.desc())
                .limit(6)
            )
            messages = [{"direction": m.direction, "content": m.content} for m in msgs_result.scalars().all()]

            # Get application role if linked
            app_role = None
            if fu.application_id:
                app_result = await db.execute(
                    select(Application).where(Application.id == fu.application_id)
                )
                app = app_result.scalar_one_or_none()
                if app:
                    app_role = app.role

            draft_data = await generate_follow_up_message(
                contact_name=contact.full_name,
                contact_role=contact.role or "",
                contact_company="",
                follow_up_type=fu.follow_up_type,
                day_offset=fu.day_offset or 0,
                conversation_history=messages,
                application_role=app_role,
            )

            fu.ai_generated_draft = draft_data["message"]
            fu.status = "draft"

        except Exception as e:
            logger.error(f"Failed to generate draft for follow-up {fu.id}: {e}")

    await db.commit()
    return due_follow_ups


async def send_follow_up(db: AsyncSession, follow_up_id: UUID, message: str | None = None) -> FollowUp:
    """Mark a follow-up as sent and record the message."""
    result = await db.execute(select(FollowUp).where(FollowUp.id == follow_up_id))
    fu = result.scalar_one_or_none()
    if not fu:
        raise ValueError(f"Follow-up {follow_up_id} not found")

    final_message = message or fu.ai_generated_draft
    fu.message = final_message
    fu.status = "sent"
    fu.sent_at = datetime.utcnow()

    # Record in messages table
    msg = Message(
        contact_id=fu.contact_id,
        direction="sent",
        content=final_message,
        platform="linkedin",
        sent_at=datetime.utcnow(),
    )
    db.add(msg)
    await db.commit()
    return fu


async def get_pending_follow_ups(db: AsyncSession) -> list[dict]:
    """Return all follow-ups that need attention (draft or overdue scheduled)."""
    now = datetime.utcnow()
    result = await db.execute(
        select(FollowUp, Contact)
        .join(Contact, FollowUp.contact_id == Contact.id)
        .where(
            and_(
                FollowUp.status.in_(["draft", "scheduled"]),
                FollowUp.scheduled_date <= now,
            )
        )
        .order_by(FollowUp.scheduled_date.asc())
    )
    rows = result.all()
    pending = []
    for fu, contact in rows:
        pending.append({
            "id": str(fu.id),
            "contact_id": str(fu.contact_id),
            "contact_name": contact.full_name,
            "contact_role": contact.role,
            "follow_up_type": fu.follow_up_type,
            "day_offset": fu.day_offset,
            "scheduled_date": fu.scheduled_date.isoformat() if fu.scheduled_date else None,
            "draft_message": fu.ai_generated_draft,
            "status": fu.status,
        })
    return pending
