# -*- coding: utf-8 -*-
"""Dedicated tests for the ``infoq`` channel (feed.infoq.com RSS, article HTML).

The fixtures copy the shapes of 2026-12-21; ``_fetch`` is stubbed. The live smoke
test is ``agent-reach check infoq --text``.
"""

from unittest.mock import patch

import pytest

from agent_reach.channels import infoq
from agent_reach.channels.infoq import InfoqChannel
from agent_reach.runtime.dispatch import run_action
from agent_reach.runtime.result import BAD_INPUT, NOT_FOUND, UPSTREAM_BROKEN, ReachError

FEED = """<?xml version="1.0" encoding="UTF-8"?>
<rss xmlns:dc="http://purl.org/dc/elements/1.1/" version="2.0">
  <channel>
    <title>InfoQ</title>
    <item>
      <title>groundcover Launches Investigations for On-Call Engineers and AI Agents</title>
      <link>https://www.infoq.com/news/2026/12/groundcover-investigations/?utm_campaign=infoq_content&amp;utm_source=infoq&amp;utm_medium=feed&amp;utm_term=global</link>
      <description>&lt;img src="https://res.infoq.com/x.jpeg"/&gt;&lt;p&gt;groundcover Investigations
gives on-call engineers a shared record of production incidents.&lt;/p&gt; &lt;i&gt;By Mark Silvester&lt;/i&gt;</description>
      <category>Observability</category>
      <category>Incident Response</category>
      <pubDate>Mon, 21 Dec 2026 22:12:00 GMT</pubDate>
      <guid>https://www.infoq.com/news/2026/12/groundcover-investigations/?utm_campaign=infoq_content</guid>
      <dc:creator>Mark Silvester</dc:creator>
      <dc:date>2026-12-21T22:12:00Z</dc:date>
      <dc:identifier>/news/2026/12/groundcover-investigations/en</dc:identifier>
    </item>
    <item>
      <title>Java News Roundup: Oracle CSPUs, jitNN</title>
      <link>https://www.infoq.com/news/2026/12/java-news-roundup-dec14-2026/?utm_source=infoq&amp;page=2</link>
      <description>&lt;p&gt;This week's Java roundup.&lt;/p&gt; &lt;i&gt;By Michael Redlich&lt;/i&gt;</description>
      <category>Java</category>
      <category>news</category>
      <pubDate>Mon, 21 Dec 2026 18:20:00 GMT</pubDate>
      <dc:creator>Michael Redlich</dc:creator>
    </item>
    <item>
      <title>An item without a link is skipped</title>
    </item>
  </channel>
</rss>
"""

ARTICLE = """<html><head>
<meta property="og:title" content="groundcover Launches Investigations - InfoQ">
<script type="application/ld+json">{"@context": "http://schema.org", "@type": "NewsArticle",
"headline": "groundcover Launches Investigations for On-Call Engineers and AI Agents",
"datePublished": "2026-12-21T22:12:00+0000", "dateModified": "2026-12-21T22:20:00+0000",
"author": [{"@type": "Person", "name": "Mark Silvester"}],
"publisher": {"@type": "Organization", "name": "InfoQ"}}</script>
</head><body>
<p>Navigation boilerplate that is long enough to pass the length filter on its own, but it sits
outside the article block and must not be read as part of the article text at all.</p>
<div class="page">
<div class="article__data">
<p>groundcover announced Investigations on 19 November, a shared workspace for on-call engineers
and AI agents that records the evidence of a production incident next to every hypothesis.</p>
<p>Teams can configure a monitor to start an investigation when it fires, or open one manually
from the groundcover dashboard when something looks wrong. It&#39;s the &quot;shared record&quot; part that
matters here: the page encodes quotes and apostrophes as entities.</p>
<ul><li>Findings are checked by a moderator.</li><li>Engineers steer the investigation from Slack.</li></ul>
</div>
</div>
<p>QCon boilerplate: come to QCon London 2027 and meet the teams behind the software you rely on;
the conference brings together practitioners from every continent.</p>
</body></html>
"""

#: No JSON-LD and no article block: what a different article template looks like.
PLAIN_PAGE = """<html><head><title>Storybook Releases Version 11 - InfoQ</title>
<meta property="og:title" content="Storybook Releases Version 11 with Agent Skills - InfoQ">
</head><body>
<p>Storybook 11 ships agent skills that let a coding agent scaffold a story from a component&#39;s
props, together with CSF 4 factories for the frameworks that support it.</p>
<p>The release also refreshes the interaction testing flow and the visual testing add-on, so
a team can keep a screenshot history of every component state without leaving the browser.</p>
</body></html>
"""


