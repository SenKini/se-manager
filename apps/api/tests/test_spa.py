from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from se_manager import create_app
from se_manager.core.config import Settings


def test_spa_fallback_serves_index(settings: Settings, tmp_path: Path) -> None:
    dist = tmp_path / "web"
    (dist / "assets").mkdir(parents=True)
    (dist / "index.html").write_text(
        '<!doctype html><html><body><div id="app"></div></body></html>',
        encoding="utf-8",
    )
    (dist / "assets" / "app.js").write_text("console.log(1)", encoding="utf-8")

    app = create_app(settings.model_copy(update={"web_dist": dist}))

    with TestClient(app) as client:
        root = client.get("/")
        deep_route = client.get("/deep/spa/route")
        asset = client.get("/assets/app.js")
        health = client.get("/api/health")

    assert root.status_code == 200
    assert 'id="app"' in root.text
    assert deep_route.status_code == 200
    assert 'id="app"' in deep_route.text
    assert asset.status_code == 200
    assert health.status_code == 200
