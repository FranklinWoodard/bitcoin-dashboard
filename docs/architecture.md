# Architecture

## Routes

- `GET /api/blocks/recent?limit=8` — last N blocks (newest last), interval (may be null or negative), subsidy_sats from height, short cache, stale/503. See #12.
- Article generate / approve / pending / reject — admin-key protected. Draft → eval + critic → human approve. See #17.

## Env

ADMIN_KEY, LLM_API_KEY, LLM_BASE_URL, LLM_MODEL. See `.env.example`.
