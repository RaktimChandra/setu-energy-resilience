"""Central configuration, loaded from environment / .env."""
from __future__ import annotations

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # App
    setu_env: str = "development"
    setu_demo_mode: bool = True
    api_host: str = "0.0.0.0"
    api_port: int = 8000
    cors_origins: str = "http://localhost:5173,http://localhost:3000"

    # Data sources
    aisstream_api_key: str = ""
    eia_api_key: str = ""
    newsapi_key: str = ""

    # LLM
    llm_api_key: str = ""
    llm_model: str = ""

    # Infra
    database_url: str = "postgresql+asyncpg://setu:setu@db:5432/setu"
    redis_url: str = "redis://redis:6379/0"

    # Rate limiting
    rate_limit_per_minute: int = 120
    rate_limit_burst: int = 30

    @property
    def cors_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def has_llm(self) -> bool:
        return bool(self.llm_api_key and self.llm_model)


@lru_cache
def get_settings() -> Settings:
    return Settings()
