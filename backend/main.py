from fastapi import FastAPI, HTTPException, Header, Body, Query
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
import httpx
import time
import asyncio
import os
import secrets
import logging
from typing import Any
from storage import write_point, get_history, prune_old
from articles import (
    load_articles, generate_draft, approve_draft, DraftNotFound,
    list_pending, reject_draft
)

logging.basicConfig(level=logging.INFO)
log = logging.getLogger("bitcoin-dashboard")

METRICS = ["hashrate", "miningdifficulty", "difficulty", "blockheight", "nodes", "supply"]
ADMIN_KEY = os.environ.get("ADMIN_KEY")

_cache: dict[str, tuple[float, Any]] = {}
_last_nodes: dict | None = None
_last_blocks: dict | None = None

def cache_get(key: str):
    if key in _cache:
        expires, value = _cache[key]
        if time.time() < expires:
            return value
        del _cache[key]
    return None

def cache_set(key: str, value: Any, ttl: int):
    _cache[key] = (time.time() + ttl, value)

async def fetch_json(url: str, timeout: float = 10.0):
    async with httpx.AsyncClient() as client:
        try:
            response = await client.get(url, timeout=timeout)
            response.raise_for_status()
            return response.json()
        except Exception as e:
            raise HTTPException(status_code=502, detail=f"Upstream error: {str(e)}")

async def fetch_text(url: str, timeout: float = 10.0):
    async with httpx.AsyncClient() as client:
        try:
            response = await client.get(url, timeout=timeout)
            response.raise_for_status()
            return response.text
        except Exception as e:
            raise HTTPException(status_code=502, detail=f"Upstream error: {str(e)}")

def subsidy_sats(height: int) -> int:
    halvings = height // 210_000
    if halvings >= 64:
        return 0
    return (50 * 100_000_000) >> halvings

async def sample_once():
    try:
        data = await fetch_json("https://mempool.space/api/v1/mining/hashrate/3d")
        write_point("hashrate", data["currentHashrate"])
    except Exception as e:
        log.warning("hashrate sample failed: %s", e)
    try:
        text = await fetch_text("https://blockchain.info/q/getdifficulty")
        write_point("miningdifficulty", float(text))
    except Exception as e:
        log.warning("miningdifficulty sample failed: %s", e)
    try:
        data = await fetch_json("https://mempool.space/api/v1/difficulty-adjustment")
        write_point("difficulty", data["difficultyChange"])
    except Exception as e:
        log.warning("difficulty sample failed: %s", e)
    try:
        data = await fetch_json("https://mempool.space/api/blocks/tip/height")
        height = data if isinstance(data, int) else data
        write_point("blockheight", float(height))
    except Exception as e:
        log.warning("blockheight sample failed: %s", e)
    try:
        data = await fetch_json("https://bitnodes.io/api/v1/snapshots/?limit=1", timeout=8.0)
        write_point("nodes", float(data["results"][0]["total_nodes"]))
    except Exception as e:
        log.warning("nodes sample failed: %s", e)
    try:
        data = await fetch_json("https://api.coingecko.com/api/v3/coins/bitcoin")
        write_point("supply", data["market_data"]["circulating_supply"])
    except Exception as e:
        log.warning("supply sample failed: %s", e)
    try:
        prune_old(90)
    except Exception as e:
        log.warning("prune failed: %s", e)

async def sample_loop():
    while True:
        try:
            await sample_once()
        except Exception as e:
            log.exception("sampler iteration failed: %s", e)
        await asyncio.sleep(600)

@asynccontextmanager
async def lifespan(app: FastAPI):
    task = asyncio.create_task(sample_loop())
    yield
    task.cancel()

