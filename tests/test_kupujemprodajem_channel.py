# -*- coding: utf-8 -*-
"""Dedicated tests for the ``kupujemprodajem`` channel.

KP server-renders search results and ad details into the ``__NEXT_DATA__``
JSON when the ``keywords=`` parameter is used. These tests stub the HTTP
layer (``kp._fetch_page``) with fixtures modelled on real page output and
verify the JSON walking, item shaping and error mapping offline.
"""

import json
from unittest.mock import patch

import pytest

from agent_reach.channels import kupujemprodajem as kp
from agent_reach.channels.kupujemprodajem import KupujemProdajemChannel
from agent_reach.runtime.dispatch import run_action
from agent_reach.runtime.result import BAD_INPUT, NOT_FOUND, UPSTREAM_BROKEN, ReachError

AD = {
    "id": 142519303,
    "name": "Prodaje se iPhone 13 128GB",
    "formattedName": "Prodaje se iPhone 13 128GB",
    "adUrl": "/mobilni-telefoni/apple/prodaje-se-iphone-13-128gb/oglas/142519303",
    "price": "1250",
    "priceNumber": 1250,
    "priceText": "",
    "currency": "din",
    "currencyAcronym": "rsd",
    "location": "Novi Sad",
    "categoryName": "Mobilni telefoni",
    "groupName": "Apple",
    "condition": "Korišćeno (polovno)",
    "type": "sell",
    "isCar": False,
    "isAdDeleted": False,
    "postedRaw": "2026-12-15 13:21:07",
    "description": "",
    "descriptionSnippetDecoded": "Prodajem iPhone 13 128GB, sve radi.",
    "viewCount": "9.852",
}

CAR_AD = {
    **AD,
    "id": 999,
    "name": "AUDI A4 2.0 TDI",
    "adUrl": "/automobili/audi/audi-a4/oglas/999",
    "isCar": True,
    "carMakeYear": 2018,
    "carFuelType": "Dizel",
    "carKm": "150.000 km",
    "carCc": "1968",
    "priceNumber": 8000,
    "currencyAcronym": "eur",
}


def _page(ad_map: dict, ads_ids: list, **extra) -> str:
    ads_slice = {"adsIds": ads_ids, "byId": ad_map, "page": 1, "pages": 33, "total": 988, **extra}
    payload = {"props": {"pageProps": {"pageProps": {"ads": ads_slice}}}}
    body = json.dumps(payload)
    return (
        '<html><head><script id="__NEXT_DATA__" type="application/json">'
        + body
        + "</script></head></html>"
    )


# --- can_handle ---


def test_can_handle_matches_kp_hosts():
    ch = KupujemProdajemChannel()
    assert ch.can_handle("https://www.kupujemprodajem.com/pretraga?keywords=x") is True
    assert ch.can_handle("https://kupujemprodajem.com/x/oglas/1") is True
    for url in ["https://example.com", "https://kupujemprodajem.com.evil.test/", ""]:
        assert ch.can_handle(url) is False, url


# --- parsing helpers ---


def test_find_ads_walks_nested_props():
    data = kp._next_data(_page({"142519303": AD}, [142519303]))
    ads = kp._find_ads(data)
    assert ads is not None
    assert ads["adsIds"] == [142519303]


def test_find_ads_accepts_detail_page_byid_only_slice():
    payload = {"props": {"pageProps": {"pageProps": {
        "ad": {"isLoading": False, "byId": {"142519303": AD}},
        "users": {"byId": {"1": {"username": "x"}}},
    }}}}
    data = kp._next_data(
        '<script id="__NEXT_DATA__" type="application/json">' + json.dumps(payload) + "</script>"
    )
    ads = kp._find_ads(data)
    assert ads is not None
    assert "142519303" in ads["byId"]


def test_ad_item_shapes_fields():
    item = kp._ad_item(AD)
    assert item["title"] == "Prodaje se iPhone 13 128GB"
    assert item["url"] == "https://www.kupujemprodajem.com/mobilni-telefoni/apple/prodaje-se-iphone-13-128gb/oglas/142519303"
    assert item["published_at"] == "2026-12-15T13:21:07Z"
    assert "1250 RSD" in item["text"]
    assert "Novi Sad" in item["text"]
    assert "Mobilni telefoni › Apple" in item["text"]
    assert "sve radi" in item["text"]
    assert item["raw"]["id"] == 142519303


