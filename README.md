# Bitcoin Network Dashboard

A full-stack, educational Bitcoin network dashboard displaying live blockchain data. Built to inform skeptics — not hype Bitcoin, but show what makes it fundamentally different from every financial system that came before it.

## Current Status

Live data fetching for the six core network metrics is working (hashrate, mining difficulty, next difficulty adjustment, block height, node count, circulating supply). Backend proxies with in-memory TTL caching. Frontend polls at appropriate intervals, shows last-updated times, and marks cards stale when a refresh fails. Block height change detection is in place for the upcoming pulse animation.

Next: harden data layer (caching + polling), add educational tooltips, block pulse, DCA calculator, and Bitcoin in the Wild stories.

## Tech Stack

- **Frontend:** React 19 + Vite
- **Backend:** FastAPI (Python)
- **Data:** Mempool.space, Blockchain.info, Bitnodes.io, CoinGecko (free public APIs)

## Architecture

The React frontend never calls Bitcoin APIs directly. All data flows through the FastAPI backend, which acts as a proxy and caching layer. This design allows a future swap to a self-hosted Bitcoin node with zero frontend changes required.

## Running Locally

**Requirements:** Python 3.12+, Node.js 18+

**Backend:**
```bash
cd backend
python3 -m venv venv
source venv/bin/activate  # or venv\Scripts\activate on Windows
pip install -r requirements.txt
uvicorn main:app --reload
```

Backend runs at `http://127.0.0.1:8000`

**Frontend:**
```bash
cd frontend
npm install
npm run dev
```

Frontend runs at `http://localhost:5173`

## Roadmap

- [x] Live data fetching for core metrics
- [x] Hardened data layer (caching, polling, graceful degradation)
- [ ] Educational tooltips (Proof of Work, Consensus, Immutability)
- [ ] Block height pulse animation on new block detection
- [ ] DCA Investment Calculator (Geometric Brownian Motion model)
- [ ] Bitcoin in the Wild — real-world sovereignty stories
- [ ] Light mode toggle
- [ ] Deployment
