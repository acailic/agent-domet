# Phase 2 of the channel plan: infoq, github code and poslodavac — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** The three items of phase 2 of `docs/plans/2026-12-17-persona-search-channels.md`: a global `infoq` channel, a `code` action on the `github` channel, and a Serbian `poslodavac` channel for employer reviews and interview experiences.

**Architecture:** Each channel is one module under `agent_reach/channels/` on the existing `Channel` contract, registered in `ALL_CHANNELS`, with a dedicated offline test module. `infoq` reuses the fetch and RSS helpers of `news.py`; `poslodavac` reuses the HTML fetch of `news.py` and the JSON fetch of `joberty.py`; `github code` stays inside `github.py` on its gh-then-REST pattern. The registry order tests, the report tables of `runtime/onboarding.py`, the capability references and both editions of the documentation follow every registration.

**Tech Stack:** Python 3.10+, pytest, ruff, mypy. No new dependencies.

**Source checks (live, 2026-12-21):** HelloWorld.rs serves review and interview cards as server-rendered HTML, ten per page, and its robots.txt allows the company pages. Joberty has a public JSON route for reviews, but without a login it answers only the two newest reviews of a type and repeats them for every later page; all six types are public. ogledalofirme.com is left out (five reviews per page, no pagination, no robots.txt). InfoQ serves RSS 2.0 with free-form category tags and server-rendered articles; www.infoq.com asks for `Crawl-delay: 3`. GitHub code search has no anonymous access and a bucket of its own, 10 requests per minute.

## Global Constraints

- Work on `feat/phase2-local-channels`, created from `main` (`b80c005`: 1066 tests passing, ruff and mypy clean). Nothing is merged into `main` and nothing is pushed without the user's word.
- Every edit is in this document as a marker (see "Markers used in this plan"). Apply the markers exactly, in order; nothing else changes.
- Public routes only. No login, no key, no paid wall is bypassed: Joberty's older review pages need a login and are not asked for; HelloWorld's disallowed submission and auth paths are never requested; `infoq read` refuses the prefixes its robots.txt disallows.
- Code, comments and commit subjects are English. The Serbian and the English edition of the report, the skill and the documentation stay parallel: the same content goes out of both.
- Gates, green before every commit: `pytest tests -q -p no:cacheprovider`, `ruff check .` (line length 100, rules E, F, I), `mypy agent_reach`.
- `tests/test_auth_guidance_policy.py` scans every `.md` under `README*.md`, `docs/` and `agent_reach/skill/`, including this plan. In documentation: never tell a reader to install the package by its PyPI name (install commands carry the GitHub URL), never put a value after `agent-reach configure <key>`, and never describe an automatic or scan-a-code login on a line that mentions Xiaohongshu.
- Commits follow Conventional Commits in English, one per task.

## Markers used in this plan

An executor reading the file sees HTML comments that carry no instructions for them:

- `<!-- file: path -->` before a block: the block is the complete new content of the file.
- `<!-- replace: path -->` before two blocks: the first block occurs exactly once and becomes the second.

Each task applies the markers of its test files first, sees only the new tests fail, then applies the rest and sees the gates green.

---

### Task 1: The infoq channel

**Files:** `tests/test_infoq_channel.py`  `agent_reach/channels/infoq.py`  `tests/test_registry_order.py`  `agent_reach/channels/__init__.py`  `agent_reach/runtime/onboarding.py`  `agent_reach/skill/references/capabilities.md`  `agent_reach/skill/references/capabilities_en.md`  `agent_reach/skill/SKILL.md`  `agent_reach/skill/SKILL_en.md`  `README.md`  `docs/README_en.md`  `llms.txt`  `CHANGELOG.md`  `docs/tutorials.md`  `docs/tutorials_en.md`

`infoq` reads the public RSS feed of InfoQ, about fifteen items at a time: `latest`, with an
optional `--topic` matched as a substring of the free-form category tags, and `read` for one
article. The article text is taken from `div.article__data` with the JSON-LD headline, author
and date, and entities are decoded. Feed links lose their `utm_*` parameters. www.infoq.com asks
for `Crawl-delay: 3` and disallows a few prefixes: `read` makes one request per call, refuses
those prefixes and keeps three seconds between article reads in one process. A short extraction
is `UPSTREAM_BROKEN`, so the dispatcher retries through the public-web route. The registry puts
the channel after `hackernews`; the order tests, the report tables and both editions of the
documentation follow. A new channel also adds one case to every test that is parametrized over the registry.

**Commit:** `feat: add the infoq channel`

- [ ] **Step 1: apply the tests of this task**

<!-- replace: tests/test_registry_order.py -->
```python
SERBIAN_DEFAULT = ["news", "factcheck", "infostud", "startit", "joberty", "helloworld",
                   "startutfunds", "nekretnine", "struja", "kurs", "vreme", "opendata"]
SERBIAN_EXPERIMENTAL = ["kupujemprodajem", "polovniautomobili", "tiktokcharts"]
GLOBAL = ["github", "youtube", "web", "hackernews", "packagehealth", "reddit", "linkedin",
          "twitter", "facebook", "instagram"]


def test_serbian_channels_come_first_then_the_global_ones():
    names = [channel.name for channel in ALL_CHANNELS]
    assert names[:15] == SERBIAN_DEFAULT + SERBIAN_EXPERIMENTAL
    assert names[15:25] == GLOBAL


REMOVED = ("bilibili", "boss", "v2ex", "xiaohongshu", "xiaoyuzhou", "xueqiu")
```

```python
SERBIAN_DEFAULT = ["news", "factcheck", "infostud", "startit", "joberty", "helloworld",
                   "startutfunds", "nekretnine", "struja", "kurs", "vreme", "opendata"]
SERBIAN_EXPERIMENTAL = ["kupujemprodajem", "polovniautomobili", "tiktokcharts"]
GLOBAL = ["github", "youtube", "web", "hackernews", "infoq", "packagehealth", "reddit", "linkedin",
          "twitter", "facebook", "instagram"]


def test_serbian_channels_come_first_then_the_global_ones():
    names = [channel.name for channel in ALL_CHANNELS]
    assert names[:15] == SERBIAN_DEFAULT + SERBIAN_EXPERIMENTAL
    assert names[15:26] == GLOBAL


REMOVED = ("bilibili", "boss", "v2ex", "xiaohongshu", "xiaoyuzhou", "xueqiu")
```

<!-- replace: tests/test_registry_order.py -->
```python
    names = {channel.name for channel in ALL_CHANNELS}
    assert not names & set(REMOVED)
    assert all(get_channel(name) is None for name in REMOVED)
    assert len(names) == 25
```

```python
    names = {channel.name for channel in ALL_CHANNELS}
    assert not names & set(REMOVED)
    assert all(get_channel(name) is None for name in REMOVED)
    assert len(names) == 26
```

<!-- file: tests/test_infoq_channel.py -->
```python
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
```

- [ ] **Step 2: run the suite and see the new tests fail for the right reason**

```bash
.venv/bin/python -m pytest tests -q -p no:cacheprovider
.venv/bin/ruff check .
```

Expected: `1 error in 1.07s` — only the new test module fails, at import:
- `tests/test_infoq_channel.py`

ruff is also red in this intermediate state, and that is expected: one I001 on the new test module, which imports a module that does not exist yet. It clears in the next step.


- [ ] **Step 3: apply the rest of the task**

<!-- replace: agent_reach/channels/__init__.py -->
```python
from .github import GitHubChannel
from .hackernews import HackernewsChannel
from .helloworld import HelloWorldChannel
from .infostud import InfostudChannel
from .instagram import InstagramChannel
from .joberty import JobertyChannel
```

```python
from .github import GitHubChannel
from .hackernews import HackernewsChannel
from .helloworld import HelloWorldChannel
from .infoq import InfoqChannel
from .infostud import InfostudChannel
from .instagram import InstagramChannel
from .joberty import JobertyChannel
```

<!-- replace: agent_reach/channels/__init__.py -->
```python
    YouTubeChannel(),
    WebChannel(),
    HackernewsChannel(),
    PackagehealthChannel(),
    RedditChannel(),
    LinkedInChannel(),
```

```python
    YouTubeChannel(),
    WebChannel(),
    HackernewsChannel(),
    InfoqChannel(),
    PackagehealthChannel(),
    RedditChannel(),
    LinkedInChannel(),
```

<!-- replace: agent_reach/runtime/onboarding.py -->
```python
    'packagehealth': _pair(
        "The OSV.dev API is public JSON without a key.",
        "OSV.dev API je javni JSON bez ključa."),
}

_CAPABILITY_LIMITS: Dict[str, List[Pair]] = {
```

```python
    'packagehealth': _pair(
        "The OSV.dev API is public JSON without a key.",
        "OSV.dev API je javni JSON bez ključa."),
    'infoq': _pair(
        "The RSS feed and the article pages are public; robots.txt asks for a 3 second pause "
        "between requests.",
        "RSS feed i stranice članaka su javni; robots.txt traži pauzu od 3 sekunde između zahteva."),
}

_CAPABILITY_LIMITS: Dict[str, List[Pair]] = {
```

<!-- replace: agent_reach/runtime/onboarding.py -->
```python
    'packagehealth': [_pair("An empty result means OSV knows no advisory, or the package name "
                            "or ecosystem is wrong; it is not proof that a package is safe.",
                            "Prazan rezultat znači da OSV ne zna ni za jedno upozorenje ili da je "
                            "naziv paketa ili ekosistem pogrešan; to nije dokaz da je paket "
                            "bezbedan.")],
}

# Public web options and authenticated Reach actions; detailed limits stay in capability_summary.
```

```python
    'packagehealth': [_pair("An empty result means OSV knows no advisory, or the package name "
                            "or ecosystem is wrong; it is not proof that a package is safe.",
                            "Prazan rezultat znači da OSV ne zna ni za jedno upozorenje ili da je "
                          "naziv paketa ili ekosistem pogrešan; to nije dokaz da je paket "
                          "bezbedan.")],
    'infoq': [_pair("There is no search: `latest` covers the 15 or so items of the feed, and "
                    "`--topic` filters their free-form tags by substring.",
                    "Nema pretrage: `latest` pokriva oko 15 stavki iz feeda, a `--topic` "
                    "filtrira njihove slobodne oznake po delu reči.")],
}

# Public web options and authenticated Reach actions; detailed limits stay in capability_summary.
```

<!-- replace: agent_reach/runtime/onboarding.py -->
```python
    'web': (_pair("✅ search, read pages", "✅ pretraga, čitanje stranica"), _NONE),
    'hackernews': (_EVERYTHING, _NONE),
    'packagehealth': (_EVERYTHING, _NONE),
    'reddit': (_pair("✅ search posts, read bodies, see comments",
                     "✅ pretražite objave, čitajte tekst, vidite komentare"), _NONE),
    'linkedin': (_pair("✅ find jobs, read public details", "✅ nađite poslove, čitajte javne detalje"),
```

```python
    'web': (_pair("✅ search, read pages", "✅ pretraga, čitanje stranica"), _NONE),
    'hackernews': (_EVERYTHING, _NONE),
    'packagehealth': (_EVERYTHING, _NONE),
    'infoq': (_EVERYTHING, _NONE),
    'reddit': (_pair("✅ search posts, read bodies, see comments",
                     "✅ pretražite objave, čitajte tekst, vidite komentare"), _NONE),
    'linkedin': (_pair("✅ find jobs, read public details", "✅ nađite poslove, čitajte javne detalje"),
```

<!-- replace: agent_reach/runtime/onboarding.py -->
```python
    'web': _pair("Web", "Web"),
    'hackernews': _pair("Hacker News", "Hacker News"),
    'packagehealth': _pair("Package vulnerabilities (OSV)", "Ranjivosti paketa (OSV)"),
    'reddit': _pair("Reddit", "Reddit"),
    'linkedin': _pair("LinkedIn", "LinkedIn"),
    'twitter': _pair("X / Twitter", "X / Twitter"),
```

```python
    'web': _pair("Web", "Web"),
    'hackernews': _pair("Hacker News", "Hacker News"),
    'packagehealth': _pair("Package vulnerabilities (OSV)", "Ranjivosti paketa (OSV)"),
    'infoq': _pair("InfoQ", "InfoQ"),
    'reddit': _pair("Reddit", "Reddit"),
    'linkedin': _pair("LinkedIn", "LinkedIn"),
    'twitter': _pair("X / Twitter", "X / Twitter"),
```

<!-- replace: agent_reach/skill/references/capabilities.md -->
```
| youtube | Pretraga, naslov, opis; nativni alat možda može da dobije deo komentara i tekst titlova | `search`/`read`/`subtitle`/`transcribe`; nema jedinstvene akcije `comments`; lista numera nije tekst titlova, a bez titlova transkripcija zavisi od odgovarajućeg alata |
| web | Agent ima sopstvenu pretragu i čitanje | Reach `search`/`read` je anonimna rezerva; izvodi, ljuske stranica i stranice za verifikaciju nisu ceo tekst |
| hackernews | Algolia HN Search API je javni JSON bez ključa | `search` (priče, komentari, Show HN, Ask HN; po relevantnosti ili datumu), `top` (naslovna strana), `read` (priča sa stablom komentara, do 200 komentara) |
| packagehealth | OSV.dev API je javni JSON bez ključa | `vulns` (upozorenja za paket ili verziju, sa verzijama koje ih ispravljaju; PyPI, npm, Go, crates.io, Maven…), `read` (jedno upozorenje); prazan rezultat nije dokaz da je paket bezbedan |
| reddit | Pretraga, tekst objave, deo komentara; neki javni JSON sadrži ID-jeve roditelja | pretraga/čitanje/subreddit u pregledaču; prijava zavisi od izabranog puta; ne garantuje kompletno stablo komentara ni sve odgovore; nema komentarisanja |
| linkedin | Pretraga javnih oglasa, čitanje javnog opisa posla | `jobs`/`read` prvo probaju javni web; uz `opencli` se ide direktno na sajt; nema garancije da je svaki oglas čitljiv |
```

```
| youtube | Pretraga, naslov, opis; nativni alat možda može da dobije deo komentara i tekst titlova | `search`/`read`/`subtitle`/`transcribe`; nema jedinstvene akcije `comments`; lista numera nije tekst titlova, a bez titlova transkripcija zavisi od odgovarajućeg alata |
| web | Agent ima sopstvenu pretragu i čitanje | Reach `search`/`read` je anonimna rezerva; izvodi, ljuske stranica i stranice za verifikaciju nisu ceo tekst |
| hackernews | Algolia HN Search API je javni JSON bez ključa | `search` (priče, komentari, Show HN, Ask HN; po relevantnosti ili datumu), `top` (naslovna strana), `read` (priča sa stablom komentara, do 200 komentara) |
| infoq | RSS feed InfoQ-a je javan | `latest` sa opcionalnim `--topic` (slobodne oznake, traži se deo reči) i `read` za jedan članak; nema pretrage, feed ima oko 15 stavki |
| packagehealth | OSV.dev API je javni JSON bez ključa | `vulns` (upozorenja za paket ili verziju, sa verzijama koje ih ispravljaju; PyPI, npm, Go, crates.io, Maven…), `read` (jedno upozorenje); prazan rezultat nije dokaz da je paket bezbedan |
| reddit | Pretraga, tekst objave, deo komentara; neki javni JSON sadrži ID-jeve roditelja | pretraga/čitanje/subreddit u pregledaču; prijava zavisi od izabranog puta; ne garantuje kompletno stablo komentara ni sve odgovore; nema komentarisanja |
| linkedin | Pretraga javnih oglasa, čitanje javnog opisa posla | `jobs`/`read` prvo probaju javni web; uz `opencli` se ide direktno na sajt; nema garancije da je svaki oglas čitljiv |
```

<!-- replace: agent_reach/skill/references/capabilities_en.md -->
```
| youtube | Search, title, description; a native tool may get some comments and subtitle text | `search`/`read`/`subtitle`/`transcribe`; no unified `comments` action; a track list is not subtitle text, and without subtitles transcription depends on the tool |
| web | The agent has its own search and page reading | Reach `search`/`read` is the anonymous fallback; snippets, page shells and verification pages are not full text |
| hackernews | The Algolia HN Search API is public JSON without a key | `search` (stories, comments, Show HN, Ask HN; by relevance or date), `top` (the front page), `read` (a story with its comment tree, up to 200 comments) |
| packagehealth | The OSV.dev API is public JSON without a key | `vulns` (advisories for a package or a version, with the versions that fix them; PyPI, npm, Go, crates.io, Maven…), `read` (one advisory); an empty result is not proof that a package is safe |
| reddit | Search, post body, some comments; some public JSON carries parent IDs | browser `search`/`read`/`subreddit`; login depends on the chosen path; no complete comment tree or all replies guaranteed; no commenting |
| linkedin | Search public jobs, read a public job description | `jobs`/`read` try the public web first; `opencli` goes to the site directly; not every job is guaranteed readable |
```

```
| youtube | Search, title, description; a native tool may get some comments and subtitle text | `search`/`read`/`subtitle`/`transcribe`; no unified `comments` action; a track list is not subtitle text, and without subtitles transcription depends on the tool |
| web | The agent has its own search and page reading | Reach `search`/`read` is the anonymous fallback; snippets, page shells and verification pages are not full text |
| hackernews | The Algolia HN Search API is public JSON without a key | `search` (stories, comments, Show HN, Ask HN; by relevance or date), `top` (the front page), `read` (a story with its comment tree, up to 200 comments) |
| infoq | The InfoQ RSS feed is public | `latest` with an optional `--topic` (free-form tags, matched as a substring) and `read` for one article; no search, the feed carries about 15 items |
| packagehealth | The OSV.dev API is public JSON without a key | `vulns` (advisories for a package or a version, with the versions that fix them; PyPI, npm, Go, crates.io, Maven…), `read` (one advisory); an empty result is not proof that a package is safe |
| reddit | Search, post body, some comments; some public JSON carries parent IDs | browser `search`/`read`/`subreddit`; login depends on the chosen path; no complete comment tree or all replies guaranteed; no commenting |
| linkedin | Search public jobs, read a public job description | `jobs`/`read` try the public web first; `opencli` goes to the site directly; not every job is guaranteed readable |
```

<!-- replace: agent_reach/skill/SKILL.md -->
```
- `vreme`: `forecast` i `air` primaju mesto latinicom, ćirilicom ili kao `lat,lon` (prvo se traži u Srbiji); to su podaci modela Open-Meteo, a ne merenja RHMZ. `warnings` daje aktivna upozorenja RHMZ (podrazumevano žuta i viša) po regionima (Banat, Bačka, Beograd, Srem, Šumadija…), ne po gradovima; kad ih nema, vraća `NOT_FOUND`.
- `opendata`: data.gov.rs indeksira ćirilicu, pa se latinični upit traži i ćirilicom; upit bez dijakritika (`budzet`) nalazi malo, pa piši `budžet` ili `буџет`. `read` daje opis skupa i linkove resursa (CSV, XLSX, JSON); fajl otvori svojim alatom.
- `hackernews`: `search` traži priče (podrazumevano), komentare, Show HN ili Ask HN, po relevantnosti ili `--sort date`; `top` je trenutna naslovna strana; `read` daje priču pa komentare redom (dubina u `raw.depth`, najviše 200).
- `packagehealth vulns <paket> [--version X] [--ecosystem npm]`: upozorenja iz OSV-a sa verzijama koje ih ispravljaju (`raw.fixed`); podrazumevani ekosistem je PyPI. Prazan rezultat znači da OSV ne zna ni za jedno upozorenje ili da je naziv pogrešan, pa ga ne predstavljaj kao dokaz da je paket bezbedan.
- `infostud search`: sajt traži po celom tekstu oglasa i ređa po datumu; Reach prvo daje oglase sa upitom u naslovu, a `raw.match.title` 0 znači da se upit pojavljuje samo negde u tekstu oglasa.
- `kupujemprodajem` i `polovniautomobili` su eksperimentalni: sajtovi su iza Cloudflare-a, pa su `UPSTREAM_BROKEN` i `PLATFORM_BLOCKED` mogući.
```

```
- `vreme`: `forecast` i `air` primaju mesto latinicom, ćirilicom ili kao `lat,lon` (prvo se traži u Srbiji); to su podaci modela Open-Meteo, a ne merenja RHMZ. `warnings` daje aktivna upozorenja RHMZ (podrazumevano žuta i viša) po regionima (Banat, Bačka, Beograd, Srem, Šumadija…), ne po gradovima; kad ih nema, vraća `NOT_FOUND`.
- `opendata`: data.gov.rs indeksira ćirilicu, pa se latinični upit traži i ćirilicom; upit bez dijakritika (`budzet`) nalazi malo, pa piši `budžet` ili `буџет`. `read` daje opis skupa i linkove resursa (CSV, XLSX, JSON); fajl otvori svojim alatom.
- `hackernews`: `search` traži priče (podrazumevano), komentare, Show HN ili Ask HN, po relevantnosti ili `--sort date`; `top` je trenutna naslovna strana; `read` daje priču pa komentare redom (dubina u `raw.depth`, najviše 200).
- `infoq`: `latest` daje najnovije članke (oko 15 u feedu), a `--topic Java` filtrira slobodne oznake po delu reči; `read` čita jedan članak. Nema pretrage; robots.txt traži pauzu od 3 sekunde između zahteva, pa ne čitaj više članaka zaredom.
- `packagehealth vulns <paket> [--version X] [--ecosystem npm]`: upozorenja iz OSV-a sa verzijama koje ih ispravljaju (`raw.fixed`); podrazumevani ekosistem je PyPI. Prazan rezultat znači da OSV ne zna ni za jedno upozorenje ili da je naziv pogrešan, pa ga ne predstavljaj kao dokaz da je paket bezbedan.
- `infostud search`: sajt traži po celom tekstu oglasa i ređa po datumu; Reach prvo daje oglase sa upitom u naslovu, a `raw.match.title` 0 znači da se upit pojavljuje samo negde u tekstu oglasa.
- `kupujemprodajem` i `polovniautomobili` su eksperimentalni: sajtovi su iza Cloudflare-a, pa su `UPSTREAM_BROKEN` i `PLATFORM_BLOCKED` mogući.
```

<!-- replace: agent_reach/skill/SKILL_en.md -->
```
- `vreme`: `forecast` and `air` take a place in Latin, Cyrillic or as `lat,lon` (Serbia is searched first); they are Open-Meteo model data, not RHMZ station readings. `warnings` returns active RHMZ warnings (yellow and up by default) by region (Banat, Bačka, Beograd, Srem, Šumadija…), not by town; with none it returns `NOT_FOUND`.
- `opendata`: data.gov.rs indexes Cyrillic, so a Latin query also runs in Cyrillic; a query without diacritics (`budzet`) finds little, so write `budžet` or `буџет`. `read` returns the dataset description and resource links (CSV, XLSX, JSON); open a file with your own tools.
- `hackernews`: `search` finds stories (default), comments, Show HN or Ask HN, by relevance or `--sort date`; `top` is the current front page; `read` returns the story, then its comments in order (depth in `raw.depth`, up to 200).
- `packagehealth vulns <package> [--version X] [--ecosystem npm]`: OSV advisories with the versions that fix them (`raw.fixed`); the default ecosystem is PyPI. An empty result means OSV knows no advisory or the name is wrong, so never present it as proof that a package is safe.
- `infostud search`: the site matches the whole ad text and sorts by date; Reach puts ads with the query in the title first, and `raw.match.title` 0 means the query appears only somewhere in the ad text.
- `kupujemprodajem` and `polovniautomobili` are experimental: the sites sit behind Cloudflare, so `UPSTREAM_BROKEN` and `PLATFORM_BLOCKED` are possible.
```

