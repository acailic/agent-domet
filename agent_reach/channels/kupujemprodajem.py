# -*- coding: utf-8 -*-
"""KupujemProdajem (kupujemprodajem.com) — Serbian general classifieds.

Search results are server-rendered: ``/pretraga?keywords=<q>`` embeds up to
30 ad records per page in the ``__NEXT_DATA__`` JSON (the ``query=`` spelling
is ignored and returns the site-wide total, so always use ``keywords=``).
Ad detail pages embed the full record including the HTML description.

Legal note: KP's robots.txt disallows AI crawlers site-wide. This channel
exists for personal, low-rate lookups of public pages (explicit user
decision, 2026-12). It fetches one public HTML page per action and never
touches the robots-disallowed /api/, /oglasi.php or phone-image paths.
"""

import html as html_lib
import json
import re
from datetime import datetime
from urllib.parse import urlencode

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

#: KP serves the full SSR page only to short UA strings; the complete
#: Chrome UA gets a results-free shell (verified 2026-12).
_UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"
_BASE = "https://www.kupujemprodajem.com"
_MAX_BYTES = 5 * 1024 * 1024
_TIMEOUT = 20

_NEXT_DATA_RE = re.compile(
    r'<script id="__NEXT_DATA__" type="application/json"[^>]*>(.*?)</script>', re.S
)
_TAG_RE = re.compile(r"<[^>]+>")


def _fetch_page(url: str, timeout: float) -> str:
    budget = max(1.0, min(float(timeout), 30.0))
    try:
        resp = requests.get(url, headers={"User-Agent": _UA}, timeout=budget)
    except requests.Timeout as exc:
        raise ReachError(TIMEOUT, f"{url} did not answer in time") from exc
    except requests.RequestException as exc:
        raise ReachError(UPSTREAM_BROKEN, f"network error: {exc}") from exc
    if resp.status_code == 404:
        raise ReachError(NOT_FOUND, f"HTTP 404: {url}")
    if resp.status_code == 410:
        raise ReachError(NOT_FOUND, "KP retired this URL scheme (HTTP 410)")
    if resp.status_code == 429:
        raise ReachError(RATE_LIMITED, "HTTP 429 from KupujemProdajem")
    if resp.status_code >= 400:
        raise ReachError(UPSTREAM_BROKEN, f"HTTP {resp.status_code}: {url}")
    if len(resp.content) > _MAX_BYTES:
        raise ReachError(UPSTREAM_BROKEN, f"response from {url} exceeds {_MAX_BYTES} bytes")
    return resp.text


def _next_data(page_html: str) -> dict:
    match = _NEXT_DATA_RE.search(page_html)
    if not match:
        raise ReachError(UPSTREAM_BROKEN, "page has no __NEXT_DATA__ JSON block")
    try:
        return json.loads(match.group(1))
    except json.JSONDecodeError as exc:
        raise ReachError(UPSTREAM_BROKEN, f"__NEXT_DATA__ is not valid JSON: {exc}") from None


def _find_ads(node, depth: int = 0):
    """Locate the redux slice holding the ad records.

    Search pages fill ``ads`` with adsIds + byId; detail pages fill ``ad``
    with a byId map only. The fallback accepts a byId map whose values look
    like ad records, so unrelated byId slices (users, banners) are skipped.
    """
    if depth > 12:
        return None
    if isinstance(node, dict):
        ids, by_id = node.get("adsIds"), node.get("byId")
        if isinstance(by_id, dict) and by_id:
            if isinstance(ids, list) and ids:
                return node
            first = next(iter(by_id.values()), None)
            if isinstance(first, dict) and ("adUrl" in first or "adKind" in first):
                return node
        for value in node.values():
            found = _find_ads(value, depth + 1)
            if found:
                return found
    elif isinstance(node, list):
        for value in node:
            found = _find_ads(value, depth + 1)
            if found:
                return found
    return None


def _posted_to_iso(value):
    """'2026-12-15 13:21:07' (site-local) → ISO stamp; raw kept in raw payload."""
    try:
        moment = datetime.strptime(value, "%Y-%m-%d %H:%M:%S")
    except (TypeError, ValueError):
        return None
    return moment.strftime("%Y-%m-%dT%H:%M:%SZ")


def _price_text(ad: dict) -> str | None:
    number = ad.get("priceNumber") or 0
    if number:
        currency = (ad.get("currencyAcronym") or ad.get("currency") or "").upper()
        return f"{number} {currency}".strip()
    return (ad.get("priceText") or "").strip() or None


def _clean_html_text(value) -> str:
    text = html_lib.unescape(_TAG_RE.sub(" ", str(value or "")))
    return re.sub(r"\s+", " ", text).strip()


