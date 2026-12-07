"""Recent-blocks helpers (#12). Pure functions, no network."""
from blocks import build_recent_blocks, cache_is_fresh, subsidy_sats, issued_sats


def raw_blocks(n, tip=900_000, start_ts=1_800_000_000, gap=600):
    """mempool.space-style list, newest first."""
    out = []
    for i in range(n):
        h = tip - i
        out.append({
            "height": h,
            "timestamp": start_ts - i * gap,
            "tx_count": 3000 + i,
            "weight": 3_990_000,
            "extras": {"totalFees": 4_000_000, "pool": {"name": "Foundry USA", "slug": "foundryusa"}},
        })
    return out


def test_subsidy_at_halving_boundaries():
    assert subsidy_sats(0) == 5_000_000_000
    assert subsidy_sats(839_999) == 625_000_000      # 6.25 BTC
    assert subsidy_sats(840_000) == 312_500_000      # 3.125 BTC
    assert subsidy_sats(1_050_000) == 156_250_000    # 1.5625 BTC
    assert subsidy_sats(64 * 210_000) == 0


def test_shape_and_order():
    blocks = build_recent_blocks(raw_blocks(15), 8)
    assert len(blocks) == 8
    assert [b["height"] for b in blocks] == list(range(899_993, 900_001))  # oldest first, newest last
    b = blocks[-1]
    assert set(b) == {"height", "timestamp", "interval", "tx_count", "weight", "fees_sats", "subsidy_sats", "pool"}
    assert b["fees_sats"] == 4_000_000 and b["subsidy_sats"] == 312_500_000
    assert b["pool"] == {"name": "Foundry USA", "slug": "foundryusa"}


def test_intervals_use_extra_block():
    blocks = build_recent_blocks(raw_blocks(15, gap=600), 8)
    assert all(b["interval"] == 600 for b in blocks)  # the oldest shown block has a predecessor too


def test_interval_null_without_predecessor():
    blocks = build_recent_blocks(raw_blocks(8), 8)
    assert blocks[0]["interval"] is None
    assert all(b["interval"] == 600 for b in blocks[1:])


def test_negative_interval_kept():
    raw = raw_blocks(3)
    raw[0]["timestamp"] = raw[1]["timestamp"] - 120  # newest block stamped before its parent
    assert build_recent_blocks(raw, 2)[-1]["interval"] == -120


def test_missing_extras_defaults():
    raw = [{"height": 10, "timestamp": 100}, {"height": 9, "timestamp": 40}]
    b = build_recent_blocks(raw, 1)[0]
    assert b["pool"] == {"name": "Unknown", "slug": "unknown"}
    assert b["fees_sats"] == 0 and b["tx_count"] == 0 and b["weight"] == 0
    assert b["interval"] == 60


def test_cache_is_fresh():
    cached = {"blocks": [{"height": 99}, {"height": 100}]}
    assert cache_is_fresh(None, 100) is False
    assert cache_is_fresh(cached, None) is True     # tip unknown: trust the cache
    assert cache_is_fresh(cached, 100) is True
    assert cache_is_fresh(cached, 101) is False     # a newer block exists
    assert cache_is_fresh({"blocks": []}, 101) is True


def test_issued_sats_known_heights():
    assert issued_sats(0) == 50 * 100_000_000
    assert issued_sats(209_999) == 10_500_000 * 100_000_000
    assert issued_sats(210_000) == 10_500_025 * 100_000_000
    assert issued_sats(839_999) == 19_687_500 * 100_000_000
    assert issued_sats(840_000) == int(19_687_503.125 * 100_000_000)
    assert issued_sats(978_943) == 20_121_700 * 100_000_000
    assert issued_sats(100_000_000) == 20_999_999_97690000
