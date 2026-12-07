"""Pure helpers for GET /api/blocks/recent (#12) and supply calculation (#20). No I/O, so they're easy to test."""

SATS_PER_BTC = 100_000_000
HALVING_INTERVAL = 210_000


def subsidy_sats(height: int) -> int:
    """New-coin reward for a block, in sats: 50 BTC halved every 210,000 blocks."""
    halvings = height // HALVING_INTERVAL
    if halvings >= 64:
        return 0
    return (50 * SATS_PER_BTC) >> halvings


def issued_sats(height: int) -> int:
    """Total sats issued by the protocol schedule at the given height.

    Counts height + 1 blocks (genesis is height 0). Integer arithmetic only.
    """
    if height < 0:
        return 0
    blocks = height + 1
    total = 0
    era = 0
    while blocks > 0 and era < 64:
        in_era = min(blocks, HALVING_INTERVAL)
        subsidy = (50 * SATS_PER_BTC) >> era
        total += in_era * subsidy
        blocks -= in_era
        era += 1
    return total


def build_recent_blocks(raw: list[dict], limit: int) -> list[dict]:
    """Turn mempool.space /api/v1/blocks output (newest first) into the API shape.

    Returns up to `limit` blocks, oldest first, newest last. Uses one extra block,
    when available, so the oldest returned block still has an interval. If it
    isn't available, that block's interval is None rather than a made-up 0.
    Intervals can be negative: miners set timestamps and they aren't strictly ordered.
    """
    selected = list(reversed(raw[: limit + 1]))  # oldest first
    blocks = []
    for i, b in enumerate(selected):
        prev_ts = selected[i - 1]["timestamp"] if i > 0 else None
        extras = b.get("extras") or {}
        pool = extras.get("pool") or {}
        blocks.append({
            "height": b["height"],
            "timestamp": b["timestamp"],
            "interval": b["timestamp"] - prev_ts if prev_ts is not None else None,
            "tx_count": b.get("tx_count", 0),
            "weight": b.get("weight", 0),
            "fees_sats": extras.get("totalFees", 0),
            "subsidy_sats": subsidy_sats(b["height"]),
            "pool": {
                "name": pool.get("name") or "Unknown",
                "slug": pool.get("slug") or "unknown",
            },
        })
    return blocks[-limit:]


def cache_is_fresh(cached: dict | None, tip: int | None) -> bool:
    """Use the cached response unless we know of a newer block than its newest one."""
    if not cached:
        return False
    blocks = cached.get("blocks") or []
    if tip is None or not blocks:
        return True
    return tip <= blocks[-1]["height"]
