# Deploy runbook: franklinwoodard.com

How the site is hosted, how to deploy it from scratch, and how to redeploy, check, back up and roll back. Plan and rationale: issue #29.

```
franklinwoodard.com       → Cloudflare Pages   (frontend/, static React build)
www.franklinwoodard.com   → redirects to franklinwoodard.com
api.franklinwoodard.com   → Fly.io             (backend/, one FastAPI machine + one volume)
DNS                       → Cloudflare
```

**Status:** live since 2026-12-08. Site: Cloudflare Pages project `bitcoin-dashboard` (`bitcoin-dashboard-aya.pages.dev`). API: Fly app `bitcoin-dashboard-tidy-fire-1872`, region `dfw`, shared-cpu-1x / 512 MB, one 1 GB volume. This runbook reflects what the first deploy actually needed.

---

## 0. Before the first deploy

- [ ] Backend deploy PR for #29 merged (data directory, background generation, Dockerfile, `fly.toml`).
- [ ] Decision on the old collaboration log in git history (commit `dead063`): private repo or history rewrite. Do this before sharing the URL.
- [ ] Accounts: Cloudflare (free plan) and Fly.io (card on file).
- [ ] **New** production keys, two of them, not reused from local: a publish key (`ADMIN_KEY`) and a drafts key (`DRAFTS_KEY`). Generate each in your password manager (64 characters, letters and numbers) or with
      `python3 -c "import secrets; print(secrets.token_urlsafe(32))"`
- [ ] Spending limits set at each LLM provider whose key goes on the server.
- [ ] `flyctl` installed (`brew install flyctl`), then `fly auth login`.

---

## 1. Move the domain's DNS to Cloudflare

1. Cloudflare dashboard → **Add a site** → `franklinwoodard.com` → Free plan.
2. Cloudflare shows two nameservers. At your domain registrar, replace the current nameservers with those two.
3. Wait until Cloudflare marks the site **Active** (minutes to a few hours).
4. **SSL/TLS → Overview:** set the encryption mode to **Full (strict)**.

## 2. Frontend: Cloudflare Pages

1. **Workers & Pages → Create.** Cloudflare's default "Create an app" flow builds a **Worker**, not Pages. Click **"Continue to Pages"** (under "Need to use the legacy Pages workflow?"), then **Connect to Git** → `FranklinWoodard/bitcoin-dashboard`. The repo is set up for Pages (`_headers`, SPA fallback); the Worker flow would need extra config.
2. Build settings:

   | Setting | Value |
   |---|---|
   | Production branch | `main` |
   | Framework preset | None (or Vite; the values below are what matter) |
   | Root directory | `frontend` |
   | Build command | `npm run build` |
   | Build output directory | `dist` |

3. **API address:** nothing to set. `frontend/.env.production` (committed; the URL is public) gives the build `VITE_API_URL=https://api.franklinwoodard.com`, and the build fails if it's missing, so a build can never silently point visitors at `127.0.0.1`. To point a build elsewhere, set `VITE_API_URL` as a Pages environment variable; it overrides the file.

   Node is pinned to 22 by `frontend/.node-version`, which Pages reads from the root directory. To override it, add `NODE_VERSION`.

4. **Save and deploy.** The site appears at `https://<project>.pages.dev`. It shows "Unavailable" cards until the API is live (section 3); that's expected.
5. **Custom domains → Set up a domain:** add `franklinwoodard.com`, then `www.franklinwoodard.com`. Cloudflare creates the DNS records.
6. **www → apex redirect:** open the **domain** (not Workers & Pages) → **Rules → Overview → Create rule → Redirect Rule** (or the "Redirect from WWW to root" template):

   | Field | Value |
   |---|---|
   | If incoming requests match | Custom filter: `Hostname` equals `www.franklinwoodard.com` |
   | Type | Dynamic |
   | Expression | `concat("https://franklinwoodard.com", http.request.uri.path)` |
   | Status / query string | 301 / preserve |

   The `www` record must stay **proxied** (Pages sets it that way) for the rule to apply. Check: `curl -sI https://www.franklinwoodard.com/articles` → `301`, `location: https://franklinwoodard.com/articles`.

