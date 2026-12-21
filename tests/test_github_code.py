# -*- coding: utf-8 -*-
"""Dedicated tests for ``github code`` (code search through gh, then the REST API).

Code search has no anonymous access and a bucket of 10 requests per minute; the
fixtures copy the response shape of 2026-12-21. The live smoke test is
``agent-reach check github --text``.
"""

import json
import urllib.error

import pytest

from agent_reach.channels import github
from agent_reach.channels.github import GitHubChannel
from agent_reach.runtime.dispatch import run_action
from agent_reach.runtime.result import (
    BAD_INPUT,
    NEED_SETUP,
    NOT_FOUND,
    RATE_LIMITED,
    UPSTREAM_BROKEN,
    ReachError,
)
from agent_reach.runtime.run import CommandFailed

HIT = {
    "name": "_client.py", "path": "httpx/_client.py", "sha": "e347fb5e",
    "html_url": "https://github.com/encode/httpx/blob/e347fb5e/httpx/_client.py",
    "score": 1.0,
    "repository": {"full_name": "encode/httpx", "owner": {"login": "encode"},
                   "html_url": "https://github.com/encode/httpx"},
    "text_matches": [
        {"object_type": "FileContent", "property": "content",
         "fragment": "class AsyncClient(BaseClient):\n    def __init__(self, *, "
                     "timeout: <em>Timeout</em> = TIMEOUT_DEFAULT) -> None:",
         "matches": [{"text": "Timeout", "indices": [60, 67]}]},
        {"object_type": "FileContent", "property": "content", "fragment": "<em>Timeout</em>(&#x27;)"},
    ],
}
FOUND = {
    "total_count": 20, "incomplete_results": False,
    "items": [HIT, {"path": "httpx/_other.py",
                    "html_url": "https://github.com/encode/httpx/blob/e/httpx/_other.py"}],
}
ACCEPT = "application/vnd.github.text-match+json"


def _gh(payload, stderr=None):
    """A stand-in for ``run_cmd``: records the gh argv and answers, or fails with `stderr`."""
    calls = []

    def fake(argv, *, timeout, env=None, **kwargs):
        calls.append({"argv": list(argv), "timeout": timeout, "env": env})
        if stderr is not None:
            raise CommandFailed("UPSTREAM_BROKEN", f"gh exited 1: {stderr.splitlines()[-1]}",
                                stderr=stderr)
        return json.dumps(payload)

    return fake, calls


def _api(payload, status=200, reply_headers=None):
    """A stand-in for ``http_request``: records the request and answers, or fails with `status`."""
    calls = []

    def fake(url, *, timeout, headers=None, **kwargs):
        calls.append({"url": url, "headers": dict(headers or {}), "timeout": timeout})
        if status != 200:
            raise urllib.error.HTTPError(url, status, "Failed", reply_headers or {}, None)
        return json.dumps(payload).encode()

    return fake, calls


@pytest.fixture(autouse=True)
def no_token_in_the_environment(monkeypatch):
    for name in ("GH_TOKEN", "GITHUB_TOKEN"):
        monkeypatch.delenv(name, raising=False)


def test_code_builds_the_query_and_maps_the_hits_through_gh(monkeypatch):
    fake, calls = _gh(FOUND)
    monkeypatch.setattr(github, "run_cmd", fake)
    out = run_action(GitHubChannel(), "code",
                     {"query": "AsyncClient", "repo": "encode/httpx", "lang": "Python", "limit": 1})
    assert out["ok"] is True and out["backend"] == "gh"
    call, = calls
    assert call["argv"] == ["gh", "api", "-H", f"Accept: {ACCEPT}",
                            "/search/code?q=AsyncClient+repo%3Aencode%2Fhttpx+language%3APython&per_page=1"]
    assert call["env"] == github._GH_READ_ONLY_ENV and abs(call["timeout"] - 30) < 1
    assert out["items"] == [{
        "title": "encode/httpx: httpx/_client.py",
        "url": "https://github.com/encode/httpx/blob/e347fb5e/httpx/_client.py",
        "author": "encode",
        "published_at": None,
        # Fragments come back highlighted and entity-encoded; both are undone here.
        "text": "class AsyncClient(BaseClient): def __init__(self, *, timeout: Timeout = "
                "TIMEOUT_DEFAULT) -> None:\n…\nTimeout(')",
        "raw": {"repository": "encode/httpx", "path": "httpx/_client.py", "sha": "e347fb5e",
                "score": 1.0, "matches": 2},
    }]


def test_code_quotes_a_language_with_spaces_and_caps_the_page_size(monkeypatch):
    fake, calls = _gh(FOUND)
    monkeypatch.setattr(github, "run_cmd", fake)
    items = GitHubChannel()._gh_code(query="timeout", lang="Jupyter Notebook", repo=None,
                                     limit=500, timeout=5)
    assert calls[0]["argv"][-1] == ('/search/code?q=timeout+language%3A%22Jupyter+Notebook%22'
                                    '&per_page=100')
    assert [item["raw"]["path"] for item in items] == ["httpx/_client.py", "httpx/_other.py"]
    # A hit without a repository object still gets a usable title and no author.
    assert items[1]["title"] == "httpx/_other.py" and items[1]["author"] is None
    assert items[1]["text"] is None and items[1]["raw"]["matches"] == 0


