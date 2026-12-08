"""Article routes through FastAPI. No network."""
import pytest

pytest.importorskip("fastapi")
from fastapi.testclient import TestClient  # noqa: E402

import main  # noqa: E402

client = TestClient(main.app)


def test_pending_route_is_not_shadowed_by_article_slug(monkeypatch):
    # /api/articles/{slug} must not swallow /api/articles/pending.
    monkeypatch.setattr(main, "ADMIN_KEY", "k")
    monkeypatch.setattr(main, "list_pending", lambda: [])
    r = client.get("/api/articles/pending", headers={"X-Admin-Key": "k"})
    assert r.status_code == 200 and r.json() == []
    assert client.get("/api/articles/pending").status_code == 401
