"""Environment-based configuration for CallShield India."""
from __future__ import annotations

import os
import secrets
from pathlib import Path
from typing import List

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    APP_NAME: str = "CallShield India"
    APP_ENV: str = "development"
    APP_VERSION: str = "1.0.0"

    # Database: defaults to SQLite; set DATABASE_URL to postgresql://... for PostgreSQL
    DATABASE_URL: str = "sqlite:///./data/callshield.db"

    # Security: ALWAYS set SECRET_KEY via environment variable in production
    SECRET_KEY: str = ""
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 7  # 7 days

    # CORS: comma-separated origins
    CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173,http://localhost:4173"

    # Rate limiting
    RATE_LIMIT_REQUESTS_PER_MINUTE: int = 120
    REPORT_RATE_LIMIT_PER_HOUR: int = 20

    # File uploads
    UPLOAD_DIR: str = "./data/uploads"
    MAX_UPLOAD_BYTES: int = 5 * 1024 * 1024  # 5 MB

    # Demo seeding (clearly labeled as demonstration data in API & UI)
    SEED_DEMO_DATA: bool = True

    @property
    def cors_origin_list(self) -> List[str]:
        return [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]

    @property
    def effective_secret_key(self) -> str:
        if self.SECRET_KEY:
            return self.SECRET_KEY
        # Generate process-local ephemeral secret for dev/testing if unset
        if not hasattr(self, "_ephemeral_key"):
            object.__setattr__(self, "_ephemeral_key", secrets.token_urlsafe(48))
        return getattr(self, "_ephemeral_key")

    def ensure_directories(self) -> None:
        if self.DATABASE_URL.startswith("sqlite:///"):
            db_path = self.DATABASE_URL.replace("sqlite:///", "", 1)
            if db_path and db_path != ":memory:":
                Path(db_path).parent.mkdir(parents=True, exist_ok=True)
        Path(self.UPLOAD_DIR).mkdir(parents=True, exist_ok=True)


settings = Settings()
