# -*- coding: utf-8 -*-
"""Product prices across Serbian shops — experimental.

Read-only: it finds products and prices and links to them; it never logs in,
fills a cart or buys. Sources (``--source``, default ``sve``), checked 2026-12-22:

- kliklak: ``/catalog?q=<q>&sort_by=price_desc``. robots.txt allows the catalog
  (it disallows only ``?f=`` filters, feeds and invoices) and asks for
  ``Crawl-delay: 5``, kept across processes. The page carries 48 products with
  id, name, category and price (the ``view_item_list`` dataLayer push); sorted by
  price, most expensive first, the main products come before cheap accessories.
- kupujemprodajem: the kupujemprodajem channel's search (classifieds, new and used).
  KP's robots.txt disallows AI crawlers; that channel is a personal, low-rate
  exception the user chose.
- gigatron, tehnomanija: their robots.txt disallow site search and Cloudflare
  answers direct requests with a challenge, so Exa's web search restricted to
  the site is used. The price is parsed from the page text in Exa's index and
  can be out of date.
- eponuda.com is not used: Cloudflare blocks even its robots.txt.

Prices in EUR (KP ads) are converted to RSD at the NBS middle rate for sorting.
"""

from __future__ import annotations

import html as html_lib
import json
import re
import time
import unicodedata
from concurrent.futures import ThreadPoolExecutor
from typing import Callable, Dict, List, Optional, Tuple
from urllib.parse import quote, urlsplit

import requests

from agent_reach.runtime.result import (
    BAD_INPUT,
    NOT_FOUND,
    RATE_LIMITED,
    TIMEOUT,
    UPSTREAM_BROKEN,
    Items,
    ReachError,
    make_item,
)
from agent_reach.utils.text import cyrillic_to_latin
from agent_reach.utils.url import host_matches, normalize_public_http_url

from .base import Action, Channel, Param

_KLIKLAK = "https://www.kliklak.rs"
_UA = "Mozilla/5.0 (compatible; agent-reach; +https://github.com/acailic/aividi)"
_MAX_BYTES = 4 * 1024 * 1024
#: kliklak.rs robots.txt: Crawl-delay: 5.
_CRAWL_DELAY = 5.0
_SOURCES = ("kliklak", "kupujemprodajem", "gigatron", "tehnomanija")
_SITES = {"gigatron": "gigatron.rs", "tehnomanija": "tehnomanija.rs"}
_LABELS = {"kliklak": "Kliklak", "kupujemprodajem": "KupujemProdajem", "gigatron": "Gigatron",
           "tehnomanija": "Tehnomanija"}
#: Category or name words of accessories, dropped unless the query asks for them.
_ACCESSORY_WORDS = ("futrol", "mask", "torbic", "staklo", "stakla", "folij", "punjac", "kabl",
                    "drzac", "adapter", "zastit", "navlak", "kucist", "remen", "narukvic")
_DATALAYER_RE = re.compile(
    r'dataLayer\.push\((\{"event":"view_item_list".*?\})\);\s*</script>', re.S)
_LINK_RE = re.compile(
    r'href="(https://www\.kliklak\.rs/[^"]+)"\s+data-cart-add="\[\{&quot;product_id&quot;:(\d+)')
_SKU_RE = re.compile(r"\s*\(\s*([A-Z0-9][A-Z0-9.\-/]*)\s*\)\s*$")
_PRICE_LABELED_RE = re.compile(
    r"(?:Price:\s*|Cena za online poru\w*\s*)(\d{1,3}(?:[.\s]\d{3})+(?:,\d{2})?|\d+(?:[.,]\d{2})?)\s*"
    r"(?:RSD|din)", re.I)
_PRICE_ANY_RE = re.compile(r"(\d{1,3}(?:\.\d{3})+,\d{2})\s*RSD")
_AVAILABILITY_RE = re.compile(r"Availability:\s*([^.\n]+)")


def _fold(text: object) -> str:
    text = unicodedata.normalize("NFKD", cyrillic_to_latin(str(text or "")).replace("đ", "dj"))
    text = "".join(c for c in text if not unicodedata.combining(c)).lower()
    return " ".join(re.sub(r"[^\w.]+", " ", text).split())


def _tokens(query: str) -> List[str]:
    return [t for t in _fold(query).split() if t]


def _matches(name: str, tokens: List[str]) -> bool:
    folded = f" {_fold(name)} "
    return all(token in folded for token in tokens)


def _accessory(*texts: object) -> bool:
    folded = " ".join(_fold(t) for t in texts)
    return any(word in folded for word in _ACCESSORY_WORDS)