def _fetcher(*pages):
    """A stand-in for ``_fetch`` that answers each URL in turn and records what was asked."""
    seen = []
    answers = list(pages)

    def fake(url, timeout):
        seen.append(url)
        return answers.pop(0)

    return fake, seen


def test_latest_reads_the_feed_and_strips_tracking_parameters():
    fake, seen = _fetcher(FEED)
    with patch.object(infoq, "_fetch", fake):
        items = InfoqChannel()._latest(topic=None, limit=10, timeout=5)
    assert seen == ["https://feed.infoq.com/"]
    assert [item["title"] for item in items] == [
        "groundcover Launches Investigations for On-Call Engineers and AI Agents",
        "Java News Roundup: Oracle CSPUs, jitNN",
    ]
    first, second = items
    assert first["url"] == "https://www.infoq.com/news/2026/12/groundcover-investigations/"
    assert first["author"] == "Mark Silvester"
    assert first["published_at"] == "2026-12-21T22:12:00Z"
    # The leading image and the repeated byline are gone; the paragraph stays.
    assert first["text"] == ("groundcover Investigations gives on-call engineers a shared "
                             "record of production incidents.")
    assert first["raw"] == {"source": "infoq-rss", "topics": ["Observability", "Incident Response"],
                            "id": "/news/2026/12/groundcover-investigations/en"}
    # Only utm_* parameters are tracking; anything else is part of the link.
    assert second["url"] == "https://www.infoq.com/news/2026/12/java-news-roundup-dec14-2026/?page=2"
    assert second["raw"]["topics"] == ["Java", "news"]
    assert second["raw"]["id"] is None
    assert second["text"] == "This week's Java roundup."


def test_latest_filters_by_a_topic_substring_and_honours_the_limit():
    fake, seen = _fetcher(FEED, FEED, FEED)
    channel = InfoqChannel()
    with patch.object(infoq, "_fetch", fake):
        assert [item["raw"]["topics"] for item in channel._latest(topic="java", limit=10, timeout=5)] == [["Java", "news"]]
        assert len(channel._latest(topic=" RESPONSE", limit=10, timeout=5)) == 1
        assert len(channel._latest(topic=None, limit=1, timeout=5)) == 1
    assert len(seen) == 3


def test_a_topic_nobody_used_is_not_found_and_an_empty_feed_is_upstream_broken():
    fake, _seen = _fetcher(FEED, "<rss><channel></channel></rss>", "not xml")
    channel = InfoqChannel()
    with patch.object(infoq, "_fetch", fake):
        with pytest.raises(ReachError) as missed:
            channel._latest(topic="Architecture", limit=10, timeout=5)
        assert missed.value.code == NOT_FOUND
        assert "free-form" in missed.value.hint
        with pytest.raises(ReachError) as empty:
            channel._latest(topic=None, limit=10, timeout=5)
        assert empty.value.code == UPSTREAM_BROKEN
        with pytest.raises(ReachError) as broken:
            channel._latest(topic=None, limit=10, timeout=5)
        assert broken.value.code == UPSTREAM_BROKEN
        assert "not valid XML" in broken.value.message


def test_read_takes_the_article_block_and_the_json_ld():
    fake, seen = _fetcher(ARTICLE)
    target = "https://www.infoq.com/news/2026/12/groundcover-investigations/?utm_source=feed"
    with patch.object(infoq, "_fetch", fake):
        items = InfoqChannel()._read_article(target=target, timeout=5)
    assert seen == ["https://www.infoq.com/news/2026/12/groundcover-investigations/"]
    assert len(items) == 1
    item = items[0]
    assert item["title"] == "groundcover Launches Investigations for On-Call Engineers and AI Agents"
    assert item["url"] == "https://www.infoq.com/news/2026/12/groundcover-investigations/"
    assert item["author"] == "Mark Silvester"
    assert item["published_at"] == "2026-12-21T22:12:00Z"
    assert item["raw"] == {"source": "direct-html"}
    # Only the article's own paragraphs: not the navigation, not the QCon boilerplate.
    assert item["text"] == (
        "groundcover announced Investigations on 19 November, a shared workspace for on-call "
        "engineers and AI agents that records the evidence of a production incident next to "
        "every hypothesis.\n\n"
        "Teams can configure a monitor to start an investigation when it fires, or open one "
        "manually from the groundcover dashboard when something looks wrong. It's the \"shared "
        "record\" part that matters here: the page encodes quotes and apostrophes as entities."
    )


