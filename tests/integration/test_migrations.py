import asyncio

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine
from testcontainers.community.postgres import PostgresContainer


@pytest.mark.integration
def test_migrations_apply_to_a_clean_postgresql_database() -> None:
    with PostgresContainer("postgres:18.6") as postgres:
        database_url = postgres.get_connection_url().replace(
            "postgresql+psycopg2", "postgresql+asyncpg"
        )
        config = Config("alembic.ini")
        config.set_main_option("sqlalchemy.url", database_url)
        command.upgrade(config, "head")

        async def metadata_table_exists() -> bool:
            engine = create_async_engine(database_url)
            try:
                async with engine.connect() as connection:
                    result = await connection.execute(
                        text(
                            "SELECT to_regclass('public.service_metadata'), "
                            "to_regclass('public.conversations'), "
                            "to_regclass('public.messages'), "
                            "to_regclass('public.generations')"
                        )
                    )
                    return result.one() == (
                        "service_metadata",
                        "conversations",
                        "messages",
                        "generations",
                    )
            finally:
                await engine.dispose()

        assert asyncio.run(metadata_table_exists())
