# -*- coding: utf-8 -*-
"""Hacker News through the public Algolia HN Search API (no key).

``/api/v1/search`` ranks by relevance and points, ``/api/v1/search_by_date`` by
date; ``tags`` narrows to stories, comments, Show HN, Ask HN or the current
front page. ``/api/v1/items/<id>`` returns one item with its whole comment tree.
Comment and story texts are HTML and are turned into plain text here.
robots.txt: hn.algolia.com has none (404); news.ycombinator.com only disallows
action paths (vote, reply, login...), checked 2026-12-18.
"""

import html
import json
import re
from typing import Iterator, List, Optional, Tuple
from urllib.parse import parse_qs, urlencode, urlsplit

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

_API = "https://hn.algolia.com/api/v1"
_HN_ITEM = "https://news.ycombinator.com/item?id={}"
_UA = "Mozilla/5.0 (compatible; agent-reach)"
_MAX_BYTES = 16 * 1024 * 1024
_MAX_HITS = 100
_MAX_COMMENTS = 200
_TYPES = {"story": "story", "comment": "comment", "show": "show_hn", "ask": "ask_hn"}
_SORTS = ("relevance", "date")
_ID_RE = re.compile(r"^\d{1,12}$")
_BREAK_RE = re.compile(r"<\s*(?:p|br)\s*/?\s*>", re.I)
_LINK_RE = re.compile(r"<a\s[^>]*href=\"([^\"]*)\"[^>]*>(.*?)</a>", re.I | re.S)
_TAG_RE = re.compile(r"<[^>]+>")


def _fetch(url: str, timeout: float) -> dict:
    budget = max(1.0, min(float(timeout), 30.0))
    try:
        resp = requests.get(url, headers={"User-Agent": _UA, "Accept": "application/json"},
                            timeout=budget)
    except requests.Timeout as exc:
        raise ReachError(TIMEOUT, "the Hacker News API did not answer in time") from exc
    except requests.RequestException as exc:
        raise ReachError(UPSTREAM_BROKEN, f"network error: {exc}") from exc
    if resp.status_code == 404:
        raise ReachError(NOT_FOUND, "Hacker News item not found")
    if resp.status_code == 429:
        raise ReachError(RATE_LIMITED, "HTTP 429 from the Hacker News API")
    if resp.status_code >= 400:
        raise ReachError(UPSTREAM_BROKEN, f"HTTP {resp.status_code} from the Hacker News API")
    if len(resp.content) > _MAX_BYTES:
        raise ReachError(UPSTREAM_BROKEN, f"response exceeds {_MAX_BYTES} bytes")
    try:
        data = json.loads(resp.content.decode("utf-8", errors="replace"))
    except json.JSONDecodeError:
        raise ReachError(UPSTREAM_BROKEN, "the Hacker News API answered with invalid JSON") from None
    if not isinstance(data, dict):
        raise ReachError(UPSTREAM_BROKEN, "the Hacker News API answered with an unexpected payload")
    return data


def _html_to_text(value: object) -> str:
    """HN's comment HTML as plain text: paragraphs kept, links as their full URL."""
    if not value:
        return ""
    text = _BREAK_RE.sub("\n\n", str(value))
    text = _LINK_RE.sub(lambda m: html.unescape(m.group(1)), text)
    text = html.unescape(_TAG_RE.sub("", text))
    lines = [" ".join(line.split()) for line in text.split("\n")]
    return re.sub(r"\n{3,}", "\n\n", "\n".join(lines)).strip()


def _item_id(target: str) -> str:
    text = str(target or "").strip()
    if _ID_RE.match(text):
        return text
    try:
        url = normalize_public_http_url(text)
    except ValueError:
        raise ReachError(BAD_INPUT, "target must be a Hacker News item URL or id") from None
    if not host_matches(url, "news.ycombinator.com"):
        raise ReachError(BAD_INPUT, "Expected a news.ycombinator.com/item?id=... URL")
    ids = parse_qs(urlsplit(url).query).get("id") or []
    if not ids or not _ID_RE.match(ids[0]):
        raise ReachError(BAD_INPUT, "Expected a news.ycombinator.com/item?id=... URL")
    return ids[0]


def _hit_item(hit: dict) -> Optional[dict]:
    object_id = str(hit.get("objectID") or "").strip()
    if not object_id:
        return None
    tags = hit.get("_tags") or []
    is_comment = "comment" in tags
    discussion = _HN_ITEM.format(object_id)
    points, comments = hit.get("points"), hit.get("num_comments")
    title: Optional[str]
    if is_comment:
        story = str(hit.get("story_title") or "").strip()
        title = f"Comment on: {story}" if story else "Comment"
        url = discussion
        text = _html_to_text(hit.get("comment_text"))
    else:
        title = str(hit.get("title") or "").strip() or None
        url = hit.get("url") or discussion
        stats = []
        if isinstance(points, int):
            stats.append(f"{points} points")
        if isinstance(comments, int):
            stats.append(f"{comments} comments")
        body = _html_to_text(hit.get("story_text"))
        text = "\n\n".join(part for part in (", ".join(stats), body) if part)
    return make_item(
        title=title,
        url=url,
        author=hit.get("author"),
        published_at=hit.get("created_at"),
        text=text or None,
        raw={
            "source": "hn-algolia",
            "id": object_id,
            "type": "comment" if is_comment else "story",
            "points": points,
            "num_comments": comments,
            "hn_url": discussion,
            "story_id": hit.get("story_id"),
            "story_url": hit.get("story_url") if is_comment else None,
            "tags": [tag for tag in tags if not str(tag).startswith(("author_", "story_"))],
        },
    )


