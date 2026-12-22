# -*- coding: utf-8 -*-
"""EPS Distribucija — planned power outages in Serbia ("planirana isključenja struje").

EPS Distribucija publishes one static HTML table per distribution area and day,
from today (``Dan_0``) to three days ahead (``Dan_3``), linked from the
elektrodistribucija.rs home page:

- Belgrade: ``/planirana-iskljucenja-beograd/Dan_<n>_Iskljucenja.htm``
  (columns Општина | Време | Улице, date as ``2026-12-18``);
- Novi Sad, Kragujevac, Niš, Kraljevo:
  ``/planirana-iskljucenja-srbija/<Area>_Dan_<n>_Iskljucenja.htm``
  (an extra Огранак/branch column first, date as ``18.12.2026.``).
  Each area covers its branches too (Kraljevo: Jagodina, Čačak...; Niš: Zaječar...).

The tables are Cyrillic. Search folds both the query and the table to plain
Latin, so "Nemanjina", "Немањина" and "NEMANJINA" all match.
No login, no API keys. robots.txt: none (the path answers with an error page),
checked 2026-12-18.
"""

import html as html_lib
import re
import unicodedata
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime
from typing import Dict, List, Optional, Tuple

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
from agent_reach.utils.text import cyrillic_to_latin

from .base import Action, Channel, Param

_BASE = "https://elektrodistribucija.rs"
_UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"
_MAX_BYTES = 2 * 1024 * 1024
_DAYS = (0, 1, 2, 3)

#: Region key → page path template ({day} = 0..3). Order is the output order.
REGIONS: Dict[str, str] = {
    "beograd": "/planirana-iskljucenja-beograd/Dan_{day}_Iskljucenja.htm",
    "novi-sad": "/planirana-iskljucenja-srbija/NoviSad_Dan_{day}_Iskljucenja.htm",
    "kragujevac": "/planirana-iskljucenja-srbija/Kragujevac_Dan_{day}_Iskljucenja.htm",
    "nis": "/planirana-iskljucenja-srbija/Nis_Dan_{day}_Iskljucenja.htm",
    "kraljevo": "/planirana-iskljucenja-srbija/Kraljevo_Dan_{day}_Iskljucenja.htm",
}
#: Folded spellings (spaces and dashes removed) → region key.
_REGION_ALIASES = {
    "beograd": "beograd", "bg": "beograd", "bgd": "beograd", "belgrade": "beograd",
    "novisad": "novi-sad", "ns": "novi-sad",
    "kragujevac": "kragujevac", "kg": "kragujevac",
    "nis": "nis",
    "kraljevo": "kraljevo", "kv": "kraljevo",
}
_ALL = {"", "all", "sve", "svi", "srbija", "serbia"}
_DAY_ALIASES = {
    "danas": 0, "today": 0,
    "sutra": 1, "tomorrow": 1,
    "prekosutra": 2,
}

_ROW_RE = re.compile(r"(?is)<tr\b[^>]*>(.*?)</tr>")
_CELL_RE = re.compile(r"(?is)<td\b[^>]*>(.*?)</td>")
_TAG_RE = re.compile(r"(?s)<[^>]+>")
_TITLE_DATE_RE = re.compile(
    r"Планирана искључења за датум:\s*(?:(\d{4})-(\d{2})-(\d{2})|(\d{1,2})\.(\d{1,2})\.(\d{4}))"
)
_SPAN_RE = re.compile(r"^(\d{1,2}):(\d{2})\s*[-–]\s*(\d{1,2}):(\d{2})$")
_ISO_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_NON_ALNUM_RE = re.compile(r"[^a-z0-9]+")

#: Header cell → item field. The streets column is required in every layout.
_COLUMNS = {"Огранак": "branch", "Општина": "municipality", "Време": "time", "Улице": "streets"}


def _page_url(region: str, day: int) -> str:
    return _BASE + REGIONS[region].format(day=day)


def _fold(text: str) -> str:
    """Cyrillic or Latin, any case and diacritics → plain lowercase Latin words."""
    text = cyrillic_to_latin(str(text or "")).replace("đ", "dj").replace("Đ", "Dj")
    text = unicodedata.normalize("NFKD", text)
    text = "".join(c for c in text if not unicodedata.combining(c)).lower()
    return _NON_ALNUM_RE.sub(" ", text).strip()


def _parse_region(value: Optional[str]) -> List[str]:
    folded = _fold(value or "").replace(" ", "")
    if folded in _ALL:
        return list(REGIONS)
    if folded in _REGION_ALIASES:
        return [_REGION_ALIASES[folded]]
    raise ReachError(BAD_INPUT, f"region must be one of: all, {', '.join(REGIONS)}")


