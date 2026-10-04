from fastapi.testclient import TestClient

from alden.config import Settings
from alden.main import create_app
from tests.helpers import FakeDatabaseHealth


def test_liveness_does_not_require_database(settings: Settings) -> None:
    app = create_app(settings=settings, database_health=FakeDatabaseHealth(ready=False))

    with TestClient(app) as client:
        response = client.get("/health/live", headers={"X-Request-ID": "test-request"})

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
    assert response.headers["X-Request-ID"] == "test-request"


def test_readiness_reports_database_availability(settings: Settings) -> None:
    ready_app = create_app(settings=settings, database_health=FakeDatabaseHealth(ready=True))
    unavailable_app = create_app(settings=settings, database_health=FakeDatabaseHealth(ready=False))

    with TestClient(ready_app) as client:
        assert client.get("/health/ready").status_code == 200

    with TestClient(unavailable_app) as client:
        response = client.get("/health/ready")

    assert response.status_code == 503
    assert response.headers["content-type"].startswith("application/problem+json")
    assert response.json()["type"] == "https://alden.local/problems/dependency-unavailable"