```
- `vreme`: `forecast` and `air` take a place in Latin, Cyrillic or as `lat,lon` (Serbia is searched first); they are Open-Meteo model data, not RHMZ station readings. `warnings` returns active RHMZ warnings (yellow and up by default) by region (Banat, Bačka, Beograd, Srem, Šumadija…), not by town; with none it returns `NOT_FOUND`.
- `opendata`: data.gov.rs indexes Cyrillic, so a Latin query also runs in Cyrillic; a query without diacritics (`budzet`) finds little, so write `budžet` or `буџет`. `read` returns the dataset description and resource links (CSV, XLSX, JSON); open a file with your own tools.
- `hackernews`: `search` finds stories (default), comments, Show HN or Ask HN, by relevance or `--sort date`; `top` is the current front page; `read` returns the story, then its comments in order (depth in `raw.depth`, up to 200).
- `infoq`: `latest` returns the newest articles (about 15 in the feed), and `--topic Java` filters the free-form tags by substring; `read` reads one article. There is no search; robots.txt asks for a 3 second pause between requests, so do not read many articles in a row.
- `packagehealth vulns <package> [--version X] [--ecosystem npm]`: OSV advisories with the versions that fix them (`raw.fixed`); the default ecosystem is PyPI. An empty result means OSV knows no advisory or the name is wrong, so never present it as proof that a package is safe.
- `infostud search`: the site matches the whole ad text and sorts by date; Reach puts ads with the query in the title first, and `raw.match.title` 0 means the query appears only somewhere in the ad text.
- `kupujemprodajem` and `polovniautomobili` are experimental: the sites sit behind Cloudflare, so `UPSTREAM_BROKEN` and `PLATFORM_BLOCKED` are possible.
```

<!-- replace: README.md -->
```
| youtube | podrazumevano | metapodaci, pretraga, titlovi, govor u tekst | `transcribe` traži Groq ili OpenAI ključ |
| web | podrazumevano | web pretraga (Exa) i čitanje stranica (Jina Reader, rezerva Exa) | ništa |
| hackernews | podrazumevano | pretraga priča i komentara (Show HN, Ask HN), naslovna strana, priča sa stablom komentara (Algolia API) | ništa |
| packagehealth | podrazumevano | poznate ranjivosti paketa ili jedne verzije, sa verzijama koje ih ispravljaju (OSV.dev; PyPI, npm, Go, crates.io, Maven…) | ništa |
| reddit | opciono | pretraga postova, čitanje teksta/komentara, subreddit | prijava |
| linkedin | opciono | pretraga poslova, detalji oglasa | javni oglasi bez prijave; pretraga traži prijavu |
```

```
| youtube | podrazumevano | metapodaci, pretraga, titlovi, govor u tekst | `transcribe` traži Groq ili OpenAI ključ |
| web | podrazumevano | web pretraga (Exa) i čitanje stranica (Jina Reader, rezerva Exa) | ništa |
| hackernews | podrazumevano | pretraga priča i komentara (Show HN, Ask HN), naslovna strana, priča sa stablom komentara (Algolia API) | ništa |
| infoq | podrazumevano | najnoviji članci InfoQ-a sa filterom teme (RSS feed) i čitanje jednog članka | ništa |
| packagehealth | podrazumevano | poznate ranjivosti paketa ili jedne verzije, sa verzijama koje ih ispravljaju (OSV.dev; PyPI, npm, Go, crates.io, Maven…) | ništa |
| reddit | opciono | pretraga postova, čitanje teksta/komentara, subreddit | prijava |
| linkedin | opciono | pretraga poslova, detalji oglasa | javni oglasi bez prijave; pretraga traži prijavu |
```

<!-- replace: README.md -->
````
```bash
agent-reach hackernews search "postgres backup" --type ask --text
agent-reach hackernews top --limit 5 --text
agent-reach packagehealth vulns requests --version 2.19.0 --text
agent-reach packagehealth vulns lodash --ecosystem npm --version 4.17.20 --text
```
````

````
```bash
agent-reach hackernews search "postgres backup" --type ask --text
agent-reach hackernews top --limit 5 --text
agent-reach infoq latest --topic Java --limit 5 --text
agent-reach infoq read https://www.infoq.com/news/2026/12/groundcover-investigations/ --text
agent-reach packagehealth vulns requests --version 2.19.0 --text
agent-reach packagehealth vulns lodash --ecosystem npm --version 4.17.20 --text
```
````

<!-- replace: docs/README_en.md -->
```
| youtube | default | video info, search, subtitles, speech-to-text | nothing; speech-to-text needs a Groq or OpenAI key |
| web | default | web search, page reading (fallback) | nothing |
| hackernews | default | search stories and comments (Show HN, Ask HN), the front page, a story with its comment tree (Algolia API) | nothing |
| packagehealth | default | known vulnerabilities of a package or one version, with the versions that fix them (OSV.dev; PyPI, npm, Go, crates.io, Maven…) | nothing |
| reddit | optional | search posts, read text/comments, browse a subreddit | login |
| linkedin | optional | search jobs, read job details | public jobs need nothing; in-site search needs a login |
```

```
| youtube | default | video info, search, subtitles, speech-to-text | nothing; speech-to-text needs a Groq or OpenAI key |
| web | default | web search, page reading (fallback) | nothing |
| hackernews | default | search stories and comments (Show HN, Ask HN), the front page, a story with its comment tree (Algolia API) | nothing |
| infoq | default | the latest InfoQ articles with a topic filter (RSS feed) and single-article reads | nothing |
| packagehealth | default | known vulnerabilities of a package or one version, with the versions that fix them (OSV.dev; PyPI, npm, Go, crates.io, Maven…) | nothing |
| reddit | optional | search posts, read text/comments, browse a subreddit | login |
| linkedin | optional | search jobs, read job details | public jobs need nothing; in-site search needs a login |
```

<!-- replace: docs/README_en.md -->
````
```bash
agent-reach hackernews search "postgres backup" --type ask --text
agent-reach hackernews top --limit 5 --text
agent-reach packagehealth vulns requests --version 2.19.0 --text
agent-reach packagehealth vulns lodash --ecosystem npm --version 4.17.20 --text
```
````

````
```bash
agent-reach hackernews search "postgres backup" --type ask --text
agent-reach hackernews top --limit 5 --text
agent-reach infoq latest --topic Java --limit 5 --text
agent-reach infoq read https://www.infoq.com/news/2026/12/groundcover-investigations/ --text
agent-reach packagehealth vulns requests --version 2.19.0 --text
agent-reach packagehealth vulns lodash --ecosystem npm --version 4.17.20 --text
```
````

<!-- replace: llms.txt -->
```text

## Channels

- default: web, youtube, github, hackernews, packagehealth, news, factcheck, infostud, startit, joberty, helloworld, startutfunds, nekretnine, struja, kurs, vreme, opendata (web is a fallback when the agent's own search/fetch fails; news covers 17 outlets (N1 Info, RTS, Danas, Nova.rs, Vreme, Radio Slobodna Evropa, BIRN, Politika, Blic, B92, Nedeljnik, KRIK, CINS, Cenzolovka, Radar, Netokracija, Bizlife) with a `source` filter on `latest` that takes one outlet, a group (istrazivacko, biznis) or a comma list; factcheck covers Raskrikavanje and Istinomer as a verification channel; infostud covers Serbian job listings; startit covers Startit Poslovi IT jobs with rad=remote/hibrid/onsite and seniority filters; joberty covers Joberty IT jobs through its public JSON API, including location=Remote (Serbia); helloworld covers HelloWorld.rs IT jobs plus published salary statistics per role (`wage`); startutfunds covers Serbian startup funding — official Innovation Fund (FID) programs with amounts and eligibility, plus scoped web search of funding sources; nekretnine covers Serbian real estate — 4zida.rs, CityExpert and nekretnine.rs listings with prices, and a `watch` action that returns only listings not seen by the previous run (new-listing alerts); struja covers EPS Distribucija planned power outages for Belgrade, Novi Sad, Kragujevac, Niš and Kraljevo, today to +3 days, with `latest` by region/day and `search` by street in Latin or Cyrillic; kurs covers the official National Bank of Serbia exchange rates — middle, foreign-currency and cash lists for any day up to today, and `convert` between dinars and other currencies, with kurs.resenje.org as fallback; vreme covers the weather — an Open-Meteo forecast and European air-quality index for any place in Latin, Cyrillic or lat,lon (free API for non-commercial use, CC BY 4.0), and the official RHMZ warnings for Serbia's eleven regions through Meteoalarm; opendata covers data.gov.rs, the Serbian open data portal — dataset search in Latin or Cyrillic (a Latin query also runs in Cyrillic, because the portal indexes Cyrillic) and `read` for a dataset's resource download links; hackernews covers Hacker News through the public Algolia API — story/comment/Show HN/Ask HN search, the front page (`top`) and a story with its comment tree; packagehealth covers known vulnerabilities from OSV.dev — advisories for a package or one version with the versions that fix them, PyPI by default plus npm, Go, crates.io, Maven and others; an empty result is not proof that a package is safe)
- optional: reddit, linkedin
- experimental: twitter, facebook, instagram, polovniautomobili (Serbian used-car classifieds, read through Jina Reader), kupujemprodajem (Serbian classifieds, server-rendered search JSON; personal low-rate use — the site's robots.txt bans AI crawlers), tiktokcharts (TikTok trending songs top-10 chart from tokchart.com, public site, no login)

```

```text

## Channels

- default: web, youtube, github, hackernews, packagehealth, news, factcheck, infostud, startit, joberty, helloworld, startutfunds, nekretnine, struja, kurs, vreme, opendata (web is a fallback when the agent's own search/fetch fails; news covers 17 outlets (N1 Info, RTS, Danas, Nova.rs, Vreme, Radio Slobodna Evropa, BIRN, Politika, Blic, B92, Nedeljnik, KRIK, CINS, Cenzolovka, Radar, Netokracija, Bizlife) with a `source` filter on `latest` that takes one outlet, a group (istrazivacko, biznis) or a comma list; factcheck covers Raskrikavanje and Istinomer as a verification channel; infostud covers Serbian job listings; startit covers Startit Poslovi IT jobs with rad=remote/hibrid/onsite and seniority filters; joberty covers Joberty IT jobs through its public JSON API, including location=Remote (Serbia); helloworld covers HelloWorld.rs IT jobs plus published salary statistics per role (`wage`); startutfunds covers Serbian startup funding — official Innovation Fund (FID) programs with amounts and eligibility, plus scoped web search of funding sources; nekretnine covers Serbian real estate — 4zida.rs, CityExpert and nekretnine.rs listings with prices, and a `watch` action that returns only listings not seen by the previous run (new-listing alerts); struja covers EPS Distribucija planned power outages for Belgrade, Novi Sad, Kragujevac, Niš and Kraljevo, today to +3 days, with `latest` by region/day and `search` by street in Latin or Cyrillic; kurs covers the official National Bank of Serbia exchange rates — middle, foreign-currency and cash lists for any day up to today, and `convert` between dinars and other currencies, with kurs.resenje.org as fallback; vreme covers the weather — an Open-Meteo forecast and European air-quality index for any place in Latin, Cyrillic or lat,lon (free API for non-commercial use, CC BY 4.0), and the official RHMZ warnings for Serbia's eleven regions through Meteoalarm; opendata covers data.gov.rs, the Serbian open data portal — dataset search in Latin or Cyrillic (a Latin query also runs in Cyrillic, because the portal indexes Cyrillic) and `read` for a dataset's resource download links; hackernews covers Hacker News through the public Algolia API — story/comment/Show HN/Ask HN search, the front page (`top`) and a story with its comment tree; infoq covers InfoQ software news through its public RSS feed — the latest articles with a topic filter (`--topic`, a substring of the free-form tags) and single-article reads (`read`); packagehealth covers known vulnerabilities from OSV.dev — advisories for a package or one version with the versions that fix them, PyPI by default plus npm, Go, crates.io, Maven and others; an empty result is not proof that a package is safe)
- optional: reddit, linkedin
- experimental: twitter, facebook, instagram, polovniautomobili (Serbian used-car classifieds, read through Jina Reader), kupujemprodajem (Serbian classifieds, server-rendered search JSON; personal low-rate use — the site's robots.txt bans AI crawlers), tiktokcharts (TikTok trending songs top-10 chart from tokchart.com, public site, no login)

```

<!-- replace: CHANGELOG.md -->
```
- Posle instalacije agent prikazuje kratku potvrdu (`installation_report.summary`): šta je instalirano, šta nije, do tri primera pitanja i kako da se proveri status; puna tabela je u `installation_report.markdown` i na `setup --text --details`.
- README ima „Brzi početak“ na vrhu, a tutorijali koriste `--text` umesto `jq`.
- Novi svetski kanali: `hackernews` (pretraga priča i komentara, naslovna strana, priča sa komentarima, preko javnog Algolia API-ja) i `packagehealth` (poznate ranjivosti paketa ili verzije iz OSV.dev, sa verzijama koje ih ispravljaju; PyPI, npm, Go, crates.io, Maven…). Stack Overflow, recenzije iz App Store-a i deps.dev su izostavljeni jer ih robots.txt zabranjuje.

English:

```

```
- Posle instalacije agent prikazuje kratku potvrdu (`installation_report.summary`): šta je instalirano, šta nije, do tri primera pitanja i kako da se proveri status; puna tabela je u `installation_report.markdown` i na `setup --text --details`.
- README ima „Brzi početak“ na vrhu, a tutorijali koriste `--text` umesto `jq`.
- Novi svetski kanali: `hackernews` (pretraga priča i komentara, naslovna strana, priča sa komentarima, preko javnog Algolia API-ja) i `packagehealth` (poznate ranjivosti paketa ili verzije iz OSV.dev, sa verzijama koje ih ispravljaju; PyPI, npm, Go, crates.io, Maven…). Stack Overflow, recenzije iz App Store-a i deps.dev su izostavljeni jer ih robots.txt zabranjuje.
- Novi svetski kanal `infoq`: najnoviji članci InfoQ-a iz javnog RSS feeda, sa opcionalnim filterom teme (`--topic` traži deo slobodne oznake), i čitanje jednog članka.

English:

```

<!-- replace: CHANGELOG.md -->
```
- After installation the agent shows a short receipt (`installation_report.summary`): what was installed, what was not, up to three example requests and how to check the status; the full table stays in `installation_report.markdown` and behind `setup --text --details`.
- Both READMEs open with a quick start, and the tutorials use `--text` instead of `jq`.
- New global channels: `hackernews` (story and comment search, the front page and a story with its comments, through the public Algolia API) and `packagehealth` (known vulnerabilities of a package or version from OSV.dev, with the versions that fix them; PyPI, npm, Go, crates.io, Maven…). Stack Overflow, App Store reviews and deps.dev are left out because their robots.txt disallows them.

---

```

```
- After installation the agent shows a short receipt (`installation_report.summary`): what was installed, what was not, up to three example requests and how to check the status; the full table stays in `installation_report.markdown` and behind `setup --text --details`.
- Both READMEs open with a quick start, and the tutorials use `--text` instead of `jq`.
- New global channels: `hackernews` (story and comment search, the front page and a story with its comments, through the public Algolia API) and `packagehealth` (known vulnerabilities of a package or version from OSV.dev, with the versions that fix them; PyPI, npm, Go, crates.io, Maven…). Stack Overflow, App Store reviews and deps.dev are left out because their robots.txt disallows them.
- A new global channel `infoq`: the latest InfoQ articles from its public RSS feed, with an optional topic filter (`--topic` matches part of a free-form tag), and single-article reads.

---

```

<!-- replace: docs/tutorials.md -->
```
| „Pročitaj mi ovaj članak: <link>“ | `agent-reach read <link>` |
| „Šta se na Hacker News-u priča o Postgres backup-u?“ | `agent-reach hackernews search "postgres backup"` |
| „Ima li poznatih ranjivosti u requests 2.19.0?“ | `agent-reach packagehealth vulns requests --version 2.19.0` |

Saveti za bolje odgovore:

```

```
| „Pročitaj mi ovaj članak: <link>“ | `agent-reach read <link>` |
| „Šta se na Hacker News-u priča o Postgres backup-u?“ | `agent-reach hackernews search "postgres backup"` |
| „Ima li poznatih ranjivosti u requests 2.19.0?“ | `agent-reach packagehealth vulns requests --version 2.19.0` |
| „Šta ima novo o Javi na InfoQ-u?“ | `agent-reach infoq latest --topic Java` |

Saveti za bolje odgovore:

```

<!-- replace: docs/tutorials_en.md -->
```
| "Read this article for me: <link>" | `agent-reach read <link>` |
| "What does Hacker News say about Postgres backups?" | `agent-reach hackernews search "postgres backup"` |
| "Are there known vulnerabilities in requests 2.19.0?" | `agent-reach packagehealth vulns requests --version 2.19.0` |

Tips for better answers:

```

```
| "Read this article for me: <link>" | `agent-reach read <link>` |
| "What does Hacker News say about Postgres backups?" | `agent-reach hackernews search "postgres backup"` |
| "Are there known vulnerabilities in requests 2.19.0?" | `agent-reach packagehealth vulns requests --version 2.19.0` |
| "What is new about Java on InfoQ?" | `agent-reach infoq latest --topic Java` |

Tips for better answers:

```

<!-- file: agent_reach/channels/infoq.py -->
```python
# -*- coding: utf-8 -*-
"""InfoQ (infoq.com) — software news for practitioners, from the public RSS feed.

``https://feed.infoq.com/`` serves RSS 2.0 with about fifteen items at a time
(checked 2026-12-21). Every item carries free-form ``category`` tags, a
``dc:creator`` and a ``pubDate``; feed links carry ``utm_*`` parameters, which
are removed here. Articles are server-rendered HTML: the text sits in
``div.article__data`` and a JSON-LD ``NewsArticle`` block holds the headline,
the author and ``datePublished``. robots.txt (checked 2026-12-21): the feed
host serves no rules, www.infoq.com allows the article paths, disallows a few
prefixes and asks for ``Crawl-delay: 3``; `read` makes one request per call,
refuses the disallowed prefixes and keeps three seconds between article reads
in one process.
"""

import html as html_lib
import json
import re
import time
import xml.etree.ElementTree as ET
from typing import Optional
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from agent_reach.runtime.result import (
    BAD_INPUT,
    NOT_FOUND,
    UPSTREAM_BROKEN,
    ReachError,
    make_item,
)
from agent_reach.utils.url import host_matches, normalize_public_http_url

from .base import Action, Channel, Param
from .news import (
    _OG_TITLE_RE,
    _PAGE_TITLE_RE,
    _extract_article_text,
    _fetch,
    _rss_to_iso,
)

_FEED = "https://feed.infoq.com/"
#: www.infoq.com/robots.txt disallows these prefixes for every user agent.
_DISALLOWED = (
    "/metrics/ajaxMetricsLogAction.action", "/fr/Flash", "/br/Decorators", "/jp/Flash",
    "/social/", "/cn/", "/url/", "/vendorcontent/", "/scripts/",
)
#: The same robots.txt asks for Crawl-delay: 3.
_CRAWL_DELAY = 3.0
_DC = "{http://purl.org/dc/elements/1.1/}"
_LDJSON_RE = re.compile(r'<script type="application/ld\+json">(.*?)</script>', re.S)
_TAG_RE = re.compile(r"<[^>]+>")
_ARTICLE_RE = re.compile(r'<div class="article__data">')
_DIV_RE = re.compile(r"<div\b|</div>")
_OFFSET_RE = re.compile(r"([+-]\d{2})(\d{2})$")
#: The timestamp of the last article read in this process, for the crawl delay.
_last_article_read = 0.0


def _clean_link(url: str) -> str:
    """Drop the feed's ``utm_*`` parameters; everything else stays as it is."""
    parts = urlsplit(url)
    query = [(key, value) for key, value in parse_qsl(parts.query, keep_blank_values=True)
             if not key.casefold().startswith("utm_")]
    return urlunsplit((parts.scheme, parts.netloc, parts.path, urlencode(query), parts.fragment))


def _plain(value: str) -> str:
    return " ".join(html_lib.unescape(_TAG_RE.sub(" ", value or "")).split())


def _parse_feed(xml_text: str) -> list:
    """Feed items in feed order: title, link without tracking, author, topics."""
    try:
        root = ET.fromstring(xml_text)
    except ET.ParseError as exc:
        raise ReachError(UPSTREAM_BROKEN, f"the InfoQ feed is not valid XML: {exc}") from None
    items = []
    for node in root.iter("item"):
        title = (node.findtext("title") or "").strip()
        link = _clean_link((node.findtext("link") or "").strip())
        if not title or not link:
            continue
        author = (node.findtext(_DC + "creator") or "").strip() or None
        text = _plain(node.findtext("description") or "")
        if author:
            # The description repeats the byline at its end.
            text = re.sub(rf"\s*By\s+{re.escape(author)}$", "", text, flags=re.I).strip()
        items.append(
            make_item(
                title=title,
                url=link,
                author=author,
                published_at=_rss_to_iso(node.findtext("pubDate") or ""),
                text=text or None,
                raw={
                    "source": "infoq-rss",
                    "topics": [(tag.text or "").strip() for tag in node.findall("category")
                               if (tag.text or "").strip()],
                    "id": (node.findtext(_DC + "identifier") or "").strip() or None,
                },
            )
        )
    return items


def _headline_node(html_text: str) -> dict:
    """The JSON-LD block that carries a headline, or an empty dict."""
    for match in _LDJSON_RE.finditer(html_text):
        try:
            data = json.loads(match.group(1))
        except ValueError:
            continue
        nodes = data.get("@graph", [data]) if isinstance(data, dict) else data
        for node in nodes if isinstance(nodes, list) else []:
            if isinstance(node, dict) and node.get("headline"):
                return node
    return {}


def _names(value) -> Optional[str]:
    """Authors from JSON-LD: a name, a Person object or a list of either."""
    entries = value if isinstance(value, list) else [value]
    names = []
    for entry in entries:
        name = entry.get("name") if isinstance(entry, dict) else entry
        if isinstance(name, str) and name.strip():
            names.append(name.strip())
    return ", ".join(names) or None


def _iso(value) -> Optional[str]:
    """JSON-LD date → ISO 8601 UTC; Python 3.10 cannot parse a ``+0000`` offset."""
    return _rss_to_iso(_OFFSET_RE.sub(r"\1:\2", str(value or "").strip()))


def _article_text(html_text: str) -> str:
    """Paragraphs of ``div.article__data`` with their entities decoded; the whole page's when
    the block is missing."""
    match = _ARTICLE_RE.search(html_text)
    if not match:
        return html_lib.unescape(_extract_article_text(html_text))
    depth, end = 0, len(html_text)
    for tag in _DIV_RE.finditer(html_text, match.start()):
        depth += 1 if tag.group() == "<div" else -1
        if depth == 0:
            end = tag.end()
            break
    return html_lib.unescape(_extract_article_text(html_text[match.start():end]))


def _article_url(target: str) -> str:
    try:
        url = normalize_public_http_url(target)
    except ValueError:
        raise ReachError(BAD_INPUT, "target must be a public http(s) URL") from None
    if not host_matches(url, "infoq.com"):
        raise ReachError(BAD_INPUT, "Expected an infoq.com article URL")
    url = _clean_link(url)
    path = urlsplit(url).path
    if path.startswith(_DISALLOWED):
        raise ReachError(BAD_INPUT, f"infoq.com robots.txt disallows pages under {path}")
    return url


def _wait_turn() -> None:
    """Crawl-delay: 3 between two article reads in this process."""
    global _last_article_read
    left = _CRAWL_DELAY - (time.monotonic() - _last_article_read)
    if 0 < left <= _CRAWL_DELAY:
        time.sleep(left)
    _last_article_read = time.monotonic()


class InfoqChannel(Channel):
    name = "infoq"
    description = (
        "InfoQ — software news for practitioners: latest articles, by topic tag, "
        "and full article reads"
    )

    level = "default"
    actions = (
        Action(
            "latest",
            "Latest InfoQ articles, optionally filtered by topic tag",
            (
                Param("topic", "category tag to keep, matched as a substring, e.g. Java, "
                               "Architecture, AI", required=False),
                Param("limit", "max articles (default 10)", required=False, type=int, default=10),
            ),
            (("infoq-rss", "_latest"),),
            live_test={"limit": 3},
        ),
        Action(
            "read",
            "Read one InfoQ article",
            (Param("target", "article URL"),),
            (("direct", "_read_article"),),
            live_test={"target": "https://www.infoq.com/news/2026/12/groundcover-investigations/"},
            public_web=("infoq.com",),
        ),
    )

    def can_handle(self, url: str) -> bool:
        return host_matches(url, "infoq.com")

    # ------------------------------------------------------------------ #
    # Unified entry backends
    # ------------------------------------------------------------------ #

    def _latest(self, *, topic: Optional[str], limit: int, timeout: float) -> list:
        items = _parse_feed(_fetch(_FEED, timeout))
        wanted = str(topic or "").strip().casefold()
        if wanted:
            items = [item for item in items
                     if any(wanted in tag.casefold() for tag in item["raw"]["topics"])]
        if not items:
            if wanted:
                raise ReachError(
                    NOT_FOUND, f"No InfoQ articles tagged like: {topic}",
                    hint="Topics are free-form tags; try a shorter word, e.g. Java, "
                         "Architecture or AI.",
                )
            raise ReachError(UPSTREAM_BROKEN, "the InfoQ feed came back empty")
        return items[:limit]

    def _read_article(self, *, target: str, timeout: float) -> list:
        url = _article_url(target)
        _wait_turn()
        html_text = _fetch(url, timeout)
        article = _headline_node(html_text)
        title = str(article.get("headline") or "").strip()
        if not title:
            title_match = _OG_TITLE_RE.search(html_text) or _PAGE_TITLE_RE.search(html_text)
            title = (title_match.group(1) if title_match else "").strip()
            title = re.sub(r"\s*[-|]\s*InfoQ\s*$", "", title).strip()
        text = _article_text(html_text)
        if len(text) < 200:
            # Transient: the dispatcher retries via the public-web (Jina) route.
            raise ReachError(UPSTREAM_BROKEN, f"Could not extract article body from {url}")
        return [
            make_item(
                title=title or None,
                url=url,
                author=_names(article.get("author")),
                published_at=_iso(article.get("datePublished")),
                text=text,
                raw={"source": "direct-html"},
            )
        ]
```


