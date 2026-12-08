"""Article generator tests. No network: DNS, HTTP and the LLM are all faked."""
import asyncio
import json
import time
from datetime import date

import pytest

import articles
from articles import (
    DraftNotFound, approve_draft, check_sources, eval_article, is_public_https,
    list_pending, load_articles, load_pending, reject_draft, save_pending, slugify,
)


def run(coro):
    return asyncio.run(coro)


@pytest.fixture(autouse=True)
def temp_data(tmp_path, monkeypatch):
    """Every test gets its own empty data files via DATA_DIR."""
    monkeypatch.setenv("DATA_DIR", str(tmp_path))


@pytest.fixture
def no_source_check(monkeypatch):
    async def ok(article):
        return []
    monkeypatch.setattr(articles, "check_sources", ok)


def valid_article(**overrides):
    a = {
        "slug": "why-difficulty-adjusts",
        "title": "Why difficulty adjusts",
        "summary": "A plain explanation.",
        "category": "explainer",
        "published": "2026-01-01",
        "author": "LLM",
        "sources": [{"title": "Bitcoin whitepaper", "url": "https://bitcoin.org/bitcoin.pdf"}],
        "body": "word " * 250,
        "why_it_mattered": "It keeps blocks near ten minutes.",
        "notes": "",
    }
    a.update(overrides)
    return a


def add_draft(draft_id="d1", article=None, created=None, status="ready"):
    pending = load_pending()
    pending[draft_id] = {
        "article": article or valid_article(),
        "eval_errors": [],
        "critic": {"score": 5, "problems": [], "pass": True},
        "prompt": "test",
        "status": status,
        "created": created if created is not None else int(time.time()),
    }
    save_pending(pending)


# ---------- slugify / eval ----------

def test_slugify():
    assert slugify("Running A Node!") == "running-a-node"
    assert slugify("  --Hello   World--  ") == "hello-world"
    assert slugify("!!!") == "article"
    assert len(slugify("a" * 200)) == 80


def test_valid_article_passes_eval():
    assert eval_article(valid_article()) == []


def test_eval_length():
    assert any("length" in e for e in eval_article(valid_article(body="short")))


def test_eval_hype_word_boundaries():
    assert any("hype" in e for e in eval_article(valid_article(body="word " * 250 + "revolution")))
    assert eval_article(valid_article(body="word " * 250 + "honeymoon")) == []


def test_eval_unknown_metric_marker():
    errs = eval_article(valid_article(body="word " * 250 + "\n\n{{metric:price}}"))
    assert any("unknown metric marker: price" in e for e in errs)
    assert eval_article(valid_article(body="word " * 250 + "\n\n{{metric:hashrate}}")) == []


def test_eval_composite_disclosure():
    body = "word " * 250 + " this composite story"
    assert any("composite" in e for e in eval_article(valid_article(body=body)))
    assert eval_article(valid_article(body=body, notes="Composite example.")) == []


def test_eval_schema_errors():
    assert any(e.startswith("schema") for e in eval_article(valid_article(category="opinion")))
    assert any(e.startswith("schema") for e in eval_article(valid_article(sources=["https://x.org"])))
    assert any(e.startswith("schema") for e in eval_article(valid_article(sources=[{"title": "x", "url": "not a url"}])))


# ---------- storage ----------

def test_corrupt_files_raise(tmp_path):
    (tmp_path / "articles.json").write_text("{not json")
    (tmp_path / "pending_articles.json").write_text("{not json")
    with pytest.raises(RuntimeError):
        load_articles()
    with pytest.raises(RuntimeError):
        load_pending()


# ---------- approve / reject / expiry ----------

def test_approve_publishes_with_server_fields(no_source_check):
    add_draft()
    a = run(approve_draft("d1"))
    assert a["ai_assisted"] is True
    assert a["author"] == "Franklin Woodard"
    assert a["published"] == date.today().isoformat()
    assert "overridden" not in a
    assert load_articles()[0]["slug"] == "why-difficulty-adjusts"
    assert load_pending() == {}
    json.dumps(load_articles())


def test_approve_dedupes_slug(no_source_check):
    add_draft("d1")
    add_draft("d2")
    run(approve_draft("d1"))
    assert run(approve_draft("d2"))["slug"] == "why-difficulty-adjusts-2"


def test_approve_refuses_failing_eval(no_source_check):
    add_draft(article=valid_article(body="short"))
    with pytest.raises(ValueError, match="eval failed"):
        run(approve_draft("d1"))
    assert load_articles() == []


def test_approve_refuses_unreachable_sources(monkeypatch):
    async def dead(article):
        return ["source unreachable (404): https://bitcoin.org/bitcoin.pdf"]
    monkeypatch.setattr(articles, "check_sources", dead)
    add_draft()
    with pytest.raises(ValueError, match="eval failed"):
        run(approve_draft("d1"))


def test_override_skips_content_rules_and_is_recorded(no_source_check):
    add_draft(article=valid_article(body="short"))
    a = run(approve_draft("d1", override=True))
    assert a["overridden"] is True


def test_override_never_skips_schema(no_source_check):
    add_draft(article=valid_article(category="opinion"))
    with pytest.raises(ValueError, match="schema"):
        run(approve_draft("d1", override=True))
    assert load_articles() == []


