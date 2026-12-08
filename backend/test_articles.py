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
    """Every test gets its own empty data files."""
    monkeypatch.setattr(articles, "ARTICLES_PATH", tmp_path / "articles.json")
    monkeypatch.setattr(articles, "PENDING_PATH", tmp_path / "pending_articles.json")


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


def add_draft(draft_id="d1", article=None, created=None):
    pending = load_pending()
    pending[draft_id] = {
        "article": article or valid_article(),
        "eval_errors": [],
        "critic": {"score": 5, "problems": [], "pass": True},
        "prompt": "test",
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
    # "moon" inside "honeymoon" is not hype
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

def test_corrupt_files_raise():
    articles.ARTICLES_PATH.write_text("{not json")
    articles.PENDING_PATH.write_text("{not json")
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
    json.dumps(load_articles())  # stored record is plain JSON (URLs serialized)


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
    (["93.184.215.14", "10.0.0.5"], False),  # any private address fails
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
    """head_routes / get_routes: {url: (status, location)}; unknown URLs return 404."""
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


# ---------- providers / cross-model critic ----------

LLM_VARS = ("LLM_API_KEY", "LLM_BASE_URL", "LLM_MODEL", "CRITIC_API_KEY", "CRITIC_BASE_URL", "CRITIC_MODEL",
            "LLM_JSON_MODE", "CRITIC_JSON_MODE", "LLM_TIMEOUT")


@pytest.fixture
def env(monkeypatch):
    for v in LLM_VARS:
        monkeypatch.delenv(v, raising=False)
    monkeypatch.setenv("LLM_API_KEY", "xai-key")
    monkeypatch.setenv("LLM_BASE_URL", "https://api.x.ai/v1")
    monkeypatch.setenv("LLM_MODEL", "grok-test")
    return monkeypatch


def test_critic_falls_back_to_drafter_settings(env):
    assert articles.llm_config("critic") == articles.llm_config("drafter")
    assert articles.llm_config("critic")["model"] == "grok-test"


def test_critic_uses_its_own_provider(env):
    env.setenv("CRITIC_API_KEY", "anthropic-key")
    env.setenv("CRITIC_BASE_URL", "https://api.anthropic.com/v1/")
    env.setenv("CRITIC_MODEL", "claude-test")
    c = articles.llm_config("critic")
    assert (c["api_key"], c["base_url"], c["model"]) == ("anthropic-key", "https://api.anthropic.com/v1", "claude-test")
    assert c["json_mode"] is False
    assert articles.llm_config("drafter")["json_mode"] is True


def test_critic_key_without_model_is_an_error(env):
    env.setenv("CRITIC_API_KEY", "k")
    with pytest.raises(RuntimeError, match="CRITIC_BASE_URL and CRITIC_MODEL"):
        articles.llm_config("critic")


def _capture_client(sent):
    class Resp:
        def raise_for_status(self):
            pass

        def json(self):
            return {"choices": [{"message": {"content": "{}"}}]}

    class Client:
        def __init__(self, *a, **kw):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *exc):
            return False

        async def post(self, url, headers, json, timeout):
            sent.append({"url": url, "headers": headers, "json": json})
            return Resp()

    return Client


def test_call_llm_payload_per_provider(env):
    env.setenv("CRITIC_API_KEY", "anthropic-key")
    env.setenv("CRITIC_BASE_URL", "https://api.anthropic.com/v1")
    env.setenv("CRITIC_MODEL", "claude-test")
    sent = []
    env.setattr(articles.httpx, "AsyncClient", _capture_client(sent))
    run(articles.call_llm([{"role": "user", "content": "x"}], temperature=0.1))
    run(articles.call_llm([{"role": "user", "content": "x"}], temperature=0.1, role="critic"))
    grok, claude = sent
    assert grok["url"] == "https://api.x.ai/v1/chat/completions"
    assert grok["json"]["response_format"] == {"type": "json_object"} and grok["json"]["temperature"] == 0.1
    assert claude["url"] == "https://api.anthropic.com/v1/chat/completions"
    assert claude["headers"]["Authorization"] == "Bearer anthropic-key"
    assert "response_format" not in claude["json"] and "temperature" not in claude["json"]


