from fastapi.testclient import TestClient

from app.config import get_settings
from app.main import app

client = TestClient(app)


def test_root_endpoint():
    response = client.get("/")

    assert response.status_code == 200
    assert response.json() == {
        "message": "Welcome to Self-Healing Platform",
        "version": get_settings().app_version,
    }


def test_health_endpoint():
    response = client.get("/api/v1/health")
    settings = get_settings()

    assert response.status_code == 200
    assert response.json() == {
        "status": "healthy",
        "application": settings.app_name,
        "version": settings.app_version,
        "environment": settings.app_env,
    }


def test_swagger_documentation():
    response = client.get("/docs")

    assert response.status_code == 200


def test_openapi_schema():
    response = client.get("/openapi.json")

    assert response.status_code == 200
    assert "/api/v1/health" in response.json()["paths"]


def test_unknown_endpoint():
    response = client.get("/invalid-endpoint")

    assert response.status_code == 404