**Notes**
- **SPA routing:** the build has no top-level `404.html`, so Pages serves `index.html` for unknown paths, and `/articles/<slug>` loads directly. Don't add a `404.html` to `frontend/public/`.
- **Headers:** `frontend/public/_headers` sets security headers, year-long caching for `/assets/*`, and a Content-Security-Policy in **Report-Only** mode (see step 7).
- **Preview deployments** (`<hash>.<project>.pages.dev`, one per branch or PR) can't load data: the API only allows the production origins. That's intentional; previews are for checking layout.

## 3. Backend: Fly.io

From `backend/`:

```bash
fly launch --no-deploy            # uses the repo's fly.toml; the app name may be taken, so accept or change what fly proposes
fly volumes create data --size 1 --region dfw  # same region as the app; answer yes to the single-volume warning
fly secrets set \
  ADMIN_KEY='<new publish key>' DRAFTS_KEY='<new drafts key>' \
  LLM_API_KEY='...' LLM_BASE_URL='...' LLM_MODEL='...'
# optional cross-model critic:
# fly secrets set CRITIC_API_KEY='...' CRITIC_BASE_URL='...' CRITIC_MODEL='...'
fly deploy
fly status                        # exactly one machine, started
```

`DATA_DIR`, `ALLOWED_ORIGINS` and `LLM_TIMEOUT` are set in `fly.toml` `[env]` (not secrets; see "Config vs secrets" below). Region is `dfw` (Fly retired `den`). Memory is set in `fly.toml` (`[[vm]] memory = '512mb'`): set it **before** the first deploy, because `fly scale memory` only works once a machine exists. Run `fly` commands from `backend/` (where `fly.toml` lives) or pass `-a <app>`. `fly.toml` keeps **one machine, always running** (`min_machines_running = 1`, `auto_stop_machines = "off"`, no autoscaling). The in-memory cache, SQLite history, article files and the 10-minute history sampler all assume a single, always-on process.

## 4. API domain

1. `fly certs add api.franklinwoodard.com`, which prints the DNS records Fly wants.
2. Cloudflare → DNS → add those records for `api`, **proxy off** (grey cloud), so Fly can issue its certificate.
3. `fly certs check api.franklinwoodard.com` until it reports **Issued**.

   **If it says "DNS records do not match":** run `dig api.franklinwoodard.com +short`. Cloudflare addresses (`104.x`, `172.x`) mean the record is proxied; switch it to **DNS only**. To read the record straight from Cloudflare, bypassing caches: `dig @<one of your Cloudflare nameservers> api.franklinwoodard.com +short` (should show a Fly IP).

   **If `curl` says "Could not resolve host"** right after a DNS change, your Mac is caching the old answer: `sudo dscacheutil -flushcache; sudo killall -HUP mDNSResponder`, or test while skipping DNS: `curl -sS --resolve api.franklinwoodard.com:443:<fly ip> https://api.franklinwoodard.com/health`.
4. Later, optionally turn the proxy on (orange cloud) and add rate limiting (step 8). Keep SSL/TLS on Full (strict).

## 5. Smoke test

- [ ] `curl -s https://api.franklinwoodard.com/health` returns ok.
- [ ] `curl -s https://api.franklinwoodard.com/api/blockheight` and `/api/supply` return JSON.
- [ ] `https://franklinwoodard.com`: cards fill with live data; chain strip shows 8 blocks; header shows "Live".
- [ ] A new block: green wave, supply rises by the block reward, the chain strip shifts.
- [ ] `/articles` loads; a direct load (paste the URL) of `/articles/<slug>` works.
- [ ] `/network` redirects to `/`.
- [ ] Browser console: no CORS errors. Note any Content-Security-Policy reports (step 7).
- [ ] `curl -s -X POST https://api.franklinwoodard.com/api/articles/generate` without the key returns 401.
- [ ] `fly machine restart <id>`: history trend lines and published articles are still there afterwards (the volume works).
- [ ] Generate a draft against production, approve it, and see it on the site.

