"""Internship Discovery Agent — searches job boards and career pages daily."""
import asyncio
import json
from datetime import datetime
from uuid import UUID
import httpx
from bs4 import BeautifulSoup
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from loguru import logger

from app.models.company import Company
from app.models.job_listing import JobListing
from app.services.ai_service import score_job_match, score_job_match_free

TARGET_COMPANIES = [
    {"name": "Morgan Stanley", "domain": "morganstanley.com", "careers_url": "https://careers.morganstanley.com"},
    {"name": "Goldman Sachs", "domain": "goldmansachs.com", "careers_url": "https://www.goldmansachs.com/careers"},
    {"name": "JPMorgan Chase", "domain": "jpmorgan.com", "careers_url": "https://careers.jpmorgan.com"},
    {"name": "Bank of America", "domain": "bankofamerica.com", "careers_url": "https://careers.bankofamerica.com"},
    {"name": "Capital One", "domain": "capitalone.com", "careers_url": "https://www.capitalone.com/careers"},
    {"name": "Microsoft", "domain": "microsoft.com", "careers_url": "https://careers.microsoft.com"},
    {"name": "Google", "domain": "google.com", "careers_url": "https://careers.google.com"},
    {"name": "Meta", "domain": "meta.com", "careers_url": "https://www.metacareers.com"},
    {"name": "Nvidia", "domain": "nvidia.com", "careers_url": "https://www.nvidia.com/en-us/about-nvidia/careers"},
    {"name": "Databricks", "domain": "databricks.com", "careers_url": "https://www.databricks.com/company/careers"},
    {"name": "Snowflake", "domain": "snowflake.com", "careers_url": "https://careers.snowflake.com"},
    {"name": "Palantir", "domain": "palantir.com", "careers_url": "https://www.palantir.com/careers"},
    {"name": "OpenAI", "domain": "openai.com", "careers_url": "https://openai.com/careers"},
    {"name": "Anthropic", "domain": "anthropic.com", "careers_url": "https://www.anthropic.com/careers"},
    {"name": "Scale AI", "domain": "scale.com", "careers_url": "https://scale.com/careers"},
    {"name": "Stripe", "domain": "stripe.com", "careers_url": "https://stripe.com/jobs"},
    {"name": "Bloomberg", "domain": "bloomberg.com", "careers_url": "https://careers.bloomberg.com"},
    {"name": "Jane Street", "domain": "janestreet.com", "careers_url": "https://www.janestreet.com/join-jane-street"},
    {"name": "Citadel", "domain": "citadel.com", "careers_url": "https://www.citadel.com/careers"},
    {"name": "Two Sigma", "domain": "twosigma.com", "careers_url": "https://careers.twosigma.com"},
    {"name": "Hudson River Trading", "domain": "hudsonrivertrading.com", "careers_url": "https://www.hudsonrivertrading.com/careers"},
]

TARGET_KEYWORDS = [
    "machine learning intern",
    "AI intern",
    "data science intern",
    "software engineer intern",
    "technology analyst intern",
    "quantitative technology intern",
    "ML engineer intern",
    "summer 2027",
    "summer analyst",
]

ROLE_TYPE_MAP = {
    "machine learning": "ML",
    "ml engineer": "ML",
    "ai engineer": "AI",
    "artificial intelligence": "AI",
    "data science": "DS",
    "data scientist": "DS",
    "software engineer": "SWE",
    "software development": "SWE",
    "technology analyst": "TA",
    "tech analyst": "TA",
    "quantitative technology": "QT",
    "quant tech": "QT",
}


def classify_role_type(title: str) -> str:
    title_lower = title.lower()
    for keyword, role_type in ROLE_TYPE_MAP.items():
        if keyword in title_lower:
            return role_type
    return "SWE"


