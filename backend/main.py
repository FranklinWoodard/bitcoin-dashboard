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

# --- Article prototype (backend only) ---

ARTICLES = [
    {
        "slug": "node-runner-nairobi",
        "title": "Running a full node in Nairobi",
        "summary": "A software developer keeps a complete copy of the Bitcoin ledger on a small computer at home.",
        "category": "In the wild",
        "published": "2026-12-01",
        "author": "Composite example",
        "sources": [
            {"title": "Common personal node setups (public descriptions)", "url": "https://bitcoin.org/en/full-node"}
        ],
        "body": "**Composite example based on reported patterns.**\n\nIn Nairobi, a developer runs a full Bitcoin node on a refurbished mini-PC. The machine holds every transaction ever confirmed and checks each new block against the rules.\n\nWhen local payment apps occasionally experience outages, the node still relays and verifies without asking permission. The operator does not mine; the value is the independent copy of the ledger and the ability to broadcast transactions directly.\n\n{{metric:nodes}}\n\nThis is a composite drawn from publicly described personal node setups. No private individual is identified.",
        "why_it_mattered": "An individual can enforce the same rules as every other participant without relying on a company or government server.",
        "notes": "Composite example based on reported patterns. No private details."
    },
    {
        "slug": "remittance-patterns",
        "title": "Sending value across borders without a bank",
        "summary": "Families use Bitcoin to move money from overseas work back home when traditional channels are slow or expensive.",
        "category": "In the wild",
        "published": "2026-12-02",
        "author": "Composite example",
        "sources": [
            {"title": "World Bank remittance data (general patterns)", "url": "https://www.worldbank.org/en/topic/migrationremittancesdiasporaissues"}
        ],
        "body": "**Composite example based on reported patterns.**\n\nWorkers abroad send part of each paycheck home. Bank wires can take days and charge high fees. Some families instead buy a small amount of bitcoin through a local service and the recipients sell it for local currency through a trusted contact. The transfer settles in minutes on the Bitcoin network. Neither side needs an account at the same institution.\n\n{{metric:supply}}\n\nThis is a composite of commonly reported remittance patterns. Figures are illustrative.",
        "why_it_mattered": "The network moves value according to its own rules, independent of any single country's banking hours or correspondent relationships.",
        "notes": "Composite example based on reported patterns. Figures are illustrative."
    }
]

@app.get("/api/articles")
async def list_articles():
    return [
        {
            "slug": a["slug"],
            "title": a["title"],
            "summary": a["summary"],
            "category": a["category"],
            "published": a["published"]
        }
        for a in ARTICLES
    ]

@app.get("/api/articles/{slug}")
async def get_article(slug: str):
    for a in ARTICLES:
        if a["slug"] == slug:
            return a
    raise HTTPException(status_code=404, detail="Article not found")

# Placeholder for structured LLM generation + trivial eval.
# Real implementation will call an LLM with a schema and validate output.
# Must require an admin key before any real LLM call.
@app.post("/api/articles/generate")
async def generate_article_placeholder():
    return {
        "status": "not_implemented",
        "message": "Structured generation + eval will be added behind this endpoint. Requires admin key. Frontend never calls LLMs."
    }
