# -*- coding: utf-8 -*-
"""Serbian real estate — 4zida.rs, cityexpert.rs and nekretnine.rs.

Public pages only, no login, no API keys:
  - search: Exa scoped to the three real-estate domains (none of them offers
            a keyless server-side search endpoint we may call).
  - latest: 4zida's newest-ads sitemap (plain HTTP, ordered newest first).
  - read:   4zida ad pages expose JSON-LD (RealEstateListing + Offer);
            cityexpert detail pages are server-rendered (og:title carries
            type, structure, area, location and price); nekretnine.rs sits
            behind a DataDome challenge and its ad pages are read through
            Jina Reader (the Web channel's reader), like polovniautomobili.
  - watch:  the alert primitive — returns only listings that a previous
            `watch` run has not seen yet. Seen listing URLs live in
            ~/.agent-reach/state.json under "watch.nekretnine"; the first
            run baselines the sitemap and returns the current newest ads.

robots.txt status (checked 2026-12): 4zida.rs publishes an llms.txt for AI
agents and allows public pages; cityexpert.rs and nekretnine.rs allow public
pages (nekretnine.rs disallows its /search-list and /user/ paths, which are
never touched here).
"""

import json
import re
import xml.etree.ElementTree as ET
from typing import Optional

from agent_reach.runtime import state
from agent_reach.runtime.result import (
    BAD_INPUT,
    NOT_FOUND,
    UPSTREAM_BROKEN,
    ReachError,
    make_item,
)
from agent_reach.utils.url import host_matches, normalize_public_http_url

from .base import Action, Channel, Param
from .news import _OG_TITLE_RE, _extract_article_text, _fetch, _rss_to_iso

_4ZIDA_BASE = "https://www.4zida.rs"
_4ZIDA_NEWEST = _4ZIDA_BASE + "/sitemap/ads/newest.xml"

#: Hosts the channel owns; cityexpert.rs serves from the bare domain.
_RE_HOSTS = ("4zida.rs", "cityexpert.rs", "nekretnine.rs")

#: Seen-ad-ID cap for the `watch` ledger (the sitemap holds ~650 entries).
_SEEN_CAP = 3000

_LDJSON_RE = re.compile(r'<script type="application/ld\+json">(.*?)</script>', re.S)
_AD_PATH_RE = re.compile(
    r"^/(prodaja|izdavanje)-([a-z0-9-]+)/([^/]+)/([^/]+)/([0-9a-z]{4,})$"
)
#: cityexpert prices use both "297.500 €" and "297500€"; nekretnine.rs uses
#: "€ 165.000"; areas use "85 m²"/"85m²".
_CE_PRICE_RE = re.compile(r"([\d][\d.,]*)\s*€")
_CE_PRICE_PREFIX_RE = re.compile(r"€\s*([\d][\d.,]*)")
_CE_AREA_RE = re.compile(r"([\d][\d.,]*)\s*m²")
_CE_ID_RE = re.compile(r"/(\d{4,})/")
#: Jina Reader prefixes each page with a "Title:"/"Published Time:" header.
_JINA_TITLE_RE = re.compile(r"^Title:\s*(.+)$", re.M)
_JINA_PUBLISHED_RE = re.compile(r"^Published Time:\s*(.+)$", re.M)
_JINA_IMG_RE = re.compile(r"!\[[^\]]*\]\([^)]*\)")
#: nekretnine.rs renders a Didomi consent wall inside the page text.
_CONSENT_RE = re.compile(
    r"continue without agreeing|your \d+ partners|didomi|cookie|privacy policy", re.I
)

#: JSON-LD node types that describe the advertised property itself.
_PROPERTY_TYPES = (
    "Apartment", "House", "Building", "Land", "Garage",
    "BusinessFacility", "CommercialRealEstate", "RealEstateListing",
)


def _read_markdown(url: str, timeout: float) -> str:
    """Fetch a page as markdown through the Web channel's Jina Reader."""
    from .web import WebChannel

    try:
        return WebChannel().read(url, timeout=timeout)
    except RuntimeError as exc:
        raise ReachError(UPSTREAM_BROKEN, str(exc)) from None


