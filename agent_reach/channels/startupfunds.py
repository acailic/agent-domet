# -*- coding: utf-8 -*-
"""Startup funding in Serbia — which funds and programs finance startups.

Two sources:

- **Fond za inovacionu delatnost (FID, inovacionifond.rs)** — the official
  Serbian innovation fund. Its program index (``/lat/program``) lists every
  public funding program (Mini Grants, Matching Grants, Serbia Ventures,
  AI vaučeri, …) and each program page is server-rendered HTML with the
  funding amount ("Iznos finansiranja") and eligibility ("Uslovi
  podobnosti").
- **Scoped web search** — Exa search steered to Serbian startup-funding
  sources (FID, startap.gov.rs, badideas.fund, ventu.rs, fakturko.io,
  Forbes, Startech) for questions the program pages don't answer.

No API keys, no login.
"""

import html as html_lib
import re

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
_FID = "https://www.inovacionifond.rs"
_FID_INDEX = f"{_FID}/lat/program"
_FID_HOSTS = ("inovacionifond.rs",)

#: Hosts the scoped search accepts; the FID and the government guide are
#: authoritative, the rest cover funds, reports and ecosystem news.
_SEARCH_HOSTS = (
    "inovacionifond.rs",
    "startap.gov.rs",
    "badideas.fund",
    "ventu.rs",
    "fakturko.io",
    "forbes.n1info.rs",
    "startech.org.rs",
)

_TAG_RE = re.compile(r"<[^>]+>")
_BLOCK_END_RE = re.compile(r"</(p|div|h[1-6]|li|tr|ul|ol)>", re.I)
_BR_RE = re.compile(r"<br\s*/?>", re.I)
_INVISIBLE_RE = re.compile(r"[\u200b\u200c\u200d\u2060\ufeff]")
#: The site leaks a PHP notice into the program pages; drop it entirely.
#: Applied after tag stripping, where the notice is one contiguous run.
_PHP_NOTICE_RE = re.compile(r'Notice\s*:\s*Undefined.*?on line\s*\d+\s*"?>?', re.S)
_MAIN_RE = re.compile(r"<main[^>]*>(.*?)</main>", re.S)
_H1_RE = re.compile(r"<h1[^>]*>(.*?)</h1>", re.S)
_INDEX_ITEM_RE = re.compile(
    r'<li class="fid-menu-item">\s*<a href="(/lat/program/[^"]+)"[^>]*>([^<]+)</a>', re.S
)

#: Nav/tab labels that are not content on program pages.
_NAV_LABELS = {
    "saznajte više",
    "o programu",
    "javni poziv",
    "dokumentacija",
    "finansirani projekti",
    "najčešća pitanja i odgovori",
    "toggle navigation",
}


def _fetch(url: str, timeout: float) -> str:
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
        raise ReachError(RATE_LIMITED, "HTTP 429 from inovacionifond.rs")
    if resp.status_code >= 400:
        raise ReachError(UPSTREAM_BROKEN, f"HTTP {resp.status_code}: {url}")
    if len(resp.content) > 5 * 1024 * 1024:
        raise ReachError(UPSTREAM_BROKEN, f"response from {url} exceeds 5 MB")
    if not resp.encoding or resp.encoding.lower() == "iso-8859-1":
        resp.encoding = "utf-8"
    return resp.text


def _clean(value: str) -> str:
    text = _TAG_RE.sub(" ", value)
    text = html_lib.unescape(text)
    text = _INVISIBLE_RE.sub("", text)
    return re.sub(r"\s+", " ", text).strip()


def _parse_program_index(page_html: str) -> list:
    items, seen = [], set()
    for href, name in _INDEX_ITEM_RE.findall(page_html):
        if href in seen:
            continue
        seen.add(href)
        clean = _clean(name)
        if not clean or clean.lower() == "arhiva":
            continue
        items.append(
            make_item(
                title=clean,
                url=f"{_FID}{href}",
                text=None,
                raw={"source": "fid-inovacionifond", "program_path": href},
            )
        )
    return items