def _ad_item(ad: dict, *, full: bool = False) -> dict:
    ad_id = ad.get("id")
    url = ad.get("adUrl") or ""
    if url.startswith("/"):
        url = _BASE + url
    price = _price_text(ad)
    parts = [
        part for part in (
            price,
            ad.get("condition") or None,
            " › ".join(part for part in (ad.get("categoryName"), ad.get("groupName")) if part) or None,
            ad.get("location") or None,
        )
        if part
    ]
    if full and ad.get("isCar"):
        car = [
            part for part in (
                ad.get("carMakeYear") or None,
                ad.get("carFuelType") or None,
                _clean_html_text(ad.get("carKm")) or None,
                ad.get("carCc") or None,
            )
            if part
        ]
        if car:
            parts.append(" | ".join(str(c) for c in car))
    text = " | ".join(parts) or None
    description = _clean_html_text(ad.get("description")) if full else None
    snippet = None if full else _clean_html_text(ad.get("descriptionSnippetDecoded"))
    body = description or snippet
    if body and text:
        body = f"{text}\n\n{body}"
    return make_item(
        title=ad.get("name") or ad.get("formattedName") or None,
        url=url or None,
        published_at=_posted_to_iso(ad.get("postedRaw")),
        text=body or text,
        raw={
            "source": "kupujemprodajem",
            "id": ad_id,
            "price": price,
            "location": ad.get("location"),
            "category": ad.get("categoryName"),
            "group": ad.get("groupName"),
            "condition": ad.get("condition"),
            "kind": ad.get("type"),
            "is_car": ad.get("isCar"),
            "posted_raw": ad.get("postedRaw"),
            "view_count": ad.get("viewCount"),
        },
    )


class KupujemProdajemChannel(Channel):
    name = "kupujemprodajem"
    description = "KupujemProdajem — pretraga i čitanje oglasa (Srbija)"

    level = "experimental"
    actions = (
        Action(
            "search",
            "Search ads by keyword (server-rendered results)",
            (
                Param("query", "search keywords"),
                Param("limit", "max listings", required=False, type=int, default=10),
                Param("page", "result page (30 ads per page)", required=False, type=int, default=1),
            ),
            (("ssr-json", "_search"),),
            live_test={"query": "iphone 13", "limit": 3},
            timeout=45,
        ),
        Action(
            "read",
            "Read one ad: full description, price, specs, seller location",
            (Param("target", "full ad URL as returned by search (.../oglas/<id>)"),),
            (("ssr-json", "_read_ad"),),
            live_test={"target": "https://www.kupujemprodajem.com/otkup/otkup-mobilnih-telefona-i-opreme/kupujem-apple-iphone-13-128gb-iphone-13-256gb-iphone-13-512g/oglas/142519303"},
            timeout=45,
        ),
    )

    def can_handle(self, url: str) -> bool:
        return host_matches(url, "kupujemprodajem.com")

    # ------------------------------------------------------------------ #
    # Unified entry backends
    # ------------------------------------------------------------------ #

    def _search(self, *, query: str, limit: int, page: int, timeout: float) -> list:
        url = f"{_BASE}/pretraga?{urlencode({'keywords': query, 'page': page})}"
        data = _next_data(_fetch_page(url, timeout))
        ads = _find_ads(data)
        if not ads:
            raise ReachError(NOT_FOUND, f"No KupujemProdajem results for: {query}")
        items = []
        for ad_id in ads["adsIds"]:
            ad = ads["byId"].get(str(ad_id))
            if isinstance(ad, dict):
                items.append(_ad_item(ad))
            if len(items) >= limit:
                break
        if not items:
            raise ReachError(NOT_FOUND, f"No KupujemProdajem results for: {query}")
        return items

    def _read_ad(self, *, target: str, timeout: float) -> list:
        try:
            url = normalize_public_http_url(target)
        except ValueError:
            raise ReachError(BAD_INPUT, "target must be a public http(s) URL") from None
        if not host_matches(url, "kupujemprodajem.com"):
            raise ReachError(BAD_INPUT, "Expected a kupujemprodajem.com ad URL")
        if "/oglas/" not in url:
            raise ReachError(
                BAD_INPUT,
                "Expected a full ad URL (.../oglas/<id>); bare ids are not resolvable "
                "(KP retired /oglas/<id>). Run search first.",
            )
        data = _next_data(_fetch_page(url, timeout))
        ads = _find_ads(data)
        if not ads:
            raise ReachError(UPSTREAM_BROKEN, f"Ad page has no parsable ad record: {url}")
        match = re.search(r"/oglas/(\d+)", url)
        wanted = match.group(1) if match else None
        ad = None
        for ad_id, record in ads["byId"].items():
            if wanted is None or str(ad_id) == wanted or str(record.get("id")) == wanted:
                ad = record if isinstance(record, dict) else None
                if ad:
                    break
        if not ad:
            raise ReachError(NOT_FOUND, f"KupujemProdajem ad not found: {url}")
        if ad.get("isAdDeleted"):
            raise ReachError(NOT_FOUND, f"Ad is deleted: {url}")
        return [_ad_item(ad, full=True)]