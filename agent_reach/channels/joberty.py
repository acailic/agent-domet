# -*- coding: utf-8 -*-
"""Joberty (joberty.com) — Serbian IT job board.

The site is a React SPA, but its data comes from a public JSON API on
``backend.joberty.com`` (no auth, robots.txt allows everything):

- ``/api/v1/jobs?page=N&pageSize=M&sort=created`` with optional filters
  ``search``, ``location``, ``domains``, ``technologies``, ``seniority``,
  ``days`` (comma-separated for multi-values). ``location=Remote (Serbia)``
  gives remote jobs for Serbian candidates.
- ``/api/v1/jobs/<id>`` adds the HTML description (``text``) and the
  external ``applyUrl``.

Canonical job URLs are ``/sr/job/<companyUrlName>/<slug(jobTitle)>/<id>``
where the slug only replaces ``#``, whitespace, ``/`` and ``\\`` with ``-``
and lowercases (verified against the site's own bundle and rendered links).
"""

import html as html_lib
import json
import re
from datetime import datetime, timezone
from typing import Optional
from urllib.parse import urlencode, urlsplit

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
_API = "https://backend.joberty.com/api/v1/jobs"
_SITE = "https://www.joberty.com"
_MAX_BYTES = 5 * 1024 * 1024

_TAG_RE = re.compile(r"<[^>]+>")
_BLOCK_END_RE = re.compile(r"</(p|div|h[1-6]|li|tr|ul|ol)>", re.I)
_BR_RE = re.compile(r"<br\s*/?>", re.I)
_INVISIBLE_RE = re.compile(r"[\u200b\u200c\u200d\u2060\ufeff]")

#: Filter values the site's own UI offers (from /api/v1/jobs/filters-all).
_DAYS_VALUES = ("1D", "3D", "7D", "15D")


def _fetch_json(url: str, timeout: float):
    budget = max(1.0, min(float(timeout), 30.0))
    headers = {"User-Agent": _UA, "Origin": _SITE, "Referer": _SITE + "/"}
    try:
        resp = requests.get(url, headers=headers, timeout=budget)
    except requests.Timeout as exc:
        raise ReachError(TIMEOUT, f"{url} did not answer in time") from exc
    except requests.RequestException as exc:
        raise ReachError(UPSTREAM_BROKEN, f"network error: {exc}") from exc
    if resp.status_code == 404:
        raise ReachError(NOT_FOUND, f"HTTP 404: {url}")
    if resp.status_code == 429:
        raise ReachError(RATE_LIMITED, "HTTP 429 from backend.joberty.com")
    if resp.status_code >= 400:
        raise ReachError(UPSTREAM_BROKEN, f"HTTP {resp.status_code}: {url}")
    if len(resp.content) > _MAX_BYTES:
        raise ReachError(UPSTREAM_BROKEN, f"response from {url} exceeds {_MAX_BYTES} bytes")
    try:
        return json.loads(resp.text)
    except json.JSONDecodeError as exc:
        raise ReachError(UPSTREAM_BROKEN, f"response is not valid JSON: {exc}") from None


def _job_slug(title: str) -> str:
    """The site's own slug function (verified against its JS bundle)."""
    title = title.replace("#", "")
    title = re.sub(r"\s+", "-", title)
    title = title.replace("/", "-").replace("\\", "-")
    return title.lower()


def _job_url(job: dict) -> str:
    return (
        f"{_SITE}/sr/job/{job.get('companyUrlName') or 'company'}"
        f"/{_job_slug(str(job.get('jobTitle') or ''))}/{job.get('id')}"
    )


def _ms_to_iso(value):
    """Epoch milliseconds → ISO date (YYYY-MM-DD), or None."""
    try:
        seconds = int(value) // 1000
    except (TypeError, ValueError):
        return None
    if seconds <= 0:
        return None
    return datetime.fromtimestamp(seconds, timezone.utc).strftime("%Y-%m-%d")


