import asyncio
import ipaddress
import copy
import json
import logging
import os
import re
import socket
import time
import uuid
from datetime import date
from pathlib import Path
from typing import Literal
from urllib.parse import urlsplit, urljoin
import httpx
from pydantic import BaseModel, HttpUrl, ValidationError, field_validator
from paths import data_dir

log = logging.getLogger("bitcoin-dashboard")

def _articles_path() -> Path:
    return data_dir() / "articles.json"

def _pending_path() -> Path:
    return data_dir() / "pending_articles.json"

HYPE_WORDS = {"revolution", "moon", "guaranteed", "to the moon", "get rich", "lambo"}
ALLOWED_METRICS = {"hashrate", "difficulty", "adjustment", "height", "nodes", "supply"}
SLUG_RE = re.compile(r"^[a-z0-9-]{3,80}$")
DRAFT_TTL = 14 * 86400

def slugify(text: str) -> str:
    s = text.lower().strip()
    s = re.sub(r"[^a-z0-9]+", "-", s)
    s = s.strip("-")[:80]
    return s or "article"

class Source(BaseModel):
    title: str
    url: HttpUrl

class ArticleDraft(BaseModel):
    slug: str
    title: str
    summary: str = ""
    category: Literal["explainer", "in-the-wild", "skeptic"]
    published: str
    author: str
    sources: list[Source]
    body: str
    why_it_mattered: str
    notes: str = ""

    @field_validator("slug", mode="before")
    @classmethod
    def slug_ok(cls, v: str) -> str:
        v = slugify(str(v))
        if not SLUG_RE.match(v):
            raise ValueError("slug must match ^[a-z0-9-]{3,80}$ after slugify")
        return v

def _atomic_write(path: Path, data: str):
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(data)
    os.replace(tmp, path)

def load_articles() -> list[dict]:
    p = _articles_path()
    if not p.exists():
        return []
    try:
        return json.loads(p.read_text())
    except Exception as e:
        raise RuntimeError(f"corrupt articles.json: {e}") from e

def save_articles(articles: list[dict]):
    _atomic_write(_articles_path(), json.dumps(articles, indent=2))

def load_pending() -> dict:
    p = _pending_path()
    if not p.exists():
        return {}
    try:
        return json.loads(p.read_text())
    except Exception as e:
        raise RuntimeError(f"corrupt pending_articles.json: {e}") from e

def save_pending(pending: dict):
    _atomic_write(_pending_path(), json.dumps(pending, indent=2))

def expire_old_drafts():
    pending = load_pending()
    now = int(time.time())
    changed = False
    for did in list(pending.keys()):
        if now - pending[did].get("created", 0) > DRAFT_TTL:
            pending.pop(did, None)
            changed = True
    if changed:
        save_pending(pending)
    return pending

def mark_leftover_running_failed():
    """On startup, any draft still marked running was killed by a restart."""
    pending = load_pending()
    changed = False
    for item in pending.values():
        if item.get("status") == "running":
            item["status"] = "failed"
            item["error"] = "generation interrupted by restart"
            item["finished"] = int(time.time())
            changed = True
    if changed:
        save_pending(pending)

async def _resolve(host: str, port: int) -> list[str]:
    infos = await asyncio.get_running_loop().getaddrinfo(host, port)
    return [info[4][0] for info in infos]

async def is_public_https(url: str) -> bool:
    """True only for https URLs whose host resolves exclusively to public IPs.

    Guards check_sources against server-side requests to private, loopback or
    link-local addresses (e.g. cloud metadata at 169.254.169.254).
    """
    p = urlsplit(url)
    if p.scheme != "https" or not p.hostname:
        return False
    try:
        addresses = await _resolve(p.hostname, p.port or 443)
    except (socket.gaierror, OSError):
        return False
    try:
        return bool(addresses) and all(ipaddress.ip_address(a).is_global for a in addresses)
    except ValueError:
        return False

