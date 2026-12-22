# -*- coding: utf-8 -*-
"""TikTok trending songs — the public top-songs chart from tokchart.com.

TikTok publishes no public song chart, and tokchart blocks plain HTTP
clients ("This page is off limits") while its robots.txt explicitly allows
public pages, AI crawlers included. Pages are therefore read through Jina
Reader (the Web channel's reader), and the chart table is parsed out of that
markdown. The free chart shows the worldwide top 10 of 20, updated daily.
"""

import re
from datetime import datetime
from typing import Optional

from agent_reach.runtime.result import UPSTREAM_BROKEN, ReachError, make_item

from .base import Action, Channel, Param

_SONGS_URL = "https://tokchart.com/tiktok-trending-songs"

#: Rank cell carries the position and an optional movement ("1–", "6 42").
_RANK_CELL_RE = re.compile(r"^(\d+)\s*(.*)$")
_IMG_TOKEN_RE = re.compile(r"!\[[^\]]*\]\([^)]*\)")
_UPDATED_RE = re.compile(r"Updated\s+(\d{1,2})\s+([A-Za-z]+)\s+(\d{4})")
_MONTHS = {
    name: index
    for index, name in enumerate(
        ("january", "february", "march", "april", "may", "june", "july",
         "august", "september", "october", "november", "december"), 1)
}


def _read_markdown(url: str, timeout: float) -> str:
    """Fetch a page as markdown through the Web channel's Jina Reader."""
    from .web import WebChannel

    try:
        return WebChannel().read(url, timeout=timeout)
    except RuntimeError as exc:
        raise ReachError(UPSTREAM_BROKEN, str(exc)) from None


def _chart_date(markdown: str):
    match = _UPDATED_RE.search(markdown)
    if not match:
        return None
    day, month_name, year = match.groups()
    month = _MONTHS.get(month_name.lower())
    if month is None:
        return None
    try:
        return datetime(int(year), month, int(day)).strftime("%Y-%m-%dT%H:%M:%SZ")
    except ValueError:
        return None


def _parse_songs_markdown(markdown: str, limit: int) -> list:
    """Chart rows from the Jina-rendered songs page.

    The table holds ``| # | Song | Genre | ... |`` rows; the rank cell looks
    like ``1–`` (steady) or ``6 42`` (rank 6, up 42 places), and the song cell
    is a cover-image token followed by "Title Artist" with no delimiter, so
    the two stay together in the item title.
    """
    published = _chart_date(markdown)
    items = []
    for line in markdown.splitlines():
        line = line.strip()
        if not line.startswith("|"):
            continue
        cells = [cell.strip() for cell in line.strip("|").split("|")]
        if len(cells) < 3:
            continue
        rank_match = _RANK_CELL_RE.match(cells[0])
        if not rank_match:
            continue  # header or separator row
        song = _IMG_TOKEN_RE.sub("", cells[1]).strip()
        if not song:
            continue
        rank = int(rank_match.group(1))
        movement = rank_match.group(2).strip()
        movement_up = int(movement) if movement.isdigit() else None
        genre: Optional[str] = cells[2].strip()
        if genre in {"", "–", "—", "-"}:
            genre = None
        details = []
        if genre:
            details.append(f"Genre: {genre}")
        if movement_up:
            details.append(f"Up {movement_up} places since yesterday")
        items.append(
            make_item(
                title=f"{rank}. {song}",
                url=_SONGS_URL,
                published_at=published,
                text=" · ".join(details) or None,
                raw={"source": "tokchart", "chart": "tiktok-trending-songs",
                     "rank": rank, "movement_up": movement_up, "genre": genre},
            )
        )
        if len(items) >= limit:
            break
    return items


class TikTokChartsChannel(Channel):
    name = "tiktokcharts"
    description = "TikTok trending songs — public top-songs chart (via tokchart.com)"

    level = "experimental"
    actions = (
        Action(
            "top",
            "Top trending TikTok songs worldwide (free chart: top 10, updated daily)",
            (Param("limit", "max songs (the free chart shows the top 10)",
                   required=False, type=int, default=10),),
            (("jina", "_top"),),
            live_test={"limit": 3},
            timeout=60,
        ),
    )

    def can_handle(self, url: str) -> bool:
        return False

    def _top(self, *, limit: int, timeout: float) -> list:
        markdown = _read_markdown(_SONGS_URL, timeout)
        items = _parse_songs_markdown(markdown, limit)
        if not items:
            raise ReachError(
                UPSTREAM_BROKEN,
                "No chart rows on the Tokchart page; the page format may have changed",
            )
        return items