def test_ad_item_full_includes_car_specs_and_description():
    item = kp._ad_item(CAR_AD, full=True)
    assert "2018" in item["text"]
    assert "Dizel" in item["text"]
    assert "150.000 km" in item["text"]


def test_price_text_falls_back_to_label():
    buy_ad = {**AD, "priceNumber": 0, "priceText": "Kupujem"}
    assert kp._price_text(buy_ad) == "Kupujem"
    assert kp._price_text({**AD, "priceNumber": 0, "priceText": ""}) is None


def test_posted_to_iso_rejects_garbage():
    assert kp._posted_to_iso("pre 2 dana") is None
    assert kp._posted_to_iso(None) is None


# --- search ---


def test_search_parses_ssr_results():
    ch = KupujemProdajemChannel()
    page = _page({"142519303": AD, "999": CAR_AD}, [142519303, 999])
    with patch.object(kp, "_fetch_page", return_value=page) as fetch:
        items = ch._search(query="iphone", limit=5, page=1, timeout=20)
    assert [i["raw"]["id"] for i in items] == [142519303, 999]
    assert "keywords=iphone" in fetch.call_args.args[0]
    assert "page=1" in fetch.call_args.args[0]


def test_search_without_results_raises_not_found():
    ch = KupujemProdajemChannel()
    with patch.object(kp, "_fetch_page", return_value=_page({}, [])):
        with pytest.raises(ReachError) as exc:
            ch._search(query="ferrari", limit=5, page=1, timeout=20)
    assert exc.value.code == NOT_FOUND


def test_search_without_next_data_raises_upstream_broken():
    ch = KupujemProdajemChannel()
    with patch.object(kp, "_fetch_page", return_value="<html>no json</html>"):
        with pytest.raises(ReachError) as exc:
            ch._search(query="iphone", limit=5, page=1, timeout=20)
    assert exc.value.code == UPSTREAM_BROKEN


# --- read ---


def test_read_ad_returns_full_record():
    ch = KupujemProdajemChannel()
    url = "https://www.kupujemprodajem.com/mobilni-telefoni/apple/prodaje-se-iphone-13-128gb/oglas/142519303"
    with patch.object(kp, "_fetch_page", return_value=_page({"142519303": AD}, [142519303])):
        items = ch._read_ad(target=url, timeout=20)
    assert len(items) == 1
    assert items[0]["raw"]["id"] == 142519303


def test_read_ad_rejects_foreign_hosts():
    ch = KupujemProdajemChannel()
    with patch.object(kp, "_fetch_page") as fetch:
        with pytest.raises(ReachError) as exc:
            ch._read_ad(target="https://example.com/oglas/1", timeout=20)
    assert exc.value.code == BAD_INPUT
    fetch.assert_not_called()


def test_read_ad_rejects_bare_id_and_non_ad_urls():
    ch = KupujemProdajemChannel()
    with pytest.raises(ReachError) as exc:
        ch._read_ad(target="https://www.kupujemprodajem.com/pretraga?keywords=x", timeout=20)
    assert exc.value.code == BAD_INPUT


def test_read_ad_detects_deleted_ad():
    ch = KupujemProdajemChannel()
    deleted = {**AD, "isAdDeleted": True}
    url = "https://www.kupujemprodajem.com/x/y/oglas/142519303"
    with patch.object(kp, "_fetch_page", return_value=_page({"142519303": deleted}, [142519303])):
        with pytest.raises(ReachError) as exc:
            ch._read_ad(target=url, timeout=20)
    assert exc.value.code == NOT_FOUND


# --- dispatcher wiring ---


def test_search_via_dispatcher():
    page = _page({"142519303": AD}, [142519303])
    with patch.object(kp, "_fetch_page", return_value=page):
        out = run_action(KupujemProdajemChannel(), "search", {"query": "iphone", "limit": 2})
    assert out["ok"] is True
    assert out["backend"] == "ssr-json"
    assert len(out["items"]) == 1