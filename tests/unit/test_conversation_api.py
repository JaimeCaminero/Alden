from fastapi.testclient import TestClient

from alden.application.conversation_service import ConversationService
from alden.config import Settings
from alden.main import create_app
from tests.helpers import FakeDatabaseHealth, FakeLlmProvider, InMemoryConversationRepository


def test_conversation_api_streams_and_persists_messages(settings: Settings) -> None:
    repository = InMemoryConversationRepository()
    service = ConversationService(repository, FakeLlmProvider(["Respuesta"]), 4096)
    app = create_app(
        settings=settings,
        database_health=FakeDatabaseHealth(ready=True),
        conversation_service=service,
    )

    with TestClient(app) as client:
        created = client.post("/api/v1/conversations", json={"title": "Prueba"})
        conversation_id = created.json()["id"]
        streamed = client.post(
            f"/api/v1/conversations/{conversation_id}/messages",
            json={"content": "Hola"},
        )
        fetched = client.get(f"/api/v1/conversations/{conversation_id}")

    assert created.status_code == 201
    assert streamed.headers["content-type"].startswith("text/event-stream")
    assert "event: response.delta" in streamed.text
    assert 'data: {"text": "Respuesta"}' in streamed.text
    assert [message["content"] for message in fetched.json()["messages"]] == ["Hola", "Respuesta"]


def test_conversation_api_returns_404_for_unknown_session(settings: Settings) -> None:
    service = ConversationService(InMemoryConversationRepository(), FakeLlmProvider([]), 4096)
    app = create_app(
        settings=settings,
        database_health=FakeDatabaseHealth(ready=True),
        conversation_service=service,
    )

    with TestClient(app) as client:
        response = client.get("/api/v1/conversations/unknown")

    assert response.status_code == 404
    assert response.json()["type"] == "https://alden.local/problems/conversation-not-found"
