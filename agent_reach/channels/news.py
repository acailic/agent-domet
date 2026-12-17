# -*- coding: utf-8 -*-
"""Balkan news — N1 Info (n1info.rs) and RTS (rts.rs).

Public pages only, no login, no API keys:
  - latest: N1's RSS feed plus RTS front-page listing (partial success allowed)
  - search: Exa scoped to the two news domains (both sites lack server-side search)
  - read:   direct HTML extraction; weak extractions fall back to the Web
            channel's Jina Reader via the action's public_web scope.

robots.txt status (checked 2026-12): n1info.rs and rts.rs allow public pages;
their internal /api/ endpoints are disallowed and are never touched here.
"""

import re
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime

import requests

from agent_reach.runtime.result import (
    BAD_INPUT,
    NOT_FOUND,
    RATE_LIMITED,
    TIMEOUT,
    UPSTREAM_BROKEN,
    ReachError,
    make_item,
)
from agent_reach.utils.url import host_matches, normalize_public_http_url

from .base import Action, Channel, Param

_UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"
_MAX_BYTES = 3 * 1024 * 1024
_N1_FEED = "https://n1info.rs/feed"
_RTS_VESTI = "https://www.rts.rs/vesti.html"
_RTS_BASE = "https://www.rts.rs"
#: Hosts the channel owns; n1info.rs covers www/n1info.rs subdomains, and
#: rs.n1info.com is the legacy host that redirects to n1info.rs.
_NEWS_HOSTS = ("n1info.rs", "rs.n1info.com", "rts.rs")
#: Scopes used for the public-web (Jina) fallback on `read`.
_PUBLIC_SCOPES = ("n1info.rs", "rts.rs")

_TAG_RE = re.compile(r"<[^>]+>")
_SCRIPT_RE = re.compile(r"<script.*?</script>|<style.*?</style>", re.S)
_PARA_RE = re.compile(r"<p[^>]*>(.*?)</p>", re.S)
_OG_TITLE_RE = re.compile(r'<meta property="og:title" content="([^"]*)"', re.I)
_PAGE_TITLE_RE = re.compile(r"<title[^>]*>(.*?)</title>", re.S | re.I)
_DATE_PUBLISHED_RE = re.compile(r'"datePublished"\s*:\s*"([^"]+)"')
_META_DATE_RE = re.compile(
    r'<meta (?:property|name)="article:published_time" content="([^"]*)"', re.I
)
#: RTS front pages carry cookie/ad notices and pipe-separated nav rows as <p>.
_BOILERPLATE_RE = re.compile(
    r"we use cookies|google analytics|privacy policy|cookie policy|sve o kolačić",
    re.I,
)
_RTS_ARTICLE_HREF_RE = re.compile(r'href="(/vesti/[^/]+/\d+/[^"]+\.html)"')
_RTS_TAG_RE = re.compile(r"<a\b[^>]*>")
_RTS_TITLE_RE = re.compile(r'title="([^"]*)"')


def _fetch(url: str, timeout: float) -> str:
    """GET a public page with a bounded size; map HTTP errors to ReachError."""
    budget = max(1.0, min(float(timeout), 30.0))
    try:
        resp = requests.get(url, headers={"User-Agent": _UA}, timeout=budget)
    except requests.Timeout as exc:
        raise ReachError(TIMEOUT, f"{url} did not answer in time") from exc
    except requests.RequestException as exc:
        raise ReachError(UPSTREAM_BROKEN, f"network error: {exc}") from exc
    if resp.status_code == 404:
        raise ReachError(NOT_FOUND, f"HTTP 404: {url}")
    if resp.status_code == 429:
        raise ReachError(RATE_LIMITED, "HTTP 429 from the news site")
    if resp.status_code >= 400:
        raise ReachError(UPSTREAM_BROKEN, f"HTTP {resp.status_code}: {url}")
    if len(resp.content) > _MAX_BYTES:
        raise ReachError(UPSTREAM_BROKEN, f"response from {url} exceeds {_MAX_BYTES} bytes")
    # Both sites serve UTF-8 without always declaring it; requests would
    # otherwise fall back to ISO-8859-1 for text/* and mangle Serbian diacritics.
    if "charset" not in resp.headers.get("content-type", "").lower():
        resp.encoding = "utf-8"
    return resp.text


def _rss_to_iso(value: str):
    """RFC 822 feed date or ISO 8601 JSON-LD date → ISO 8601 UTC, or None."""
    value = (value or "").strip()
    if not value:
        return None
    try:
        moment = parsedate_to_datetime(value)
    except (TypeError, ValueError):
        moment = None
    if moment is None:
        try:
            moment = datetime.fromisoformat(value.replace("Z", "+00:00"))
        except ValueError:
            return None
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=timezone.utc)
    return moment.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _parse_n1_feed(xml_text: str) -> list:
    try:
        root = ET.fromstring(xml_text)
    except ET.ParseError as exc:
        raise ReachError(UPSTREAM_BROKEN, f"N1 feed is not valid XML: {exc}") from None
    items = []
    for node in root.iter("item"):
        title = (node.findtext("title") or "").strip()
        link = (node.findtext("link") or "").strip()
        description = (node.findtext("description") or "").strip()
        published = _rss_to_iso(node.findtext("pubDate") or "")
        if not title and not link:
            continue
        items.append(
            make_item(
                title=title or None,
                url=link or None,
                published_at=published,
                text=_TAG_RE.sub(" ", description).strip() or None,
                raw={"source": "n1-rss"},
            )
        )
    return items