def eval_article(article: dict) -> list[str]:
    errors = []
    try:
        ArticleDraft.model_validate(article)
    except ValidationError as e:
        errors.append(f"schema: {e.error_count()} validation errors")
        return errors
    body = article.get("body", "")
    words = body.split()
    if len(words) < 200 or len(words) > 700:
        errors.append("body length outside 200-700 words")
    lower = body.lower()
    for word in HYPE_WORDS:
        if re.search(rf"\b{re.escape(word)}\b", lower):
            errors.append(f"hype word: {word}")
    for m in re.findall(r"\{\{metric:([a-z]+)\}\}", body):
        if m not in ALLOWED_METRICS:
            errors.append(f"unknown metric marker: {m}")
    if "composite" in lower and "composite" not in article.get("notes", "").lower() and "composite" not in body[:300].lower():
        errors.append("composite disclosure missing")
    return errors

MAX_REDIRECTS = 3

async def _final_status(client, method: str, url: str) -> tuple[int, str, str | None]:
    """Request url, following up to MAX_REDIRECTS redirects by hand so every hop is
    re-checked with is_public_https. GET is streamed: only the status is read.
    Returns (status, final_url, error_or_None)."""
    status = 0
    for _ in range(MAX_REDIRECTS + 1):
        if method == "HEAD":
            r = await client.head(url)
            status, location, redirect = r.status_code, r.headers.get("location"), r.is_redirect
        else:
            async with client.stream("GET", url) as r:
                status, location, redirect = r.status_code, r.headers.get("location"), r.is_redirect
        if not redirect:
            return status, url, None
        url = urljoin(url, location or "")
        if not await is_public_https(url):
            return status, url, f"redirect to non-public: {url}"
    return status, url, f"too many redirects: {url}"

async def check_sources(article: dict) -> list[str]:
    errors = []
    async with httpx.AsyncClient(timeout=5.0, follow_redirects=False) as client:
        for s in article.get("sources", []):
            url = str(s.get("url", ""))
            if not await is_public_https(url):
                errors.append(f"source not public https: {url}")
                continue
            try:
                status, final, err = await _final_status(client, "HEAD", url)
                # Many sites reject HEAD (403/405) but serve GET fine.
                if err is None and status >= 400:
                    status, final, err = await _final_status(client, "GET", url)
                if err:
                    errors.append(err)
                elif status >= 400:
                    errors.append(f"source unreachable ({status}): {final}")
            except Exception:
                errors.append(f"source check failed: {url}")
    return errors

MAX_REVISIONS = 1
# Anthropic's OpenAI-compatible endpoint rejects response_format json_object and,
# on newer models, any temperature below 1. For it we omit both and parse JSON from text.
NO_JSON_MODE_HOSTS = {"api.anthropic.com"}

def llm_config(role: str = "drafter") -> dict:
    """Provider settings for a role.

    drafter: LLM_API_KEY / LLM_BASE_URL / LLM_MODEL.
    critic:  CRITIC_API_KEY / CRITIC_BASE_URL / CRITIC_MODEL when CRITIC_API_KEY is set
             (all three required), otherwise the drafter's settings.
    """
    def env(name: str) -> str:
        # Blank counts as unset: `fly secrets set X=''` or `X=` in a .env must not
        # silently replace a default with an empty string.
        return os.environ.get(name, "").strip()

    prefix = "CRITIC" if role == "critic" and env("CRITIC_API_KEY") else "LLM"
    api_key = env(f"{prefix}_API_KEY")
    base_url = env(f"{prefix}_BASE_URL") or ("" if prefix == "CRITIC" else "https://api.openai.com/v1")
    model = env(f"{prefix}_MODEL") or ("" if prefix == "CRITIC" else "gpt-4o-mini")
    if not api_key:
        raise RuntimeError(f"{prefix}_API_KEY not set")
    if not base_url or not model:
        raise RuntimeError("CRITIC_API_KEY is set, so CRITIC_BASE_URL and CRITIC_MODEL are required")
    if urlsplit(base_url).scheme not in ("http", "https") or not urlsplit(base_url).hostname:
        raise RuntimeError(f"{prefix}_BASE_URL must be a full URL starting with https://, got {base_url!r}")
    base_url = base_url.rstrip("/")
    json_mode = urlsplit(base_url).hostname not in NO_JSON_MODE_HOSTS
    # Explicit override, e.g. when a provider is reached through a gateway with another host.
    override = os.environ.get(f"{prefix}_JSON_MODE", "").strip().lower()
    if override in ("true", "false"):
        json_mode = override == "true"
    return {"api_key": api_key, "base_url": base_url, "model": model, "json_mode": json_mode}

