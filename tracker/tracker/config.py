from __future__ import annotations

from dataclasses import dataclass

from dotenv import load_dotenv
from pydantic import AnyHttpUrl
from pydantic_settings import BaseSettings, SettingsConfigDict


load_dotenv()


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    focusai_backend_url: AnyHttpUrl = "http://127.0.0.1:8000"
    focusai_poll_seconds: int = 3
    focusai_idle_seconds: int = 120
    focusai_fallback_app_name: str = "linux"


settings = Settings()


@dataclass(frozen=True)
class TrackerConfig:
    backend_url: str
    poll_seconds: int
    idle_seconds: int
    fallback_app_name: str


def get_config() -> TrackerConfig:
    return TrackerConfig(
        backend_url=str(settings.focusai_backend_url).rstrip("/"),
        poll_seconds=max(1, min(30, int(settings.focusai_poll_seconds))),
        idle_seconds=max(10, min(1800, int(settings.focusai_idle_seconds))),
        fallback_app_name=settings.focusai_fallback_app_name,
    )

