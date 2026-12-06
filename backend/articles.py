import asyncio
import ipaddress
import json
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

ARTICLES_PATH = Path(__file__).parent / "data" / "articles.json"
PENDING_PATH = Path(__file__).parent / "data" / "pending_articles.json"
ARTICLES_PATH.parent.mkdir(exist_ok=True)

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
    if not ARTICLES_PATH.exists():
        return []
    try:
        return json.loads(ARTICLES_PATH.read_text())
    except Exception as e:
        raise RuntimeError(f"corrupt articles.json: {e}") from e

def save_articles(articles: list[dict]):
    _atomic_write(ARTICLES_PATH, json.dumps(articles, indent=2))

def load_pending() -> dict:
    if not PENDING_PATH.exists():
        return {}
    try:
        return json.loads(PENDING_PATH.read_text())
    except Exception as e:
        raise RuntimeError(f"corrupt pending_articles.json: {e}") from e

def save_pending(pending: dict):
    _atomic_write(PENDING_PATH, json.dumps(pending, indent=2))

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

async def call_llm(messages: list[dict], temperature: float = 0.3) -> str:
    api_key = os.environ.get("LLM_API_KEY")
    base_url = os.environ.get("LLM_BASE_URL", "https://api.openai.com/v1")
    model = os.environ.get("LLM_MODEL", "gpt-4o-mini")
    if not api_key:
        raise RuntimeError("LLM_API_KEY not set")
    async with httpx.AsyncClient() as client:
        r = await client.post(
            f"{base_url}/chat/completions",
            headers={"Authorization": f"Bearer {api_key}"},
            json={
                "model": model,
                "messages": messages,
                "response_format": {"type": "json_object"},
                "temperature": temperature,
            },
            timeout=90.0,
        )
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
    return json.loads(content)

async def critic_pass(prompt: str, article: dict) -> dict:
    rubric = f"""
You are a strict critic for an educational Bitcoin site aimed at skeptics.
Score 1-5 on accuracy, sourcing, understatement, usefulness to a skeptic.
Return ONLY JSON: {{"score": int, "problems": [string], "pass": bool}}
pass true only if score >= 4 and problems empty or trivial.

Prompt: {prompt}
Draft: {json.dumps(article)}
"""
    try:
        content = await call_llm([{"role": "user", "content": rubric}], temperature=0.1)
        return json.loads(content)
    except Exception as e:
        return {"score": 0, "problems": [f"critic error: {e}"], "pass": False}

def _dedupe_slug(slug: str, existing: list[str]) -> str:
    if slug not in existing:
        return slug
    i = 2
    while f"{slug}-{i}" in existing:
        i += 1
    return f"{slug}-{i}"

class DraftNotFound(Exception):
    pass

async def generate_draft(prompt: str) -> dict:
    expire_old_drafts()
    raw = await generate_structured(prompt)
    if "slug" in raw:
        raw["slug"] = slugify(raw["slug"])
    errors = eval_article(raw)
    if not any(e.startswith("schema") for e in errors):
        errors.extend(await check_sources(raw))
    critic = await critic_pass(prompt, raw)
    draft_id = str(uuid.uuid4())[:8]
    pending = load_pending()
    pending[draft_id] = {
        "article": raw,
        "eval_errors": errors,
        "critic": critic,
        "prompt": prompt,
        "created": int(time.time())
    }
    save_pending(pending)
    return {
        "draft_id": draft_id,
        "article": raw,
        "eval_errors": errors,
        "critic": critic,
        "ready_for_approval": len(errors) == 0 and critic.get("pass") is True
    }

async def approve_draft(draft_id: str, override: bool = False) -> dict:
    expire_old_drafts()
    pending = load_pending()
    if draft_id not in pending:
        raise DraftNotFound("draft not found")
    item = pending[draft_id]
    raw = dict(item["article"])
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
    pending.pop(draft_id)
    save_pending(pending)
    return True
