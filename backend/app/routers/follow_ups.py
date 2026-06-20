from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.database import get_db
from app.models.follow_up import FollowUp
from app.models.contact import Contact
from app.services.follow_up_agent import (
    schedule_follow_ups_for_contact,
    generate_drafts_for_due_follow_ups,
    send_follow_up,
    get_pending_follow_ups,
)

router = APIRouter(prefix="/follow-ups", tags=["follow-ups"])


@router.get("/pending")
async def list_pending_follow_ups(db: AsyncSession = Depends(get_db)):
    """Return all follow-ups that need attention today."""
    return await get_pending_follow_ups(db)


@router.post("/generate-drafts")
async def generate_drafts(db: AsyncSession = Depends(get_db)):
    """Run AI draft generation for all due follow-ups."""
    updated = await generate_drafts_for_due_follow_ups(db)
    return {"drafts_generated": len(updated)}


@router.post("/schedule/{contact_id}")
async def schedule_for_contact(
    contact_id: UUID,
    application_id: UUID | None = None,
    db: AsyncSession = Depends(get_db),
):
    """Schedule the full follow-up sequence for a newly connected contact."""
    result = await db.execute(select(Contact).where(Contact.id == contact_id))
    contact = result.scalar_one_or_none()
    if not contact:
        raise HTTPException(status_code=404, detail="Contact not found")

    follow_ups = await schedule_follow_ups_for_contact(db, contact_id, application_id)
    return {"scheduled": len(follow_ups)}


@router.post("/{follow_up_id}/send")
async def send_follow_up_message(
    follow_up_id: UUID,
    message: str | None = None,
    db: AsyncSession = Depends(get_db),
):
    """Mark a follow-up as sent (manual or approved draft)."""
    fu = await send_follow_up(db, follow_up_id, message)
    return {"id": str(fu.id), "status": fu.status, "sent_at": fu.sent_at.isoformat() if fu.sent_at else None}


@router.post("/{follow_up_id}/skip")
async def skip_follow_up(follow_up_id: UUID, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(FollowUp).where(FollowUp.id == follow_up_id))
    fu = result.scalar_one_or_none()
    if not fu:
        raise HTTPException(status_code=404, detail="Follow-up not found")
    fu.status = "skipped"
    await db.commit()
    return {"id": str(fu.id), "status": "skipped"}


@router.patch("/{follow_up_id}/edit-draft")
async def edit_draft(
    follow_up_id: UUID,
    message: str,
    db: AsyncSession = Depends(get_db),
):
    """Edit the AI-generated draft before sending."""
    result = await db.execute(select(FollowUp).where(FollowUp.id == follow_up_id))
    fu = result.scalar_one_or_none()
    if not fu:
        raise HTTPException(status_code=404, detail="Follow-up not found")
    fu.ai_generated_draft = message
    await db.commit()
    return {"id": str(fu.id), "draft": fu.ai_generated_draft}