def _rsd(text: str) -> Optional[float]:
    """'135.999,00' / '94999' / '1 299' -> 135999.0 / 94999.0 / 1299.0."""
    raw = text.replace(" ", "").replace("\u00a0", "")
    if "," in raw:
        raw = raw.replace(".", "").replace(",", ".")
    elif re.fullmatch(r"\d{1,3}(?:\.\d{3})+", raw):
        raw = raw.replace(".", "")
    try:
        return float(raw)
    except ValueError:
        return None


def _money(value: Optional[float]) -> str:
    if value is None:
        return "cena nije poznata"
    whole = f"{round(value):,}".replace(",", ".")
    return f"{whole} RSD"


# -- kliklak --


def _kliklak_turn() -> None:
    """Crawl-delay: 5 between two Kliklak requests, across processes."""
    from agent_reach.runtime import state
    from agent_reach.runtime.browser_binding import execution_lock
    from agent_reach.utils.paths import atomic_write_private_text, make_private_dir

    path = state.root() / "pace-kliklak"
    try:
        with execution_lock("pace-kliklak"):
            try:
                last = float(path.read_text(encoding="utf-8").strip() or 0)
            except (OSError, ValueError):
                last = 0.0
            wait = _CRAWL_DELAY - (time.time() - last)
            if 0 < wait <= _CRAWL_DELAY:
                time.sleep(wait)
            make_private_dir(state.root())
            atomic_write_private_text(path, f"{time.time():.3f}")
        state.remember_path(path, "Kliklak crawl-delay timestamp")
    except ReachError as exc:
        if exc.code != "BUSY":
            raise
        time.sleep(_CRAWL_DELAY)


def _get(url: str, timeout: float, site: str) -> str:
    """GET a page; the body is read in chunks up to `_MAX_BYTES`."""
    try:
        resp = requests.get(url, headers={"User-Agent": _UA, "Accept": "text/html"},
                            timeout=max(1.0, min(float(timeout), 30.0)), stream=True)
    except requests.Timeout as exc:
        raise ReachError(TIMEOUT, f"{site} did not answer in time") from exc
    except requests.RequestException as exc:
        raise ReachError(UPSTREAM_BROKEN, f"network error: {exc}") from exc
    with resp:
        if resp.status_code == 429:
            raise ReachError(RATE_LIMITED, f"HTTP 429 from {site}")
        if resp.status_code == 403:
            raise ReachError("PLATFORM_BLOCKED", f"{site} refused the request (HTTP 403)")
        if resp.status_code >= 400:
            raise ReachError(UPSTREAM_BROKEN, f"HTTP {resp.status_code} from {site}")
        body = bytearray()
        try:
            for chunk in resp.iter_content(65536):
                body += chunk
                if len(body) > _MAX_BYTES:
                    raise ReachError(UPSTREAM_BROKEN, f"response from {site} exceeds "
                                                      f"{_MAX_BYTES} bytes")
        except requests.RequestException as exc:
            raise ReachError(UPSTREAM_BROKEN, f"network error: {exc}") from exc
    return bytes(body).decode("utf-8", errors="replace")


def parse_kliklak(page: str) -> List[dict]:
    """Products of a Kliklak catalog page: id, name, sku, category, brand, price, url."""
    match = _DATALAYER_RE.search(page)
    if not match:
        if "view_item_list" not in page and "search_count" in page:
            return []
        raise ReachError(UPSTREAM_BROKEN, "no product list on the Kliklak page; the layout "
                                          "may have changed")
    try:
        data = json.loads(match.group(1))
    except json.JSONDecodeError:
        raise ReachError(UPSTREAM_BROKEN, "the Kliklak product list is not valid JSON") from None
    links = {pid: url for pid, url in ((pid, _shop_url(html_lib.unescape(raw), "kliklak.rs"))
                                       for raw, pid in _LINK_RE.findall(page)) if url}
    products = []
    for entry in (data.get("ecommerce") or {}).get("items") or []:
        if not isinstance(entry, dict) or not entry.get("item_name"):
            continue
        name = html_lib.unescape(str(entry["item_name"]))
        sku = _SKU_RE.search(name)
        brand = entry.get("item_brand")
        products.append({
            "id": str(entry.get("item_id")),
            "name": _SKU_RE.sub("", name).strip(),
            "sku": sku.group(1) if sku else None,
            "category": entry.get("item_category") or None,
            "brand": None if brand in (None, "", "N/A") else brand,
            "price": float(entry["price"]) if isinstance(entry.get("price"), (int, float))
            else None,
            "url": links.get(str(entry.get("item_id"))),
        })
    return products


