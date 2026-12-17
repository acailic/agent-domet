# -*- coding: utf-8 -*-
"""Dedicated tests for the ``news`` channel (N1 Info + RTS).

The channel has three backends: an Exa-scoped search, an N1 RSS + RTS listing
merge for ``latest``, and direct HTML extraction for ``read``. All tests stub
the network layer (``news._fetch`` / ``web._exa_call``) so shaping logic runs
offline; the live smoke test is ``agent-reach check news --text``.
"""

from unittest.mock import patch

import pytest

from agent_reach.channels import news as news_mod
from agent_reach.channels.news import NewsChannel
from agent_reach.runtime.dispatch import run_action
from agent_reach.runtime.result import BAD_INPUT, NOT_FOUND, UPSTREAM_BROKEN, ReachError

# --- can_handle ---


def test_can_handle_matches_news_hosts():
    ch = NewsChannel()
    for url in [
        "https://n1info.rs/biznis/prica/",
        "https://www.n1info.rs/vesti/prica/",
        "https://rs.n1info.com/vesti/prica/",
        "https://www.rts.rs/vesti/drustvo/123/prica.html",
        "https://rts.rs/vesti/drustvo/123/prica.html",
        "https://www.danas.rs/vesti/prica/",
        "https://nova.rs/vesti/prica/",
        "https://www.vreme.com/vesti/prica/",
        "https://www.slobodnaevropa.org/a/prica/32/",
        "https://balkaninsight.com/2026/12/14/prica/",
    ]:
        assert ch.can_handle(url) is True, url
    for url in ["https://example.com", "https://rts.rs.evil.test/x", "https://n1info.rs.evil.test/",
                "https://danas.rs.evil.test/", "https://balkaninsight.com.evil.test/", ""]:
        assert ch.can_handle(url) is False, url


# --- RSS parsing ---


RSS_SAMPLE = """<?xml version="1.0"?>
<rss version="2.0"><channel><title>N1</title>
<item>
  <title>Prva vest</title>
  <link>https://n1info.rs/vesti/prva-vest/</link>
  <description><![CDATA[<p>Sadržaj prve vesti.</p>]]></description>
  <pubDate>Mon, 14 Dec 2026 08:51:46 +0000</pubDate>
</item>
<item>
  <title>Druga vest</title>
  <link>https://n1info.rs/english/second/</link>
  <description></description>
  <pubDate>not-a-date</pubDate>
</item>
</channel></rss>"""


def test_parse_n1_feed_maps_fields():
    items = news_mod._parse_n1_feed(RSS_SAMPLE)
    assert len(items) == 2
    first = items[0]
    assert first["title"] == "Prva vest"
    assert first["url"] == "https://n1info.rs/vesti/prva-vest/"
    assert first["published_at"] == "2026-12-14T08:51:46Z"
    assert "Sadržaj prve vesti" in first["text"]
    assert first["raw"]["source"] == "n1-rss"
    assert items[1]["published_at"] is None


def test_parse_n1_feed_rejects_invalid_xml():
    with pytest.raises(ReachError) as exc:
        news_mod._parse_n1_feed("<rss><unclosed>")
    assert exc.value.code == UPSTREAM_BROKEN


# --- RTS listing parsing ---


RTS_LISTING_SAMPLE = """
<a class="largeThumb" href="/vesti/drustvo/6108334/prica.html" title="Naslov priče">x</a>
<a href="/vesti/drustvo/6108334/prica.html" title="Naslov priče">duplikat</a>
<a href="/vesti/drustvo.html" title="Rubrika">nav</a>
<a href="/vesti/EU-mogucnosti-2026/5931415/eu-pratica.html" title="EU priča">y</a>
"""


def test_parse_rts_listing_keeps_only_article_links():
    items = news_mod._parse_rts_listing(RTS_LISTING_SAMPLE)
    assert [i["url"] for i in items] == [
        "https://www.rts.rs/vesti/drustvo/6108334/prica.html",
        "https://www.rts.rs/vesti/EU-mogucnosti-2026/5931415/eu-pratica.html",
    ]
    assert items[0]["title"] == "Naslov priče"
    assert items[0]["published_at"] is None


# --- article text extraction ---


ARTICLE_HTML = """
<html><head>
<meta property="og:title" content="Naslov članka">
<script type="application/ld+json">{"headline": "x", "datePublished": "2026-12-14T08:51:46.825520+00:00"}</script>
</head><body>
<p>Kratak.</p>
<p>We use cookies and google analytics tool to optimize the delivery of digital advertising.</p>
<p>Вести Политика | Председнички избори 2026 | Регион | Свет | Србија данас | Хроника | Друштво</p>
<p>Ово је прва дуга реченица тела приче која је значно дуга од осамдесет карактера и треба нам за тест екстракције.</p>
<p>Ово је друга дуга реченица тела приче која се наставља и такође је потребна да би тест прошао успешно.</p>
</body></html>"""


def test_extract_article_text_filters_boilerplate():
    text = news_mod._extract_article_text(ARTICLE_HTML)
    assert "cookies" not in text
    assert "|" not in text
    assert "Kratak." not in text
    assert "прва дуга реченица" in text
    assert "друга дуга реченица" in text


