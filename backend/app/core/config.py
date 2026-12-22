from functools import lru_cache
from typing import List

from pydantic import field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Environment-backed application settings."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Application
    app_name: str = "Nexora API"
    app_env: str = "development"
    debug: bool = True
    api_v1_prefix: str = "/api/v1"

    # Database
    database_url: str = (
        "postgresql+psycopg2://nexora:nexora_dev_password@localhost:5432/nexora"
    )
    test_database_url: str = (
        "postgresql+psycopg2://nexora:nexora_dev_password@localhost:5433/nexora_test"
    )

    # Security / JWT
    secret_key: str = "dev-only-secret-key-change-in-production-min-32-chars"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 60

    # CORS
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    # Uploads
    upload_dir: str = "uploads"
    max_upload_size_mb: int = 10
    allowed_upload_extensions: str = ".pdf,.png,.jpg,.jpeg,.txt,.csv,.log,.docx,.xlsx"

    # SLA & workflow rules
    reopen_window_days: int = 7
    sla_response_hours_urgent: int = 2
    sla_response_hours_high: int = 8
    sla_response_hours_medium: int = 24
    sla_response_hours_low: int = 48

    @field_validator("access_token_expire_minutes")
    @classmethod
    def validate_token_expiry(cls, value: int) -> int:
        if value <= 0:
            raise ValueError("access_token_expire_minutes must be positive")
        return value

    @model_validator(mode="after")
    def validate_production_secret(self) -> "Settings":
        if self.app_env.lower() == "production" and (
            len(self.secret_key) < 32 or "change-this" in self.secret_key or "dev-only" in self.secret_key
        ):
            raise ValueError("Production SECRET_KEY must be a strong random string of at least 32 characters")
        return self

    @property
    def cors_origin_list(self) -> List[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def allowed_extension_set(self) -> set[str]:
        return {
            ext.strip().lower()
            for ext in self.allowed_upload_extensions.split(",")
            if ext.strip()
        }

    @property
    def max_upload_size_bytes(self) -> int:
        return self.max_upload_size_mb * 1024 * 1024


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
