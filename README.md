# Bitcoin Network Dashboard

A full-stack, educational Bitcoin network dashboard displaying live blockchain data. Built to inform skeptics — not hype Bitcoin, but show what makes it fundamentally different from every financial system that came before it.

## Current Status

**Live at [franklinwoodard.com](https://franklinwoodard.com)** since 2026-12-08 (Cloudflare Pages + Fly.io; see `docs/deploy.md`).

Multi-page site (home, articles, article reader, about) built to the design system in `docs/design.md`. Live data for six network metrics with backend caching, a single shared frontend poller, last-updated times and stale indicators. Explainers for every metric. Supply is calculated from block height. Articles are AI-drafted, checked by rules, a source check and a critic model, then approved by a human; the first ones are published. Metric history is sampled every 10 minutes; a 30-day backfill is next.

## Tech Stack

- **Frontend:** React 19 + Vite
- **Backend:** FastAPI (Python)
- **Data:** mempool.space, blockchain.info, btcnodes.io (free public APIs); supply calculated from block height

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
uvicorn main:app --port 8001 --reload
```

Backend runs at `http://127.0.0.1:8001` (8000 is left free for other local tools).

**Frontend:**
```bash
cd frontend
npm install
npm run dev
```

Frontend runs at `http://localhost:5173`

The frontend talks only to the backend. In development (`npm run dev`) it expects the backend at `http://127.0.0.1:8001`; point it elsewhere with `VITE_API_URL` (e.g. in `frontend/.env.local`). `npm run build` targets the production API (`frontend/.env.production`); to build against your local backend instead, run `VITE_API_URL=http://127.0.0.1:8001 npm run build`. The dev server always uses port 5173 and stops with an error if that port is taken, because the backend only accepts requests from that address.

**Configuration:** the backend reads these environment variables (names in `.env.example`; never commit real values). Admin keys are sent as the `X-Admin-Key` header. A missing or unknown key gets 401; a drafts key used to approve gets 403. Unset keys never match, so with no keys set every admin request is refused.

| Variable | Needed for | Notes |
|---|---|---|
| `ALLOWED_ORIGINS` | Deployment | Comma-separated extra browser origins allowed to call the API, e.g. `https://franklinwoodard.com`. Local dev (`localhost:5173`, `127.0.0.1:5173`) is always allowed. |
| `ADMIN_KEY` | Article admin endpoints (publish scope) | Any long random string. Can do everything, including approve (publish). Keep it with the person who publishes. |
| `DRAFTS_KEY` | Article admin endpoints (drafts scope) | A different long random string. Can generate, list and reject drafts; approve returns 403. Give this one to tools such as the Wheel of Agents. |
| `ADMIN_KEY_OLD` / `DRAFTS_KEY_OLD` | Key rotation only | The previous key, accepted alongside the new one while clients switch over. Unset when done. |
| `LLM_API_KEY` | Article generation | Key for an OpenAI-compatible chat API. |
| `LLM_BASE_URL` | Article generation | Defaults to `https://api.openai.com/v1`. |
| `LLM_MODEL` | Article generation | Defaults to `gpt-4o-mini`. |
| `CRITIC_API_KEY` | Cross-model critic (optional) | When set, the critic uses its own provider. Unset: the drafter's settings. |
| `CRITIC_BASE_URL` | Cross-model critic | Required with `CRITIC_API_KEY`, e.g. `https://api.anthropic.com/v1`. |
| `CRITIC_MODEL` | Cross-model critic | Required with `CRITIC_API_KEY`. |
| `LLM_TIMEOUT` | Optional | Seconds allowed for each LLM call (default 90). Raise it for slow or "reasoning" models. |
| `LLM_JSON_MODE` / `CRITIC_JSON_MODE` | Optional | `true`/`false`. Overrides whether JSON mode is requested (default: on, except for `api.anthropic.com`). |

The backend doesn't read `.env` files itself. Copy `.env.example` to `.env`, fill it in, and load it into the shell before starting:
```bash
cp .env.example .env            # then edit .env
set -a; source .env; set +a     # from the repo root
cd backend && uvicorn main:app --port 8001 --reload
```

**Tests:**
```bash
cd backend
pip install -r requirements-dev.txt
pytest
```
No network access is needed: data sources, DNS and the LLM are faked.

### Publishing an article

Articles are drafted by an LLM, checked automatically (format, length, hype words, live-figure markers, sources that actually resolve), reviewed by a second "critic" LLM call, and published **only** when you approve them. Published articles show "Drafted with AI, fact-checked and approved by Franklin Woodard."

```bash
KEY="$ADMIN_KEY"; API=http://127.0.0.1:8001

# 1. Generate a draft (prints draft_id, the article, eval_errors and critic notes)
curl -s -X POST $API/api/articles/generate -H "X-Admin-Key: $KEY" \
  -H "Content-Type: application/json" -d '{"prompt": "How the difficulty adjustment works"}'

# 2. List drafts waiting for review (drafts expire after 14 days)
curl -s $API/api/articles/pending -H "X-Admin-Key: $KEY"

# 3a. Approve: re-runs every check; refuses if any fail
curl -s -X POST $API/api/articles/approve -H "X-Admin-Key: $KEY" \
  -H "Content-Type: application/json" -d '{"draft_id": "abcd1234"}'

# 3b. ...or publish despite content-check failures (recorded as "overridden"; format errors still refuse)
curl -s -X POST $API/api/articles/approve -H "X-Admin-Key: $KEY" \
  -H "Content-Type: application/json" -d '{"draft_id": "abcd1234", "override": true}'

# 3c. ...or discard it
curl -s -X POST $API/api/articles/reject -H "X-Admin-Key: $KEY" \
  -H "Content-Type: application/json" -d '{"draft_id": "abcd1234"}'
```

Drafts and published articles are stored in `backend/data/` (gitignored). On a hosted server that folder needs a persistent disk, or articles are lost on redeploy.

**Deploying:** see [`docs/deploy.md`](docs/deploy.md): frontend on Cloudflare Pages, backend on Fly.io with a persistent volume, DNS on Cloudflare.

## Roadmap

- [x] Live data fetching for core metrics
- [x] Hardened data layer (caching, polling, graceful degradation)
- [x] Educational tooltips (Proof of Work, Consensus, Immutability)
- [x] New-block pulse on the supply figure
- [x] Design system and multi-page layout (`docs/design.md`)
- [ ] 30-day metric history and sparklines
- [x] Bitcoin in the Wild articles (AI-drafted, human-approved)
- [ ] DCA Investment Calculator (Geometric Brownian Motion model)
- [ ] Light mode toggle
- [x] Deployment to franklinwoodard.com