- [ ] **Step 4: run the gates and see them green**

```bash
.venv/bin/python -m pytest tests -q -p no:cacheprovider
.venv/bin/ruff check .
.venv/bin/mypy agent_reach
```

Expected: `1090 passed in 24.80s`, `All checks passed!`, `Success: no issues found in 62 source files`.

### Task 2: Code search on the github channel

**Files:** `tests/test_github_code.py`  `agent_reach/runtime/onboarding.py`  `agent_reach/skill/references/capabilities.md`  `agent_reach/skill/references/capabilities_en.md`  `agent_reach/skill/SKILL.md`  `agent_reach/skill/SKILL_en.md`  `README.md`  `docs/README_en.md`  `llms.txt`  `CHANGELOG.md`  `docs/tutorials.md`  `docs/tutorials_en.md`  `agent_reach/channels/github.py`

`code` searches text in files through gh first and the REST API second. Code search has no
anonymous access and a bucket of its own, 10 requests per minute, so a missing or rejected
login is `NEED_SETUP` with a hint that names `gh auth login` or `GH_TOKEN` and never asks the
agent to log in; the limit is reported as the code-search limit, and a 403 without evidence
stays what it was. Fragments come back only with the text-match Accept header and are stripped
of `<em>` and entities. `--repo` takes `owner/repo`, a language with a space is quoted, and a hit
maps to `repository: path` with the fragments as text. Repository and issue behaviour is
untouched; one test keeps a plain gh failure from being blamed on the login.

**Commit:** `feat: add code search to the github channel`

- [ ] **Step 1: apply the tests of this task**

<!-- file: tests/test_github_code.py -->
```python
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
```

- [ ] **Step 2: run the suite and see the new tests fail for the right reason**

```bash
.venv/bin/python -m pytest tests -q -p no:cacheprovider
.venv/bin/ruff check .
```

Expected: `10 failed, 1096 passed in 24.63s` — only the new test module fails, at import:
- `tests/test_github_code.py::test_a_missing_or_rejected_login_is_a_setup_problem_on_both_backends[gh:`
- `tests/test_github_code.py::test_a_missing_or_rejected_login_is_a_setup_problem_on_both_backends[gh:`
- `tests/test_github_code.py::test_code_builds_the_query_and_maps_the_hits_through_gh`
- `tests/test_github_code.py::test_code_quotes_a_language_with_spaces_and_caps_the_page_size`
- `tests/test_github_code.py::test_code_through_the_rest_api_sends_a_token_only_when_there_is_one`
- `tests/test_github_code.py::test_every_action_has_a_live_test_and_the_channel_still_reads_the_web`
- `tests/test_github_code.py::test_gh_without_a_login_falls_back_to_the_rest_api`
- `tests/test_github_code.py::test_github_itself_failing_is_not_blamed_on_the_login`
- `tests/test_github_code.py::test_no_hit_is_not_found_on_both_backends`
- `tests/test_github_code.py::test_the_code_search_limit_is_ten_requests_a_minute`


- [ ] **Step 3: apply the rest of the task**

<!-- replace: agent_reach/runtime/onboarding.py -->
```python
        "Besplatna svetska top 10 lista na Tokchartu je javna."),
    'github': _pair(
        "Public repositories, README files, issues, PRs and public comments can be read from "
        "the web or through public APIs first.",
        "Javni repozitorijumi, README, issue-i, PR-ovi i javni komentari mogu prvo da se "
        "pročitaju sa weba ili preko javnih API-ja."),
    'youtube': _pair(
        "Public search and descriptions can be read first; native tools can sometimes fetch "
        "comments, subtitles and timestamps.",
```

```python
        "Besplatna svetska top 10 lista na Tokchartu je javna."),
    'github': _pair(
        "Public repositories, README files, issues, PRs and public comments can be read from "
        "the web or through public APIs first; code search needs a login (gh or a token).",
        "Javni repozitorijumi, README, issue-i, PR-ovi i javni komentari mogu prvo da se "
        "pročitaju sa weba ili preko javnih API-ja; pretraga koda traži prijavu (gh ili token)."),
    'youtube': _pair(
        "Public search and descriptions can be read first; native tools can sometimes fetch "
        "comments, subtitles and timestamps.",
```

<!-- replace: agent_reach/runtime/onboarding.py -->
```python
                           "daily.",
                           "Samo pesme: besplatna lista pokriva svetski top 10 i osvežava se "
                           "dnevno.")],
    'youtube': [_pair("read returns metadata and the description; there is no separate comments "
                      "action.",
                      "`read` vraća metapodatke i opis; nema posebne akcije `comments`."),
```

```python
                           "daily.",
                           "Samo pesme: besplatna lista pokriva svetski top 10 i osvežava se "
                           "dnevno.")],
    'github': [_pair("Code search needs a login (gh or a token) and allows 10 requests per minute.",
                     "Pretraga koda traži prijavu (gh ili token) i dozvoljava 10 zahteva u minuti.")],
    'youtube': [_pair("read returns metadata and the description; there is no separate comments "
                      "action.",
                      "`read` vraća metapodatke i opis; nema posebne akcije `comments`."),
```

<!-- replace: agent_reach/skill/references/capabilities.md -->
```
| kupujemprodajem | Stranice pretrage sadrže javan SSR JSON | `search`/`read`; eksperimentalno: Cloudflare i robots.txt koji ograničava AI crawlere |
| polovniautomobili | Stranice oglasa su javne | `search`/`read`; eksperimentalno: stranice idu preko Jina Reader-a zbog Cloudflare-a |
| tiktokcharts | Besplatna svetska top 10 lista na Tokchartu je javna | `top`: samo pesme, svetski top 10, dnevno |
| github | Javni repozitorijumi, README, issue-i i PR-ovi | pretraga repozitorijuma, čitanje repozitorijuma, issue-a i PR-ova sa vraćenim komentarima; privatna prava se procenjuju posebno |
| youtube | Pretraga, naslov, opis; nativni alat možda može da dobije deo komentara i tekst titlova | `search`/`read`/`subtitle`/`transcribe`; nema jedinstvene akcije `comments`; lista numera nije tekst titlova, a bez titlova transkripcija zavisi od odgovarajućeg alata |
| web | Agent ima sopstvenu pretragu i čitanje | Reach `search`/`read` je anonimna rezerva; izvodi, ljuske stranica i stranice za verifikaciju nisu ceo tekst |
| hackernews | Algolia HN Search API je javni JSON bez ključa | `search` (priče, komentari, Show HN, Ask HN; po relevantnosti ili datumu), `top` (naslovna strana), `read` (priča sa stablom komentara, do 200 komentara) |
```

```
| kupujemprodajem | Stranice pretrage sadrže javan SSR JSON | `search`/`read`; eksperimentalno: Cloudflare i robots.txt koji ograničava AI crawlere |
| polovniautomobili | Stranice oglasa su javne | `search`/`read`; eksperimentalno: stranice idu preko Jina Reader-a zbog Cloudflare-a |
| tiktokcharts | Besplatna svetska top 10 lista na Tokchartu je javna | `top`: samo pesme, svetski top 10, dnevno |
| github | Javni repozitorijumi, README, issue-i i PR-ovi | pretraga repozitorijuma, čitanje repozitorijuma, issue-a i PR-ova sa vraćenim komentarima; privatna prava se procenjuju posebno; `code` traži tekst u fajlovima, traži prijavu (gh ili token) i dozvoljava 10 zahteva u minuti |
| youtube | Pretraga, naslov, opis; nativni alat možda može da dobije deo komentara i tekst titlova | `search`/`read`/`subtitle`/`transcribe`; nema jedinstvene akcije `comments`; lista numera nije tekst titlova, a bez titlova transkripcija zavisi od odgovarajućeg alata |
| web | Agent ima sopstvenu pretragu i čitanje | Reach `search`/`read` je anonimna rezerva; izvodi, ljuske stranica i stranice za verifikaciju nisu ceo tekst |
| hackernews | Algolia HN Search API je javni JSON bez ključa | `search` (priče, komentari, Show HN, Ask HN; po relevantnosti ili datumu), `top` (naslovna strana), `read` (priča sa stablom komentara, do 200 komentara) |
```

<!-- replace: agent_reach/skill/references/capabilities_en.md -->
```
| kupujemprodajem | Search pages carry public SSR JSON | `search`/`read`; experimental: Cloudflare, and a robots.txt that restricts AI crawlers |
| polovniautomobili | Listing pages are public | `search`/`read`; experimental: pages go through Jina Reader because of Cloudflare |
| tiktokcharts | Tokchart's free worldwide top 10 is public | `top`: songs only, worldwide top 10, daily |
| github | Public repositories, README, issues and PRs | repository search, repository/issue/PR reads with returned comments; private access is judged separately |
| youtube | Search, title, description; a native tool may get some comments and subtitle text | `search`/`read`/`subtitle`/`transcribe`; no unified `comments` action; a track list is not subtitle text, and without subtitles transcription depends on the tool |
| web | The agent has its own search and page reading | Reach `search`/`read` is the anonymous fallback; snippets, page shells and verification pages are not full text |
| hackernews | The Algolia HN Search API is public JSON without a key | `search` (stories, comments, Show HN, Ask HN; by relevance or date), `top` (the front page), `read` (a story with its comment tree, up to 200 comments) |
```

```
| kupujemprodajem | Search pages carry public SSR JSON | `search`/`read`; experimental: Cloudflare, and a robots.txt that restricts AI crawlers |
| polovniautomobili | Listing pages are public | `search`/`read`; experimental: pages go through Jina Reader because of Cloudflare |
| tiktokcharts | Tokchart's free worldwide top 10 is public | `top`: songs only, worldwide top 10, daily |
| github | Public repositories, README, issues and PRs | repository search, repository/issue/PR reads with returned comments; private access is judged separately; `code` searches text in files, needs a login (gh or a token) and allows 10 requests per minute |
| youtube | Search, title, description; a native tool may get some comments and subtitle text | `search`/`read`/`subtitle`/`transcribe`; no unified `comments` action; a track list is not subtitle text, and without subtitles transcription depends on the tool |
| web | The agent has its own search and page reading | Reach `search`/`read` is the anonymous fallback; snippets, page shells and verification pages are not full text |
| hackernews | The Algolia HN Search API is public JSON without a key | `search` (stories, comments, Show HN, Ask HN; by relevance or date), `top` (the front page), `read` (a story with its comment tree, up to 200 comments) |
```

<!-- replace: agent_reach/skill/SKILL.md -->
```
- `packagehealth vulns <paket> [--version X] [--ecosystem npm]`: upozorenja iz OSV-a sa verzijama koje ih ispravljaju (`raw.fixed`); podrazumevani ekosistem je PyPI. Prazan rezultat znači da OSV ne zna ni za jedno upozorenje ili da je naziv pogrešan, pa ga ne predstavljaj kao dokaz da je paket bezbedan.
- `infostud search`: sajt traži po celom tekstu oglasa i ređa po datumu; Reach prvo daje oglase sa upitom u naslovu, a `raw.match.title` 0 znači da se upit pojavljuje samo negde u tekstu oglasa.
- `kupujemprodajem` i `polovniautomobili` su eksperimentalni: sajtovi su iza Cloudflare-a, pa su `UPSTREAM_BROKEN` i `PLATFORM_BLOCKED` mogući.
- Šta svaka platforma nudi javno, a šta Reach dodaje, je u [Obim mogućnosti](references/capabilities.md): čitaj kad korisnik pita „šta može da dobije“ ili „da li je kompletno“, ili kad treba da proceniš potpunost.

## Kanali
```

```
- `packagehealth vulns <paket> [--version X] [--ecosystem npm]`: upozorenja iz OSV-a sa verzijama koje ih ispravljaju (`raw.fixed`); podrazumevani ekosistem je PyPI. Prazan rezultat znači da OSV ne zna ni za jedno upozorenje ili da je naziv pogrešan, pa ga ne predstavljaj kao dokaz da je paket bezbedan.
- `infostud search`: sajt traži po celom tekstu oglasa i ređa po datumu; Reach prvo daje oglase sa upitom u naslovu, a `raw.match.title` 0 znači da se upit pojavljuje samo negde u tekstu oglasa.
- `kupujemprodajem` i `polovniautomobili` su eksperimentalni: sajtovi su iza Cloudflare-a, pa su `UPSTREAM_BROKEN` i `PLATFORM_BLOCKED` mogući.
- `github code <tekst> [--lang Python] [--repo vlasnik/repo]`: traži tekst u fajlovima; traži prijavu (gh ili token) i dozvoljava 10 zahteva u minuti, pa ne ponavljaj u petlji. `raw.repository` i `raw.path` kažu gde je pogodak, a `text` daje izvode.
- Šta svaka platforma nudi javno, a šta Reach dodaje, je u [Obim mogućnosti](references/capabilities.md): čitaj kad korisnik pita „šta može da dobije“ ili „da li je kompletno“, ili kad treba da proceniš potpunost.

## Kanali
```

<!-- replace: agent_reach/skill/SKILL_en.md -->
```
- `packagehealth vulns <package> [--version X] [--ecosystem npm]`: OSV advisories with the versions that fix them (`raw.fixed`); the default ecosystem is PyPI. An empty result means OSV knows no advisory or the name is wrong, so never present it as proof that a package is safe.
- `infostud search`: the site matches the whole ad text and sorts by date; Reach puts ads with the query in the title first, and `raw.match.title` 0 means the query appears only somewhere in the ad text.
- `kupujemprodajem` and `polovniautomobili` are experimental: the sites sit behind Cloudflare, so `UPSTREAM_BROKEN` and `PLATFORM_BLOCKED` are possible.
- What each platform offers publicly and what Reach adds is in [Capability scope](references/capabilities_en.md): read it when the user asks "what can it get / is it complete" or you need to judge completeness.

## Channels
```

```
- `packagehealth vulns <package> [--version X] [--ecosystem npm]`: OSV advisories with the versions that fix them (`raw.fixed`); the default ecosystem is PyPI. An empty result means OSV knows no advisory or the name is wrong, so never present it as proof that a package is safe.
- `infostud search`: the site matches the whole ad text and sorts by date; Reach puts ads with the query in the title first, and `raw.match.title` 0 means the query appears only somewhere in the ad text.
- `kupujemprodajem` and `polovniautomobili` are experimental: the sites sit behind Cloudflare, so `UPSTREAM_BROKEN` and `PLATFORM_BLOCKED` are possible.
- `github code <text> [--lang Python] [--repo owner/repo]`: searches text in files; it needs a login (gh or a token) and allows 10 requests per minute, so do not retry in a loop. `raw.repository` and `raw.path` say where the hit is, and `text` holds the fragments.
- What each platform offers publicly and what Reach adds is in [Capability scope](references/capabilities_en.md): read it when the user asks "what can it get / is it complete" or you need to judge completeness.

## Channels
```

<!-- replace: README.md -->
```

| Kanal | Nivo | Šta radi | Šta treba |
|---|---|---|---|
| github | podrazumevano | pretraga repozitorijuma, README, issue/PR sa komentarima | ništa |
| youtube | podrazumevano | metapodaci, pretraga, titlovi, govor u tekst | `transcribe` traži Groq ili OpenAI ključ |
| web | podrazumevano | web pretraga (Exa) i čitanje stranica (Jina Reader, rezerva Exa) | ništa |
| hackernews | podrazumevano | pretraga priča i komentara (Show HN, Ask HN), naslovna strana, priča sa stablom komentara (Algolia API) | ništa |
```

```

| Kanal | Nivo | Šta radi | Šta treba |
|---|---|---|---|
| github | podrazumevano | pretraga repozitorijuma i koda, README, issue/PR sa komentarima | ništa; `code` traži prijavu (gh ili token) |
| youtube | podrazumevano | metapodaci, pretraga, titlovi, govor u tekst | `transcribe` traži Groq ili OpenAI ključ |
| web | podrazumevano | web pretraga (Exa) i čitanje stranica (Jina Reader, rezerva Exa) | ništa |
| hackernews | podrazumevano | pretraga priča i komentara (Show HN, Ask HN), naslovna strana, priča sa stablom komentara (Algolia API) | ništa |
```

<!-- replace: README.md -->
````
agent-reach infoq read https://www.infoq.com/news/2026/12/groundcover-investigations/ --text
agent-reach packagehealth vulns requests --version 2.19.0 --text
agent-reach packagehealth vulns lodash --ecosystem npm --version 4.17.20 --text
```

Prazan rezultat za `packagehealth` znači da OSV ne zna ni za jedno upozorenje (ili da je naziv paketa pogrešan), a ne da je paket sigurno bezbedan.
````

````
agent-reach infoq read https://www.infoq.com/news/2026/12/groundcover-investigations/ --text
agent-reach packagehealth vulns requests --version 2.19.0 --text
agent-reach packagehealth vulns lodash --ecosystem npm --version 4.17.20 --text
agent-reach github code "class AsyncClient" --repo encode/httpx --lang Python --text
```

Prazan rezultat za `packagehealth` znači da OSV ne zna ni za jedno upozorenje (ili da je naziv paketa pogrešan), a ne da je paket sigurno bezbedan.
````

<!-- replace: docs/README_en.md -->
```

| Channel | Level | What it does | Needs |
|---|---|---|---|
| github | default | search repos, read a repo/README, read issues and PRs with comments | nothing |
| youtube | default | video info, search, subtitles, speech-to-text | nothing; speech-to-text needs a Groq or OpenAI key |
| web | default | web search, page reading (fallback) | nothing |
| hackernews | default | search stories and comments (Show HN, Ask HN), the front page, a story with its comment tree (Algolia API) | nothing |
```

```

| Channel | Level | What it does | Needs |
|---|---|---|---|
| github | default | search repos and code, read a repo/README, read issues and PRs with comments | nothing; `code` needs a login (gh or a token) |
| youtube | default | video info, search, subtitles, speech-to-text | nothing; speech-to-text needs a Groq or OpenAI key |
| web | default | web search, page reading (fallback) | nothing |
| hackernews | default | search stories and comments (Show HN, Ask HN), the front page, a story with its comment tree (Algolia API) | nothing |
```

<!-- replace: docs/README_en.md -->
````
agent-reach infoq read https://www.infoq.com/news/2026/12/groundcover-investigations/ --text
agent-reach packagehealth vulns requests --version 2.19.0 --text
agent-reach packagehealth vulns lodash --ecosystem npm --version 4.17.20 --text
```

An empty `packagehealth` result means OSV knows no advisory (or the package name is wrong), not that the package is safe.
````

````
agent-reach infoq read https://www.infoq.com/news/2026/12/groundcover-investigations/ --text
agent-reach packagehealth vulns requests --version 2.19.0 --text
agent-reach packagehealth vulns lodash --ecosystem npm --version 4.17.20 --text
agent-reach github code "class AsyncClient" --repo encode/httpx --lang Python --text
```

An empty `packagehealth` result means OSV knows no advisory (or the package name is wrong), not that the package is safe.
````

<!-- replace: llms.txt -->
```text

## Channels

- default: web, youtube, github, hackernews, packagehealth, news, factcheck, infostud, startit, joberty, helloworld, startutfunds, nekretnine, struja, kurs, vreme, opendata (web is a fallback when the agent's own search/fetch fails; news covers 17 outlets (N1 Info, RTS, Danas, Nova.rs, Vreme, Radio Slobodna Evropa, BIRN, Politika, Blic, B92, Nedeljnik, KRIK, CINS, Cenzolovka, Radar, Netokracija, Bizlife) with a `source` filter on `latest` that takes one outlet, a group (istrazivacko, biznis) or a comma list; factcheck covers Raskrikavanje and Istinomer as a verification channel; infostud covers Serbian job listings; startit covers Startit Poslovi IT jobs with rad=remote/hibrid/onsite and seniority filters; joberty covers Joberty IT jobs through its public JSON API, including location=Remote (Serbia); helloworld covers HelloWorld.rs IT jobs plus published salary statistics per role (`wage`); startutfunds covers Serbian startup funding — official Innovation Fund (FID) programs with amounts and eligibility, plus scoped web search of funding sources; nekretnine covers Serbian real estate — 4zida.rs, CityExpert and nekretnine.rs listings with prices, and a `watch` action that returns only listings not seen by the previous run (new-listing alerts); struja covers EPS Distribucija planned power outages for Belgrade, Novi Sad, Kragujevac, Niš and Kraljevo, today to +3 days, with `latest` by region/day and `search` by street in Latin or Cyrillic; kurs covers the official National Bank of Serbia exchange rates — middle, foreign-currency and cash lists for any day up to today, and `convert` between dinars and other currencies, with kurs.resenje.org as fallback; vreme covers the weather — an Open-Meteo forecast and European air-quality index for any place in Latin, Cyrillic or lat,lon (free API for non-commercial use, CC BY 4.0), and the official RHMZ warnings for Serbia's eleven regions through Meteoalarm; opendata covers data.gov.rs, the Serbian open data portal — dataset search in Latin or Cyrillic (a Latin query also runs in Cyrillic, because the portal indexes Cyrillic) and `read` for a dataset's resource download links; hackernews covers Hacker News through the public Algolia API — story/comment/Show HN/Ask HN search, the front page (`top`) and a story with its comment tree; infoq covers InfoQ software news through its public RSS feed — the latest articles with a topic filter (`--topic`, a substring of the free-form tags) and single-article reads (`read`); packagehealth covers known vulnerabilities from OSV.dev — advisories for a package or one version with the versions that fix them, PyPI by default plus npm, Go, crates.io, Maven and others; an empty result is not proof that a package is safe)
- optional: reddit, linkedin
- experimental: twitter, facebook, instagram, polovniautomobili (Serbian used-car classifieds, read through Jina Reader), kupujemprodajem (Serbian classifieds, server-rendered search JSON; personal low-rate use — the site's robots.txt bans AI crawlers), tiktokcharts (TikTok trending songs top-10 chart from tokchart.com, public site, no login)

```

