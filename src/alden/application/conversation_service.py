"""Conversation use cases, independent of FastAPI and llama.cpp."""

import time
from collections.abc import AsyncIterator

from alden.application.ports import ConversationRepository, LlmProvider, LlmProviderError
from alden.domain.conversation import (
    Conversation,
    GenerationStatus,
    Message,
    StreamEvent,
)


class ConversationNotFoundError(Exception):
    """Raised when a client references an unknown conversation."""


class ConversationService:
    """Persist messages and coordinate a streamed LLM response."""

    def __init__(
        self,
        repository: ConversationRepository,
        provider: LlmProvider,
        context_token_limit: int,
    ) -> None:
        self._repository = repository
        self._provider = provider
        self._context_token_limit = context_token_limit

    async def create_conversation(self, title: str | None) -> Conversation:
        return await self._repository.create_conversation(title)

    async def get_conversation(self, conversation_id: str) -> tuple[Conversation, list[Message]]:
        conversation = await self._repository.get_conversation(conversation_id)
        if conversation is None:
            raise ConversationNotFoundError(conversation_id)
        return conversation, await self._repository.list_messages(conversation_id)

    async def ensure_conversation_exists(self, conversation_id: str) -> None:
        if await self._repository.get_conversation(conversation_id) is None:
            raise ConversationNotFoundError(conversation_id)

    async def stream_reply(self, conversation_id: str, content: str) -> AsyncIterator[StreamEvent]:
        """Store a user message and yield ordered generation events."""

        await self.ensure_conversation_exists(conversation_id)
        await self._repository.add_message(conversation_id, "user", content)
        context = self._trim_context(await self._repository.list_messages(conversation_id))
        generation = await self._repository.create_generation(
            conversation_id, self._provider.provider_name, self._provider.model_name
        )
        started_at = time.perf_counter()
        first_token_at: float | None = None
        text_parts: list[str] = []
        input_tokens: int | None = None
        output_tokens: int | None = None

        yield StreamEvent(
            "response.started",
            {"generation_id": generation.id, "model": generation.model},
        )

        try:
            async for delta in self._provider.stream_chat(context):
                if delta.input_tokens is not None:
                    input_tokens = delta.input_tokens
                if delta.output_tokens is not None:
                    output_tokens = delta.output_tokens
                if not delta.text:
                    continue
                if first_token_at is None:
                    first_token_at = time.perf_counter()
                text_parts.append(delta.text)
                yield StreamEvent("response.delta", {"text": delta.text})
        except LlmProviderError as error:
            await self._finish_failed_generation(
                generation.id,
                started_at,
                first_token_at,
                input_tokens,
                output_tokens,
                error.error_type,
                text_parts,
                conversation_id,
            )
            yield StreamEvent(
                "response.error",
                {"type": error.error_type, "title": error.title, "detail": error.detail},
            )
            return

        total_latency_ms = self._elapsed_ms(started_at)
        time_to_first_token_ms = (
            round((first_token_at - started_at) * 1000) if first_token_at is not None else None
        )
        assistant_message = await self._repository.add_message(
            conversation_id,
            "assistant",
            "".join(text_parts),
            generation.id,
        )
        await self._repository.finish_generation(
            generation.id,
            status=GenerationStatus.COMPLETED,
            time_to_first_token_ms=time_to_first_token_ms,
            total_latency_ms=total_latency_ms,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
        )
        yield StreamEvent(
            "response.completed",
            {
                "message_id": assistant_message.id,
                "time_to_first_token_ms": time_to_first_token_ms,
                "total_latency_ms": total_latency_ms,
            },
        )

    async def _finish_failed_generation(
        self,
        generation_id: str,
        started_at: float,
        first_token_at: float | None,
        input_tokens: int | None,
        output_tokens: int | None,
        error_type: str,
        text_parts: list[str],
        conversation_id: str,
    ) -> None:
        partial_text = "".join(text_parts)
        if partial_text:
            await self._repository.add_message(
                conversation_id, "assistant", partial_text, generation_id
            )
        time_to_first_token_ms = (
            round((first_token_at - started_at) * 1000) if first_token_at is not None else None
        )
        await self._repository.finish_generation(
            generation_id,
            status=GenerationStatus.FAILED,
            time_to_first_token_ms=time_to_first_token_ms,
            total_latency_ms=self._elapsed_ms(started_at),
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            error_type=error_type,
        )

    def _trim_context(self, messages: list[Message]) -> list[Message]:
        selected: list[Message] = []
        estimated_tokens = 0
        for message in reversed(messages):
            message_tokens = max(1, len(message.content) // 4)
            if selected and estimated_tokens + message_tokens > self._context_token_limit:
                break
            selected.append(message)
            estimated_tokens += message_tokens
        return list(reversed(selected))

    @staticmethod
    def _elapsed_ms(started_at: float) -> int:
        return round((time.perf_counter() - started_at) * 1000)
