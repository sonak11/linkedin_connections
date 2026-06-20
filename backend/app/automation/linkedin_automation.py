"""LinkedIn Playwright automation — sends approved connection requests."""
import asyncio
import random
from datetime import datetime
from uuid import UUID
from playwright.async_api import async_playwright, Page, Browser, BrowserContext
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from loguru import logger

from app.config import settings
from app.models.contact import Contact
from app.models.connection_request import ConnectionRequest
from app.automation.safety_manager import SafetyManager
from app.services.networking_agent import get_daily_connection_count


class LinkedInAutomation:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.safety = SafetyManager()
        self.browser: Browser | None = None
        self.context: BrowserContext | None = None
        self.page: Page | None = None
        self._logged_in = False

    async def start(self):
        """Launch browser."""
        playwright = await async_playwright().start()
        self.browser = await playwright.chromium.launch(
            headless=True,
            args=[
                "--no-sandbox",
                "--disable-setuid-sandbox",
                "--disable-blink-features=AutomationControlled",
            ],
        )
        self.context = await self.browser.new_context(
            user_agent=(
                "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/121.0.0.0 Safari/537.36"
            ),
            viewport={"width": 1366, "height": 768},
        )
        # Remove automation hints
        await self.context.add_init_script(
            "Object.defineProperty(navigator, 'webdriver', {get: () => undefined})"
        )
        self.page = await self.context.new_page()

    async def stop(self):
        if self.browser:
            await self.browser.close()

    async def login(self) -> bool:
        """Log into LinkedIn."""
        if self._logged_in:
            return True

        logger.info("Logging into LinkedIn...")
        await self.page.goto("https://www.linkedin.com/login")
        await self.safety.random_delay(2, 4)

        await self.safety.human_like_type(self.page, "#username", settings.LINKEDIN_EMAIL)
        await self.safety.random_delay(0.5, 1.0)
        await self.safety.human_like_type(self.page, "#password", settings.LINKEDIN_PASSWORD)
        await self.safety.random_delay(0.5, 1.5)

        await self.page.click("button[type='submit']")
        await self.page.wait_for_load_state("networkidle", timeout=15000)
        await self.safety.random_delay(2, 4)

        if "feed" in self.page.url or "checkpoint" not in self.page.url:
            self._logged_in = True
            logger.info("LinkedIn login successful")
            return True

        logger.error("LinkedIn login failed — check credentials or CAPTCHA")
        return False

    async def send_connection_request(
        self,
        linkedin_url: str,
        note: str,
        contact_id: UUID,
        request_id: UUID,
    ) -> bool:
        """Navigate to profile and send connection request with note."""
        if not self._logged_in:
            if not await self.login():
                return False

        daily_count = await get_daily_connection_count(self.db)
        if not await self.safety.check_daily_limit(daily_count):
            logger.warning(f"Daily limit ({settings.MAX_DAILY_CONNECTIONS}) reached")
            return False

        try:
            logger.info(f"Sending connection to {linkedin_url}")
            await self.page.goto(linkedin_url)
            await self.safety.random_delay(2, 5)
            await self.safety.human_like_scroll(self.page)

            # Find Connect button (handles "More" menu fallback)
            connect_btn = self.page.locator("button:has-text('Connect')").first
            if await connect_btn.count() == 0:
                more_btn = self.page.locator("button:has-text('More')").first
                if await more_btn.count() > 0:
                    await more_btn.click()
                    await self.safety.random_delay(0.5, 1.5)
                    connect_btn = self.page.locator("li:has-text('Connect')").first

            if await connect_btn.count() == 0:
                logger.warning(f"No Connect button found for {linkedin_url}")
                return False

            await connect_btn.click()
            await self.safety.random_delay(1, 2)

            # Click "Add a note"
            add_note_btn = self.page.locator("button:has-text('Add a note')")
            if await add_note_btn.count() > 0:
                await add_note_btn.click()
                await self.safety.random_delay(0.5, 1.5)
                await self.safety.human_like_type(self.page, "textarea[name='message']", note)
                await self.safety.random_delay(1, 2)

            # Send
            send_btn = self.page.locator("button:has-text('Send')")
            await send_btn.click()
            await self.safety.random_delay(2, 4)

            # Update DB
            await self._mark_request_sent(request_id, contact_id)
            await self.safety.record_action()
            logger.info(f"Connection request sent to {linkedin_url}")
            return True

        except Exception as e:
            logger.error(f"Failed to send connection to {linkedin_url}: {e}")
            return False

    async def _mark_request_sent(self, request_id: UUID, contact_id: UUID):
        req_result = await self.db.execute(
            select(ConnectionRequest).where(ConnectionRequest.id == request_id)
        )
        req = req_result.scalar_one_or_none()
        if req:
            req.status = "sent"
            req.sent_at = datetime.utcnow()

        contact_result = await self.db.execute(
            select(Contact).where(Contact.id == contact_id)
        )
        contact = contact_result.scalar_one_or_none()
        if contact:
            contact.connection_status = "pending"

        await self.db.commit()

    async def process_approved_requests(self) -> dict:
        """Send all approved connection requests (respecting daily limits)."""
        if not settings.LINKEDIN_EMAIL or not settings.LINKEDIN_PASSWORD:
            return {"error": "LinkedIn credentials not configured"}

        result = await self.db.execute(
            select(ConnectionRequest, Contact)
            .join(Contact, ConnectionRequest.contact_id == Contact.id)
            .where(ConnectionRequest.status == "approved")
            .order_by(Contact.priority_score.desc())
        )
        rows = result.all()

        sent = 0
        failed = 0
        skipped = 0

        await self.start()
        try:
            if not await self.login():
                return {"error": "Login failed"}

            for req, contact in rows:
                daily_count = await get_daily_connection_count(self.db)
                if not await self.safety.check_daily_limit(daily_count):
                    skipped = len(rows) - sent - failed
                    break

                if not contact.linkedin_url:
                    failed += 1
                    continue

                success = await self.send_connection_request(
                    linkedin_url=contact.linkedin_url,
                    note=req.message or "",
                    contact_id=contact.id,
                    request_id=req.id,
                )
                if success:
                    sent += 1
                else:
                    failed += 1

                # Random delay between requests
                await self.safety.random_delay(
                    settings.MIN_DELAY_SECONDS * 3,
                    settings.MAX_DELAY_SECONDS * 5,
                )

        finally:
            await self.stop()

        return {"sent": sent, "failed": failed, "skipped": skipped}

    async def scrape_company_employees(self, company_linkedin_id: str, limit: int = 25) -> list[dict]:
        """Scrape employee list from a company's LinkedIn page."""
        if not self._logged_in:
            if not await self.login():
                return []

        url = f"https://www.linkedin.com/company/{company_linkedin_id}/people/?keywords=intern+recruiter"
        await self.page.goto(url)
        await self.safety.random_delay(3, 6)
        await self.safety.human_like_scroll(self.page)

        employees = []
        cards = await self.page.query_selector_all(".org-people-profile-card")
        for card in cards[:limit]:
            try:
                name_el = await card.query_selector(".org-people-profile-card__profile-title")
                role_el = await card.query_selector(".lt-line-clamp--multi-line")
                link_el = await card.query_selector("a")

                name = (await name_el.text_content()).strip() if name_el else ""
                role = (await role_el.text_content()).strip() if role_el else ""
                href = await link_el.get_attribute("href") if link_el else ""

                if name:
                    employees.append({
                        "full_name": name,
                        "role": role,
                        "linkedin_url": f"https://www.linkedin.com{href}" if href else None,
                    })
            except Exception:
                continue

        return employees
