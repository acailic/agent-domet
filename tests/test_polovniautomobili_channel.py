# -*- coding: utf-8 -*-
"""Dedicated tests for the ``polovniautomobili`` channel.

The site is behind a Cloudflare challenge, so the channel reads pages through
Jina Reader markdown. These tests stub ``WebChannel.read`` with fixtures
modelled on real Jina output and verify the markdown parsing: search listing
blocks (promoted + organic), listing detail (title, price from image alt
text, spec table, description, publication date) and error mapping.
"""

from unittest.mock import patch

import pytest

from agent_reach.channels import polovniautomobili as pa
from agent_reach.channels.polovniautomobili import PolovniAutomobiliChannel
from agent_reach.runtime.dispatch import run_action
from agent_reach.runtime.result import BAD_INPUT, NOT_FOUND, UPSTREAM_BROKEN, ReachError

SEARCH_MARKDOWN = """Title: Pretraga automobila | Polovni automobili - auto oglasi

URL Source: https://www.polovniautomobili.com/auto-oglasi/pretraga?keyword=golf

Markdown Content:
Cookie notice paragraph here.

[![Image 8: Mercedes Benz GL, 16.000 €, Polovno, Gornji Milanovac](https://cdn.polovniautomobili.com/x.jpg)](https://www.polovniautomobili.com/auto-oglasi/29946680/mercedes-benz-gl#paPage=srchpg&paSection=tsbx&paPromo=true&paPageNo=1)

## [Mercedes Benz GL 350](https://www.polovniautomobili.com/auto-oglasi/29946680/mercedes-benz-gl#paPage=srchpg&paSection=tsbx&paPromo=true&paPageNo=1)

16.000€

Dizel | 2010 Gornji Milanovac

Plaćena promocija

[![Image 9: Audi Q2 4x4 3xS-LINE 190 K.S, 15.700 €, 2018. Džip/SUV, Dizel | 1968 cm3, 202.426 km, 140kW (190 KS), Automatski / poluautomatski, 4/5 vrata, 5 sedišta, Beograd](https://cdn.polovniautomobili.com/y.jpg) 28](https://www.polovniautomobili.com/auto-oglasi/29075442/audi-q2#paPage=srchpg&paSection=srch)

## [Audi Q2 4x4 3xS-LINE](https://www.polovniautomobili.com/auto-oglasi/29075442/audi-q2#paPage=srchpg&paSection=srch)

15.700€+ dodatni troškovi kupovine
OGLAŠIVAČ

2018. Džip/SUV

Dizel | 1968 cm 3

202.426 km

Beograd

## [Neautomobil link](https://www.polovniautomobili.com/putnicka-vozila/)
"""

DETAIL_MARKDOWN = """Title: Audi Q2 4x4 3xS-LINE 190 K.S | Polovni Automobili

URL Source: https://www.polovniautomobili.com/auto-oglasi/29075442/audi-q2-4x4-3xs-line-190-ks

Markdown Content:
Upozorenje: Lažni kupci šalju linkove.
## Audi Q2 4x4 3xS-LINE 190 K.S 2018. godište
1/28
![Image 1: Audi Q2, 2018. godište, Cena 15.700 €](https://cdn.polovniautomobili.com/a.jpg)
## Opšte informacije
Stanje:Polovno vozilo
Marka:Audi
Model:Q2
Godište:2018.
Kilometraža:202.426 km
Gorivo:Dizel
Datum objave:17.12.2026
## Sigurnost
## Opis
Auto plac KNEŽEVAC - RAKOVICA - Audi Q2 automatik - 190 KS - uvoz Švajcarska.
Kalkulator keš kredita
Iznos kredita
## [![Image 33: osiguranik](https://www.polovniautomobili.com/z.svg)](https://www.osiguranik.com/)
Cena registracije ovog vozila
"""


# --- can_handle ---


def test_can_handle_matches_pa_hosts():
    ch = PolovniAutomobiliChannel()
    assert ch.can_handle("https://www.polovniautomobili.com/auto-oglasi/1/x") is True
    assert ch.can_handle("https://polovniautomobili.com/auto-oglasi/1/x") is True
    for url in ["https://example.com", "https://polovniautomobili.com.evil.test/", ""]:
        assert ch.can_handle(url) is False, url


# --- search parsing ---