def _kliklak(query: str, tokens: List[str], accessories: bool, timeout: float) -> List[dict]:
    _kliklak_turn()
    url = f"{_KLIKLAK}/catalog?q={quote(query)}&sort_by=price_desc"
    items = []
    for product in parse_kliklak(_get(url, timeout, "Kliklak")):
        if not _matches(product["name"], tokens):
            continue
        if not accessories and _accessory(product["category"], product["name"]):
            continue
        items.append(make_item(
            title=product["name"],
            url=product["url"] or url,
            text=" · ".join(p for p in (_money(product["price"]), "Kliklak",
                                        product["category"]) if p),
            raw={"id": f"kliklak:{product['id']}", "source": "kliklak",
                 "price_rsd": product["price"], "price": product["price"], "currency": "RSD",
                 "category": product["category"], "brand": product["brand"],
                 "sku": product["sku"], "condition": "novo", "price_from": "site"},
        ))
    return items


# -- kupujemprodajem --


def _kp(query: str, tokens: List[str], limit: int, timeout: float) -> List[dict]:
    from .kupujemprodajem import KupujemProdajemChannel

    try:
        found = KupujemProdajemChannel()._search(query=query, limit=max(limit, 10), page=1,
                                                 timeout=timeout)
    except ReachError as exc:
        if exc.code == NOT_FOUND:
            return []
        raise
    items = []
    for ad in found:
        raw = ad.get("raw") or {}
        match = re.fullmatch(r"([\d.,]+)\s*([A-Za-z]*)", str(raw.get("price") or "").strip())
        amount = _rsd(match.group(1)) if match else None
        currency = (match.group(2).upper() if match else "") or None
        if currency in ("DIN", "RSD"):
            currency = "RSD"
        items.append(make_item(
            title=ad.get("title"),
            url=ad.get("url"),
            published_at=ad.get("published_at"),
            text=ad.get("text"),
            raw={"id": f"kp:{raw.get('id')}", "source": "kupujemprodajem",
                 "price": amount, "currency": currency,
                 "price_rsd": amount if currency == "RSD" else None,
                 "category": raw.get("category"), "condition": raw.get("condition"),
                 "location": raw.get("location"), "price_from": "site"},
        ))
    return [i for i in items if _matches(i["title"] or "", tokens)] or items


# -- gigatron / tehnomanija through Exa --


def _shop_url(value: object, domain: str) -> Optional[str]:
    """A public http(s) URL on `domain` (or a subdomain), normalized; None for anything else."""
    try:
        url = normalize_public_http_url(str(value or ""))
    except ValueError:
        return None
    return url if host_matches(url, domain) else None


def _site_product(source: str, url: str) -> bool:
    path = urlsplit(url).path
    if source == "gigatron":
        return path.startswith("/proizvod/")
    return bool(re.search(r"-\d{5,}/?$", path)) and not path.startswith("/pages/")


def _exa_site(source: str, query: str, tokens: List[str], accessories: bool, limit: int,
              timeout: float) -> List[dict]:
    from . import web

    text = web._exa_call("web_search_exa", {
        "query": f"{query} site:{_SITES[source]}", "objective": f"{query} cena",
        "numResults": min(max(limit, 5), 10)}, timeout)
    items = []
    for hit in web._parse_exa_text(text):
        url = _shop_url(hit.get("url"), _SITES[source])
        if url is None or not _site_product(source, url):
            continue
        title = re.sub(r"\s*\|\s*(Tehnomanija|Gigatron)\s*$", "", str(hit.get("title") or ""))
        if not _matches(title, tokens) or (not accessories and _accessory(title)):
            continue
        body = str(hit.get("text") or "")
        found = _PRICE_LABELED_RE.search(body) or _PRICE_ANY_RE.search(body)
        price = _rsd(found.group(1)) if found else None
        stock = _AVAILABILITY_RE.search(body)
        items.append(make_item(
            title=title or None,
            url=url,
            text=" · ".join(p for p in (_money(price), _LABELS[source],
                                        "cena iz indeksa pretrage, proverite na sajtu") if p),
            raw={"id": f"{source}:{urlsplit(url).path}", "source": source,
                 "price_rsd": price, "price": price, "currency": "RSD" if price else None,
                 "availability": stock.group(1).strip() if stock else None,
                 "condition": "novo", "price_from": "search-index"},
        ))
    return items


# -- merge --


def _eur_rate(timeout: float) -> Optional[float]:
    from .kurs import KursChannel

    try:
        rows = KursChannel()._rates(currency="EUR", timeout=timeout)
    except ReachError:
        return None
    middle = (rows[0].get("raw") or {}).get("middle") if rows else None
    return float(middle) if isinstance(middle, (int, float)) else None


def _used(item: dict) -> bool:
    """KP marks used items 'Korišćeno (polovno)'; 'Nekorišćeno' and shop items count as new."""
    condition = _fold(item["raw"].get("condition") or "novo")
    return condition.startswith("koriscen") or condition == "polovno"


