import pytest
from pydantic import ValidationError

from alden.config import Settings


def test_settings_accept_valid_database_url() -> None:
    settings = Settings(database_url="postgresql+asyncpg://user:password@localhost:5432/alden")

    assert settings.environment == "development"


def test_settings_require_database_url(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("ALDEN_DATABASE_URL", raising=False)
    with pytest.raises(ValidationError):
        Settings.model_validate({})