def _parse_day(value: Optional[str]) -> Tuple[List[int], Optional[str]]:
    """`day` → (page days to fetch, exact ISO date to keep or None)."""
    raw = str(value if value is not None else "").strip()
    if _ISO_DATE_RE.match(raw):
        try:
            date.fromisoformat(raw)
        except ValueError:
            raise ReachError(BAD_INPUT, f"not a valid date: {raw}") from None
        return list(_DAYS), raw
    folded = _fold(raw).replace(" ", "")
    if folded in _ALL:
        return list(_DAYS), None
    if folded in _DAY_ALIASES:
        return [_DAY_ALIASES[folded]], None
    if folded.isdigit() and int(folded) in _DAYS and not raw.startswith("-"):
        return [int(folded)], None
    raise ReachError(
        BAD_INPUT,
        "day must be 0-3 (0 = today), danas, sutra, prekosutra, all, or a date YYYY-MM-DD",
    )


def _fetch(url: str, timeout: float) -> str:
    budget = max(1.0, min(float(timeout), 30.0))
    try:
        resp = requests.get(url, headers={"User-Agent": _UA}, timeout=budget)
    except requests.Timeout as exc:
        raise ReachError(TIMEOUT, f"{url} did not answer in time") from exc
    except requests.RequestException as exc:
        raise ReachError(UPSTREAM_BROKEN, f"network error: {exc}") from exc
    if resp.status_code == 429:
        raise ReachError(RATE_LIMITED, "HTTP 429 from elektrodistribucija.rs")
    if resp.status_code >= 400:
        raise ReachError(UPSTREAM_BROKEN, f"HTTP {resp.status_code}: {url}")
    if len(resp.content) > _MAX_BYTES:
        raise ReachError(UPSTREAM_BROKEN, f"response from {url} exceeds {_MAX_BYTES} bytes")
    return resp.content.decode("utf-8-sig", errors="replace")


def _cell_text(cell: str) -> str:
    return re.sub(r"\s+", " ", html_lib.unescape(_TAG_RE.sub(" ", cell))).strip()


def _page_date(cells: List[str]) -> Optional[str]:
    match = _TITLE_DATE_RE.search(" ".join(cells))
    if not match:
        return None
    y, m, d, d2, m2, y2 = match.groups()
    year, month, day = (y, m, d) if y else (y2, m2, d2)
    try:
        return date(int(year), int(month), int(day)).isoformat()
    except ValueError:
        return None


def _span(iso_date: str, text: str) -> Tuple[Optional[str], Optional[str], str]:
    """'09:00 - 14:00' → (start, end, '09:00–14:00'); anything else stays as text."""
    match = _SPAN_RE.match(text)
    if not match:
        return None, None, text
    h1, m1, h2, m2 = (int(g) for g in match.groups())
    try:
        start = datetime.fromisoformat(f"{iso_date}T{h1:02d}:{m1:02d}")
        end = datetime.fromisoformat(f"{iso_date}T{h2:02d}:{m2:02d}")
    except ValueError:
        return None, None, text
    fmt = "%Y-%m-%dT%H:%M"
    return start.strftime(fmt), end.strftime(fmt), f"{h1:02d}:{m1:02d}–{h2:02d}:{m2:02d}"


def _parse_page(page: str, *, region: str, day: int, url: str) -> list:
    """Outage rows of one page; UPSTREAM_BROKEN when the layout is not recognised."""
    rows = [[_cell_text(c) for c in _CELL_RE.findall(row)] for row in _ROW_RE.findall(page)]
    iso_date = next((d for d in (_page_date(cells) for cells in rows) if d), None)
    header_at = next(
        (i for i, cells in enumerate(rows) if "Улице" in cells and set(cells) <= set(_COLUMNS)),
        None,
    )
    if iso_date is None or header_at is None:
        raise ReachError(
            UPSTREAM_BROKEN,
            f"No outage table on {url}; the EPS page format may have changed",
        )
    fields = [_COLUMNS[name] for name in rows[header_at]]
    items = []
    for cells in rows[header_at + 1:]:
        if len(cells) != len(fields):
            continue
        record = dict(zip(fields, cells))
        if not record.get("streets") and not record.get("municipality"):
            continue
        municipality = record.get("municipality") or None
        start, end, span = _span(iso_date, record.get("time", ""))
        items.append(
            make_item(
                title=f"{municipality or record.get('branch') or region} — {iso_date} {span}".strip(),
                url=url,
                text=record.get("streets") or None,
                raw={
                    # Every outage of a page shares its URL; this tells them apart for --new.
                    "id": "|".join(str(part) for part in (
                        region, iso_date, record.get("branch"), municipality,
                        record.get("time"), record.get("streets"))),
                    "source": "eps-distribucija",
                    "region": region,
                    "day": day,
                    "date": iso_date,
                    "branch": record.get("branch") or None,
                    "municipality": municipality,
                    "time": record.get("time") or None,
                    "start": start,
                    "end": end,
                    "streets": record.get("streets") or None,
                },
            )
        )
    return items


