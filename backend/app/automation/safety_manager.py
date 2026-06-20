"""Safety manager — enforces rate limits and prevents detection."""
import asyncio
import random
from datetime import datetime
from loguru import logger

from app.config import settings


class SafetyManager:
    def __init__(self):
        self.daily_connections_sent = 0
        self.session_actions = 0
        self.last_action_at: datetime | None = None

    async def random_delay(self, min_s: float | None = None, max_s: float | None = None):
        """Random delay between actions to avoid bot detection."""
        lo = min_s or settings.MIN_DELAY_SECONDS
        hi = max_s or settings.MAX_DELAY_SECONDS
        delay = random.uniform(lo, hi)
        logger.debug(f"Waiting {delay:.1f}s...")
        await asyncio.sleep(delay)

    async def check_daily_limit(self, current_count: int) -> bool:
        """Return True if we can send more connections today."""
        return current_count < settings.MAX_DAILY_CONNECTIONS

    async def human_like_scroll(self, page):
        """Scroll in a human-like pattern."""
        scroll_times = random.randint(2, 5)
        for _ in range(scroll_times):
            scroll_amount = random.randint(200, 600)
            await page.evaluate(f"window.scrollBy(0, {scroll_amount})")
            await self.random_delay(0.5, 1.5)

    async def human_like_type(self, page, selector: str, text: str):
        """Type text with realistic keystroke timing."""
        await page.click(selector)
        for char in text:
            await page.keyboard.press(char)
            await asyncio.sleep(random.uniform(0.05, 0.15))

    def should_take_break(self) -> bool:
        """Suggest a break if session is getting long."""
        return self.session_actions > 50

    async def record_action(self):
        self.session_actions += 1
        self.last_action_at = datetime.utcnow()
