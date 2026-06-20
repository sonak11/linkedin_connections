"""Seed script — inserts all 21 target companies into the database."""
import asyncio
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "backend"))

from app.database import AsyncSessionLocal, create_tables
from app.models.company import Company
from sqlalchemy import select


TARGET_COMPANIES = [
    {"name": "Morgan Stanley", "domain": "morganstanley.com", "industry": "Finance", "priority_score": 95},
    {"name": "Goldman Sachs", "domain": "goldmansachs.com", "industry": "Finance", "priority_score": 95},
    {"name": "JPMorgan Chase", "domain": "jpmorgan.com", "industry": "Finance", "priority_score": 90},
    {"name": "Bank of America", "domain": "bankofamerica.com", "industry": "Finance", "priority_score": 85},
    {"name": "Capital One", "domain": "capitalone.com", "industry": "Finance/Tech", "priority_score": 85},
    {"name": "Microsoft", "domain": "microsoft.com", "industry": "Technology", "priority_score": 95},
    {"name": "Google", "domain": "google.com", "industry": "Technology", "priority_score": 95},
    {"name": "Meta", "domain": "meta.com", "industry": "Technology", "priority_score": 90},
    {"name": "Nvidia", "domain": "nvidia.com", "industry": "Technology/AI", "priority_score": 90},
    {"name": "Databricks", "domain": "databricks.com", "industry": "Data/AI", "priority_score": 88},
    {"name": "Snowflake", "domain": "snowflake.com", "industry": "Data/Cloud", "priority_score": 85},
    {"name": "Palantir", "domain": "palantir.com", "industry": "Data/AI", "priority_score": 88},
    {"name": "OpenAI", "domain": "openai.com", "industry": "AI", "priority_score": 92},
    {"name": "Anthropic", "domain": "anthropic.com", "industry": "AI", "priority_score": 92},
    {"name": "Scale AI", "domain": "scale.com", "industry": "AI/Data", "priority_score": 85},
    {"name": "Stripe", "domain": "stripe.com", "industry": "Fintech", "priority_score": 87},
    {"name": "Bloomberg", "domain": "bloomberg.com", "industry": "Finance/Tech", "priority_score": 88},
    {"name": "Jane Street", "domain": "janestreet.com", "industry": "Quant Finance", "priority_score": 90},
    {"name": "Citadel", "domain": "citadel.com", "industry": "Quant Finance", "priority_score": 90},
    {"name": "Two Sigma", "domain": "twosigma.com", "industry": "Quant Finance", "priority_score": 88},
    {"name": "Hudson River Trading", "domain": "hudsonrivertrading.com", "industry": "Quant Finance", "priority_score": 87},
]


async def seed():
    await create_tables()
    async with AsyncSessionLocal() as db:
        inserted = 0
        for co_data in TARGET_COMPANIES:
            existing = await db.execute(select(Company).where(Company.name == co_data["name"]))
            if existing.scalar_one_or_none():
                print(f"  skip: {co_data['name']} (already exists)")
                continue
            company = Company(**co_data, is_target=True)
            db.add(company)
            inserted += 1
            print(f"  added: {co_data['name']}")
        await db.commit()
        print(f"\nSeeded {inserted} companies.")


if __name__ == "__main__":
    asyncio.run(seed())
