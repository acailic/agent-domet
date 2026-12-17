# -*- coding: utf-8 -*-
"""Tests for the ``startutfunds`` channel (Serbian startup funding).

Fixtures are modelled on real captures from inovacionifond.rs: the
program index (``li.fid-menu-item`` links) and a program page (``<main>``
with an h1, paragraphs, ul/li lists and a leaked PHP notice). Tests stub
``startutfunds._fetch`` and the Exa call and verify parsing, error
mapping and dispatcher wiring offline.
"""

from unittest.mock import patch

import pytest

from agent_reach.channels import startutfunds as sf
from agent_reach.channels.startutfunds import StartutfundsChannel
from agent_reach.runtime.dispatch import run_action
from agent_reach.runtime.result import BAD_INPUT, NOT_FOUND, UPSTREAM_BROKEN, ReachError

INDEX_PAGE = """
<html><body><ul>
<li class="fid-menu-item"><a href="/lat/program/ai-vauceri">AI vaučeri</a></li>
<li class="fid-menu-item"><a href="/lat/program/mini-grants">Mini Grants</a></li>
<li class="fid-menu-item"><a href="/lat/program/serbia-ventures">Serbia Ventures</a></li>
<li class="fid-menu-item"><a href="/lat/program/arhiva">Arhiva</a></li>
<li class="fid-menu-item"><a href="/lat/program/ai-vauceri">AI vaučeri</a></li>
<li class="other"><a href="/lat/o-fondu/o-fondu">O fondu</a></li>
</ul></body></html>
"""

PROGRAM_PAGE = """
<html><body><main>
<h1>PROGRAM SERBIA VENTURES</h1>
<p>Program je dizajniran da podstakne privatne investitore.</p>
<p>Notice</p>: Undefined property: stdClass::$Link in
/home/inovacio/domains/inovacionifond.rs/public_html/public/views/program-post.php
 on line
121
">
<a href="#">Saznajte više</a>
<p>O programu / Serbia Ventures</p>
<p>Kroz ovaj program, Fond za inovacionu delatnost će investirati u novoosnovane fondove.</p>
<p><strong>Iznos finansiranja:</strong></p>
<ul>
<li>Do 5,000,000 EUR po pojedinačnom fondu preduzetničkog kapitala</li>
</ul>
<p><strong>Uslovi podobnosti:</strong></p>
<ul>
<li>Društvo sa ograničenom odgovornošću uredno osnovano u Srbiji</li>
</ul>
</main></body></html>
"""


# --- can_handle ---


def test_can_handle_matches_fid_hosts():
    ch = StartutfundsChannel()
    assert ch.can_handle("https://www.inovacionifond.rs/lat/program/x") is True
    assert ch.can_handle("https://inovacionifond.rs/en/") is True
    for url in ["https://example.com", "https://inovacionifond.rs.evil.test/", ""]:
        assert ch.can_handle(url) is False, url


# --- program index ---


def test_programs_via_dispatcher():
    with patch.object(sf, "_fetch", return_value=INDEX_PAGE) as fetch:
        out = run_action(StartutfundsChannel(), "programs", {})
    assert out["ok"] is True
    assert out["backend"] == "fid-index"
    assert fetch.call_args.args[0] == sf._FID_INDEX
    titles = [i["title"] for i in out["items"]]
    assert titles == ["AI vaučeri", "Mini Grants", "Serbia Ventures"]
    assert out["items"][2]["url"] == "https://www.inovacionifond.rs/lat/program/serbia-ventures"


def test_programs_empty_index_raises_upstream_broken():
    with patch.object(sf, "_fetch", return_value="<html><body>nothing</body></html>"):
        with pytest.raises(ReachError) as exc:
            StartutfundsChannel()._programs(timeout=20)
    assert exc.value.code == UPSTREAM_BROKEN


# --- program page ---


def test_read_program_parses_content_and_drops_notice():
    with patch.object(sf, "_fetch", return_value=PROGRAM_PAGE):
        out = run_action(
            StartutfundsChannel(),
            "read",
            {"target": "https://www.inovacionifond.rs/lat/program/serbia-ventures"},
        )
    assert out["ok"] is True
    item = out["items"][0]
    assert item["title"] == "PROGRAM SERBIA VENTURES"
    assert "Do 5,000,000 EUR" in item["text"]
    assert "Uslovi podobnosti" in item["text"]
    assert "Notice" not in item["text"]
    assert "Undefined" not in item["text"]
    assert "program-post.php" not in item["text"]
    assert "Saznajte više" not in item["text"]
    assert "O programu /" not in item["text"]


def test_read_program_rejects_foreign_hosts():
    with patch.object(sf, "_fetch") as fetch:
        with pytest.raises(ReachError) as exc:
            StartutfundsChannel()._read_program(target="https://example.com/x", timeout=20)
    assert exc.value.code == BAD_INPUT
    fetch.assert_not_called()


def test_read_program_rejects_non_program_urls():
    with pytest.raises(ReachError) as exc:
        StartutfundsChannel()._read_program(
            target="https://www.inovacionifond.rs/lat/o-fondu/o-fondu", timeout=20
        )
    assert exc.value.code == BAD_INPUT


# --- scoped search ---

EXA_TEXT = (
    "Title: Fond za inovacionu delatnost\n"
    "URL: https://www.inovacionifond.rs/lat/program\n\n"
    "Title: Irrelevant\nURL: https://example.com/funds\n\n"
    "Title: Startap Portal\nURL: https://startap.gov.rs/investiranje/\n"
)


def test_search_filters_hosts_and_steers_objective():
    with patch("agent_reach.channels.web._exa_call", return_value=EXA_TEXT) as exa:
        items = StartutfundsChannel()._search(query="fondovi", limit=5, timeout=20)
    assert [i["url"] for i in items] == [
        "https://www.inovacionifond.rs/lat/program",
        "https://startap.gov.rs/investiranje/",
    ]
    assert "Serbia" in exa.call_args.args[1]["objective"]


def test_search_without_matching_results_raises_not_found():
    with patch(
        "agent_reach.channels.web._exa_call",
        return_value="Title: Irrelevant\nURL: https://example.com/a\n",
    ):
        with pytest.raises(ReachError) as exc:
            StartutfundsChannel()._search(query="ferrari", limit=5, timeout=20)
    assert exc.value.code == NOT_FOUND