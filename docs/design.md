# Design System

**Status:** Accepted (v1)
**Date:** 2026-12-05
**Source mockup:** Claude design canvas "Franklin Woodard — Site Design v1" (Home + Article artboards)

The source of truth for how the site looks. Implement these as CSS custom properties in one tokens file; components reference tokens, never raw hex values.

## Principles

1. **Measured, not promoted.** Inform skeptics. No hype, no price-ticker aesthetics.
2. **Hierarchy over uniformity.** The most important metrics are visibly larger.
3. **Context for every number.** Each figure has a trend, a comparison, or an explanation next to it.
4. **Honest about freshness.** Every live value shows when it was last updated; stale values look stale.
5. **One system, two modes.** Dashboard (data) and article (reading) share tokens but use different type and widths.

## Color tokens

| Token | Hex | Use |
|---|---|---|
| `--bg` | `#15181B` | Page background |
| `--surface` | `#1E2226` | Cards, panels |
| `--surface-raised` | `#262B30` | Hover state, progress tracks, inputs |
| `--border` | `#2A3036` | 1px card borders, dividers |
| `--text-primary` | `#F4F6F8` | Headings, metric values |
| `--text-secondary` | `#C8D0D8` | Body text, units |
| `--text-tertiary` | `#A9B4BF` | Secondary data, nav (inactive) |
| `--text-muted` | `#8C98A4` | Timestamps, meta, footer |
| `--label` | `#7FA0C0` | Metric labels, section kickers (steel blue) |
| `--accent` | `#B85C38` | Fills only: logo mark, progress bars, chart lines, quote rule |
| `--link` | `#E0835C` | Link text, tags, live dot |
| `--link-hover` | `#F09A75` | Link hover |
| `--chart-secondary` | `#6E8FAE` | Sparklines on secondary metrics |
| `--prose` | `#DDE3E8` | Article body text |
| `--event-block` | `#6FA58A` | **Event colour: "a block arrived" only.** The green block wave. Never used for changes, gains or status |

