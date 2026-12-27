from pathlib import Path
from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Shared configuration. Explicit process settings take priority."""

    app_name: str = "Saathi API"
    app_version: str = "0.1.0"
    environment: str = "development"
    api_v1_prefix: str = "/api/v1"
    team_database_url: str = "sqlite:///./saathi_dev.db"
    ai_provider_mode: str = "mock"
    speech_provider_mode: str = "mock"
    speech_daily_request_limit: int = 0
    cors_origins: str = (
        "http://localhost:8080,http://127.0.0.1:8080,"
        "http://localhost:3000,http://127.0.0.1:3000"
    )

    # Live AI & Speech provider credentials and model configuration
    gemini_api_key: str = ""
    gemini_model: str = "gemini-3.1-flash-lite"
    openai_api_key: str = ""
    openai_model: str = "gpt-4o-mini"
    sarvam_api_key: str = ""
    sarvam_asr_model: str = "saaras:v4"
    sarvam_tts_model: str = "bulbul:v3"
    sarvam_tts_speaker: str = "shubh"

    # AI runtime resilience and evaluation settings
    ai_request_timeout_s: float = 30.0
    ai_max_retries: int = 2
    ai_max_concurrency: int = 8
    ai_circuit_breaker_threshold: int = 5
    ai_circuit_breaker_reset_s: float = 60.0
    ai_eval_cache_dir: str = ""
    ai_selected_config_path: str = ""

    model_config = SettingsConfigDict(
        env_file=tuple(Path(__file__).resolve().parents[2] / name for name in (".env", ".env.team")),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
