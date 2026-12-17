# -*- coding: utf-8 -*-
"""Startit Poslovi (startit.rs/poslovi/) — Serbian IT job board.

Server-rendered WordPress listing: each job card is a
``div.listing-oglas-standard`` with an ``<h1><a href=…>`` title, company,
a "deadline · location" line and tech tags. Keyword search uses the
WordPress ``?s=`` parameter, which answers HTTP 500 yet still renders
valid cards, so parsing tolerates 5xx when cards are present. Detail
pages carry the description in ``#so-co-ad-wrap`` plus a deadline and
location line and an external apply link. No API key, no login.
"""

import html as html_lib
import re
from datetime import datetime
from typing import Optional
from urllib.parse import quote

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
_BASE = "https://startit.rs/poslovi/"

#: One card: title link, then company / "deadline · location" / tags up to
#: the next card (or end of listing).
_CARD_RE = re.compile(
    r'<h1>\s*<a href="(https://startit\.rs/poslovi/[^"]+)"[^>]*>(.*?)</a>\s*</h1>(.*?)(?=<div class="listing-oglas-standard|\Z)',
    re.S,
)
_COMPANY_RE = re.compile(
    r'<div class="listing-ime-firme">\s*<a href="[^"]*"[^>]*>([^<]+)</a>', re.S
)
_META_RE = re.compile(
    r'<div class="listing-ime-firme"[^>]*>\s*([^<]+?)\s*</div>', re.S
)
_TAG_RE = re.compile(r'<small>\s*<a href="[^"]*"[^>]*>\s*([^<]+?)\s*</a>\s*</small>', re.S)
_TEXT_TAG_RE = re.compile(r"<[^>]+>")
_INVISIBLE_RE = re.compile(r"[\u200b\u200c\u200d\u2060\ufeff]")

_DETAIL_WRAP_RE = re.compile(
    r'<div id="so-co-ad-wrap">(.*?)<!-- END so content wrap', re.S
)
_PARA_RE = re.compile(r"<p[^>]*>(.*?)</p>", re.S)
_H1_RE = re.compile(r"<h1[^>]*>(.*?)</h1>", re.S)
_DEADLINE_RE = re.compile(r"Prijavi se do\s*([\d./]+)", re.I)
_LOCATION_RE = re.compile(r"Lokacija\s*[—–-]\s*([^<]+?)\s*(?:</strong|\Z)", re.S)
_APPLY_RE = re.compile(
    r'href="([^"]+)"[^>]*>\s*<div id="so-co-dugme">\s*Pošalji prijavu', re.S
)
_COMPANY_LINK_RE = re.compile(
    r'<div id="so-co-desc-text"[^>]*>\s*<a href="([^"]+)"[^>]*>([^<]+)</a>', re.S
)

#: Accepted values of the site's own filter links (?rad=, ?senioritet=).
_RAD_VALUES = ("remote", "hibrid", "onsite")
_SENIORITY_VALUES = ("junior", "medior", "senior", "staff", "menadzment")


def _fetch(url: str, timeout: float):
    """GET *url*; returns ``(status_code, text)``. Network errors raise."""
    budget = max(1.0, min(float(timeout), 30.0))
    try:
        resp = requests.get(url, headers={"User-Agent": _UA}, timeout=budget)
    except requests.Timeout as exc:
        raise ReachError(TIMEOUT, f"{url} did not answer in time") from exc
    except requests.RequestException as exc:
        raise ReachError(UPSTREAM_BROKEN, f"network error: {exc}") from exc
    if not resp.encoding or resp.encoding.lower() == "iso-8859-1":
        resp.encoding = "utf-8"
    if len(resp.content) > 5 * 1024 * 1024:
        raise ReachError(UPSTREAM_BROKEN, f"response from {url} is too large")
    return resp.status_code, resp.text


def _raise_for_status(status: int, url: str) -> None:
    if status == 404:
        raise ReachError(NOT_FOUND, f"HTTP 404: {url}")
    if status == 429:
        raise ReachError(RATE_LIMITED, "HTTP 429 from startit.rs")
    if status >= 400:
        raise ReachError(UPSTREAM_BROKEN, f"HTTP {status}: {url}")


