import os

import pytest

from alden.config import Settings

os.environ.setdefault("ALDEN_DATABASE_URL", "postgresql+asyncpg://alden:alden@localhost:5432/alden")


@pytest.fixture
def settings() -> Settings:
    return Settings(database_url="postgresql+asyncpg://alden:alden@localhost:5432/alden")