def test_read_falls_back_to_the_page_title_and_the_whole_page_paragraphs():
    fake, _seen = _fetcher(PLAIN_PAGE)
    with patch.object(infoq, "_fetch", fake):
        item = InfoqChannel()._read_article(target="https://www.infoq.com/news/2026/12/storybook-11/",
                                            timeout=5)[0]
    assert item["title"] == "Storybook Releases Version 11 with Agent Skills"
    assert item["author"] is None
    assert item["published_at"] is None
    assert item["text"].startswith("Storybook 11 ships agent skills that let a coding agent scaffold a story from a component's")
    assert item["text"].endswith("without leaving the browser.")


def test_a_page_without_article_text_is_upstream_broken_so_the_web_route_is_tried_next():
    fake, _seen = _fetcher("<html><body><div class='article__data'><p>Too short.</p></div></body></html>")
    with patch.object(infoq, "_fetch", fake):
        with pytest.raises(ReachError) as shell:
            InfoqChannel()._read_article(target="https://www.infoq.com/presentations/2026/12/x/",
                                         timeout=5)
    assert shell.value.code == UPSTREAM_BROKEN
    assert "Could not extract article body" in shell.value.message


@pytest.mark.parametrize("target", [
    "https://example.com/news/2026/12/x/",
    "https://www.infoq.com.cn/news/2026/12/x/",
    "https://www.infoq.com/cn/news/2026/12/x/",
    "https://www.infoq.com/social/posts/123",
    "https://www.infoq.com/url/https://example.com/",
    "https://www.infoq.com/vendorcontent/report.html",
    "https://www.infoq.com/scripts/app.js",
    "not a url at all",
    "http://localhost:8000/news/2026/12/x/",
])
def test_read_rejects_other_sites_and_the_paths_robots_txt_disallows(target):
    fake, seen = _fetcher(ARTICLE)
    with patch.object(infoq, "_fetch", fake):
        with pytest.raises(ReachError) as refused:
            InfoqChannel()._read_article(target=target, timeout=5)
    assert refused.value.code == BAD_INPUT
    assert seen == []


class _Clock:
    def __init__(self):
        self.now = 1000.0
        self.slept = []

    def monotonic(self):
        return self.now

    def sleep(self, seconds):
        self.slept.append(seconds)
        self.now += seconds


def test_read_keeps_three_seconds_between_article_reads_in_one_process(monkeypatch):
    clock = _Clock()
    monkeypatch.setattr(infoq, "time", clock)
    monkeypatch.setattr(infoq, "_last_article_read", 0.0)
    fake, seen = _fetcher(ARTICLE, ARTICLE, ARTICLE, ARTICLE)
    with patch.object(infoq, "_fetch", fake):
        for _ in range(3):
            InfoqChannel()._read_article(target="https://www.infoq.com/news/2026/12/a/", timeout=5)
    # The first read is free, the next one waits out the crawl delay, and no time
    # passed between the second and the third, so it waits the whole delay again.
    assert clock.slept == [3.0, 3.0]
    clock.now += 10
    with patch.object(infoq, "_fetch", fake):
        InfoqChannel()._read_article(target="https://www.infoq.com/news/2026/12/a/", timeout=5)
    assert clock.slept == [3.0, 3.0]
    assert len(seen) == 4


@pytest.mark.parametrize(("url", "expected"), [
    ("https://www.infoq.com/news/2026/12/x/", True),
    ("https://infoq.com/articles/2026/12/x/", True),
    ("https://www.infoq.com.cn/news/2026/12/x/", False),
    ("https://www.infoq.cn/news/2026/12/x/", False),
    ("https://example.com/www.infoq.com/news/", False),
    ("https://infoq.com@example.com/news/", False),
])
def test_can_handle_only_infoq_com_links(url, expected):
    assert InfoqChannel().can_handle(url) is expected


def test_dispatcher_envelope_defaults_and_validation():
    channel = InfoqChannel()
    fake, _seen = _fetcher(FEED)
    with patch.object(infoq, "_fetch", fake):
        out = run_action(channel, "latest", {}, timeout=5)
    assert out["ok"] is True and out["backend"] == "infoq-rss" and len(out["items"]) == 2
    assert run_action(channel, "latest", {"limit": 0}, timeout=5)["error"]["code"] == BAD_INPUT
    assert run_action(channel, "latest", {"topic": 5}, timeout=5)["error"]["code"] == BAD_INPUT
    assert run_action(channel, "search", {"query": "java"}, timeout=5)["error"]["code"] == BAD_INPUT
    read = next(action for action in channel.actions if action.name == "read")
    assert read.public_web == ("infoq.com",)
    for action in channel.actions:
        assert action.live_test, action.name


