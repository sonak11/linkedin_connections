from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from loguru import logger

from app.config import settings
from app.database import create_tables, AsyncSessionLocal
from app.routers import companies, discovery, networking, applications, follow_ups, analytics


scheduler = AsyncIOScheduler()


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info(f"Starting {settings.APP_NAME} v{settings.APP_VERSION}")
    await create_tables()

    # Schedule daily jobs
    scheduler.add_job(
        _run_daily_discovery,
        "cron",
        hour=8,
        minute=0,
        id="daily_discovery",
        replace_existing=True,
    )
    scheduler.add_job(
        _run_daily_follow_ups,
        "cron",
        hour=9,
        minute=0,
        id="daily_follow_ups",
        replace_existing=True,
    )
    scheduler.start()
    logger.info("Scheduler started")

    yield

    scheduler.shutdown()
    logger.info("Scheduler stopped")


async def _run_daily_discovery():
    async with AsyncSessionLocal() as db:
        from app.services.discovery_agent import DiscoveryAgent
        agent = DiscoveryAgent(db)
        result = await agent.discover_and_store_jobs()
        logger.info(f"Daily discovery complete: {result}")


async def _run_daily_follow_ups():
    async with AsyncSessionLocal() as db:
        from app.services.follow_up_agent import generate_drafts_for_due_follow_ups
        updated = await generate_drafts_for_due_follow_ups(db)
        logger.info(f"Daily follow-up drafts generated: {len(updated)}")


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    docs_url="/api/docs",
    redoc_url="/api/redoc",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "https://*.vercel.app"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(companies.router, prefix=settings.API_PREFIX)
app.include_router(discovery.router, prefix=settings.API_PREFIX)
app.include_router(networking.router, prefix=settings.API_PREFIX)
app.include_router(applications.router, prefix=settings.API_PREFIX)
app.include_router(follow_ups.router, prefix=settings.API_PREFIX)
app.include_router(analytics.router, prefix=settings.API_PREFIX)


@app.get("/health")
async def health():
    return {"status": "ok", "version": settings.APP_VERSION}


@app.get(settings.API_PREFIX)
async def api_root():
    return {
        "name": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "docs": "/api/docs",
    }