```text

## Channels

- default: web, youtube, github (repository search and reads, plus `code` search that needs a login and allows 10 requests per minute), hackernews, packagehealth, news, factcheck, infostud, startit, joberty, helloworld, startutfunds, nekretnine, struja, kurs, vreme, opendata (web is a fallback when the agent's own search/fetch fails; news covers 17 outlets (N1 Info, RTS, Danas, Nova.rs, Vreme, Radio Slobodna Evropa, BIRN, Politika, Blic, B92, Nedeljnik, KRIK, CINS, Cenzolovka, Radar, Netokracija, Bizlife) with a `source` filter on `latest` that takes one outlet, a group (istrazivacko, biznis) or a comma list; factcheck covers Raskrikavanje and Istinomer as a verification channel; infostud covers Serbian job listings; startit covers Startit Poslovi IT jobs with rad=remote/hibrid/onsite and seniority filters; joberty covers Joberty IT jobs through its public JSON API, including location=Remote (Serbia); helloworld covers HelloWorld.rs IT jobs plus published salary statistics per role (`wage`); startutfunds covers Serbian startup funding — official Innovation Fund (FID) programs with amounts and eligibility, plus scoped web search of funding sources; nekretnine covers Serbian real estate — 4zida.rs, CityExpert and nekretnine.rs listings with prices, and a `watch` action that returns only listings not seen by the previous run (new-listing alerts); struja covers EPS Distribucija planned power outages for Belgrade, Novi Sad, Kragujevac, Niš and Kraljevo, today to +3 days, with `latest` by region/day and `search` by street in Latin or Cyrillic; kurs covers the official National Bank of Serbia exchange rates — middle, foreign-currency and cash lists for any day up to today, and `convert` between dinars and other currencies, with kurs.resenje.org as fallback; vreme covers the weather — an Open-Meteo forecast and European air-quality index for any place in Latin, Cyrillic or lat,lon (free API for non-commercial use, CC BY 4.0), and the official RHMZ warnings for Serbia's eleven regions through Meteoalarm; opendata covers data.gov.rs, the Serbian open data portal — dataset search in Latin or Cyrillic (a Latin query also runs in Cyrillic, because the portal indexes Cyrillic) and `read` for a dataset's resource download links; hackernews covers Hacker News through the public Algolia API — story/comment/Show HN/Ask HN search, the front page (`top`) and a story with its comment tree; infoq covers InfoQ software news through its public RSS feed — the latest articles with a topic filter (`--topic`, a substring of the free-form tags) and single-article reads (`read`); packagehealth covers known vulnerabilities from OSV.dev — advisories for a package or one version with the versions that fix them, PyPI by default plus npm, Go, crates.io, Maven and others; an empty result is not proof that a package is safe)
- optional: reddit, linkedin
- experimental: twitter, facebook, instagram, polovniautomobili (Serbian used-car classifieds, read through Jina Reader), kupujemprodajem (Serbian classifieds, server-rendered search JSON; personal low-rate use — the site's robots.txt bans AI crawlers), tiktokcharts (TikTok trending songs top-10 chart from tokchart.com, public site, no login)

```

<!-- replace: CHANGELOG.md -->
```
- README ima „Brzi početak“ na vrhu, a tutorijali koriste `--text` umesto `jq`.
- Novi svetski kanali: `hackernews` (pretraga priča i komentara, naslovna strana, priča sa komentarima, preko javnog Algolia API-ja) i `packagehealth` (poznate ranjivosti paketa ili verzije iz OSV.dev, sa verzijama koje ih ispravljaju; PyPI, npm, Go, crates.io, Maven…). Stack Overflow, recenzije iz App Store-a i deps.dev su izostavljeni jer ih robots.txt zabranjuje.
- Novi svetski kanal `infoq`: najnoviji članci InfoQ-a iz javnog RSS feeda, sa opcionalnim filterom teme (`--topic` traži deo slobodne oznake), i čitanje jednog članka.

English:

```

```
- README ima „Brzi početak“ na vrhu, a tutorijali koriste `--text` umesto `jq`.
- Novi svetski kanali: `hackernews` (pretraga priča i komentara, naslovna strana, priča sa komentarima, preko javnog Algolia API-ja) i `packagehealth` (poznate ranjivosti paketa ili verzije iz OSV.dev, sa verzijama koje ih ispravljaju; PyPI, npm, Go, crates.io, Maven…). Stack Overflow, recenzije iz App Store-a i deps.dev su izostavljeni jer ih robots.txt zabranjuje.
- Novi svetski kanal `infoq`: najnoviji članci InfoQ-a iz javnog RSS feeda, sa opcionalnim filterom teme (`--topic` traži deo slobodne oznake), i čitanje jednog članka.
- `github code` traži tekst u fajlovima na GitHub-u, sa opcionalnim filterom jezika (`--lang`) i repozitorijuma (`--repo`); traži prijavu (gh ili token) i dozvoljava 10 zahteva u minuti, a bez prijave vraća `NEED_SETUP` sa uputstvom.

English:

```

<!-- replace: CHANGELOG.md -->
```
- Both READMEs open with a quick start, and the tutorials use `--text` instead of `jq`.
- New global channels: `hackernews` (story and comment search, the front page and a story with its comments, through the public Algolia API) and `packagehealth` (known vulnerabilities of a package or version from OSV.dev, with the versions that fix them; PyPI, npm, Go, crates.io, Maven…). Stack Overflow, App Store reviews and deps.dev are left out because their robots.txt disallows them.
- A new global channel `infoq`: the latest InfoQ articles from its public RSS feed, with an optional topic filter (`--topic` matches part of a free-form tag), and single-article reads.

---

```

```
- Both READMEs open with a quick start, and the tutorials use `--text` instead of `jq`.
- New global channels: `hackernews` (story and comment search, the front page and a story with its comments, through the public Algolia API) and `packagehealth` (known vulnerabilities of a package or version from OSV.dev, with the versions that fix them; PyPI, npm, Go, crates.io, Maven…). Stack Overflow, App Store reviews and deps.dev are left out because their robots.txt disallows them.
- A new global channel `infoq`: the latest InfoQ articles from its public RSS feed, with an optional topic filter (`--topic` matches part of a free-form tag), and single-article reads.
- `github code` searches text in files on GitHub, with an optional language (`--lang`) and repository (`--repo`) filter; it needs a login (gh or a token) and allows 10 requests per minute, and without a login it returns `NEED_SETUP` with guidance.

---

```

<!-- replace: docs/tutorials.md -->
```
| „Šta se na Hacker News-u priča o Postgres backup-u?“ | `agent-reach hackernews search "postgres backup"` |
| „Ima li poznatih ranjivosti u requests 2.19.0?“ | `agent-reach packagehealth vulns requests --version 2.19.0` |
| „Šta ima novo o Javi na InfoQ-u?“ | `agent-reach infoq latest --topic Java` |

Saveti za bolje odgovore:

```

```
| „Šta se na Hacker News-u priča o Postgres backup-u?“ | `agent-reach hackernews search "postgres backup"` |
| „Ima li poznatih ranjivosti u requests 2.19.0?“ | `agent-reach packagehealth vulns requests --version 2.19.0` |
| „Šta ima novo o Javi na InfoQ-u?“ | `agent-reach infoq latest --topic Java` |
| „Gde je httpx definisao AsyncClient?“ | `agent-reach github code "class AsyncClient" --repo encode/httpx` |

Saveti za bolje odgovore:

```

<!-- replace: docs/tutorials_en.md -->
```
| "What does Hacker News say about Postgres backups?" | `agent-reach hackernews search "postgres backup"` |
| "Are there known vulnerabilities in requests 2.19.0?" | `agent-reach packagehealth vulns requests --version 2.19.0` |
| "What is new about Java on InfoQ?" | `agent-reach infoq latest --topic Java` |

Tips for better answers:

```

```
| "What does Hacker News say about Postgres backups?" | `agent-reach hackernews search "postgres backup"` |
| "Are there known vulnerabilities in requests 2.19.0?" | `agent-reach packagehealth vulns requests --version 2.19.0` |
| "What is new about Java on InfoQ?" | `agent-reach infoq latest --topic Java` |
| "Where does httpx define AsyncClient?" | `agent-reach github code "class AsyncClient" --repo encode/httpx` |

Tips for better answers:

```

<!-- replace: agent_reach/channels/github.py -->
```python
# -*- coding: utf-8 -*-
"""GitHub — repositories, issues and PRs via gh CLI, falling back to the REST API."""

from __future__ import annotations

import json
import os
import re
import urllib.error
from urllib.parse import urlencode

from agent_reach.runtime.result import (
```

```python
# -*- coding: utf-8 -*-
"""GitHub — repositories, code, issues and PRs via gh CLI, falling back to the REST API."""

from __future__ import annotations

import html
import json
import os
import re
import urllib.error
from typing import Optional
from urllib.parse import urlencode

from agent_reach.runtime.result import (
```

<!-- replace: agent_reach/channels/github.py -->
```python
    r"(?:/(?:issues|pull)/(\d+))?/?(?:[?#].*)?$"
)
_README_MAX_CHARS = 50_000

_GH_READ_ONLY_ENV = {
    # gh 2.92 creates ~/.local/state/gh/device-id even for `--version` unless
```

```python
    r"(?:/(?:issues|pull)/(\d+))?/?(?:[?#].*)?$"
)
_README_MAX_CHARS = 50_000
#: Code search returns highlighted fragments only with this Accept header.
_CODE_ACCEPT = "application/vnd.github.text-match+json"
#: Code search has no anonymous access and a bucket of its own: 10 requests per
#: minute, separate from the core limit (checked 2026-12-21).
_CODE_NEEDS_AUTH = "GitHub code search needs a login: gh, or a token for the REST API"
_CODE_LIMIT = "GitHub code search allows 10 requests per minute; wait a minute before retrying"
_CODE_HINT = ("Ask the user to run `gh auth login` or set GH_TOKEN; never log in for them. "
              "Repository and issue reads keep working without a login.")
_EM_RE = re.compile(r"</?em>")
_FRAGMENT_MAX_CHARS = 500

_GH_READ_ONLY_ENV = {
    # gh 2.92 creates ~/.local/state/gh/device-id even for `--version` unless
```

<!-- replace: agent_reach/channels/github.py -->
```python
        raise


def _repo_item(repo: dict, readme: str | None = None) -> dict:
    return make_item(
        title=repo.get("full_name"),
```

```python
        raise


def _gh_code_get(path: str, timeout: float) -> bytes:
    """Code search through gh: a rejected login is a setup problem, the limit is the search's own."""
    try:
        return _gh_get(path, timeout, accept=_CODE_ACCEPT)
    except CommandFailed as exc:
        if "http 401" in exc.stderr.lower():
            raise ReachError(NEED_SETUP, _CODE_NEEDS_AUTH, hint=_CODE_HINT) from None
        raise
    except ReachError as exc:
        # A logged-out gh and a rejected token are the same thing for code search.
        if exc.code == NEED_SETUP:
            raise ReachError(NEED_SETUP, _CODE_NEEDS_AUTH, hint=_CODE_HINT) from None
        if exc.code == RATE_LIMITED:
            raise ReachError(RATE_LIMITED, _CODE_LIMIT) from None
        raise


def _api_code_get(path: str, timeout: float) -> bytes:
    """Code search through the REST API: 401 means no token, not a broken upstream."""
    try:
        return _api_get(path, timeout, accept=_CODE_ACCEPT)
    except urllib.error.HTTPError as exc:
        if exc.code == 401:
            raise ReachError(NEED_SETUP, _CODE_NEEDS_AUTH, hint=_CODE_HINT) from None
        raise
    except ReachError as exc:
        if exc.code == RATE_LIMITED:
            raise ReachError(RATE_LIMITED, _CODE_LIMIT) from None
        raise


def _code_item(hit: dict) -> dict:
    """One file hit: where it is, plus the highlighted fragments as plain text."""
    repository = hit.get("repository") or {}
    full_name = repository.get("full_name")
    path = str(hit.get("path") or "")
    fragments = []
    for match in hit.get("text_matches") or []:
        if not isinstance(match, dict):
            continue
        fragment = " ".join(html.unescape(_EM_RE.sub("", str(match.get("fragment") or ""))).split())
        if fragment:
            fragments.append(fragment[:_FRAGMENT_MAX_CHARS])
    return make_item(
        title=f"{full_name}: {path}" if full_name else path or hit.get("name"),
        url=hit.get("html_url"),
        author=(repository.get("owner") or {}).get("login"),
        text="\n…\n".join(fragments) or None,
        raw={
            "repository": full_name,
            "path": path,
            "sha": hit.get("sha"),
            "score": hit.get("score"),
            "matches": len(fragments),
        },
    )


def _repo_item(repo: dict, readme: str | None = None) -> dict:
    return make_item(
        title=repo.get("full_name"),
```

<!-- replace: agent_reach/channels/github.py -->
```python
            ),
            (("gh", "_gh_search"), ("github-api", "_api_search")),
            live_test={"query": "yt-dlp", "limit": 2},
        ),
        Action(
            "read",
```

```python
            ),
            (("gh", "_gh_search"), ("github-api", "_api_search")),
            live_test={"query": "yt-dlp", "limit": 2},
        ),
        Action(
            "code",
            "Search code (needs a login: gh or a token; 10 requests per minute)",
            (
                Param("query", "text to find in files, e.g. AsyncClient timeout"),
                Param("lang", "language, e.g. Python, Go, Jupyter Notebook", required=False),
                Param("repo", "owner/repo to search in", required=False),
                Param("limit", "max results (default 10)", required=False, type=int, default=10),
            ),
            (("gh", "_gh_code"), ("github-api", "_api_code")),
            live_test={"query": "AsyncClient", "repo": "encode/httpx", "limit": 3},
        ),
        Action(
            "read",
```

<!-- replace: agent_reach/channels/github.py -->
```python
    def _api_search(self, *, query: str, limit: int, timeout: float) -> list:
        return self._search(_api_get, query, limit, timeout)

    def _gh_read(self, *, target: str, timeout: float) -> list:
        return self._read(_gh_get, target, timeout)

```

```python
    def _api_search(self, *, query: str, limit: int, timeout: float) -> list:
        return self._search(_api_get, query, limit, timeout)

    @staticmethod
    def _code(get, query: str, lang: Optional[str], repo: Optional[str], limit: int,
              timeout: float) -> list:
        text = str(query or "").strip()
        if not text:
            raise ReachError(BAD_INPUT, "query is required")
        terms = [text]
        if repo:
            owner, name, number = _parse_target(repo)
            if number is not None:
                raise ReachError(BAD_INPUT, "repo must be owner/repo")
            terms.append(f"repo:{owner}/{name}")
        language = str(lang or "").strip()
        if language:
            terms.append(f'language:"{language}"' if " " in language else f"language:{language}")
        search = " ".join(terms)
        path = "/search/code?" + urlencode({"q": search, "per_page": min(int(limit), 100)})
        hits = json.loads(get(path, timeout)).get("items")
        if not isinstance(hits, list):
            raise ReachError(UPSTREAM_BROKEN, "GitHub code search returned no items list")
        items = [_code_item(hit) for hit in hits if isinstance(hit, dict)]
        if not items:
            raise ReachError(NOT_FOUND, f"No GitHub code results for: {search}",
                             hint="Code search matches text in files; try fewer keywords, or "
                                  "drop --lang or --repo.")
        return items[:limit]

    def _gh_code(self, *, query: str, lang: Optional[str], repo: Optional[str], limit: int,
                 timeout: float) -> list:
        return self._code(_gh_code_get, query, lang, repo, limit, timeout)

    def _api_code(self, *, query: str, lang: Optional[str], repo: Optional[str], limit: int,
                  timeout: float) -> list:
        return self._code(_api_code_get, query, lang, repo, limit, timeout)

    def _gh_read(self, *, target: str, timeout: float) -> list:
        return self._read(_gh_get, target, timeout)

```


- [ ] **Step 4: run the gates and see them green**

```bash
.venv/bin/python -m pytest tests -q -p no:cacheprovider
.venv/bin/ruff check .
.venv/bin/mypy agent_reach
```

Expected: `1106 passed in 24.68s`, `All checks passed!`, `Success: no issues found in 62 source files`.

### Task 3: The poslodavac channel

**Files:** `tests/test_poslodavac_channel.py`  `agent_reach/channels/poslodavac.py`  `tests/test_i18n.py`  `tests/test_registry_order.py`  `agent_reach/channels/__init__.py`  `agent_reach/runtime/onboarding.py`  `agent_reach/skill/references/capabilities.md`  `agent_reach/skill/references/capabilities_en.md`  `agent_reach/skill/SKILL.md`  `agent_reach/skill/SKILL_en.md`  `README.md`  `docs/README_en.md`  `llms.txt`  `CHANGELOG.md`  `docs/tutorials.md`  `docs/tutorials_en.md`

`poslodavac` merges what HelloWorld.rs and Joberty publish about a company. HelloWorld.rs
serves ten review or interview cards per page, up to three pages, with the site's own section
titles mapped to English labels. Joberty's public JSON API resolves the company and answers
the two newest reviews of each of its six types (company, interview, culture, salary, product,
purpose), because older pages need a login. `reviews` splits the limit evenly over both sites,
or takes `--source`; `search` merges the company directories; `read` takes a company page from
either site. A company name is matched against Serbian offices first, because Joberty lists the
same company per country: a bare "Endava" means Endava Serbia, not the entry of the same name
abroad, and a site that has only a looser match does not know the company. The channel is
registered before `joberty` and `helloworld` because it owns only their company pages, so
`read <url>` routes a company page here and a job page there. Twenty-seven channels after
this task; the skill description loses a few words to stay under its 1024-character limit.

**Commit:** `feat: add the poslodavac channel`

- [ ] **Step 1: apply the tests of this task**