def _sources(value: Optional[str]) -> Tuple[str, ...]:
    parts = [_fold(part).replace(" ", "") for part in str(value or "sve").split(",")]
    if not any(parts) or parts in (["sve"], ["all"]):
        return _SOURCES
    chosen = tuple(dict.fromkeys(p for p in parts if p))
    unknown = [s for s in chosen if s not in _SOURCES]
    if unknown:
        raise ReachError(BAD_INPUT, f"unknown source {', '.join(unknown)}; use sve or "
                                    f"{', '.join(_SOURCES)}")
    return chosen


class CeneChannel(Channel):
    name = "cene"
    description = (
        "Compare product prices across Serbian shops — Kliklak, Gigatron, Tehnomanija and "
        "KupujemProdajem — cheapest first, with links; read-only, never buys"
    )
    level = "experimental"
    actions = (
        Action(
            "search",
            "Find a product in Serbian shops and compare prices (RSD), cheapest first; "
            "accessories (cases, cables, chargers) are left out unless the query names them",
            (
                Param("query", "product, e.g. iphone 15 128gb or usisivac dyson"),
                Param("source", "sve (default) or a comma list: kliklak, kupujemprodajem, "
                                "gigatron, tehnomanija", required=False),
                Param("sort", "cena (default, cheapest first) | relevantnost", required=False,
                      default="cena"),
                Param("stanje", "sve (default) | novo (shops and unused ads) | polovno (used ads)",
                      required=False, default="sve"),
                Param("limit", "max results", required=False, type=int, default=10),
            ),
            (("shops", "_search"),),
            live_test={"query": "iphone 15", "source": "kliklak", "limit": 3},
        ),
    )

    def can_handle(self, url: str) -> bool:
        return False

    def _search(self, *, query: str, timeout: float, source: Optional[str] = None,
                sort: Optional[str] = "cena", stanje: Optional[str] = "sve",
                limit: int = 10) -> list:
        tokens = _tokens(query)
        if not tokens:
            raise ReachError(BAD_INPUT, "query is empty")
        order = _fold(sort or "cena")
        if order not in ("cena", "relevantnost"):
            raise ReachError(BAD_INPUT, "sort must be cena or relevantnost")
        condition = _fold(stanje or "sve")
        if condition not in ("sve", "novo", "polovno"):
            raise ReachError(BAD_INPUT, "stanje must be sve, novo or polovno")
        chosen = _sources(source)
        if condition == "polovno":
            chosen = tuple(s for s in chosen if s == "kupujemprodajem") or ("kupujemprodajem",)
        accessories = _accessory(query)
        budget = max(5.0, float(timeout) - 2.0)
        jobs: Dict[str, Callable[[], List[dict]]] = {
            "kliklak": lambda: _kliklak(query, tokens, accessories, budget),
            "kupujemprodajem": lambda: _kp(query, tokens, limit, budget),
            "gigatron": lambda: _exa_site("gigatron", query, tokens, accessories, limit, budget),
            "tehnomanija": lambda: _exa_site("tehnomanija", query, tokens, accessories, limit,
                                             budget),
        }

        def run(name: str) -> Tuple[str, List[dict], Optional[ReachError]]:
            try:
                return name, jobs[name](), None
            except ReachError as exc:
                return name, [], exc

        with ThreadPoolExecutor(max_workers=len(chosen)) as pool:
            results = list(pool.map(run, chosen))
        failed = [(name, exc) for name, _, exc in results if exc is not None]
        if len(failed) == len(results):
            raise failed[0][1]
        items = [item for _, found, _ in results for item in found]
        if condition != "sve":
            items = [i for i in items if _used(i) == (condition == "polovno")]
        if any((i["raw"].get("currency") == "EUR") for i in items):
            rate = _eur_rate(budget)
            for item in items:
                raw = item["raw"]
                if raw.get("currency") == "EUR" and rate and raw.get("price") is not None:
                    raw["price_rsd"] = round(raw["price"] * rate)
                    raw["eur_rate"] = rate
                    item["text"] = (f"≈ {_money(raw['price_rsd'])} (po srednjem kursu NBS) | "
                                    f"{item['text'] or ''}").rstrip(" |")
        if order == "cena":
            items.sort(key=lambda i: (i["raw"].get("price_rsd") is None,
                                      i["raw"].get("price_rsd") or 0))
        warnings = [f"{_LABELS[name]} did not answer: {exc.code} {exc.message}"
                    for name, exc in failed]
        if not items:
            raise ReachError(NOT_FOUND, f"no products matching {query!r} in "
                                        f"{', '.join(_LABELS[n] for n in chosen)}")
        return Items(items[:limit], warnings)
