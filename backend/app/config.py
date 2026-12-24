import os
from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict

_IS_VERCEL = bool(os.environ.get("VERCEL"))
_DEFAULT_DB = "sqlite:////tmp/verityai.db" if _IS_VERCEL else "sqlite:///./data/verityai.db"
_DEFAULT_SNAP_DIR = "/tmp/snapshots" if _IS_VERCEL else "./snapshots"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    APP_NAME: str = "VerityAI"
    APP_TAGLINE: str = "Don't just trust AI. Verify the evidence."
    DATABASE_URL: str = _DEFAULT_DB
    SNAPSHOT_DIR: str = _DEFAULT_SNAP_DIR
    CORS_ORIGINS: str = "*"  # Comma-separated origins for production (e.g. https://your-app.vercel.app)

    TAVILY_API_KEY: str = ""
    SERPER_API_KEY: str = ""
    OPENAI_API_KEY: str = ""
    OPENAI_MODEL: str = "gpt-4o-mini"

    REQUEST_TIMEOUT_SECONDS: int = 15
    USER_AGENT: str = "VerityAI-ResearchBot/1.0 (+https://github.com/verityai/verityai)"
    RESPECT_ROBOTS_TXT: bool = True
    MAX_PAGES_PER_COMPETITOR: int = 6
    FRESHNESS_STALE_DAYS: int = 180

    def ensure_dirs(self) -> None:
        Path(self.SNAPSHOT_DIR).mkdir(parents=True, exist_ok=True)
        if not _IS_VERCEL:
            Path("./data").mkdir(parents=True, exist_ok=True)


settings = Settings()
settings.ensure_dirs()
