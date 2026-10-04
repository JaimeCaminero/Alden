"""PostgreSQL readiness adapter."""

from collections.abc import Awaitable
from typing import Protocol

from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine


class DatabaseHealth(Protocol):
    """Minimal database contract consumed by the health endpoint."""

    def is_ready(self) -> Awaitable[bool]: ...

    def close(self) -> Awaitable[None]: ...


class SqlAlchemyDatabaseHealth:
    """Readiness probe backed by an asynchronous SQLAlchemy engine."""

    def __init__(self, database_url: str) -> None:
        self._engine: AsyncEngine = create_async_engine(database_url, pool_pre_ping=True)

    @property
    def engine(self) -> AsyncEngine:
        """Expose the shared engine to PostgreSQL repositories."""

        return self._engine

    async def is_ready(self) -> bool:
        try:
            async with self._engine.connect() as connection:
                await connection.execute(text("SELECT 1"))
        except SQLAlchemyError:
            return False
        return True

    async def close(self) -> None:
        await self._engine.dispose()