def _clean(value: str) -> str:
    text = _TEXT_TAG_RE.sub(" ", value)
    text = html_lib.unescape(text)
    text = _INVISIBLE_RE.sub("", text)
    return re.sub(r"\s+", " ", text).strip()


def _parse_cards(page_html: str) -> list:
    items = []
    for match in _CARD_RE.finditer(page_html):
        url, raw_title, tail = match.groups()
        title = _clean(raw_title)
        if not title:
            continue
        company_m = _COMPANY_RE.search(tail)
        company = _clean(company_m.group(1)) if company_m else None
        metas = [_clean(m) for m in _META_RE.findall(tail)]
        metas = [m for m in metas if m and m != company]
        meta = metas[0] if metas else None
        tags = [t for t in (_clean(x) for x in _TAG_RE.findall(tail)) if t]
        deadline, location = None, None
        if meta:
            parts = [p.strip() for p in meta.split("·")]
            if len(parts) >= 2:
                deadline, location = parts[0], " · ".join(parts[1:])
        parts = [p for p in (company, meta) if p]
        text = " | ".join(parts) or None
        if tags:
            text = f"{text}\n\nTags: {', '.join(tags)}" if text else f"Tags: {', '.join(tags)}"
        items.append(
            make_item(
                title=title,
                url=url,
                text=text,
                raw={
                    "source": "startit-poslovi",
                    "company": company,
                    "deadline": deadline,
                    "location": location,
                    "tags": tags,
                },
            )
        )
    return items


def _dm_y_to_iso(value):
    """'19/12/26' or '19/12/2026' → ISO date, or None."""
    match = re.match(r"^(\d{1,2})/(\d{1,2})/(\d{2,4})$", str(value or "").strip())
    if not match:
        return None
    day, month, year = match.groups()
    if len(year) == 2:
        year = "20" + year
    try:
        return datetime(int(year), int(month), int(day)).strftime("%Y-%m-%d")
    except ValueError:
        return None


def _parse_detail(page_html: str) -> dict:
    title_m = _H1_RE.search(page_html)
    title = _clean(title_m.group(1)) if title_m else None
    wrap_m = _DETAIL_WRAP_RE.search(page_html)
    wrap = wrap_m.group(1) if wrap_m else page_html
    deadline, location = None, None
    paragraphs: list[str] = []
    for raw_para in _PARA_RE.findall(wrap):
        text = _clean(raw_para)
        if not text:
            continue
        dm = _DEADLINE_RE.search(text)
        if dm:
            deadline = dm.group(1)
            continue
        lm = re.search(r"Lokacija\s*[—–-]\s*(.+)", text)
        if lm:
            location = lm.group(1).strip()
            continue
        paragraphs.append(text)
    apply_m = _APPLY_RE.search(page_html)
    company_m = _COMPANY_LINK_RE.search(page_html)
    company = None
    if company_m:
        label = _clean(company_m.group(2)).lstrip("→").strip()
        company = label or company_m.group(1)
    return {
        "title": title,
        "deadline": deadline,
        "location": location,
        "description": "\n\n".join(paragraphs),
        "apply_url": apply_m.group(1) if apply_m else None,
        "company": company,
    }