def _parse_program_page(page_html: str) -> dict:
    title_m = _H1_RE.search(page_html)
    title = _clean(title_m.group(1)) if title_m else None
    main_m = _MAIN_RE.search(page_html)
    segment = main_m.group(1) if main_m else page_html
    segment = _BLOCK_END_RE.sub("\n", segment)
    segment = _BR_RE.sub("\n", segment)
    text = _TAG_RE.sub("", segment)
    text = html_lib.unescape(text)
    text = _INVISIBLE_RE.sub("", text)
    text = _PHP_NOTICE_RE.sub("", text)
    lines: list[str] = []
    seen: set[str] = set()
    for raw_line in text.split("\n"):
        line = re.sub(r"[ \t]+", " ", raw_line).strip()
        if not line or line.lower() in _NAV_LABELS or line in seen:
            continue
        if re.match(r"^o programu\s*/", line, re.I):
            continue
        seen.add(line)
        lines.append(line)
    return {"title": title, "text": "\n".join(lines)}


class StartupfundsChannel(Channel):
    name = "startupfunds"
    description = "Funding za startape u Srbiji — FID programi (zvanični fond), iznosi i uslovi, pretraga izvora finansiranja"

    level = "default"
    actions = (
        Action(
            "programs",
            "List official Serbian startup funding programs (Fond za inovacionu delatnost)",
            (),
            (("fid-index", "_programs"),),
            live_test={},
            timeout=45,
        ),
        Action(
            "search",
            "Search which funds and programs finance startups in Serbia (scoped web search)",
            (
                Param("query", "funding keywords, e.g. seed fond za startape, grantovi"),
                Param("limit", "max results", required=False, type=int, default=5),
            ),
            (("exa-scoped", "_search"),),
            live_test={"query": "startup funding Serbia", "limit": 3},
            timeout=45,
        ),
        Action(
            "read",
            "Read one FID funding program: amount, eligibility, description",
            (Param("target", "program URL from programs (inovacionifond.rs/lat/program/<slug>)"),),
            (("direct", "_read_program"),),
            live_test={"target": f"{_FID}/lat/program/serbia-ventures"},
            timeout=45,
        ),
    )

    def can_handle(self, url: str) -> bool:
        return host_matches(url, *_FID_HOSTS)

    # ------------------------------------------------------------------ #
    # Unified entry backends
    # ------------------------------------------------------------------ #

    def _programs(self, *, timeout: float) -> list:
        items = _parse_program_index(_fetch(_FID_INDEX, timeout))
        if not items:
            raise ReachError(UPSTREAM_BROKEN, "FID program index has no parsable entries")
        return items

    def _search(self, *, query: str, limit: int, timeout: float) -> list:
        from .web import _exa_call, _parse_exa_text

        objective = (
            "Only pages about startup or venture funding in Serbia should rank "
            "first: the Serbian Innovation Fund (inovacionifond.rs), the "
            "government startup guide (startap.gov.rs), Serbian VC funds and "
            "startup-funding reports (badideas.fund, ventu.rs, fakturko.io, "
            "forbes.n1info.rs, startech.org.rs). Exclude unrelated countries "
            "and generic listicles."
        )
        text = _exa_call(
            "web_search_exa",
            {"query": query, "objective": objective, "numResults": max(limit * 2, 10)},
            timeout,
        )
        items = [
            item
            for item in _parse_exa_text(text)
            if host_matches(str(item.get("url") or ""), *_SEARCH_HOSTS)
        ]
        if not items:
            raise ReachError(NOT_FOUND, f"No Serbian startup-funding results for: {query}")
        return items[:limit]

    def _read_program(self, *, target: str, timeout: float) -> list:
        try:
            url = normalize_public_http_url(target)
        except ValueError:
            raise ReachError(BAD_INPUT, "target must be a public http(s) URL") from None
        if not host_matches(url, *_FID_HOSTS):
            raise ReachError(BAD_INPUT, "Expected an inovacionifond.rs program URL")
        path = url.split("?", 1)[0]
        if "/lat/program/" not in path:
            raise ReachError(
                BAD_INPUT,
                "Expected an FID program URL (inovacionifond.rs/lat/program/<slug>); "
                "run programs first to get one.",
            )
        parsed = _parse_program_page(_fetch(url, timeout))
        if not parsed["title"] or not parsed["text"]:
            raise ReachError(UPSTREAM_BROKEN, f"Program page has no parsable content: {url}")
        return [
            make_item(
                title=parsed["title"],
                url=url,
                text=parsed["text"],
                raw={"source": "fid-inovacionifond", "program_url": url},
            )
        ]