## 6. Generating articles in production

The Wheel of Agents' `articles-live` tool holds the production **drafts** key (`DRAFTS_KEY`), never the publish key: it can generate, list and reject, and its approve returns 403. Publish yourself, with the publish key from your password manager, typed so it never appears on screen or in shell history:

```bash
API=https://api.franklinwoodard.com
read -s K    # paste the production ADMIN_KEY, then Enter
curl -s -X POST $API/api/articles/approve -H "X-Admin-Key: $K" \
  -H "Content-Type: application/json" -d '{"draft_id": "abcd1234"}'
unset K
```

Generation runs in the background: the draft appears in `pending` as `running`, then `ready` or `failed`.

## 7. Enforce the Content-Security-Policy

**Enforced since 2026-12-09.** The policy in `frontend/public/_headers` allows only this site's own files, Google Fonts, `data:` images (the block wave), and `connect-src` to `https://api.franklinwoodard.com`.

After any deploy that adds an external source, open the browser console on the live site. A `Refused to load ... because it violates the Content-Security-Policy` error names the source to add. To check before merging, open the branch's Pages preview: CSP errors show there too. Preview URLs aren't in `ALLOWED_ORIGINS`, so expect CORS errors on previews and ignore them. To back out fast: Pages → Deployments → previous deployment → Rollback.

## 8. Rate limiting (optional; needs the API proxy on)

Not urgent. Metric endpoints are cached by the backend, so a flood mostly hits the cache, and admin endpoints need the key. Do this once there's real traffic or abuse in the logs.

1. **Keep Fly's certificate renewable behind the proxy.** Run `fly certs setup api.franklinwoodard.com` and add the `_fly-ownership` TXT record it prints, or the `_acme-challenge` CNAME, as **DNS only**. Without one of these, Fly can't renew the certificate once Cloudflare sits in front of it.
2. Cloudflare → SSL/TLS → **Full (strict)**.
3. Switch the `api` record to **Proxied** (orange cloud), then check `curl -s https://api.franklinwoodard.com/health` and the live site.
4. Cloudflare → Security → WAF → Rate limiting rules. The free plan gives **one rule**, with a 10-second period and a 10-second block:
   - If: hostname equals `api.franklinwoodard.com`
   - Characteristic: IP
   - Rate: more than 20 requests per 10 seconds
   - Action: Block for 10 seconds

   The live site polls a handful of endpoints, so 20 per 10 seconds leaves normal visitors well clear of the limit.

## 9. Backups and restore

Everything the backend keeps is on the one Fly volume at `/data`:

| File | What | If lost |
|---|---|---|
| `articles.json` | Published articles | **Gone for good.** The site's real content |
| `pending_articles.json` | Drafts awaiting review | Regenerate them |
| `metrics.db` | History behind the trend lines (SQLite) | Trend lines restart from empty |

A single volume lives on one host, with no replica. Two layers of backup cover it:

**Layer 1: Fly snapshots (automatic).** Fly snapshots each volume once a day. Raise retention from the default 5 days to 14 once:

```bash
fly volumes list                                         # copy the volume id (vol_...)
fly volumes update <volume-id> --snapshot-retention 14
fly volumes snapshots list <volume-id>                   # check that daily snapshots exist
```

Snapshots are block copies held by Fly, and Fly bills for them. They protect against a bad deploy or a corrupted file. They are not a copy you hold yourself, and Fly's own docs say not to rely on them as your only backup.

**Layer 2: a copy on your computer (manual).** Run this after every approval, and at least monthly:

```bash
scripts/backup-data.sh                       # writes ~/Backups/bitcoin-dashboard/<timestamp>/
```