def _html_to_text(value) -> str:
    text = _BLOCK_END_RE.sub("\n", str(value or ""))
    text = _BR_RE.sub("\n", text)
    text = _TAG_RE.sub("", text)
    text = html_lib.unescape(text)
    text = _INVISIBLE_RE.sub("", text)
    text = re.sub(r"[ \t]+", " ", text)
    return re.sub(r"\n\s*\n+", "\n\n", text).strip()


def _flat_list(value) -> str:
    if isinstance(value, list):
        return ", ".join(str(v) for v in value if v)
    return str(value) if value else ""


def _list_item(job: dict) -> dict:
    parts = [p for p in (
        job.get("companyName"),
        _flat_list(job.get("cities")),
        job.get("seniority"),
        _flat_list(job.get("domains")),
    ) if p]
    text = " | ".join(parts) or None
    expires = _ms_to_iso(job.get("expirationDate"))
    return make_item(
        title=job.get("jobTitle") or None,
        url=_job_url(job),
        text=text,
        raw={
            "source": "joberty",
            "id": job.get("id"),
            "type": job.get("type"),
            "company": job.get("companyName"),
            "cities": job.get("cities"),
            "seniority": job.get("seniority"),
            "domains": job.get("domains"),
            "technologies": job.get("technologies"),
            "website": job.get("website"),
            "expires": expires,
        },
    )


