import time
import pytest
import storage
from storage import write_point, get_history

@pytest.fixture(autouse=True)
def temp_db(tmp_path, monkeypatch):
    monkeypatch.setattr(storage, "DB_PATH", tmp_path / "test.db")

def test_empty_then_roundtrip():
    assert get_history("hashrate", 30) == []
    now = int(time.time())
    write_point("hashrate", 100.0, now - 100)
    write_point("hashrate", 110.0, now - 50)
    hist = get_history("hashrate", 1)
    assert len(hist) >= 1
    assert "t" in hist[0] and "v" in hist[0]

def test_bucket_average():
    now = int(time.time())
    # two points that fall in the same 4h-ish bucket for days=1
    write_point("hashrate", 100.0, now - 10)
    write_point("hashrate", 200.0, now - 5)
    hist = get_history("hashrate", 1)
    assert len(hist) == 1
    assert hist[0]["v"] == 150.0

def test_unknown_metric_empty():
    assert get_history("not-a-metric", 30) == []