<!-- file: tests/test_poslodavac_channel.py -->
```python
# -*- coding: utf-8 -*-
"""Dedicated tests for the ``poslodavac`` channel (HelloWorld.rs HTML, Joberty JSON).

The fixtures copy the markup and JSON shapes of 2026-12-21; ``_fetch`` and
``_fetch_json`` are stubbed per URL. The live smoke test is
``agent-reach check poslodavac --text``.
"""

from urllib.parse import parse_qs, urlsplit

import pytest

from agent_reach.channels import ALL_CHANNELS, poslodavac
from agent_reach.channels.poslodavac import PoslodavacChannel
from agent_reach.runtime.cli import find_action
from agent_reach.runtime.dispatch import run_action
from agent_reach.runtime.result import BAD_INPUT, NOT_FOUND, UPSTREAM_BROKEN, ReachError

UTISCI = "https://www.helloworld.rs/kompanija/Endava/36/utisci"
JB_PAGE = "https://www.joberty.com/sr/it-company/37/endava-serbia/overview"


# ------------------------------------------------------------------ #
# HelloWorld.rs pages, in the site's own markup
# ------------------------------------------------------------------ #

def _tag(text, icon="thumbs-up"):
    return (f'\n<span class="tag lowercase w-auto tag-primary tag-sm  "\n    >\n'
            f'    <span class="">{text} </span>\n\n'
            f'            <span><i class="las la-{icon} text-md"></i></span>\n    </span>')


def _section(title, body):
    return (f'\n        <div class="pb-6">\n'
            f'            <h4 class="font-semibold text-md !leading-none pb-2">{title}</h4>\n'
            f'            {body}\n        </div>\n')


def _card(review_id, *, kind="Iskustvo", date="20.09.2026", tags=(), position="Mobile developer",
          facts="                Prethodno zaposlen/a na neodređeno 2-4 godine\n",
          facts_class="lowercase opacity-90 mt-2", sections=(), helpful=0):
    return f'''
    <div class="pb-6 relative">
        <div class="card hover:opacity-100 relative p-0" >
            <div class="bg-blue-800 text-white inline-flex">
        <div class="text-xs flex items-center gap-2">
                                    <span class=" inline-flex text-xs font-medium uppercase tracking-wider text-center ">{kind}</span>
        </div>
    </div>

            <div class="p-6">
            <div style="color:gray" class="pb-6 md:flex md:items-center gap-2">
            <div class="flex items-center">
                <i class="las la-calendar text-xl"></i>
                <span class="text-sm">{date}</span>
            </div>
                    </div>
        <div class="pb-6">
{"".join(tags)}                </div>

        <div class="pb-6">
        <h3 class="font-semibold text-xl !leading-none">{position}</h3>
                    <div class="flex flex-wrap text-xs leading-relaxed md:leading-none {facts_class}">
                {facts}
            </div>
        </div>
{"".join(sections)}
        <div class="flex items-center">
            <span class="text-sm">Korisno?</span>
            <button class="btn-icon __upvote" data-review-id="{review_id}">
                <i class="las la-thumbs-up text-xl "></i>
        </button>
            <span class="__review-helpful-count" data-id="{review_id}">{helpful}</span>
        </div>
            </div>
        </div>
    </div>
    '''


REVIEW = _card(
    "722776", tags=(_tag("5", "star"), _tag("Preporučuje")), helpful=3,
    sections=(
        _section("Pozitivno", '<p class="text-sm">Super kolege i timovi.\nOvo zavisi od projekta.</p>'),
        _section("Zamerke", "<p>Spare povišice.</p>"),
        _section("Tehnologije", '<div class="flex"><span class="tag tag-xs"><span class="">iOS </span></span>\n'
                                '<span class="tag tag-xs"><span class="">Ionic </span></span></div>'),
    ),
)
INTERVIEW = _card(
    "319220", kind="Intervju", date="26.11.2025", position="BE developer",
    tags=(_tag("Pozitivno iskustvo"),),
    facts='\n<p class="after:content-[\'·\']">Bez ponude za posao</p>\n'
          '<p class="after:content-[\'·\']">Intervju srednje težine</p>\n',
    facts_class="lowercase mt-2 opacity-75",
    sections=(_section("Kako je izgledao proces", '<div class="text-sm">Dobio sam preporuku iz iste firme.</div>'),),
)
NO_RATING = _card("719034", date="07.10.2025", position="QA Engineer", helpful=1)
ARCHIVED = _card(
    "591021", kind="Arhiva | Iskustvo", date="04.12.2023", tags=(_tag("4", "star"), _tag("Ne preporučuje")),
    position="Senior Development Lead", helpful=17,
    sections=(_section("Odgovor kompanije", "<p>Hvala na iskrenom utisku.</p>"),),
)


def _page(*cards):
    return ('<html><head><meta property="og:title" content="Endava - Iskustva o radu i sa intervjua | HelloWorld.rs">'
            '</head><body><div class="premium-section"><div class="__insider-reviews">'
            + "".join(cards) + '<div class="__pagination"></div></div></body></html>')


def _company_card(slug, company_id, name, rating, count):
    return f'''
                        <script>
                    gaEventData.companyList_{company_id} = {{"hw_company_name":"{name}"}};
                        </script>
<div class="relative bg-white dark:bg-gray-800 rounded-lg shadow-md overflow-hidden">
    <div class="relative flex flex-col items-center gap-6 pt-6 pb-4 h-full">
        <a href="/kompanija/{slug}/{company_id}" class="absolute inset-0"></a>
        <div class="relative w-24 h-24 dark:bg-white dark:rounded dark:p-2">
                        <a data-company-id="{company_id}" class="__ga4_company_card_logo block hover:opacity-75" href="/kompanija/{slug}/{company_id}">
                <div class="relative bg-cover bg-center h-[96px] lazy" data-bg="/public/files/_thumbnail/company/{company_id}/100x100/thumb.png"></div>
                                                </a>
        </div>
        <div class="flex flex-col items-center flex-grow gap-2">
                        <div class="text-blue-800 text-sm flex items-center gap-2 ">
                <div id="{company_id}" class="space-y-2">
    <div class="flex items-center gap-2">
                    <div class="bg-gray-500 inline-flex items-center justify-center gap-1 pl-3 pr-2.5 py-1.5 rounded-full">
                <span class="text-sm text-white leading-none">{rating}</span>
                <i class="las la-star text-lg text-yellow-500 !leading-none"></i>
            </div>
        </div>
</div>            </div>
            <a href="/kompanija/{slug}/{company_id}" data-company-id="{company_id}" class="__ga4_company_card_title block">
                <h3 class="text-center px-8 font-medium leading-normal hover:opacity-75">{name}</h3>
            </a>
        </div>
        <div class="relative flex flex-col items-center gap-4">
            <div>
                                                    <a href="#" class="btn __login-company-follow">Prati</a>
                                            </div>
            <div class="flex min-h-[50px]">
                                                    <a href="/kompanija/{slug}/{company_id}/utisci" data-company-id="{company_id}" class="__ga4_company_card_reviews flex flex-col items-center gap-1 px-4 py-2 hover:opacity-75">
                        <span class="inline-flex leading-none font-medium">{count}</span>
                        <span class="text-sm font-medium opacity-50">Iskustva</span>
                    </a>
            </div>
        </div>
    </div>
</div>'''


def _search_page(*cards):
    return ('<html><body><div class="grid __results-holder">' + "".join(cards) +
            '<div class="__pagination"></div></div></body></html>')


# ------------------------------------------------------------------ #
# Joberty JSON
# ------------------------------------------------------------------ #

def _jb_company(company_id, name, url_name, rate, count, city="Belgrade (Serbia)", offices=("Belgrade (Serbia)",)):
    return {"id": company_id, "name": name, "rate": rate, "reviewCount": count, "companyUrlName": url_name,
            "industry": "Software Outsourcing", "city": city, "offices": list(offices), "employeeNumber": "501-1000",
            "website": "https://www.endava.com/", "logo": "<png>", "coverImage": "<jpg>"}


def _jb_review(review_id, position, rate, created=1659095900551, **extra):
    return {"id": review_id, "workPosition": position, "engagement": "Full-time", "employee": "FORMER",
            "year": 2022, "title": "Drzavni posao", "prosText": "- Pozitivna atmosfera",
            "consText": "- Menadzment", "rate": rate, "created": created, "useful": 6,
            "companyId": 37, "companyName": "Endava Serbia", "editable": False,
            "location": "Belgrade (Serbia)", "trusted": False, **extra}


def _jb_interview(review_id, position, **extra):
    return {"id": review_id, "workPosition": position, "year": 2025, "title": "Najbolje iskustvo",
            "hrInterview": "Kratak razgovor sa HR-om.", "technicalInterview": "Dva seniora, zadaci iz Jave.",
            "interviewDuration": 2, "jobOffer": "ACCEPTED", "rate": 5.0, "created": 1747997890855,
            "useful": 2, "companyResponse": "Hvala ti na podeljenom iskustvu.", "companyId": 37,
            "companyName": "Endava Serbia", "interviewDifficultyLevel": "EASY",
            "location": "Belgrade (Serbia)", "questions": ["Šta je DI?", {"not": "a string"}],
            "trusted": False, **extra}


def _jb_culture(review_id, position, rate, **extra):
    return {"id": review_id, "workPosition": position, "engagement": "Full-time", "employee": "CURRENT",
            "year": 0, "title": "Dobri ljudi", "prosText": "Trude se da podstiču učenje.",
            "consText": "Korisnik nije naveo loše strane kompanije.", "rate": rate,
            "created": 1700683352693, "companyId": 37, "companyName": "Endava Serbia",
            "location": "Belgrade (Serbia)", "advice": "Nastavite tako.", "workLocation": "REMOTE",
            "trusted": False, **extra}


def _jb_salary(review_id, position, salary, **extra):
    return {"id": review_id, "workPosition": position, "engagement": "Full-time", "employee": "CURRENT",
            "year": 0, "title": "Solidno", "prosText": "Fleksibilno radno vreme.", "consText": "Stagnacija.",
            "salary": salary, "salaryFair": "NO", "cashBonus": 0.0, "rate": 3.0,
            "created": 1773652105172, "companyId": 37, "companyName": "Endava Serbia",
            "location": "Belgrade (Serbia)", "benefits": ["HEALTH", "WORK_FROM_HOME"],
            "programLanguage": "Java", "yearOfExperience": "4-6", "trusted": False, "currency": "EUR",
            "salaryType": "NET", **extra}


COMPANIES = [
    # The same company is listed once per country on Joberty; "Endava" alone is not the Serbian one.
    _jb_company(9000, "Endava", "endava", 3.6, 67, "Berlin (Germany)", ("Skopje (North Macedonia)",)),
    _jb_company(37, "Endava Serbia", "endava-serbia", 4.3, 276),
    _jb_company(4527, "Endava Croatia (ex FIVE)", "endava-croatia-(ex-five)", 3.9, 96, "Zagreb (Croatia)", ()),
    _jb_company(7738, "Endava Romania", "endava-romania", 4.0, 236, "Bucharest (Romania)", ()),
]
REVIEWS = {
    "COMPANY_REVIEW": [_jb_review(11, "Junior Developer", 2.8), _jb_review(12, "QA Engineer", 4.0)],
    "INTERVIEW_REVIEW": [_jb_interview(71, "Internship Software Developer"),
                         _jb_interview(72, "Internship Test Engineer", jobOffer="NO_OFFER",
                                       interviewDifficultyLevel="HARD")],
    "CULTURE_TEAM_REVIEW": [_jb_culture(81, "Backend Developer", 5.0),
                            _jb_culture(82, "Frontend Developer", 2.8)],
    "SALARY_REVIEW": [_jb_salary(91, "Software Engineer", 1650.0)],
}


def _site(hw_search=None, hw_pages=None, jb_companies=None, jb_reviews=None):
    """Stand-ins for both fetchers: answers by URL and records every request."""
    calls = []

    def fetch(url, timeout):
        calls.append(("html", url))
        if "/kompanije?" in url:
            if isinstance(hw_search, Exception):
                raise hw_search
            return hw_search if hw_search is not None else _search_page()
        if isinstance(hw_pages, Exception):
            raise hw_pages
        offset = url.rsplit("/", 1)[-1]
        return (hw_pages or {})[offset if offset.isdigit() else "0"]

    def fetch_json(url, timeout):
        calls.append(("json", url))
        if "/companies/all?" in url:
            if isinstance(jb_companies, Exception):
                raise jb_companies
            rows = COMPANIES if jb_companies is None else jb_companies
            return {"totalPage": 1, "totalElements": len(rows), "items": rows}
        if isinstance(jb_reviews, Exception):
            raise jb_reviews
        # One request per review type; a type nobody reviewed answers an empty list.
        rows = REVIEWS if jb_reviews is None else jb_reviews
        found = rows.get(parse_qs(urlsplit(url).query)["reviewType"][0], [])
        if isinstance(found, Exception):
            raise found
        return {"totalPage": 1, "totalElements": len(found), "items": found}

    return fetch, fetch_json, calls


def _patch(monkeypatch, site):
    fetch, fetch_json, calls = site
    monkeypatch.setattr(poslodavac, "_fetch", fetch)
    monkeypatch.setattr(poslodavac, "_fetch_json", fetch_json)
    return calls


BOTH = dict(hw_search=_search_page(_company_card("Endava", 36, "Endava", "3.1", 132)),
            hw_pages={"0": _page(REVIEW, INTERVIEW, NO_RATING, ARCHIVED)})


# ------------------------------------------------------------------ #
# reviews
# ------------------------------------------------------------------ #

def test_reviews_merges_both_sites_and_splits_the_limit(monkeypatch):
    calls = _patch(monkeypatch, _site(**BOTH))
    out = run_action(PoslodavacChannel(), "reviews", {"company": " Endava "})
    assert out["ok"] is True and out["backend"] == "helloworld+joberty"
    # Half the limit each: one HelloWorld page, then Joberty type by type (two reviews each).
    assert [item["raw"]["source"] for item in out["items"]] == ["helloworld"] * 4 + ["joberty"] * 5
    assert calls == [
        ("html", "https://www.helloworld.rs/kompanije?q=Endava"),
        ("html", UTISCI),
        ("json", "https://backend.joberty.com/api/v1/companies/all?search=Endava&page=0&pageSize=5"),
        ("json", "https://backend.joberty.com/api/v1/companies/37/reviews?reviewType=COMPANY_REVIEW&page=0&p=2&l=ALL"),
        ("json", "https://backend.joberty.com/api/v1/companies/37/reviews?reviewType=INTERVIEW_REVIEW&page=0&p=2&l=ALL"),
        ("json", "https://backend.joberty.com/api/v1/companies/37/reviews?reviewType=CULTURE_TEAM_REVIEW&page=0&p=2&l=ALL"),
    ]
    assert [item["raw"]["id"] for item in out["items"]] == ["722776", "319220", "719034", "591021",
                                                            11, 12, 71, 72, 81]


def test_source_keeps_one_site(monkeypatch):
    calls = _patch(monkeypatch, _site(**BOTH))
    only_joberty = run_action(PoslodavacChannel(), "reviews", {"company": "Endava", "source": "joberty", "limit": 4})
    assert only_joberty["ok"] and [item["raw"]["id"] for item in only_joberty["items"]] == [11, 12, 71, 72]
    assert all(kind == "json" for kind, _ in calls)
    assert len(calls) == 3  # the company lookup and two review types
    calls.clear()
    only_helloworld = run_action(PoslodavacChannel(), "reviews", {"company": "Endava", "source": "HELLOWORLD"})
    assert only_helloworld["ok"] and len(only_helloworld["items"]) == 4
    assert calls == [("html", "https://www.helloworld.rs/kompanije?q=Endava"), ("html", UTISCI)]


def test_a_company_only_one_site_knows_is_still_answered(monkeypatch):
    calls = _patch(monkeypatch, _site(**{**BOTH, "hw_search": _search_page()}))
    out = run_action(PoslodavacChannel(), "reviews", {"company": "Endava"})
    assert out["ok"] and {item["raw"]["source"] for item in out["items"]} == {"joberty"}
    assert len(out["items"]) == 5 and UTISCI not in [url for _, url in calls]
    calls = _patch(monkeypatch, _site(**{**BOTH, "jb_companies": []}))
    out = run_action(PoslodavacChannel(), "reviews", {"company": "Endava"})
    assert out["ok"] and {item["raw"]["source"] for item in out["items"]} == {"helloworld"}
    calls = _patch(monkeypatch, _site(hw_search=_search_page(), jb_companies=[]))
    out = run_action(PoslodavacChannel(), "reviews", {"company": "Nobody"})
    assert out["error"]["code"] == NOT_FOUND and "spells it" in out["error"]["hint"]
    assert [url for kind, url in calls] == ["https://www.helloworld.rs/kompanije?q=Nobody",
                                            "https://backend.joberty.com/api/v1/companies/all?search=Nobody&page=0&pageSize=5"]
    # A site that only has companies with a vaguely similar name does not know it either.
    calls = _patch(monkeypatch, _site(hw_search=_search_page(), jb_companies=COMPANIES[1:]))
    out = run_action(PoslodavacChannel(), "reviews", {"company": "Nobody"})
    assert out["error"]["code"] == NOT_FOUND
    assert not [url for kind, url in calls if "/reviews?" in url]


def test_one_site_failing_does_not_hide_the_other(monkeypatch):
    _patch(monkeypatch, _site(**{**BOTH, "hw_search": ReachError(UPSTREAM_BROKEN, "HTTP 500")}))
    out = run_action(PoslodavacChannel(), "reviews", {"company": "Endava"}, only_backend="helloworld+joberty")
    assert out["ok"] and {item["raw"]["source"] for item in out["items"]} == {"joberty"}
    _patch(monkeypatch, _site(hw_search=ReachError(UPSTREAM_BROKEN, "HTTP 500"), hw_pages=None,
                              jb_companies=ReachError(UPSTREAM_BROKEN, "HTTP 502")))
    out = run_action(PoslodavacChannel(), "reviews", {"company": "Endava"},
                     only_backend="helloworld+joberty")
    # When nothing came back, the real failure is reported, not a missing company.
    assert out["error"]["code"] == UPSTREAM_BROKEN and out["error"]["message"] == "HTTP 500"
    _patch(monkeypatch, _site(jb_companies=ReachError(UPSTREAM_BROKEN, "HTTP 502")))
    out = run_action(PoslodavacChannel(), "reviews", {"company": "Endava", "source": "joberty"},
                     only_backend="helloworld+joberty")
    assert out["error"]["code"] == UPSTREAM_BROKEN and out["error"]["message"] == "HTTP 502"


def test_helloworld_review_and_interview_cards(monkeypatch):
    _patch(monkeypatch, _site(**BOTH))
    items = run_action(PoslodavacChannel(), "reviews", {"company": "Endava", "source": "helloworld"})["items"]
    review, interview, plain, archived = items
    assert review == {
        "title": "Endava — Mobile developer (5/5)", "url": UTISCI, "author": None,
        "published_at": "2026-09-20",
        "text": "Review · Prethodno zaposlen/a na neodređeno 2-4 godine\nRating: 5/5\nRecommends: yes\n"
                "Pros: Super kolege i timovi.\nOvo zavisi od projekta.\nCons: Spare povišice.\n"
                "Technologies: iOS Ionic",
        "raw": {"source": "helloworld", "id": "722776", "company": "Endava", "kind": "review",
                "archived": None, "rating": 5.0, "scale": 5, "recommends": True, "impression": None,
                "position": "Mobile developer",
                "employment": "Prethodno zaposlen/a na neodređeno 2-4 godine", "helpful": 3,
                "technologies": "iOS Ionic"},
    }
    assert interview["title"] == "Endava — BE developer (interview)"
    assert interview["text"] == ("Interview · Bez ponude za posao · Intervju srednje težine\n"
                                 "Impression: Pozitivno iskustvo\n"
                                 "Interview process: Dobio sam preporuku iz iste firme.")
    assert interview["raw"]["kind"] == "interview" and interview["raw"]["rating"] is None
    assert interview["raw"]["recommends"] is None and interview["raw"]["impression"] == "Pozitivno iskustvo"
    # A card without a rating still gets a recommendation-free line and a date.
    assert plain["title"] == "Endava — QA Engineer" and plain["published_at"] == "2025-10-07"
    assert plain["text"] == "Review · Prethodno zaposlen/a na neodređeno 2-4 godine"
    assert archived["title"] == "Endava — Senior Development Lead (4/5)"
    assert archived["raw"]["archived"] is True and archived["raw"]["recommends"] is False
    assert archived["raw"]["helpful"] == 17
    assert archived["text"].startswith("Review · archived · Prethodno zaposlen/a") and "\nCompany reply: Hvala na iskrenom utisku." in archived["text"]
    assert archived["published_at"] == "2023-12-04"


def test_helloworld_follows_the_offset_pages_up_to_three(monkeypatch):
    full = _page(*[_card(str(n), position=f"Role {n}") for n in range(10)])
    calls = _patch(monkeypatch, _site(**{**BOTH, "hw_pages": {"0": full, "10": full, "20": full}}))
    items = run_action(PoslodavacChannel(), "reviews",
                       {"company": "Endava", "source": "helloworld", "limit": 25})["items"]
    assert calls[1:] == [("html", UTISCI), ("html", UTISCI + "/10"), ("html", UTISCI + "/20")]
    assert len(items) == 25
    # A page that comes back short is the last one.
    calls = _patch(monkeypatch, _site(**{**BOTH, "hw_pages": {"0": full, "10": _page(REVIEW)}}))
    items = run_action(PoslodavacChannel(), "reviews",
                       {"company": "Endava", "source": "helloworld", "limit": 30})["items"]
    assert [url for _, url in calls] == ["https://www.helloworld.rs/kompanije?q=Endava", UTISCI, UTISCI + "/10"]
    assert len(items) == 11


def review_calls(calls):
    return [url for kind, url in calls if "/reviews?" in url]


def test_joberty_reads_the_two_newest_reviews_of_every_type(monkeypatch):
    calls = _patch(monkeypatch, _site(**BOTH))
    items = run_action(PoslodavacChannel(), "reviews", {"company": "Endava", "source": "joberty", "limit": 5})["items"]
    assert [item["raw"]["id"] for item in items] == [11, 12, 71, 72, 81]
    assert len(review_calls(calls)) == 3
    company, interview = items[0], items[2]
    assert company == {
        "title": "Endava Serbia — Junior Developer (2.8/5)", "url": JB_PAGE, "author": None,
        "published_at": "2022-07-29",
        "text": "Full-time · former employee · 2022 · Belgrade (Serbia)\nDrzavni posao\nRating: 2.8/5\n"
                "Pros: - Pozitivna atmosfera\nCons: - Menadzment",
        "raw": {"source": "joberty", "id": 11, "company": "Endava Serbia", "review_type": "company",
                "rating": 2.8, "scale": 5, "position": "Junior Developer", "employment": "FORMER",
                "location": "Belgrade (Serbia)", "helpful": 6, "verified": False},
    }
    assert interview["title"] == "Endava Serbia — Internship Software Developer (5/5) (interview)"
    assert interview["text"] == (
        "2025 · Belgrade (Serbia)\nNajbolje iskustvo\nRating: 5/5\n"
        "HR interview: Kratak razgovor sa HR-om.\nTechnical interview: Dva seniora, zadaci iz Jave.\n"
        "Company reply: Hvala ti na podeljenom iskustvu.\nDifficulty: easy\nOffer: accepted\n"
        "Questions: Šta je DI?")
    assert interview["raw"]["difficulty"] == "EASY" and interview["raw"]["offer"] == "ACCEPTED"
    assert interview["published_at"] == "2025-05-23"
    assert "Difficulty: hard" in items[3]["text"] and "Offer: no offer" in items[3]["text"]


def test_culture_and_salary_reviews_show_what_their_type_adds(monkeypatch):
    _patch(monkeypatch, _site(**BOTH))
    items = run_action(PoslodavacChannel(), "reviews",
                       {"company": "Endava", "source": "joberty", "limit": 9})["items"]
    culture, salary = items[4], items[6]
    assert culture["title"] == "Endava Serbia — Backend Developer (5/5)"
    assert culture["text"] == (
        "Full-time · current employee · Belgrade (Serbia)\nDobri ljudi\nRating: 5/5\n"
        "Pros: Trude se da podstiču učenje.\nCons: Korisnik nije naveo loše strane kompanije.\n"
        "Advice to management: Nastavite tako.\nWork location: remote")
    assert culture["raw"]["work_location"] == "REMOTE"
    assert salary["title"] == "Endava Serbia — Software Engineer (3/5)"
    assert salary["text"] == (
        "Full-time · current employee · Belgrade (Serbia)\nSolidno\nRating: 3/5\n"
        "Pros: Fleksibilno radno vreme.\nCons: Stagnacija.\nSalary: 1650 EUR (net)\nFair: no\n"
        "Experience: 4-6 years\nLanguage: Java\nBenefits: health, work from home")
    assert salary["raw"]["salary"] == 1650.0 and salary["raw"]["currency"] == "EUR"
    assert salary["raw"]["salary_type"] == "NET" and salary["raw"]["experience"] == "4-6"


def test_a_failing_or_repeated_review_type_does_not_lose_the_rest(monkeypatch):
    # A type that fails after others were read only adds nothing.
    calls = _patch(monkeypatch, _site(**{**BOTH, "jb_reviews": {
        **REVIEWS, "INTERVIEW_REVIEW": ReachError(UPSTREAM_BROKEN, "HTTP 502")}}))
    items = run_action(PoslodavacChannel(), "reviews", {"company": "Endava", "source": "joberty"})["items"]
    assert [item["raw"]["id"] for item in items] == [11, 12]
    assert len(review_calls(calls)) == 2
    # The first type failing is a real failure of the site.
    _patch(monkeypatch, _site(**{**BOTH, "jb_reviews": {
        **REVIEWS, "COMPANY_REVIEW": ReachError(UPSTREAM_BROKEN, "HTTP 502")}}))
    out = run_action(PoslodavacChannel(), "reviews", {"company": "Endava", "source": "joberty"},
                     only_backend="helloworld+joberty")
    assert out["error"]["code"] == UPSTREAM_BROKEN and out["error"]["message"] == "HTTP 502"
    # The same review listed under two types is shown once.
    again = _jb_interview(11, "Internship Software Developer")
    _patch(monkeypatch, _site(**{**BOTH, "jb_reviews": {**REVIEWS, "INTERVIEW_REVIEW": [again, _jb_interview(72, "X")]}}))
    items = run_action(PoslodavacChannel(), "reviews", {"company": "Endava", "source": "joberty", "limit": 4},
                       only_backend="helloworld+joberty")["items"]
    assert [item["raw"]["id"] for item in items] == [11, 12, 72, 81]


# ------------------------------------------------------------------ #
# search
# ------------------------------------------------------------------ #

def test_search_merges_both_sites_and_ranks_the_closest_companies_first(monkeypatch):
    calls = _patch(monkeypatch, _site(**BOTH))
    items = run_action(PoslodavacChannel(), "search", {"company": "endava serbia"})["items"]
    # Serbian entries first, then the closest name, then the most reviewed.
    assert [(item["raw"]["source"], item["raw"]["name"]) for item in items] == [
        ("joberty", "Endava Serbia"), ("helloworld", "Endava"), ("joberty", "Endava"),
        ("joberty", "Endava Romania"), ("joberty", "Endava Croatia (ex FIVE)"),
    ]
    assert calls[0] == ("html", "https://www.helloworld.rs/kompanije?q=endava+serbia")
    assert calls[1] == ("json", "https://backend.joberty.com/api/v1/companies/all?search=endava+serbia&page=0&pageSize=10")
    helloworld, joberty = items[1], items[0]
    assert helloworld["title"] == "Endava" and helloworld["text"] == "rating 3.1/5 | 132 reviews"
    assert helloworld["url"] == "https://www.helloworld.rs/kompanija/Endava/36"
    assert helloworld["raw"] == {"source": "helloworld", "name": "Endava", "id": "36", "slug": "Endava",
                                 "rating": 3.1, "reviews": 132, "reviews_url": UTISCI, "serbia": True}
    assert joberty["url"] == JB_PAGE
    assert joberty["text"] == ("rating 4.3/5 | 276 reviews | Software Outsourcing | Belgrade (Serbia) | "
                               "501-1000")
    assert joberty["raw"]["reviews"] == 276 and joberty["raw"]["employees"] == "501-1000"
    assert joberty["raw"]["serbia"] is True and items[2]["raw"]["serbia"] is False
    # A bare "Endava" means the Serbian company before Joberty's entry for the same name abroad.
    short = run_action(PoslodavacChannel(), "search", {"company": "Endava", "limit": 3})["items"]
    assert [(item["raw"]["source"], item["raw"]["name"]) for item in short] == [
        ("helloworld", "Endava"), ("joberty", "Endava Serbia"), ("joberty", "Endava")]


def test_reviews_of_a_bare_company_name_read_the_serbian_entry(monkeypatch):
    calls = _patch(monkeypatch, _site(**BOTH))
    run_action(PoslodavacChannel(), "reviews", {"company": "Endava", "source": "joberty", "limit": 2})
    assert all("/companies/37/reviews?" in url for url in review_calls(calls))


def test_search_reports_a_missing_company_and_survives_one_site_down(monkeypatch):
    _patch(monkeypatch, _site(hw_search=_search_page(), jb_companies=[]))
    out = run_action(PoslodavacChannel(), "search", {"company": "Nobody"})
    assert out["error"]["code"] == NOT_FOUND
    _patch(monkeypatch, _site(hw_search=ReachError(UPSTREAM_BROKEN, "HTTP 500")))
    out = run_action(PoslodavacChannel(), "search", {"company": "Endava"})
    assert out["ok"] and {item["raw"]["source"] for item in out["items"]} == {"joberty"}
    _patch(monkeypatch, _site(**{**BOTH, "jb_companies": ReachError(UPSTREAM_BROKEN, "HTTP 502")}))
    out = run_action(PoslodavacChannel(), "search", {"company": "Endava"})
    assert out["ok"] and {item["raw"]["source"] for item in out["items"]} == {"helloworld"}


# ------------------------------------------------------------------ #
# read
# ------------------------------------------------------------------ #

def test_read_helloworld_pages(monkeypatch):
    calls = _patch(monkeypatch, _site(**{**BOTH, "hw_pages": {"0": _page(REVIEW), "10": _page(ARCHIVED)}}))
    out = run_action(PoslodavacChannel(), "read", {"target": UTISCI + "?utm_source=x"})
    assert out["ok"] and out["backend"] == "sites"
    assert out["items"][0]["raw"]["company"] == "Endava" and out["items"][0]["url"] == UTISCI
    second = run_action(PoslodavacChannel(), "read", {"target": UTISCI + "/10"})["items"][0]
    assert second["raw"]["id"] == "591021" and second["url"] == UTISCI + "/10"
    # The company page has no reviews of its own; it answers with its first reviews page.
    calls.clear()
    first = run_action(PoslodavacChannel(), "read", {"target": "https://www.helloworld.rs/kompanija/Endava/36"})["items"][0]
    assert first["raw"]["id"] == "722776" and calls == [("html", UTISCI)]


def test_read_joberty_company_pages(monkeypatch):
    calls = _patch(monkeypatch, _site(**BOTH))
    items = run_action(PoslodavacChannel(), "read", {"target": JB_PAGE})["items"]
    assert [item["raw"]["id"] for item in items] == [11, 12, 71, 72, 81, 82, 91]
    assert {item["url"] for item in items} == {"https://www.joberty.com/sr/it-company/37"}
    # Every type is asked once, the two that nobody reviewed too.
    assert len(review_calls(calls)) == 6
    assert all(url.startswith("https://backend.joberty.com/api/v1/companies/37/reviews?")
               for _, url in calls)
    assert run_action(PoslodavacChannel(), "read", {"target": "https://www.joberty.com/sr/it-company/37/endava-serbia/interview"})["ok"]


def test_read_of_an_empty_or_changed_page(monkeypatch):
    _patch(monkeypatch, _site(hw_pages={"0": _page()}))
    out = run_action(PoslodavacChannel(), "read", {"target": UTISCI})
    assert out["error"]["code"] == NOT_FOUND
    # No reviews block means the markup changed: retryable, so the dispatcher can try the web route.
    _patch(monkeypatch, _site(hw_pages={"0": "<html><body>A new layout</body></html>"}))
    with pytest.raises(ReachError) as changed:
        PoslodavacChannel()._read(target=UTISCI, timeout=5)
    assert changed.value.code == UPSTREAM_BROKEN


@pytest.mark.parametrize("target", [
    "https://www.helloworld.rs/posao/Conversational-AI-Engineer/CREATEQ/768844",
    "https://www.helloworld.rs/iskustva-o-vasoj-kompaniji/",
    "https://www.helloworld.rs/kompanije?q=Endava",
    "https://www.joberty.com/sr/job/logifuture-rs-doo/information-security-engineer/84006",
    "https://example.com/kompanija/Endava/36/utisci",
    "not a url at all",
])
def test_read_rejects_everything_but_company_pages(target):
    with pytest.raises(ReachError) as refused:
        PoslodavacChannel()._read(target=target, timeout=5)
    assert refused.value.code == BAD_INPUT


@pytest.mark.parametrize(("url", "expected"), [
    (UTISCI, True), (UTISCI + "/10", True), ("https://www.helloworld.rs/kompanija/Endava/36", True),
    (JB_PAGE, True), ("https://www.joberty.com/en/it-company/37/endava-serbia/culture", True),
    ("https://www.helloworld.rs/posao/x/y/1", False),
    ("https://www.joberty.com/sr/job/a/b/1", False), ("https://www.helloworld.rs.evil.test/kompanija/a/1", False),
    ("https://example.com/", False),
])
def test_can_handle_only_company_pages(url, expected):
    assert PoslodavacChannel().can_handle(url) is expected


def test_read_of_a_company_page_is_routed_here_before_joberty_and_helloworld():
    readers = [channel for channel in ALL_CHANNELS if find_action(channel, "read")]
    for url in (UTISCI, JB_PAGE):
        assert next(channel for channel in readers if channel.can_handle(url)).name == "poslodavac"
    # Their own pages still reach the job channels.
    jobs = "https://www.joberty.com/sr/job/logifuture-rs-doo/information-security-engineer/84006"
    assert next(channel for channel in readers if channel.can_handle(jobs)).name == "joberty"


def test_dispatcher_envelope_defaults_and_validation(monkeypatch):
    channel = PoslodavacChannel()
    calls = _patch(monkeypatch, _site(**BOTH))
    for params in ({"company": "Endava", "source": "both"}, {"company": "Endava", "source": "glassdoor"},
                   {"company": "   "}, {"company": "Endava", "limit": 0}, {"company": 5}):
        out = run_action(channel, "reviews", params)
        assert out["error"]["code"] == BAD_INPUT, params
    assert calls == []
    assert run_action(channel, "wages", {"company": "Endava"})["error"]["code"] == BAD_INPUT
    read = next(action for action in channel.actions if action.name == "read")
    assert read.public_web == ("helloworld.rs",)
    assert all(action.live_test and action.timeout for action in channel.actions)
```

