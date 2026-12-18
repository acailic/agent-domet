# -*- coding: utf-8 -*-
"""Dedicated tests for the ``opendata`` channel (data.gov.rs).

Fixtures copy the uData API shapes from 2026-12-18. The portal indexes Cyrillic
text, so a Latin query finds nothing (``budžet`` → 0, ``буџет`` → 167); search
also runs the Cyrillic form. ``_fetch`` is stubbed per URL.
"""

import json
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

import pytest

from agent_reach.channels import opendata
from agent_reach.channels.opendata import OpendataChannel
from agent_reach.runtime.dispatch import run_action
from agent_reach.runtime.result import BAD_INPUT, NOT_FOUND, UPSTREAM_BROKEN, ReachError
from agent_reach.utils.text import latin_to_cyrillic


def _dataset(ds_id, title, *, slug=None, formats=("xlsx",), org="Агенција за заштиту животне средине"):
    slug = slug or f"set-{ds_id}"
    return {
        "id": ds_id, "slug": slug, "title": title,
        "page": f"https://data.gov.rs/sr/datasets/{slug}/",
        "description": "Скуп података садржи верификоване дневне податке о квалитету ваздуха. " * 20,
        "organization": {"name": org, "slug": "agentsija"},
        "last_modified": "2026-10-15T12:56:33.660000+00:00",
        "last_update": "2026-06-29T13:05:29.219000+00:00",
        "frequency": "annual", "license": "sodl", "tags": ["air-quality", "kvalitet-vazduha"],
        "resources": [
            {"title": f"{ds_id} ресурс {i}", "format": fmt, "type": "main",
             "url": f"https://data.gov.rs/s/resources/{slug}/{i}.{fmt}", "filesize": 580547,
             "last_modified": "2026-06-29T13:05:29.219000+00:00", "description": "Опис ресурса"}
            for i, fmt in enumerate(formats)
        ],
    }


AIR = _dataset("a1", "КВАЛИТЕТ ВАЗДУХА ", slug="kvalitet-vazdukha", formats=("xlsx", "csv", "xlsx"))
AIR_JAN = _dataset("a2", "Квалитет ваздуха (јануар 2025.)")
COVID = _dataset("c1", "COVID-19 – Регистар COVID-19 амбуланти", org="Министарство здравља")


def _listing(datasets, total=None):
    return json.dumps({"data": datasets, "page": 1, "page_size": 20,
                       "total": len(datasets) if total is None else total})


def _api(by_query, detail=None):
    """Stub `_fetch`: search answers by the `q` value; a detail URL returns `detail`."""
    seen = []

    def fake(url, timeout):
        seen.append(url)
        parts = urlsplit(url)
        if parts.path == "/api/1/datasets/":
            q = parse_qs(parts.query).get("q", [""])[0]
            return _listing(by_query.get(q, []))
        if detail is not None and parts.path.startswith("/api/1/datasets/"):
            if isinstance(detail, Exception):
                raise detail
            return json.dumps(detail)
        raise AssertionError(f"unexpected URL {url}")

    return seen, patch.object(opendata, "_fetch", side_effect=fake)


# --- transliteration ---


@pytest.mark.parametrize(("latin", "cyrillic"), [
    ("budžet", "буџет"),
    ("Kvalitet vazduha", "Квалитет ваздуха"),
    ("ljubav njiva džem", "љубав њива џем"),
    ("LJUBAV NJIVA DŽEM", "ЉУБАВ ЊИВА ЏЕМ"),
    ("Ljubljana Njegoš Džaja", "Љубљана Његош Џаја"),
    ("Đorđe Djordje", "Ђорђе Ђорђе"),
    ("čačak ćevap šuma žena", "чачак ћевап шума жена"),
    ("COVID-19 2025.", "ЦОВИД-19 2025."),
    ("WiFi xy", "WиФи xy"),
])
def test_latin_to_cyrillic(latin, cyrillic):
    assert latin_to_cyrillic(latin) == cyrillic


def test_latin_to_cyrillic_leaves_cyrillic_alone():
    assert latin_to_cyrillic("буџет") == "буџет"


# --- search ---


def test_latin_query_also_searches_its_cyrillic_form():
    seen, stub = _api({"квалитет ваздуха": [AIR, AIR_JAN], "kvalitet vazduha": []})
    with stub:
        items = OpendataChannel()._search(query="kvalitet vazduha", limit=10, timeout=10)
    queries = sorted(parse_qs(urlsplit(url).query)["q"][0] for url in seen)
    assert queries == ["kvalitet vazduha", "квалитет ваздуха"]
    assert [i["raw"]["id"] for i in items] == ["a1", "a2"]
    first = items[0]
    assert first["title"] == "КВАЛИТЕТ ВАЗДУХА"
    assert first["url"] == "https://data.gov.rs/sr/datasets/kvalitet-vazdukha/"
    assert first["published_at"] == "2026-10-15T12:56:33.660000+00:00"
    assert first["raw"]["title_latin"] == "KVALITET VAZDUHA"
    assert first["raw"]["formats"] == ["csv", "xlsx"]
    assert first["raw"]["resources"] == 3
    assert first["raw"]["organization"] == "Агенција за заштиту животне средине"
    assert len(first["text"]) <= 600


