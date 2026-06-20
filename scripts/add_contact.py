"""CLI tool to manually add a LinkedIn contact for a company."""
import asyncio
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "backend"))

from app.database import AsyncSessionLocal, create_tables
from app.models.company import Company
from app.services.networking_agent import upsert_contact
from app.services.ai_service import score_prospect
from sqlalchemy import select


async def add_contact():
    await create_tables()
    async with AsyncSessionLocal() as db:
        print("=== Add LinkedIn Contact ===\n")

        company_name = input("Company name: ").strip()
        result = await db.execute(select(Company).where(Company.name.ilike(f"%{company_name}%")))
        company = result.scalar_one_or_none()
        if not company:
            print(f"Company '{company_name}' not found. Run seed_companies.py first.")
            return

        full_name = input("Full name: ").strip()
        role = input("Role/Title: ").strip()
        linkedin_url = input("LinkedIn URL: ").strip()
        is_rutgers = input("Rutgers alum? (y/n): ").strip().lower() == "y"
        is_recruiter = input("Recruiter/TA? (y/n): ").strip().lower() == "y"
        is_em = input("Engineering Manager? (y/n): ").strip().lower() == "y"
        ai_ml = input("AI/ML team? (y/n): ").strip().lower() == "y"
        headline = input("Profile headline (optional): ").strip() or None

        contact_data = {
            "company_id": company.id,
            "full_name": full_name,
            "role": role,
            "linkedin_url": linkedin_url or None,
            "is_rutgers_alum": is_rutgers,
            "is_recruiter": is_recruiter,
            "is_engineering_manager": is_em,
            "ai_ml_team": ai_ml,
            "profile_headline": headline,
        }

        contact = await upsert_contact(db, contact_data)
        print(f"\nContact added: {contact.full_name} (score: {contact.priority_score})")


if __name__ == "__main__":
    asyncio.run(add_contact())