def parse_json(content: str) -> dict:
    """Parse a model's JSON reply, tolerating ```json fences or text around the object."""
    text = content.strip()
    if text.startswith("```"):
        text = re.sub(r"^```[a-zA-Z]*\s*|\s*```$", "", text)
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        start, end = text.find("{"), text.rfind("}")
        if start == -1 or end <= start:
            raise
        return json.loads(text[start:end + 1])

DEFAULT_LLM_TIMEOUT = 90.0

def llm_timeout() -> float:
    """Seconds allowed for one LLM call (LLM_TIMEOUT, default 90). Slow or "reasoning"
    models writing a full article can need longer."""
    try:
        value = float(os.environ.get("LLM_TIMEOUT", DEFAULT_LLM_TIMEOUT))
    except ValueError:
        return DEFAULT_LLM_TIMEOUT
    return value if value > 0 else DEFAULT_LLM_TIMEOUT

def describe_error(e: Exception) -> str:
    """Error text that is never blank: some exceptions (e.g. httpx timeouts) have no message."""
    text = str(e).strip()
    return f"{type(e).__name__}: {text}" if text else type(e).__name__

async def call_llm(messages: list[dict], temperature: float = 0.3, role: str = "drafter") -> str:
    cfg = llm_config(role)
    timeout = llm_timeout()
    payload = {"model": cfg["model"], "messages": messages}
    if cfg["json_mode"]:
        payload["response_format"] = {"type": "json_object"}
        payload["temperature"] = temperature
    async with httpx.AsyncClient() as client:
        try:
            r = await client.post(
                f"{cfg['base_url']}/chat/completions",
                headers={"Authorization": f"Bearer {cfg['api_key']}"},
                json=payload,
                timeout=timeout,
            )
        except httpx.TimeoutException:
            raise TimeoutError(
                f"{role} LLM call ({cfg['model']}) exceeded {timeout:.0f}s; "
                "try a faster model or raise LLM_TIMEOUT"
            ) from None
        r.raise_for_status()
        return r.json()["choices"][0]["message"]["content"]

async def generate_structured(prompt: str) -> dict:
    schema_prompt = """
You are writing a short, understated educational article about Bitcoin for skeptics.
Return ONLY valid JSON with these exact keys:
slug, title, summary, category (one of: explainer, in-the-wild, skeptic),
published (YYYY-MM-DD), author, sources (array of {{title, url}}),
body (Markdown, 300-600 words; only ## ### headings, paragraphs, - or 1. lists, > quotes, **bold**, *italic*, [links](https://...);
may include a line that is only {{metric:NAME}} where NAME is hashrate|difficulty|adjustment|height|nodes|supply),
why_it_mattered (one sentence), notes.

No hype. No price talk. Cite real sources. Prefer primary sources.
If composite, disclose in the first paragraph and notes.

Topic:
""" + prompt
    content = await call_llm([{"role": "user", "content": schema_prompt}])
    return parse_json(content)

async def revise_structured(prompt: str, article: dict, errors: list[str], critic: dict) -> dict:
    """The drafter rewrites its draft once, given the checks' and the critic's findings."""
    request = f"""
You wrote the draft below. Automatic checks and a separate reviewer found problems.
Fix every problem and keep what already works. Replace any source that failed to resolve
with a real, reachable primary source, or drop the claim it supported.
Return ONLY the full article as JSON with the same keys. No hype. No price talk.

Topic: {prompt}
Automatic check failures: {json.dumps(errors)}
Reviewer score: {critic.get("score")}/5
Reviewer problems: {json.dumps(critic.get("problems", []))}
Draft: {json.dumps(article)}
"""
    content = await call_llm([{"role": "user", "content": request}])
    return parse_json(content)

