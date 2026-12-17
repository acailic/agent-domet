# -*- coding: utf-8 -*-
"""Tests for the ``nekretnine`` channel (4zida.rs, cityexpert.rs, nekretnine.rs).

All tests stub the network layer (``nekretnine._fetch`` / ``_read_markdown`` /
``web._exa_call``) so shaping logic runs offline; the ``watch`` ledger is
exercised against a tmp HOME so the real ~/.agent-reach is never touched.
The live smoke test is ``agent-reach check nekretnine --text``.
"""

from unittest.mock import patch

import pytest

from agent_reach.channels import nekretnine as nr_mod
from agent_reach.channels.nekretnine import NekretnineChannel
from agent_reach.runtime.result import BAD_INPUT, NOT_FOUND, ReachError

SITEMAP_SAMPLE = """<?xml version="1.0"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
<url><loc>https://www.4zida.rs/prodaja-stanova/novi-zeleznik-cukarica-opstina-beograd/troiposoban-stan/6b231cd9fca5558029023af5</loc><changefreq>daily</changefreq><priority>0.8</priority><lastmod>2026-12-16</lastmod></url>
<url><loc>https://www.4zida.rs/izdavanje-stanova/dorcol-stari-grad-opstina-beograd/dvoiposoban-stan/6b231cd2c8e3cac7d00b1e0e</loc><lastmod>2026-12-16</lastmod></url>
<url><loc>https://www.4zida.rs/blog/neki-clanak/</loc><lastmod>2026-12-01</lastmod></url>
</urlset>"""


def test_can_handle_matches_real_estate_hosts():
    ch = NekretnineChannel()
    for url in [
        "https://www.4zida.rs/prodaja-stanova/beograd",
        "https://cityexpert.rs/prodaja-nekretnina/beograd",
        "https://www.nekretnine.rs/prodaja/kucu/123",
    ]:
        assert ch.can_handle(url) is True, url
    for url in ["https://example.com", "https://4zida.rs.evil.test/", "https://cityexpert.rs.evil.test/x", ""]:
        assert ch.can_handle(url) is False, url


def test_parse_newest_sitemap_maps_fields():
    items = nr_mod._parse_newest_sitemap(SITEMAP_SAMPLE)
    assert len(items) == 3
    first = items[0]
    assert first["title"] == "troiposoban stan — novi zeleznik cukarica opstina beograd"
    assert first["published_at"] == "2026-12-16"
    assert first["raw"]["ad_id"] == "6b231cd9fca5558029023af5"
    assert first["raw"]["transaction"] == "prodaja"
    assert first["raw"]["property_type"] == "stanova"
    # The blog URL does not match the ad path pattern but is still returned.
    assert items[2]["raw"].get("ad_id") is None


def test_latest_through_dispatcher_respects_limit():
    ch = NekretnineChannel()
    with patch.object(nr_mod, "_fetch", return_value=SITEMAP_SAMPLE):
        items = ch._latest(limit=2, timeout=10)
    assert len(items) == 2


ZIDA_AD_HTML = """
<html><head>
<script type="application/ld+json">{"@context":"https://schema.org","@graph":[
 {"@type":"WebPage","name":"ignored"},
 {"@type":"RealEstateListing","name":"Troiposoban stan na prodaju, Novi Železnik","description":"Troiposoban stan u zgradi za prodaju, uknjižen, Novi Železnik, 75 m2, na 3. spratu."},
 {"@type":"Apartment","floorSize":75,"numberOfRooms":3,"address":{"@type":"PostalAddress","addressLocality":"Novi Železnik"}},
 {"@type":"Offer","price":177000,"priceCurrency":"EUR"}]}</script>
</head><body></body></html>"""


def test_read_ad_4zida_extracts_jsonld():
    ch = NekretnineChannel()
    with patch.object(nr_mod, "_fetch", return_value=ZIDA_AD_HTML):
        items = ch._read_ad(
            target="https://www.4zida.rs/prodaja-stanova/novi-zeleznik-cukarica-opstina-beograd/troiposoban-stan/6b231cd9fca5558029023af5",
            timeout=10,
        )
    item = items[0]
    assert item["title"] == "Troiposoban stan na prodaju, Novi Železnik"
    assert "177.000 EUR" in item["text"]
    assert "75 m²" in item["text"]
    assert item["raw"]["price"] == 177000
    assert item["raw"]["ad_id"] == "6b231cd9fca5558029023af5"
    assert item["raw"]["locality"] == "Novi Železnik"


CITYEXPERT_AD_HTML = """
<html><head>
<meta property="og:title" content="Stan za prodaju - Trosoban, 85m², Dalmatinska, Palilula - 297500€">
</head><body>
<p>Ovo je dugačak pasus opisa nekretnine koji je znatno duži od osamdeset karaktera i potreban je za test ekstrakcije teksta.</p>
<p>Drugi dugačak pasus opisa koji se nastavlja i takođe je potreban da bi test ekstrakcije prošao.</p>
</body></html>"""


