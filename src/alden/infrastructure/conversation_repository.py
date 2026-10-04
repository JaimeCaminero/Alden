"""PostgreSQL implementation of the conversation repository port."""

import uuid

from sqlalchemy import text
from sqlalchemy.engine import RowMapping
from sqlalchemy.ext.asyncio import AsyncEngine

from alden.domain.conversation import (
    Conversation,
    Generation,
    GenerationStatus,
    Message,
    MessageRole,
)


class SqlAlchemyConversationRepository:
    """Persist conversation aggregates with PostgreSQL and SQLAlchemy Core."""

    def __init__(self, engine: AsyncEngine) -> None:
        self._engine = engine

    async def create_conversation(self, title: str | None) -> Conversation:
        conversation_id = str(uuid.uuid4())
        statement = text(
            """
            INSERT INTO conversations (id, title)
            VALUES (CAST(:id AS uuid), :title)
            RETURNING id::text, created_at, updated_at, title
            """
        )
        async with self._engine.begin() as connection:
            row = (
                (await connection.execute(statement, {"id": conversation_id, "title": title}))
                .mappings()
                .one()
            )
        return self._conversation_from_row(row)

    async def get_conversation(self, conversation_id: str) -> Conversation | None:
        statement = text(
            """
            SELECT id::text, created_at, updated_at, title
            FROM conversations
            WHERE id = CAST(:id AS uuid)
            """
        )
        async with self._engine.connect() as connection:
            row = (
                (await connection.execute(statement, {"id": conversation_id}))
                .mappings()
                .one_or_none()
            )
        return self._conversation_from_row(row) if row is not None else None

    async def list_messages(self, conversation_id: str) -> list[Message]:
        statement = text(
            """
            SELECT id::text, conversation_id::text, role, content, created_at, generation_id::text
            FROM messages
            WHERE conversation_id = CAST(:conversation_id AS uuid)
            ORDER BY created_at, id
            """
        )
        async with self._engine.connect() as connection:
            rows = (
                (await connection.execute(statement, {"conversation_id": conversation_id}))
                .mappings()
                .all()
            )
        return [self._message_from_row(row) for row in rows]

    async def add_message(
        self,
        conversation_id: str,
        role: str,
        content: str,
        generation_id: str | None = None,
    ) -> Message:
        message_id = str(uuid.uuid4())
        statement = text(
            """
            INSERT INTO messages (id, conversation_id, role, content, generation_id)
            VALUES (CAST(:id AS uuid), CAST(:conversation_id AS uuid), :role, :content,
                    CAST(:generation_id AS uuid))
            RETURNING id::text, conversation_id::text, role, content, created_at,
                      generation_id::text
            """
        )
        touch_statement = text(
            "UPDATE conversations SET updated_at = NOW() WHERE id = CAST(:id AS uuid)"
        )
        parameters = {
            "id": message_id,
            "conversation_id": conversation_id,
            "role": role,
            "content": content,
            "generation_id": generation_id,
        }
        async with self._engine.begin() as connection:
            row = (await connection.execute(statement, parameters)).mappings().one()
            await connection.execute(touch_statement, {"id": conversation_id})
        return self._message_from_row(row)

    async def create_generation(
        self, conversation_id: str, provider: str, model: str
    ) -> Generation:
        generation_id = str(uuid.uuid4())
        statement = text(
            """
            INSERT INTO generations (id, conversation_id, provider, model, status)
            VALUES (CAST(:id AS uuid), CAST(:conversation_id AS uuid), :provider, :model, :status)
            RETURNING id::text, conversation_id::text, provider, model, status, created_at
            """
        )
        parameters = {
            "id": generation_id,
            "conversation_id": conversation_id,
            "provider": provider,
            "model": model,
            "status": GenerationStatus.RUNNING,
        }
        async with self._engine.begin() as connection:
            row = (await connection.execute(statement, parameters)).mappings().one()
        return self._generation_from_row(row)

    async def finish_generation(
        self,
        generation_id: str,
        *,
        status: str,
        time_to_first_token_ms: int | None,
        total_latency_ms: int,
        input_tokens: int | None,
        output_tokens: int | None,
        error_type: str | None = None,
    ) -> None:
        statement = text(
            """
            UPDATE generations
            SET status = :status,
                time_to_first_token_ms = :time_to_first_token_ms,
                total_latency_ms = :total_latency_ms,
                input_tokens = :input_tokens,
                output_tokens = :output_tokens,
                error_type = :error_type,
                completed_at = NOW()
            WHERE id = CAST(:id AS uuid)
            """
        )
        parameters = {
            "id": generation_id,
            "status": status,
            "time_to_first_token_ms": time_to_first_token_ms,
            "total_latency_ms": total_latency_ms,
            "input_tokens": input_tokens,
            "output_tokens": output_tokens,
            "error_type": error_type,
        }
        async with self._engine.begin() as connection:
            await connection.execute(statement, parameters)

    @staticmethod
    def _conversation_from_row(row: RowMapping) -> Conversation:
        return Conversation(
            id=row["id"],
            created_at=row["created_at"],
            updated_at=row["updated_at"],
            title=row["title"],
        )

    @staticmethod
    def _message_from_row(row: RowMapping) -> Message:
        return Message(
            id=row["id"],
            conversation_id=row["conversation_id"],
            role=MessageRole(row["role"]),
            content=row["content"],
            created_at=row["created_at"],
            generation_id=row["generation_id"],
        )

    @staticmethod
    def _generation_from_row(row: RowMapping) -> Generation:
        return Generation(
            id=row["id"],
            conversation_id=row["conversation_id"],
            provider=row["provider"],
            model=row["model"],
            status=GenerationStatus(row["status"]),
            created_at=row["created_at"],
        )
