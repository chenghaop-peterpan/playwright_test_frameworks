"""Strongly typed multi-environment configuration powered by pydantic-settings."""

from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_ENV_FILE = PROJECT_ROOT / "config" / ".env.dev"


def _resolve_env_file() -> Path:
    custom = os.getenv("ENV_FILE", "").strip()
    if custom:
        candidate = Path(custom)
        return candidate if candidate.is_absolute() else PROJECT_ROOT / candidate
    return DEFAULT_ENV_FILE


class AppSettings(BaseSettings):
    """Typed environment settings for UI, API, timeouts, and visual regression tolerances."""

    model_config = SettingsConfigDict(
        env_file=_resolve_env_file(),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_env: str = Field(default="dev", description="Active target environment name")
    ui_base_url: str = Field(
        default="https://practicesoftwaretesting.com",
        description="Frontend application base URL",
    )
    api_base_url: str = Field(
        default="https://api.practicesoftwaretesting.com",
        description="Backend REST API base URL",
    )
    default_timeout_ms: int = Field(default=15_000, ge=1_000)
    navigation_timeout_ms: int = Field(default=30_000, ge=1_000)
    visual_diff_threshold: float = Field(
        default=0.02,
        ge=0.0,
        le=1.0,
        description="Maximum allowed pixel mismatch ratio (e.g., 0.02 = 2%)",
    )
    viewport_width: int = Field(default=1280, ge=320)
    viewport_height: int = Field(default=720, ge=320)


@lru_cache(maxsize=1)
def get_settings() -> AppSettings:
    """Return cached typed settings instance for the active test session."""
    return AppSettings()
