import json
import os
import time
from pathlib import Path
from typing import Any
import httpx

ARTICLES_PATH = Path(__file__).parent / "data" / "articles.json"
ARTICLES_PATH.parent.mkdir(exist_ok=True)

HYPE_WORDS = {"revolution", "moon", "guaranteed", "to the moon", "get rich"}

def load_articles() -> list[dict]:
    if not ARTICLES_PATH.exists():
        return []
    try:
        return json.loads(ARTICLES_PATH.read_text())
    except Exception:
        return []

def save_articles(articles: list[dict]):
    ARTICLES_PATH.write_text(json.dumps(articles, indent=2))

def eval_article(article: dict) -> list[str]:
    errors = []
    required = ["slug", "title", "category", "published", "author", "sources", "body", "why_it_mattered", "notes"]
    for field in required:
        if not article.get(field):
            errors.append(f"missing {field}")
    body = article.get("body", "")
    if len(body.split()) > 800:
        errors.append("body too long")
    if not article.get("sources"):
        errors.append("no sources")
    lower = body.lower()
    for word in HYPE_WORDS:
        if word in lower:
            errors.append(f"hype word: {word}")
    return errors

async def generate_structured(prompt: str) -> dict:
    """Call an OpenAI-compatible endpoint. Configure via env."""
    api_key = os.environ.get("LLM_API_KEY")
    base_url = os.environ.get("LLM_BASE_URL", "https://api.openai.com/v1")
    model = os.environ.get("LLM_MODEL", "gpt-4o-mini")
    if not api_key:
        raise RuntimeError("LLM_API_KEY not set")

    schema_prompt = f"""
You are writing a short, understated educational article about Bitcoin.
Return ONLY valid JSON with these exact keys:
slug, title, summary, category (one of: explainer, in-the-wild, skeptic),
published (YYYY-MM-DD), author, sources (array of {{title, url}}),
body (Markdown, 300-600 words, may include {{{{metric:nodes}}}} style markers),
why_it_mattered (one sentence), notes (disclosure if composite).

No hype. No price predictions. Cite sources. Audience is skeptics.

Topic / notes from user:
{prompt}
"""
    async with httpx.AsyncClient() as client:
        r = await client.post(
            f"{base_url}/chat/completions",
            headers={"Authorization": f"Bearer {api_key}"},
            json={
                "model": model,
                "messages": [{"role": "user", "content": schema_prompt}],
                "response_format": {"type": "json_object"},
                "temperature": 0.3,
            },
            timeout=60.0,
        )
        r.raise_for_status()
        content = r.json()["choices"][0]["message"]["content"]
        return json.loads(content)

async def generate_and_store(prompt: str) -> dict:
    article = await generate_structured(prompt)
    errors = eval_article(article)
    if errors:
        return {"status": "eval_failed", "errors": errors, "draft": article}
    article["generated_at"] = int(time.time())
    articles = load_articles()
    articles.append(article)
    save_articles(articles)
    return {"status": "ok", "article": article}
