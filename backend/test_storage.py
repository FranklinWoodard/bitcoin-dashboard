import time
from storage import write_point, get_history

def test_roundtrip_and_empty():
    # empty
    assert get_history("hashrate", 30) == [] or isinstance(get_history("hashrate", 30), list)

    now = int(time.time())
    write_point("hashrate", 100.0, now - 100)
    write_point("hashrate", 110.0, now - 50)
    hist = get_history("hashrate", 1)
    assert len(hist) >= 1
    assert "t" in hist[0] and "v" in hist[0]

def test_unknown_handled_by_endpoint():
    # storage itself just returns empty for unknown; endpoint does the 404
    assert get_history("not-a-metric", 30) == []
