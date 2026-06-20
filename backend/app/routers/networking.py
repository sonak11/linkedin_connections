from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.database import get_db
from app.models.contact import Contact
from app.models.company import Company
from app.schemas.contact import (
    ContactCreate,
    ContactRead,
    ContactUpdate,
    ConnectionRequestCreate,
    ConnectionRequestRead,
    ProspectScore,
)
from app.services import networking_agent
from app.services.ai_service import generate_connection_note, score_prospect

router = APIRouter(prefix="/networking", tags=["networking"])


@router.get("/prospects", response_model=list[dict])
async def get_prospects(
    company_id: UUID | None = None,
    limit: int = 20,
    db: AsyncSession = Depends(get_db),
):
    """Return top-scored prospects with generated connection notes."""
    prospects = await networking_agent.get_top_prospects(db, company_id, limit)
    return [p.model_dump() for p in prospects]


@router.post("/contacts", response_model=ContactRead)
async def create_contact(contact: ContactCreate, db: AsyncSession = Depends(get_db)):
    """Manually add a contact."""
    new_contact = await networking_agent.upsert_contact(db, contact.model_dump())
    return ContactRead.model_validate(new_contact)


@router.get("/contacts", response_model=list[dict])
async def list_contacts(
    company_id: UUID | None = None,
    status: str | None = None,
    is_recruiter: bool | None = None,
    is_rutgers_alum: bool | None = None,
    limit: int = 100,
    db: AsyncSession = Depends(get_db),
):
    """List all contacts with optional filters."""
    query = (
        select(Contact, Company)
        .join(Company, Contact.company_id == Company.id)
        .order_by(Contact.priority_score.desc())
        .limit(limit)
    )
    if company_id:
        query = query.where(Contact.company_id == company_id)
    if status:
        query = query.where(Contact.connection_status == status)
    if is_recruiter is not None:
        query = query.where(Contact.is_recruiter == is_recruiter)
    if is_rutgers_alum is not None:
        query = query.where(Contact.is_rutgers_alum == is_rutgers_alum)

    result = await db.execute(query)
    rows = result.all()
    return [
        {
            **ContactRead.model_validate(c).model_dump(),
            "company_name": co.name,
        }
        for c, co in rows
    ]


@router.get("/contacts/{contact_id}", response_model=dict)
async def get_contact(contact_id: UUID, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Contact).where(Contact.id == contact_id))
    contact = result.scalar_one_or_none()
    if not contact:
        raise HTTPException(status_code=404, detail="Contact not found")
    return ContactRead.model_validate(contact).model_dump()


@router.patch("/contacts/{contact_id}", response_model=ContactRead)
async def update_contact(
    contact_id: UUID,
    updates: ContactUpdate,
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Contact).where(Contact.id == contact_id))
    contact = result.scalar_one_or_none()
    if not contact:
        raise HTTPException(status_code=404, detail="Contact not found")
    for field, value in updates.model_dump(exclude_none=True).items():
        setattr(contact, field, value)
    await db.commit()
    await db.refresh(contact)
    return ContactRead.model_validate(contact)


@router.post("/connection-requests", response_model=dict)
async def queue_connection_request(
    payload: ConnectionRequestCreate,
    db: AsyncSession = Depends(get_db),
):
    """Queue a connection request for human approval."""
    req = await networking_agent.create_connection_request(
        db=db,
        contact_id=payload.contact_id,
        message=payload.message,
        ai_confidence=payload.ai_confidence_score or 0.0,
        personalization_factors=[],
    )
    return {"id": str(req.id), "status": req.status}


@router.get("/connection-requests/pending")
async def get_pending_requests(db: AsyncSession = Depends(get_db)):
    """Return all requests awaiting human approval."""
    return await networking_agent.get_pending_approvals(db)


@router.post("/connection-requests/{request_id}/approve")
async def approve_request(request_id: UUID, db: AsyncSession = Depends(get_db)):
    req = await networking_agent.approve_connection_request(db, request_id)
    return {"id": str(req.id), "status": req.status}


@router.post("/connection-requests/{request_id}/reject")
async def reject_request(request_id: UUID, db: AsyncSession = Depends(get_db)):
    req = await networking_agent.reject_connection_request(db, request_id)
    return {"id": str(req.id), "status": req.status}


@router.post("/generate-note")
async def generate_note(
    contact_id: UUID,
    db: AsyncSession = Depends(get_db),
):
    """Generate a fresh AI connection note for a contact."""
    result = await db.execute(select(Contact).where(Contact.id == contact_id))
    contact = result.scalar_one_or_none()
    if not contact:
        raise HTTPException(status_code=404, detail="Contact not found")

    company_result = await db.execute(select(Company).where(Company.id == contact.company_id))
    company = company_result.scalar_one_or_none()

    note_data = await generate_connection_note(
        contact_name=contact.full_name,
        contact_role=contact.role or "",
        contact_company=company.name if company else "",
        contact_university=contact.university,
        contact_headline=contact.profile_headline,
        contact_recent_post=contact.last_post_content,
        is_rutgers_alum=contact.is_rutgers_alum,
        is_recruiter=contact.is_recruiter,
    )
    return note_data


@router.post("/automation/send-approved")
async def send_approved_connections(
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
):
    """Trigger Playwright to send all approved connection requests."""
    from app.automation.linkedin_automation import LinkedInAutomation
    automation = LinkedInAutomation(db)
    background_tasks.add_task(automation.process_approved_requests)
    return {"status": "started", "message": "Sending approved requests in background"}
