# -*- coding: utf-8 -*-
"""InfoQ (infoq.com) — software news for practitioners, from the public RSS feed.

``https://feed.infoq.com/`` serves RSS 2.0 with about fifteen items at a time
(checked 2026-12-21). Every item carries free-form ``category`` tags, a
``dc:creator`` and a ``pubDate``; feed links carry ``utm_*`` parameters, which
are removed here. Articles are server-rendered HTML: the text sits in
``div.article__data`` and a JSON-LD ``NewsArticle`` block holds the headline,
the author and ``datePublished``. robots.txt (checked 2026-12-21): the feed
host serves no rules, www.infoq.com allows the article paths, disallows a few
prefixes and asks for ``Crawl-delay: 3``; `read` makes one request per call,
refuses the disallowed prefixes and keeps three seconds between article reads
in one process.
"""

import html as html_lib
import json
import re
import time
import xml.etree.ElementTree as ET
from typing import Optional
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from agent_reach.runtime.result import (
    BAD_INPUT,
    NOT_FOUND,
    UPSTREAM_BROKEN,
    ReachError,
    make_item,
)
from agent_reach.utils.url import host_matches, normalize_public_http_url

from .base import Action, Channel, Param
from .news import (
    _OG_TITLE_RE,
    _PAGE_TITLE_RE,
    _extract_article_text,
    _fetch,
    _rss_to_iso,
)

_FEED = "https://feed.infoq.com/"
#: www.infoq.com/robots.txt disallows these prefixes for every user agent.
_DISALLOWED = (
    "/metrics/ajaxMetricsLogAction.action", "/fr/Flash", "/br/Decorators", "/jp/Flash",
    "/social/", "/cn/", "/url/", "/vendorcontent/", "/scripts/",
)
#: The same robots.txt asks for Crawl-delay: 3.
_CRAWL_DELAY = 3.0
_DC = "{http://purl.org/dc/elements/1.1/}"
_LDJSON_RE = re.compile(r'<script type="application/ld\+json">(.*?)</script>', re.S)
_TAG_RE = re.compile(r"<[^>]+>")
_ARTICLE_RE = re.compile(r'<div class="article__data">')
_DIV_RE = re.compile(r"<div\b|</div>")
_OFFSET_RE = re.compile(r"([+-]\d{2})(\d{2})$")
#: The timestamp of the last article read in this process, for the crawl delay.
_last_article_read = 0.0


def _clean_link(url: str) -> str:
    """Drop the feed's ``utm_*`` parameters; everything else stays as it is."""
    parts = urlsplit(url)
    query = [(key, value) for key, value in parse_qsl(parts.query, keep_blank_values=True)
             if not key.casefold().startswith("utm_")]
    return urlunsplit((parts.scheme, parts.netloc, parts.path, urlencode(query), parts.fragment))


def _plain(value: str) -> str:
    return " ".join(html_lib.unescape(_TAG_RE.sub(" ", value or "")).split())


def _parse_feed(xml_text: str) -> list:
    """Feed items in feed order: title, link without tracking, author, topics."""
    try:
        root = ET.fromstring(xml_text)
    except ET.ParseError as exc:
        raise ReachError(UPSTREAM_BROKEN, f"the InfoQ feed is not valid XML: {exc}") from None
    items = []
    for node in root.iter("item"):
        title = (node.findtext("title") or "").strip()
        link = _clean_link((node.findtext("link") or "").strip())
        if not title or not link:
            continue
        author = (node.findtext(_DC + "creator") or "").strip() or None
        text = _plain(node.findtext("description") or "")
        if author:
            # The description repeats the byline at its end.
            text = re.sub(rf"\s*By\s+{re.escape(author)}$", "", text, flags=re.I).strip()
        items.append(
            make_item(
                title=title,
                url=link,
                author=author,
                published_at=_rss_to_iso(node.findtext("pubDate") or ""),
                text=text or None,
                raw={
                    "source": "infoq-rss",
                    "topics": [(tag.text or "").strip() for tag in node.findall("category")
                               if (tag.text or "").strip()],
                    "id": (node.findtext(_DC + "identifier") or "").strip() or None,
                },
            )
        )
    return items


def _headline_node(html_text: str) -> dict:
    """The JSON-LD block that carries a headline, or an empty dict."""
    for match in _LDJSON_RE.finditer(html_text):
        try:
            data = json.loads(match.group(1))
        except ValueError:
            continue
        nodes = data.get("@graph", [data]) if isinstance(data, dict) else data
        for node in nodes if isinstance(nodes, list) else []:
            if isinstance(node, dict) and node.get("headline"):
                return node
    return {}


