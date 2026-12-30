import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[3]
load_dotenv(ROOT / ".env")  # real environment variables win over the file


@dataclass(frozen=True)
class Settings:
    database_url: str
    ingest_api_key: str
    team_signup_code: str
    cookie_secure: bool
    team_timezone: str
    default_team_name: str
    reminder_hours: int
    session_days: int = 14

    @property
    def async_database_url(self) -> str:
        return self.database_url.replace("postgresql://", "postgresql+asyncpg://", 1)


def _required(name: str) -> str:
    value = os.environ.get(name, "").strip()
    if not value:
        raise RuntimeError(f"{name} is not set; see .env.example")
    return value


settings = Settings(
    database_url=_required("DATABASE_URL"),
    ingest_api_key=_required("INGEST_API_KEY"),
    team_signup_code=_required("TEAM_SIGNUP_CODE"),
    cookie_secure=os.environ.get("COOKIE_SECURE", "false").lower() == "true",
    team_timezone=os.environ.get("TEAM_TIMEZONE", "Asia/Kolkata"),
    reminder_hours=int(os.environ.get("REMINDER_HOURS", "24")),
    default_team_name=os.environ.get("DEFAULT_TEAM_NAME", "Default team"),
)
