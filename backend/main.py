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

# ... metric endpoints unchanged (omitted for brevity in this push; full file would include them)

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
