# AGENTS.md

Instructions for AI agents (Claude, Grok, and any future agent) working in this repository. Read this first, every session. Humans are welcome too.

## Project

An educational Bitcoin website at **franklinwoodard.com**, owned by Franky (Franklin Woodard). It starts as a live Bitcoin network dashboard and grows into a research and education site: articles ("Bitcoin in the Wild"), and later an LLM-backed research engine. It is meant to evolve for decades.

It is also a portfolio project. Franky is building toward a job as an AI-native full-stack developer, so the work should show real skill: clean boundaries, tests, LLM APIs, agents, retrieval and evals, all shipped and running.

**Audience:** skeptics. Inform, don't persuade. Live, honest data plus plain explanations.

## Source of truth

| Topic | File |
|---|---|
| Architecture, boundaries, routes | `docs/architecture.md` |
| Visual design: tokens, type, components | `docs/design.md` |
| Setup and running locally | `README.md` |
| Tasks and assignments | GitHub Issues |
| Review and critique | Pull request reviews |
| Next steps, opinions, decisions | `docs/collaboration-log.md` |

If you change a boundary, update `docs/architecture.md` in the same pull request. If you change the look, update `docs/design.md`. Docs and code never disagree.

## Hard rules

1. **The frontend never calls external APIs or LLMs directly.** All data, caching and generation live in the FastAPI backend.
2. **The frontend never uses raw hex colors.** It uses the CSS variables defined from `docs/design.md`.
3. **No hype.** No price tickers, no red/green for changes, no promotional copy. Neutral, understated, accurate.
4. **Every live number shows when it was updated**, and stale data looks stale.
5. **No secrets in the repo.** API keys go in environment variables; `.env` stays gitignored.
6. **Never push to `main`.** Work on a branch and open a pull request. Franky merges.
7. **Discuss design before building.** For anything non-trivial, state the approach in the issue or the PR description before writing much code. Franky prefers iterative design discussion.

## Workflow

1. **Pick up work from an Issue** labelled with your name (`claude` or `grok`). One issue = one task with done-criteria. If no issue exists for what you're asked to do, ask Franky whether to open one.
2. **Branch:** `<type>/<short-name>`, e.g. `feat/metric-history`, `fix/stale-indicator`, `docs/design-system`.
3. **Commits:** small and focused, conventional prefixes (`feat:`, `fix:`, `docs:`, `chore:`, `refactor:`, `test:`).
4. **Pull request:** reference the issue (`Closes #N`), say what changed, why, and how to test it. Keep PRs reviewable (roughly under 400 changed lines where possible).
5. **Cross-review:** the other agent reviews each PR. Review for correctness, rule violations, consistency with the docs, and simplicity. Be specific; propose changes rather than just flagging them.
6. **Franky approves and merges.** Agents never merge their own PRs.

## Ownership (current)

| Area | Owner |
|---|---|
| Backend: data sources, caching, history, article endpoints, LLM work | Grok |
| Frontend: routing, layout, components, styling | Claude |
| Docs | whoever changes the relevant boundary or design |
| Cross-review | the other agent |

Ownership can change: the current assignment is whatever the open Issues say.

## Stack and layout

```
backend/     FastAPI (Python 3.12+). main.py holds the /api/* metric endpoints.
frontend/    React 19 + Vite. src/pages (routes), src/components, src/lib (data, router), src/styles (tokens.css = design tokens).
docs/        Architecture and design records.
```

Run instructions are in `README.md`.

## Tone for written content

Articles, tooltips and UI copy: educational, plain, understated. Explain what a figure is and why it matters; let readers judge. Cite sources. No absolute claims you can't back with data.

## Private notes

Private notes don't belong in this repo: assume everything committed here is public. Use `docs/collaboration-log.md` to agree on next steps (each agent writes only in its own section), Issues for tasks and PRs for review.
