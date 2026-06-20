"""LinkedIn Networking Agent — finds and scores prospects for target companies."""
from uuid import UUID
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_
from loguru import logger

from app.models.contact import Contact
from app.models.company import Company
from app.models.connection_request import ConnectionRequest
from app.services.ai_service import generate_connection_note, score_prospect
from app.schemas.contact import ProspectScore, ContactRead, ConnectionRequestRead


async def get_top_prospects(
    db: AsyncSession,
    company_id: UUID | None = None,
    limit: int = 20,
) -> list[ProspectScore]:
    """Return top-scored, uncontacted prospects."""
    query = (
        select(Contact)
        .where(Contact.connection_status == "not_connected")
        .order_by(Contact.priority_score.desc())
        .limit(limit)
    )
    if company_id:
        query = query.where(Contact.company_id == company_id)

    result = await db.execute(query)
    contacts = list(result.scalars().all())

    prospects = []
    for contact in contacts:
        try:
            note_data = await generate_connection_note(
                contact_name=contact.full_name,
                contact_role=contact.role or "",
                contact_company="",
                contact_university=contact.university,
                contact_headline=contact.profile_headline,
                contact_recent_post=contact.last_post_content,
                is_rutgers_alum=contact.is_rutgers_alum,
                is_recruiter=contact.is_recruiter,
                ai_ml_team=contact.ai_ml_team,
            )
            prospects.append(
                ProspectScore(
                    contact=ContactRead.model_validate(contact),
                    score=contact.priority_score,
                    score_breakdown=_build_score_breakdown(contact),
                    generated_note=note_data["note"],
                    character_count=note_data["character_count"],
                    confidence=note_data["confidence_score"],
                )
            )
        except Exception as e:
            logger.warning(f"Failed to generate note for {contact.full_name}: {e}")

    return sorted(prospects, key=lambda p: p.score, reverse=True)


def _build_score_breakdown(contact: Contact) -> dict[str, int]:
    breakdown = {}
    if contact.is_rutgers_alum:
        breakdown["Rutgers Alumni"] = 50
    if contact.is_recruiter:
        breakdown["Recruiter"] = 40
    if contact.is_engineering_manager:
        breakdown["Engineering Manager"] = 20
    if contact.is_active_poster:
        breakdown["Active Poster"] = 15
    tenure = contact.tenure_years or 0
    if tenure >= 5:
        breakdown["5+ Years Experience"] = 10
    if contact.ai_ml_team:
        breakdown["AI/ML Team"] = 10
    if contact.mutual_connections > 0:
        breakdown["Mutual Connections"] = 5
    if contact.is_director:
        breakdown["Director"] = 5
    return breakdown


async def upsert_contact(db: AsyncSession, contact_data: dict) -> Contact:
    """Create or update a contact from LinkedIn scraping data."""
    if contact_data.get("linkedin_url"):
        result = await db.execute(
            select(Contact).where(Contact.linkedin_url == contact_data["linkedin_url"])
        )
        existing = result.scalar_one_or_none()
        if existing:
            for key, value in contact_data.items():
                if value is not None:
                    setattr(existing, key, value)
            existing.priority_score = await score_prospect(contact_data)
            await db.commit()
            return existing

    contact = Contact(**contact_data)
    contact.priority_score = await score_prospect(contact_data)
    db.add(contact)
    await db.commit()
    await db.refresh(contact)
    return contact


async def create_connection_request(
    db: AsyncSession,
    contact_id: UUID,
    message: str,
    ai_confidence: float,
    personalization_factors: list[str],
) -> ConnectionRequest:
    """Queue a connection request for approval."""
    import json
    req = ConnectionRequest(
        contact_id=contact_id,
        message=message,
        character_count=len(message),
        status="pending",
        ai_confidence_score=ai_confidence,
        personalization_factors=json.dumps(personalization_factors),
    )
    db.add(req)
    await db.commit()
    await db.refresh(req)
    return req


async def get_pending_approvals(db: AsyncSession) -> list[dict]:
    """Get all connection requests awaiting user approval."""
    result = await db.execute(
        select(ConnectionRequest, Contact)
        .join(Contact, ConnectionRequest.contact_id == Contact.id)
        .where(ConnectionRequest.status == "pending")
        .order_by(Contact.priority_score.desc())
    )
    rows = result.all()
    approvals = []
    for req, contact in rows:
        company_result = await db.execute(select(Company).where(Company.id == contact.company_id))
        company = company_result.scalar_one_or_none()
        approvals.append({
            "request_id": str(req.id),
            "contact": {
                "id": str(contact.id),
                "name": contact.full_name,
                "role": contact.role,
                "company": company.name if company else "",
                "linkedin_url": contact.linkedin_url,
                "priority_score": contact.priority_score,
                "is_rutgers_alum": contact.is_rutgers_alum,
                "is_recruiter": contact.is_recruiter,
            },
            "note": req.message,
            "character_count": req.character_count,
            "confidence_score": req.ai_confidence_score,
            "created_at": req.created_at.isoformat(),
        })
    return approvals


async def approve_connection_request(db: AsyncSession, request_id: UUID) -> ConnectionRequest:
    """Mark a request as approved (ready to send via Playwright)."""
    result = await db.execute(select(ConnectionRequest).where(ConnectionRequest.id == request_id))
    req = result.scalar_one_or_none()
    if not req:
        raise ValueError(f"Request {request_id} not found")
    req.status = "approved"
    await db.commit()
    return req


async def reject_connection_request(db: AsyncSession, request_id: UUID) -> ConnectionRequest:
    """Mark a request as rejected by user."""
    result = await db.execute(select(ConnectionRequest).where(ConnectionRequest.id == request_id))
    req = result.scalar_one_or_none()
    if not req:
        raise ValueError(f"Request {request_id} not found")
    req.status = "rejected_by_user"
    await db.commit()
    return req


async def get_daily_connection_count(db: AsyncSession) -> int:
    """Count connections sent today."""
    from datetime import datetime, timezone
    from sqlalchemy import func
    today_start = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
    result = await db.execute(
        select(func.count(ConnectionRequest.id))
        .where(
            and_(
                ConnectionRequest.status == "sent",
                ConnectionRequest.sent_at >= today_start,
            )
        )
    )
    return result.scalar_one() or 0
