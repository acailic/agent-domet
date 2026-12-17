# -*- coding: utf-8 -*-
"""Polovni automobili (polovniautomobili.com) — Serbian used-car classifieds.

The site sits behind a Cloudflare challenge: plain HTTP clients get 403.
Pages are therefore read through Jina Reader (the Web channel's reader),
which passes the challenge and returns clean markdown; listing data is
parsed out of that markdown (## blocks, the "Opšte informacije" spec table,
the "Opis" description, and image alt text carrying the price).

robots.txt (checked 2026-12) allows public search and listing pages; the
/api/, login and payment paths are disallowed and never touched here.
"""

import re
from datetime import datetime
from urllib.parse import urlencode

from agent_reach.runtime.result import (
    BAD_INPUT,
    NOT_FOUND,
    UPSTREAM_BROKEN,
    ReachError,
    make_item,
)
from agent_reach.utils.url import host_matches, normalize_public_http_url

from .base import Action, Channel, Param

_BASE = "https://www.polovniautomobili.com"
_SEARCH_PATH = "/auto-oglasi/pretraga"

_LISTING_HREF_RE = re.compile(
    r"https://www\.polovniautomobili\.com/auto-oglasi/(\d+)/[^)\s#]+"
)
_HEADING_RE = re.compile(r"^## \[([^\]]+)\]\(([^)]+)\)\s*$", re.M)
#: Jina renders each result's image link as a standalone paragraph
#: (``[![Image N: alt](img) 28](listing-url)`` — the photo-count badge sits
#: between the two links); the alt text carries the data.
_IMG_HEADING_RE = re.compile(
    r"^(?:## )?\[!\[Image \d+: ([^\]]+)\]\([^)]+\)[^\]]*\]\(([^)]+)\)", re.M
)
_PRICE_LINE_RE = re.compile(r"^([\d.,]+)\s*€")
#: Private-seller line: "Dizel | 2010 Gornji Milanovac". The location must not
#: look like a spec fragment ("Dizel | 1968 cm 3" is fuel + displacement).
_SPEC_LINE_RE = re.compile(r"^(.+?)\s*\|\s*(\d{4})\s+([A-ZŠĐČĆ][^|]*)$")
#: Dealer line: "2018. Džip/SUV".
_YEAR_LINE_RE = re.compile(r"^(\d{4})\.\s+(.+)$")
#: Dealer fuel line: "Dizel | 1968 cm 3".
_DISPLACEMENT_LINE_RE = re.compile(r"^([A-ZŠĐČĆ][^|]{1,30})\s*\|\s*[\d.,]+\s*cm\s*3?$")
_KM_LINE_RE = re.compile(r"^([\d.,]+)\s*km$")
_YEAR_ALT_RE = re.compile(r"\b(\d{4})\.\s")
_ALT_PRICE_RE = re.compile(r"Cena\s+([\d.,]+)\s*€")
_TITLE_HEAD_RE = re.compile(r"^Title:\s*(.+)$", re.M)
_FIRST_H2_RE = re.compile(r"^## (.+)$", re.M)
_DATE_OBJAVE_RE = re.compile(r"^Datum objave:\s*(\d{1,2})\.(\d{1,2})\.(\d{4})\s*$", re.M)
_SPEC_LINE_KV_RE = re.compile(r"^([A-ZŠĐČĆ][^:\n]{1,40}):(.*)$")
_REMOVED_RE = re.compile(r"oglas (nije više dostupan|je obrisan|više ne postoji)", re.I)


def _read_markdown(url: str, timeout: float) -> str:
    """Fetch a page as markdown through the Web channel's Jina Reader."""
    from .web import WebChannel

    try:
        return WebChannel().read(url, timeout=timeout)
    except RuntimeError as exc:
        raise ReachError(UPSTREAM_BROKEN, str(exc)) from None


def _ddmmyyyy_to_iso(day: str, month: str, year: str):
    try:
        return datetime(int(year), int(month), int(day)).strftime("%Y-%m-%dT%H:%M:%SZ")
    except ValueError:
        return None


def _parse_search_markdown(markdown: str, limit: int) -> list:
    """Listing blocks from a Jina-rendered search page.

    Jina renders each result twice: an image-link heading whose alt text
    carries the data, then the real ``## [title](url)`` heading. Two block
    layouts exist: private sellers use one combined ``fuel | year location``
    line, dealer ads use one field per line (price, ``2018. Džip/SUV``,
    ``Dizel | 1968 cm 3``, km, ..., location last). The alt text is the
    fallback for a missing year/location.
    """
    alts_by_id: dict[str, str] = {}
    for match in _IMG_HEADING_RE.finditer(markdown):
        href_match = _LISTING_HREF_RE.search(match.group(2))
        if href_match:
            alts_by_id.setdefault(href_match.group(1), match.group(1).strip())

    items = []
    seen_ids = set()
    headings = list(_HEADING_RE.finditer(markdown))
    for index, match in enumerate(headings):
        title = match.group(1).strip()
        if title.startswith("!["):
            continue
        href_match = _LISTING_HREF_RE.search(match.group(2))
        if not href_match:
            continue
        ad_id = href_match.group(1)
        if ad_id in seen_ids:
            continue
        seen_ids.add(ad_id)
        url = href_match.group(0)
        block_start = match.end()
        block_end = headings[index + 1].start() if index + 1 < len(headings) else len(markdown)
        price = fuel = year = location = kilometraza = None
        for line in markdown[block_start:block_end].splitlines():
            line = line.strip()
            if price is None:
                price_match = _PRICE_LINE_RE.match(line)
                if price_match:
                    price = price_match.group(1) + " €"
                    continue
            year_match = _YEAR_LINE_RE.match(line)
            if year_match and year is None:
                year = year_match.group(1)
                continue
            spec_match = _SPEC_LINE_RE.match(line)
            if spec_match and year is None:
                fuel, year, location = spec_match.groups()
                continue
            if fuel is None:
                disp_match = _DISPLACEMENT_LINE_RE.match(line)
                if disp_match:
                    fuel = disp_match.group(1).strip()
                    continue
            km_match = _KM_LINE_RE.match(line)
            if km_match:
                kilometraza = km_match.group(1) + " km"
        alt = alts_by_id.get(ad_id, "")
        if alt:
            if year is None:
                year_alt = _YEAR_ALT_RE.search(alt)
                if year_alt:
                    year = year_alt.group(1)
            if location is None:
                last_segment = alt.rsplit(",", 1)[-1].strip()
                if (
                    last_segment
                    and "|" not in last_segment
                    and not _PRICE_LINE_RE.match(last_segment)
                    and not _KM_LINE_RE.match(last_segment)
                    and not _YEAR_LINE_RE.match(last_segment)
                ):
                    location = last_segment
        text = " | ".join(
            part for part in (price, fuel, year, kilometraza, location) if part
        ) or None
        items.append(
            make_item(
                title=title or None,
                url=url,
                text=text,
                raw={"source": "polovni-automobili-search", "price": price,
                     "year": year, "fuel": fuel, "kilometraza": kilometraza,
                     "location": location},
            )
        )
        if len(items) >= limit:
            break
    return items


