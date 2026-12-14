# Architecture Decision Record

**Status:** Accepted  
**Date:** 2026-12-05  
**Scope:** Bitcoin Network Dashboard (current) and its role inside the longer-term educational site.

## Goals

- Present live, verifiable Bitcoin network data with educational context (no hype).
- Keep a clean boundary so the frontend never depends on specific external APIs or a future self-hosted node.
- Allow the system to evolve for decades: new content surfaces, a research pipeline, and later tools can be added without rewriting the dashboard.
- Support hireability work (LLM APIs, agents, retrieval, evals) inside the same boundaries when the time comes.

## Non-goals (for the near-term sprint and the core architecture)

- Full research engine, video generation, paywall, advising, or custody features.
- Training models from scratch or deep ML infrastructure.
- Locking content or data into any single frontend framework or third-party page builder.

## Current architecture

```
React (Vite) frontend
        |
        |  HTTP only to our backend
        v
FastAPI backend
  • Proxy + in-memory TTL cache
  • Owns all external calls (Mempool.space, Blockchain.info, Bitnodes, CoinGecko, …)
  • Future: content endpoints, agent orchestration, node RPC
        |
        v
External data sources / future content store / future node
```

- Frontend is display and interaction only.
- Backend is the sole owner of external data, caching, and any enrichment.
- All six core metrics, polling, stale handling, and the supply-line pulse already follow this split.

## Boundaries and data ownership

| Concern                    | Owner          | Notes |
|---------------------------|----------------|-------|
| Live network metrics      | Backend        | Cached; frontend only renders |
| Educational tooltips      | Frontend (static) | Can later move to content endpoint |
| Intro / static copy       | Frontend       | Easy to externalize later |
| Future articles / stories | Backend + content store | Frontend fetches via same API style |
| Auth / paywall (years out)| Separate service or backend module | Must not leak into metric paths |
| Research agent (later)    | Backend service | Writes into the content store; frontend stays unaware of generation method |

### Freshness contract

Any metric endpoint may add two optional fields:
- `updated`: unix seconds when the value was actually read from its source. The frontend shows this time when present.
- `stale: true`: the source is down and this is the last known real value. The frontend marks the card stale and says so.

The backend never serves an invented or hard-coded value. With no real value available it returns an error (e.g. 503).

## Upgrade paths

- Swap public APIs for a self-hosted Bitcoin node: change only backend data sources; frontend contract unchanged.
- Add “Bitcoin in the Wild” style articles: new backend endpoint(s) that return markdown or structured records; frontend adds a simple reader. This is the intended first prototype of the research surface.
- Introduce an LLM-backed research loop: agent lives behind the backend, produces the same article records, optionally with retrieval over a small corpus and basic evals. Frontend and metric paths remain untouched.
- Multi-decade changes: new major components attach as additional backend services or sibling services. The frontend data layer and the metric API stay stable.

## Site structure (added 2026-12-05)

Multi-page site with a shared header and footer, served at **franklinwoodard.com**. Client-side routing in the React frontend.

