# -*- coding: utf-8 -*-
"""Fact-checking — Raskrikavanje (raskrikavanje.rs) and Istinomer (istinomer.org).

Both outlets publish RSS feeds (checked 2026-12) and serve plain HTML articles,
so `latest` and `read` need no login or keys; `search` goes through Exa scoped
to the two domains because neither site has a usable public search endpoint.
Use this channel to verify a claim before an agent repeats it.

Article text extraction and fetch helpers are shared with the news channel.
"""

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
    _DATE_PUBLISHED_RE,
    _META_DATE_RE,
    _OG_TITLE_RE,
    _PAGE_TITLE_RE,
    _extract_article_text,
    _fetch,
    _parse_rss,
    _rss_to_iso,
)

#: raskrikavanje.rs/rss 301s to /feed/ (requests follows it either way).
_RASKRIKAVANJE_FEED = "https://raskrikavanje.rs/feed/"
_ISTINOMER_FEED = "https://istinomer.org/feed/"
#: istinomer.org serves article HTML directly; istinomer.rs (where the feed
#: links point) sits behind Cloudflare and is only reachable through Jina,
#: so both hosts are in scope.
_FACTCHECK_HOSTS = ("raskrikavanje.rs", "istinomer.org", "istinomer.rs")
_PUBLIC_SCOPES = ("raskrikavanje.rs", "istinomer.org", "istinomer.rs")


class FactcheckChannel(Channel):
    name = "factcheck"
    description = (
        "Fact-checking — Raskrikavanje and Istinomer: verification of claims, "
        "headlines and articles"
    )

    level = "default"
    actions = (
        Action(
            "search",
            "Search fact-checks across Raskrikavanje and Istinomer",
            (
                Param("query", "claim or keywords to verify"),
                Param("limit", "max results", required=False, type=int, default=5),
            ),
            (("exa-scoped", "_search"),),
            live_test={"query": "izborne prevare", "limit": 2},
        ),
        Action(
            "latest",
            "Latest fact-checks from both outlets",
            (Param("limit", "max fact-checks", required=False, type=int, default=10),),
            (("factcheck-feeds", "_latest"),),
            live_test={"limit": 3},
        ),
        Action(
            "read",
            "Read one fact-check article",
            (Param("target", "article URL"),),
            (("direct", "_read_article"),),
            live_test={"target": "https://istinomer.org/retrovizor2/u-slavu-nezavisnosti-retrovizor/"},
            public_web=_PUBLIC_SCOPES,
        ),
    )

    def can_handle(self, url: str) -> bool:
        return host_matches(url, *_FACTCHECK_HOSTS)

    # ------------------------------------------------------------------ #
    # Unified entry backends
    # ------------------------------------------------------------------ #

    def _search(self, *, query: str, limit: int, timeout: float) -> list:
        from .web import _exa_call, _parse_exa_text

        # Exa's hosted MCP has no domain filter; steering via `objective`
        # plus a host filter below is what works.
        objective = (
            "Only pages from fact-checking sites should rank first: raskrikavanje.rs "
            "(Raskrikavanje) and istinomer.org (Istinomer). Exclude social media, "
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
            if host_matches(str(item.get("url") or ""), *_FACTCHECK_HOSTS)
        ]
        if not items:
            raise ReachError(NOT_FOUND, f"No fact-check results for: {query}")
        return items[:limit]

    def _latest(self, *, limit: int, timeout: float) -> list:
        items, errors = [], []
        for url, source in (
            (_RASKRIKAVANJE_FEED, "raskrikavanje-rss"),
            (_ISTINOMER_FEED, "istinomer-rss"),
        ):
            try:
                items.extend(_parse_rss(_fetch(url, timeout), source))
            except ReachError as exc:
                errors.append(exc)
        if not items:
            raise errors[0]
        return items[:limit]

    def _read_article(self, *, target: str, timeout: float) -> list:
        try:
            url = normalize_public_http_url(target)
        except ValueError:
            raise ReachError(BAD_INPUT, "target must be a public http(s) URL") from None
        if not host_matches(url, *_FACTCHECK_HOSTS):
            raise ReachError(BAD_INPUT, "Expected a raskrikavanje.rs or istinomer.org article URL")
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