class JobertyChannel(Channel):
    name = "joberty"
    description = "Joberty — IT poslovi u Srbiji (backend.joberty.com JSON API): pretraga, filteri, remote, čitanje oglasa"

    level = "default"
    actions = (
        Action(
            "search",
            "Search IT jobs by keyword (title, description, technologies)",
            (
                Param("query", "keywords, e.g. devops, java, react"),
                Param("limit", "max listings", required=False, type=int, default=10),
                Param("location", "city filter, e.g. 'Belgrade (Serbia)' or 'Remote (Serbia)'", required=False),
                Param("domain", "domain filter, e.g. DevOps, Backend, QA, Cyber security", required=False),
                Param("seniority", "one of: Internship, Junior, Intermediate, Senior", required=False),
                Param("days", "posting age filter: 1D | 3D | 7D | 15D", required=False),
            ),
            (("api-json", "_search"),),
            live_test={"query": "devops", "limit": 3},
            timeout=45,
        ),
        Action(
            "latest",
            "Newest IT job listings, optionally filtered",
            (
                Param("limit", "max listings", required=False, type=int, default=10),
                Param("location", "city filter, e.g. 'Belgrade (Serbia)' or 'Remote (Serbia)'", required=False),
                Param("domain", "domain filter, e.g. DevOps, Backend, QA", required=False),
                Param("seniority", "one of: Internship, Junior, Intermediate, Senior", required=False),
                Param("days", "posting age filter: 1D | 3D | 7D | 15D", required=False),
            ),
            (("api-json", "_latest"),),
            live_test={"limit": 3},
            timeout=45,
        ),
        Action(
            "read",
            "Read one job listing: full description, seniority, cities, apply link",
            (Param("target", "job URL as returned by search/latest (joberty.com/sr/job/...)"),),
            (("api-json", "_read_job"),),
            live_test={"target": "https://www.joberty.com/sr/job/logifuture-rs-doo/information-security-engineer/84006"},
            timeout=45,
        ),
    )

    def can_handle(self, url: str) -> bool:
        return host_matches(url, "joberty.com")

    # ------------------------------------------------------------------ #
    # Unified entry backends
    # ------------------------------------------------------------------ #

    def _query(self, *, limit: int, search: Optional[str] = None,
               location: Optional[str] = None, domain: Optional[str] = None,
               seniority: Optional[str] = None, days: Optional[str] = None) -> str:
        if days and str(days) not in _DAYS_VALUES:
            raise ReachError(BAD_INPUT, f"days must be one of: {', '.join(_DAYS_VALUES)}")
        params = [("page", "0"), ("pageSize", str(max(1, min(int(limit), 100)))), ("sort", "created")]
        if search:
            params.append(("search", str(search)))
        if location:
            params.append(("location", str(location)))
        if domain:
            params.append(("domains", str(domain)))
        if seniority:
            params.append(("seniority", str(seniority)))
        if days:
            params.append(("days", str(days)))
        return f"{_API}?{urlencode(params)}"

    def _collect(self, url: str, limit: int, timeout: float) -> list:
        data = _fetch_json(url, timeout)
        items_data = data.get("items") if isinstance(data, dict) else None
        if not isinstance(items_data, list):
            raise ReachError(UPSTREAM_BROKEN, "Joberty response has no items list")
        items = [_list_item(j) for j in items_data if isinstance(j, dict) and j.get("jobTitle")]
        if not items:
            raise ReachError(NOT_FOUND, f"No Joberty results at {url}")
        return items[: max(1, limit)]

    def _search(self, *, query: str, limit: int, timeout: float,
                location: Optional[str] = None, domain: Optional[str] = None,
                seniority: Optional[str] = None, days: Optional[str] = None) -> list:
        if not query or not query.strip():
            raise ReachError(BAD_INPUT, "query must not be empty")
        url = self._query(limit=limit, search=query.strip(), location=location,
                          domain=domain, seniority=seniority, days=days)
        return self._collect(url, limit, timeout)

    def _latest(self, *, limit: int, timeout: float, location: Optional[str] = None,
                domain: Optional[str] = None, seniority: Optional[str] = None,
                days: Optional[str] = None) -> list:
        url = self._query(limit=limit, location=location, domain=domain,
                          seniority=seniority, days=days)
        return self._collect(url, limit, timeout)

    def _read_job(self, *, target: str, timeout: float) -> list:
        try:
            url = normalize_public_http_url(target)
        except ValueError:
            raise ReachError(BAD_INPUT, "target must be a public http(s) URL") from None
        if not host_matches(url, "joberty.com"):
            raise ReachError(BAD_INPUT, "Expected a joberty.com job URL")
        match = re.search(r"/(\d+)/?$", urlsplit(url).path)
        if not match:
            raise ReachError(
                BAD_INPUT,
                "Expected a full job URL (joberty.com/sr/job/<company>/<slug>/<id>); "
                "run search first to get one.",
            )
        job_id = match.group(1)
        data = _fetch_json(f"{_API}/{job_id}", timeout)
        if not isinstance(data, dict) or not data.get("jobTitle"):
            raise ReachError(NOT_FOUND, f"Job {job_id} not found on Joberty")
        description = _html_to_text(data.get("text"))
        expires = _ms_to_iso(data.get("expirationDate"))
        parts = [p for p in (
            data.get("companyName"),
            _flat_list(data.get("cities")),
            data.get("seniority"),
            _flat_list(data.get("domains")),
            _flat_list(data.get("technologies")),
        ) if p]
        header = " | ".join(parts)
        if expires:
            header = f"{header} | Valid until: {expires}" if header else f"Valid until: {expires}"
        body = description
        text = "\n\n".join(p for p in (header, body) if p) or None
        apply_url = data.get("applyUrl")
        if apply_url:
            text = f"{text}\n\nApply: {apply_url}" if text else f"Apply: {apply_url}"
        return [
            make_item(
                title=data.get("jobTitle"),
                url=url,
                text=text,
                raw={
                    "source": "joberty",
                    "id": data.get("id"),
                    "type": data.get("type"),
                    "company": data.get("companyName"),
                    "cities": data.get("cities"),
                    "seniority": data.get("seniority"),
                    "domains": data.get("domains"),
                    "technologies": data.get("technologies"),
                    "website": data.get("website"),
                    "apply_url": apply_url,
                    "expires": expires,
                },
            )
        ]