def _child_text(node, name: str):
    """Text of a sitemap child element, namespace-agnostic."""
    for child in node:
        if child.tag.split("}")[-1] == name:
            return (child.text or "").strip()
    return None


def _parse_newest_sitemap(xml_text: str) -> list:
    """4zida newest-ads sitemap entries, newest first, with slug-derived fields."""
    try:
        root = ET.fromstring(xml_text)
    except ET.ParseError as exc:
        raise ReachError(UPSTREAM_BROKEN, f"4zida newest-ads sitemap is not valid XML: {exc}") from None
    items = []
    for node in root:
        if node.tag.split("}")[-1] != "url":
            continue
        url = _child_text(node, "loc")
        if not url:
            continue
        path = "/" + url.split("://", 1)[-1].split("/", 1)[-1].split("?", 1)[0]
        match = _AD_PATH_RE.match(path)
        lastmod = _child_text(node, "lastmod") or ""
        published = lastmod if re.match(r"^\d{4}-\d{2}-\d{2}$", lastmod) else None
        raw = {"source": "4zida-newest", "url": url}
        title = None
        if match:
            transaction, ptype, city, structure, ad_id = match.groups()
            title = f"{structure.replace('-', ' ')} — {city.replace('-', ' ')}"
            raw.update({
                "ad_id": ad_id,
                "transaction": transaction,
                "property_type": ptype.replace("-", " "),
                "city": city.replace("-", " "),
                "structure": structure.replace("-", " "),
            })
        items.append(
            make_item(
                title=title,
                url=url,
                published_at=published,
                text=(f"{transaction} {ptype.replace('-', ' ')}" if match else None),
                raw=raw,
            )
        )
    if not items:
        raise ReachError(UPSTREAM_BROKEN, "4zida newest-ads sitemap contains no ads")
    return items


def _jsonld_nodes(html: str):
    for match in _LDJSON_RE.finditer(html):
        try:
            data = json.loads(match.group(1))
        except ValueError:
            continue
        if isinstance(data, list):
            yield from (n for n in data if isinstance(n, dict))
        elif isinstance(data, dict):
            graph = data.get("@graph")
            if isinstance(graph, list):
                yield from (n for n in graph if isinstance(n, dict))
            else:
                yield data


def _number(value):
    if isinstance(value, (int, float)):
        return value
    if isinstance(value, dict):
        return _number(value.get("value"))
    return None


def _path_of(url: str) -> str:
    return "/" + url.split("://", 1)[-1].split("/", 1)[-1].split("?", 1)[0].split("#", 1)[0]


def _ad_id_of(url: str):
    match = _AD_PATH_RE.match(_path_of(url))
    return match.group(5) if match else None


def _read_4zida(url: str, timeout: float) -> dict:
    html = _fetch(url, timeout)
    offer = None
    # The graph splits the ad across several nodes (RealEstateListing,
    # Apartment/House, Offer); take the first value found for each field.
    fields: dict = {}
    for node in _jsonld_nodes(html):
        node_type = str(node.get("@type") or "")
        if node_type == "Offer":
            offer = offer or node
            continue
        if node_type not in _PROPERTY_TYPES:
            continue
        for key in ("name", "description", "floorSize", "numberOfRooms", "address"):
            if not fields.get(key) and node.get(key):
                fields[key] = node.get(key)
    if offer is None and not fields:
        raise ReachError(UPSTREAM_BROKEN, f"Could not parse the 4zida ad at {url}")

    title = fields.get("name") or (offer or {}).get("name")
    description = str(fields.get("description") or "").strip()
    price = _number((offer or {}).get("price"))
    currency = (offer or {}).get("priceCurrency")
    specs = []
    if price is not None:
        specs.append(f"Cena: {price:,.0f} {currency or 'EUR'}".replace(",", "."))
    floor_size = _number(fields.get("floorSize"))
    if floor_size:
        specs.append(f"Površina: {floor_size:g} m²")
    rooms = _number(fields.get("numberOfRooms"))
    if rooms:
        specs.append(f"Sobe: {rooms:g}")
    address = fields.get("address") or {}
    locality = address.get("addressLocality") if isinstance(address, dict) else None
    if locality:
        specs.append(f"Mesto: {locality}")

    text = "\n\n".join(p for p in (description, " · ".join(specs)) if p) or None
    return {
        "title": (title or "").strip() or None,
        "text": text,
        "raw": {
            "source": "4zida-ad",
            "ad_id": _ad_id_of(url),
            "price": price,
            "currency": currency,
            "floor_size": floor_size,
            "rooms": rooms,
            "locality": locality,
        },
    }


