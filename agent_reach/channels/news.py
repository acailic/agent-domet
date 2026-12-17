# -*- coding: utf-8 -*-
"""Balkan news — N1 Info, RTS, Danas, Nova.rs, Vreme, RSE and BIRN.

Public pages only, no login, no API keys:
  - latest: one or more RSS feeds plus the RTS front-page listing
            (partial success allowed; `source` picks a single outlet)
  - search: Exa scoped to the news domains (most sites lack server-side search)
  - read:   direct HTML extraction; weak extractions fall back to the Web
            channel's Jina Reader via the action's public_web scope.

Feeds (checked 2026-12): n1info.rs/feed, danas.rs/rss/, nova.rs/feed/,
vreme.com/rss/, slobodnaevropa.org/api/ (RSE/RL Serbian service top stories)
and balkaninsight.com/feed/ (BIRN regional investigative reporting).
robots.txt status: these sites allow public pages; their internal /api/
endpoints that robots.txt disallows are never touched here.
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
_DANAS_FEED = "https://www.danas.rs/rss/"
_NOVA_FEED = "https://nova.rs/feed/"
_VREME_FEED = "https://www.vreme.com/rss/"
#: Radio Slobodna Evropa (Serbian service) publishes its top-stories feed at /api/.
_RSE_FEED = "https://www.slobodnaevropa.org/api/"
_BIRN_FEED = "https://balkaninsight.com/feed/"
_RTS_VESTI = "https://www.rts.rs/vesti.html"
_RTS_BASE = "https://www.rts.rs"
#: Hosts the channel owns; n1info.rs covers www/n1info.rs subdomains, and
#: rs.n1info.com is the legacy host that redirects to n1info.rs.
_NEWS_HOSTS = (
    "n1info.rs", "rs.n1info.com", "rts.rs",
    "danas.rs", "nova.rs", "vreme.com",
    "slobodnaevropa.org", "balkaninsight.com",
)
#: Scopes used for the public-web (Jina) fallback on `read`.
_PUBLIC_SCOPES = (
    "n1info.rs", "rts.rs", "danas.rs", "nova.rs", "vreme.com",
    "slobodnaevropa.org", "balkaninsight.com",
)
#: `latest` source values, in merge order for "all".
_SOURCES = ("n1", "rts", "danas", "nova", "vreme", "rse", "birn")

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


def _parse_rss(xml_text: str, source: str) -> list:
    """Generic RSS 2.0 <item> parsing shared by every feed-based source."""
    try:
        root = ET.fromstring(xml_text)
    except ET.ParseError as exc:
        raise ReachError(UPSTREAM_BROKEN, f"{source} feed is not valid XML: {exc}") from None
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
                raw={"source": source},
            )
        )
    return items


def _parse_n1_feed(xml_text: str) -> list:
    return _parse_rss(xml_text, "n1-rss")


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
    description = (
        "Balkan news — N1 Info, RTS, Danas, Nova.rs, Vreme, RSE and BIRN: "
        "search, headlines and articles"
    )

    level = "default"
    actions = (
        Action(
            "search",
            "Search articles across the covered news sites",
            (
                Param("query", "search keywords"),
                Param("limit", "max results", required=False, type=int, default=5),
            ),
            (("exa-scoped", "_search"),),
            live_test={"query": "Beograd", "limit": 2},
        ),
        Action(
            "latest",
            "Latest headlines from one source or all covered outlets",
            (
                Param("limit", "max headlines", required=False, type=int, default=10),
                Param("source", "one of: " + " | ".join(_SOURCES) + " (default: all)",
                      required=False),
            ),
            (("news-sites", "_latest"),),
            live_test={"limit": 3},
        ),
        Action(
            "read",
            "Read an article from a covered news site",
            (Param("target", "article URL"),),
            (("direct", "_read_article"),),
            live_test={"target": "https://n1info.rs/biznis/ko-su-najveci-duznici-za-struju-eps-dug/"},
            public_web=_PUBLIC_SCOPES,
        ),
    )

    def can_handle(self, url: str) -> bool:
        return host_matches(url, *_NEWS_HOSTS)

    def validate_params(self, action: str, params: dict) -> None:
        if action == "latest" and params.get("source") not in (None, "all", *_SOURCES):
            raise ReachError(
                BAD_INPUT,
                f"source must be one of: all, {', '.join(_SOURCES)}",
            )

    # ------------------------------------------------------------------ #
    # Unified entry backends
    # ------------------------------------------------------------------ #

    def _search(self, *, query: str, limit: int, timeout: float) -> list:
        from .web import _exa_call, _parse_exa_text

        # Exa's hosted MCP has no domain filter (includeDomains is rejected);
        # steering via `objective` plus a host filter below is what works.
        objective = (
            "Only pages from Serbian and regional news sites should rank first: "
            "n1info.rs (N1 Info), rts.rs (Radio Television of Serbia), danas.rs "
            "(Danas), nova.rs (Nova), vreme.com (Vreme), slobodnaevropa.org "
            "(Radio Slobodna Evropa) and balkaninsight.com (BIRN/Balkan Insight). "
            "Exclude tourism sites, wikipedia and other domains."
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
            raise ReachError(NOT_FOUND, f"No news results for: {query}")
        return items[:limit]

    def _sources(self, source: str):
        fetchers = {
            "n1": self._n1_latest,
            "rts": self._rts_latest,
            "danas": self._danas_latest,
            "nova": self._nova_latest,
            "vreme": self._vreme_latest,
            "rse": self._rse_latest,
            "birn": self._birn_latest,
        }
        if source in (None, "all"):
            return [fetchers[name] for name in _SOURCES]
        return [fetchers[source]]

    def _latest(self, *, limit: int, timeout: float, source: str = "all") -> list:
        items, errors = [], []
        for fetch in self._sources(source):
            try:
                items.extend(fetch(timeout))
            except ReachError as exc:
                errors.append(exc)
        if not items:
            raise errors[0]
        return items[:limit]

    @staticmethod
    def _n1_latest(timeout: float) -> list:
        return _parse_rss(_fetch(_N1_FEED, timeout), "n1-rss")

    @staticmethod
    def _rts_latest(timeout: float) -> list:
        return _parse_rts_listing(_fetch(_RTS_VESTI, timeout))

    @staticmethod
    def _danas_latest(timeout: float) -> list:
        return _parse_rss(_fetch(_DANAS_FEED, timeout), "danas-rss")

    @staticmethod
    def _nova_latest(timeout: float) -> list:
        return _parse_rss(_fetch(_NOVA_FEED, timeout), "nova-rss")

    @staticmethod
    def _vreme_latest(timeout: float) -> list:
        return _parse_rss(_fetch(_VREME_FEED, timeout), "vreme-rss")

    @staticmethod
    def _rse_latest(timeout: float) -> list:
        return _parse_rss(_fetch(_RSE_FEED, timeout), "rse-rss")

    @staticmethod
    def _birn_latest(timeout: float) -> list:
        return _parse_rss(_fetch(_BIRN_FEED, timeout), "birn-rss")

    def _read_article(self, *, target: str, timeout: float) -> list:
        try:
            url = normalize_public_http_url(target)
        except ValueError:
            raise ReachError(BAD_INPUT, "target must be a public http(s) URL") from None
        if not host_matches(url, *_NEWS_HOSTS):
            raise ReachError(BAD_INPUT, "Expected an article URL from a covered news site")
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