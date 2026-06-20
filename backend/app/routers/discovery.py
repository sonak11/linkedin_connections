from uuid import UUID
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_

from app.database import get_db
from app.models.job_listing import JobListing
from app.models.company import Company
from app.schemas.application import JobListingRead, JobListingCreate
from app.services.discovery_agent import DiscoveryAgent

router = APIRouter(prefix="/discovery", tags=["discovery"])


@router.post("/run")
async def run_discovery(db: AsyncSession = Depends(get_db)):
    """Trigger a full discovery run across all job sources."""
    agent = DiscoveryAgent(db)
    result = await agent.discover_and_store_jobs()
    return result


@router.get("/jobs", response_model=list[dict])
async def list_jobs(
    active_only: bool = True,
    flagged_only: bool = False,
    role_type: str | None = None,
    min_match_score: float | None = None,
    company_id: UUID | None = None,
    limit: int = Query(50, le=200),
    offset: int = 0,
    db: AsyncSession = Depends(get_db),
):
    """List discovered job listings with filters."""
    query = (
        select(JobListing, Company)
        .join(Company, JobListing.company_id == Company.id)
        .order_by(JobListing.match_score.desc().nullslast(), JobListing.discovered_at.desc())
        .limit(limit)
        .offset(offset)
    )
    conditions = []
    if active_only:
        conditions.append(JobListing.is_active == True)
    if flagged_only:
        conditions.append(JobListing.is_flagged == True)
    if role_type:
        conditions.append(JobListing.role_type == role_type)
    if min_match_score is not None:
        conditions.append(JobListing.match_score >= min_match_score)
    if company_id:
        conditions.append(JobListing.company_id == company_id)
    if conditions:
        query = query.where(and_(*conditions))

    result = await db.execute(query)
    rows = result.all()

    return [
        {
            "id": str(job.id),
            "company": {"id": str(co.id), "name": co.name},
            "title": job.title,
            "location": job.location,
            "remote_type": job.remote_type,
            "role_type": job.role_type,
            "sponsorship_available": job.sponsorship_available,
            "application_url": job.application_url,
            "deadline": job.deadline.isoformat() if job.deadline else None,
            "source": job.source,
            "match_score": job.match_score,
            "is_flagged": job.is_flagged,
            "discovered_at": job.discovered_at.isoformat(),
        }
        for job, co in rows
    ]


@router.get("/jobs/flagged")
async def get_flagged_jobs(db: AsyncSession = Depends(get_db)):
    """Return high-match jobs requiring immediate attention."""
    agent = DiscoveryAgent(db)
    jobs = await agent.get_flagged_jobs()
    return [
        {
            "id": str(j.id),
            "title": j.title,
            "match_score": j.match_score,
            "application_url": j.application_url,
        }
        for j in jobs
    ]


@router.patch("/jobs/{job_id}/dismiss")
async def dismiss_job(job_id: UUID, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(JobListing).where(JobListing.id == job_id))
    job = result.scalar_one_or_none()
    if not job:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="Job not found")
    job.is_active = False
    await db.commit()
    return {"status": "dismissed"}


@router.patch("/jobs/{job_id}/flag")
async def flag_job(job_id: UUID, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(JobListing).where(JobListing.id == job_id))
    job = result.scalar_one_or_none()
    if not job:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="Job not found")
    job.is_flagged = not job.is_flagged
    await db.commit()
    return {"is_flagged": job.is_flagged}
