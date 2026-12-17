# -*- coding: utf-8 -*-
"""Dedicated tests for the ``infostud`` channel (poslovi.infostud.com).

Search and job pages are server-rendered Next.js with results in the
``__NEXT_DATA__`` JSON. These tests stub the HTTP layer
(``inf._fetch_page``) with fixtures modelled on real page output and verify
slug building, JSON walking, item shaping and error mapping offline.
"""

import json
from unittest.mock import patch

import pytest

from agent_reach.channels import infostud as inf
from agent_reach.channels.infostud import InfostudChannel
from agent_reach.runtime.dispatch import run_action
from agent_reach.runtime.result import BAD_INPUT, NOT_FOUND, UPSTREAM_BROKEN, ReachError

JOB = {
    "id": 770923,
    "title": "Prodavac - knjižar",
    "companyName": "Knjižare Vulkan d.o.o.",
    "companyDisplayName": "Knjižare Vulkan",
    "location": "Beograd",
    "salary": None,
    "unformattedSalary": 95000,
    "datePosted": "2026-12-10",
    "expirationDate": "25.12.2026.",
    "onlineViewDate": "10.12.2026",
    "url": "https://poslovi.infostud.com/posao/prodavac-knjizar/knjizare-vulkan-doo/770923",
    "shift": "1. i 2. smena",
    "cvRequired": True,
    "workFromHome": False,
    "hybridWork": None,
    "primaryCategory": {"id": 2, "name": "trgovina, prodaja", "englishName": "sales"},
    "standardizedPosition": {"id": 1264, "name": "prodavac"},
    "jobType": {"id": 3, "title": "Premium"},
    "textAdSnippet": "POTREBAN NAM JE: PRODAVAC – KNJIŽAR",
    "jobSummary": {"summary": "Prodavac knjižar obezbeđuje prodajnu uslugu."},
    "textAd": "<p>POTREBAN NAM JE:</p><h3>PRODAVAC – KNJIŽAR</h3><ul><li> Srednja škola</li><li> Kontaktljivost</li></ul>",
}


def _search_page(jobs: list, total: int = 11) -> str:
    payload = {"props": {"pageProps": {"pageProps": {
        "search": {"totalPrimaryItems": total, "paramsHash": "abc",
                   "jobs": {"primary": jobs, "matchedJobs": [], "secondary": []}},
    }}}}
    body = json.dumps(payload)
    return (
        '<html><head><script id="__NEXT_DATA__" type="application/json">'
        + body
        + "</script></head></html>"
    )


def _detail_page(job: dict) -> str:
    payload = {"props": {"pageProps": {"pageProps": {"job": job}}}}
    body = json.dumps(payload)
    return (
        '<html><head><script id="__NEXT_DATA__" type="application/json">'
        + body
        + "</script></head></html>"
    )


# --- can_handle ---


def test_can_handle_matches_infostud_hosts():
    ch = InfostudChannel()
    assert ch.can_handle("https://poslovi.infostud.com/posao/x/y/1") is True
    assert ch.can_handle("https://www.poslovi.infostud.com/oglasi-za-posao") is True
    for url in ["https://example.com", "https://poslovi.infostud.com.evil.test/", "https://infostud.com/", ""]:
        assert ch.can_handle(url) is False, url


# --- slugify ---


@pytest.mark.parametrize(
    "query, expected",
    [
        ("python developer", "python-developer"),
        ("  Python   Developer!  ", "python-developer"),
        ("razvojni programer u Beogradu", "razvojni-programer-u-beogradu"),
        ("vozač kategorije C", "vozac-kategorije-c"),
        ("šef računovodstva", "sef-racunovodstva"),
        ("đurđevdan proslava", "djurdjevdan-proslava"),
        ("C++ developer", "c-developer"),
        ("!!!", ""),
    ],
)
def test_slugify(query, expected):
    assert inf._slugify(query) == expected


# --- parsing helpers ---


def test_dm_y_to_iso():
    assert inf._dm_y_to_iso("25.12.2026.") == "2026-12-25"
    assert inf._dm_y_to_iso("10.12.2026") == "2026-12-10"
    assert inf._dm_y_to_iso("pre 2 dana") is None
    assert inf._dm_y_to_iso(None) is None


def test_html_to_text_keeps_structure():
    text = inf._html_to_text(JOB["textAd"])
    assert "POTREBAN NAM JE:" in text
    assert "Srednja škola" in text
    assert "<" not in text


