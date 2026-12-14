"""Article routes through FastAPI. No network."""
import pytest

pytest.importorskip("fastapi")
from fastapi.testclient import TestClient  # noqa: E402

import main  # noqa: E402

client = TestClient(main.app)


def test_pending_route_is_not_shadowed_by_article_slug(monkeypatch):
    # /api/articles/{slug} must not swallow /api/articles/pending.
    monkeypatch.setenv("ADMIN_KEY", "k")
    monkeypatch.setattr(main, "list_pending", lambda: [])
    r = client.get("/api/articles/pending", headers={"X-Admin-Key": "k"})
    assert r.status_code == 200 and r.json() == []
    assert client.get("/api/articles/pending").status_code == 401


@pytest.fixture
def keys(monkeypatch):
    monkeypatch.setenv("ADMIN_KEY", "publish-key")
    monkeypatch.setenv("DRAFTS_KEY", "drafts-key")
    for name in ("ADMIN_KEY_OLD", "DRAFTS_KEY_OLD"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setattr(main, "list_pending", lambda: [])


def approve(key):
    headers = {"X-Admin-Key": key} if key is not None else {}
    return client.post("/api/articles/approve", headers=headers, json={"draft_id": ""})


def test_drafts_key_can_list_but_not_publish(keys):
    assert client.get("/api/articles/pending", headers={"X-Admin-Key": "drafts-key"}).status_code == 200
    assert approve("drafts-key").status_code == 403


def test_publish_key_passes_the_gate(keys):
    # 400 = past the key check, stopped by the empty draft_id.
    assert approve("publish-key").status_code == 400
    assert client.get("/api/articles/pending", headers={"X-Admin-Key": "publish-key"}).status_code == 200


def test_missing_or_wrong_key_is_401(keys):
    assert approve(None).status_code == 401
    assert approve("wrong").status_code == 401
    assert client.get("/api/articles/pending", headers={"X-Admin-Key": "wrong"}).status_code == 401


def test_old_keys_work_during_rotation(keys, monkeypatch):
    monkeypatch.setenv("ADMIN_KEY_OLD", "old-publish")
    monkeypatch.setenv("DRAFTS_KEY_OLD", "old-drafts")
    assert approve("old-publish").status_code == 400
    assert approve("old-drafts").status_code == 403
    assert client.get("/api/articles/pending", headers={"X-Admin-Key": "old-drafts"}).status_code == 200


def test_no_keys_configured_refuses_everything(monkeypatch):
    for name in ("ADMIN_KEY", "ADMIN_KEY_OLD", "DRAFTS_KEY", "DRAFTS_KEY_OLD"):
        monkeypatch.delenv(name, raising=False)
    assert approve("").status_code == 401
    assert approve("anything").status_code == 401


def test_blank_key_never_matches(keys, monkeypatch):
    monkeypatch.setenv("DRAFTS_KEY", "")
    assert client.get("/api/articles/pending", headers={"X-Admin-Key": ""}).status_code == 401