app = FastAPI(title="Bitcoin Network Dashboard API", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/api/hashrate")
async def get_hashrate():
    cached = cache_get("hashrate")
    if cached:
        return cached
    data = await fetch_json("https://mempool.space/api/v1/mining/hashrate/3d")
    result = {"hashrate": data["currentHashrate"], "unit": "H/s"}
    cache_set("hashrate", result, 60)
    return result

@app.get("/api/miningdifficulty")
async def get_mining_difficulty():
    cached = cache_get("miningdifficulty")
    if cached:
        return cached
    text = await fetch_text("https://blockchain.info/q/getdifficulty")
    result = {"difficulty": float(text)}
    cache_set("miningdifficulty", result, 300)
    return result

@app.get("/api/difficulty")
async def get_difficulty():
    cached = cache_get("difficulty")
    if cached:
        return cached
    data = await fetch_json("https://mempool.space/api/v1/difficulty-adjustment")
    result = {
        "difficulty": data["difficultyChange"],
        "progressPercent": data["progressPercent"],
        "remainingBlocks": data["remainingBlocks"],
        "estimatedRetargetDate": data["estimatedRetargetDate"]
    }
    cache_set("difficulty", result, 60)
    return result

@app.get("/api/blockheight")
async def get_blockheight():
    cached = cache_get("blockheight")
    if cached:
        return cached
    data = await fetch_json("https://mempool.space/api/blocks/tip/height")
    height = data if isinstance(data, int) else data
    result = {"blockHeight": height}
    cache_set("blockheight", result, 15)
    return result

@app.get("/api/nodes")
async def get_nodes():
    global _last_nodes
    cached = cache_get("nodes")
    if cached:
        return cached
    try:
        data = await fetch_json("https://bitnodes.io/api/v1/snapshots/?limit=1", timeout=8.0)
        result = {"nodeCount": data["results"][0]["total_nodes"], "updated": int(time.time())}
        _last_nodes = result
        cache_set("nodes", result, 600)
        return result
    except Exception:
        if _last_nodes:
            stale = {**_last_nodes, "stale": True}
            cache_set("nodes", stale, 60)
            return stale
        raise HTTPException(status_code=503, detail="Node count unavailable")

@app.get("/api/supply")
async def get_supply():
    cached = cache_get("supply")
    if cached:
        return cached
    data = await fetch_json("https://api.coingecko.com/api/v3/coins/bitcoin")
    circulating = data["market_data"]["circulating_supply"]
    result = {
        "circulatingSupply": circulating,
        "percentMined": round((circulating / 21_000_000) * 100, 2)
    }
    cache_set("supply", result, 600)
    return result

@app.get("/api/{metric}/history")
async def metric_history(metric: str, days: int = 30):
    if metric not in METRICS:
        raise HTTPException(status_code=404, detail="Unknown metric")
    return get_history(metric, days)

@app.get("/api/blocks/recent")
async def recent_blocks(limit: int = Query(8, ge=1, le=14)):
    global _last_blocks
    cache_key = f"blocks_recent:{limit}"
    cached = cache_get(cache_key)
    height_cached = cache_get("blockheight")
    tip = height_cached.get("blockHeight") if height_cached else None
    cached_tip = cached["blocks"][-1]["height"] if cached and cached.get("blocks") else None
    if cached and (tip is None or cached_tip is None or tip <= cached_tip):
        return cached
    try:
        raw = await fetch_json("https://mempool.space/api/v1/blocks")
        take = min(len(raw), limit + 1)
        selected = list(reversed(raw[:take]))
        blocks = []
        for i, b in enumerate(selected):
            prev_ts = selected[i - 1]["timestamp"] if i > 0 else None
            interval = (b["timestamp"] - prev_ts) if prev_ts is not None else None
            extras = b.get("extras", {}) or {}
            pool = extras.get("pool") or {}
            blocks.append({
                "height": b["height"],
                "timestamp": b["timestamp"],
                "interval": interval,
                "tx_count": b.get("tx_count", 0),
                "weight": b.get("weight", 0),
                "fees_sats": extras.get("totalFees", 0),
                "subsidy_sats": subsidy_sats(b["height"]),
                "pool": {
                    "name": pool.get("name") or "Unknown",
                    "slug": pool.get("slug") or "unknown"
                }
            })
        if len(blocks) > limit:
            blocks = blocks[-limit:]
        result = {"updated": int(time.time()), "blocks": blocks}
        _last_blocks = result
        cache_set(cache_key, result, 30)
        return result
    except Exception:
        if _last_blocks:
            stale = {**_last_blocks, "stale": True}
            cache_set(cache_key, stale, 30)
            return stale
        raise HTTPException(status_code=503, detail="Recent blocks unavailable")

@app.get("/health")
async def health():
    return {"status": "ok", "cache_keys": list(_cache.keys())}

SEED_ARTICLES = []

def all_articles():
    return SEED_ARTICLES + load_articles()

@app.get("/api/articles")
async def list_articles():
    return [
        {
            "slug": a["slug"],
            "title": a["title"],
            "summary": a.get("summary", ""),
            "category": a["category"],
            "published": a["published"]
        }
        for a in all_articles()
    ]

@app.get("/api/articles/{slug}")
async def get_article(slug: str):
    for a in all_articles():
        if a["slug"] == slug:
            return a
    raise HTTPException(status_code=404, detail="Article not found")

@app.post("/api/articles/generate")
async def generate_article(
    x_admin_key: str | None = Header(default=None),
    body: dict = Body(default={})
):
    if not ADMIN_KEY or not x_admin_key or not secrets.compare_digest(x_admin_key, ADMIN_KEY):
        raise HTTPException(status_code=401, detail="Unauthorized")
    prompt = body.get("prompt", "").strip()
    if not prompt:
        raise HTTPException(status_code=400, detail="prompt required")
    try:
        return await generate_draft(prompt)
    except Exception as e:
        log.exception("generation failed")
        raise HTTPException(status_code=502, detail=str(e))

@app.post("/api/articles/approve")
async def approve_article(
    x_admin_key: str | None = Header(default=None),
    body: dict = Body(default={})
):
    if not ADMIN_KEY or not x_admin_key or not secrets.compare_digest(x_admin_key, ADMIN_KEY):
        raise HTTPException(status_code=401, detail="Unauthorized")
    draft_id = body.get("draft_id", "").strip()
    override = bool(body.get("override", False))
    if not draft_id:
        raise HTTPException(status_code=400, detail="draft_id required")
    try:
        article = await approve_draft(draft_id, override=override)
        return {"status": "approved", "article": article}
    except DraftNotFound:
        raise HTTPException(status_code=404, detail="draft not found")
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        log.exception("approve failed")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/articles/pending")
async def get_pending(x_admin_key: str | None = Header(default=None)):
    if not ADMIN_KEY or not x_admin_key or not secrets.compare_digest(x_admin_key, ADMIN_KEY):
        raise HTTPException(status_code=401, detail="Unauthorized")
    return list_pending()

@app.post("/api/articles/reject")
async def reject_article(
    x_admin_key: str | None = Header(default=None),
    body: dict = Body(default={})
):
    if not ADMIN_KEY or not x_admin_key or not secrets.compare_digest(x_admin_key, ADMIN_KEY):
        raise HTTPException(status_code=401, detail="Unauthorized")
    draft_id = body.get("draft_id", "").strip()
    if not draft_id:
        raise HTTPException(status_code=400, detail="draft_id required")
    if not reject_draft(draft_id):
        raise HTTPException(status_code=404, detail="draft not found")
    return {"status": "rejected", "draft_id": draft_id}
