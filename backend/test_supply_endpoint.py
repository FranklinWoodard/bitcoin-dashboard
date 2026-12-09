"""GET /api/supply through FastAPI, with the block-height lookup faked.

The arithmetic itself is covered in test_blocks.py (issued_sats); these tests
cover the endpoint: response shape, units, staleness and upstream failure.
"""
import pytest

pytest.importorskip("fastapi")
from fastapi.testclient import TestClient  # noqa: E402

import main  # noqa: E402

# Not used as a context manager, so the lifespan (background sampler) never starts.
client = TestClient(main.app)


@pytest.fixture(autouse=True)
def reset_cache():
    main._cache.clear()
    yield
    main._cache.clear()


def upstream_height(monkeypatch, height=None, error=None, calls=None):
    async def fake_fetch_json(url, timeout=10.0):
        if calls is not None:
            calls.append(url)
        if error:
            raise error
        return height
    monkeypatch.setattr(main, "fetch_json", fake_fetch_json)


def test_supply_from_height(monkeypatch):
    upstream_height(monkeypatch, 978_943)
    r = client.get("/api/supply")
    assert r.status_code == 200
    body = r.json()
    assert body["issuedSats"] == 20_121_700 * 100_000_000
    assert body["circulatingSupply"] == 20_121_700.0
    assert body["percentMined"] == 95.82
    assert body["height"] == 978_943
    assert body["basis"] == "protocol_schedule"
    assert isinstance(body["updated"], int)
    assert "stale" not in body


def test_supply_at_first_halving_boundary(monkeypatch):
    # Block 210,000 is the first block paying 25 BTC.
    upstream_height(monkeypatch, 210_000)
    body = client.get("/api/supply").json()
    assert body["issuedSats"] == 10_500_025 * 100_000_000


def test_supply_reuses_cached_height(monkeypatch):
    calls = []
    upstream_height(monkeypatch, 978_943, calls=calls)
    client.get("/api/supply")
    client.get("/api/supply")
    assert len(calls) == 1


def test_stale_height_marks_supply_stale(monkeypatch):
    async def stale_height():
        return {"blockHeight": 978_943, "updated": 1_700_000_000, "stale": True}
    monkeypatch.setattr(main, "current_height", stale_height)
    body = client.get("/api/supply").json()
    assert body["stale"] is True
    assert body["updated"] == 1_700_000_000


def test_upstream_failure_is_502(monkeypatch):
    upstream_height(monkeypatch, error=main.HTTPException(status_code=502, detail="Upstream error: boom"))
    r = client.get("/api/supply")
    assert r.status_code == 502
