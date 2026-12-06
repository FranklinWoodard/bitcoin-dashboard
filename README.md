# Bitcoin Network Dashboard

A full-stack, educational Bitcoin network dashboard displaying live blockchain data. Built to inform skeptics — not hype Bitcoin, but show what makes it fundamentally different from every financial system that came before it.

## Current Status

Multi-page site (home, network, articles, article reader, about) built to the design system in `docs/design.md`. Live data for six network metrics with backend caching, a single shared frontend poller, last-updated times and stale indicators. Explainers for every metric. Article prototype and 30-day metric history are in progress (see open issues).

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

The frontend talks only to the backend. Point it somewhere other than `http://127.0.0.1:8000` with `VITE_API_URL` (e.g. in `frontend/.env.local`).

**Deploying:** the frontend uses client-side routing, so the host must serve `index.html` for every path (an "SPA rewrite"). The backend's CORS allowlist must include the production origin.

## Roadmap

- [x] Live data fetching for core metrics
- [x] Hardened data layer (caching, polling, graceful degradation)
- [x] Educational tooltips (Proof of Work, Consensus, Immutability)
- [x] New-block pulse on the supply figure
- [x] Design system and multi-page layout (`docs/design.md`)
- [ ] 30-day metric history and sparklines
- [ ] Bitcoin in the Wild articles
- [ ] DCA Investment Calculator (Geometric Brownian Motion model)
- [ ] Light mode toggle
- [ ] Deployment to franklinwoodard.com