<!-- replace: tests/test_i18n.py -->
```python
        if not line.startswith("| "):
            break
        names.append(line.split("|")[1].strip())
    serbian = [channel.name for channel in ALL_CHANNELS[:15]]
    assert names[:15] == serbian


def test_skill_files_contain_no_chinese():
```

```python
        if not line.startswith("| "):
            break
        names.append(line.split("|")[1].strip())
    serbian = [channel.name for channel in ALL_CHANNELS[:16]]
    assert names[:16] == serbian


def test_skill_files_contain_no_chinese():
```

<!-- replace: tests/test_registry_order.py -->
```python

from agent_reach.channels import ALL_CHANNELS

SERBIAN_DEFAULT = ["news", "factcheck", "infostud", "startit", "joberty", "helloworld",
                   "startutfunds", "nekretnine", "struja", "kurs", "vreme", "opendata"]
SERBIAN_EXPERIMENTAL = ["kupujemprodajem", "polovniautomobili", "tiktokcharts"]
GLOBAL = ["github", "youtube", "web", "hackernews", "infoq", "packagehealth", "reddit", "linkedin",
```

```python

from agent_reach.channels import ALL_CHANNELS

SERBIAN_DEFAULT = ["news", "factcheck", "infostud", "startit", "poslodavac", "joberty", "helloworld",
                   "startutfunds", "nekretnine", "struja", "kurs", "vreme", "opendata"]
SERBIAN_EXPERIMENTAL = ["kupujemprodajem", "polovniautomobili", "tiktokcharts"]
GLOBAL = ["github", "youtube", "web", "hackernews", "infoq", "packagehealth", "reddit", "linkedin",
```

<!-- replace: tests/test_registry_order.py -->
```python

def test_serbian_channels_come_first_then_the_global_ones():
    names = [channel.name for channel in ALL_CHANNELS]
    assert names[:15] == SERBIAN_DEFAULT + SERBIAN_EXPERIMENTAL
    assert names[15:26] == GLOBAL


REMOVED = ("bilibili", "boss", "v2ex", "xiaohongshu", "xiaoyuzhou", "xueqiu")
```

```python

def test_serbian_channels_come_first_then_the_global_ones():
    names = [channel.name for channel in ALL_CHANNELS]
    assert names[:16] == SERBIAN_DEFAULT + SERBIAN_EXPERIMENTAL
    assert names[16:27] == GLOBAL


REMOVED = ("bilibili", "boss", "v2ex", "xiaohongshu", "xiaoyuzhou", "xueqiu")
```

<!-- replace: tests/test_registry_order.py -->
```python
    names = {channel.name for channel in ALL_CHANNELS}
    assert not names & set(REMOVED)
    assert all(get_channel(name) is None for name in REMOVED)
    assert len(names) == 26
```

```python
    names = {channel.name for channel in ALL_CHANNELS}
    assert not names & set(REMOVED)
    assert all(get_channel(name) is None for name in REMOVED)
    assert len(names) == 27
```

- [ ] **Step 2: run the suite and see the new tests fail for the right reason**

```bash
.venv/bin/python -m pytest tests -q -p no:cacheprovider
.venv/bin/ruff check .
```

Expected: `1 error in 0.34s` — only the new test module fails, at import:
- `tests/test_poslodavac_channel.py`

ruff is also red in this intermediate state, and that is expected: one I001 on the new test module, which imports a module that does not exist yet. It clears in the next step.


- [ ] **Step 3: apply the rest of the task**

<!-- replace: agent_reach/channels/__init__.py -->
```python
from .opendata import OpendataChannel
from .packagehealth import PackagehealthChannel
from .polovniautomobili import PolovniAutomobiliChannel
from .reddit import RedditChannel
from .startit import StartitChannel
from .startutfunds import StartutfundsChannel
```

```python
from .opendata import OpendataChannel
from .packagehealth import PackagehealthChannel
from .polovniautomobili import PolovniAutomobiliChannel
from .poslodavac import PoslodavacChannel
from .reddit import RedditChannel
from .startit import StartitChannel
from .startutfunds import StartutfundsChannel
```

<!-- replace: agent_reach/channels/__init__.py -->
```python

#: Display order everywhere: Serbian default, Serbian experimental, global default,
#: global optional, global experimental. `read <url>` is not affected: web is the
#: fallback for every URL and the hosts of the groups do not overlap.
ALL_CHANNELS: List[Channel] = [
    NewsChannel(),
    FactcheckChannel(),
    InfostudChannel(),
    StartitChannel(),
    JobertyChannel(),
    HelloWorldChannel(),
    StartutfundsChannel(),
```

```python

#: Display order everywhere: Serbian default, Serbian experimental, global default,
#: global optional, global experimental. `read <url>` is not affected: web is the
#: fallback for every URL and the hosts of the groups do not overlap. poslodavac
#: comes before joberty and helloworld because it owns only their company pages.
ALL_CHANNELS: List[Channel] = [
    NewsChannel(),
    FactcheckChannel(),
    InfostudChannel(),
    StartitChannel(),
    PoslodavacChannel(),
    JobertyChannel(),
    HelloWorldChannel(),
    StartutfundsChannel(),
```

<!-- file: agent_reach/channels/poslodavac.py -->
```python
# -*- coding: utf-8 -*-
"""Employer reviews and interview experiences — HelloWorld.rs and Joberty.

Both sites publish what employees and candidates wrote about a company, and
both can be read without a login (robots.txt checked 2026-12-21; the submission
and auth paths HelloWorld disallows are never requested):

- HelloWorld.rs serves server-rendered HTML: ``/kompanije?q=<name>`` lists
  companies, ``/kompanija/<slug>/<id>/utisci[/10]`` holds ten review or
  interview cards per page, and a card carries a date, a kind badge
  (``Iskustvo`` / ``Intervju``), sometimes a 1-5 rating and a recommendation.
- Joberty's public JSON API on ``backend.joberty.com`` answers
  ``/companies/all?search=<name>`` and ``/companies/<id>/reviews``. Without a
  login the reviews route gives only the two newest of a type and repeats them
  for every later page (checked live), but all six types are public (about the
  company, interview, culture, salary, product, purpose), so a company yields up
  to twelve reviews in six light requests.

A company name is resolved on each site separately: `reviews` and `search`
merge what both know, and ``--source`` keeps one site.
"""

import re
from typing import Dict, List, Optional, Tuple
from urllib.parse import urlencode, urlsplit

from agent_reach.runtime.result import (
    BAD_INPUT,
    NOT_FOUND,
    UPSTREAM_BROKEN,
    ReachError,
    make_item,
)
from agent_reach.utils.url import host_matches, normalize_public_http_url

from .base import Action, Channel, Param
from .infostud import _slugify
from .joberty import _fetch_json, _html_to_text, _ms_to_iso
from .news import _OG_TITLE_RE, _fetch

_HW_BASE = "https://www.helloworld.rs"
_HW_SEARCH = _HW_BASE + "/kompanije"
_JB_API = "https://backend.joberty.com/api/v1"
_JB_SITE = "https://www.joberty.com"
#: Ten cards per HelloWorld page; three pages is the most one call reads.
_HW_PAGE_SIZE = 10
_HW_MAX_PAGES = 3
#: Joberty's review types, in the order they are read; without a login each
#: answers its two newest reviews and nothing else (checked live, 2026-12-21).
_JB_TYPES = (
    ("company", "COMPANY_REVIEW"), ("interview", "INTERVIEW_REVIEW"),
    ("culture", "CULTURE_TEAM_REVIEW"), ("salary", "SALARY_REVIEW"),
    ("product", "PRODUCT_TECHNOLOGY_REVIEW"), ("purpose", "PURPOSE_REVIEW"),
)
_JB_PAGE_SIZE = 2
_JB_MAX_ITEMS = len(_JB_TYPES) * _JB_PAGE_SIZE
_SOURCES = ("helloworld", "joberty")

#: Company pages: /kompanija/<slug>/<id>, their reviews, and one page of them.
_HW_PAGE_RE = re.compile(r"^/kompanija/([^/?#\s]+)/(\d+)(?:/utisci(?:/(\d+))?)?/?$")
_HW_TITLE_RE = re.compile(r'<a\s+([^>]*__ga4_company_card_title[^>]*)>\s*<h3[^>]*>(.*?)</h3>', re.S)
_HW_HREF_RE = re.compile(r'href="([^"]+)"')
_HW_CARD_RATING_RE = re.compile(r'>([\d.]+)</span>\s*<i class="las la-star')
_HW_CARD_COUNT_RE = re.compile(r'class="__ga4_company_card_reviews[^"]*">\s*<span[^>]*>(\d+)</span>',
                               re.S)
_HW_CARDS_OPEN = '<div class="__insider-reviews">'
_HW_CARD_RE = re.compile(r'<div class="pb-6 relative">')
_HW_KIND_RE = re.compile(r'uppercase tracking-wider text-center\s*">\s*(.*?)\s*</span>', re.S)
_HW_TAG_RE = re.compile(r'<span class="tag[^"]*tag-sm[^"]*"\s*>\s*<span class="">\s*(.*?)\s*</span>',
                        re.S)
_HW_H3_RE = re.compile(r"<h3[^>]*>(.*?)</h3>", re.S)
_HW_FACTS_RE = re.compile(r'lowercase(?: opacity-90 mt-2| mt-2 opacity-75)">\s*(.*?)</div>', re.S)
_HW_HELPFUL_RE = re.compile(r'__(?:review|interview)-helpful-count" data-id="(\d+)">\s*(\d+)\s*</span>')
_HW_DATE_RE = re.compile(r"(\d{1,2})\.(\d{1,2})\.(\d{4})")
_HW_ID_RE = re.compile(r'data-review-id="(\d+)"')
_HW_VERDICTS = {"preporučuje": True, "ne preporučuje": False}
#: Section headings of a card, as the site writes them, → the label used in `text`.
_LABELS = {
    "pozitivno": "Pros",
    "zamerke": "Cons",
    "tehnologije": "Technologies",
    "odgovor kompanije": "Company reply",
    "kako je izgledao proces": "Interview process",
    "pitanja sa intervjua": "Interview questions",
}
#: Joberty company pages: /<lang>/it-company/<id>/<url-name>/<tab>.
_JB_PAGE_RE = re.compile(r"^/[a-z]{2}/it-company/(\d+)/([^/?#]+)(?:/[a-z-]+)?/?$")
_JB_EMPLOYEE = {"CURRENT": "current employee", "FORMER": "former employee", "INTERN": "intern"}
_JB_DIFFICULTY = {"EASY": "easy", "INTERMEDIATE": "intermediate", "HARD": "hard"}
_JB_OFFERS = {"ACCEPTED": "accepted", "REJECTED": "declined", "NO_OFFER": "no offer"}
#: What a review of each type says, as (label, JSON key); only filled-in fields are shown.
_JB_TEXT = (
    ("Pros", "prosText"), ("Cons", "consText"), ("Projects", "projects"),
    ("Advice to management", "advice"), ("HR interview", "hrInterview"),
    ("Technical interview", "technicalInterview"), ("Company reply", "companyResponse"),
)
_NUMBER_RE = re.compile(r"^\d+(?:\.\d+)?$")


def _plain(value: str) -> str:
    return " ".join(_html_to_text(value or "").split())


def _int(value) -> Optional[int]:
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def _rating(value) -> Optional[float]:
    """A number out of 5, or None when the site published none (or something odd)."""
    if isinstance(value, bool):
        return None
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if 0 < number <= 5 else None


def _title(company: str, position: Optional[str], rating, kind: str = "review") -> str:
    head = position or ("interview" if kind == "interview" else "review")
    mark = f" ({rating:g}/5)" if rating is not None else ""
    note = " (interview)" if kind == "interview" and position else ""
    return f"{company} — {head}{mark}{note}"


def _match(item: dict, name: str) -> tuple:
    """How well a company matches a name: one with an office in Serbia first (this is the
    Serbian edition: Joberty also lists the same company per country), then the closest name
    (exact, or one name starting with the other), then the most reviewed."""
    wanted = name.casefold()
    title = item["raw"]["name"].casefold()
    closeness = 2 if title == wanted else 1 if title.startswith(wanted) or wanted.startswith(title) else 0
    return bool(item["raw"].get("serbia")), closeness, item["raw"].get("reviews") or 0


def _best(items: list, name: str) -> Optional[dict]:
    """The company a name most likely means, or None when the site has only looser matches."""
    best = max(items, key=lambda item: _match(item, name))
    return best if _match(best, name)[1] else None


def _ranked(items: list, name: str) -> list:
    """Search results: the best name matches first, the site's own order among equals."""
    return sorted(items, key=lambda item: _match(item, name), reverse=True)


def _facts(content: str) -> List[str]:
    """The detail line of a card: one sentence, or one <p> per detail."""
    parts = re.split(r"<p\b[^>]*>", content)[1:]
    if parts:
        return [_plain(part) for part in parts]
    return [_plain(content)] if _plain(content) else []


# ------------------------------------------------------------------ #
# HelloWorld.rs
# ------------------------------------------------------------------ #

def _hw_companies(html_text: str, limit: int) -> list:
    """Company cards of the ``/kompanije?q=`` search: name, page, rating, review count."""
    items = []
    for match in _HW_TITLE_RE.finditer(html_text):
        name = _plain(match.group(2))
        href = _HW_HREF_RE.search(match.group(1))
        if not name or not href:
            continue
        path = _HW_PAGE_RE.match(href.group(1))
        if not path:
            continue
        slug, company_id = path.group(1), path.group(2)
        # The card's rating sits just before its title, its review count just after.
        ratings = _HW_CARD_RATING_RE.findall(html_text[max(0, match.start() - 1500):match.start()])
        after = _HW_CARD_COUNT_RE.search(html_text, match.end(), match.end() + 3000)
        rating, count = _rating(ratings[-1]) if ratings else None, _int(after.group(1)) if after else None
        page = f"{_HW_BASE}/kompanija/{slug}/{company_id}"
        items.append(
            make_item(
                title=name,
                url=page,
                text=" | ".join(part for part in (
                    f"rating {rating:g}/5" if rating is not None else None,
                    f"{count} reviews" if count is not None else None,
                ) if part) or None,
                raw={"source": "helloworld", "name": name, "id": company_id, "slug": slug,
                     "rating": rating, "reviews": count, "reviews_url": f"{page}/utisci",
                     "serbia": True},
            )
        )
        if len(items) >= limit:
            break
    return items


def _hw_company(name: str, timeout: float) -> Optional[dict]:
    items = _hw_companies(_fetch(f"{_HW_SEARCH}?{urlencode({'q': name})}", timeout), 10)
    return _best(items, name) if items else None


def _hw_card(card: str, company: str, url: str) -> Optional[dict]:
    found = _HW_ID_RE.search(card)
    if not found:
        return None
    review_id = found.group(1)
    badge_match = _HW_KIND_RE.search(card)
    badge = _plain(badge_match.group(1)) if badge_match else ""
    kind_text = badge.casefold()
    kind = "interview" if "intervju" in kind_text else "review" if "iskustvo" in kind_text else None
    archived = "arhiva" in kind_text
    tags = [_plain(text) for text in _HW_TAG_RE.findall(card)]
    numeric = next((tag for tag in tags if _NUMBER_RE.match(tag)), None)
    verdict = next((tag for tag in tags if tag.casefold() in _HW_VERDICTS), None)
    impression = next((tag for tag in tags if tag not in (numeric, verdict)), None)
    position_match = _HW_H3_RE.search(card)
    position = _plain(position_match.group(1)) if position_match else None
    facts_match = _HW_FACTS_RE.search(card)
    facts = _facts(facts_match.group(1)) if facts_match else []
    date = _HW_DATE_RE.search(card)
    published = f"{date.group(3)}-{int(date.group(2)):02d}-{int(date.group(1)):02d}" if date else None
    helpful = [int(count) for rid, count in _HW_HELPFUL_RE.findall(card) if rid == review_id]
    rating = _rating(numeric)
    recommends = _HW_VERDICTS[verdict.casefold()] if verdict else None
    lines = [" · ".join(part for part in (
        "Interview" if kind == "interview" else "Review",
        "archived" if archived else None,
        " · ".join(facts) or None,
    ) if part)]
    if rating is not None:
        lines.append(f"Rating: {rating:g}/5")
    if recommends is not None:
        lines.append(f"Recommends: {'yes' if recommends else 'no'}")
    if impression:
        lines.append(f"Impression: {impression}")
    technologies = None
    start = card.find("<h4")
    if start != -1:
        parts = re.split(r"<h4[^>]*>(.*?)</h4>", card[start:].split("Korisno?", 1)[0], flags=re.S)
        for heading, content in zip(parts[1::2], parts[2::2]):
            title, text = _plain(heading), _html_to_text(content).strip()
            if not title or not text:
                continue
            label = _LABELS.get(title.casefold(), title)
            if label == "Technologies":
                # A list of tags, one per line in the source: keep it on one line.
                technologies = text = _plain(text)
            lines.append(f"{label}: {text}")
    return make_item(
        title=_title(company, position, rating, kind or "review"),
        url=url,
        published_at=published,
        text="\n".join(lines) or None,
        raw={
            "source": "helloworld",
            "id": review_id,
            "company": company,
            "kind": kind,
            "archived": archived or None,
            "rating": rating,
            "scale": 5 if rating is not None else None,
            "recommends": recommends,
            "impression": impression,
            "position": position,
            "employment": " ".join(facts) or None,
            "helpful": max(helpful) if helpful else None,
            "technologies": technologies,
        },
    )


def _hw_cards(html_text: str, company: str, url: str) -> list:
    """Review and interview cards of one reviews page, in page order."""
    head, separator, block = html_text.partition(_HW_CARDS_OPEN)
    if not separator:
        # Transient: the dispatcher may retry `read` via the public-web (Jina) route.
        raise ReachError(UPSTREAM_BROKEN, f"no reviews block on {url}")
    return [item for item in (_hw_card(card, company, url) for card in _HW_CARD_RE.split(block)[1:])
            if item]


def _hw_page_name(html_text: str, fallback: str) -> str:
    """The company name leads the page title ("Endava - Iskustva o radu …")."""
    match = _OG_TITLE_RE.search(html_text)
    return (match.group(1).split(" - ")[0].strip() if match else "") or fallback


def _hw_reviews(name: str, limit: int, timeout: float) -> list:
    company = _hw_company(name, timeout)
    if company is None:
        return []
    base = f"{_HW_BASE}/kompanija/{company['raw']['slug']}/{company['raw']['id']}/utisci"
    items: List[dict] = []
    for page in range(min(_HW_MAX_PAGES, -(-limit // _HW_PAGE_SIZE))):
        offset = page * _HW_PAGE_SIZE
        url = f"{base}/{offset}" if offset else base
        found = _hw_cards(_fetch(url, timeout), company["title"], url)
        items.extend(found)
        if len(found) < _HW_PAGE_SIZE:
            break
    return items[:limit]


# ------------------------------------------------------------------ #
# Joberty
# ------------------------------------------------------------------ #

def _jb_page(company_id, url_name) -> str:
    return f"{_JB_SITE}/sr/it-company/{company_id}/{url_name}/overview"


def _jb_companies(name: str, limit: int, timeout: float) -> list:
    query = urlencode({"search": name, "page": 0, "pageSize": max(1, min(limit, 10))})
    data = _fetch_json(f"{_JB_API}/companies/all?{query}", timeout)
    rows = data.get("items") if isinstance(data, dict) else None
    if not isinstance(rows, list):
        raise ReachError(UPSTREAM_BROKEN, "Joberty company search returned no items list")
    items = []
    for row in rows:
        if not isinstance(row, dict) or row.get("id") is None or not row.get("name"):
            continue
        company_name = str(row["name"]).strip()
        rating, count = _rating(row.get("rate")), _int(row.get("reviewCount"))
        items.append(
            make_item(
                title=company_name,
                url=_jb_page(row["id"], row.get("companyUrlName") or _slugify(company_name)),
                text=" | ".join(part for part in (
                    f"rating {rating:g}/5" if rating is not None else None,
                    f"{count} reviews" if count else None,
                    row.get("industry") or None,
                    row.get("city") or None,
                    row.get("employeeNumber") or None,
                ) if part) or None,
                raw={"source": "joberty", "name": company_name, "id": row["id"],
                     "rating": rating, "reviews": count, "industry": row.get("industry"),
                     "city": row.get("city"), "employees": row.get("employeeNumber"),
                     "website": row.get("website"),
                     "serbia": any("Serbia" in str(place) for place in (
                         row.get("city"), *(row.get("offices") or [])))},
            )
        )
        if len(items) >= limit:
            break
    return items


def _jb_company(name: str, timeout: float) -> Optional[dict]:
    items = _jb_companies(name, 5, timeout)
    return _best(items, name) if items else None


def _jb_review(kind: str, row: dict, company: dict) -> Optional[dict]:
    if row.get("id") is None:
        return None
    name = str(row.get("companyName") or "").strip() or company["title"]
    position = str(row.get("workPosition") or "").strip() or None
    headline = str(row.get("title") or "").strip() or None
    employee = str(row.get("employee") or "")
    facts = [part for part in (
        row.get("engagement"),
        _JB_EMPLOYEE.get(employee, employee) or None,
        row.get("year") or None,
        row.get("location"),
    ) if part]
    rating = _rating(row.get("rate"))
    lines = [" · ".join(str(part) for part in facts)] if facts else []
    if headline:
        lines.append(headline)
    if rating is not None:
        lines.append(f"Rating: {rating:g}/5")
    for label, key in _JB_TEXT:
        text = str(row.get(key) or "").strip()
        if text:
            lines.append(f"{label}: {text}")
    details: Dict[str, object] = {}
    if kind == "interview":
        for label, key, words in (("Difficulty", "interviewDifficultyLevel", _JB_DIFFICULTY),
                                  ("Offer", "jobOffer", _JB_OFFERS)):
            value = str(row.get(key) or "")
            if value:
                lines.append(f"{label}: {words.get(value, value)}")
        questions = [question.strip() for question in row.get("questions") or []
                     if isinstance(question, str) and question.strip()]
        if questions:
            lines.append("Questions: " + "; ".join(questions))
        details = {"difficulty": row.get("interviewDifficultyLevel"), "offer": row.get("jobOffer")}
    elif kind == "culture":
        if row.get("workLocation"):
            lines.append(f"Work location: {str(row['workLocation']).lower()}")
        details = {"work_location": row.get("workLocation")}
    elif kind == "salary":
        salary, currency = row.get("salary"), str(row.get("currency") or "").strip()
        if isinstance(salary, (int, float)) and not isinstance(salary, bool):
            kind_of = str(row.get("salaryType") or "").lower()
            lines.append(f"Salary: {salary:g} {currency}".strip() + (f" ({kind_of})" if kind_of else ""))
        fair = str(row.get("salaryFair") or "")
        if fair:
            lines.append(f"Fair: {'yes' if fair == 'YES' else 'no' if fair == 'NO' else fair}")
        if row.get("yearOfExperience"):
            lines.append(f"Experience: {row['yearOfExperience']} years")
        if row.get("programLanguage"):
            lines.append(f"Language: {row['programLanguage']}")
        benefits = [str(benefit).strip().lower().replace("_", " ") for benefit in row.get("benefits") or []
                    if str(benefit).strip()]
        if benefits:
            lines.append("Benefits: " + ", ".join(benefits))
        details = {"salary": salary, "currency": currency or None, "salary_type": row.get("salaryType"),
                   "experience": row.get("yearOfExperience"), "benefits": row.get("benefits")}
    return make_item(
        title=_title(name, position or headline, rating, "interview" if kind == "interview" else "review"),
        url=company["url"],
        published_at=_ms_to_iso(row.get("created")),
        text="\n".join(lines) or None,
        raw={
            "source": "joberty",
            "id": row.get("id"),
            "company": name,
            "review_type": kind,
            "rating": rating,
            "scale": 5 if rating is not None else None,
            "position": position,
            "employment": row.get("employee"),
            "location": row.get("location"),
            "helpful": row.get("useful"),
            "verified": row.get("trusted"),
            **details,
        },
    )


def _jb_newest(company_id, limit: int, timeout: float) -> list:
    """(type, row) pairs: the newest reviews of every type, one request each, up to `limit`."""
    rows: List[tuple] = []
    seen: set = set()
    for kind, review_type in _JB_TYPES:
        if len(rows) >= limit:
            break
        query = urlencode({"reviewType": review_type, "page": 0, "p": _JB_PAGE_SIZE, "l": "ALL"})
        try:
            data = _fetch_json(f"{_JB_API}/companies/{company_id}/reviews?{query}", timeout)
        except ReachError:
            if rows:
                break  # keep the types read so far; a failed one just adds nothing
            raise
        batch = data.get("items") if isinstance(data, dict) else None
        if not isinstance(batch, list):
            if rows:
                continue
            raise ReachError(UPSTREAM_BROKEN, "Joberty reviews response has no items list")
        for row in batch:
            if isinstance(row, dict) and row.get("id") is not None and row["id"] not in seen:
                seen.add(row["id"])
                rows.append((kind, row))
    return rows[:limit]


def _jb_reviews(name: str, limit: int, timeout: float) -> list:
    company = _jb_company(name, timeout)
    if company is None:
        return []
    rows = _jb_newest(company["raw"]["id"], limit, timeout)
    return [item for item in (_jb_review(kind, row, company) for kind, row in rows) if item][:limit]


def _jb_by_id(company_id: str, timeout: float) -> list:
    """Reviews of a company page URL: the id is in the path, the name comes back with them."""
    rows = _jb_newest(company_id, _JB_MAX_ITEMS, timeout)
    name = next((str(row.get("companyName") or "").strip() for _, row in rows if row.get("companyName")), "")
    company = {"title": name or company_id, "url": f"{_JB_SITE}/sr/it-company/{company_id}"}
    return [item for item in (_jb_review(kind, row, company) for kind, row in rows) if item]


# ------------------------------------------------------------------ #
# Channel
# ------------------------------------------------------------------ #

def _sources(value) -> Tuple[str, ...]:
    text = str(value or "").strip().lower()
    if not text:
        return _SOURCES
    if text not in _SOURCES:
        raise ReachError(BAD_INPUT, f"source must be one of: {', '.join(_SOURCES)}")
    return (text,)


def _hw_page_of(url: str):
    try:
        parts = urlsplit(url)
    except ValueError:
        return None
    if not host_matches(url, "helloworld.rs"):
        return None
    match = _HW_PAGE_RE.match(parts.path)
    return match.groups() if match else None


def _jb_page_of(url: str):
    try:
        parts = urlsplit(url)
    except ValueError:
        return None
    if not host_matches(url, "joberty.com"):
        return None
    match = _JB_PAGE_RE.match(parts.path)
    return match.groups() if match else None


def _required(company) -> str:
    name = str(company or "").strip()
    if not name:
        raise ReachError(BAD_INPUT, "company is required")
    return name


class PoslodavacChannel(Channel):
    name = "poslodavac"
    description = (
        "Employer reviews and interview experiences — HelloWorld.rs and Joberty: "
        "what employees and candidates say about a company"
    )

    level = "default"
    actions = (
        Action(
            "reviews",
            "Employee reviews and interview experiences of one company, from both sites",
            (
                Param("company", "company name, e.g. Endava, Vega IT, HTEC"),
                Param("source", "helloworld | joberty (default both)", required=False),
                Param("limit", "max reviews in total (default 10)", required=False, type=int, default=10),
            ),
            (("helloworld+joberty", "_reviews"),),
            live_test={"company": "Endava", "limit": 3},
            timeout=45,
        ),
        Action(
            "search",
            "Find a company on HelloWorld.rs and Joberty, with its rating and review count",
            (
                Param("company", "company name or part of it"),
                Param("limit", "max companies (default 10)", required=False, type=int, default=10),
            ),
            (("helloworld+joberty", "_search"),),
            live_test={"company": "Endava"},
            timeout=45,
        ),
        Action(
            "read",
            "Read the reviews of a company page (as returned by search) or one page of them",
            (Param("target", "helloworld.rs/kompanija/... or joberty.com/sr/it-company/... URL"),),
            (("sites", "_read"),),
            live_test={"target": "https://www.helloworld.rs/kompanija/Endava/36/utisci"},
            public_web=("helloworld.rs",),
            timeout=45,
        ),
    )

    def can_handle(self, url: str) -> bool:
        return bool(_hw_page_of(url) or _jb_page_of(url))

    # ------------------------------------------------------------------ #
    # Unified entry backends
    # ------------------------------------------------------------------ #

    def _reviews(self, *, company: str, source: Optional[str], limit: int, timeout: float) -> list:
        name = _required(company)
        picked = _sources(source)
        share = -(-limit // len(picked))  # the limit is split evenly over the sites
        items, errors = [], []
        for site in picked:
            try:
                found = _hw_reviews(name, share, timeout) if site == "helloworld" else _jb_reviews(
                    name, share, timeout)
            except ReachError as exc:
                if exc.code != NOT_FOUND:  # a site that lost the page is not a missing company
                    errors.append(exc)
                continue
            items.extend(found)
        if items:
            return items[:limit]
        if errors:
            raise errors[0]
        raise ReachError(
            NOT_FOUND, f"No reviews of {name} on {' or '.join(picked)}",
            hint="Try the name as the site spells it; `search` lists the companies both sites know.",
        )

    def _search(self, *, company: str, limit: int, timeout: float) -> list:
        name = _required(company)
        items, errors = [], []
        for site in _SOURCES:
            try:
                if site == "helloworld":
                    found = _hw_companies(_fetch(f"{_HW_SEARCH}?{urlencode({'q': name})}", timeout),
                                          limit)
                else:
                    found = _jb_companies(name, limit, timeout)
            except ReachError as exc:
                errors.append(exc)
                continue
            items.extend(found)
        if not items:
            raise errors[0] if errors else ReachError(
                NOT_FOUND, f"No company named {name} on {' or '.join(_SOURCES)}",
                hint="Try a shorter name, or the spelling the site uses.")
        return _ranked(items, name)[:limit]

    def _read(self, *, target: str, timeout: float) -> list:
        try:
            url = normalize_public_http_url(target)
        except ValueError:
            raise ReachError(BAD_INPUT, "target must be a public http(s) URL") from None
        helloworld = _hw_page_of(url)
        if helloworld:
            slug, company_id, offset = helloworld
            offset = _int(offset) or 0
            page = f"{_HW_BASE}/kompanija/{slug}/{company_id}/utisci" + (f"/{offset}" if offset else "")
            html_text = _fetch(page, timeout)
            items = _hw_cards(html_text, _hw_page_name(html_text, slug.replace("-", " ")), page)
        else:
            joberty = _jb_page_of(url)
            if not joberty:
                raise ReachError(BAD_INPUT, "Expected a helloworld.rs/kompanija/<company>/<id> or a "
                                            "joberty.com/sr/it-company/<id>/<company> URL")
            items = _jb_by_id(joberty[0], timeout)
        if not items:
            raise ReachError(NOT_FOUND, f"No reviews on {url}")
        return items
```