def test_read_ad_cityexpert_extracts_price_and_area():
    ch = NekretnineChannel()
    with patch.object(nr_mod, "_fetch", return_value=CITYEXPERT_AD_HTML):
        items = ch._read_ad(
            target="https://cityexpert.rs/prodaja-nekretnina/beograd/72990/trosoban-stan-dalmatinska-palilula",
            timeout=10,
        )
    item = items[0]
    assert item["title"].startswith("Stan za prodaju")
    assert item["raw"]["price_eur"] == "297500"
    assert item["raw"]["area_sqm"] == "85"
    assert item["raw"]["ad_id"] == "72990"
    assert "dugačak pasus" in item["text"]


NEKRETNINE_RS_MD = """Title: Dvosobni stan Novi Beograd

URL Source: https://www.nekretnine.rs/prodaja/stan/22319283/

Published Time: 2026-12-15T20:08:31+00:00

Markdown Content:
Continue without agreeing →

With your agreement, we and our 22 partners process your data.

![Image 7](https://pic.nekretnine.rs/image/22319283/xxs-c.jpg)

€ 165.000

Dvosobni stan odlično stanje, četvrti sprat, Novi Grad, Beograd
"""


def test_read_ad_nekretnine_rs_uses_jina_markdown():
    ch = NekretnineChannel()
    with patch.object(nr_mod, "_read_markdown", return_value=NEKRETNINE_RS_MD):
        items = ch._read_ad(target="https://www.nekretnine.rs/prodaja/stan/22319283/", timeout=10)
    item = items[0]
    assert item["title"] == "Dvosobni stan Novi Beograd"
    assert item["published_at"] == "2026-12-15T20:08:31Z"
    assert item["raw"]["price_eur"] == "165.000"
    assert "Continue without agreeing" not in item["text"]
    assert "Dvosobni stan odlično stanje" in item["text"]


def test_read_ad_rejects_foreign_hosts():
    ch = NekretnineChannel()
    with patch.object(nr_mod, "_fetch") as fetch:
        with pytest.raises(ReachError) as exc:
            ch._read_ad(target="https://example.com/oglas/", timeout=10)
    assert exc.value.code == BAD_INPUT
    fetch.assert_not_called()


EXA_TEXT = (
    "Title: Stan\nURL: https://www.4zida.rs/prodaja-stanova/beograd/x/jednosoban-stan/123456\nPublished: 2026-12-01\n\n"
    "Title: Tuđi\nURL: https://example.com/x\nPublished: 2026-12-02\n"
)


def test_search_filters_to_real_estate_hosts():
    ch = NekretnineChannel()
    with patch("agent_reach.channels.web._exa_call", return_value=EXA_TEXT):
        items = ch._search(query="stan Beograd", limit=5, timeout=10)
    assert [i["url"] for i in items] == [
        "https://www.4zida.rs/prodaja-stanova/beograd/x/jednosoban-stan/123456"
    ]


def test_watch_baselines_first_run_then_returns_only_new_ads(tmp_path, monkeypatch):
    monkeypatch.setenv("HOME", str(tmp_path))
    ch = NekretnineChannel()
    with patch.object(nr_mod, "_fetch", return_value=SITEMAP_SAMPLE):
        first = ch._watch(limit=10, timeout=10)
    assert len(first) == 3  # baseline: everything currently in the sitemap

    with patch.object(nr_mod, "_fetch", return_value=SITEMAP_SAMPLE):
        with pytest.raises(ReachError) as exc:
            ch._watch(limit=10, timeout=10)
    assert exc.value.code == NOT_FOUND

    grown = SITEMAP_SAMPLE.replace(
        "</urlset>",
        '<url><loc>https://www.4zida.rs/prodaja-stanova/zemun-zemun-opstina-beograd/jednosoban-stan/aaaaaaaaaaaaaaaa</loc><lastmod>2026-12-17</lastmod></url></urlset>',
    )
    with patch.object(nr_mod, "_fetch", return_value=grown):
        fresh = ch._watch(limit=10, timeout=10)
    assert len(fresh) == 1
    assert fresh[0]["raw"]["ad_id"] == "aaaaaaaaaaaaaaaa"


def test_watch_query_filters_and_raises_when_nothing_matches(tmp_path, monkeypatch):
    monkeypatch.setenv("HOME", str(tmp_path))
    ch = NekretnineChannel()
    with patch.object(nr_mod, "_fetch", return_value=SITEMAP_SAMPLE):
        items = ch._watch(limit=10, timeout=10, query="izdavanje-stanova/dorcol")
    assert len(items) == 1
    with patch.object(nr_mod, "_fetch", return_value=SITEMAP_SAMPLE):
        with pytest.raises(ReachError) as exc:
            ch._watch(limit=10, timeout=10, query="kopaonik")
    assert exc.value.code == NOT_FOUND


def test_watch_ledger_lives_under_reach_home(tmp_path, monkeypatch):
    monkeypatch.setenv("HOME", str(tmp_path))
    ch = NekretnineChannel()
    with patch.object(nr_mod, "_fetch", return_value=SITEMAP_SAMPLE):
        ch._watch(limit=10, timeout=10)
    state_path = tmp_path / ".agent-reach" / "state.json"
    assert state_path.is_file()