def test_results_from_both_forms_are_merged_without_duplicates():
    _, stub = _api({"covid": [COVID, AIR], "цовид": [AIR_JAN, AIR]})
    with stub:
        items = OpendataChannel()._search(query="covid", limit=10, timeout=10)
    assert [i["raw"]["id"] for i in items] == ["a2", "a1", "c1"]


def test_cyrillic_query_is_searched_once():
    seen, stub = _api({"буџет": [AIR]})
    with stub:
        OpendataChannel()._search(query="буџет", limit=5, timeout=10)
    assert len(seen) == 1


def test_search_respects_limit_and_asks_for_enough_results():
    seen, stub = _api({"буџет": [AIR, AIR_JAN, COVID]})
    with stub:
        items = OpendataChannel()._search(query="буџет", limit=2, timeout=10)
    assert len(items) == 2
    assert parse_qs(urlsplit(seen[0]).query)["page_size"] == ["2"]


def test_search_without_results_hints_at_diacritics():
    _, stub = _api({})
    with stub:
        with pytest.raises(ReachError) as exc:
            OpendataChannel()._search(query="budzet", limit=5, timeout=10)
    assert exc.value.code == NOT_FOUND
    assert "буџет" in exc.value.hint and "budžet" in exc.value.hint


def test_search_fails_only_when_every_query_fails():
    def fake(url, timeout):
        if "%D0" in url:  # the Cyrillic form
            raise ReachError(UPSTREAM_BROKEN, "HTTP 502")
        return _listing([COVID])

    with patch.object(opendata, "_fetch", side_effect=fake):
        items = OpendataChannel()._search(query="covid", limit=5, timeout=10)
    assert [i["raw"]["id"] for i in items] == ["c1"]

    with patch.object(opendata, "_fetch", side_effect=ReachError(UPSTREAM_BROKEN, "HTTP 502")):
        with pytest.raises(ReachError) as exc:
            OpendataChannel()._search(query="covid", limit=5, timeout=10)
    assert exc.value.code == UPSTREAM_BROKEN


def test_search_rejects_a_bad_payload():
    with patch.object(opendata, "_fetch", return_value="<html>"):
        with pytest.raises(ReachError) as exc:
            OpendataChannel()._search(query="буџет", limit=5, timeout=10)
    assert exc.value.code == UPSTREAM_BROKEN


# --- read ---


@pytest.mark.parametrize("target", [
    "https://data.gov.rs/sr/datasets/kvalitet-vazdukha/",
    "https://data.gov.rs/sr-Latn/datasets/kvalitet-vazdukha",
    "https://data.gov.rs/api/1/datasets/kvalitet-vazdukha/",
    "kvalitet-vazdukha",
])
def test_read_dataset_then_its_resources(target):
    seen, stub = _api({}, detail=AIR)
    with stub:
        items = OpendataChannel()._read(target=target, timeout=10)
    assert seen == ["https://data.gov.rs/api/1/datasets/kvalitet-vazdukha/"]
    assert [i["raw"]["kind"] for i in items] == ["dataset", "resource", "resource", "resource"]
    assert items[0]["text"].startswith("Скуп података")
    assert len(items[0]["text"]) > 600  # read returns the whole description
    resource = items[1]
    assert resource["url"] == "https://data.gov.rs/s/resources/kvalitet-vazdukha/0.xlsx"
    assert resource["raw"]["format"] == "xlsx"
    assert resource["raw"]["filesize"] == 580547


@pytest.mark.parametrize("target", [
    "https://example.com/datasets/x/", "https://data.gov.rs/sr/organizations/x/", "a b", "",
])
def test_read_rejects_other_targets(target):
    with pytest.raises(ReachError) as exc:
        OpendataChannel()._read(target=target, timeout=10)
    assert exc.value.code == BAD_INPUT


def test_read_unknown_dataset_is_not_found():
    _, stub = _api({}, detail=ReachError(NOT_FOUND, "HTTP 404"))
    with stub:
        with pytest.raises(ReachError) as exc:
            OpendataChannel()._read(target="nema-ga", timeout=10)
    assert exc.value.code == NOT_FOUND


# --- routing and dispatcher ---


def test_can_handle_dataset_pages_only():
    ch = OpendataChannel()
    assert ch.can_handle("https://data.gov.rs/sr/datasets/kvalitet-vazdukha/") is True
    assert ch.can_handle("https://www.data.gov.rs/sr/datasets/x/") is True
    assert ch.can_handle("https://data.gov.rs/sr/") is False
    assert ch.can_handle("https://data.gov.rs.evil.test/sr/datasets/x/") is False


def test_search_via_dispatcher():
    _, stub = _api({"буџет": [AIR]})
    with stub:
        out = run_action(OpendataChannel(), "search", {"query": "budžet"})
    assert out["ok"] is True
    assert out["backend"] == "udata-api"