def test_html_to_text_strips_invisible_characters():
    text = inf._html_to_text("<p>Rad\u200b\u200d sa\u200c bazama\ufeff</p>")
    assert text == "Rad sa bazama"


def test_money_prefers_salary_string_then_unformatted():
    assert inf._money({**JOB, "salary": "120.000 - 150.000 RSD"}) == "120.000 - 150.000 RSD"
    assert inf._money(JOB) == "95000 RSD"
    assert inf._money({**JOB, "unformattedSalary": None, "salary": ""}) is None


# --- search ---


def test_search_parses_ssr_results():
    ch = InfostudChannel()
    page = _search_page([JOB])
    with patch.object(inf, "_fetch_page", return_value=page) as fetch:
        items = ch._search(query="Prodavac knjižar Beograd", limit=5, timeout=20)
    assert len(items) == 1
    item = items[0]
    assert item["title"] == "Prodavac - knjižar"
    assert item["url"] == JOB["url"]
    assert item["published_at"] == "2026-12-10"
    assert "Knjižare Vulkan" in item["text"]
    assert "95000 RSD" in item["text"]
    assert item["raw"]["id"] == 770923
    called = fetch.call_args.args[0]
    assert "/oglasi-za-posao-prodavac-knjizar-beograd?scope=full" in called


def test_search_with_diacritics_builds_transliterated_slug():
    ch = InfostudChannel()
    with patch.object(inf, "_fetch_page", return_value=_search_page([JOB])) as fetch:
        ch._search(query="vozač kategorije C", limit=5, timeout=20)
    assert "oglasi-za-posao-vozac-kategorije-c" in fetch.call_args.args[0]


def test_search_without_results_raises_not_found():
    ch = InfostudChannel()
    with patch.object(inf, "_fetch_page", return_value=_search_page([])):
        with pytest.raises(ReachError) as exc:
            ch._search(query="ferrari vozač", limit=5, timeout=20)
    assert exc.value.code == NOT_FOUND


def test_search_without_next_data_raises_upstream_broken():
    ch = InfostudChannel()
    with patch.object(inf, "_fetch_page", return_value="<html>no json</html>"):
        with pytest.raises(ReachError) as exc:
            ch._search(query="python", limit=5, timeout=20)
    assert exc.value.code == UPSTREAM_BROKEN


def test_search_rejects_unsearchable_query():
    out = run_action(InfostudChannel(), "search", {"query": "!!!"})
    assert out["ok"] is False
    assert out["error"]["code"] == BAD_INPUT


# --- read ---


def test_read_job_returns_full_description():
    ch = InfostudChannel()
    with patch.object(inf, "_fetch_page", return_value=_detail_page(JOB)):
        items = ch._read_job(target=JOB["url"], timeout=20)
    assert len(items) == 1
    item = items[0]
    assert item["title"] == "Prodavac - knjižar"
    assert "PRODAVAC – KNJIŽAR" in item["text"]
    assert "Srednja škola" in item["text"]
    assert "Valid until: 2026-12-25" in item["text"]
    assert item["raw"]["company"] == "Knjižare Vulkan d.o.o."
    assert item["raw"]["salary"] == "95000 RSD"


def test_read_job_rejects_foreign_hosts():
    ch = InfostudChannel()
    with patch.object(inf, "_fetch_page") as fetch:
        with pytest.raises(ReachError) as exc:
            ch._read_job(target="https://example.com/posao/x/y/1", timeout=20)
    assert exc.value.code == BAD_INPUT
    fetch.assert_not_called()


def test_read_job_rejects_non_job_urls():
    ch = InfostudChannel()
    with pytest.raises(ReachError) as exc:
        ch._read_job(target="https://poslovi.infostud.com/oglasi-za-posao/beograd", timeout=20)
    assert exc.value.code == BAD_INPUT


def test_read_job_detects_id_mismatch():
    ch = InfostudChannel()
    url = "https://poslovi.infostud.com/posao/x/y/999999"
    with patch.object(inf, "_fetch_page", return_value=_detail_page(JOB)):
        with pytest.raises(ReachError) as exc:
            ch._read_job(target=url, timeout=20)
    assert exc.value.code == NOT_FOUND


# --- dispatcher wiring ---


def test_search_via_dispatcher():
    with patch.object(inf, "_fetch_page", return_value=_search_page([JOB])):
        out = run_action(InfostudChannel(), "search", {"query": "prodavac", "limit": 2})
    assert out["ok"] is True
    assert out["backend"] == "ssr-json"
    assert len(out["items"]) == 1