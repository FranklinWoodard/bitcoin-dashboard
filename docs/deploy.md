# Deploy runbook: franklinwoodard.com

How the site is hosted, how to deploy it from scratch, and how to redeploy, check, back up and roll back. Plan and rationale: issue #29.

```
franklinwoodard.com       → Cloudflare Pages   (frontend/, static React build)
www.franklinwoodard.com   → redirects to franklinwoodard.com
api.franklinwoodard.com   → Fly.io             (backend/, one FastAPI machine + one volume)
DNS                       → Cloudflare
```

**Status:** the frontend section is ready. The backend section depends on the deploy PR for #29 (`DATA_DIR`, background generation, `Dockerfile`, `fly.toml`); commands there are final once that PR merges. Update this file after the first real deploy with anything that differed.

---

## 0. Before the first deploy

- [ ] Backend deploy PR for #29 merged (data directory, background generation, Dockerfile, `fly.toml`).
- [ ] Decision on the old collaboration log in git history (commit `dead063`): private repo or history rewrite. Do this before sharing the URL.
- [ ] Accounts: Cloudflare (free plan) and Fly.io (card on file).
- [ ] A **new** production admin key (don't reuse the local one):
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

1. **Workers & Pages → Create → Pages → Connect to Git** → choose `FranklinWoodard/bitcoin-dashboard`.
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
6. **www → apex redirect:** Rules → Redirect Rules → Create: *hostname equals* `www.franklinwoodard.com` → dynamic redirect to `concat("https://franklinwoodard.com", http.request.uri.path)`, status 301, preserve query string.

**Notes**
- **SPA routing:** the build has no top-level `404.html`, so Pages serves `index.html` for unknown paths, and `/articles/<slug>` loads directly. Don't add a `404.html` to `frontend/public/`.
- **Headers:** `frontend/public/_headers` sets security headers, year-long caching for `/assets/*`, and a Content-Security-Policy in **Report-Only** mode (see step 7).
- **Preview deployments** (`<hash>.<project>.pages.dev`, one per branch or PR) can't load data: the API only allows the production origins. That's intentional; previews are for checking layout.

## 3. Backend: Fly.io

*Final once the #29 backend PR merges; check it against that PR's `fly.toml`.*

From `backend/`:

```bash
fly launch --no-deploy            # uses the repo's fly.toml; keep the app name it proposes or set one
fly volumes create data --size 1  # 1 GB, same region as the app
fly secrets set \
  ADMIN_KEY='<new production key>' \
  LLM_API_KEY='...' LLM_BASE_URL='...' LLM_MODEL='...' \
  ALLOWED_ORIGINS='https://franklinwoodard.com,https://www.franklinwoodard.com' \
  DATA_DIR='/data'
# optional cross-model critic:
# fly secrets set CRITIC_API_KEY='...' CRITIC_BASE_URL='...' CRITIC_MODEL='...'
fly deploy
fly status                        # exactly one machine, started
```

`fly.toml` must keep **one machine, always running** (`min_machines_running = 1`, `auto_stop_machines = "off"`, no autoscaling). The in-memory cache, SQLite history, article files and the 10-minute history sampler all assume a single, always-on process.

## 4. API domain

1. `fly certs add api.franklinwoodard.com`, which prints the DNS records Fly wants.
2. Cloudflare → DNS → add those records for `api`, **proxy off** (grey cloud), so Fly can issue its certificate.
3. `fly certs show api.franklinwoodard.com` until it reports the certificate as issued.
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

Point the Wheel of Agents' `articles` tool at the production API (its `base_url`) with the **production** admin key in the Wheel's `.env`, or call the API directly:

```bash
API=https://api.franklinwoodard.com
curl -s -X POST $API/api/articles/generate -H "X-Admin-Key: $PROD_ADMIN_KEY" \
  -H "Content-Type: application/json" -d '{"prompt": "How the difficulty adjustment works"}'
curl -s $API/api/articles/pending -H "X-Admin-Key: $PROD_ADMIN_KEY"
```

Generation runs in the background (after the #29 backend PR): the draft appears in `pending` as running, then ready or failed.

## 7. Enforce the Content-Security-Policy

After a clean smoke test with no CSP reports in the console (or once any reported source has been added to the policy), rename `Content-Security-Policy-Report-Only` to `Content-Security-Policy` in `frontend/public/_headers` and merge. Recheck the site after that deploy.

## 8. Rate limiting (after the API proxy is on)

Cloudflare → Security → WAF → Rate limiting rules: requests to `api.franklinwoodard.com/api/articles/*` from one IP above ~20 per minute → block for 10 minutes. Read-only metric endpoints are cached by the backend, so they don't need a rule at first.

---

## Routine operations

| Task | How |
|---|---|
| Deploy the frontend | Merge to `main`; Pages builds automatically |
| Deploy the backend | `cd backend && fly deploy` (or a GitHub Action later) |
| Backend logs | `fly logs` |
| Change a secret | `fly secrets set NAME=value` (restarts the machine) |
| Roll back the frontend | Pages → Deployments → previous deployment → Rollback |
| Roll back the backend | `fly releases`, then `fly deploy --image <image of the good release>` |
| Back up articles | `fly ssh sftp get /data/articles.json` after approving articles |
| Volume snapshots | Fly takes daily snapshots (5-day retention by default; billed). `fly volumes snapshots list <volume-id>` |
| Restart | `fly machine restart <id>`; data on the volume survives |

## Costs (check before deploying; prices change)

- Cloudflare Pages and DNS: free plan.
- Fly.io (Oct 2026 pricing): shared-cpu-2x/512MB about $4.39/month always on, volume $0.15/GB/month, plus snapshots. Roughly $5/month.
- LLM usage: per provider, only when generating.