<!-- replace: agent_reach/runtime/onboarding.py -->
```python
        "The RSS feed and the article pages are public; robots.txt asks for a 3 second pause "
        "between requests.",
        "RSS feed i stranice članaka su javni; robots.txt traži pauzu od 3 sekunde između zahteva."),
}

_CAPABILITY_LIMITS: Dict[str, List[Pair]] = {
```

```python
        "The RSS feed and the article pages are public; robots.txt asks for a 3 second pause "
        "between requests.",
        "RSS feed i stranice članaka su javni; robots.txt traži pauzu od 3 sekunde između zahteva."),
    'poslodavac': _pair(
        "HelloWorld.rs company pages are public HTML; Joberty's public JSON API answers without a "
        "login or keys.",
        "Stranice kompanija na HelloWorld.rs su javan HTML; javni JSON API Joberty-ja odgovara bez "
        "prijave i bez ključeva."),
}

_CAPABILITY_LIMITS: Dict[str, List[Pair]] = {
```

<!-- replace: agent_reach/runtime/onboarding.py -->
```python
    'infoq': [_pair("There is no search: `latest` covers the 15 or so items of the feed, and "
                    "`--topic` filters their free-form tags by substring.",
                    "Nema pretrage: `latest` pokriva oko 15 stavki iz feeda, a `--topic` "
                    "filtrira njihove slobodne oznake po delu reči.")],
}

# Public web options and authenticated Reach actions; detailed limits stay in capability_summary.
```

```python
    'infoq': [_pair("There is no search: `latest` covers the 15 or so items of the feed, and "
                    "`--topic` filters their free-form tags by substring.",
                    "Nema pretrage: `latest` pokriva oko 15 stavki iz feeda, a `--topic` "
                    "`--topic` filtrira njihove slobodne oznake po delu reči.")],
    'poslodavac': [_pair("Reviews are what the two sites publish, each with its own rating scale and "
                         "its own spelling of the company name; without a login Joberty gives only the "
                         "two newest reviews of each type.",
                         "Utisci su ono što ta dva sajta objavljuju, svaki sa svojom skalom ocena i "
                         "svojim nazivom kompanije; Joberty bez prijave daje samo dva najnovija utiska "
                         "svake vrste.")],
}

# Public web options and authenticated Reach actions; detailed limits stay in capability_summary.
```

<!-- replace: agent_reach/runtime/onboarding.py -->
```python
    'hackernews': (_EVERYTHING, _NONE),
    'packagehealth': (_EVERYTHING, _NONE),
    'infoq': (_EVERYTHING, _NONE),
    'reddit': (_pair("✅ search posts, read bodies, see comments",
                     "✅ pretražite objave, čitajte tekst, vidite komentare"), _NONE),
    'linkedin': (_pair("✅ find jobs, read public details", "✅ nađite poslove, čitajte javne detalje"),
```

```python
    'hackernews': (_EVERYTHING, _NONE),
    'packagehealth': (_EVERYTHING, _NONE),
    'infoq': (_EVERYTHING, _NONE),
    'poslodavac': (_pair("✅ read employee reviews and interview experiences",
                         "✅ čitajte utiske zaposlenih i iskustva sa intervjua"), _NONE),
    'reddit': (_pair("✅ search posts, read bodies, see comments",
                     "✅ pretražite objave, čitajte tekst, vidite komentare"), _NONE),
    'linkedin': (_pair("✅ find jobs, read public details", "✅ nađite poslove, čitajte javne detalje"),
```

<!-- replace: agent_reach/runtime/onboarding.py -->
```python
    'hackernews': _pair("Hacker News", "Hacker News"),
    'packagehealth': _pair("Package vulnerabilities (OSV)", "Ranjivosti paketa (OSV)"),
    'infoq': _pair("InfoQ", "InfoQ"),
    'reddit': _pair("Reddit", "Reddit"),
    'linkedin': _pair("LinkedIn", "LinkedIn"),
    'twitter': _pair("X / Twitter", "X / Twitter"),
```

```python
    'hackernews': _pair("Hacker News", "Hacker News"),
    'packagehealth': _pair("Package vulnerabilities (OSV)", "Ranjivosti paketa (OSV)"),
    'infoq': _pair("InfoQ", "InfoQ"),
    'poslodavac': _pair("Employer reviews", "Utisci o poslodavcima"),
    'reddit': _pair("Reddit", "Reddit"),
    'linkedin': _pair("LinkedIn", "LinkedIn"),
    'twitter': _pair("X / Twitter", "X / Twitter"),
```

<!-- replace: agent_reach/skill/references/capabilities.md -->
```
| factcheck | RSS feedovi Raskrikavanja i Istinomera su javni | `latest`/`search`/`read`; članci sa `istinomer.rs` idu preko web rute |
| infostud | Stranice oglasa su javan HTML | `search`/`read`: naslov, firma, lokacija, plata u RSD, rok; `search` prvo daje oglase sa upitom u naslovu (`raw.match.title`), jer sajt traži po celom tekstu i ređa po datumu |
| startit | Stranice oglasa su javan HTML | `latest`/`search`/`read`; remote oglasi su retki, bez njih `NOT_FOUND` |
| joberty | Javni JSON API na `backend.joberty.com` | `search`/`latest`/`read`, sa filterima lokacije, oblasti, senioriteta i starosti oglasa |
| helloworld | Stranice oglasa i plata su javne | `search`/`latest`/`read`/`wage`; `wage` daje statistiku jedne pozicije u EUR |
| startutfunds | Stranice programa Fonda za inovacionu delatnost su javne | `programs`/`search`/`read`; privatni VC fondovi nemaju javnu bazu |
```

```
| factcheck | RSS feedovi Raskrikavanja i Istinomera su javni | `latest`/`search`/`read`; članci sa `istinomer.rs` idu preko web rute |
| infostud | Stranice oglasa su javan HTML | `search`/`read`: naslov, firma, lokacija, plata u RSD, rok; `search` prvo daje oglase sa upitom u naslovu (`raw.match.title`), jer sajt traži po celom tekstu i ređa po datumu |
| startit | Stranice oglasa su javan HTML | `latest`/`search`/`read`; remote oglasi su retki, bez njih `NOT_FOUND` |
| poslodavac | Stranice kompanija na HelloWorld.rs su javan HTML, a Joberty ima javni JSON API | `reviews` (utisci zaposlenih i iskustva sa intervjua, sa oba sajta ili `--source`), `search` kompanija, `read` stranice kompanije; ocena je skala samog sajta, a Joberty bez prijave daje samo dva najnovija utiska svake vrste |
| joberty | Javni JSON API na `backend.joberty.com` | `search`/`latest`/`read`, sa filterima lokacije, oblasti, senioriteta i starosti oglasa |
| helloworld | Stranice oglasa i plata su javne | `search`/`latest`/`read`/`wage`; `wage` daje statistiku jedne pozicije u EUR |
| startutfunds | Stranice programa Fonda za inovacionu delatnost su javne | `programs`/`search`/`read`; privatni VC fondovi nemaju javnu bazu |
```

<!-- replace: agent_reach/skill/references/capabilities_en.md -->
```
| factcheck | The RSS feeds of Raskrikavanje and Istinomer are public | `latest`/`search`/`read`; articles on `istinomer.rs` go through the web route |
| infostud | Listing pages are public HTML | `search`/`read`: title, company, location, salary in RSD, deadline; `search` puts ads with the query in the title first (`raw.match.title`), because the site matches the whole text and sorts by date |
| startit | Listing pages are public HTML | `latest`/`search`/`read`; remote listings are rare, `NOT_FOUND` when there are none |
| joberty | The public JSON API at `backend.joberty.com` | `search`/`latest`/`read`, with location, field, seniority and listing-age filters |
| helloworld | Job and salary pages are public | `search`/`latest`/`read`/`wage`; `wage` gives one role's statistics in EUR |
| startutfunds | The Innovation Fund program pages are public | `programs`/`search`/`read`; private VC funds have no public database |
```

```
| factcheck | The RSS feeds of Raskrikavanje and Istinomer are public | `latest`/`search`/`read`; articles on `istinomer.rs` go through the web route |
| infostud | Listing pages are public HTML | `search`/`read`: title, company, location, salary in RSD, deadline; `search` puts ads with the query in the title first (`raw.match.title`), because the site matches the whole text and sorts by date |
| startit | Listing pages are public HTML | `latest`/`search`/`read`; remote listings are rare, `NOT_FOUND` when there are none |
| poslodavac | HelloWorld.rs company pages are public HTML and Joberty has a public JSON API | `reviews` (employee reviews and interview experiences, from both sites or `--source`), company `search`, `read` of a company page; a rating is the site's own scale, and without a login Joberty gives only the two newest reviews of each type |
| joberty | The public JSON API at `backend.joberty.com` | `search`/`latest`/`read`, with location, field, seniority and listing-age filters |
| helloworld | Job and salary pages are public | `search`/`latest`/`read`/`wage`; `wage` gives one role's statistics in EUR |
| startutfunds | The Innovation Fund program pages are public | `programs`/`search`/`read`; private VC funds have no public database |
```

<!-- replace: agent_reach/skill/SKILL.md -->
```
  Samo-čitanje: pretraga, čitanje, komentari, titlovi. Koristi kad korisnik
  pomene ili nalepi link sa srpskih izvora: N1, RTS, Danas, Nova, Vreme, RSE, BIRN (vesti);
  Raskrikavanje, Istinomer (provera činjenica); Infostud, Startit, Joberty, HelloWorld.rs
  (poslovi, plate); Fond za inovacionu delatnost (startapi); 4zida, CityExpert, nekretnine.rs
  (nekretnine); EPS (struja); NBS (kurs); RHMZ (vreme); data.gov.rs (otvoreni podaci);
  KupujemProdajem, PolovniAutomobili (oglasnici); TikTok trend pesme; ili sa X/Twitter, Reddit,
  YouTube (transkripcija), GitHub, Hacker News, OSV (ranjivosti), LinkedIn, Instagram,
  Facebook; ili kaže „nađi, pretraži,
  pročitaj“, a sopstvena pretraga ili čitanje ne uspeva ili ne daje ceo tekst; ili želi da
  instalira, doda ili ukloni platformu, da se prijavi ili odjavi, vidi status, nadogradi ili
  ukloni Agent Reach. Nikad ne objavljuje, ne komentariše, ne lajkuje, ne šalje poruke; ne
  prijavljuje se umesto korisnika i ne traži lozinke. Javni sadržaj: prvo sopstveni alati,
```

```
  Samo-čitanje: pretraga, čitanje, komentari, titlovi. Koristi kad korisnik
  pomene ili nalepi link sa srpskih izvora: N1, RTS, Danas, Nova, Vreme, RSE, BIRN (vesti);
  Raskrikavanje, Istinomer (provera činjenica); Infostud, Startit, Joberty, HelloWorld.rs
  (poslovi, plate, utisci); Fond za inovacionu delatnost (startapi); 4zida, CityExpert, nekretnine.rs
  (nekretnine); EPS (struja); NBS (kurs); RHMZ (vreme); data.gov.rs (otvoreni podaci);
  KupujemProdajem, PolovniAutomobili (oglasnici); TikTok trend pesme; ili sa X/Twitter, Reddit,
  YouTube (transkripcija), GitHub, Hacker News, InfoQ, OSV (ranjivosti), LinkedIn, Instagram,
  Facebook; ili kaže „nađi, pretraži,
  pročitaj“, a sopstvena pretraga ne uspeva ili ne daje ceo tekst; ili želi da
  instalira, doda ili ukloni platformu, da se prijavi ili odjavi, vidi status, nadogradi ili
  ukloni Agent Reach. Nikad ne objavljuje, ne komentariše, ne lajkuje, ne šalje poruke; ne
  prijavljuje se umesto korisnika i ne traži lozinke. Javni sadržaj: prvo sopstveni alati,
```