def test_code_through_the_rest_api_sends_a_token_only_when_there_is_one(monkeypatch):
    fake, calls = _api(FOUND)
    monkeypatch.setattr(github, "http_request", fake)
    monkeypatch.setattr(github, "run_cmd", lambda *a, **k: pytest.fail("gh must not be asked"))
    out = run_action(GitHubChannel(), "code", {"query": "AsyncClient"}, only_backend="github-api")
    assert out["ok"] is True and out["backend"] == "github-api"
    assert calls[0]["url"] == "https://api.github.com/search/code?q=AsyncClient&per_page=10"
    assert calls[0]["headers"] == {"Accept": ACCEPT, "User-Agent": "agent-reach"}
    monkeypatch.setenv("GH_TOKEN", "ghp_example")
    fake, calls = _api(FOUND)
    monkeypatch.setattr(github, "http_request", fake)
    run_action(GitHubChannel(), "code", {"query": "AsyncClient"}, only_backend="github-api")
    assert calls[0]["headers"]["Authorization"] == "Bearer ghp_example"


def test_no_hit_is_not_found_on_both_backends(monkeypatch):
    empty = {"total_count": 0, "incomplete_results": False, "items": []}
    monkeypatch.setattr(github, "run_cmd", _gh(empty)[0])
    monkeypatch.setattr(github, "http_request", _api(empty)[0])
    for backend in ("gh", "github-api"):
        out = run_action(GitHubChannel(), "code", {"query": "zzz-no-such-symbol"}, only_backend=backend)
        assert out["ok"] is False and out["error"]["code"] == NOT_FOUND
        assert "fewer keywords" in out["error"]["hint"]


def test_gh_without_a_login_falls_back_to_the_rest_api(monkeypatch):
    logged_out = "gh: To get started with GitHub CLI, please run:  gh auth login\n" \
                 "Alternatively, populate the GH_TOKEN environment variable with a GitHub token."
    monkeypatch.setattr(github, "run_cmd", _gh(FOUND, stderr=logged_out)[0])
    api, _calls = _api(FOUND)
    monkeypatch.setattr(github, "http_request", api)
    monkeypatch.setenv("GH_TOKEN", "ghp_example")
    out = run_action(GitHubChannel(), "code", {"query": "AsyncClient"})
    assert out["ok"] is True and out["backend"] == "github-api"
    assert [attempt["result"] for attempt in out["meta"]["attempts"]] == [NEED_SETUP, "ok"]


@pytest.mark.parametrize("stderr", [
    "gh: Bad credentials (HTTP 401)",
    "gh: To get started with GitHub CLI, please run:  gh auth login\n"
    "Alternatively, populate the GH_TOKEN environment variable with a GitHub token.",
])
def test_a_missing_or_rejected_login_is_a_setup_problem_on_both_backends(monkeypatch, stderr):
    for only_backend in (None, "github-api"):
        monkeypatch.setattr(github, "run_cmd", _gh(FOUND, stderr=stderr)[0])
        monkeypatch.setattr(github, "http_request", _api(FOUND, status=401)[0])
        out = run_action(GitHubChannel(), "code", {"query": "AsyncClient"}, only_backend=only_backend)
        assert out["ok"] is False and out["error"]["code"] == NEED_SETUP, only_backend
        assert "needs a login" in out["error"]["message"]
        assert "gh auth login" in out["error"]["hint"] and "never log in for them" in out["error"]["hint"]


def test_the_code_search_limit_is_ten_requests_a_minute(monkeypatch):
    limited = {"X-RateLimit-Remaining": "0", "X-RateLimit-Resource": "code_search"}
    for status, headers in ((403, limited), (429, {}), (403, {"Retry-After": "30"})):
        fake, _calls = _api(None, status=status, reply_headers=headers)
        monkeypatch.setattr(github, "http_request", fake)
        with pytest.raises(ReachError) as limited_error:
            github._api_code_get("/search/code?q=x", 5)
        assert limited_error.value.code == RATE_LIMITED
        assert "10 requests per minute" in limited_error.value.message
    monkeypatch.setattr(github, "http_request", _api(None, status=403)[0])
    with pytest.raises(ReachError) as denied:
        github._api_code_get("/search/code?q=x", 5)
    # A 403 without rate-limit evidence is still not called a rate limit.
    assert denied.value.code == UPSTREAM_BROKEN
    monkeypatch.setattr(github, "run_cmd", _gh(FOUND, stderr=(
        "gh: API rate limit exceeded for user someone. (But here's the good news: Authenticated "
        "requests get a higher rate limit.) (HTTP 403)"))[0])
    with pytest.raises(ReachError) as gh_limited:
        github._gh_code_get("/search/code?q=x", 5)
    assert gh_limited.value.code == RATE_LIMITED
    assert "10 requests per minute" in gh_limited.value.message


def test_github_itself_failing_is_not_blamed_on_the_login(monkeypatch):
    monkeypatch.setattr(github, "run_cmd", _gh(None, stderr="gh: HTTP 500: Internal Server Error")[0])
    with pytest.raises(CommandFailed):
        github._gh_code_get("/search/code?q=x", 5)


@pytest.mark.parametrize("params", [
    {"query": ""},
    {"repo": "encode"},
    {"repo": "encode/httpx/issues/1", "query": "x"},
    {"query": "x", "limit": 0},
    {"query": "x", "lang": 7},
    {"query": "x", "owner": "encode"},
])
def test_bad_input_is_rejected_before_any_access(params):
    fake, calls = _gh(FOUND)
    with pytest.MonkeyPatch.context() as monkeypatch:
        monkeypatch.setattr(github, "run_cmd", fake)
        out = run_action(GitHubChannel(), "code", params)
    assert out["error"]["code"] == BAD_INPUT and calls == []


def test_every_action_has_a_live_test_and_the_channel_still_reads_the_web():
    channel = GitHubChannel()
    assert [action.name for action in channel.actions] == ["search", "code", "read"]
    assert all(action.live_test for action in channel.actions)
    assert channel.can_handle("https://github.com/encode/httpx/blob/master/httpx/_client.py")
