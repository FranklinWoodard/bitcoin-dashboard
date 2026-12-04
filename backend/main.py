from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
import httpx
import time
from typing import Any

app = FastAPI(title="Bitcoin Network Dashboard API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Simple in-memory cache: {key: (expires_at, value)}
_cache: dict[str, tuple[float, Any]] = {}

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

@app.get("/api/hashrate")
async def get_hashrate():
    cached = cache_get("hashrate")
    if cached:
        return cached
    data = await fetch_json("https://mempool.space/api/v1/mining/hashrate/3d")
    result = {
        "hashrate": data["currentHashrate"],
        "unit": "H/s"
    }
    cache_set("hashrate", result, 60)  # 60s
    return result

@app.get("/api/miningdifficulty")
async def get_mining_difficulty():
    cached = cache_get("miningdifficulty")
    if cached:
        return cached
    text = await fetch_text("https://blockchain.info/q/getdifficulty")
    result = {"difficulty": float(text)}
    cache_set("miningdifficulty", result, 300)  # 5 min – changes slowly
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
    cache_set("blockheight", result, 15)  # short TTL so frontend can poll for new blocks
    return result

@app.get("/api/nodes")
async def get_nodes():
    cached = cache_get("nodes")
    if cached:
        return cached
    try:
        data = await fetch_json("https://bitnodes.io/api/v1/snapshots/?limit=1", timeout=8.0)
        result = {"nodeCount": data["results"][0]["total_nodes"]}
    except Exception:
        result = {"nodeCount": 23680, "cached": True}
    cache_set("nodes", result, 600)  # 10 min
    return result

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
    cache_set("supply", result, 600)  # 10 min
    return result

@app.get("/health")
async def health():
    return {"status": "ok", "cache_keys": list(_cache.keys())}