class DiscoveryAgent:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def ensure_companies_exist(self) -> dict[str, UUID]:
        """Upsert target companies, return name->id mapping."""
        company_ids = {}
        for co in TARGET_COMPANIES:
            result = await self.db.execute(select(Company).where(Company.name == co["name"]))
            existing = result.scalar_one_or_none()
            if existing:
                company_ids[co["name"]] = existing.id
            else:
                company = Company(
                    name=co["name"],
                    domain=co["domain"],
                    careers_url=co["careers_url"],
                    is_target=True,
                    priority_score=80,
                )
                self.db.add(company)
                await self.db.flush()
                company_ids[co["name"]] = company.id
        await self.db.commit()
        return company_ids

    async def search_greenhouse_jobs(self, company_name: str, greenhouse_board_token: str) -> list[dict]:
        """Fetch jobs from Greenhouse API (no auth required for public boards)."""
        url = f"https://boards-api.greenhouse.io/v1/boards/{greenhouse_board_token}/jobs?content=true"
        jobs = []
        try:
            async with httpx.AsyncClient(timeout=15) as client:
                resp = await client.get(url)
                if resp.status_code == 200:
                    data = resp.json()
                    for job in data.get("jobs", []):
                        title = job.get("title", "")
                        if any(kw.lower() in title.lower() for kw in TARGET_KEYWORDS):
                            jobs.append({
                                "title": title,
                                "location": job.get("location", {}).get("name", ""),
                                "application_url": job.get("absolute_url", ""),
                                "source": "Greenhouse",
                                "raw_description": job.get("content", ""),
                            })
        except Exception as e:
            logger.warning(f"Greenhouse fetch failed for {company_name}: {e}")
        return jobs

    async def search_lever_jobs(self, company_name: str, lever_company_id: str) -> list[dict]:
        """Fetch jobs from Lever API."""
        url = f"https://api.lever.co/v0/postings/{lever_company_id}?mode=json"
        jobs = []
        try:
            async with httpx.AsyncClient(timeout=15) as client:
                resp = await client.get(url)
                if resp.status_code == 200:
                    data = resp.json()
                    for job in data:
                        title = job.get("text", "")
                        if any(kw.lower() in title.lower() for kw in TARGET_KEYWORDS):
                            jobs.append({
                                "title": title,
                                "location": job.get("categories", {}).get("location", ""),
                                "application_url": job.get("hostedUrl", ""),
                                "source": "Lever",
                                "raw_description": job.get("description", ""),
                            })
        except Exception as e:
            logger.warning(f"Lever fetch failed for {company_name}: {e}")
        return jobs

    async def discover_and_store_jobs(self) -> dict:
        """Main discovery run — searches all sources and stores new listings."""
        company_ids = await self.ensure_companies_exist()
        total_new = 0
        total_flagged = 0
        results_by_company = {}

        # Greenhouse board tokens for target companies
        greenhouse_boards = {
            "Databricks": "databricks",
            "Snowflake": "snowflake",
            "Scale AI": "scaleai",
            "Stripe": "stripe",
            "Palantir": "palantir",
        }

        lever_boards = {
            "Anthropic": "anthropic",
            "OpenAI": "openai",
        }

        for company_name, gh_token in greenhouse_boards.items():
            if company_name not in company_ids:
                continue
            jobs = await self.search_greenhouse_jobs(company_name, gh_token)
            new_count = await self._store_jobs(jobs, company_ids[company_name], company_name)
            results_by_company[company_name] = new_count
            total_new += new_count
            await asyncio.sleep(1)

        for company_name, lever_id in lever_boards.items():
            if company_name not in company_ids:
                continue
            jobs = await self.search_lever_jobs(company_name, lever_id)
            new_count = await self._store_jobs(jobs, company_ids[company_name], company_name)
            results_by_company[company_name] = new_count
            total_new += new_count
            await asyncio.sleep(1)

        logger.info(f"Discovery complete: {total_new} new listings found")
        return {
            "total_new": total_new,
            "total_flagged": total_flagged,
            "by_company": results_by_company,
            "run_at": datetime.utcnow().isoformat(),
        }

    async def _store_jobs(self, jobs: list[dict], company_id: UUID, company_name: str) -> int:
        """Store new job listings, skip duplicates, run AI match scoring."""
        new_count = 0
        for job in jobs:
            # Skip if already exists (by URL)
            if job.get("application_url"):
                existing = await self.db.execute(
                    select(JobListing).where(JobListing.application_url == job["application_url"])
                )
                if existing.scalar_one_or_none():
                    continue

            # Match scoring — keyword-based (free) with optional Claude upgrade
            match_data = {}
            try:
                match_data = await score_job_match(
                    job["title"], job.get("raw_description", ""), company_name
                )
            except Exception as e:
                logger.warning(f"Match scoring failed, using keyword fallback: {e}")
                match_data = score_job_match_free(
                    job["title"], job.get("raw_description", ""), company_name
                )

            listing = JobListing(
                company_id=company_id,
                title=job["title"],
                location=job.get("location"),
                role_type=classify_role_type(job["title"]),
                application_url=job.get("application_url"),
                source=job.get("source"),
                raw_description=job.get("raw_description"),
                match_score=match_data.get("match_score"),
                match_reasons=json.dumps(match_data.get("match_reasons", [])),
                is_flagged=match_data.get("match_score", 0) >= 80,
            )
            self.db.add(listing)
            new_count += 1

        await self.db.commit()
        return new_count

    async def get_flagged_jobs(self) -> list[JobListing]:
        """Return high-match jobs for immediate review."""
        result = await self.db.execute(
            select(JobListing)
            .where(JobListing.is_flagged == True, JobListing.is_active == True)
            .order_by(JobListing.match_score.desc())
        )
        return list(result.scalars().all())