@pytest.mark.parametrize("content", [
    '{"score": 4}',
    '```json\n{"score": 4}\n```',
    'Here is my review:\n{"score": 4}\nThanks.',
])
def test_parse_json_tolerates_wrapping(content):
    assert articles.parse_json(content) == {"score": 4}


@pytest.fixture
def scripted(env, no_source_check):
    """Script the drafter, the reviser and the critic; record what they were given."""
    calls = {"revise": [], "critic": 0, "critic_previous": []}

    def setup(critic_results, revised=None, revise_error=None):
        async def draft(prompt):
            return valid_article(title="First draft")

        async def revise(prompt, article, errors, critic):
            calls["revise"].append({"errors": errors, "critic": critic})
            if revise_error:
                raise revise_error
            return revised or valid_article(title="Revised draft")

        async def critic(prompt, article, previous_problems=None):
            result = critic_results[min(calls["critic"], len(critic_results) - 1)]
            calls["critic"] += 1
            calls["critic_previous"].append(previous_problems)
            return result

        env.setattr(articles, "generate_structured", draft)
        env.setattr(articles, "revise_structured", revise)
        env.setattr(articles, "critic_pass", critic)
        return calls

    return setup


PASS = {"score": 5, "problems": [], "pass": True}
FAIL = {"score": 2, "problems": ["claims a figure without a source"], "pass": False}


def test_no_revision_when_first_draft_passes(scripted):
    calls = scripted([PASS])
    d = run(articles.generate_draft("difficulty"))
    assert d["revisions"] == 0 and calls["revise"] == []
    assert [t["role"] for t in d["thread"]] == ["drafter", "critic"]
    assert d["ready_for_approval"] is True


def test_failed_critic_triggers_one_revision(scripted):
    calls = scripted([FAIL, PASS])
    d = run(articles.generate_draft("difficulty"))
    assert d["revisions"] == 1
    assert calls["revise"][0]["critic"]["problems"] == FAIL["problems"]
    assert d["article"]["title"] == "Revised draft"
    assert [(t["role"], t.get("action")) for t in d["thread"]] == [
        ("drafter", "draft"), ("critic", None), ("drafter", "revise"), ("critic", None), ("decision", None)]
    assert d["thread"][-1]["kept"] == "revision"
    assert d["thread"][0]["model"] == "grok-test"
    assert d["ready_for_approval"] is True
    stored = load_pending()[d["draft_id"]]
    assert stored["thread"] == d["thread"] and stored["revisions"] == 1


def test_revises_at_most_once(scripted):
    calls = scripted([FAIL, FAIL])
    d = run(articles.generate_draft("difficulty"))
    assert len(calls["revise"]) == 1 and d["revisions"] == 1
    assert d["ready_for_approval"] is False


def test_eval_errors_trigger_revision_even_if_critic_passes(scripted, env):
    calls = scripted([PASS])

    async def short_draft(prompt):
        return valid_article(body="too short")
    env.setattr(articles, "generate_structured", short_draft)

    d = run(articles.generate_draft("difficulty"))
    assert "body length outside 200-700 words" in calls["revise"][0]["errors"]
    assert d["eval_errors"] == []


def test_critic_error_alone_does_not_trigger_revision(scripted):
    calls = scripted([{"score": 0, "problems": ["critic error: boom"], "pass": False, "error": True}])
    d = run(articles.generate_draft("difficulty"))
    assert calls["revise"] == [] and d["revisions"] == 0


def test_failed_revision_keeps_first_draft(scripted):
    scripted([FAIL], revise_error=ValueError("bad json"))
    d = run(articles.generate_draft("difficulty"))
    assert d["article"]["title"] == "First draft"
    assert d["thread"][-1] == {"role": "drafter", "model": "grok-test", "action": "revise", "error": "ValueError: bad json"}


