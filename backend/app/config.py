from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    # App
    APP_NAME: str = "Internship Recruiting Agent"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = False
    API_PREFIX: str = "/api/v1"

    # Database
    DATABASE_URL: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/recruiting"
    DATABASE_URL_SYNC: str = "postgresql://postgres:postgres@localhost:5432/recruiting"

    # Supabase
    SUPABASE_URL: str = ""
    SUPABASE_KEY: str = ""
    SUPABASE_SERVICE_ROLE_KEY: str = ""

    # AI
    ANTHROPIC_API_KEY: str = ""
    OPENAI_API_KEY: str = ""
    DEFAULT_AI_MODEL: str = "claude-sonnet-4-6"

    # LinkedIn
    LINKEDIN_EMAIL: str = ""
    LINKEDIN_PASSWORD: str = ""
    FULL_AUTOMATION_MODE: bool = False
    MAX_DAILY_CONNECTIONS: int = 20
    MIN_DELAY_SECONDS: float = 2.0
    MAX_DELAY_SECONDS: float = 8.0

    # Redis (for task queue)
    REDIS_URL: str = "redis://localhost:6379/0"

    # Security
    SECRET_KEY: str = "change-me-in-production-use-32-char-minimum"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 7  # 7 days

    # User Profile
    USER_NAME: str = "Sonakshi Sharma"
    USER_EMAIL: str = "s.sonakshi2006@gmail.com"
    USER_UNIVERSITY: str = "Rutgers University"
    USER_MAJOR: str = "Computer Science + Data Science"

    # Scheduling
    DISCOVERY_CRON: str = "0 8 * * *"  # Daily at 8am
    FOLLOWUP_CRON: str = "0 9 * * *"  # Daily at 9am

    class Config:
        env_file = ".env"
        case_sensitive = True


@lru_cache()
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
