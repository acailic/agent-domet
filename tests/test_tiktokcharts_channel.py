# -*- coding: utf-8 -*-
"""Dedicated tests for the ``tiktokcharts`` channel.

Tokchart blocks plain HTTP clients, so the channel reads the songs page
through Jina Reader markdown. These tests stub ``_read_markdown`` with a
fixture modelled on real Jina output and verify the chart table parsing
(rank cells with and without movement, cover-image tokens, genre dashes,
chart date) and error mapping.
"""

from unittest.mock import patch

import pytest

from agent_reach.channels import tiktokcharts as tc
from agent_reach.channels.tiktokcharts import TikTokChartsChannel
from agent_reach.runtime.dispatch import run_action
from agent_reach.runtime.result import UPSTREAM_BROKEN, ReachError

SONGS_MARKDOWN = """Title: Trending TikTok Songs This Week (17 December 2026) | Tokchart

URL Source: https://tokchart.com/tiktok-trending-songs

Markdown Content:
[Tokchart](https://tokchart.com/)Charts

The songs growing fastest on TikTok right now, worldwide. Updated daily.

Worldwide Updated 17 December 2026

| # | Song | Genre | Videos / day | 7-day growth | Spotify |
| --- | --- | --- | --- | --- | --- |
| 1– | ![Image 1](https://is1-ssl.mzstatic.com/a/400x400cc.jpg) Last Christmas Wham! | Christmas |  |  |  |
| 2– | ![Image 2](https://is1-ssl.mzstatic.com/b/400x400cc.jpg) All I Want for Christmas Is You Mariah Carey | Christmas: Pop |  |  |  |
| 6 42 | ![Image 5](https://is1-ssl.mzstatic.com/c/400x400cc.jpg) Hridoy Amar Bangladesh Arfin Rumey, Habib Wahid, Pradip Kumar | Asia |  |  |  |
| 7 1 | Me Gan Gan EF MOON | – |  |  |  |
"""


def _chart_table(rank_cell, song, genre):
    """A Jina-rendered chart holding one song row."""
    return (
        "Markdown Content:\n\n"
        "| # | Song | Genre | Videos / day | 7-day growth | Spotify |\n"
        "| --- | --- | --- | --- | --- | --- | --- |\n"
        f"| {rank_cell} | {song} | {genre} |  |  |  |\n"
    )


# --- parsing ---


def test_parse_songs_markdown_extracts_rows():
    items = tc._parse_songs_markdown(SONGS_MARKDOWN, limit=10)
    assert len(items) == 4
    first = items[0]
    assert first["title"] == "1. Last Christmas Wham!"
    assert first["url"] == "https://tokchart.com/tiktok-trending-songs"
    assert first["published_at"] == "2026-12-17T00:00:00Z"
    assert first["raw"]["rank"] == 1
    assert first["raw"]["movement_up"] is None
    assert first["raw"]["genre"] == "Christmas"
    assert first["text"] == "Genre: Christmas"


def test_parse_songs_markdown_movement_and_missing_image():
    items = tc._parse_songs_markdown(SONGS_MARKDOWN, limit=10)
    moved = items[2]
    assert moved["raw"]["rank"] == 6
    assert moved["raw"]["movement_up"] == 42
    assert "Up 42 places" in moved["text"]
    # A row without a cover image keeps its full title; "–" genre -> null.
    plain = items[3]
    assert plain["title"] == "7. Me Gan Gan EF MOON"
    assert plain["raw"]["genre"] is None
    assert plain["raw"]["movement_up"] == 1


def test_parse_songs_markdown_respects_limit():
    items = tc._parse_songs_markdown(SONGS_MARKDOWN, limit=2)
    assert [i["raw"]["rank"] for i in items] == [1, 2]


def test_parse_songs_markdown_ignores_text_outside_table():
    assert tc._parse_songs_markdown("Markdown Content:\nnema tabele", limit=10) == []


@pytest.mark.parametrize("genre_cell", ["", "–", "—", "-", "   "],
                         ids=["empty", "en-dash", "em-dash", "hyphen", "whitespace"])
def test_parse_songs_markdown_blank_genre_is_null(genre_cell):
    # Each placeholder the parser treats as blank yields null, not the placeholder itself.
    items = tc._parse_songs_markdown(_chart_table("3–", "Some Song Artist", genre_cell), limit=5)
    assert items[0]["raw"]["genre"] is None


@pytest.mark.parametrize(("rank_cell", "genre_cell", "expected"), [
    ("2–", "Christmas: Pop", "Genre: Christmas: Pop"),
    ("6 42", "Asia", "Genre: Asia · Up 42 places since yesterday"),
    ("7 1", "–", "Up 1 places since yesterday"),
    ("8–", "—", None),
    ("9–", "Hip-Hop/Rap", "Genre: Hip-Hop/Rap"),
], ids=["genre-only", "genre-and-movement", "movement-only", "neither", "genre-keeping-hyphen"])
def test_parse_songs_markdown_text_from_genre_and_movement(rank_cell, genre_cell, expected):
    items = tc._parse_songs_markdown(_chart_table(rank_cell, "Song Artist", genre_cell), limit=5)
    assert items[0]["text"] == expected


# --- backends ---


def test_top_raises_upstream_broken_without_chart():
    ch = TikTokChartsChannel()
    with patch.object(tc, "_read_markdown", return_value="Markdown Content:\nblocked"):
        with pytest.raises(ReachError) as exc:
            ch._top(limit=5, timeout=30)
    assert exc.value.code == UPSTREAM_BROKEN


def test_top_maps_jina_failure():
    ch = TikTokChartsChannel()
    with patch("agent_reach.channels.web.WebChannel.read",
               side_effect=RuntimeError("Jina captcha page")):
        with pytest.raises(ReachError) as exc:
            ch._top(limit=5, timeout=30)
    assert exc.value.code == UPSTREAM_BROKEN


# --- dispatcher wiring ---


def test_top_via_dispatcher():
    with patch.object(tc, "_read_markdown", return_value=SONGS_MARKDOWN):
        out = run_action(TikTokChartsChannel(), "top", {"limit": 2})
    assert out["ok"] is True
    assert out["backend"] == "jina"
    assert [i["raw"]["rank"] for i in out["items"]] == [1, 2]