@pytest.mark.parametrize("target", [
    "https://www.infoq.com/%63n/news/2026/12/x/",      # percent-encoded /cn/
    "https://www.infoq.com/./cn/news/2026/12/x/",      # dot segment
    "https://www.infoq.com//cn/news/2026/12/x/",       # doubled slash
    "https://www.infoq.com/news/../cn/news/x/",        # parent segment
    "https://www.infoq.com/CN/news/2026/12/x/",        # case variant of a disallowed prefix
    "https://www.infoq.com/news%2F..%2Fcn/x/",         # encoded slashes
])
def test_read_refuses_encoded_forms_of_the_disallowed_paths(target):
    fake, seen = _fetcher(ARTICLE)
    with patch.object(infoq, "_fetch", fake):
        with pytest.raises(ReachError) as refused:
            InfoqChannel()._read_article(target=target, timeout=5)
    assert refused.value.code == BAD_INPUT
    assert seen == []


class _Response:
    def __init__(self, status=200, location=None, text="<html>page</html>", chunks=None):
        self.status_code = status
        self.headers = {"content-type": "text/html; charset=utf-8"}
        if location is not None:
            self.headers["location"] = location
        self.is_redirect = location is not None and status in (301, 302, 303, 307, 308)
        self.chunks = chunks if chunks is not None else [text.encode()]
        self.read = 0
        self.encoding = "utf-8"
        self.closed = False

    def iter_content(self, size):
        for chunk in self.chunks:
            self.read += 1
            yield chunk

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.closed = True
        return False


def _requests(*responses):
    asked = []

    def get(url, **kwargs):
        assert kwargs.get("allow_redirects") is False and kwargs.get("stream") is True
        asked.append(url)
        return responses[len(asked) - 1]

    return get, asked


def test_fetch_stops_reading_a_body_past_the_size_limit(monkeypatch):
    monkeypatch.setattr(infoq, "_MAX_BYTES", 100)
    huge = _Response(chunks=iter([b"x" * 60] * 1000))
    get, _ = _requests(huge)
    with patch.object(infoq.requests, "get", get):
        with pytest.raises(ReachError) as refused:
            infoq._fetch("https://www.infoq.com/news/2026/12/x/", 5)
    assert refused.value.code == UPSTREAM_BROKEN
    assert huge.read == 2 and huge.closed, "reading stops at the limit and the stream closes"


def test_fetch_refuses_an_https_to_http_redirect():
    get, asked = _requests(_Response(301, "http://www.infoq.com/news/2026/12/x/"))
    with patch.object(infoq.requests, "get", get):
        with pytest.raises(ReachError) as refused:
            infoq._fetch("https://www.infoq.com/news/2026/12/x/", 5)
    assert refused.value.code == BAD_INPUT and "http" in refused.value.message
    assert len(asked) == 1


def test_fetch_follows_redirects_that_stay_on_allowed_infoq_pages():
    get, asked = _requests(_Response(301, "/news/2026/12/y/"), _Response(text="done"))
    with patch.object(infoq.requests, "get", get):
        assert infoq._fetch("https://www.infoq.com/news/2026/12/x/", 5) == "done"
    assert asked == ["https://www.infoq.com/news/2026/12/x/", "https://www.infoq.com/news/2026/12/y/"]


@pytest.mark.parametrize("location", [
    "http://169.254.169.254/latest/meta-data/",
    "http://localhost:8000/",
    "https://example.com/",
    "https://www.infoq.com/cn/news/x/",
    "https://www.infoq.com/%63n/news/x/",
])
def test_fetch_refuses_redirects_off_infoq_or_onto_disallowed_paths(location):
    get, asked = _requests(_Response(302, location), _Response(text="secret"))
    with patch.object(infoq.requests, "get", get):
        with pytest.raises(ReachError) as refused:
            infoq._fetch("https://www.infoq.com/news/2026/12/x/", 5)
    assert refused.value.code == BAD_INPUT
    assert len(asked) == 1, "the redirect target is never requested"


def test_fetch_stops_after_a_few_redirects():
    loop = [_Response(302, "/news/2026/12/x/") for _ in range(5)]
    get, asked = _requests(*loop)
    with patch.object(infoq.requests, "get", get):
        with pytest.raises(ReachError) as refused:
            infoq._fetch("https://www.infoq.com/news/2026/12/x/", 5)
    assert refused.value.code == UPSTREAM_BROKEN
    assert len(asked) == infoq._MAX_REDIRECTS + 1
