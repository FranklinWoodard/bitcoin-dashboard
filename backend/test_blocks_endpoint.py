"""GET /api/blocks/recent through FastAPI, with the upstream call faked."""
import pytest

pytest.importorskip("fastapi")
from fastapi.testclient import TestClient  # noqa: E402

import main  # noqa: E402
from test_blocks import raw_blocks  # noqa: E402

# Not used as a context manager, so the lifespan (background sampler) never starts.
client = TestClient(main.app)


@pytest.fixture(autouse=True)
def reset_state():
    main._cache.clear()
    main._last_blocks.clear()
    yield
    main._cache.clear()
    main._last_blocks.clear()


def upstream(monkeypatch, result=None, error=None, calls=None):
    async def fake_fetch_json(url, timeout=10.0):
        if calls is not None:
            calls.append(url)
        if error:
            raise error
        return result
    monkeypatch.setattr(main, "fetch_json", fake_fetch_json)


def test_returns_blocks(monkeypatch):
    upstream(monkeypatch, raw_blocks(15))
    r = client.get("/api/blocks/recent?limit=8")
    assert r.status_code == 200
    body = r.json()
    assert len(body["blocks"]) == 8 and isinstance(body["updated"], int)
    assert body["blocks"][-1]["height"] == 900_000
    assert "stale" not in body


@pytest.mark.parametrize("limit", [0, 15, -1])
def test_limit_out_of_range_rejected(monkeypatch, limit):
    upstream(monkeypatch, raw_blocks(15))
    assert client.get(f"/api/blocks/recent?limit={limit}").status_code == 422


def test_cache_reused_until_newer_tip(monkeypatch):
    calls = []
    upstream(monkeypatch, raw_blocks(15), calls=calls)
    client.get("/api/blocks/recent")
    client.get("/api/blocks/recent")
    assert len(calls) == 1
    main.cache_set("blockheight", {"blockHeight": 900_001}, 15)  # a newer block is known
    client.get("/api/blocks/recent")
    assert len(calls) == 2


def test_stale_fallback(monkeypatch):
    upstream(monkeypatch, raw_blocks(15))
    client.get("/api/blocks/recent")
    main._cache.clear()
    upstream(monkeypatch, error=RuntimeError("mempool down"))
    r = client.get("/api/blocks/recent")
    assert r.status_code == 200 and r.json()["stale"] is True


def test_503_when_never_succeeded(monkeypatch):
    upstream(monkeypatch, error=RuntimeError("mempool down"))
    assert client.get("/api/blocks/recent").status_code == 503