class StartitChannel(Channel):
    name = "startit"
    description = "Startit Poslovi — IT poslovi u Srbiji: pretraga, filteri (remote/hibrid/onsite, senioritet), čitanje oglasa"

    level = "default"
    actions = (
        Action(
            "latest",
            "Latest IT job listings, optionally filtered by work mode and seniority",
            (
                Param("limit", "max listings", required=False, type=int, default=10),
                Param(
                    "rad",
                    "work mode: remote | hibrid | onsite",
                    required=False,
                ),
                Param(
                    "senioritet",
                    "seniority: junior | medior | senior | staff | menadzment",
                    required=False,
                ),
            ),
            (("ssr-html", "_latest"),),
            live_test={"limit": 3},
            timeout=45,
        ),
        Action(
            "search",
            "Search job listings by keyword (title and tags)",
            (
                Param("query", "job keywords, e.g. python, devops, embedded"),
                Param("limit", "max listings", required=False, type=int, default=10),
            ),
            (("ssr-html", "_search"),),
            live_test={"query": "python", "limit": 3},
            timeout=45,
        ),
        Action(
            "read",
            "Read one job listing: full description, deadline, location, apply link",
            (Param("target", "job URL as returned by search/latest (startit.rs/poslovi/<slug>/)"),),
            (("ssr-html", "_read_job"),),
            live_test={"target": "https://startit.rs/poslovi/sr-embedded-software-engineer-power-electronics/"},
            timeout=45,
        ),
    )

    def can_handle(self, url: str) -> bool:
        return host_matches(url, "startit.rs")

    # ------------------------------------------------------------------ #
    # Unified entry backends
    # ------------------------------------------------------------------ #

    def _listing_url(self, params: dict) -> str:
        query = "&".join(f"{k}={quote(str(v))}" for k, v in params.items() if v)
        return f"{_BASE}?{query}" if query else _BASE

    def _latest(self, *, limit: int, rad: Optional[str] = None,
                senioritet: Optional[str] = None, timeout: float) -> list:
        if rad and rad not in _RAD_VALUES:
            raise ReachError(BAD_INPUT, f"rad must be one of: {', '.join(_RAD_VALUES)}")
        if senioritet and senioritet not in _SENIORITY_VALUES:
            raise ReachError(
                BAD_INPUT, f"senioritet must be one of: {', '.join(_SENIORITY_VALUES)}"
            )
        url = self._listing_url({"rad": rad, "senioritet": senioritet})
        status, page = _fetch(url, timeout)
        _raise_for_status(status, url)
        items = _parse_cards(page)
        if not items:
            detail = "no remote listings right now" if rad == "remote" else "no listings"
            raise ReachError(NOT_FOUND, f"Startit Poslovi: {detail}")
        return items[: max(1, limit)]

    def _search(self, *, query: str, limit: int, timeout: float) -> list:
        if not query or not query.strip():
            raise ReachError(BAD_INPUT, "query must not be empty")
        # The site answers ?s= with HTTP 500 yet renders valid cards.
        url = f"{_BASE}?s={quote(query.strip())}"
        status, page = _fetch(url, timeout)
        items = _parse_cards(page)
        if not items:
            _raise_for_status(status, url)
            raise ReachError(NOT_FOUND, f"No Startit Poslovi results for: {query}")
        return items[: max(1, limit)]

    def _read_job(self, *, target: str, timeout: float) -> list:
        try:
            url = normalize_public_http_url(target)
        except ValueError:
            raise ReachError(BAD_INPUT, "target must be a public http(s) URL") from None
        if not host_matches(url, "startit.rs"):
            raise ReachError(BAD_INPUT, "Expected a startit.rs job URL")
        path = url.split("?", 1)[0]
        if not path.rstrip("/").startswith(_BASE.rstrip("/")):
            raise ReachError(
                BAD_INPUT,
                "Expected a Startit Poslovi URL (startit.rs/poslovi/<slug>/)",
            )
        status, page = _fetch(url, timeout)
        if "so-content-wrap" not in page:
            _raise_for_status(status, url)
            raise ReachError(
                BAD_INPUT,
                "That is a category or tag page, not a job listing; "
                "run search or latest first to get a job URL.",
            )
        job = _parse_detail(page)
        if not job["title"]:
            raise ReachError(UPSTREAM_BROKEN, f"Job page has no parsable title: {url}")
        expires = _dm_y_to_iso(job["deadline"])
        parts = [p for p in (job["company"], job["location"]) if p]
        header = " | ".join(parts)
        if job["deadline"]:
            header = f"{header} | do {job['deadline']}" if header else f"do {job['deadline']}"
        body = job["description"]
        text = "\n\n".join(p for p in (header, body) if p) or None
        if job["apply_url"]:
            text = f"{text}\n\nApply: {job['apply_url']}" if text else f"Apply: {job['apply_url']}"
        return [
            make_item(
                title=job["title"],
                url=url,
                published_at=expires,
                text=text,
                raw={
                    "source": "startit-poslovi",
                    "company": job["company"],
                    "deadline": job["deadline"],
                    "deadline_iso": expires,
                    "location": job["location"],
                    "apply_url": job["apply_url"],
                },
            )
        ]