<!-- replace: agent_reach/skill/SKILL.md -->
```
## Napomene o platformama

- Startit ima malo remote oglasa: kad ih nema, `latest --rad remote` vraća `NOT_FOUND`; za remote poslove koristi `joberty --location "Remote (Serbia)"`.
- `factcheck`: članci sa `istinomer.rs` idu preko web rute jer je domen iza Cloudflare-a; `istinomer.org` daje HTML direktno.
- `helloworld wage` vraća statistiku jedne pozicije u EUR, onako kako je sajt objavljuje; slug pošalji kao na sajtu (`senior-backend-developer`).
- `nekretnine`: `latest` i `watch` pokrivaju samo 4zida; CityExpert i nekretnine.rs pokrivaju `search` i `read`.
```

```
## Napomene o platformama

- Startit ima malo remote oglasa: kad ih nema, `latest --rad remote` vraća `NOT_FOUND`; za remote poslove koristi `joberty --location "Remote (Serbia)"`.
- `poslodavac reviews <kompanija>` spaja utiske sa HelloWorld.rs i Joberty-ja (`--source` uzima jedan sajt); `search` pronalazi kompaniju pod nazivom koji sajt koristi, a `read` čita stranicu kompanije. Ocene su skala samog sajta; to su utisci zaposlenih i kandidata, a ne zvanični podaci. Joberty bez prijave daje samo dva najnovija utiska svake vrste.
- `factcheck`: članci sa `istinomer.rs` idu preko web rute jer je domen iza Cloudflare-a; `istinomer.org` daje HTML direktno.
- `helloworld wage` vraća statistiku jedne pozicije u EUR, onako kako je sajt objavljuje; slug pošalji kao na sajtu (`senior-backend-developer`).
- `nekretnine`: `latest` i `watch` pokrivaju samo 4zida; CityExpert i nekretnine.rs pokrivaju `search` i `read`.
```

<!-- replace: agent_reach/skill/SKILL_en.md -->
```
  Read-only: search, read, comments, subtitles. Use when the
  user mentions or pastes a link from Serbian sources: N1, RTS, Danas, Nova, Vreme, RSE, BIRN
  (news); Raskrikavanje, Istinomer (fact-checks); Infostud, Startit, Joberty, HelloWorld.rs
  (jobs, salaries); Fond za inovacionu delatnost (startup funding); 4zida, CityExpert,
  nekretnine.rs (real estate); EPS (power outages); NBS (exchange rates); RHMZ (weather);
  data.gov.rs (open data); KupujemProdajem, PolovniAutomobili (classifieds); TikTok trending
  songs; or from X/Twitter, Reddit, YouTube (subtitles, transcripts), GitHub, Hacker News,
  OSV (package vulnerabilities), LinkedIn, Instagram, Facebook; or says "search, look up, read this" while your own web search or fetch
  fails or misses the body; or wants to install, add or remove a platform, log in or out, check
  status, update or uninstall Agent Reach. Never posts, comments, likes or messages; never logs
  in for the user or asks for passwords. Public content: prefer your own tools; Reach fills the
  gaps.
```

```
  Read-only: search, read, comments, subtitles. Use when the
  user mentions or pastes a link from Serbian sources: N1, RTS, Danas, Nova, Vreme, RSE, BIRN
  (news); Raskrikavanje, Istinomer (fact-checks); Infostud, Startit, Joberty, HelloWorld.rs
  (jobs, salaries, reviews); Fond za inovacionu delatnost (startup funding); 4zida, CityExpert,
  nekretnine.rs (real estate); EPS (power outages); NBS (exchange rates); RHMZ (weather);
  data.gov.rs (open data); KupujemProdajem, PolovniAutomobili (classifieds); TikTok trends; or from X/Twitter, Reddit, YouTube (subtitles, transcripts), GitHub, Hacker News,
  InfoQ, OSV (package vulnerabilities), LinkedIn, Instagram, Facebook; or says "search, look up,
  read this" when your own search or fetch fails or misses the body; or wants to install, add or remove a platform, log in or out, check
  status, update or uninstall Agent Reach. Never posts, comments, likes or messages; never logs
  in for the user or asks for passwords. Public content: prefer your own tools; Reach fills the
  gaps.
```

<!-- replace: agent_reach/skill/SKILL_en.md -->
```
## Platform notes

- Startit has few remote listings: when there are none, `latest --rad remote` returns `NOT_FOUND`; for remote jobs use `joberty --location "Remote (Serbia)"`.
- `factcheck`: articles on `istinomer.rs` go through the web route because the domain sits behind Cloudflare; `istinomer.org` serves HTML directly.
- `helloworld wage` returns the statistics of one role in EUR, as the site publishes them; send the slug as on the site (`senior-backend-developer`).
- `nekretnine`: `latest` and `watch` cover 4zida only; CityExpert and nekretnine.rs are covered by `search` and `read`.
```

```
## Platform notes

- Startit has few remote listings: when there are none, `latest --rad remote` returns `NOT_FOUND`; for remote jobs use `joberty --location "Remote (Serbia)"`.
- `poslodavac reviews <company>` merges reviews from HelloWorld.rs and Joberty (`--source` keeps one site); `search` finds a company under the name the site uses, and `read` reads a company page. Ratings are each site's own scale; these are employee and candidate opinions, not official data. Without a login Joberty gives only the two newest reviews of each type.
- `factcheck`: articles on `istinomer.rs` go through the web route because the domain sits behind Cloudflare; `istinomer.org` serves HTML directly.
- `helloworld wage` returns the statistics of one role in EUR, as the site publishes them; send the slug as on the site (`senior-backend-developer`).
- `nekretnine`: `latest` and `watch` cover 4zida only; CityExpert and nekretnine.rs are covered by `search` and `read`.
```

<!-- replace: README.md -->
````
```

Napomena: remote oglasi na Startitu su retki — kada ih nema, komanda vraća jasan `NOT_FOUND`, a za remote koristite Joberty filter ispod.

#### joberty — IT poslovi (Joberty)

````

````
```

Napomena: remote oglasi na Startitu su retki — kada ih nema, komanda vraća jasan `NOT_FOUND`, a za remote koristite Joberty filter ispod.

#### poslodavac — utisci o poslodavcima (HelloWorld.rs, Joberty)

Utisci zaposlenih i iskustva sa intervjua o kompanijama, sa dva sajta koja ih objavljuju bez prijave: HelloWorld.rs (javan HTML) i Joberty (javni JSON API, sa utiscima o firmi, intervjuima, kulturom i platama). Naziv kompanije se traži na svakom sajtu posebno, pa `reviews` spaja ono što oba znaju.

- `reviews <kompanija> [limit] [source]` — utisci i iskustva sa intervjua: pozicija, ocena (skala 1–5), preporuka, plusevi i minusi, odgovor kompanije. `source` = `helloworld` | `joberty`.
- `search <kompanija> [limit]` — kompanije na oba sajta, sa ocenom i brojem utisaka.
- `read <url>` — utisci sa stranice kompanije (`helloworld.rs/kompanija/...` ili `joberty.com/sr/it-company/...`).

```bash
agent-reach poslodavac reviews Endava --limit 6 --text
agent-reach poslodavac reviews "Vega IT" --source helloworld
agent-reach poslodavac search HTEC
agent-reach read https://www.helloworld.rs/kompanija/Endava/36/utisci
```

Napomena: to su mišljenja zaposlenih i kandidata onako kako su objavljena, a ne zvanični podaci. Joberty bez prijave daje samo dva najnovija utiska svake vrste (o firmi, intervju, kultura, plata…), najviše dvanaest; naziv kompanije se traži po srpskim podružnicama prvo, jer Joberty istu firmu vodi po državama.

#### joberty — IT poslovi (Joberty)

````

<!-- replace: docs/README_en.md -->
````
```

Note: remote listings on Startit are rare — when there are none the command returns a clear `NOT_FOUND`; use the Joberty filter below for remote work.

#### joberty — IT jobs (Joberty)

````

````
```

Note: remote listings on Startit are rare — when there are none the command returns a clear `NOT_FOUND`; use the Joberty filter below for remote work.

#### poslodavac — employer reviews (HelloWorld.rs, Joberty)

Employee reviews and interview experiences about companies, from the two sites that publish them without a login: HelloWorld.rs (public HTML) and Joberty (public JSON API, with reviews about the company, interviews, culture and salaries). The company name is looked up on each site separately, so `reviews` merges what both know.

- `reviews <company> [limit] [source]` — reviews and interview experiences: position, rating (1–5 scale), recommendation, pros and cons, company reply. `source` = `helloworld` | `joberty`.
- `search <company> [limit]` — companies on both sites, with their rating and review count.
- `read <url>` — the reviews of a company page (`helloworld.rs/kompanija/...` or `joberty.com/sr/it-company/...`).

```bash
agent-reach poslodavac reviews Endava --limit 6 --text
agent-reach poslodavac reviews "Vega IT" --source helloworld
agent-reach poslodavac search HTEC
agent-reach read https://www.helloworld.rs/kompanija/Endava/36/utisci
```

Note: these are employee and candidate opinions as published, not official data. Without a login Joberty gives only the two newest reviews of each type (about the company, interview, culture, salary…), twelve at most; a company name is matched against Serbian offices first, because Joberty lists the same company per country.

#### joberty — IT jobs (Joberty)

````

<!-- replace: llms.txt -->
```text

## Channels

- default: web, youtube, github (repository search and reads, plus `code` search that needs a login and allows 10 requests per minute), hackernews, packagehealth, news, factcheck, infostud, startit, joberty, helloworld, startutfunds, nekretnine, struja, kurs, vreme, opendata (web is a fallback when the agent's own search/fetch fails; news covers 17 outlets (N1 Info, RTS, Danas, Nova.rs, Vreme, Radio Slobodna Evropa, BIRN, Politika, Blic, B92, Nedeljnik, KRIK, CINS, Cenzolovka, Radar, Netokracija, Bizlife) with a `source` filter on `latest` that takes one outlet, a group (istrazivacko, biznis) or a comma list; factcheck covers Raskrikavanje and Istinomer as a verification channel; infostud covers Serbian job listings; startit covers Startit Poslovi IT jobs with rad=remote/hibrid/onsite and seniority filters; joberty covers Joberty IT jobs through its public JSON API, including location=Remote (Serbia); helloworld covers HelloWorld.rs IT jobs plus published salary statistics per role (`wage`); startutfunds covers Serbian startup funding — official Innovation Fund (FID) programs with amounts and eligibility, plus scoped web search of funding sources; nekretnine covers Serbian real estate — 4zida.rs, CityExpert and nekretnine.rs listings with prices, and a `watch` action that returns only listings not seen by the previous run (new-listing alerts); struja covers EPS Distribucija planned power outages for Belgrade, Novi Sad, Kragujevac, Niš and Kraljevo, today to +3 days, with `latest` by region/day and `search` by street in Latin or Cyrillic; kurs covers the official National Bank of Serbia exchange rates — middle, foreign-currency and cash lists for any day up to today, and `convert` between dinars and other currencies, with kurs.resenje.org as fallback; vreme covers the weather — an Open-Meteo forecast and European air-quality index for any place in Latin, Cyrillic or lat,lon (free API for non-commercial use, CC BY 4.0), and the official RHMZ warnings for Serbia's eleven regions through Meteoalarm; opendata covers data.gov.rs, the Serbian open data portal — dataset search in Latin or Cyrillic (a Latin query also runs in Cyrillic, because the portal indexes Cyrillic) and `read` for a dataset's resource download links; hackernews covers Hacker News through the public Algolia API — story/comment/Show HN/Ask HN search, the front page (`top`) and a story with its comment tree; infoq covers InfoQ software news through its public RSS feed — the latest articles with a topic filter (`--topic`, a substring of the free-form tags) and single-article reads (`read`); packagehealth covers known vulnerabilities from OSV.dev — advisories for a package or one version with the versions that fix them, PyPI by default plus npm, Go, crates.io, Maven and others; an empty result is not proof that a package is safe)
- optional: reddit, linkedin
- experimental: twitter, facebook, instagram, polovniautomobili (Serbian used-car classifieds, read through Jina Reader), kupujemprodajem (Serbian classifieds, server-rendered search JSON; personal low-rate use — the site's robots.txt bans AI crawlers), tiktokcharts (TikTok trending songs top-10 chart from tokchart.com, public site, no login)

```

```text

## Channels

- default: web, youtube, github (repository search and reads, plus `code` search that needs a login and allows 10 requests per minute), hackernews, packagehealth, news, factcheck, infostud, startit, joberty, helloworld, startutfunds, nekretnine, struja, kurs, vreme, opendata (web is a fallback when the agent's own search/fetch fails; news covers 17 outlets (N1 Info, RTS, Danas, Nova.rs, Vreme, Radio Slobodna Evropa, BIRN, Politika, Blic, B92, Nedeljnik, KRIK, CINS, Cenzolovka, Radar, Netokracija, Bizlife) with a `source` filter on `latest` that takes one outlet, a group (istrazivacko, biznis) or a comma list; factcheck covers Raskrikavanje and Istinomer as a verification channel; infostud covers Serbian job listings; startit covers Startit Poslovi IT jobs with rad=remote/hibrid/onsite and seniority filters; poslodavac covers employer reviews and interview experiences from HelloWorld.rs company pages and Joberty's public reviews API (the two newest of each type without a login) — `reviews` of one company from both sites (or `--source`), company `search` and `read` of a company page; joberty covers Joberty IT jobs through its public JSON API, including location=Remote (Serbia); helloworld covers HelloWorld.rs IT jobs plus published salary statistics per role (`wage`); startutfunds covers Serbian startup funding — official Innovation Fund (FID) programs with amounts and eligibility, plus scoped web search of funding sources; nekretnine covers Serbian real estate — 4zida.rs, CityExpert and nekretnine.rs listings with prices, and a `watch` action that returns only listings not seen by the previous run (new-listing alerts); struja covers EPS Distribucija planned power outages for Belgrade, Novi Sad, Kragujevac, Niš and Kraljevo, today to +3 days, with `latest` by region/day and `search` by street in Latin or Cyrillic; kurs covers the official National Bank of Serbia exchange rates — middle, foreign-currency and cash lists for any day up to today, and `convert` between dinars and other currencies, with kurs.resenje.org as fallback; vreme covers the weather — an Open-Meteo forecast and European air-quality index for any place in Latin, Cyrillic or lat,lon (free API for non-commercial use, CC BY 4.0), and the official RHMZ warnings for Serbia's eleven regions through Meteoalarm; opendata covers data.gov.rs, the Serbian open data portal — dataset search in Latin or Cyrillic (a Latin query also runs in Cyrillic, because the portal indexes Cyrillic) and `read` for a dataset's resource download links; hackernews covers Hacker News through the public Algolia API — story/comment/Show HN/Ask HN search, the front page (`top`) and a story with its comment tree; infoq covers InfoQ software news through its public RSS feed — the latest articles with a topic filter (`--topic`, a substring of the free-form tags) and single-article reads (`read`); packagehealth covers known vulnerabilities from OSV.dev — advisories for a package or one version with the versions that fix them, PyPI by default plus npm, Go, crates.io, Maven and others; an empty result is not proof that a package is safe)
- optional: reddit, linkedin
- experimental: twitter, facebook, instagram, polovniautomobili (Serbian used-car classifieds, read through Jina Reader), kupujemprodajem (Serbian classifieds, server-rendered search JSON; personal low-rate use — the site's robots.txt bans AI crawlers), tiktokcharts (TikTok trending songs top-10 chart from tokchart.com, public site, no login)

```

<!-- replace: CHANGELOG.md -->
```
- Novi svetski kanali: `hackernews` (pretraga priča i komentara, naslovna strana, priča sa komentarima, preko javnog Algolia API-ja) i `packagehealth` (poznate ranjivosti paketa ili verzije iz OSV.dev, sa verzijama koje ih ispravljaju; PyPI, npm, Go, crates.io, Maven…). Stack Overflow, recenzije iz App Store-a i deps.dev su izostavljeni jer ih robots.txt zabranjuje.
- Novi svetski kanal `infoq`: najnoviji članci InfoQ-a iz javnog RSS feeda, sa opcionalnim filterom teme (`--topic` traži deo slobodne oznake), i čitanje jednog članka.
- `github code` traži tekst u fajlovima na GitHub-u, sa opcionalnim filterom jezika (`--lang`) i repozitorijuma (`--repo`); traži prijavu (gh ili token) i dozvoljava 10 zahteva u minuti, a bez prijave vraća `NEED_SETUP` sa uputstvom.

English:

```

```
- Novi svetski kanali: `hackernews` (pretraga priča i komentara, naslovna strana, priča sa komentarima, preko javnog Algolia API-ja) i `packagehealth` (poznate ranjivosti paketa ili verzije iz OSV.dev, sa verzijama koje ih ispravljaju; PyPI, npm, Go, crates.io, Maven…). Stack Overflow, recenzije iz App Store-a i deps.dev su izostavljeni jer ih robots.txt zabranjuje.
- Novi svetski kanal `infoq`: najnoviji članci InfoQ-a iz javnog RSS feeda, sa opcionalnim filterom teme (`--topic` traži deo slobodne oznake), i čitanje jednog članka.
- `github code` traži tekst u fajlovima na GitHub-u, sa opcionalnim filterom jezika (`--lang`) i repozitorijuma (`--repo`); traži prijavu (gh ili token) i dozvoljava 10 zahteva u minuti, a bez prijave vraća `NEED_SETUP` sa uputstvom.
- Novi kanal `poslodavac`: utisci zaposlenih i iskustva sa intervjua o kompanijama sa HelloWorld.rs i Joberty-ja, sa pretragom kompanije na oba sajta i čitanjem stranice kompanije. ogledalofirme.com je izostavljen jer objavljuje premalo javnih podataka.

English:

```

<!-- replace: CHANGELOG.md -->
```
- New global channels: `hackernews` (story and comment search, the front page and a story with its comments, through the public Algolia API) and `packagehealth` (known vulnerabilities of a package or version from OSV.dev, with the versions that fix them; PyPI, npm, Go, crates.io, Maven…). Stack Overflow, App Store reviews and deps.dev are left out because their robots.txt disallows them.
- A new global channel `infoq`: the latest InfoQ articles from its public RSS feed, with an optional topic filter (`--topic` matches part of a free-form tag), and single-article reads.
- `github code` searches text in files on GitHub, with an optional language (`--lang`) and repository (`--repo`) filter; it needs a login (gh or a token) and allows 10 requests per minute, and without a login it returns `NEED_SETUP` with guidance.

---

```

```
- New global channels: `hackernews` (story and comment search, the front page and a story with its comments, through the public Algolia API) and `packagehealth` (known vulnerabilities of a package or version from OSV.dev, with the versions that fix them; PyPI, npm, Go, crates.io, Maven…). Stack Overflow, App Store reviews and deps.dev are left out because their robots.txt disallows them.
- A new global channel `infoq`: the latest InfoQ articles from its public RSS feed, with an optional topic filter (`--topic` matches part of a free-form tag), and single-article reads.
- `github code` searches text in files on GitHub, with an optional language (`--lang`) and repository (`--repo`) filter; it needs a login (gh or a token) and allows 10 requests per minute, and without a login it returns `NEED_SETUP` with guidance.
- A new channel `poslodavac`: employee reviews and interview experiences from HelloWorld.rs and Joberty, with a company search across both sites and company-page reads. ogledalofirme.com is left out because it publishes too little public data.

---

```

<!-- replace: docs/tutorials.md -->
```
| „Koliko je 250 evra u dinarima po kursu NBS?“ | `agent-reach kurs convert 250 evra` |
| „Kakvo će vreme biti vikendom na Zlatiboru?“ | `agent-reach vreme forecast Zlatibor --days 4` |
| „Da li je danas vazduh u Beogradu loš?“ | `agent-reach vreme air Beograd` |
| „Nađi otvorene podatke o budžetu Kragujevca.“ | `agent-reach opendata search "budžet Kragujevca"` |
| „Ima li državnih fondova za moj startap?“ | `agent-reach startutfunds programs` |
| „Prepiši mi titl sa ovog YouTube videa.“ | `agent-reach youtube subtitle <link> --lang sr` |
```

```
| „Koliko je 250 evra u dinarima po kursu NBS?“ | `agent-reach kurs convert 250 evra` |
| „Kakvo će vreme biti vikendom na Zlatiboru?“ | `agent-reach vreme forecast Zlatibor --days 4` |
| „Da li je danas vazduh u Beogradu loš?“ | `agent-reach vreme air Beograd` |
| „Kakvi su utisci zaposlenih o Endavi?“ | `agent-reach poslodavac reviews Endava --text` |
| „Nađi otvorene podatke o budžetu Kragujevca.“ | `agent-reach opendata search "budžet Kragujevca"` |
| „Ima li državnih fondova za moj startap?“ | `agent-reach startutfunds programs` |
| „Prepiši mi titl sa ovog YouTube videa.“ | `agent-reach youtube subtitle <link> --lang sr` |
```

<!-- replace: docs/tutorials_en.md -->
```
| "How much is 250 euros in dinars at the NBS rate?" | `agent-reach kurs convert 250 evra` |
| "What will the weather be like on Zlatibor this weekend?" | `agent-reach vreme forecast Zlatibor --days 4` |
| "Is the air in Belgrade bad today?" | `agent-reach vreme air Beograd` |
| "Find open data on the Kragujevac budget." | `agent-reach opendata search "budžet Kragujevca"` |
| "Are there public funds for my startup?" | `agent-reach startutfunds programs` |
| "Transcribe the subtitles of this YouTube video." | `agent-reach youtube subtitle <link> --lang sr` |
```

```
| "How much is 250 euros in dinars at the NBS rate?" | `agent-reach kurs convert 250 evra` |
| "What will the weather be like on Zlatibor this weekend?" | `agent-reach vreme forecast Zlatibor --days 4` |
| "Is the air in Belgrade bad today?" | `agent-reach vreme air Beograd` |
| "What do employees say about Endava?" | `agent-reach poslodavac reviews Endava --text` |
| "Find open data on the Kragujevac budget." | `agent-reach opendata search "budžet Kragujevca"` |
| "Are there public funds for my startup?" | `agent-reach startutfunds programs` |
| "Transcribe the subtitles of this YouTube video." | `agent-reach youtube subtitle <link> --lang sr` |
```


- [ ] **Step 4: run the gates and see them green**

```bash
.venv/bin/python -m pytest tests -q -p no:cacheprovider
.venv/bin/ruff check .
.venv/bin/mypy agent_reach
```

Expected: `1139 passed in 24.39s`, `All checks passed!`, `Success: no issues found in 63 source files`.

## Final check

- [ ] **The three gates, once more on the finished branch**

```bash
.venv/bin/python -m pytest tests -q -p no:cacheprovider
.venv/bin/ruff check .
.venv/bin/mypy agent_reach
```

Expected: `1139 passed in 24.39s`, `All checks passed!`, `Success: no issues found in 63 source files`.

- [ ] **A look at the result, in a throwaway `HOME` so that nothing is written into the real `~/.agent-reach`**

Run: `HOME=$(mktemp -d) AGENT_REACH_NO_UPDATE_CHECK=1 .venv/bin/agent-reach channels | .venv/bin/python -c "import json,sys; d=json.load(sys.stdin); names=[c['name'] for c in d['channels']]; print(len(names), names)"`
Expected: `27 ['news', 'factcheck', 'infostud', 'startit', 'poslodavac', 'joberty', 'helloworld', 'startutfunds', 'nekretnine', 'struja', 'kurs', 'vreme', 'opendata', 'kupujemprodajem', 'polovniautomobili', 'tiktokcharts', 'github', 'youtube', 'web', 'hackernews', 'infoq', 'packagehealth', 'reddit', 'linkedin', 'twitter', 'facebook', 'instagram']`.

- [ ] **The live checks, once, by hand**

Run: `agent-reach check infoq poslodavac github --text` with the real `HOME`, once.
`github code` needs the user's gh login or a token; without either it reports `NEED_SETUP` and that is the correct result, not a failure of this plan. The live calls behind this plan were made on 2026-12-21 and 2026-12-22 from a scratch tree: every action of the three returned items.
