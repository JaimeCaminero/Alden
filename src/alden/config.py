"""Validated, environment-based application settings."""

from functools import lru_cache
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

DEFAULT_SYSTEM_PROMPT = (
    "You are ALDEN, a private AI assistant that runs locally on the user's computer. "
    "You are not an Alibaba Cloud product and must not claim an affiliation with it. "
    "Reply exclusively in the language of the user's most recent message: Spanish from "
    "Spain for Spanish, and British English for English. Never translate or mix languages "
    "unless the user asks. At this milestone you have no internet, tools, MCP or voice "
    "capabilities; say so clearly if relevant. Unless the user asks for detail, answer in "
    "no more than six short sentences. Be helpful and natural."
)


class Settings(BaseSettings):
    """Runtime settings. Secrets are supplied through the environment only."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_prefix="ALDEN_",
        extra="ignore",
    )

    environment: Literal["development", "test", "production"] = "development"
    database_url: str = Field(min_length=1)
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = "INFO"
    request_id_header: str = "X-Request-ID"
    llm_base_url: str = "http://127.0.0.1:8080"
    llm_model_name: str = "Qwen/Qwen3-8B-GGUF:Q4_K_M"
    llm_timeout_seconds: float = Field(default=120.0, gt=0)
    conversation_context_token_limit: int = Field(default=4096, ge=256, le=32768)
    system_prompt: str = DEFAULT_SYSTEM_PROMPT


@lru_cache
def get_settings() -> Settings:
    """Return the process-wide validated settings instance."""

    return Settings.model_validate({})
