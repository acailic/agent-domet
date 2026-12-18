# -*- coding: utf-8 -*-
"""Dedicated tests for the ``hackernews`` channel (Algolia HN Search API).

Fixtures copy the API shapes from 2026-12-18; ``_fetch`` is stubbed per URL. The live
smoke test is ``agent-reach check hackernews --text``.
"""

from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

import pytest

from agent_reach.channels import hackernews
from agent_reach.channels.hackernews import HackernewsChannel, _html_to_text
from agent_reach.runtime.dispatch import run_action
from agent_reach.runtime.result import BAD_INPUT, NOT_FOUND, UPSTREAM_BROKEN, ReachError

STORY = {
    "objectID": "18717168", "title": "Bye Bye Mongo, Hello Postgres",
    "url": "https://www.theguardian.com/info/2018/nov/30/bye-bye-mongo-hello-postgres",
    "author": "philliphaydon", "points": 1562, "num_comments": 417,
    "created_at": "2018-12-19T17:08:53Z", "story_id": 18717168,
    "_tags": ["story", "author_philliphaydon", "story_18717168"],
}
ASK = {
    "objectID": "4", "title": "Ask HN: How do you back up Postgres?", "url": None,
    "story_text": "We use <i>pg_dump</i>.<p>Is that &quot;enough&quot;?", "author": "a",
    "points": 12, "num_comments": 3, "created_at": "2026-12-01T10:00:00Z",
    "_tags": ["story", "ask_hn"],
}
COMMENT = {
    "objectID": "77", "comment_text": "Use <code>pg_basebackup</code>.", "author": "b",
    "story_title": "Ask HN: How do you back up Postgres?", "story_id": 4,
    "story_url": None, "created_at": "2026-12-01T11:00:00Z", "_tags": ["comment"],
}
ITEM = {
    "id": 18717168, "type": "story", "title": "Bye Bye Mongo, Hello Postgres",
    "url": STORY["url"], "author": "philliphaydon", "points": 1562, "text": None,
    "created_at": "2018-12-19T17:08:53.000Z", "parent_id": None, "story_id": 18717168,
    "children": [
        {"id": 1, "type": "comment", "author": "x", "created_at": "2018-12-19T17:10:00.000Z",
         "parent_id": 18717168,
         "text": "License: <a href=\"https:&#x2F;&#x2F;www.postgresql.org&#x2F;about&#x2F;\" "
                 "rel=\"nofollow\">https:&#x2F;&#x2F;www.postgresql.org&#x2F;about&#x2F;</a>"
                 "<p>Mongo&#x27;s is not.",
         "children": [{"id": 2, "type": "comment", "author": "y", "parent_id": 1,
                       "created_at": "2018-12-19T17:11:00.000Z", "text": "Agreed.",
                       "children": []}]},
        {"id": 3, "type": "comment", "author": None, "text": None, "parent_id": 18717168,
         "children": [{"id": 4, "type": "comment", "author": "z", "parent_id": 3,
                       "created_at": "2018-12-19T17:12:00.000Z", "text": "Reply to a deleted one",
                       "children": []}]},
    ],
}


def _api(hits=(), item=None):
    seen = []

    def fake(url, timeout):
        seen.append(url)
        if "/items/" in url:
            if item is None:
                raise ReachError(NOT_FOUND, "Hacker News item not found")
            return item
        return {"hits": list(hits), "nbHits": len(hits)}

    return fake, seen


def _params(url):
    parts = urlsplit(url)
    return parts.path, {k: v[0] for k, v in parse_qs(parts.query).items()}


def test_search_returns_stories_with_points_and_the_discussion_link():
    fake, seen = _api([STORY, ASK])
    with patch.object(hackernews, "_fetch", fake):
        items = HackernewsChannel()._search(query="postgres", type="story", sort="relevance",
                                            limit=10, timeout=5)
    path, params = _params(seen[0])
    assert path == "/api/v1/search"
    assert params == {"query": "postgres", "tags": "story", "hitsPerPage": "10"}
    assert items[0]["title"] == "Bye Bye Mongo, Hello Postgres"
    assert items[0]["url"] == STORY["url"]
    assert items[0]["text"] == "1562 points, 417 comments"
    assert items[0]["raw"]["hn_url"] == "https://news.ycombinator.com/item?id=18717168"
    assert items[0]["raw"]["tags"] == ["story"]
    # An Ask HN post has no URL: it links to its discussion and keeps its text.
    assert items[1]["url"] == "https://news.ycombinator.com/item?id=4"
    assert items[1]["text"] == '12 points, 3 comments\n\nWe use pg_dump.\n\nIs that "enough"?'


