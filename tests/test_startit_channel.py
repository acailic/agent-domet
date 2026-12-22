# -*- coding: utf-8 -*-
"""Tests for the ``startit`` channel (startit.rs/poslovi/).

The listing is server-rendered WordPress HTML; cards are parsed with
regexes modelled on real page captures (including the site's stray extra
quote in tag hrefs). Tests stub ``startit._fetch`` and verify parsing,
filters, error mapping and dispatcher wiring offline.
"""

from unittest.mock import patch

import pytest

from agent_reach.channels import startit as st
from agent_reach.channels.startit import StartitChannel
from agent_reach.runtime.dispatch import run_action
from agent_reach.runtime.result import BAD_INPUT, NOT_FOUND, UPSTREAM_BROKEN, ReachError

JOB_URL = "https://startit.rs/poslovi/sr-embedded-software-engineer-power-electronics/"

LISTING = f"""
<html><body><div id="poslovi-listing"><div class="listing-row" id="datafetch">
<div class="listing-oglas-standard  listing-oglas">
<a href="{JOB_URL}" target="_blank" class="st-tile-link"><div class="st-tile"><img src="x.svg" alt="Rivian" /></div></a>
<div class="listing-oglas-standard-text">
<h1><a href="{JOB_URL}" target="_blank">Sr. Embedded Software Engineer, Power Electronics</a></h1>
<div class="listing-ime-firme"><a href="https://rivian.com" target="_blank">Rivian</a></div><div class="listing-ime-firme" style="color: #999; ">do 19/12 · Beograd</div><small><a href="https://startit.rs/poslovi/c-sharp/"">c-sharp</a></small><small><a href="https://startit.rs/poslovi/c/"">c++</a></small>
</div>
</div>
<div class="listing-oglas-standard  listing-oglas">
<a href="https://startit.rs/poslovi/staff-dev-ops-engineer/" target="_blank" class="st-tile-link"><div class="st-tile"><img src="y.svg" alt="Nordeus" /></div></a>
<div class="listing-oglas-standard-text">
<h1><a href="https://startit.rs/poslovi/staff-dev-ops-engineer/" target="_blank">Staff Dev Ops Engineer</a></h1>
<div class="listing-ime-firme"><a href="https://nordeus.com" target="_blank">Nordeus</a></div><div class="listing-ime-firme" style="color: #999; ">do 05/01 · Novi Sad</div><small><a href="https://startit.rs/poslovi/devops/"">devops</a></small>
</div>
</div>
</div></div></body></html>
"""

NO_CARDS = "<html><body><div id='poslovi-listing'></div><p>No results</p></body></html>"

DETAIL = """
<html><body>
<div id="so-content-wrap">
<div id="so-heading">
<h1>
Sr. Embedded Software Engineer, Power Electronics
</h1>
<div id="so-co-desc">
<div id="so-co-desc-logo"><img src=""></div>
<div id="so-co-desc-text""><a href="https://rivian.com" target="_blank">→ https://rivian.com</a></div>
</div>
</div>
<div id="so-co-ad-wrap">
<p><strong>About Rivian</strong></p>
<p style="margin: 0px">Rivian is on a mission to keep the world adventurous forever.</p>
<p><strong>Role Summary</strong></p>
<p style="margin: 0px">Architect, develop, optimize and maintain real-time embedded C code.</p>
<p></p>
<p><strong style="padding: 7px 15px;">Prijavi se do 19/12/26</strong></p><p><strong style="padding: 7px 15px;">Lokacija — Beograd</strong></p>
</div>
<a class="no-hover-underline" href="https://careers.rivian.com/jobs/36382?lang=en-us">
<div id="so-co-dugme">
Pošalji prijavu
</div>
</a>
</div>
<!-- END so content wrap-->
</body></html>
"""

CATEGORY_PAGE = """
<html><body><div id="poslovi-listing"><div class="listing-row">
<div class="listing-oglas-standard  listing-oglas"><div class="listing-oglas-standard-text">
<h1><a href="https://startit.rs/poslovi/devops-staff/" target="_blank">DevOps Staff</a></h1>
<div class="listing-ime-firme"><a href="https://x.com" target="_blank">X</a></div><div class="listing-ime-firme" style="color: #999; ">do 01/01 · Beograd</div>
</div></div>
</div></div></body></html>
"""


# --- can_handle ---


def test_can_handle_matches_startit_hosts():
    ch = StartitChannel()
    assert ch.can_handle("https://startit.rs/poslovi/some-job/") is True
    for url in ["https://example.com", "https://startit.rs.evil.test/", ""]:
        assert ch.can_handle(url) is False, url


# --- helpers ---


def test_clean_strips_tags_and_invisible_characters():
    assert st._clean("<p>Rad​ sa\u200d bazama\ufeff</p>") == "Rad sa bazama"


@pytest.mark.parametrize(
    "value, expected",
    [
        ("19/12/26", "2026-12-19"),
        ("19/12/2026", "2026-12-19"),
        ("do 19/12", None),
        (None, None),
        ("31/02/26", None),
    ],
)
def test_dm_y_to_iso(value, expected):
    assert st._dm_y_to_iso(value) == expected


