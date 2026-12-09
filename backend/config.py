"""
Centralized configuration and environment validation for Reset Path 2.0.
"""
from functools import lru_cache
from typing import List
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # App
    app_name: str = "Reset Path 2.0 API"
    app_version: str = "2.0.0"
    environment: str = Field(default="development")
    frontend_url: str = Field(default="http://localhost:3000")

    # LLM Providers
    gemini_api_key: str = Field(default="")
    gemini_model: str = Field(default="gemini-2.5-flash")
    groq_api_key: str = Field(default="")
    groq_model: str = Field(default="llama-3.3-70b-versatile")

    # GitHub
    github_token: str = Field(default="")

    # Database & Supabase
    supabase_url: str = Field(default="")
    supabase_anon_key: str = Field(default="")
    supabase_service_role_key: str = Field(default="")
    database_url: str = Field(default="sqlite+aiosqlite:///./resetpath_v2.db")

    # Embeddings & RAG
    embedding_model: str = Field(default="BAAI/bge-small-en-v1.5")
    preload_bge: bool = Field(default=True)
    cors_origin_regex: str = Field(default="")

    # Security & Limits
    secret_key: str = Field(default="dev-only-secret-change-in-production")
    jwt_algorithm: str = Field(default="HS256")
    access_token_expire_minutes: int = Field(default=1440)
    max_agent_retries: int = Field(default=2, ge=0, le=5)
    agent_timeout_seconds: int = Field(default=45, ge=5, le=300)
    token_budget_per_run: int = Field(default=40000, ge=1000)
    rate_limit_per_minute: int = Field(default=60, ge=1)

    @property
    def cors_origins(self) -> List[str]:
        origins = [o.strip().rstrip("/") for o in self.frontend_url.split(",") if o.strip()]
        if self.environment.lower() != "production":
            origins.extend(["http://localhost:3000", "http://127.0.0.1:3000"])
        return list(dict.fromkeys(origins))

    def capability_status(self) -> dict:
        return {
            "gemini_configured": bool(self.gemini_api_key.strip()),
            "groq_configured": bool(self.groq_api_key.strip()),
            "github_token_configured": bool(self.github_token.strip()),
            "supabase_configured": bool(self.supabase_url.strip() and self.supabase_anon_key.strip()),
            "database_backend": "postgresql" if "postgres" in self.database_url.lower() else "sqlite",
        }


@lru_cache()
def get_settings() -> Settings:
    return Settings()
