from fastapi import FastAPI, HTTPException, Header, Body, Query, BackgroundTasks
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
from blocks import build_recent_blocks, cache_is_fresh, issued_sats
from articles import (
    load_articles, generate_draft, approve_draft, DraftNotFound,
    list_pending, reject_draft, describe_error,
    start_generation, run_generation_background, mark_leftover_running_failed
)

logging.basicConfig(level=logging.INFO)
log = logging.getLogger("bitcoin-dashboard")

METRICS = ["hashrate", "miningdifficulty", "difficulty", "blockheight", "nodes", "supply"]
# Two key scopes, both sent as the X-Admin-Key header.
#   publish: ADMIN_KEY (and ADMIN_KEY_OLD during a rotation) can do everything, including approve.
#   drafts:  DRAFTS_KEY (and DRAFTS_KEY_OLD) can generate, list and reject drafts, never publish.
# Keys are read on every request, so tests and rotations need no module reload.
SCOPE_KEYS = {
    "publish": ("ADMIN_KEY", "ADMIN_KEY_OLD"),
    "drafts": ("DRAFTS_KEY", "DRAFTS_KEY_OLD"),
}

def _key_matches(given: str, names: tuple[str, ...]) -> bool:
    matched = False
    for name in names:
        expected = os.environ.get(name, "").strip()
        # Compare every configured key (no early exit) in constant time.
        if expected and secrets.compare_digest(given.encode(), expected.encode()):
            matched = True
    return matched

def require_admin(x_admin_key: str | None, scope: str) -> None:
    """401 if the key matches no scope; 403 if it is a drafts key used for a publish action.
    Unset keys never match, so with no keys configured every admin request is refused."""
    if not x_admin_key:
        raise HTTPException(status_code=401, detail="Unauthorized")
    if _key_matches(x_admin_key, SCOPE_KEYS["publish"]):
        return
    if _key_matches(x_admin_key, SCOPE_KEYS["drafts"]):
        if scope == "drafts":
            return
        raise HTTPException(status_code=403, detail="This key can't publish")
    raise HTTPException(status_code=401, detail="Unauthorized")

_cache: dict[str, tuple[float, Any]] = {}
_last_nodes: dict | None = None
_last_blocks: dict[int, dict] = {}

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

async def current_height() -> dict:
    cached = cache_get("blockheight")
    if cached:
        return cached
    data = await fetch_json("https://mempool.space/api/blocks/tip/height")
    height = int(data)
    result = {"blockHeight": height, "updated": int(time.time())}
    cache_set("blockheight", result, 15)
    return result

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
    height = None
    try:
        h = await current_height()
        height = h["blockHeight"]
        write_point("blockheight", float(height))
    except Exception as e:
        log.warning("blockheight sample failed: %s", e)
    try:
        data = await fetch_json("https://btcnodes.io/api/v1/snapshots/latest/", timeout=8.0)
        write_point("nodes", float(data["total_nodes"]))
    except Exception as e:
        log.warning("nodes sample failed: %s", e)
    if height is not None:
        try:
            sats = issued_sats(int(height))
            write_point("supply", sats / 100_000_000)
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
    mark_leftover_running_failed()
    task = asyncio.create_task(sample_loop())
    yield
    task.cancel()

app = FastAPI(title="Bitcoin Network Dashboard API", lifespan=lifespan)