It downloads `articles.json`, any pending drafts, and a consistent copy of `metrics.db`, then lists the articles it saved. Keep `~/Backups` outside the repo; the folder can sit in iCloud or a similar synced drive. The articles are public anyway, but drafts are not.

**Restore one file** (for example, `articles.json` after a bad edit):

```bash
cd backend
fly ssh sftp shell                           # then:  put <path on your computer>/articles.json /data/articles.json
fly machine restart <machine-id>             # startup re-applies ownership to appuser and reloads the file
curl -s https://api.franklinwoodard.com/api/articles | head -c 300
```

The restart matters: a file uploaded over SSH belongs to root, and the startup command `chown`s `/data` back to `appuser`.

**Restore the whole volume from a snapshot** (if the volume is lost or badly corrupted):

```bash
fly volumes snapshots list <old-volume-id>
fly volumes create data --snapshot-id <snapshot-id> --region dfw --size 1
fly machine destroy <machine-id> --force     # the machine is tied to the old volume
fly deploy                                   # the new machine mounts the restored volume
fly volumes destroy <old-volume-id>          # only after you've checked the site
```

Practice this once, before you need it: restore a snapshot into a second volume, and compare `articles.json` with your local copy.

---

## Routine operations

| Task | How |
|---|---|
| Deploy the frontend | Merge to `main`; Pages builds automatically |
| Deploy the backend | `cd backend && fly deploy` (or a GitHub Action later) |
| Backend logs | `fly logs` |
| Change a secret | `fly secrets set NAME=value` (restarts the machine) |
| Rotate a key | See "Rotating a key" below |
| Roll back the frontend | Pages → Deployments → previous deployment → Rollback |
| Roll back the backend | `fly releases`, then `fly deploy --image <image of the good release>` |
| Back up data | `scripts/backup-data.sh` after approving articles (step 9) |
| Volume snapshots | Daily, automatic; retention 14 days (step 9). `fly volumes snapshots list <volume-id>` |
| Restart | `fly machine restart <id>`; data on the volume survives |

## Config vs secrets

Secrets (`fly secrets`) are only values that would hurt if published: `ADMIN_KEY`, `DRAFTS_KEY`, `LLM_API_KEY`, `CRITIC_API_KEY`. Everything else (`DATA_DIR`, `ALLOWED_ORIGINS`, `LLM_TIMEOUT`) lives in `fly.toml` `[env]`, where it is versioned and reviewed like code. `LLM_BASE_URL` and `LLM_MODEL` aren't secret either and can move to `[env]` the same way.

**A Fly secret overrides an `[env]` value with the same name.** When moving a value from secrets to `[env]`: deploy first (nothing changes, the secret still wins), then `fly secrets unset NAME` (restarts the machine, now reading `[env]`). Check with `fly secrets list`: moved names should no longer be listed.

## Rotating a key

Zero downtime: the old key keeps working until every client has the new one. Example for the drafts key (the publish key is the same with `ADMIN_KEY` / `ADMIN_KEY_OLD`):

1. Generate the new key in your password manager (version it, e.g. `DRAFTS_KEY v2`).
2. `fly secrets set DRAFTS_KEY='<new>' DRAFTS_KEY_OLD='<current>'` (one restart; both keys now work).
3. Update every client (the Wheel's `BTC_DRAFTS_KEY_LIVE`) and confirm it gets 200 on `/api/articles/pending`.
4. `fly secrets unset DRAFTS_KEY_OLD`. The old key now gets 401. Mark it retired in the password manager.

If a key leaked, skip the overlap: set the new key and unset the old one in one step, and accept a few minutes of 401s from your own tools.

## Costs (check before deploying; prices change)

- Cloudflare Pages and DNS: free plan.
- Fly.io (Oct 2026 pricing): shared-cpu-1x with 512 MB about $3.70/month always on ($2.19 base + extra RAM), 1 GB volume $0.15/month, plus snapshots. Roughly $4/month.
- LLM usage: per provider, only when generating.