def test_approve_unknown_draft():
    with pytest.raises(DraftNotFound):
        run(approve_draft("nope"))


def test_reject():
    add_draft()
    assert reject_draft("d1") is True
    assert reject_draft("d1") is False
    assert load_pending() == {}


def test_expired_drafts_are_dropped():
    add_draft("old", created=int(time.time()) - articles.DRAFT_TTL - 1)
    add_draft("new")
    assert [d["draft_id"] for d in list_pending()] == ["new"]


def test_approve_refuses_running_draft():
    add_draft(status="running")
    with pytest.raises(ValueError, match="still generating"):
        run(approve_draft("d1"))


def test_reject_refuses_running_draft():
    add_draft(status="running")
    assert reject_draft("d1") is False
    assert "d1" in load_pending()


def test_startup_marks_running_failed():
    add_draft(status="running")
    articles.mark_leftover_running_failed()
    item = load_pending()["d1"]
    assert item["status"] == "failed"
    assert "interrupted" in item["error"]


# ---------- is_public_https ----------

@pytest.mark.parametrize("addresses, expected", [
    (["93.184.215.14"], True),
    (["2606:2800:21f:cb07:6820:80da:af6b:8b2c"], True),
    (["10.0.0.5"], False),
    (["192.168.1.1"], False),
    (["127.0.0.1"], False),
    (["169.254.169.254"], False),
    (["::1"], False),
    (["fe80::1"], False),
    (["93.184.215.14", "10.0.0.5"], False),
    ([], False),
])
def test_is_public_https_by_address(monkeypatch, addresses, expected):
    async def fake_resolve(host, port):
        return addresses
    monkeypatch.setattr(articles, "_resolve", fake_resolve)
    assert run(is_public_https("https://example.org/page")) is expected


def test_is_public_https_rejects_non_https_and_dns_failure(monkeypatch):
    async def fail(host, port):
        raise OSError("no such host")
    monkeypatch.setattr(articles, "_resolve", fail)
    assert run(is_public_https("http://example.org")) is False
    assert run(is_public_https("https://does-not-exist.invalid")) is False


# ---------- check_sources (fake HTTP client) ----------

class FakeResponse:
    def __init__(self, status, location=None):
        self.status_code = status
        self.headers = {"location": location} if location else {}
        self.is_redirect = 300 <= status < 400 and location is not None


class FakeStream:
    def __init__(self, resp):
        self.resp = resp

    async def __aenter__(self):
        return self.resp

    async def __aexit__(self, *exc):
        return False


def fake_client(head_routes, get_routes=None):
    get_routes = get_routes or {}

    class Client:
        def __init__(self, *a, **kw):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *exc):
            return False

        async def head(self, url):
            return FakeResponse(*head_routes.get(url, (404, None)))

        def stream(self, method, url):
            return FakeStream(FakeResponse(*get_routes.get(url, (404, None))))

    return Client


@pytest.fixture
def all_public(monkeypatch):
    async def public(url):
        return url.startswith("https://") and "internal" not in url
    monkeypatch.setattr(articles, "is_public_https", public)


def sources(*urls):
    return {"sources": [{"title": "s", "url": u} for u in urls]}


def test_sources_ok(monkeypatch, all_public):
    monkeypatch.setattr(articles.httpx, "AsyncClient", fake_client({"https://a.org/": (200, None)}))
    assert run(check_sources(sources("https://a.org/"))) == []


def test_head_rejected_falls_back_to_get(monkeypatch, all_public):
    client = fake_client({"https://a.org/": (405, None)}, {"https://a.org/": (200, None)})
    monkeypatch.setattr(articles.httpx, "AsyncClient", client)
    assert run(check_sources(sources("https://a.org/"))) == []


def test_unreachable_source(monkeypatch, all_public):
    monkeypatch.setattr(articles.httpx, "AsyncClient", fake_client({}))
    assert any("unreachable" in e for e in run(check_sources(sources("https://gone.org/"))))


def test_redirect_followed_and_checked(monkeypatch, all_public):
    routes = {"https://a.org/": (301, "/new"), "https://a.org/new": (200, None)}
    monkeypatch.setattr(articles.httpx, "AsyncClient", fake_client(routes))
    assert run(check_sources(sources("https://a.org/"))) == []


def test_redirect_to_private_rejected(monkeypatch, all_public):
    routes = {"https://a.org/": (302, "https://internal.local/")}
    monkeypatch.setattr(articles.httpx, "AsyncClient", fake_client(routes))
    assert any("non-public" in e for e in run(check_sources(sources("https://a.org/"))))


def test_too_many_redirects(monkeypatch, all_public):
    routes = {f"https://a.org/{i}": (301, f"/{i + 1}") for i in range(10)}
    monkeypatch.setattr(articles.httpx, "AsyncClient", fake_client(routes))
    assert any("too many redirects" in e for e in run(check_sources(sources("https://a.org/0"))))


def test_non_public_source_rejected_without_request(monkeypatch, all_public):
    monkeypatch.setattr(articles.httpx, "AsyncClient", fake_client({}))
    errs = run(check_sources(sources("http://a.org/", "https://internal.local/")))
    assert len(errs) == 2 and all("not public" in e for e in errs)
