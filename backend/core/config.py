"""Application configuration loaded from environment variables."""

from functools import lru_cache
from pathlib import Path
from typing import Literal

from dotenv import load_dotenv
from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT_DIR = Path(__file__).resolve().parents[2]
load_dotenv(ROOT_DIR / ".env")


class Settings(BaseSettings):
    """Runtime configuration with safe defaults for local development."""

    model_config = SettingsConfigDict(
        env_file=ROOT_DIR / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "Autonomous Research Agent"
    environment: Literal["local", "test", "staging", "production"] = "local"
    api_prefix: str = ""
    openai_api_key: str = Field(default="", repr=False)
    tavily_api_key: str = Field(default="", repr=False)
    openai_model: str = "gpt-4o"
    request_timeout_seconds: int = 90
    max_retries: int = 3
    sqlite_path: str = "research_agent.db"
    redis_url: str | None = None
    enable_langsmith: bool = False
    langsmith_project: str = "autonomous-research-agent"
    cors_origins: list[str] = ["http://localhost:8501", "http://127.0.0.1:8501"]
    log_level: str = "INFO"

    @field_validator("cors_origins", mode="before")
    @classmethod
    def parse_cors_origins(cls, value: str | list[str]) -> list[str]:
        if isinstance(value, str):
            return [origin.strip() for origin in value.split(",") if origin.strip()]
        return value

    def validate_runtime_secrets(self) -> None:
        """Raise a clear startup error when required AI/search keys are absent."""

        missing = []
        if not self.openai_api_key:
            missing.append("OPENAI_API_KEY")
        if not self.tavily_api_key:
            missing.append("TAVILY_API_KEY")
        if missing:
            joined = ", ".join(missing)
            raise RuntimeError(
                f"Missing required environment variable(s): {joined}. "
                "Copy .env.example to .env and add your keys."
            )


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached settings for dependency injection."""

    return Settings()

