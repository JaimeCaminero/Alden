from collections.abc import AsyncIterator, Awaitable
from datetime import UTC, datetime

from alden.application.ports import LlmProviderError, ProviderDelta
from alden.domain.conversation import (
    Conversation,
    Generation,
    GenerationStatus,
    Message,
    MessageRole,
)


class FakeDatabaseHealth:
    def __init__(self, ready: bool) -> None:
        self.ready = ready
        self.closed = False

    def is_ready(self) -> Awaitable[bool]:
        return self._is_ready()

    async def _is_ready(self) -> bool:
        return self.ready

    def close(self) -> Awaitable[None]:
        return self._close()

    async def _close(self) -> None:
        self.closed = True


class InMemoryConversationRepository:
    def __init__(self) -> None:
        self.conversations: dict[str, Conversation] = {}
        self.messages: list[Message] = []
        self.generations: dict[str, Generation] = {}
        self.finished_generations: dict[str, dict[str, object]] = {}
        self._sequence = 0

    def _id(self, prefix: str) -> str:
        self._sequence += 1
        return f"{prefix}-{self._sequence}"

    async def create_conversation(self, title: str | None) -> Conversation:
        now = datetime.now(UTC)
        conversation = Conversation(self._id("conversation"), now, now, title)
        self.conversations[conversation.id] = conversation
        return conversation

    async def get_conversation(self, conversation_id: str) -> Conversation | None:
        return self.conversations.get(conversation_id)

    async def list_messages(self, conversation_id: str) -> list[Message]:
        return [message for message in self.messages if message.conversation_id == conversation_id]

    async def add_message(
        self, conversation_id: str, role: str, content: str, generation_id: str | None = None
    ) -> Message:
        message = Message(
            self._id("message"),
            conversation_id,
            MessageRole(role),
            content,
            datetime.now(UTC),
            generation_id,
        )
        self.messages.append(message)
        return message

    async def create_generation(
        self, conversation_id: str, provider: str, model: str
    ) -> Generation:
        generation = Generation(
            self._id("generation"),
            conversation_id,
            provider,
            model,
            GenerationStatus.RUNNING,
            datetime.now(UTC),
        )
        self.generations[generation.id] = generation
        return generation

    async def finish_generation(self, generation_id: str, **values: object) -> None:
        self.finished_generations[generation_id] = values


class FakeLlmProvider:
    provider_name = "fake"
    model_name = "fake-model"

    def __init__(self, fragments: list[str], error: LlmProviderError | None = None) -> None:
        self.fragments = fragments
        self.error = error
        self.received_messages: list[Message] = []

    async def stream_chat(self, messages: list[Message]) -> AsyncIterator[ProviderDelta]:
        self.received_messages = messages
        for fragment in self.fragments:
            yield ProviderDelta(fragment)
        if self.error is not None:
            raise self.error