async def critic_pass(prompt: str, article: dict, previous_problems: list[str] | None = None) -> dict:
    follow_up = ""
    keys = '"score": int, "problems": [string], "pass": bool'
    if previous_problems:
        follow_up = f"""
This is a revised draft. A previous review raised these problems:
{json.dumps(previous_problems)}
For each one, decide whether the revision actually resolves it (not just rewords it).
"""
        keys += ', "resolved": [string], "unresolved": [string]'
    rubric = f"""
You are a strict critic for an educational Bitcoin site aimed at skeptics.
Score 1-5 on accuracy, sourcing, understatement, usefulness to a skeptic.
Return ONLY JSON: {{{keys}}}
pass true only if score >= 4 and problems empty or trivial.
{follow_up}
Prompt: {prompt}
Draft: {json.dumps(article)}
"""
    try:
        content = await call_llm([{"role": "user", "content": rubric}], temperature=0.1, role="critic")
        return parse_json(content)
    except Exception as e:
        return {"score": 0, "problems": [f"critic error: {describe_error(e)}"], "pass": False, "error": True}

def _dedupe_slug(slug: str, existing: list[str]) -> str:
    if slug not in existing:
        return slug
    i = 2
    while f"{slug}-{i}" in existing:
        i += 1
    return f"{slug}-{i}"

class DraftNotFound(Exception):
    pass

def _model_name(role: str) -> str:
    try:
        return llm_config(role)["model"]
    except RuntimeError:
        return "unconfigured"

async def _review(prompt: str, raw: dict, previous_problems: list[str] | None = None) -> tuple[list[str], dict]:
    """Automatic checks, then the critic model (told the earlier problems on a revision)."""
    if "slug" in raw:
        raw["slug"] = slugify(raw["slug"])
    errors = eval_article(raw)
    if not any(e.startswith("schema") for e in errors):
        errors.extend(await check_sources(raw))
    critic = await critic_pass(prompt, raw, previous_problems)
    return errors, critic

def _critic_turn(model: str, errors: list[str], critic: dict) -> dict:
    return {
        "role": "critic",
        "model": model,
        "score": critic.get("score"),
        "pass": critic.get("pass") is True,
        "problems": critic.get("problems", []),
        "eval_errors": errors,
        **({"resolved": critic.get("resolved", []), "unresolved": critic.get("unresolved", [])}
           if "resolved" in critic or "unresolved" in critic else {}),
    }

def _needs_revision(errors: list[str], critic: dict) -> bool:
    # A critic that errored out has nothing to act on; failed checks still do.
    return bool(errors) or (critic.get("pass") is not True and not critic.get("error"))

def _rank(errors: list[str], critic: dict) -> tuple:
    """Higher is better: valid schema, then no check failures, then a critic pass,
    then fewer failures, then a higher critic score."""
    return (
        not any(e.startswith("schema") for e in errors),
        not errors,
        critic.get("pass") is True,
        -len(errors),
        critic.get("score") or 0,
    )

