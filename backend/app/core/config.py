"""Application configuration loaded from environment variables."""

from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    # App
    APP_NAME: str = "CR Management System"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = False
    API_V1_PREFIX: str = "/api/v1"
    SECRET_KEY: str = "change-me-in-production"
    CORS_ORIGINS: list[str] = ["http://localhost:3000"]

    # Database
    DATABASE_URL: str = "postgresql+asyncpg://postgres:postgres@db:5432/cr_management"
    DATABASE_SYNC_URL: str = "postgresql+psycopg2://postgres:postgres@db:5432/cr_management"

    # Redis
    REDIS_URL: str = "redis://redis:6379/0"

    # JWT
    JWT_SECRET_KEY: str = "jwt-secret-change-me"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 15
    REFRESH_TOKEN_EXPIRE_HOURS: int = 8

    # SSO / OIDC
    OIDC_DISCOVERY_URL: Optional[str] = None
    OIDC_CLIENT_ID: Optional[str] = None
    OIDC_CLIENT_SECRET: Optional[str] = None
    OIDC_REDIRECT_URI: str = "http://localhost:8000/api/v1/auth/callback"

    # SAML (optional)
    SAML_IDP_METADATA_URL: Optional[str] = None
    SAML_SP_ENTITY_ID: str = "cr-management-system"

    # Email / SMTP
    SMTP_HOST: str = "localhost"
    SMTP_PORT: int = 587
    SMTP_USER: Optional[str] = None
    SMTP_PASSWORD: Optional[str] = None
    SMTP_FROM_EMAIL: str = "noreply@shrus.in"
    SMTP_USE_TLS: bool = True

    # File storage
    UPLOAD_DIR: str = "/app/uploads"
    MAX_UPLOAD_SIZE_MB: int = 50

    # SLA defaults (hours)
    DEFAULT_SLA_STANDARD: int = 24
    DEFAULT_SLA_EMERGENCY: int = 4
    SLA_WARNING_PERCENT: int = 75

    model_config = {"env_file": ".env", "case_sensitive": True}


settings = Settings()
