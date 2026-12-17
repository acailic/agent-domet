# -*- coding: utf-8 -*-
"""Poslovi.infostud.com — Serbian job listings (Infostud).

Search and job pages are server-rendered Next.js: results live in the
``__NEXT_DATA__`` JSON. Keyword search uses the site's own slug URLs
(``/oglasi-za-posao-<query-slug>?scope=full``), which are public paths the
robots.txt allows; job details live under ``/posao/<slug>/<company>/<id>``.
No API keys, no login, no GraphQL needed.
"""

import html as html_lib
import json
import re
import unicodedata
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
    """Search query → the site's own path slug (verified against the site)."""
    text = unicodedata.normalize("NFKD", query)
    text = "".join(c for c in text if not unicodedata.combining(c))
    text = text.replace("đ", "dj").replace("Đ", "Dj")
    text = re.sub(r"[^a-zA-Z0-9]+", "-", text).strip("-").lower()
    return text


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
        items = [_job_item(job) for job in jobs["primary"] if isinstance(job, dict)]
        items = [item for item in items if item.get("title")]
        if not items:
            raise ReachError(NOT_FOUND, f"No Poslovi.infostud results for: {query}")
        return items[:limit]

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