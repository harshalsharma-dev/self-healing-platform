import pytest
from fastapi.testclient import TestClient

from app.db.session import check_database_connection
from app.main import app

client = TestClient(app)


@pytest.fixture(autouse=True)
def clear_dependency_overrides():
    yield
    app.dependency_overrides.clear()


def test_readiness_when_database_available():
    app.dependency_overrides[check_database_connection] = lambda: True

    response = client.get("/api/v1/ready")

    assert response.status_code == 200
    assert response.json() == {
        "status": "ready",
        "database": "connected",
    }


def test_readiness_when_database_unavailable():
    app.dependency_overrides[check_database_connection] = lambda: False

    response = client.get("/api/v1/ready")

    assert response.status_code == 503
    assert response.json() == {
        "status": "not_ready",
        "database": "disconnected",
    }


def test_health_when_database_unavailable():
    app.dependency_overrides[check_database_connection] = lambda: False

    response = client.get("/api/v1/health")

    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


def test_readiness_endpoint_in_openapi():
    response = client.get("/openapi.json")

    assert response.status_code == 200
    assert "/api/v1/ready" in response.json()["paths"]
