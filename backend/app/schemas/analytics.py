from pydantic import BaseModel


class DashboardStats(BaseModel):
    total_applications: int
    applications_by_status: dict[str, int]
    active_networking_contacts: int
    total_connections_sent: int
    total_connections_accepted: int
    connection_acceptance_rate: float
    total_messages_sent: int
    total_responses_received: int
    response_rate: float
    referrals_requested: int
    referrals_received: int
    interviews_scheduled: int
    offers_received: int
    interview_conversion_rate: float
    offer_conversion_rate: float
    jobs_discovered_today: int
    jobs_discovered_week: int
    high_match_jobs: int
    pending_follow_ups: int
    connections_sent_today: int


class AnalyticsSummary(BaseModel):
    period: str
    stats: DashboardStats
    top_companies: list[dict]
    recent_activity: list[dict]
    weekly_trend: list[dict]


class ConversionFunnel(BaseModel):
    interested: int
    networking: int
    applied: int
    oa_received: int
    interview: int
    offer: int


class WeeklyActivity(BaseModel):
    date: str
    connections_sent: int
    messages_sent: int
    applications_submitted: int
    responses_received: int
