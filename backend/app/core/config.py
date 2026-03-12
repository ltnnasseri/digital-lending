from functools import lru_cache
from typing import List

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        # Look in backend/ first, then fall back to the project root one level up.
        # This ensures alembic (run from backend/) and uvicorn both find the .env.
        env_file=[".env", "../.env"],
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # ─── Application ───────────────────────────────────────────
    APP_ENV: str = "development"
    APP_VERSION: str = "1.0.0"
    APP_TITLE: str = "LendIQ – AI-Powered Digital Lending API"
    APP_DESCRIPTION: str = (
        "Full-stack AI lending platform with credit decisioning, "
        "document intelligence, and LangChain-powered assistant."
    )

    # ─── Auth ──────────────────────────────────────────────────
    SECRET_KEY: str = "dev-secret-key-change-in-production"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60

    # ─── Database ──────────────────────────────────────────────
    DATABASE_URL: str = (
        "postgresql+asyncpg://lending_user:lending_pass@localhost:5432/lending_db"
    )
    DATABASE_URL_SYNC: str = (
        "postgresql://lending_user:lending_pass@localhost:5432/lending_db"
    )
    DB_POOL_SIZE: int = 10
    DB_MAX_OVERFLOW: int = 20

    # ─── Redis ─────────────────────────────────────────────────
    REDIS_URL: str = "redis://localhost:6379/0"

    # ─── AI Providers ──────────────────────────────────────────
    OPENAI_API_KEY: str = ""
    ANTHROPIC_API_KEY: str = ""
    AZURE_OPENAI_ENDPOINT: str = ""
    AZURE_OPENAI_API_KEY: str = ""
    AZURE_OPENAI_DEPLOYMENT: str = ""

    PRIMARY_LLM_PROVIDER: str = "openai"
    PRIMARY_LLM_MODEL: str = "gpt-4o"
    FALLBACK_LLM_PROVIDER: str = "anthropic"
    FALLBACK_LLM_MODEL: str = "claude-3-5-sonnet-20241022"

    # LLM cache TTL in seconds (0 = disabled)
    LLM_CACHE_TTL: int = 3600

    # ─── Security ──────────────────────────────────────────────
    CORS_ORIGINS: List[str] = ["http://localhost:5173", "http://localhost:3000"]
    RATE_LIMIT_PER_MINUTE: int = 60

    @field_validator("CORS_ORIGINS", mode="before")
    @classmethod
    def parse_cors_origins(cls, v: object) -> object:
        if isinstance(v, str):
            import json
            return json.loads(v)
        return v

    @property
    def is_production(self) -> bool:
        return self.APP_ENV == "production"

    @property
    def is_testing(self) -> bool:
        return self.APP_ENV == "testing"


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