async def generate_draft(prompt: str, draft_id: str | None = None) -> dict:
    """Draft → checks + critic → (at most MAX_REVISIONS) revise → checks + critic.

    The drafter and critic can be different providers (see llm_config). Every turn is
    recorded in `thread` so a reviewer can see the exchange, not just the final result.
    If draft_id is given, the result is written under that id (background path).
    """
    expire_old_drafts()
    drafter, critic_model = _model_name("drafter"), _model_name("critic")
    raw = await generate_structured(prompt)
    errors, critic = await _review(prompt, raw)
    thread = [
        {"role": "drafter", "model": drafter, "action": "draft", "article": copy.deepcopy(raw)},
        _critic_turn(critic_model, errors, critic),
    ]
    revisions = 0
    while revisions < MAX_REVISIONS and _needs_revision(errors, critic):
        revisions += 1
        try:
            revised = await revise_structured(prompt, raw, errors, critic)
        except Exception as e:
            thread.append({"role": "drafter", "model": drafter, "action": "revise", "error": describe_error(e)})
            break
        thread.append({"role": "drafter", "model": drafter, "action": "revise", "article": copy.deepcopy(revised)})
        new_errors, new_critic = await _review(prompt, revised, critic.get("problems") or None)
        thread.append(_critic_turn(critic_model, new_errors, new_critic))
        # Keep whichever version is better; a worse revision never replaces a better draft.
        if _rank(new_errors, new_critic) >= _rank(errors, critic):
            raw, errors, critic = revised, new_errors, new_critic
            thread.append({"role": "decision", "kept": "revision"})
        else:
            thread.append({"role": "decision", "kept": "draft",
                           "reason": "the revision scored worse on checks or review"})

    draft_id = draft_id or str(uuid.uuid4())[:8]
    pending = load_pending()
    pending[draft_id] = {
        "article": raw,
        "eval_errors": errors,
        "critic": critic,
        "thread": thread,
        "revisions": revisions,
        "prompt": prompt,
        "status": "ready",
        "created": pending.get(draft_id, {}).get("created", int(time.time())),
        "started": pending.get(draft_id, {}).get("started"),
        "finished": int(time.time())
    }
    save_pending(pending)
    return {
        "draft_id": draft_id,
        "article": raw,
        "eval_errors": errors,
        "critic": critic,
        "thread": thread,
        "revisions": revisions,
        "status": "ready",
        "ready_for_approval": len(errors) == 0 and critic.get("pass") is True
    }

def start_generation(prompt: str) -> str:
    """Create a running draft record and return its id. The caller starts the background task."""
    draft_id = str(uuid.uuid4())[:8]
    pending = load_pending()
    pending[draft_id] = {
        "prompt": prompt,
        "status": "running",
        "started": int(time.time()),
        "created": int(time.time())
    }
    save_pending(pending)
    return draft_id

async def run_generation_background(draft_id: str, prompt: str):
    """Background task: run generate_draft and write the result under the given id."""
    try:
        await generate_draft(prompt, draft_id=draft_id)
    except Exception as e:
        log.exception("generation %s failed", draft_id)
        pending = load_pending()
        if draft_id in pending:
            pending[draft_id]["status"] = "failed"
            pending[draft_id]["error"] = describe_error(e)
            pending[draft_id]["finished"] = int(time.time())
            save_pending(pending)

async def approve_draft(draft_id: str, override: bool = False) -> dict:
    expire_old_drafts()
    pending = load_pending()
    if draft_id not in pending:
        raise DraftNotFound("draft not found")
    item = pending[draft_id]
    if item.get("status") == "running":
        raise ValueError("draft is still generating")
    raw = dict(item.get("article") or {})
    try:
        validated = ArticleDraft.model_validate(raw)
        article = validated.model_dump(mode="json")
    except ValidationError as e:
        raise ValueError(f"schema invalid (override does not skip schema): {e.error_count()} errors")
    errors = []
    if not override:
        errors = eval_article(article)
        errors.extend(await check_sources(article))
        if errors:
            raise ValueError(f"eval failed: {errors}")
    article["published"] = date.today().isoformat()
    article["author"] = "Franklin Woodard"
    article["ai_assisted"] = True
    existing = [a.get("slug") for a in load_articles()]
    article["slug"] = _dedupe_slug(article["slug"], existing)
    if override:
        article["overridden"] = True
    article["approved_at"] = int(time.time())
    articles = load_articles()
    articles.append(article)
    save_articles(articles)
    pending.pop(draft_id, None)
    save_pending(pending)
    return article

def list_pending() -> list[dict]:
    expire_old_drafts()
    pending = load_pending()
    return [{"draft_id": k, **v} for k, v in pending.items()]

def reject_draft(draft_id: str) -> bool:
    pending = load_pending()
    if draft_id not in pending:
        return False
    if pending[draft_id].get("status") == "running":
        return False
    pending.pop(draft_id)
    save_pending(pending)
    return True
