from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.services.analytics_service import compute_dashboard_stats, get_weekly_trend
from app.schemas.analytics import DashboardStats

router = APIRouter(prefix="/analytics", tags=["analytics"])


@router.get("/dashboard", response_model=DashboardStats)
async def get_dashboard_stats(db: AsyncSession = Depends(get_db)):
    """Return all dashboard KPIs."""
    return await compute_dashboard_stats(db)


@router.get("/weekly-trend")
async def get_trend(db: AsyncSession = Depends(get_db)):
    """Return 7-day activity trend."""
    return await get_weekly_trend(db)


@router.get("/funnel")
async def get_conversion_funnel(db: AsyncSession = Depends(get_db)):
    """Return application conversion funnel data."""
    stats = await compute_dashboard_stats(db)
    status_map = stats.applications_by_status
    return {
        "funnel": [
            {"stage": "Interested", "count": status_map.get("interested", 0)},
            {"stage": "Networking", "count": status_map.get("networking", 0)},
            {"stage": "Applied", "count": status_map.get("applied", 0)},
            {"stage": "OA / Screen", "count": status_map.get("oa_received", 0)},
            {"stage": "Interview", "count": status_map.get("interview", 0)},
            {"stage": "Offer", "count": status_map.get("offer", 0)},
        ],
        "rejection_rate": (
            status_map.get("rejected", 0) / max(sum(status_map.values()), 1) * 100
        ),
    }