def _collect(regions: List[str], days: List[int], timeout: float):
    """Fetch and parse every (day, region) page; partial success is allowed.

    Returns (items, failed page errors, number of pages); raises when every page failed.
    """
    pages = [(day, region) for day in days for region in regions]

    def load(page: Tuple[int, str]):
        day, region = page
        url = _page_url(region, day)
        try:
            return _parse_page(_fetch(url, timeout), region=region, day=day, url=url), None
        except ReachError as exc:
            return None, exc

    with ThreadPoolExecutor(max_workers=min(4, len(pages))) as pool:
        results = list(pool.map(load, pages))
    items: list = []
    errors = []
    for found, error in results:
        if error is not None:
            errors.append(error)
        else:
            items.extend(found or [])
    if errors and len(errors) == len(results):
        raise errors[0]
    return items, errors, len(results)


def _nothing_found(message: str, failed: List[ReachError], pages: int) -> ReachError:
    """NOT_FOUND only when every page answered; otherwise the miss may be a failed page."""
    if not failed:
        return ReachError(NOT_FOUND, message)
    first = failed[0]
    return ReachError(
        first.code,
        f"{message}, but {len(failed)} of {pages} EPS pages failed: {first.message}",
    )


def _scope(regions: List[str], days: List[int], on_date: Optional[str]) -> str:
    where = "all regions" if len(regions) == len(REGIONS) else ", ".join(regions)
    when = on_date or ("today to +3 days" if len(days) == len(_DAYS) else f"day {days[0]}")
    return f"{where}, {when}"


class StrujaChannel(Channel):
    name = "struja"
    description = (
        "Planned power outages in Serbia (EPS Distribucija) — by region, day and street, "
        "today to +3 days"
    )

    level = "default"
    actions = (
        Action(
            "latest",
            "Planned power outages for a region and day (today to +3 days)",
            (
                Param("limit", "max outages", required=False, type=int, default=30),
                Param("region", "all | beograd | novi-sad | kragujevac | nis | kraljevo",
                      required=False, default="all"),
                Param("day", "0-3 (0 = today) | danas | sutra | prekosutra | all | YYYY-MM-DD",
                      required=False, default="all"),
            ),
            (("eps-html", "_latest"),),
            live_test={"limit": 3},
        ),
        Action(
            "search",
            "Find planned outages by street, settlement or municipality (Latin or Cyrillic)",
            (
                Param("query", "street, settlement or municipality, e.g. \"Nemanjina\""),
                Param("limit", "max outages", required=False, type=int, default=30),
                Param("region", "all | beograd | novi-sad | kragujevac | nis | kraljevo",
                      required=False, default="all"),
                Param("day", "0-3 (0 = today) | danas | sutra | prekosutra | all | YYYY-MM-DD",
                      required=False, default="all"),
            ),
            (("eps-html", "_search"),),
        ),
    )

    def can_handle(self, url: str) -> bool:
        return False

    def _outages(self, *, region: Optional[str], day: Optional[str], timeout: float):
        regions = _parse_region(region)
        days, on_date = _parse_day(day)
        items, failed, pages = _collect(regions, days, timeout)
        if on_date:
            items = [item for item in items if item["raw"]["date"] == on_date]
        return items, _scope(regions, days, on_date), failed, pages

    def _latest(self, *, limit: int, timeout: float, region: Optional[str] = "all",
                day: Optional[str] = "all") -> list:
        items, scope, failed, pages = self._outages(region=region, day=day, timeout=timeout)
        if not items:
            raise _nothing_found(f"No planned power outages published for {scope}", failed, pages)
        return items[: max(1, limit)]

    def _search(self, *, query: str, limit: int, timeout: float, region: Optional[str] = "all",
                day: Optional[str] = "all") -> list:
        words = _fold(query).split()
        if not words:
            raise ReachError(BAD_INPUT, "query has no searchable characters")
        items, scope, failed, pages = self._outages(region=region, day=day, timeout=timeout)
        matches = []
        for item in items:
            raw = item["raw"]
            haystack = _fold(" ".join(
                str(raw.get(key) or "") for key in ("branch", "municipality", "streets")))
            if all(word in haystack for word in words):
                matches.append(item)
        if not matches:
            raise _nothing_found(
                f"No planned power outages matching '{query}' for {scope}", failed, pages)
        return matches[: max(1, limit)]
