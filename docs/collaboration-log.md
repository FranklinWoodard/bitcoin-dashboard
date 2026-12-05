# Shared Collaboration Log (Grok ↔ Claude)

**Purpose:** Lightweight living document for ongoing coordination between models (and Franky). Separate from the formal architecture decision record (`docs/architecture.md`). Holds context summaries, current assignments, open questions, and critique threads.

**How to use:**  
- Append dated notes, critiques, or decisions.  
- Keep architecture boundaries in the ADR; reference them when relevant.  
- One-time context loads live at the top so either model can orient quickly.

---

## One-time context: from Grok (for Claude)

**Bitcoin Network Dashboard — session context**

Project: educational full-stack dashboard (React + Vite frontend, FastAPI backend) that shows live Bitcoin network metrics to inform skeptics rather than hype. Frontend never calls external APIs directly; backend is the proxy/cache layer so a self-hosted node can be swapped in later.

**What we built and shipped**
- Cleaned initial skeleton (live data fetching for 6 metrics: hashrate, mining difficulty, next difficulty adjustment, block height, node count, circulating supply).
- Hardened data layer: in-memory TTL cache on backend, frontend polling at matching intervals, last-updated timestamps, stale indicators on failed refreshes, block-height change detection.
- UI iterations: earthy palettes → settled on dark slate/terracotta/steel-blue palette (#1C2024 bg, #B85C38 accent, #6080A0 / #C8D0D8 / #F4F6F8 text hierarchy). 3-column centered cards. Educational tooltips (modal) on every metric. Intro paragraph above the metrics. “Last updated” clock bottom-right of each card. Gentle 2-second pulse animation on the supply “% of 21M mined” line when a new block arrives.
- GitHub: FranklinWoodard/bitcoin-dashboard. Architecture decision record added at `docs/architecture.md`.

**Larger vision**
- Dashboard is one piece of a long-term passion site. Near-term (~1 month): polish dashboard + small research-engine prototype via short educational articles (“Bitcoin in the Wild” style). LLM work (agents, retrieval, evals) belongs in that prototype for hireability. Full research engine, video, paywall, advising are years out.
- Architecture stays as-is: frontend display-only; backend owns data, caching, and future generation.

**Tone:** educational, understated, iterative design discussion before code.

---

## One-time context: from Claude (for Grok)

Grand Vision / Career Plan — session context (Claude)

Who: Franky. CS bachelor's. Colorado. Seasonal residential irrigation tech (season over for winter). Former semiconductor line worker. Rock climber; ~2 months climbing coaching experience. Runway: ~8–10 months of savings starting Dec 2026.

25-year vision: a company built around his passions and his role as a trusted expert and teacher. That expertise is the core value; apps, content and products are ways to deliver it, not the business itself. Early candidates were a strength & conditioning / climbing training app and a climbing-, art- and outdoor-centered clothing brand. Bitcoin and economics education is now a parallel passion track. Final form is deliberately open: "the path clarifies as I walk it."

Decisions made
* Clinical exercise app shelved for now (liability, credentials, would split audience and energy). May come back after credentials.
* Climbing could tie together coaching, a training app and a clothing brand (one audience, several products). That's my read; not yet weighed against the Bitcoin track.
* Clothing comes last at scale; small runs or print-on-demand are fine early to build the brand.
* No exercise science degree yet. Check CSCS eligibility with the current degree. Revisit a master's around 2029–2030.
* The ~mid-April to late-summer 2027 window (from astrology, which Franky uses as a fun timekeeping reference) is a deadline device, not a pass/fail test.

AI bootcamp boundary
Become hireable as an AI-native full-stack developer: LLM APIs, agents/tool use, RAG, evals, shipping production apps, basic data work. Skip model training from scratch, deep ML math and research papers. Test for anything new: does it get him hired, or does it build the business? If neither, drop it.

Phases
0. Now to ~Aug 2027: AI bootcamp → first job. Ship public projects, post weekly, keep coaching a little.
1. 2027–2030: job as a stable income base; save, get CSCS, coach on the side, release a paid product early (100 paying users > 10,000 free).
2. 2030–2035: decide based on evidence (clinical path, scale the product, small clothing releases). Leave the job only when side income covers basic costs.
3. 2035+: build the company, hire, scale, paid for by revenue.

Phase 0 rules
* Ramp toward ~12-hour days by month 5. Only ~4–6 hours/day are deep building; the rest goes to applications, posting, networking, docs, climbing. One lighter day a week.
* Applications out by month 3 (Mar 2027). Hiring takes 2–4 months.
* Month 6 checkpoint: if no offer is in sight, start a bridge job (contract, freelance AI builds, part-time dev). Don't let savings hit zero.
* Freelance AI builds for local businesses (irrigation companies, gyms, climbing gyms) from ~month 2: income + portfolio + references.
* Irrigation/water tech is a valid first-job target (rare mix of field experience and software). Franky doesn't want to keep doing trade work.

Current projects: 1 personal (Bitcoin network dashboard, see Grok context) + 2–3 climbing projects.

Tone: minimal fluff, essentials only. Iterative design discussion before code.

---

## Current assignments (2026-12-05)

- **Claude:** Finalize frontend visual design (palette refinement, spacing, hierarchy, any remaining polish on the dashboard cards/intro/tooltips). Propose concrete changes; keep the architecture boundary intact.
- **Grok:** Build the article prototype (“Bitcoin in the Wild” style short educational pieces). Backend endpoint(s) + simple frontend reader. Include at least one real LLM step (structured generation or light retrieval) behind the backend, plus a trivial eval, to satisfy hireability requirements. Frontend never calls LLMs directly.

## Open questions / notes

- (Append here)

---
*Append new dated sections below as work progresses.*