# --- listing parsing ---


def test_parse_cards_extracts_all_fields():
    items = st._parse_cards(LISTING)
    assert len(items) == 2
    first = items[0]
    assert first["title"] == "Sr. Embedded Software Engineer, Power Electronics"
    assert first["url"] == JOB_URL
    assert "Rivian" in first["text"]
    assert "do 19/12 · Beograd" in first["text"]
    assert "c-sharp, c++" in first["text"]
    raw = first["raw"]
    assert raw["company"] == "Rivian"
    assert raw["deadline"] == "do 19/12"
    assert raw["location"] == "Beograd"
    assert raw["tags"] == ["c-sharp", "c++"]


def test_parse_cards_without_tags():
    items = st._parse_cards(CATEGORY_PAGE)
    assert len(items) == 1
    assert items[0]["raw"]["tags"] == []


# --- latest ---


def test_latest_via_dispatcher():
    with patch.object(st, "_fetch", return_value=(200, LISTING)) as fetch:
        out = run_action(StartitChannel(), "latest", {"limit": 2})
    assert out["ok"] is True
    assert out["backend"] == "ssr-html"
    assert len(out["items"]) == 2
    assert fetch.call_args.args[0] == st._BASE


def test_latest_with_filters_builds_query():
    with patch.object(st, "_fetch", return_value=(200, LISTING)) as fetch:
        run_action(
            StartitChannel(),
            "latest",
            {"limit": 5, "rad": "remote", "senioritet": "senior"},
        )
    url = fetch.call_args.args[0]
    assert "rad=remote" in url
    assert "senioritet=senior" in url


def test_latest_rejects_unknown_rad():
    out = run_action(StartitChannel(), "latest", {"limit": 3, "rad": "workspace"})
    assert out["ok"] is False
    assert out["error"]["code"] == BAD_INPUT


def test_latest_without_cards_raises_not_found():
    with patch.object(st, "_fetch", return_value=(200, NO_CARDS)):
        with pytest.raises(ReachError) as exc:
            StartitChannel()._latest(limit=5, timeout=20)
    assert exc.value.code == NOT_FOUND


# --- search ---


def test_search_tolerates_500_with_cards():
    with patch.object(st, "_fetch", return_value=(500, LISTING)) as fetch:
        out = run_action(StartitChannel(), "search", {"query": "embedded", "limit": 5})
    assert out["ok"] is True
    assert len(out["items"]) == 2
    assert "s=embedded" in fetch.call_args.args[0]


def test_search_500_without_cards_raises_upstream_broken():
    with patch.object(st, "_fetch", return_value=(500, NO_CARDS)):
        with pytest.raises(ReachError) as exc:
            StartitChannel()._search(query="ferrari", limit=5, timeout=20)
    assert exc.value.code == UPSTREAM_BROKEN


def test_search_200_without_cards_raises_not_found():
    with patch.object(st, "_fetch", return_value=(200, NO_CARDS)):
        with pytest.raises(ReachError) as exc:
            StartitChannel()._search(query="ferrari", limit=5, timeout=20)
    assert exc.value.code == NOT_FOUND


def test_search_rejects_empty_query():
    out = run_action(StartitChannel(), "search", {"query": "   "})
    assert out["ok"] is False
    assert out["error"]["code"] == BAD_INPUT


# --- read ---


def test_read_job_parses_detail():
    with patch.object(st, "_fetch", return_value=(200, DETAIL)):
        items = StartitChannel()._read_job(target=JOB_URL, timeout=20)
    assert len(items) == 1
    item = items[0]
    assert item["title"] == "Sr. Embedded Software Engineer, Power Electronics"
    assert item["published_at"] == "2026-12-19"
    assert "Rivian is on a mission" in item["text"]
    assert "Apply: https://careers.rivian.com/jobs/36382?lang=en-us" in item["text"]
    raw = item["raw"]
    assert raw["deadline"] == "19/12/26"
    assert raw["location"] == "Beograd"
    assert raw["apply_url"] == "https://careers.rivian.com/jobs/36382?lang=en-us"
    assert "rivian.com" in raw["company"]


def test_read_job_rejects_foreign_hosts():
    with patch.object(st, "_fetch") as fetch:
        with pytest.raises(ReachError) as exc:
            StartitChannel()._read_job(target="https://example.com/poslovi/x/", timeout=20)
    assert exc.value.code == BAD_INPUT
    fetch.assert_not_called()


def test_read_job_rejects_category_pages():
    with patch.object(st, "_fetch", return_value=(200, CATEGORY_PAGE)):
        with pytest.raises(ReachError) as exc:
            StartitChannel()._read_job(target="https://startit.rs/poslovi/devops/", timeout=20)
    assert exc.value.code == BAD_INPUT


def test_read_job_via_dispatcher():
    with patch.object(st, "_fetch", return_value=(200, DETAIL)):
        out = run_action(StartitChannel(), "read", {"target": JOB_URL})
    assert out["ok"] is True
    assert out["backend"] == "ssr-html"
    assert len(out["items"]) == 1