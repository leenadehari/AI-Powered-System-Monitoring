from fastapi.testclient import TestClient
from app.main import app


def test_health_endpoint():
    client = TestClient(app)
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_public_config_has_no_secrets():
    client = TestClient(app)
    response = client.get("/api/v1/config")
    assert response.status_code == 200
    assert "llm_api_key" not in response.json()
