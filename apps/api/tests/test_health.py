from __future__ import annotations

from fastapi.testclient import TestClient

from se_manager import create_app
from se_manager.core.config import Settings


def test_health_reports_ok(settings: Settings) -> None:
    with TestClient(create_app(settings)) as client:
        response = client.get("/api/health")

    assert response.status_code == 200
    assert response.json()["status"] == "ok"
