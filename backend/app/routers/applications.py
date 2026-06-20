from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.database import get_db
from app.models.application import Application, APPLICATION_STATUSES
from app.models.company import Company
from app.models.contact import Contact
from app.schemas.application import ApplicationCreate, ApplicationRead, ApplicationUpdate
from app.services.ai_service import generate_company_research

router = APIRouter(prefix="/applications", tags=["applications"])


@router.post("/", response_model=dict)
async def create_application(
    payload: ApplicationCreate,
    db: AsyncSession = Depends(get_db),
):
    app = Application(**payload.model_dump())
    db.add(app)
    await db.commit()
    await db.refresh(app)
    return {"id": str(app.id), "status": app.status}


@router.get("/", response_model=list[dict])
async def list_applications(
    status: str | None = None,
    role_type: str | None = None,
    limit: int = Query(100, le=500),
    db: AsyncSession = Depends(get_db),
):
    query = (
        select(Application, Company)
        .join(Company, Application.company_id == Company.id)
        .order_by(Application.updated_at.desc())
        .limit(limit)
    )
    if status:
        query = query.where(Application.status == status)
    if role_type:
        query = query.where(Application.role_type == role_type)

    result = await db.execute(query)
    rows = result.all()

    output = []
    for app, co in rows:
        recruiter_name = None
        referral_name = None
        if app.recruiter_contact_id:
            rc = await db.execute(select(Contact).where(Contact.id == app.recruiter_contact_id))
            rc_contact = rc.scalar_one_or_none()
            recruiter_name = rc_contact.full_name if rc_contact else None
        if app.referral_contact_id:
            rf = await db.execute(select(Contact).where(Contact.id == app.referral_contact_id))
            rf_contact = rf.scalar_one_or_none()
            referral_name = rf_contact.full_name if rf_contact else None

        output.append({
            "id": str(app.id),
            "company": {"id": str(co.id), "name": co.name},
            "role": app.role,
            "role_type": app.role_type,
            "status": app.status,
            "applied_date": app.applied_date.isoformat() if app.applied_date else None,
            "interview_date": app.interview_date.isoformat() if app.interview_date else None,
            "recruiter_name": recruiter_name,
            "referral_name": referral_name,
            "referral_used": app.referral_used,
            "notes": app.notes,
            "created_at": app.created_at.isoformat(),
            "updated_at": app.updated_at.isoformat(),
        })
    return output


@router.get("/{application_id}", response_model=dict)
async def get_application(application_id: UUID, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Application).where(Application.id == application_id))
    app = result.scalar_one_or_none()
    if not app:
        raise HTTPException(status_code=404, detail="Application not found")
    return ApplicationRead.model_validate(app).model_dump()


@router.patch("/{application_id}", response_model=dict)
async def update_application(
    application_id: UUID,
    updates: ApplicationUpdate,
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Application).where(Application.id == application_id))
    app = result.scalar_one_or_none()
    if not app:
        raise HTTPException(status_code=404, detail="Application not found")
    for field, value in updates.model_dump(exclude_none=True).items():
        setattr(app, field, value)
    await db.commit()
    return {"id": str(app.id), "status": app.status}


@router.delete("/{application_id}")
async def delete_application(application_id: UUID, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Application).where(Application.id == application_id))
    app = result.scalar_one_or_none()
    if not app:
        raise HTTPException(status_code=404, detail="Application not found")
    await db.delete(app)
    await db.commit()
    return {"deleted": True}


@router.get("/{application_id}/research")
async def get_company_research(application_id: UUID, db: AsyncSession = Depends(get_db)):
    """Generate AI research brief for interview prep."""
    result = await db.execute(
        select(Application, Company)
        .join(Company, Application.company_id == Company.id)
        .where(Application.id == application_id)
    )
    row = result.first()
    if not row:
        raise HTTPException(status_code=404, detail="Application not found")
    app, company = row
    research = await generate_company_research(company.name, app.role)
    return research


@router.get("/statuses/list")
async def get_statuses():
    return APPLICATION_STATUSES
