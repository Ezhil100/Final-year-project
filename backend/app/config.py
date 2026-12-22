"""Centralized configuration via pydantic-settings.

All settings come from environment variables (optionally a local .env file);
feature code must never read os.getenv directly. Secrets have no defaults.
"""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "Evidence-Aware Intelligent File Management"
    database_url: str = "postgresql+psycopg://filemgmt:filemgmt@localhost:5433/filemgmt"
    cors_origins: str = "http://localhost:5173"

    # MVP document QA
    max_upload_bytes: int = 10 * 1024 * 1024
    evidence_threshold: float = 0.35
    decision_adapter: str = "heuristic"  # heuristic | kev
    decomposition_adapter: str = "heuristic"  # heuristic | llm
    max_retrieval_rounds: int = 3
    retrieval_mode: str = "hybrid"  # bm25 | semantic | hybrid
    embedding_model: str = "BAAI/bge-small-en-v1.5"
    upload_dir: str = "data/uploads"
    kev_base_url: str = "http://localhost:8008"
    llm_enabled: bool = True
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "qwen2.5:3b"

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
