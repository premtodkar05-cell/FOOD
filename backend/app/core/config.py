from functools import lru_cache
import os
from typing import List
from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    APP_NAME: str = "FoodFusion ERP API"
    APP_ENV: str = "development"
    DEBUG: bool = True

    DATABASE_URL: str = "sqlite:///./foodfusion.db"

    JWT_SECRET_KEY: str = "dev-secret-key-change-in-production-foodfusion-2026"
    JWT_REFRESH_SECRET_KEY: str = "dev-refresh-key-change-in-production-foodfusion-2026"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173"
    AI_ENGINE_URL: str = "http://localhost:8001"
    PAYMENT_SANDBOX_MODE: bool = True
    FCM_SANDBOX_MODE: bool = True
    CLOUDINARY_SANDBOX_MODE: bool = True
    RATE_LIMIT_PER_MINUTE: int = 120

    @model_validator(mode="after")
    def normalize_runtime_settings(self) -> "Settings":
        url = self.DATABASE_URL.strip()
        if url.startswith("postgres://"):
            url = "postgresql+psycopg://" + url[len("postgres://"):]
        elif url.startswith("postgresql://"):
            url = "postgresql+psycopg://" + url[len("postgresql://"):]
        elif os.environ.get("VERCEL") and url == "sqlite:///./foodfusion.db":
            # Vercel's deployment bundle is read-only; /tmp is writable for SQLite fallback.
            url = "sqlite:////tmp/foodfusion.db"
        self.DATABASE_URL = url
        return self

    @property
    def cors_origins_list(self) -> List[str]:
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
