from fastapi.testclient import TestClient

from alden.api.errors import AldenError
from alden.config import Settings
from alden.main import create_app
from tests.helpers import FakeDatabaseHealth


def test_known_errors_use_problem_details(settings: Settings) -> None:
    app = create_app(settings=settings, database_health=FakeDatabaseHealth(ready=True))

    @app.get("/boom")
    async def boom() -> None:
        raise AldenError(400, "Bad request", "A controlled failure.", "urn:alden:bad-request")

    with TestClient(app, raise_server_exceptions=False) as client:
        response = client.get("/boom", headers={"X-Request-ID": "correlated"})

    assert response.status_code == 400
    assert response.json()["request_id"] == "correlated"
    assert response.json()["detail"] == "A controlled failure."
