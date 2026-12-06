import pytest
from articles import eval_article, slugify, is_public_https
import asyncio

def test_slugify():
    assert slugify("Running A Node!") == "running-a-node"

def test_eval_length():
    article = {
        "slug": "test", "title": "T", "category": "explainer", "published": "2026-01-01",
        "author": "A", "sources": [{"title": "S", "url": "https://example.com"}],
        "body": "short", "why_it_mattered": "w", "notes": "n"
    }
    errs = eval_article(article)
    assert any("length" in e for e in errs)

def test_eval_hype():
    long_body = "word " * 300 + " revolution "
    article = {
        "slug": "test", "title": "T", "category": "explainer", "published": "2026-01-01",
        "author": "A", "sources": [{"title": "S", "url": "https://example.com"}],
        "body": long_body, "why_it_mattered": "w", "notes": "n"
    }
    errs = eval_article(article)
    assert any("hype" in e for e in errs)

@pytest.mark.asyncio
async def test_is_public_https_rejects_http():
    assert await is_public_https("http://example.com") is False
