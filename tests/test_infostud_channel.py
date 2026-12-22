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
        # Cyrillic queries are transliterated, not dropped.
        ("програмер", "programer"),
        ("Шеф рачуноводства", "sef-racunovodstva"),
        ("Ђурђевдан", "djurdjevdan"),
        ("љубав њива џем", "ljubav-njiva-dzem"),
        ("PHP програмер Ниш", "php-programer-nis"),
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

# --- relevance ranking ---
# The site matches the whole ad text and sorts by date, so generic queries put
# unrelated ads first ("programer" → "Prodajni savetnik"). Search re-ranks.


def _job(job_id, title, *, position=None, tags=(), location="Beograd", category="IT"):
    return {
        "id": job_id, "title": title, "companyName": f"Firma {job_id}", "location": location,
        "url": f"https://poslovi.infostud.com/posao/x/firma/{job_id}",
        "primaryCategory": {"name": category},
        "standardizedPosition": {"name": position} if position else None,
        "itTags": [{"name": tag} for tag in tags],
        "textAdSnippet": "", "datePosted": "2026-12-10",
    }


SALES = _job(1, "Prodajni savetnik", position="Prodajni savetnik", category="trgovina, prodaja")
PHP_DEV = _job(2, "PHP programer", position="programer", location="Niš")
TAGGED = _job(3, "Backend Engineer", tags=("PHP", "Laravel"), location="Novi Sad")
NIS_ONLY = _job(4, "Magacioner", location="Niš", category="magacin")
INFLECTED = _job(5, "Tražimo programera", location="Beograd")


def _pages(by_page, total):
    def fake(url, timeout):
        page = int(url.split("page=")[1]) if "page=" in url else 1
        return _search_page(by_page.get(page, []), total=total)
    return fake


def test_search_puts_title_and_tag_matches_first():
    page = _search_page([SALES, NIS_ONLY, TAGGED, PHP_DEV], total=4)
    with patch.object(inf, "_fetch_page", return_value=page):
        items = InfostudChannel()._search(query="PHP programer Niš", limit=10, timeout=20)
    assert [i["raw"]["id"] for i in items] == [2, 3, 4, 1]
    assert items[0]["raw"]["match"] == {"title": 2, "other": 1}  # php, programer; Niš
    assert items[1]["raw"]["match"] == {"title": 1, "other": 0}
    assert items[2]["raw"]["match"] == {"title": 0, "other": 1}
    assert items[3]["raw"]["match"] == {"title": 0, "other": 0}


def test_search_keeps_the_site_order_within_equal_scores():
    first, second = _job(10, "Programer"), _job(11, "Programer")
    page = _search_page([SALES, first, second], total=3)
    with patch.object(inf, "_fetch_page", return_value=page):
        items = InfostudChannel()._search(query="programer", limit=10, timeout=20)
    assert [i["raw"]["id"] for i in items] == [10, 11, 1]


def test_search_matches_cyrillic_and_inflected_words():
    page = _search_page([SALES, INFLECTED], total=2)
    with patch.object(inf, "_fetch_page", return_value=page):
        items = InfostudChannel()._search(query="програмер", limit=10, timeout=20)
    assert items[0]["raw"]["id"] == 5


def test_search_reads_more_pages_when_the_first_has_too_few_matches():
    calls = []
    fake = _pages({1: [SALES, NIS_ONLY], 2: [SALES, TAGGED], 3: [PHP_DEV]}, total=90)

    def recording(url, timeout):
        calls.append(url)
        return fake(url, timeout)

    with patch.object(inf, "_fetch_page", side_effect=recording):
        items = InfostudChannel()._search(query="php", limit=5, timeout=20)
    assert sorted(calls) == sorted([
        f"{inf._BASE}/oglasi-za-posao-php?scope=full",
        f"{inf._BASE}/oglasi-za-posao-php?scope=full&page=2",
        f"{inf._BASE}/oglasi-za-posao-php?scope=full&page=3",
    ])
    # Matches from later pages come first; a repeated ad appears once.
    assert [i["raw"]["id"] for i in items] == [3, 2, 1, 4]


def test_search_stops_at_the_first_page_with_enough_matches():
    calls = []
    page = _search_page([PHP_DEV, TAGGED], total=300)

    def recording(url, timeout):
        calls.append(url)
        return page

    with patch.object(inf, "_fetch_page", side_effect=recording):
        InfostudChannel()._search(query="php", limit=2, timeout=20)
    assert len(calls) == 1


def test_search_survives_a_failed_extra_page():
    def fake(url, timeout):
        if "page=" in url:
            raise ReachError(UPSTREAM_BROKEN, "HTTP 502")
        return _search_page([SALES, PHP_DEV], total=90)

    with patch.object(inf, "_fetch_page", side_effect=fake):
        items = InfostudChannel()._search(query="php", limit=5, timeout=20)
    assert [i["raw"]["id"] for i in items] == [2, 1]


def test_search_with_only_short_words_keeps_the_site_order():
    page = _search_page([SALES, PHP_DEV], total=2)
    with patch.object(inf, "_fetch_page", return_value=page):
        items = InfostudChannel()._search(query="IT", limit=5, timeout=20)
    assert [i["raw"]["id"] for i in items] == [1, 2]


@pytest.mark.parametrize(("word", "token", "expected"), [
    ("programer", "programera", True),
    ("programer", "programerka", True),
    ("programera", "programer", True),
    ("programer", "program", False),
    ("nis", "administrator", False),
    ("nis", "nis", True),
])
def test_word_matching_handles_inflection_without_overmatching(word, token, expected):
    assert inf._word_matches(word, [token]) is expected
