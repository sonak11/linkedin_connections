"""Analytics service — computes dashboard statistics."""
from datetime import datetime, timedelta
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_

from app.models.application import Application
from app.models.contact import Contact
from app.models.connection_request import ConnectionRequest
from app.models.message import Message
from app.models.job_listing import JobListing
from app.models.follow_up import FollowUp
from app.schemas.analytics import DashboardStats


async def compute_dashboard_stats(db: AsyncSession) -> DashboardStats:
    now = datetime.utcnow()
    today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
    week_start = today_start - timedelta(days=7)

    # Applications
    apps_result = await db.execute(select(Application))
    all_apps = list(apps_result.scalars().all())
    total_applications = len(all_apps)

    apps_by_status: dict[str, int] = {}
    for app in all_apps:
        apps_by_status[app.status] = apps_by_status.get(app.status, 0) + 1

    # Active networking contacts (connected, not yet applied)
    active_networking = await db.execute(
        select(func.count(Contact.id)).where(Contact.connection_status == "connected")
    )
    active_networking_count = active_networking.scalar_one() or 0

    # Connection requests
    sent_result = await db.execute(
        select(func.count(ConnectionRequest.id)).where(ConnectionRequest.status == "sent")
    )
    total_sent = sent_result.scalar_one() or 0

    accepted_result = await db.execute(
        select(func.count(ConnectionRequest.id)).where(ConnectionRequest.status == "accepted")
    )
    total_accepted = accepted_result.scalar_one() or 0

    acceptance_rate = (total_accepted / total_sent * 100) if total_sent > 0 else 0.0

    # Messages
    msgs_sent_result = await db.execute(
        select(func.count(Message.id)).where(Message.direction == "sent")
    )
    total_messages_sent = msgs_sent_result.scalar_one() or 0

    msgs_received_result = await db.execute(
        select(func.count(Message.id)).where(Message.direction == "received")
    )
    total_responses = msgs_received_result.scalar_one() or 0

    response_rate = (total_responses / total_messages_sent * 100) if total_messages_sent > 0 else 0.0

    # Referrals
    referrals_requested = apps_by_status.get("referral_requested", 0) + apps_by_status.get("referral_received", 0)
    referrals_received = apps_by_status.get("referral_received", 0)

    # Interviews
    interviews = apps_by_status.get("interview", 0) + apps_by_status.get("offer", 0)
    applied = (
        apps_by_status.get("applied", 0)
        + apps_by_status.get("oa_received", 0)
        + apps_by_status.get("interview", 0)
        + apps_by_status.get("offer", 0)
        + apps_by_status.get("rejected", 0)
    )
    interview_conversion = (interviews / applied * 100) if applied > 0 else 0.0

    offers = apps_by_status.get("offer", 0)
    offer_conversion = (offers / interviews * 100) if interviews > 0 else 0.0

    # Jobs discovered
    jobs_today_result = await db.execute(
        select(func.count(JobListing.id)).where(JobListing.discovered_at >= today_start)
    )
    jobs_today = jobs_today_result.scalar_one() or 0

    jobs_week_result = await db.execute(
        select(func.count(JobListing.id)).where(JobListing.discovered_at >= week_start)
    )
    jobs_week = jobs_week_result.scalar_one() or 0

    high_match_result = await db.execute(
        select(func.count(JobListing.id)).where(
            and_(JobListing.match_score >= 80, JobListing.is_active == True)
        )
    )
    high_match = high_match_result.scalar_one() or 0

    # Pending follow-ups
    pending_fus_result = await db.execute(
        select(func.count(FollowUp.id)).where(
            and_(
                FollowUp.status.in_(["scheduled", "draft"]),
                FollowUp.scheduled_date <= now,
            )
        )
    )
    pending_follow_ups = pending_fus_result.scalar_one() or 0

    # Connections sent today
    connections_today_result = await db.execute(
        select(func.count(ConnectionRequest.id)).where(
            and_(
                ConnectionRequest.status.in_(["sent", "accepted"]),
                ConnectionRequest.sent_at >= today_start,
            )
        )
    )
    connections_today = connections_today_result.scalar_one() or 0

    return DashboardStats(
        total_applications=total_applications,
        applications_by_status=apps_by_status,
        active_networking_contacts=active_networking_count,
        total_connections_sent=total_sent,
        total_connections_accepted=total_accepted,
        connection_acceptance_rate=round(acceptance_rate, 1),
        total_messages_sent=total_messages_sent,
        total_responses_received=total_responses,
        response_rate=round(response_rate, 1),
        referrals_requested=referrals_requested,
        referrals_received=referrals_received,
        interviews_scheduled=interviews,
        offers_received=offers,
        interview_conversion_rate=round(interview_conversion, 1),
        offer_conversion_rate=round(offer_conversion, 1),
        jobs_discovered_today=jobs_today,
        jobs_discovered_week=jobs_week,
        high_match_jobs=high_match,
        pending_follow_ups=pending_follow_ups,
        connections_sent_today=connections_today,
    )


async def get_weekly_trend(db: AsyncSession) -> list[dict]:
    """Return daily activity counts for the past 7 days."""
    trend = []
    for i in range(6, -1, -1):
        day_start = (datetime.utcnow() - timedelta(days=i)).replace(
            hour=0, minute=0, second=0, microsecond=0
        )
        day_end = day_start + timedelta(days=1)

        conns = await db.execute(
            select(func.count(ConnectionRequest.id)).where(
                and_(ConnectionRequest.sent_at >= day_start, ConnectionRequest.sent_at < day_end)
            )
        )
        msgs = await db.execute(
            select(func.count(Message.id)).where(
                and_(
                    Message.direction == "sent",
                    Message.sent_at >= day_start,
                    Message.sent_at < day_end,
                )
            )
        )
        apps = await db.execute(
            select(func.count(Application.id)).where(
                and_(Application.created_at >= day_start, Application.created_at < day_end)
            )
        )
        responses = await db.execute(
            select(func.count(Message.id)).where(
                and_(
                    Message.direction == "received",
                    Message.sent_at >= day_start,
                    Message.sent_at < day_end,
                )
            )
        )

        trend.append({
            "date": day_start.strftime("%Y-%m-%d"),
            "connections_sent": conns.scalar_one() or 0,
            "messages_sent": msgs.scalar_one() or 0,
            "applications_submitted": apps.scalar_one() or 0,
            "responses_received": responses.scalar_one() or 0,
        })
    return trend