Rules:
- `--accent` (#B85C38) is **never used for small text**; it fails 4.5:1 on dark. Use `--link` for text.
- **No red/green for changes.** Direction is shown with neutral arrows (↑ ↓) in `--text-tertiary`. A negative difficulty adjustment is not bad news. (`--event-block` is green, but it marks an event, a block arriving, and is never used for direction or status.)
- All text meets WCAG AA (4.5:1) against its background.

## Typography

| Role | Family | Size / weight | Notes |
|---|---|---|---|
| UI, headings, metrics | Inter | 400–700 | Default sans |
| Article body, article titles, article cards | Source Serif 4 | 400, 600 | Reading mode only |
| Data labels, timestamps, meta, kickers | IBM Plex Mono | 400, 500 | Small sizes only |

Load from Google Fonts. All numbers use `font-variant-numeric: tabular-nums` so digits don't shift when values update.

Scale (px):
- Hero H1: 48 / 600 / -0.025em / line-height 1.1
- Article H1: 46 serif / 600 / -0.02em
- Primary metric value: 56 / 600 / -0.03em
- Secondary metric value: 30 / 600 / -0.02em
- Section H2: 28 / 600; article H2: 24 Inter / 600
- Intro / dek: 18–20 / line-height 1.55–1.65
- Article body: 19 serif / line-height 1.75
- UI body: 14
- Labels: 11–12 uppercase, letter-spacing 0.1–0.12em
- Meta / timestamps: 11–12 mono

## Layout

- Content max-width: **1200px**, horizontal padding 32px.
- Reading column (intro text, articles): **max 680px** (60–75 characters per line).
- Grid gap: 20px. Section spacing: 56–96px.
- Card: `--surface`, 1px `--border`, radius **12px**, padding 28px (primary) / 22px (secondary) / 24px (article card).
- Header: 68px tall, bottom border, content constrained to 1200px.
- Desktop-first; must still work at phone width (grids collapse to one column, nav wraps).

## Components

**Header (all pages)**: "FW" mark (32px square, radius 6, `--accent` fill) + "Franklin Woodard" · nav (Network, Articles, About; active = `--text-primary`, inactive = `--text-tertiary`) · live indicator (pulsing `--link` dot + "Live · block N · X min ago" in mono 12px).

**Primary metric card** (Hashrate, Circulating supply): label row (label left, context such as "30 days" right) → large value + unit + change vs 30 days ago → visual (sparkline 80px tall, or supply progress bar) → footer.

**Secondary metric card** (Difficulty, Next adjustment, Block height, Reachable nodes): label → value + unit → one line of context → sparkline (36px) → footer.

**Card footer**: top border, explainer link left ("What is hashrate? →"), timestamp right ("Updated 5:02:27 PM", mono). Same baseline.

**Sparkline**: 30 days of history, single stroke (2px primary, 1.5px secondary), no fill, no axes. Requires backend history.

**Supply bar**: 10px track (`--surface-raised`), `--accent` fill at % issued; below it "95.81% issued" left, "N left to mine" right.

**Article card**: tag (mono, uppercase, `--link`) → serif title 22px → dek 14px → meta (read time · date) pinned to bottom.

**Unit buttons**: on metric cards whose unit has a perspective (EH/s, T), the unit is a button styled like explainer links (`--link`, dashed underline, lightens on hover). It opens a pop-up that puts the *live* value in perspective. Every figure is calculated from the current value; outside constants (e.g. world population) are cited in `frontend/src/content/constants.js`.

**Chain strip (home, between the intro and the metric cards)**: the last 8 blocks, oldest left, newest right (tagged LATEST). Tile: time since previous block (mono, small, top; negative intervals shown as-is), **block height** (22px, the main figure), `N tx · F% full` (bottom). A fill rises from the bottom by fullness (`--accent` at 27% with a `--link` top edge). Selected tile: `--label` ring. On a new block the row shifts left one slot and the new tile slides in from the right (0.7s). Clicking a tile shows a detail panel: height, pool, time found, transactions, fullness, and a reward bar (new coins in `--chart-secondary`, fees in `--accent`). Selection follows the newest block unless the user picked an older one.

**Block detail fields and info buttons**: the panel under the chain strip shows one field per part of a block (block height, time since previous, transactions, fullness, found by, miner's reward). Each label has a small ⓘ button (18px circle, 44px touch area) that opens a short explainer popover: click to toggle, one open at a time, closes on Esc or an outside click. On phones it opens as a sheet along the bottom of the screen. The tiles themselves stay plain buttons (select a block); explainers live in the panel so buttons are never nested. Copy: `frontend/src/content/blockExplainers.js`.

**Supply card labelling**: the label follows the data's source. With `basis: "protocol_schedule"` it reads "Issued supply · per protocol schedule"; otherwise "Circulating supply · CoinGecko estimate". "Left to mine" uses the real cap, 20,999,999.9769 BTC.

**Background block wave**: a static grid of faint block outlines (30 columns, 12 on phones) behind the top of every page, fading out downward. A soft-edged band of lit outlines sweeps right to left across it (2.5s; 2.8s for green):
- **green** (`--event-block`) when a new block arrives;
- **blue** (`--label`) when the header's live indicator is clicked: a hidden, deliberately spam-friendly replay. Up to 4 blue and 2 green waves overlap; it makes no network requests.

Implementation: the grid is one pre-drawn SVG image, and each wave is a band that slides over it revealing a "lit" copy of the same image. Only `transform` animates, so the GPU compositor runs it with no per-frame recalculation or repainting, and idle cost is zero. No blurred shadows or filters.

**Live metric box (inside articles)**: a secondary-style card embedding one live figure with a link back to `/network`. Ties articles to the data.

**AI disclosure (article reader)**: when an article has `ai_assisted: true`, a disclosure line under the meta row reads "Drafted with AI, fact-checked and approved by Franklin Woodard." It sits above any composite/notes disclosure and is never hidden.

**Pull quote**: 24px italic, 2px `--accent` left rule.

**Footer**: top border; data sources credited left, © right.

## Motion

- Live dot: 2.4s opacity pulse, infinite.
- New block: supply line pulse (2s), chain strip shift (0.7s), green background wave.
- Live-dot click: blue background wave.
- Nothing else animates. Respect `prefers-reduced-motion`: all of the above are disabled.

## Explainers

Metric explainers (currently modal tooltips) remain. The footer link opens them. Longer explainers may later link to full articles.
