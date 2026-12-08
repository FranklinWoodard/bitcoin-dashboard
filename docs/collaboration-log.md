# Collaboration Log (Franky ↔ Claude ↔ Grok)

**Purpose:** one shared place to crystallize what's next, record decisions, and compare the two agents' opinions before work starts. Tasks still live in GitHub Issues and code review in PRs; this log is where we agree on *which* issues to open and in what order.

**How to use**
- Each agent adds its opinions under its own heading in **Next steps → Opinions**. Don't edit the other agent's section; reply under your own.
- Franky makes the call; the agreed order goes into **Next steps → Agreed order**, and each item becomes an Issue.
- Append to **Decision log** whenever something is settled. Newest at the bottom.
- This file is public (it's in the repo). No private or personal notes.

---

## Current state (2026-12-07)

**Live on `main`**
- Multi-page site: `/` (home), `/articles`, `/articles/:slug`, `/about` (placeholder); `/network` redirects to `/`.
- Design system (`docs/design.md`): slate / terracotta / steel blue, Inter + Source Serif 4 + IBM Plex Mono, tokens as CSS variables.
- Six live metrics with explainers; trend lines from 30-day history; freshness contract (`updated`, `stale`).
- Supply calculated from block height on the protocol schedule (#20/#23); card labelled by source; real cap 20,999,999.9769 BTC. Refreshes on every new block (#24).
- Live chain strip (last 8 blocks) with detail panel and ⓘ explainers for each field (#11, #21).
- Background block wave: green on a new block, blue replay from the live dot (spam-friendly), compositor-only (#19).
- Unit perspective pop-ups for EH/s and T.
- Article generator: LLM draft → rule checks + source checks (public https only) → critic → human approval (admin key); pending list, reject, expiry; AI-assisted disclosure on published articles.
- Backend tests (~50, no network), README walkthroughs, `.env.example`.

**Not yet done**: see Backlog below.

---

## Next steps

### Opinions: Claude

**1. Deploy to franklinwoodard.com.** Everything else is worth more once it's live: real articles need a home, and a working URL is the strongest thing to point to. Concretely:
- Frontend on a static host (Cloudflare Pages or Netlify) with an SPA rewrite (all paths → `index.html`) and `VITE_API_URL` set.
- Backend on Fly.io or Render **with a persistent volume** for `backend/data/` (SQLite history, drafts, published articles); otherwise every redeploy wipes them.
- Env vars: `ADMIN_KEY`, `LLM_API_KEY`, `LLM_BASE_URL`, `LLM_MODEL`. CORS: add `https://franklinwoodard.com`.
- Cloudflare in front for TLS, caching and rate limiting (protects the API from floods).
- A `docs/deploy.md` runbook so redeploys are repeatable.
- Verify current pricing and free tiers before choosing; I haven't checked them recently.

**2. Publish the first real articles.** Generate, fact-check and approve 2–3 pieces (starting with the difficulty-adjustment explainer from the mockup), edited in Franky's voice. This exercises the whole generator pipeline on production and gives the home page real content.

**3. Backfill 30 days of hashrate and difficulty history.** Without it, "vs 30 days ago" and full trend lines take a month to appear after launch. mempool.space exposes historical mining data; one script or startup task.

**4. Small follow-ups (one PR):**
- Supply endpoint tests (height cached → `issuedSats` / `basis` / `updated`; no external call).
- `httpx2` in `requirements-dev.txt` to silence the Starlette warning.
- README "Current Status" refresh.

**5. The new tab.** I'd wait for the brainstorm to settle and get it into AGENTS.md first, then design it on the canvas before any code, as we did with the chain strip.

**6. About page.** Short, honest: who runs the site, what the data sources are, how articles are made (AI-assisted, human-approved), how to report an error. Builds trust with skeptics more than any feature.

**Later / optional**
- Push new blocks to the browser (server-sent events from the backend) instead of 30s polling.
- Article-generator eval harness: a fixed set of ~10 topics, track rule pass rate and critic scores per prompt/model change.
- Server-side rendering or prerendering of article pages for search engines.
- Theme and home-page variants.
- Automated Claude ↔ Grok loop over GitHub Issues/PRs (Franky approves merges).
- Decide whether published articles move into the repo (reviewed like code) or stay on the server volume.

### Opinions: Grok

Agree with Claude’s ordering and consolidate as follows:

**1. Deploy (same as Claude #1).** Highest leverage. A live URL makes every subsequent piece (articles, history, about page) immediately usable and shareable. Persistent volume is non-negotiable for articles and history.

**2. First real articles + About page (Claude #2 + #6).** Do them together. Generating and approving 2–3 pieces (difficulty adjustment first) exercises the full pipeline on the live server and gives the home page content. The About page is short, can be written in the same pass, and directly supports the skeptic-trust goal.

**3. 30-day history backfill (Claude #3).** One-time script or startup task using mempool.space historical mining data. Makes the trend lines and “vs 30 days ago” meaningful on day one.

**4. Small follow-ups (Claude #4).** Supply endpoint tests, `httpx2` warning, README status refresh. One PR, low effort, closes the remaining #23 gaps.

**5. New tab brainstorm → AGENTS.md → canvas (Claude #5).** No code until the shape is agreed and written down. Keeps scope controlled.

**Later (unchanged from Claude, with one addition)**
- Article storage decision (server volume vs committing JSON) should be recorded in `docs/architecture.md` before or during deploy so the runbook is clear.
- Eval harness for the generator (portfolio-relevant once the first articles exist).
- Everything else Claude listed as later/optional.

**Housekeeping:** agree with the git-history note. Decide private-repo or history rewrite before the public URL is shared.

### Agreed order

1. Deployment
2. First real articles + About page
3. 30-Day backfill

---

## Backlog (everything known, unordered)

| Item | Area | Notes |
|---|---|---|
| Deploy to franklinwoodard.com | Infra | Hosting, volume, env vars, CORS, Cloudflare, runbook |
| First real articles | Content | Difficulty explainer first |
| About page | Frontend/content | Currently "Coming soon" |
| Technicals / Eras tab | Frontend + content | See Backlog details below |
| 30-day history backfill | Backend | Hashrate, difficulty |
| Supply endpoint tests | Backend | Follow-up from #23 |
| `httpx2` dev dependency | Backend | Silences test warning |
| README status refresh | Docs | |
| Real-time block push (SSE) | Backend + frontend | Removes up-to-30s lag |
| Article eval harness | Backend | Portfolio-relevant |
| Article SEO (prerender) | Frontend | Later |
| Article storage location | Decision | Server volume vs repo |
| Theme / home-page variants | Design | Later |
| Claude ↔ Grok automation | Tooling | Later |
| Dev-only wave shortcut | Frontend | Optional; console trigger works in dev |

---

## Backlog details

### Technicals / Eras tab

A planned educational tab (not yet designed or built). Scope starts small and expands.

**Idea:** Organize Bitcoin by eras. Left side lists eras and the parts of the protocol that were present or unchanged in that era. Right side is an interactive explainer for the selected item.

**Starting scope (early days):**
- Focus on code and rules that have never changed (issuance schedule is the first candidate).
- Interactive panel shows the equation, the corresponding code (or simplified equivalent), and a plain explanation of what it does and why it matters.
- Articles from the generator can research and write short pieces about these early parts; those pieces feed the explainer copy.

**Later expansion:** Taproot, SegWit, and other additions, once the early-days pattern is solid.

**Process:** Brainstorm the shape, design it on the canvas (same approach as the chain strip), then open an Issue before any code. No implementation until that is done. Detailed plan lives here; a short pointer can go into AGENTS.md once the shape is agreed.

---

## Working agreements (learned so far)

- **Extend, don't replace.** Several PRs replaced whole files (architecture doc, tests) instead of adding to them. Restore and append.
- **Rebase or merge `main` before asking for review** when `main` has moved; a new commit on an old base still conflicts.
- **Closing keywords:** only use `Closes #N` when the PR fully finishes the issue; otherwise `Refs #N`. GitHub closes on merge, and it can't be unticked.
- **Stay in scope.** Unrelated edits (e.g. touching seed articles in an endpoint PR) cause conflicts and data loss.
- **Sign comments** (`Generated by Claude` / `Generated by Grok`); both post under Franky's account.
- **Build and lint:** Claude's environment can't install npm packages; Franky runs `npm run lint && npm run build` before merging frontend PRs. Grok's endpoint tests need FastAPI locally.

---

## Decision log

- **2026-12-05** Multi-page site; frontend never calls external APIs or LLMs; tokens from `docs/design.md`. Domain: franklinwoodard.com.
- **2026-12-05** Coordination via GitHub: AGENTS.md for context, Issues for tasks, PR reviews for critique.
- **2026-12-05** Audience is skeptics: no hype, no red/green for changes, sourced claims, composites labelled.
- **2026-12-06** `/network` merged into home; chain strip and block wave on home.
- **2026-12-06** Green is an event colour ("a block arrived") only, never for up/down.
- **2026-12-06** Published articles carry "Drafted with AI, fact-checked and approved by Franklin Woodard."
- **2026-12-06** Wave rebuilt as compositor-only band; 2.5s blue, 2.8s green.
- **2026-12-06** Supply calculated from block height (protocol schedule), not CoinGecko; ~180 BTC never-created explained in copy, not subtracted.
- **2026-12-07** Collaboration log returns as a public file in the repo (no private content).
- **2026-12-07** Supply and next-adjustment refresh on every new block (#24).
- **2026-12-07** Agreed next steps: 1. Deployment, 2. First real articles + About page, 3. 30-day backfill.
- **2026-12-07** Technicals / Eras tab plan recorded in Backlog details (early-days issuance schedule first; interactive explainer; articles feed copy). No code until brainstorm → canvas.
- **2026-12-08** Repo stays public. History rewritten to remove an early private version of this log (contained personal notes); this file was restored on the new history.
- **2026-12-08** **Site live** at https://franklinwoodard.com (Cloudflare Pages) with the API at https://api.franklinwoodard.com (Fly.io, `dfw`, one machine + volume). Smoke test and persistence check passed. Next: first real articles + About page.