@pytest.mark.parametrize("kind, sort, endpoint, tag", [
    ("comment", "date", "/api/v1/search_by_date", "comment"),
    ("show", "relevance", "/api/v1/search", "show_hn"),
    ("ASK", "Date", "/api/v1/search_by_date", "ask_hn"),
])
def test_search_maps_type_and_sort_to_the_api(kind, sort, endpoint, tag):
    fake, seen = _api([COMMENT])
    with patch.object(hackernews, "_fetch", fake):
        items = HackernewsChannel()._search(query="q", type=kind, sort=sort, limit=3, timeout=5)
    path, params = _params(seen[0])
    assert (path, params["tags"]) == (endpoint, tag)
    assert items[0]["title"] == "Comment on: Ask HN: How do you back up Postgres?"
    assert items[0]["text"] == "Use pg_basebackup."
    assert items[0]["raw"]["type"] == "comment"


def test_search_rejects_bad_type_sort_and_empty_results():
    channel = HackernewsChannel()
    with pytest.raises(ReachError) as bad_type:
        channel._search(query="q", type="poll", sort="relevance", limit=3, timeout=5)
    assert bad_type.value.code == BAD_INPUT and "story, comment, show, ask" in bad_type.value.message
    with pytest.raises(ReachError) as bad_sort:
        channel._search(query="q", type="story", sort="points", limit=3, timeout=5)
    assert bad_sort.value.code == BAD_INPUT
    fake, _ = _api([])
    with patch.object(hackernews, "_fetch", fake), pytest.raises(ReachError) as empty:
        channel._search(query="zzzz", type="story", sort="relevance", limit=3, timeout=5)
    assert empty.value.code == NOT_FOUND


def test_top_reads_the_front_page():
    fake, seen = _api([STORY])
    with patch.object(hackernews, "_fetch", fake):
        items = HackernewsChannel()._top(limit=5, timeout=5)
    assert _params(seen[0])[1] == {"tags": "front_page", "hitsPerPage": "5"}
    assert items[0]["raw"]["id"] == "18717168"
    fake, _ = _api([])
    with patch.object(hackernews, "_fetch", fake), pytest.raises(ReachError) as empty:
        HackernewsChannel()._top(limit=5, timeout=5)
    assert empty.value.code == UPSTREAM_BROKEN


def test_read_flattens_the_comment_tree_depth_first_and_skips_deleted_comments():
    fake, seen = _api(item=ITEM)
    with patch.object(hackernews, "_fetch", fake):
        items = HackernewsChannel()._read(target="https://news.ycombinator.com/item?id=18717168",
                                          timeout=5)
    assert seen == ["https://hn.algolia.com/api/v1/items/18717168"]
    assert items[0]["title"] == "Bye Bye Mongo, Hello Postgres"
    assert items[0]["raw"]["comments_total"] == 4
    assert [(i["raw"]["id"], i["raw"]["depth"]) for i in items[1:]] == [("1", 1), ("2", 2), ("4", 2)]
    assert items[1]["text"] == "License: https://www.postgresql.org/about/\n\nMongo's is not."
    assert items[1]["url"] == "https://news.ycombinator.com/item?id=1"
    assert items[1]["title"] == "Comment by x"


def test_read_caps_the_number_of_comments(monkeypatch):
    monkeypatch.setattr(hackernews, "_MAX_COMMENTS", 2)
    fake, _ = _api(item=ITEM)
    with patch.object(hackernews, "_fetch", fake):
        items = HackernewsChannel()._read(target="18717168", timeout=5)
    assert len(items) == 3
    assert items[0]["raw"]["comments_shown"] == 2


@pytest.mark.parametrize("target", [
    "https://example.com/item?id=1", "https://news.ycombinator.com/user?id=pg",
    "https://news.ycombinator.com/item?id=abc", "not a url",
])
def test_read_rejects_other_targets(target):
    with pytest.raises(ReachError) as exc:
        HackernewsChannel()._read(target=target, timeout=5)
    assert exc.value.code == BAD_INPUT


def test_can_handle_only_item_links():
    channel = HackernewsChannel()
    assert channel.can_handle("https://news.ycombinator.com/item?id=18717168")
    assert not channel.can_handle("https://news.ycombinator.com/news")
    assert not channel.can_handle("https://news.ycombinator.com/item")
    assert not channel.can_handle("https://example.com/item?id=1")


def test_html_to_text():
    assert _html_to_text(None) == ""
    assert _html_to_text("a<p>b<br>c &amp; <i>d</i>") == "a\n\nb\n\nc & d"


def test_dispatcher_envelope_defaults_and_validation():
    fake, seen = _api([STORY])
    with patch.object(hackernews, "_fetch", fake):
        out = run_action(HackernewsChannel(), "search", {"query": "postgres"})
    assert out["ok"] is True and out["backend"] == "hn-algolia"
    assert _params(seen[0])[1]["tags"] == "story"
    with patch.object(hackernews, "_fetch", fake):
        bad = run_action(HackernewsChannel(), "top", {"limit": 0})
    assert bad["ok"] is False and bad["error"]["code"] == BAD_INPUT
