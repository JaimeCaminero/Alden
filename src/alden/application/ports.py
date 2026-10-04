"""Ports consumed by the conversation application service."""

from collections.abc import AsyncIterator
from typing import Protocol

from alden.domain.conversation import Conversation, Generation, Message


class ConversationRepository(Protocol):
    async def create_conversation(self, title: str | None) -> Conversation: ...

    async def get_conversation(self, conversation_id: str) -> Conversation | None: ...

    async def list_messages(self, conversation_id: str) -> list[Message]: ...

    async def add_message(
        self,
        conversation_id: str,
        role: str,
        content: str,
        generation_id: str | None = None,
    ) -> Message: ...

    async def create_generation(
        self, conversation_id: str, provider: str, model: str
    ) -> Generation: ...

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
    ) -> None: ...


class LlmProviderError(Exception):
    """A safe, provider-level failure suitable for an SSE error event."""

    def __init__(self, title: str, detail: str, error_type: str) -> None:
        self.title = title
        self.detail = detail
        self.error_type = error_type
        super().__init__(detail)


class LlmProviderUnavailable(LlmProviderError):
    """The configured local runtime cannot currently serve a request."""


class ProviderDelta:
    """One text fragment and optional token usage returned by a provider."""

    def __init__(
        self,
        text: str = "",
        *,
        input_tokens: int | None = None,
        output_tokens: int | None = None,
    ) -> None:
        self.text = text
        self.input_tokens = input_tokens
        self.output_tokens = output_tokens


class LlmProvider(Protocol):
    provider_name: str
    model_name: str

    def stream_chat(self, messages: list[Message]) -> AsyncIterator[ProviderDelta]: ...