def test_parse_search_markdown_extracts_blocks():
    items = pa._parse_search_markdown(SEARCH_MARKDOWN, limit=10)
    assert [i["url"] for i in items] == [
        "https://www.polovniautomobili.com/auto-oglasi/29946680/mercedes-benz-gl",
        "https://www.polovniautomobili.com/auto-oglasi/29075442/audi-q2",
    ]
    assert items[0]["title"] == "Mercedes Benz GL 350"
    assert items[0]["raw"]["price"] == "16.000 €"
    assert items[0]["raw"]["year"] == "2010"
    assert items[0]["raw"]["fuel"] == "Dizel"
    assert items[0]["raw"]["location"] == "Gornji Milanovac"
    # Dealer layout: year line, displacement line, km line, alt-text location.
    assert items[1]["raw"]["price"] == "15.700 €"
    assert items[1]["raw"]["year"] == "2018"
    assert items[1]["raw"]["fuel"] == "Dizel"
    assert items[1]["raw"]["kilometraza"] == "202.426 km"
    assert items[1]["raw"]["location"] == "Beograd"
    assert "15.700 €" in items[1]["text"]
    assert "202.426 km" in items[1]["text"]


def test_parse_search_markdown_respects_limit():
    items = pa._parse_search_markdown(SEARCH_MARKDOWN, limit=1)
    assert len(items) == 1


def test_search_raises_not_found_without_listings():
    ch = PolovniAutomobiliChannel()
    with patch.object(pa, "_read_markdown", return_value="Markdown Content:\nnema rezultata"):
        with pytest.raises(ReachError) as exc:
            ch._search(query="ferrari", limit=5, timeout=30)
    assert exc.value.code == NOT_FOUND


def test_search_builds_keyword_url():
    ch = PolovniAutomobiliChannel()
    with patch.object(pa, "_read_markdown", return_value=SEARCH_MARKDOWN) as read:
        ch._search(query="bmw x3", limit=5, timeout=30)
    url = read.call_args.args[0]
    assert url.startswith("https://www.polovniautomobili.com/auto-oglasi/pretraga?keyword=")
    assert "bmw+x3" in url


# --- detail parsing ---


def test_read_listing_extracts_fields():
    ch = PolovniAutomobiliChannel()
    with patch.object(pa, "_read_markdown", return_value=DETAIL_MARKDOWN):
        items = ch._read_listing(
            target="https://www.polovniautomobili.com/auto-oglasi/29075442/audi-q2-4x4-3xs-line-190-ks",
            timeout=30,
        )
    assert len(items) == 1
    item = items[0]
    assert item["title"] == "Audi Q2 4x4 3xS-LINE 190 K.S"
    assert item["published_at"] == "2026-12-17T00:00:00Z"
    assert item["raw"]["price"] == "15.700 €"
    assert item["raw"]["specs"]["Marka"] == "Audi"
    assert item["raw"]["specs"]["Kilometraža"] == "202.426 km"
    assert item["text"].startswith("Cena: 15.700 €")
    assert "KNEŽEVAC" in item["text"]
    assert "Kalkulator" not in item["text"]


def test_read_listing_rejects_foreign_hosts():
    ch = PolovniAutomobiliChannel()
    with patch.object(pa, "_read_markdown") as read:
        with pytest.raises(ReachError) as exc:
            ch._read_listing(target="https://example.com/auto-oglasi/1/x", timeout=30)
    assert exc.value.code == BAD_INPUT
    read.assert_not_called()


def test_read_listing_detects_removed_ad():
    ch = PolovniAutomobiliChannel()
    removed = "Markdown Content:\nOglas je obrisan. This ad is gone."
    with patch.object(pa, "_read_markdown", return_value=removed):
        with pytest.raises(ReachError) as exc:
            ch._read_listing(target="https://www.polovniautomobili.com/auto-oglasi/1/x", timeout=30)
    assert exc.value.code == NOT_FOUND


def test_read_listing_maps_jina_antibot_failure():
    ch = PolovniAutomobiliChannel()
    with patch("agent_reach.channels.web.WebChannel.read", side_effect=RuntimeError("Jina captcha page")):
        with pytest.raises(ReachError) as exc:
            ch._read_listing(target="https://www.polovniautomobili.com/auto-oglasi/1/x", timeout=30)
    assert exc.value.code == UPSTREAM_BROKEN


# --- dispatcher wiring ---


def test_search_via_dispatcher():
    with patch.object(pa, "_read_markdown", return_value=SEARCH_MARKDOWN):
        out = run_action(PolovniAutomobiliChannel(), "search", {"query": "golf", "limit": 2})
    assert out["ok"] is True
    assert out["backend"] == "jina"
    assert len(out["items"]) == 2