# -*- coding: utf-8 -*-
"""Tests for the ``factcheck`` channel (Raskrikavanje + Istinomer RSS).

All tests stub the network layer (``factcheck._fetch`` / ``web._exa_call``)
so shaping logic runs offline; the live smoke test is
``agent-reach check factcheck --text``.
"""

from unittest.mock import patch

import pytest

from agent_reach.channels import factcheck as fc_mod
from agent_reach.channels.factcheck import FactcheckChannel
from agent_reach.runtime.dispatch import run_action
from agent_reach.runtime.result import BAD_INPUT, UPSTREAM_BROKEN, ReachError

RSS_SAMPLE = """<?xml version="1.0"?>
<rss version="2.0"><channel><title>Fact-check</title>
<item>
  <title>Was X really true?</title>
  <link>https://raskrikavanje.rs/prica/</link>
  <description><![CDATA[<p>Sadržaj fact-checka.</p>]]></description>
  <pubDate>Mon, 14 Dec 2026 08:51:46 +0000</pubDate>
</item>
<item>
  <title>Drugi nalaz</title>
  <link>https://istinomer.org/analize/drugi/</link>
  <description></description>
  <pubDate>not-a-date</pubDate>
</item>
</channel></rss>"""


def test_can_handle_matches_factcheck_hosts():
    ch = FactcheckChannel()
    for url in [
        "https://raskrikavanje.rs/prica/",
        "https://www.raskrikavanje.rs/prica/",
        "https://istinomer.org/analize/prica/",
        "https://www.istinomer.rs/analize/prica/",
    ]:
        assert ch.can_handle(url) is True, url
    for url in ["https://example.com", "https://istinomer.org.evil.test/", ""]:
        assert ch.can_handle(url) is False, url


def test_latest_merges_feeds_and_survives_one_failure():
    ch = FactcheckChannel()
    with patch.object(fc_mod, "_fetch", return_value=RSS_SAMPLE):
        items = ch._latest(limit=10, timeout=10)
    sources = {i["raw"]["source"] for i in items}
    assert sources == {"raskrikavanje-rss", "istinomer-rss"}
    assert items[0]["title"] == "Was X really true?"
    assert items[0]["published_at"] == "2026-12-14T08:51:46Z"
    assert items[1]["published_at"] is None

    calls = {"n": 0}

    def flaky(url, timeout):
        calls["n"] += 1
        if calls["n"] == 1:
            raise ReachError(UPSTREAM_BROKEN, "feed down")
        return RSS_SAMPLE

    with patch.object(fc_mod, "_fetch", side_effect=flaky):
        items = ch._latest(limit=10, timeout=10)
    assert items  # the second feed still answers


def test_latest_fails_when_all_feeds_fail():
    ch = FactcheckChannel()
    with patch.object(fc_mod, "_fetch", side_effect=ReachError(UPSTREAM_BROKEN, "down")):
        with pytest.raises(ReachError):
            ch._latest(limit=5, timeout=10)


EXA_TEXT = (
    "Title: Prvi\nURL: https://raskrikavanje.rs/prica/\nPublished: 2026-12-01\n\n"
    "Title: Drugi\nURL: https://example.com/x\nPublished: 2026-12-02\n\n"
    "Title: Treći\nURL: https://www.istinomer.rs/analize/drugi/\nPublished: 2026-12-03\n"
)


def test_search_filters_to_factcheck_hosts():
    ch = FactcheckChannel()
    with patch("agent_reach.channels.web._exa_call", return_value=EXA_TEXT) as call:
        items = ch._search(query="izborne prevare", limit=5, timeout=10)
    assert [i["url"] for i in items] == [
        "https://raskrikavanje.rs/prica/",
        "https://www.istinomer.rs/analize/drugi/",
    ]
    assert "raskrikavanje.rs" in call.call_args.args[1]["objective"]


ARTICLE_HTML = """
<html><head>
<meta property="og:title" content="Naslov fact-checka">
<script type="application/ld+json">{"headline": "x", "datePublished": "2026-12-14T08:51:46.825520+00:00"}</script>
</head><body>
<p>Kratak.</p>
<p>Ovo je dugačak pasus body teksta fact-checka koji je znatno duži od osamdeset karaktera i treba za test.</p>
<p>Drugi dugačak pasus koji se nastavlja i takođe je potreban da bi test ekstrakcije prošao uspešno.</p>
</body></html>"""


def test_read_article_extracts_metadata():
    ch = FactcheckChannel()
    with patch.object(fc_mod, "_fetch", return_value=ARTICLE_HTML):
        items = ch._read_article(target="https://istinomer.org/analize/drugi/", timeout=10)
    assert len(items) == 1
    assert items[0]["title"] == "Naslov fact-checka"
    assert items[0]["published_at"] == "2026-12-14T08:51:46Z"


def test_read_article_rejects_foreign_hosts():
    ch = FactcheckChannel()
    with patch.object(fc_mod, "_fetch") as fetch:
        with pytest.raises(ReachError) as exc:
            ch._read_article(target="https://example.com/clanka/", timeout=10)
    assert exc.value.code == BAD_INPUT
    fetch.assert_not_called()


def test_read_through_dispatcher_respects_scope():
    with patch.object(fc_mod, "_fetch", return_value=ARTICLE_HTML):
        out = run_action(FactcheckChannel(), "read", {"target": "https://raskrikavanje.rs/prica/"})
    assert out["ok"] is True
    assert out["backend"] == "direct"