def test_thread_keeps_each_version_of_the_article(scripted):
    scripted([FAIL, PASS])
    d = run(articles.generate_draft("difficulty"))
    drafts = [t["article"]["title"] for t in d["thread"] if t["role"] == "drafter"]
    assert drafts == ["First draft", "Revised draft"]


def test_worse_revision_does_not_replace_draft(scripted, env):
    # First draft passes the checks but not the critic; the revision breaks the schema.
    scripted([FAIL, PASS], revised=valid_article(title="Broken revision", category="opinion"))
    d = run(articles.generate_draft("difficulty"))
    assert d["article"]["title"] == "First draft"
    assert d["eval_errors"] == [] and d["critic"] == FAIL
    assert d["thread"][-1] == {"role": "decision", "kept": "draft",
                               "reason": "the revision scored worse on checks or review"}
    assert load_pending()[d["draft_id"]]["article"]["title"] == "First draft"


def test_second_critic_is_told_previous_problems(scripted):
    resolved = {**PASS, "resolved": FAIL["problems"], "unresolved": []}
    calls = scripted([FAIL, resolved])
    d = run(articles.generate_draft("difficulty"))
    assert calls["critic_previous"] == [None, FAIL["problems"]]
    final_review = [t for t in d["thread"] if t["role"] == "critic"][-1]
    assert final_review["resolved"] == FAIL["problems"] and final_review["unresolved"] == []


def test_critic_rubric_asks_about_previous_problems(env, monkeypatch):
    seen = []

    async def fake_call(messages, temperature=0.3, role="drafter"):
        seen.append(messages[0]["content"])
        return '{"score": 5, "problems": [], "pass": true, "resolved": ["x"], "unresolved": []}'
    monkeypatch.setattr(articles, "call_llm", fake_call)
    r = run(articles.critic_pass("t", valid_article(), ["claims a figure without a source"]))
    assert "claims a figure without a source" in seen[0] and '"resolved"' in seen[0]
    assert r["resolved"] == ["x"]
    run(articles.critic_pass("t", valid_article()))
    assert "previous review" not in seen[1]


def test_json_mode_override(env):
    env.setenv("CRITIC_API_KEY", "k")
    env.setenv("CRITIC_BASE_URL", "https://gateway.example.com/v1")
    env.setenv("CRITIC_MODEL", "claude-test")
    assert articles.llm_config("critic")["json_mode"] is True
    env.setenv("CRITIC_JSON_MODE", "false")
    assert articles.llm_config("critic")["json_mode"] is False
    env.setenv("LLM_JSON_MODE", "false")
    assert articles.llm_config("drafter")["json_mode"] is False


# ---------- timeouts and error messages ----------

def test_llm_timeout_setting(env):
    assert articles.llm_timeout() == 90.0
    env.setenv("LLM_TIMEOUT", "240")
    assert articles.llm_timeout() == 240.0
    for bad in ("abc", "0", "-5"):
        env.setenv("LLM_TIMEOUT", bad)
        assert articles.llm_timeout() == 90.0


def test_describe_error_is_never_blank():
    assert articles.describe_error(ValueError("bad json")) == "ValueError: bad json"
    assert articles.describe_error(TimeoutError()) == "TimeoutError"


def test_llm_timeout_gives_a_clear_message(env):
    env.setenv("LLM_TIMEOUT", "120")
    seen = {}

    class SlowClient:
        def __init__(self, *a, **kw):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *exc):
            return False

        async def post(self, url, headers, json, timeout):
            seen["timeout"] = timeout
            raise articles.httpx.ReadTimeout("")

    env.setattr(articles.httpx, "AsyncClient", SlowClient)
    with pytest.raises(TimeoutError, match=r"drafter LLM call \(grok-test\) exceeded 120s"):
        run(articles.call_llm([{"role": "user", "content": "x"}]))
    assert seen["timeout"] == 120.0
