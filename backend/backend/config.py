from __future__ import annotations

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    focusai_env: str = "dev"
    focusai_host: str = "127.0.0.1"
    focusai_port: int = 8000

    focusai_db_url: str = "sqlite:///./focusai.db"
    focusai_cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    focusai_ollama_base_url: str = "http://127.0.0.1:11434"
    focusai_ollama_model: str = "llama3"
    focusai_ollama_embed_model: str = "nomic-embed-text"

    focusai_chroma_dir: str = "./.chroma"
    focusai_chroma_collection: str = "focusai_memory"

    focusai_ingest_batch_seconds: int = 5
    focusai_idle_seconds: int = 120
    focusai_notify_enabled: bool = True

    def cors_origins_list(self) -> list[str]:
        return [o.strip() for o in self.focusai_cors_origins.split(",") if o.strip()]


settings = Settings()