| Route | Page | Data |
|---|---|---|
| `/` | Home: intro, chain strip, live metrics, latest articles (`/network` redirects here) | metric endpoints (`/api/hashrate`, `/api/supply`, …), their history, `/api/blocks/recent` (#12), `/api/articles` |
| `/articles` | Article index | `/api/articles` |
| `/articles/:slug` | Article reader (with embedded live metric boxes) | `/api/articles/{slug}`, metrics |
| `/about` | About (later) | static |

Why multi-page: articles need their own URLs to be shared, linked and indexed, and later sections (`/learn`, etc.) can be added without a redesign. Search-engine prerendering of article pages is a later concern; it does not change these boundaries.

New backend requirement: store ~30 days of history per metric (e.g. SQLite) and serve it alongside each existing metric endpoint, e.g. `GET /api/hashrate/history?days=30`. The frontend still never calls external sources.

Visual rules live in `docs/design.md`.

## Recent blocks endpoint (#12)

`GET /api/blocks/recent?limit=8` (clamped 1–14). Returns newest-last list with height, timestamp, interval (may be null or negative), tx_count, weight, fees_sats, subsidy_sats (computed from height), pool. Short cache; stale/503 contract applies.

## Supply endpoint (#20)

`GET /api/supply` is calculated from the current block height using the protocol issuance schedule (`issued_sats` in `blocks.py`). No external call. Fields: `circulatingSupply` (BTC, for frontend compatibility), `percentMined`, `issuedSats` (exact), `height`, `basis: "protocol_schedule"`, `updated` (from the height reading). If the height cache is stale, supply is marked `stale: true` too. History sampler records the computed value.

## Article generation flow (#17)

Admin-key protected (`X-Admin-Key`), with two scopes. The **publish** scope (`ADMIN_KEY`) can call every route below. The **drafts** scope (`DRAFTS_KEY`) can call all but `approve`, which answers it with 403; a missing or unknown key gets 401. `ADMIN_KEY_OLD` / `DRAFTS_KEY_OLD` are accepted with the same scope during a rotation. Keys are compared in constant time and read per request. Tools that run unattended (the Wheel of Agents) hold only the drafts key, so a leaked tool key can't publish.
- `POST /api/articles/generate` — returns `{draft_id, status: "running"}` immediately; generation runs in the background. The draft appears in `/pending` with `status: running | ready | failed`, `started`/`finished` timestamps, and `error` on failure.
- `GET /api/articles/pending` — list drafts (including running ones)
- `POST /api/articles/reject` — discard draft (409 if still running)
- `POST /api/articles/approve` — re-check + human gate → published (ai_assisted: true); 409 if still running

On startup any leftover `running` drafts are marked `failed` (a restart killed them). Approval re-runs every check (schema, content rules, source reachability). `override: true` skips content rules only, never the schema, and is recorded on the article. Source checks only request https URLs whose host resolves to public IPs, follow at most 3 redirects with the same check on every hop, and read only the status line.

**Drafter and critic (cross-model):** the drafter uses `LLM_*`; the critic uses `CRITIC_*` when `CRITIC_API_KEY` is set, otherwise the drafter's settings, so one model can draft and another review (e.g. Grok drafts, Claude critiques). Both go through the OpenAI-compatible `/chat/completions` API. For `api.anthropic.com` the backend omits `response_format` and `temperature` (that endpoint rejects `json_object` and, on newer models, temperature below 1) and parses JSON from the reply text. If the checks or the critic fail, the drafter revises once (`MAX_REVISIONS = 1`); a critic that errored does not trigger a revision on its own. Each draft stores `thread`, the ordered turns: `drafter` (draft/revise, with the `article` it produced), `critic` (score, problems, eval errors, model name; on the second pass also `resolved` and `unresolved`, because the critic is given the earlier problems and asked whether each was actually fixed), and a `decision` turn recording which version was `kept`. A revision replaces the first draft only if it ranks at least as well (valid schema, then no check failures, then a critic pass, then fewer failures, then a higher score); a worse revision is recorded but not kept. The human gate is unchanged.

JSON mode defaults from the host (off for `api.anthropic.com`); `LLM_JSON_MODE` / `CRITIC_JSON_MODE` (`true`/`false`) override it, e.g. behind a gateway. With JSON mode off, temperature is left at the provider's default, so critic scores vary more between runs. One generation makes up to four LLM calls (90s timeout each) plus two rounds of source checks, so it can take minutes. Generation is now a background job so callers (including the Wheel hub) receive an immediate response and poll `/pending`.

**Storage (current decision):** drafts and published articles live in files under `DATA_DIR` (default `backend/data`, Fly volume at `/data`). Gitignored, atomic writes, corrupt files raise rather than reset. A hosted deploy needs a persistent volume. Moving published articles into the repo (reviewed like code) remains an open option.

## Relation to the larger vision

The dashboard is the first concrete piece of the Bitcoin suite. Its architecture already satisfies the long-term constraint (clear boundaries, upgradeable without rewrites). The research-engine prototype (short educational articles) and any later hireability-focused LLM work attach at the backend/content layer. No change to the current dashboard architecture is required.

## Decision

Keep the existing frontend/backend split. Document it here. All near-term additions (article prototype, small RAG or agent experiments) must respect the boundary: frontend never calls external or LLM APIs directly; backend owns data and generation.

## Consequences

- Positive: easy to reason about, test, and hand to other models for review; supports both the educational mission and later AI-native portfolio work.
- Negative: slightly more boilerplate for simple static content (acceptable).

---
*This record is the source of truth for architectural boundaries. Update it when a boundary changes.*
