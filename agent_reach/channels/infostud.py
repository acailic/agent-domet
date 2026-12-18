# -*- coding: utf-8 -*-
"""Poslovi.infostud.com — Serbian job listings (Infostud).

Search and job pages are server-rendered Next.js: results live in the
``__NEXT_DATA__`` JSON. Keyword search uses the site's own slug URLs
(``/oglasi-za-posao-<query-slug>?scope=full``), which are public paths the
robots.txt allows; job details live under ``/posao/<slug>/<company>/<id>``.
No API keys, no login, no GraphQL needed.

The site matches the query against the whole ad text and sorts by date, so a
generic query ("programer") puts unrelated ads first. ``search`` re-ranks: ads
with the query words in the title, standardized position or IT tags come
first, then those with them in the location, category, company or snippet,
then the rest in the site's order. When page 1 has fewer title matches than
``limit``, pages 2 and 3 are read as well (checked live 2026-12-18).
"""

import html as html_lib
import json
import re
import unicodedata
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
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
from agent_reach.utils.text import cyrillic_to_latin
from agent_reach.utils.url import host_matches, normalize_public_http_url

from .base import Action, Channel, Param

_UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"
_BASE = "https://www.poslovi.infostud.com"
_MAX_BYTES = 5 * 1024 * 1024

_NEXT_DATA_RE = re.compile(
    r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', re.S
)
_TAG_RE = re.compile(r"<[^>]+>")
_BLOCK_END_RE = re.compile(r"</(p|div|h[1-6]|li|tr|ul|ol)>", re.I)
_BR_RE = re.compile(r"<br\s*/?>", re.I)
_DM_Y_RE = re.compile(r"^(\d{1,2})\.(\d{1,2})\.(\d{4})\.?$")
#: Search reads at most this many result pages (30 ads each).
_MAX_PAGES = 3
#: Zero-width space/joiner/BOM characters embedded in some ad texts.
_INVISIBLE_RE = re.compile(r"[\u200b\u200c\u200d\u2060\ufeff]")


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
    if resp.status_code == 429:
        raise ReachError(RATE_LIMITED, "HTTP 429 from poslovi.infostud.com")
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


def _find_jobs(node, depth: int = 0):
    """Locate the search container: a dict whose non-empty ``primary`` list
    holds job records (title + url)."""
    if depth > 12:
        return None
    if isinstance(node, dict):
        primary = node.get("primary")
        if isinstance(primary, list) and primary and isinstance(primary[0], dict) \
                and "title" in primary[0] and "url" in primary[0]:
            return node
        for value in node.values():
            found = _find_jobs(value, depth + 1)
            if found:
                return found
    elif isinstance(node, list):
        for value in node:
            found = _find_jobs(value, depth + 1)
            if found:
                return found
    return None


def _find_job_detail(node, depth: int = 0):
    """Locate the detail-page record: a dict with textAd + title + url."""
    if depth > 12:
        return None
    if isinstance(node, dict):
        if "textAd" in node and node.get("title") and node.get("url"):
            return node
        for value in node.values():
            found = _find_job_detail(value, depth + 1)
            if found:
                return found
    elif isinstance(node, list):
        for value in node:
            found = _find_job_detail(value, depth + 1)
            if found:
                return found
    return None


def _slugify(query: str) -> str:
    """Search query → the site's own path slug (verified against the site).

    Cyrillic is transliterated to Latin first, so "програмер" → "programer".
    """
    text = unicodedata.normalize("NFKD", cyrillic_to_latin(query))
    text = "".join(c for c in text if not unicodedata.combining(c))
    text = text.replace("đ", "dj").replace("Đ", "Dj")
    text = re.sub(r"[^a-zA-Z0-9]+", "-", text).strip("-").lower()
    return text


def _query_words(query: str) -> list:
    """Folded query words of three or more characters ("PHP programer Niš" →
    php, programer, nis); shorter words ("IT", "za") match too much to rank by."""
    return [word for word in _slugify(query).split("-") if len(word) >= 3]


def _tokens(*values) -> list:
    return [token for value in values for token in _slugify(str(value or "")).split("-") if token]


#: Case endings a query word may add to a title word ("programera" → "programer").
_CASE_ENDINGS = frozenset(("a", "e", "i", "u", "o", "om", "em", "ima", "ama"))


def _word_matches(word: str, tokens: list) -> bool:
    # "programer" finds "programera"/"programerka" (prefix), and "programera" finds
    # "programer" (case ending), but "programer" does not find "program".
    return any(token.startswith(word)
               or (len(token) >= 4 and word.startswith(token)
                   and word[len(token):] in _CASE_ENDINGS)
               for token in tokens)


