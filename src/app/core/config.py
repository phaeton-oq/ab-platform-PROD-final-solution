from __future__ import annotations

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_env: str = "dev"
    database_url: str = "sqlite:///./ab_platform.db"
    auto_create_schema: bool = True
    enable_scheduler: bool = True
    guardrail_interval_seconds: int = 30
    pending_attribution_interval_seconds: int = 30
    user_cooldown_days: int = 7
    max_active_experiments_per_subject: int = 1
    events_batch_max_size: int = 500
    notifications_enabled: bool = True
    notifications_dry_run: bool = True
    notifications_dq_alert_reject_ratio: float = 0.30
    notifications_dq_alert_min_batch: int = 20
    require_learning_on_archive: bool = False
    autopilot_enabled: bool = True
    autopilot_interval_seconds: int = 30


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