def _read_cityexpert(url: str, timeout: float) -> dict:
    html = _fetch(url, timeout)
    title_match = _OG_TITLE_RE.search(html)
    title = (title_match.group(1) if title_match else "").strip() or None
    body = _extract_article_text(html)
    haystack = f"{title or ''}\n{body}"
    price_match = _CE_PRICE_RE.search(haystack) or _CE_PRICE_PREFIX_RE.search(haystack)
    area_match = _CE_AREA_RE.search(haystack)
    id_match = _CE_ID_RE.search(url)
    if not title and not body:
        raise ReachError(UPSTREAM_BROKEN, f"Could not parse the CityExpert ad at {url}")
    return {
        "title": title,
        "text": body or title,
        "raw": {
            "source": "cityexpert-ad",
            "ad_id": id_match.group(1) if id_match else None,
            "price_eur": price_match.group(1) if price_match else None,
            "area_sqm": area_match.group(1) if area_match else None,
        },
    }


def _read_nekretnine_rs(url: str, timeout: float) -> dict:
    markdown = _read_markdown(url, timeout)
    title_match = _JINA_TITLE_RE.search(markdown)
    published_match = _JINA_PUBLISHED_RE.search(markdown)
    title = (title_match.group(1) if title_match else "").strip() or None
    price_match = _CE_PRICE_RE.search(markdown) or _CE_PRICE_PREFIX_RE.search(markdown)
    lines = [
        line.strip()
        for line in _JINA_IMG_RE.sub("", markdown).splitlines()
        if line.strip() and not _CONSENT_RE.search(line)
    ]
    text = "\n".join(lines).strip() or None
    if not title and not text:
        raise ReachError(UPSTREAM_BROKEN, f"Could not parse the nekretnine.rs page at {url}")
    published = published_match.group(1).strip() if published_match else None
    return {
        "title": title,
        "text": text,
        "published": _rss_to_iso(published) if published else None,
        "raw": {
            "source": "nekretnine-rs-jina",
            "price_eur": price_match.group(1) if price_match else None,
        },
    }