def _match(job: dict, words: list) -> tuple:
    """(query words found in the title, position or IT tags; words found only in
    the location, category, company or snippet)."""
    tags = [tag.get("name") if isinstance(tag, dict) else tag for tag in job.get("itTags") or []]
    strong = _tokens(job.get("title"), (job.get("standardizedPosition") or {}).get("name"), *tags)
    weak = _tokens(job.get("location"), (job.get("primaryCategory") or {}).get("name"),
                   job.get("companyName") or job.get("companyDisplayName"),
                   _flat_text(job.get("textAdSnippet")))
    title_hits = other_hits = 0
    for word in words:
        if _word_matches(word, strong):
            title_hits += 1
        elif _word_matches(word, weak):
            other_hits += 1
    return title_hits, other_hits


def _find_total(node, depth: int = 0):
    """The site's ``totalPrimaryItems`` count, wherever the page puts it."""
    if depth > 12:
        return None
    if isinstance(node, dict):
        value = node.get("totalPrimaryItems")
        if isinstance(value, int):
            return value
        children = list(node.values())
    elif isinstance(node, list):
        children = node
    else:
        return None
    for child in children:
        found = _find_total(child, depth + 1)
        if found is not None:
            return found
    return None


def _more_pages(url: str, timeout: float) -> list:
    """Result pages 2.._MAX_PAGES, fetched together; a failed page is skipped."""
    def load(page: int) -> list:
        try:
            jobs = _find_jobs(_next_data(_fetch_page(f"{url}&page={page}", timeout)))
        except ReachError:
            return []
        return [job for job in (jobs or {}).get("primary") or []
                if isinstance(job, dict) and job.get("title")]

    pages = range(2, _MAX_PAGES + 1)
    with ThreadPoolExecutor(max_workers=len(pages)) as pool:
        return [job for batch in pool.map(load, pages) for job in batch]


def _merge_jobs(first: list, more: list) -> list:
    seen = {job.get("id") for job in first}
    merged = list(first)
    for job in more:
        if job.get("id") not in seen:
            seen.add(job.get("id"))
            merged.append(job)
    return merged


def _dm_y_to_iso(value):
    """'25.12.2026.' or '10.12.2026' → ISO date, or None."""
    match = _DM_Y_RE.match(str(value or "").strip())
    if not match:
        return None
    day, month, year = match.groups()
    try:
        return datetime(int(year), int(month), int(day)).strftime("%Y-%m-%d")
    except ValueError:
        return None


def _html_to_text(value) -> str:
    text = _BLOCK_END_RE.sub("\n", str(value or ""))
    text = _BR_RE.sub("\n", text)
    text = _TAG_RE.sub("", text)
    text = html_lib.unescape(text)
    text = _INVISIBLE_RE.sub("", text)
    text = re.sub(r"[ \t]+", " ", text)
    return re.sub(r"\n\s*\n+", "\n\n", text).strip()


def _flat_text(value) -> str:
    text = html_lib.unescape(_TAG_RE.sub(" ", str(value or "")))
    text = _INVISIBLE_RE.sub("", text)
    return re.sub(r"\s+", " ", text).strip()


def _money(job: dict):
    salary = job.get("salary")
    if isinstance(salary, str) and salary.strip():
        return salary.strip()
    unformatted = job.get("unformattedSalary")
    if isinstance(unformatted, (int, float)) and unformatted:
        return f"{int(unformatted)} RSD"
    return None


def _job_item(job: dict, *, full: bool = False) -> dict:
    category = ((job.get("primaryCategory") or {}).get("name")
                or (job.get("primaryCategory") or {}).get("englishName"))
    position = (job.get("standardizedPosition") or {}).get("name")
    money = _money(job)
    parts: list[str] = []
    for part in (
        job.get("companyName") or job.get("companyDisplayName"),
        job.get("location"),
        money,
        category or position,
    ):
        if part:
            parts.append(part)
    published = job.get("datePosted") or _dm_y_to_iso(job.get("onlineViewDate"))
    if full:
        body = _html_to_text(job.get("textAd"))
        header = " | ".join(parts)
        if header:
            body = f"{header}\n\n{body}" if body else header
        expires = _dm_y_to_iso(job.get("expirationDate"))
        extra: list[str] = []
        for entry in (
            f"Shift: {job['shift']}" if job.get("shift") else None,
            "CV required" if job.get("cvRequired") else None,
            f"Valid until: {expires}" if expires else None,
            f"Posted: {job.get('datePosted')}" if job.get("datePosted") else None,
        ):
            if entry:
                extra.append(entry)
        if extra:
            body = (body + "\n\n" + " | ".join(extra)) if body else " | ".join(extra)
        text = body or None
    else:
        snippet = _flat_text(job.get("textAdSnippet")) or _flat_text(
            (job.get("jobSummary") or {}).get("summary")
        )
        text = " | ".join(parts)
        if snippet:
            text = f"{text}\n\n{snippet}" if text else snippet
        text = text or None
    return make_item(
        title=job.get("title") or None,
        url=job.get("url") or None,
        published_at=published,
        text=text,
        raw={
            "source": "poslovi-infostud",
            "id": job.get("id"),
            "company": job.get("companyName") or job.get("companyDisplayName"),
            "location": job.get("location"),
            "salary": money,
            "category": category,
            "position": position,
            "expiration_date": _dm_y_to_iso(job.get("expirationDate")),
            "work_from_home": job.get("workFromHome"),
            "hybrid": job.get("hybridWork"),
        },
    )


