import json
import os
import time
import uuid
from pathlib import Path
from typing import Any
import httpx

ARTICLES_PATH = Path(__file__).parent / "data" / "articles.json"
PENDING_PATH = Path(__file__).parent / "data" / "pending_articles.json"
ARTICLES_PATH.parent.mkdir(exist_ok=True)

HYPE_WORDS = {"revolution", "moon", "guaranteed", "to the moon", "get rich", "lambo"}

def load_articles() -> list[dict]:
    if not ARTICLES_PATH.exists():
        return []
    try:
        return json.loads(ARTICLES_PATH.read_text())
    except Exception:
        return []

def save_articles(articles: list[dict]):
    ARTICLES_PATH.write_text(json.dumps(articles, indent=2))

def load_pending() -> dict:
    if not PENDING_PATH.exists():
        return {}
    try:
        return json.loads(PENDING_PATH.read_text())
    except Exception:
        return {}

def save_pending(pending: dict):
    PENDING_PATH.write_text(json.dumps(pending, indent=2))

def eval_article(article: dict) -> list[str]:
    errors = []
    required = ["slug", "title", "category", "published", "author", "sources", "body", "why_it_mattered", "notes"]
    for field in required:
        if not article.get(field):
            errors.append(f"missing {field}")
    body = article.get("body", "")
    words = body.split()
    if len(words) < 200 or len(words) > 700:
        errors.append("body length outside 200-700 words")
    if not article.get("sources") or not isinstance(article.get("sources"), list):
        errors.append("sources must be a non-empty list")
    lower = body.lower()
    for word in HYPE_WORDS:
        if word in lower:
            errors.append(f"hype word: {word}")
    if "composite" in lower and "composite" not in article.get("notes", "").lower() and "composite" not in body[:200].lower():
        errors.append("composite disclosure missing from start or notes")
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
    schema_prompt = f"""
You are writing a short, understated educational article about Bitcoin for skeptics.
Return ONLY valid JSON with these exact keys:
slug, title, summary, category (one of: explainer, in-the-wild, skeptic),
published (YYYY-MM-DD), author, sources (array of {{title, url}}),
body (Markdown, 300-600 words),
why_it_mattered (one sentence), notes.

No hype. No price talk. Cite sources for factual claims. Prefer primary sources.
If the piece is a composite, say so in the first paragraph and in notes.

Topic:
{prompt}
"""
    content = await call_llm([{"role": "user", "content": schema_prompt}])
    return json.loads(content)

async def critic_pass(prompt: str, article: dict) -> dict:
    rubric = f"""
You are a strict critic for an educational Bitcoin site aimed at skeptics.
Score the draft 1-5 on: accuracy, sourcing, understatement, usefulness to a skeptic.
Return ONLY JSON: {{"score": int, "problems": [string], "pass": bool}}
pass is true only if score >= 4 and problems is empty or only trivial.

Original prompt: {prompt}

Draft:
{json.dumps(article, indent=2)}
"""
    content = await call_llm([{"role": "user", "content": rubric}], temperature=0.1)
    return json.loads(content)

async def generate_draft(prompt: str) -> dict:
    article = await generate_structured(prompt)
    errors = eval_article(article)
    critic = await critic_pass(prompt, article)
    draft_id = str(uuid.uuid4())[:8]
    pending = load_pending()
    pending[draft_id] = {
        "article": article,
        "eval_errors": errors,
        "critic": critic,
        "prompt": prompt,
        "created": int(time.time())
    }
    save_pending(pending)
    return {
        "draft_id": draft_id,
        "article": article,
        "eval_errors": errors,
        "critic": critic,
        "ready_for_approval": len(errors) == 0 and critic.get("pass") is True
    }

def approve_draft(draft_id: str) -> dict:
    pending = load_pending()
    if draft_id not in pending:
        raise ValueError("draft not found")
    item = pending.pop(draft_id)
    article = item["article"]
    article["approved_at"] = int(time.time())
    articles = load_articles()
    articles.append(article)
    save_articles(articles)
    save_pending(pending)
    return article
