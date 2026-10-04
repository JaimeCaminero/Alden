import asyncio

from alden.application.conversation_service import ConversationService
from alden.application.ports import LlmProviderUnavailable
from tests.helpers import FakeLlmProvider, InMemoryConversationRepository


def test_service_persists_messages_and_streams_deltas() -> None:
    async def scenario() -> None:
        repository = InMemoryConversationRepository()
        provider = FakeLlmProvider(["Hola", " mundo"])
        service = ConversationService(repository, provider, context_token_limit=4096)
        conversation = await service.create_conversation("Saludo")

        events = [event async for event in service.stream_reply(conversation.id, "Hola ALDEN")]

        assert [event.event for event in events] == [
            "response.started",
            "response.delta",
            "response.delta",
            "response.completed",
        ]
        assert events[1].payload == {"text": "Hola"}
        assert [message.content for message in repository.messages] == ["Hola ALDEN", "Hola mundo"]
        assert provider.received_messages[0].content == "Hola ALDEN"
        assert next(iter(repository.finished_generations.values()))["status"] == "completed"

    asyncio.run(scenario())


def test_service_emits_safe_event_when_provider_is_unavailable() -> None:
    async def scenario() -> None:
        repository = InMemoryConversationRepository()
        provider = FakeLlmProvider(
            [],
            LlmProviderUnavailable(
                "Runtime LLM no disponible",
                "No se pudo conectar.",
                "urn:alden:runtime-unavailable",
            ),
        )
        service = ConversationService(repository, provider, context_token_limit=4096)
        conversation = await service.create_conversation(None)

        events = [event async for event in service.stream_reply(conversation.id, "Prueba")]

        assert [event.event for event in events] == ["response.started", "response.error"]
        assert events[-1].payload["type"] == "urn:alden:runtime-unavailable"
        assert next(iter(repository.finished_generations.values()))["status"] == "failed"

    asyncio.run(scenario())