class InfostudChannel(Channel):
    name = "infostud"
    description = "Poslovi.infostud.com — poslovi u Srbiji: pretraga i čitanje oglasa"

    level = "default"
    actions = (
        Action(
            "search",
            "Search job listings by keyword",
            (
                Param("query", "job keywords, e.g. python developer, vozač kategorije C"),
                Param("limit", "max listings", required=False, type=int, default=10),
            ),
            (("ssr-json", "_search"),),
            live_test={"query": "python", "limit": 3},
            timeout=45,
        ),
        Action(
            "read",
            "Read one job listing: full description, salary, company, requirements",
            (Param("target", "job URL as returned by search (.../posao/<slug>/<company>/<id>)"),),
            (("ssr-json", "_read_job"),),
            live_test={"target": "https://poslovi.infostud.com/posao/prodavac-knjizar/knjizare-vulkan-doo/770923"},
            timeout=45,
        ),
    )

    def can_handle(self, url: str) -> bool:
        return host_matches(url, "poslovi.infostud.com")

    # ------------------------------------------------------------------ #
    # Unified entry backends
    # ------------------------------------------------------------------ #

    def _search(self, *, query: str, limit: int, timeout: float) -> list:
        slug = _slugify(query)
        if not slug:
            raise ReachError(BAD_INPUT, "query has no searchable characters")
        url = f"{_BASE}/oglasi-za-posao-{quote(slug)}?scope=full"
        data = _next_data(_fetch_page(url, timeout))
        jobs = _find_jobs(data)
        if not jobs:
            raise ReachError(NOT_FOUND, f"No Poslovi.infostud results for: {query}")
        words = _query_words(query)
        records = [job for job in jobs["primary"] if isinstance(job, dict) and job.get("title")]
        total = _find_total(data)
        if words and total and total > len(records) and \
                sum(1 for job in records if _match(job, words)[0]) < limit:
            records = _merge_jobs(records, _more_pages(url, timeout))
        if not records:
            raise ReachError(NOT_FOUND, f"No Poslovi.infostud results for: {query}")
        ranked = []
        for position, job in enumerate(records):
            title_hits, other_hits = _match(job, words)
            ranked.append((-title_hits, -other_hits, position, job, title_hits, other_hits))
        ranked.sort(key=lambda entry: entry[:3])
        items = []
        for *_, job, title_hits, other_hits in ranked[:limit]:
            item = _job_item(job)
            item["raw"]["match"] = {"title": title_hits, "other": other_hits}
            items.append(item)
        return items

    def _read_job(self, *, target: str, timeout: float) -> list:
        try:
            url = normalize_public_http_url(target)
        except ValueError:
            raise ReachError(BAD_INPUT, "target must be a public http(s) URL") from None
        if not host_matches(url, "poslovi.infostud.com"):
            raise ReachError(BAD_INPUT, "Expected a poslovi.infostud.com job URL")
        if "/posao/" not in url:
            raise ReachError(
                BAD_INPUT,
                "Expected a full job URL (.../posao/<slug>/<company>/<id>); "
                "run search first to get one.",
            )
        data = _next_data(_fetch_page(url, timeout))
        job = _find_job_detail(data)
        if not job:
            raise ReachError(UPSTREAM_BROKEN, f"Job page has no parsable record: {url}")
        wanted = None
        match = re.search(r"/(\d+)/?$", url)
        if match:
            wanted = match.group(1)
        if wanted and str(job.get("id")) != wanted:
            raise ReachError(NOT_FOUND, f"Job {wanted} not found on that page: {url}")
        return [_job_item(job, full=True)]