def _names(value) -> Optional[str]:
    """Authors from JSON-LD: a name, a Person object or a list of either."""
    entries = value if isinstance(value, list) else [value]
    names = []
    for entry in entries:
        name = entry.get("name") if isinstance(entry, dict) else entry
        if isinstance(name, str) and name.strip():
            names.append(name.strip())
    return ", ".join(names) or None


def _iso(value) -> Optional[str]:
    """JSON-LD date → ISO 8601 UTC; Python 3.10 cannot parse a ``+0000`` offset."""
    return _rss_to_iso(_OFFSET_RE.sub(r"\1:\2", str(value or "").strip()))


def _article_text(html_text: str) -> str:
    """Paragraphs of ``div.article__data`` with their entities decoded; the whole page's when
    the block is missing."""
    match = _ARTICLE_RE.search(html_text)
    if not match:
        return html_lib.unescape(_extract_article_text(html_text))
    depth, end = 0, len(html_text)
    for tag in _DIV_RE.finditer(html_text, match.start()):
        depth += 1 if tag.group() == "<div" else -1
        if depth == 0:
            end = tag.end()
            break
    return html_lib.unescape(_extract_article_text(html_text[match.start():end]))


def _article_url(target: str) -> str:
    try:
        url = normalize_public_http_url(target)
    except ValueError:
        raise ReachError(BAD_INPUT, "target must be a public http(s) URL") from None
    if not host_matches(url, "infoq.com"):
        raise ReachError(BAD_INPUT, "Expected an infoq.com article URL")
    url = _clean_link(url)
    path = urlsplit(url).path
    if path.startswith(_DISALLOWED):
        raise ReachError(BAD_INPUT, f"infoq.com robots.txt disallows pages under {path}")
    return url


def _wait_turn() -> None:
    """Crawl-delay: 3 between two article reads in this process."""
    global _last_article_read
    left = _CRAWL_DELAY - (time.monotonic() - _last_article_read)
    if 0 < left <= _CRAWL_DELAY:
        time.sleep(left)
    _last_article_read = time.monotonic()


class InfoqChannel(Channel):
    name = "infoq"
    description = (
        "InfoQ — software news for practitioners: latest articles, by topic tag, "
        "and full article reads"
    )

    level = "default"
    actions = (
        Action(
            "latest",
            "Latest InfoQ articles, optionally filtered by topic tag",
            (
                Param("topic", "category tag to keep, matched as a substring, e.g. Java, "
                               "Architecture, AI", required=False),
                Param("limit", "max articles (default 10)", required=False, type=int, default=10),
            ),
            (("infoq-rss", "_latest"),),
            live_test={"limit": 3},
        ),
        Action(
            "read",
            "Read one InfoQ article",
            (Param("target", "article URL"),),
            (("direct", "_read_article"),),
            live_test={"target": "https://www.infoq.com/news/2026/12/groundcover-investigations/"},
            public_web=("infoq.com",),
        ),
    )

    def can_handle(self, url: str) -> bool:
        return host_matches(url, "infoq.com")

    # ------------------------------------------------------------------ #
    # Unified entry backends
    # ------------------------------------------------------------------ #

    def _latest(self, *, topic: Optional[str], limit: int, timeout: float) -> list:
        items = _parse_feed(_fetch(_FEED, timeout))
        wanted = str(topic or "").strip().casefold()
        if wanted:
            items = [item for item in items
                     if any(wanted in tag.casefold() for tag in item["raw"]["topics"])]
        if not items:
            if wanted:
                raise ReachError(
                    NOT_FOUND, f"No InfoQ articles tagged like: {topic}",
                    hint="Topics are free-form tags; try a shorter word, e.g. Java, "
                         "Architecture or AI.",
                )
            raise ReachError(UPSTREAM_BROKEN, "the InfoQ feed came back empty")
        return items[:limit]

    def _read_article(self, *, target: str, timeout: float) -> list:
        url = _article_url(target)
        _wait_turn()
        html_text = _fetch(url, timeout)
        article = _headline_node(html_text)
        title = str(article.get("headline") or "").strip()
        if not title:
            title_match = _OG_TITLE_RE.search(html_text) or _PAGE_TITLE_RE.search(html_text)
            title = (title_match.group(1) if title_match else "").strip()
            title = re.sub(r"\s*[-|]\s*InfoQ\s*$", "", title).strip()
        text = _article_text(html_text)
        if len(text) < 200:
            # Transient: the dispatcher retries via the public-web (Jina) route.
            raise ReachError(UPSTREAM_BROKEN, f"Could not extract article body from {url}")
        return [
            make_item(
                title=title or None,
                url=url,
                author=_names(article.get("author")),
                published_at=_iso(article.get("datePublished")),
                text=text,
                raw={"source": "direct-html"},
            )
        ]