def _walk(children: list, depth: int = 1) -> Iterator[Tuple[dict, int]]:
    """Comments depth-first, in the order HN's API returns them."""
    for child in children or []:
        if not isinstance(child, dict):
            continue
        yield child, depth
        yield from _walk(child.get("children") or [], depth + 1)


def _count(node: dict) -> int:
    return sum(1 + _count(child) for child in node.get("children") or [] if isinstance(child, dict))


class HackernewsChannel(Channel):
    name = "hackernews"
    description = (
        "Hacker News (Algolia API): search stories and comments, the current front page, and "
        "a story with its full comment tree"
    )

    level = "default"
    actions = (
        Action(
            "search",
            "Search stories (default), comments, Show HN or Ask HN posts",
            (
                Param("query", "keywords, e.g. postgres, rust async"),
                Param("type", "story | comment | show | ask (default story)", required=False,
                      default="story"),
                Param("sort", "relevance | date (default relevance)", required=False,
                      default="relevance"),
                Param("limit", "max results (default 10)", required=False, type=int, default=10),
            ),
            (("hn-algolia", "_search"),),
            live_test={"query": "postgres", "limit": 3},
        ),
        Action(
            "top",
            "Stories on the Hacker News front page right now",
            (Param("limit", "max stories (default 10)", required=False, type=int, default=10),),
            (("hn-algolia", "_top"),),
            live_test={"limit": 3},
        ),
        Action(
            "read",
            "One story or comment with its comment tree (first item, then comments depth-first)",
            (Param("target", "news.ycombinator.com/item?id=... URL or item id"),),
            (("hn-algolia", "_read"),),
        ),
    )

    def can_handle(self, url: str) -> bool:
        if not host_matches(url, "news.ycombinator.com"):
            return False
        try:
            parts = urlsplit(url)
        except ValueError:
            return False
        return parts.path.rstrip("/") == "/item" and bool(parse_qs(parts.query).get("id"))

    def _query(self, endpoint: str, params: dict, timeout: float) -> List[dict]:
        data = _fetch(f"{_API}/{endpoint}?{urlencode(params)}", timeout)
        hits = data.get("hits")
        if not isinstance(hits, list):
            raise ReachError(UPSTREAM_BROKEN, "the Hacker News API returned no hits list")
        return [item for item in (_hit_item(hit) for hit in hits if isinstance(hit, dict)) if item]

    def _search(self, *, query: str, type: str, sort: str, limit: int, timeout: float) -> list:
        text = str(query or "").strip()
        if not text:
            raise ReachError(BAD_INPUT, "query is required")
        kind = str(type or "story").strip().lower()
        if kind not in _TYPES:
            raise ReachError(BAD_INPUT, f"type must be one of: {', '.join(_TYPES)}")
        order = str(sort or "relevance").strip().lower()
        if order not in _SORTS:
            raise ReachError(BAD_INPUT, f"sort must be one of: {', '.join(_SORTS)}")
        endpoint = "search" if order == "relevance" else "search_by_date"
        items = self._query(endpoint, {"query": text, "tags": _TYPES[kind],
                                       "hitsPerPage": min(int(limit), _MAX_HITS)}, timeout)
        if not items:
            raise ReachError(NOT_FOUND, f"No Hacker News {kind} results for: {text}",
                             hint="Try fewer or English keywords.")
        return items[:limit]

    def _top(self, *, limit: int, timeout: float) -> list:
        items = self._query("search", {"tags": "front_page",
                                       "hitsPerPage": min(int(limit), _MAX_HITS)}, timeout)
        if not items:
            raise ReachError(UPSTREAM_BROKEN, "the Hacker News front page came back empty")
        return items[:limit]

    def _read(self, *, target: str, timeout: float) -> list:
        item_id = _item_id(target)
        node = _fetch(f"{_API}/items/{item_id}", timeout)
        if node.get("id") is None:
            raise ReachError(NOT_FOUND, f"Hacker News item {item_id} not found")
        total = _count(node)
        is_comment = node.get("type") == "comment"
        title = str(node.get("title") or "").strip() or ("Comment" if is_comment else None)
        items = [make_item(
            title=title,
            url=node.get("url") or _HN_ITEM.format(item_id),
            author=node.get("author"),
            published_at=node.get("created_at"),
            text=_html_to_text(node.get("text")) or None,
            raw={"source": "hn-algolia", "id": str(node.get("id")), "type": node.get("type"),
                 "points": node.get("points"), "hn_url": _HN_ITEM.format(item_id),
                 "parent_id": node.get("parent_id"), "story_id": node.get("story_id"),
                 "comments_total": total,
                 "comments_shown": min(total, _MAX_COMMENTS)},
        )]
        for child, depth in _walk(node.get("children") or []):
            if len(items) > _MAX_COMMENTS:
                break
            text = _html_to_text(child.get("text"))
            if not text:  # deleted or flagged comments have no text
                continue
            items.append(make_item(
                title=f"Comment by {child.get('author') or 'unknown'}",
                url=_HN_ITEM.format(child.get("id")),
                author=child.get("author"),
                published_at=child.get("created_at"),
                text=text,
                raw={"source": "hn-algolia", "id": str(child.get("id")), "type": "comment",
                     "depth": depth, "parent_id": child.get("parent_id")},
            ))
        return items