def _section(markdown: str, heading: str) -> str:
    """Text between a ``## heading`` and the next ``## `` heading."""
    start = markdown.find(f"## {heading}")
    if start < 0:
        return ""
    start += len(heading) + 3
    rest = markdown[start:]
    end = rest.find("\n## ")
    return rest if end < 0 else rest[:end]


def _parse_listing_detail(markdown: str, url: str) -> dict:
    title_match = _TITLE_HEAD_RE.search(markdown)
    title = title_match.group(1).strip() if title_match else None
    if title:
        title = re.sub(r"\s*\|\s*Polovni Automobili$", "", title)
    if not title:
        h2 = _FIRST_H2_RE.search(markdown)
        title = h2.group(1).strip() if h2 else None

    specs = {}
    for line in _section(markdown, "Opšte informacije").splitlines():
        kv = _SPEC_LINE_KV_RE.match(line.strip())
        if kv:
            specs[kv.group(1).strip()] = kv.group(2).strip()

    price_match = _ALT_PRICE_RE.search(markdown)
    price = (price_match.group(1) + " €") if price_match else None

    description = _section(markdown, "Opis").strip()
    description = re.split(r"\nKalkulator keš kredita", description)[0].strip()

    published = None
    date_match = _DATE_OBJAVE_RE.search(markdown)
    if date_match:
        published = _ddmmyyyy_to_iso(*date_match.groups())

    return {"title": title, "price": price, "specs": specs,
            "description": description, "published": published}


class PolovniAutomobiliChannel(Channel):
    name = "polovniautomobili"
    description = "Polovni automobili — pretraga i čitanje oglasa polovnih automobila"

    level = "experimental"
    actions = (
        Action(
            "search",
            "Search car listings by keyword",
            (
                Param("query", "search keywords, e.g. golf, bmava x3"),
                Param("limit", "max listings", required=False, type=int, default=10),
            ),
            (("jina", "_search"),),
            live_test={"query": "golf", "limit": 3},
            timeout=60,
        ),
        Action(
            "read",
            "Read one car listing: price, specs, description",
            (Param("target", "listing URL, e.g. https://www.polovniautomobili.com/auto-oglasi/12345/slug"),),
            (("jina", "_read_listing"),),
            live_test={"target": "https://www.polovniautomobili.com/auto-oglasi/29075442/audi-q2-4x4-3xs-line-190-ks"},
            timeout=60,
        ),
    )

    def can_handle(self, url: str) -> bool:
        return host_matches(url, "polovniautomobili.com")

    # ------------------------------------------------------------------ #
    # Unified entry backends
    # ------------------------------------------------------------------ #

    def _search(self, *, query: str, limit: int, timeout: float) -> list:
        url = f"{_BASE}{_SEARCH_PATH}?{urlencode({'keyword': query})}"
        markdown = _read_markdown(url, timeout)
        items = _parse_search_markdown(markdown, limit)
        if not items:
            raise ReachError(NOT_FOUND, f"No Polovni automobili listings for: {query}")
        return items

    def _read_listing(self, *, target: str, timeout: float) -> list:
        try:
            url = normalize_public_http_url(target)
        except ValueError:
            raise ReachError(BAD_INPUT, "target must be a public http(s) URL") from None
        if not host_matches(url, "polovniautomobili.com"):
            raise ReachError(BAD_INPUT, "Expected a polovniautomobili.com listing URL")
        markdown = _read_markdown(url, timeout)
        if _REMOVED_RE.search(markdown):
            raise ReachError(NOT_FOUND, f"Listing is no longer available: {url}")
        detail = _parse_listing_detail(markdown, url)
        if not detail["title"] and not detail["specs"]:
            raise ReachError(UPSTREAM_BROKEN, f"Could not parse listing from {url}")
        specs_text = "\n".join(f"{key}: {value}" for key, value in detail["specs"].items())
        text = detail["description"] or specs_text or None
        if detail["price"] and text:
            text = f"Cena: {detail['price']}\n\n{text}"
        elif detail["price"]:
            text = f"Cena: {detail['price']}"
        return [
            make_item(
                title=detail["title"],
                url=url,
                published_at=detail["published"],
                text=text,
                raw={"source": "polovni-automobili-listing",
                     "price": detail["price"], "specs": detail["specs"]},
            )
        ]