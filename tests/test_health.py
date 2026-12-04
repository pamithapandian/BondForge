from fastapi.testclient import TestClient

from bondforge.main import create_app
from bondforge.schemas.health import HealthResponse


def test_health_returns_ok() -> None:
    response = TestClient(create_app()).get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "app_name": "BondForge"}
    assert HealthResponse.model_validate(response.json()).status == "ok"
