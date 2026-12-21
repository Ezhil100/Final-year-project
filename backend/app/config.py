"""Centralized configuration via pydantic-settings.

All settings come from environment variables (optionally a local .env file);
feature code must never read os.getenv directly. Secrets have no defaults.
"""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "Evidence-Aware Intelligent File Management"
    database_url: str = "postgresql+psycopg://filemgmt:filemgmt@localhost:5432/filemgmt"
    cors_origins: str = "http://localhost:5173"

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
