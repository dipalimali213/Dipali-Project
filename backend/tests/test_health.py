from fastapi.testclient import TestClient

from app.main import create_application


client = TestClient(create_application())


def test_health_endpoint() -> None:
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