def _parse_rts_listing(html: str) -> list:
    """Article links from the RTS Vesti front page; no per-item dates exist there."""
    items, seen = [], set()
    for tag in _RTS_TAG_RE.findall(html):
        match = _RTS_ARTICLE_HREF_RE.search(tag)
        if not match:
            continue
        href = match.group(1)
        if href in seen:
            continue
        seen.add(href)
        title_match = _RTS_TITLE_RE.search(tag)
        title = (title_match.group(1) if title_match else "").strip()
        items.append(
            make_item(
                title=title or None,
                url=_RTS_BASE + href,
                raw={"source": "rts-listing"},
            )
        )
    return items


def _extract_article_text(html: str) -> str:
    clean = _SCRIPT_RE.sub(" ", html)
    paragraphs = []
    for raw in _PARA_RE.findall(clean):
        text = re.sub(r"\s+", " ", _TAG_RE.sub(" ", raw)).strip()
        if len(text) < 80 or _BOILERPLATE_RE.search(text):
            continue
        if text.count("|") >= 2:  # nav rows and breadcrumb lists
            continue
        paragraphs.append(text)
    return "\n\n".join(paragraphs)


class NewsChannel(Channel):
    name = "news"
    description = "Balkan news — N1 Info and RTS search, headlines and articles"

    level = "default"
    actions = (
        Action(
            "search",
            "Search N1 Info and RTS articles",
            (
                Param("query", "search keywords"),
                Param("limit", "max results", required=False, type=int, default=5),
            ),
            (("exa-scoped", "_search"),),
            live_test={"query": "Beograd", "limit": 2},
        ),
        Action(
            "latest",
            "Latest headlines: N1 Info RSS plus RTS front page",
            (Param("limit", "max headlines", required=False, type=int, default=10),),
            (("news-sites", "_latest"),),
            live_test={"limit": 3},
        ),
        Action(
            "read",
            "Read an N1 Info or RTS article",
            (Param("target", "article URL"),),
            (("direct", "_read_article"),),
            live_test={"target": "https://n1info.rs/biznis/ko-su-najveci-duznici-za-struju-eps-dug/"},
            public_web=_PUBLIC_SCOPES,
        ),
    )

    def can_handle(self, url: str) -> bool:
        return host_matches(url, *_NEWS_HOSTS)

    # ------------------------------------------------------------------ #
    # Unified entry backends
    # ------------------------------------------------------------------ #

    def _search(self, *, query: str, limit: int, timeout: float) -> list:
        from .web import _exa_call, _parse_exa_text

        # Exa's hosted MCP has no domain filter (includeDomains is rejected);
        # steering via `objective` plus a host filter below is what works.
        objective = (
            "Only pages from n1info.rs (N1 Info) or rts.rs (Radio Television of "
            "Serbia) news sites should rank first. Exclude tourism sites, "
            "wikipedia and other domains."
        )
        text = _exa_call(
            "web_search_exa",
            {"query": query, "objective": objective, "numResults": max(limit * 2, 10)},
            timeout,
        )
        items = [
            item
            for item in _parse_exa_text(text)
            if host_matches(str(item.get("url") or ""), *_NEWS_HOSTS)
        ]
        if not items:
            raise ReachError(NOT_FOUND, f"No N1/RTS results for: {query}")
        return items[:limit]

    def _latest(self, *, limit: int, timeout: float) -> list:
        items, errors = [], []
        for source in (self._n1_latest, self._rts_latest):
            try:
                items.extend(source(timeout))
            except ReachError as exc:
                errors.append(exc)
        if not items:
            raise errors[0]
        return items[:limit]

    @staticmethod
    def _n1_latest(timeout: float) -> list:
        return _parse_n1_feed(_fetch(_N1_FEED, timeout))

    @staticmethod
    def _rts_latest(timeout: float) -> list:
        return _parse_rts_listing(_fetch(_RTS_VESTI, timeout))

    def _read_article(self, *, target: str, timeout: float) -> list:
        try:
            url = normalize_public_http_url(target)
        except ValueError:
            raise ReachError(BAD_INPUT, "target must be a public http(s) URL") from None
        if not host_matches(url, *_NEWS_HOSTS):
            raise ReachError(BAD_INPUT, "Expected an n1info.rs or rts.rs article URL")
        html = _fetch(url, timeout)
        title_match = _OG_TITLE_RE.search(html) or _PAGE_TITLE_RE.search(html)
        title = (title_match.group(1) if title_match else "").strip()
        date_match = _DATE_PUBLISHED_RE.search(html) or _META_DATE_RE.search(html)
        published = _rss_to_iso(date_match.group(1)) if date_match else None
        text = _extract_article_text(html)
        if len(text) < 200:
            # Transient: the dispatcher retries via the public-web (Jina) route.
            raise ReachError(UPSTREAM_BROKEN, f"Could not extract article body from {url}")
        return [make_item(title=title or None, url=url, published_at=published, text=text,
                          raw={"source": "direct-html"})]