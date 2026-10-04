import pytest
from pydantic import ValidationError

from alden.config import DEFAULT_SYSTEM_PROMPT, Settings


def test_settings_accept_valid_database_url() -> None:
    settings = Settings(database_url="postgresql+asyncpg://user:password@localhost:5432/alden")

    assert settings.environment == "development"


def test_settings_require_database_url(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("ALDEN_DATABASE_URL", raising=False)
    with pytest.raises(ValidationError):
        Settings.model_validate({})


def test_default_system_prompt_defines_courteous_speakable_style() -> None:
    assert "courteous, calm, polished, discreet, and warm" in DEFAULT_SYSTEM_PROMPT
    assert "natural punctuation for pauses and emphasis" in DEFAULT_SYSTEM_PROMPT
    assert "Do not imitate a fictional character" in DEFAULT_SYSTEM_PROMPT
