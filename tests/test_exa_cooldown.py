# -*- coding: utf-8 -*-
"""An Exa limit pauses Exa, not the channel that happened to call it.

Several channels search through Exa's free hosted MCP (news, factcheck,
nekretnine, startupfunds, helloworld, web) while their other actions read the
sites directly (RSS, HTML, JSON). A limit reported by Exa is a limit of that
shared provider: it pauses every Exa call for an hour, and leaves the
channels' non-Exa actions working.
"""

import json
import urllib.error
from unittest.mock import patch

import pytest

from agent_reach.channels import news as news_mod
from agent_reach.channels.base import Action, Channel, Param
from agent_reach.channels.news import NewsChannel
from agent_reach.channels.web import EXA_SCOPE, _exa_call
from agent_reach.runtime import dispatch, state
from agent_reach.runtime.dispatch import run_action
from agent_reach.runtime.result import RATE_LIMITED, ReachError, make_item

LIMIT_PAYLOAD = json.dumps({"result": {"isError": True, "content": [
    {"type": "text", "text": "You've hit Exa's free MCP rate limit."}]}}).encode()
OK_PAYLOAD = json.dumps({"result": {"content": [
    {"type": "text", "text": "Title: A\nURL: https://n1info.rs/a\n\nbody"}]}}).encode()


class MixedChannel(Channel):
    """`search` goes through Exa, `latest` reads the site itself."""

    name = "mixed"
    description = "test channel"
    level = "default"
    actions = (
        Action("search", "s", (Param("query", "q"),), (("exa", "_search"),)),
        Action("latest", "l", (), (("site", "_latest"),)),
    )

    def can_handle(self, url):
        return False

    def _search(self, *, query, timeout):
        return [make_item(title=_exa_call("web_search_exa", {"query": query}, timeout))]

    def _latest(self, *, timeout):
        return [make_item(title="from the site")]


def _limit():
    return patch("agent_reach.channels.web.http_request", return_value=LIMIT_PAYLOAD)


def test_exa_limit_leaves_the_channels_other_actions_working():
    ch = MixedChannel()
    with _limit():
        out = run_action(ch, "search", {"query": "x"})
    assert out["error"]["code"] == RATE_LIMITED
    assert run_action(ch, "latest", {})["ok"] is True
    cooldowns = state.load().get("cooldowns", {})
    assert "mixed" not in cooldowns
    assert cooldowns[EXA_SCOPE]["code"] == RATE_LIMITED


def test_exa_limit_pauses_every_exa_caller_without_spending_a_request():
    with _limit():
        run_action(MixedChannel(), "search", {"query": "x"})
    with patch("agent_reach.channels.web.http_request") as request:
        with pytest.raises(ReachError) as exc:
            _exa_call("web_search_exa", {"query": "other channel"}, 5)
    request.assert_not_called()
    assert exc.value.code == RATE_LIMITED
    assert exc.value.scope == EXA_SCOPE
    assert "seconds" in exc.value.hint
    assert "built-in web search" in exc.value.hint


def test_exa_pause_ends_after_the_cooldown(monkeypatch):
    with _limit():
        run_action(MixedChannel(), "search", {"query": "x"})
    monkeypatch.setattr(dispatch.state, "age_seconds", lambda stamp: dispatch.RATE_LIMIT_SECONDS + 1)
    with patch("agent_reach.channels.web.http_request", return_value=OK_PAYLOAD) as request:
        assert "Title: A" in _exa_call("web_search_exa", {"query": "q"}, 5)
    request.assert_called_once()


def test_exa_http_429_is_a_provider_limit():
    error = urllib.error.HTTPError("https://mcp.exa.ai/mcp", 429, "Too Many Requests", {}, None)
    with patch("agent_reach.channels.web.http_request", side_effect=error) as request:
        out = run_action(MixedChannel(), "search", {"query": "x"})
    request.assert_called_once()
    assert out["error"]["code"] == RATE_LIMITED
    assert "mixed" not in state.load().get("cooldowns", {})
    assert EXA_SCOPE in state.load()["cooldowns"]


RSS = """<?xml version="1.0"?><rss version="2.0"><channel><title>N1</title>
<item><title>Naslov</title><link>https://n1info.rs/vesti/naslov/</link>
<pubDate>Thu, 18 Dec 2026 09:00:00 +0100</pubDate><description>Opis</description></item>
</channel></rss>"""


def test_news_latest_still_works_after_an_exa_limit_on_news_search():
    with _limit():
        searched = run_action(NewsChannel(), "search", {"query": "Beograd"})
    assert searched["error"]["code"] == RATE_LIMITED
    with patch.object(news_mod, "_fetch", return_value=RSS):
        latest = run_action(NewsChannel(), "latest", {"limit": 3})
    assert latest["ok"] is True


def test_a_platform_limit_still_pauses_the_whole_channel():
    ch = MixedChannel()
    ch._latest = lambda **kwargs: (_ for _ in ()).throw(ReachError(RATE_LIMITED, "HTTP 429"))
    assert run_action(ch, "latest", {})["error"]["code"] == RATE_LIMITED
    assert "mixed" in state.load()["cooldowns"]
    assert run_action(ch, "search", {"query": "x"})["error"]["code"] == RATE_LIMITED
