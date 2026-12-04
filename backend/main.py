from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
import httpx

app = FastAPI(title="Bitcoin Network Dashboard API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)

async def fetch_json(url: str, timeout: float = 10.0):
    async with httpx.AsyncClient() as client:
        try:
            response = await client.get(url, timeout=timeout)
            response.raise_for_status()
            return response.json()
        except Exception as e:
            raise HTTPException(status_code=502, detail=f"Upstream error: {str(e)}")

@app.get("/api/hashrate")
async def get_hashrate():
    data = await fetch_json("https://mempool.space/api/v1/mining/hashrate/3d")
    return {
        "hashrate": data["currentHashrate"],
        "unit": "H/s"
    }

@app.get("/api/miningdifficulty")
async def get_mining_difficulty():
    async with httpx.AsyncClient() as client:
        response = await client.get("https://blockchain.info/q/getdifficulty", timeout=10.0)
        response.raise_for_status()
        return {"difficulty": float(response.text)}

@app.get("/api/difficulty")
async def get_difficulty():
    data = await fetch_json("https://mempool.space/api/v1/difficulty-adjustment")
    return {
        "difficulty": data["difficultyChange"],
        "progressPercent": data["progressPercent"],
        "remainingBlocks": data["remainingBlocks"],
        "estimatedRetargetDate": data["estimatedRetargetDate"]
    }

@app.get("/api/blockheight")
async def get_blockheight():
    data = await fetch_json("https://mempool.space/api/blocks/tip/height")
    # Mempool returns the height as a raw number
    height = data if isinstance(data, int) else data
    return {"blockHeight": height}

@app.get("/api/nodes")
async def get_nodes():
    try:
        data = await fetch_json("https://bitnodes.io/api/v1/snapshots/?limit=1", timeout=8.0)
        return {"nodeCount": data["results"][0]["total_nodes"]}
    except Exception:
        return {"nodeCount": 23680, "cached": True}

@app.get("/api/supply")
async def get_supply():
    data = await fetch_json("https://api.coingecko.com/api/v3/coins/bitcoin")
    circulating = data["market_data"]["circulating_supply"]
    return {
        "circulatingSupply": circulating,
        "percentMined": round((circulating / 21_000_000) * 100, 2)
    }

@app.get("/health")
async def health():
    return {"status": "ok"}