def test_read_article_extracts_metadata():
    ch = NewsChannel()
    with patch.object(news_mod, "_fetch", return_value=ARTICLE_HTML):
        items = ch._read_article(target="https://n1info.rs/vesti/clanka/", timeout=10)
    assert len(items) == 1
    assert items[0]["title"] == "Naslov članka"
    assert items[0]["published_at"] == "2026-12-14T08:51:46Z"
    assert items[0]["url"] == "https://n1info.rs/vesti/clanka/"


def test_read_article_raises_when_body_too_short():
    ch = NewsChannel()
    with patch.object(news_mod, "_fetch", return_value="<html><body><p>Short.</p></body></html>"):
        with pytest.raises(ReachError) as exc:
            ch._read_article(target="https://www.rts.rs/vesti/drustvo/1/x.html", timeout=10)
    assert exc.value.code == UPSTREAM_BROKEN


def test_read_article_rejects_foreign_hosts():
    ch = NewsChannel()
    with patch.object(news_mod, "_fetch") as fetch:
        with pytest.raises(ReachError) as exc:
            ch._read_article(target="https://example.com/vesti/clanka/", timeout=10)
    assert exc.value.code == BAD_INPUT
    fetch.assert_not_called()


# --- latest merge ---


def test_latest_single_source_returns_only_that_source():
    ch = NewsChannel()
    with patch.object(news_mod, "_fetch", return_value=RSS_SAMPLE):
        items = ch._latest(limit=10, timeout=10, source="n1")
    assert len(items) == 2
    assert all(i["raw"]["source"] == "n1-rss" for i in items)


def test_latest_merges_all_sources_and_survives_one_failure():
    ch = NewsChannel()
    with patch.object(news_mod, "_fetch", return_value=RSS_SAMPLE):
        items = ch._latest(limit=100, timeout=10)
    sources = {i["raw"]["source"] for i in items}
    # Every RSS-backed source contributes; the RTS listing scrape finds no
    # article links in an RSS document and contributes nothing.
    assert {"n1-rss", "danas-rss", "nova-rss", "vreme-rss", "rse-rss", "birn-rss"} <= sources

    def fail_n1(timeout):
        raise ReachError(UPSTREAM_BROKEN, "N1 down")

    with patch.object(NewsChannel, "_n1_latest", staticmethod(fail_n1)), \
         patch.object(news_mod, "_fetch", return_value=RTS_LISTING_SAMPLE):
        items = ch._latest(limit=100, timeout=10)
    assert len(items) == 2
    assert all(i["raw"]["source"] == "rts-listing" for i in items)


def test_latest_fails_when_all_sources_fail():
    ch = NewsChannel()
    with patch.object(news_mod, "_fetch", side_effect=ReachError(UPSTREAM_BROKEN, "all down")):
        with pytest.raises(ReachError):
            ch._latest(limit=5, timeout=10)


def test_latest_rejects_unknown_source():
    out = run_action(NewsChannel(), "latest", {"source": "index-tv"})
    assert out["ok"] is False
    assert out["error"]["code"] == BAD_INPUT


def test_latest_through_dispatcher_respects_limit():
    with patch.object(news_mod, "_fetch", return_value=RSS_SAMPLE):
        out = run_action(NewsChannel(), "latest", {"limit": 1})
    assert out["ok"] is True
    assert out["backend"] == "news-sites"
    assert len(out["items"]) == 1


# --- search ---


EXA_TEXT = (
    "Title: Prvi\nURL: https://www.rts.rs/vesti/a/1/a.html\nPublished: 2026-12-01\n\n"
    "Title: Drugi\nURL: https://example.com/x\nPublished: 2026-12-02\n\n"
    "Title: Treći\nURL: https://n1info.rs/vesti/b/\nPublished: 2026-12-03\n"
)


def test_search_filters_to_news_hosts():
    ch = NewsChannel()
    with patch("agent_reach.channels.web._exa_call", return_value=EXA_TEXT) as call:
        items = ch._search(query="kipar", limit=5, timeout=10)
    assert [i["url"] for i in items] == [
        "https://www.rts.rs/vesti/a/1/a.html",
        "https://n1info.rs/vesti/b/",
    ]
    assert "n1info.rs" in call.call_args.args[1]["objective"]
    assert "rts.rs" in call.call_args.args[1]["objective"]


def test_search_without_in_scope_results_raises_not_found():
    ch = NewsChannel()
    outside = "Title: X\nURL: https://example.com/x\nPublished: 2026-12-02\n"
    with patch("agent_reach.channels.web._exa_call", return_value=outside):
        with pytest.raises(ReachError) as exc:
            ch._search(query="kipar", limit=5, timeout=10)
    assert exc.value.code == NOT_FOUND


# --- dispatcher wiring ---


def test_search_rejects_missing_query_before_network():
    out = run_action(NewsChannel(), "search", {})
    assert out["ok"] is False
    assert out["error"]["code"] == BAD_INPUT


def test_read_via_dispatcher_rejects_foreign_url():
    out = run_action(NewsChannel(), "read", {"target": "https://example.com/"})
    assert out["ok"] is False
    assert out["error"]["code"] == BAD_INPUT