# Browser origins allowed to call the API. Local dev by default; add the production
# site at deploy time, e.g. ALLOWED_ORIGINS="https://franklinwoodard.com".
DEFAULT_ORIGINS = ["http://localhost:5173", "http://127.0.0.1:5173"]
ALLOWED_ORIGINS = DEFAULT_ORIGINS + [
    o.strip() for o in os.environ.get("ALLOWED_ORIGINS", "").split(",") if o.strip()
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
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
    return await current_height()

@app.get("/api/nodes")
async def get_nodes():
    global _last_nodes
    cached = cache_get("nodes")
    if cached:
        return cached
    try:
        data = await fetch_json("https://btcnodes.io/api/v1/snapshots/latest/", timeout=8.0)
        result = {"nodeCount": data["total_nodes"], "updated": int(time.time())}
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
    height_data = await current_height()
    height = height_data["blockHeight"]
    sats = issued_sats(int(height))
    result = {
        "circulatingSupply": sats / 100_000_000,
        "percentMined": round((sats / 100_000_000 / 21_000_000) * 100, 2),
        "issuedSats": sats,
        "height": height,
        "basis": "protocol_schedule",
        "updated": height_data["updated"]
    }
    if height_data.get("stale"):
        result["stale"] = True
    return result

@app.get("/api/{metric}/history")
async def metric_history(metric: str, days: int = 30):
    if metric not in METRICS:
        raise HTTPException(status_code=404, detail="Unknown metric")
    return get_history(metric, days)

@app.get("/api/blocks/recent")
async def recent_blocks(limit: int = Query(8, ge=1, le=14)):
    cache_key = f"blocks_recent:{limit}"
    cached = cache_get(cache_key)
    height_cached = cache_get("blockheight")
    tip = height_cached.get("blockHeight") if height_cached else None
    if cached and (cached.get("stale") or cache_is_fresh(cached, tip)):
        return cached
    try:
        raw = await fetch_json("https://mempool.space/api/v1/blocks")
        result = {"updated": int(time.time()), "blocks": build_recent_blocks(raw, limit)}
        _last_blocks[limit] = result
        cache_set(cache_key, result, 30)
        return result
    except Exception:
        last = _last_blocks.get(limit)
        if last:
            stale = {**last, "stale": True}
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

# Must be registered before /api/articles/{slug}: FastAPI matches routes in order,
# so otherwise "pending" is treated as an article slug and returns 404.
@app.get("/api/articles/pending")
async def get_pending(x_admin_key: str | None = Header(default=None)):
    require_admin(x_admin_key, "drafts")
    return list_pending()

@app.get("/api/articles/{slug}")
async def get_article(slug: str):
    for a in all_articles():
        if a["slug"] == slug:
            return a
    raise HTTPException(status_code=404, detail="Article not found")

@app.post("/api/articles/generate")
async def generate_article(
    background_tasks: BackgroundTasks,
    x_admin_key: str | None = Header(default=None),
    body: dict = Body(default={})
):
    require_admin(x_admin_key, "drafts")
    prompt = body.get("prompt", "").strip()
    if not prompt:
        raise HTTPException(status_code=400, detail="prompt required")
    draft_id = start_generation(prompt)
    background_tasks.add_task(run_generation_background, draft_id, prompt)
    return {"draft_id": draft_id, "status": "running"}

@app.post("/api/articles/approve")
async def approve_article(
    x_admin_key: str | None = Header(default=None),
    body: dict = Body(default={})
):
    require_admin(x_admin_key, "publish")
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
        msg = str(e)
        if "still generating" in msg:
            raise HTTPException(status_code=409, detail=msg)
        raise HTTPException(status_code=400, detail=msg)
    except Exception as e:
        log.exception("approve failed")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/articles/reject")
async def reject_article(
    x_admin_key: str | None = Header(default=None),
    body: dict = Body(default={})
):
    require_admin(x_admin_key, "drafts")
    draft_id = body.get("draft_id", "").strip()
    if not draft_id:
        raise HTTPException(status_code=400, detail="draft_id required")
    pending = list_pending()
    item = next((p for p in pending if p["draft_id"] == draft_id), None)
    if item and item.get("status") == "running":
        raise HTTPException(status_code=409, detail="draft is still generating")
    if not reject_draft(draft_id):
        raise HTTPException(status_code=404, detail="draft not found")
    return {"status": "rejected", "draft_id": draft_id}