class NekretnineChannel(Channel):
    name = "nekretnine"
    description = (
        "Nekretnine — Serbian real estate (4zida.rs, CityExpert, nekretnine.rs): "
        "search, newest listings, ad details and new-listing alerts"
    )

    level = "default"
    actions = (
        Action(
            "search",
            "Search listings across 4zida.rs, CityExpert and nekretnine.rs",
            (
                Param("query", "listing keywords, e.g. 'troiposoban stan Vračar'"),
                Param("limit", "max listings", required=False, type=int, default=5),
            ),
            (("exa-scoped", "_search"),),
            live_test={"query": "stan Beograd prodaja", "limit": 2},
        ),
        Action(
            "latest",
            "Newest 4zida listings (site-wide, newest first)",
            (Param("limit", "max listings", required=False, type=int, default=10),),
            (("sitemap", "_latest"),),
            live_test={"limit": 3},
            timeout=45,
        ),
        Action(
            "read",
            "Read one ad: price, area, location and description",
            (Param("target", "ad URL from 4zida.rs, cityexpert.rs or nekretnine.rs"),),
            (("direct", "_read_ad"),),
            live_test={
                "target": "https://www.4zida.rs/prodaja-stanova/novi-zeleznik-cukarica-opstina-beograd/troiposoban-stan/6b231cd9fca5558029023af5"
            },
            timeout=60,
            public_web=("nekretnine.rs",),
        ),
        Action(
            "watch",
            "Alert primitive: 4zida listings not seen by the previous watch run "
            "(the first run baselines the sitemap and returns the current newest ads)",
            (
                Param("limit", "max new listings", required=False, type=int, default=20),
                Param("query", "optional substring filter on the listing URL, e.g. a city or 'izdavanje'",
                      required=False),
            ),
            (("sitemap", "_watch"),),
            timeout=45,
        ),
    )

    def can_handle(self, url: str) -> bool:
        return host_matches(url, *_RE_HOSTS)

    # ------------------------------------------------------------------ #
    # Unified entry backends
    # ------------------------------------------------------------------ #

    def _search(self, *, query: str, limit: int, timeout: float) -> list:
        from .web import _exa_call, _parse_exa_text

        # Exa's hosted MCP has no domain filter; steering via `objective`
        # plus a host filter below is what works.
        objective = (
            "Only pages from Serbian real-estate listing sites should rank first: "
            "4zida.rs, cityexpert.rs (CityExpert) and nekretnine.rs. Exclude "
            "guide-only pages, news sites and other domains."
        )
        text = _exa_call(
            "web_search_exa",
            {"query": query, "objective": objective, "numResults": max(limit * 2, 10)},
            timeout,
        )
        items = [
            item
            for item in _parse_exa_text(text)
            if host_matches(str(item.get("url") or ""), *_RE_HOSTS)
        ]
        if not items:
            raise ReachError(NOT_FOUND, f"No real-estate results for: {query}")
        return items[:limit]

    def _latest(self, *, limit: int, timeout: float) -> list:
        return _parse_newest_sitemap(_fetch(_4ZIDA_NEWEST, timeout))[: max(1, limit)]

    def _read_ad(self, *, target: str, timeout: float) -> list:
        try:
            url = normalize_public_http_url(target)
        except ValueError:
            raise ReachError(BAD_INPUT, "target must be a public http(s) URL") from None
        if not host_matches(url, *_RE_HOSTS):
            raise ReachError(BAD_INPUT, "Expected an ad URL from 4zida.rs, cityexpert.rs or nekretnine.rs")
        if host_matches(url, "4zida.rs"):
            detail = _read_4zida(url, timeout)
        elif host_matches(url, "cityexpert.rs"):
            detail = _read_cityexpert(url, timeout)
        else:
            detail = _read_nekretnine_rs(url, timeout)
        published = detail.get("published")
        return [
            make_item(
                title=detail["title"],
                url=url,
                published_at=published,
                text=detail["text"],
                raw=detail["raw"],
            )
        ]

    def _watch(self, *, limit: int, timeout: float, query: Optional[str] = None) -> list:
        entries = _parse_newest_sitemap(_fetch(_4ZIDA_NEWEST, timeout))
        if query and str(query).strip():
            needle = str(query).strip().lower()
            entries = [e for e in entries if needle in str(e.get("url") or "").lower()]
            if not entries:
                raise ReachError(
                    NOT_FOUND,
                    f"No 4zida listings matching '{query}' in the newest-ads sitemap",
                    hint="The sitemap holds only the ~650 newest ads; broaden the filter "
                         "or use `search` for older listings.",
                )
        saved = state.load().get("watch", {}).get("nekretnine", {})
        seen = {str(i) for i in saved.get("seen", [])}
        first_run = not saved
        # Key the ledger by listing URL: every sitemap entry has one, while
        # only ad-shaped URLs carry an ad_id.
        current = [str(e.get("url")) for e in entries if e.get("url")]
        fresh = entries if first_run else [e for e in entries if str(e.get("url")) not in seen]

        def change(data):
            ledger = data.setdefault("watch", {}).setdefault("nekretnine", {})
            merged = list(dict.fromkeys(current + [str(i) for i in ledger.get("seen", [])]))
            ledger["seen"] = merged[:_SEEN_CAP]
            ledger["updated_at"] = state.now()
            ledger.setdefault("baseline_at", state.now())

        state.mutate(change)
        if not fresh:
            raise ReachError(
                NOT_FOUND,
                "No new 4zida listings since the previous watch run",
                hint="Run `watch` again later; the seen-ad ledger lives in ~/.agent-reach/state.json.",
            )
        return fresh[: max(1, limit)]