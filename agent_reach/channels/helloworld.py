# -*- coding: utf-8 -*-
"""HelloWorld.rs — Serbian IT job board that publishes salary data.

Public pages only, no login, no API keys (robots.txt checked 2026-12: the
/admin/, /auth/ and company-review submission paths are disallowed and never
touched here):

- ``/oglasi-za-posao/`` lists the newest jobs, server-rendered; job URLs are
  ``/posao/<title-slug>/<company-slug>/<id>``.
- ``/oglasi-za-posao/<tag>`` filters by technology tag; a query that matches
  no tag page falls back to Exa scoped to helloworld.rs.
- Job pages carry a JSON-LD ``JobPosting`` (title, company, dates, remote
  flag) plus the full description as visible text.
- ``/plate/<role-slug>`` pages embed wage statistics (min/mean/median/max,
  95% CI, sample size, EUR) in ``searchCriteriaResult`` — this is the salary
  data the site publishes, exposed here as the ``wage`` action.
"""

import json
import re

from agent_reach.runtime.result import (
    BAD_INPUT,
    NOT_FOUND,
    UPSTREAM_BROKEN,
    ReachError,
    make_item,
)
from agent_reach.utils.url import host_matches, normalize_public_http_url

from .base import Action, Channel, Param
from .infostud import _slugify
from .news import _fetch

_HOST = "helloworld.rs"
_BASE = "https://www.helloworld.rs"
_JOBS = _BASE + "/oglasi-za-posao/"
_PLATE = _BASE + "/plate/"

_JOB_HREF_RE = re.compile(r'href="(/posao/[^"/?#]+/[^"/?#]+/(\d+)[^"]*)"')
_LDJSON_RE = re.compile(r'<script type="application/ld\+json">(.*?)</script>', re.S)
#: Serbian posting dates render as "25.11.2026." (trailing dot, no word bound).
_DATE_RE = re.compile(r"\d{1,2}\.\d{1,2}\.\d{4}\.")
#: Visible-text body markers: everything after the posting-date line up to the
#: first footer block is the job description.
_FOOTER_MARKERS = ("recaptcha", "koristi kolačiće", "kontaktiraj nas", "budi obavešten")


def _slug_to_title(slug: str):
    title = (slug or "").replace("-", " ").strip()
    return title or None


def _parse_jobs(html: str, limit: int) -> list:
    """Job links from a server-rendered listing page, deduplicated by id."""
    items, seen = [], set()
    for match in _JOB_HREF_RE.finditer(html):
        path, job_id = match.group(1), match.group(2)
        if job_id in seen:
            continue
        seen.add(job_id)
        segments = path.split("/")  # ['', 'posao', title-slug, company-slug, id]
        title = _slug_to_title(segments[2])
        company = _slug_to_title(segments[3])
        items.append(
            make_item(
                title=title,
                url=f"{_BASE}/posao/{segments[2]}/{segments[3]}/{job_id}",
                text=company,
                raw={"source": "helloworld-listing", "id": job_id, "company": company},
            )
        )
        if len(items) >= limit:
            break
    return items


def _jsonld_job(html: str):
    for match in _LDJSON_RE.finditer(html):
        try:
            data = json.loads(match.group(1))
        except ValueError:
            continue
        nodes = data.get("@graph", [data]) if isinstance(data, dict) else data
        for node in nodes if isinstance(nodes, list) else []:
            if isinstance(node, dict) and str(node.get("@type") or "") == "JobPosting":
                return node
    return None


def _job_body_text(html: str) -> str:
    """Visible lines between the posting date and the first footer marker."""
    body = re.sub(r"<(script|style).*?</\1>", " ", html, flags=re.S)
    lines = [ln.strip() for ln in re.sub(r"<[^>]+>", "\n", body).splitlines() if ln.strip()]
    start = None
    for index, line in enumerate(lines):
        if _DATE_RE.search(line):
            start = index + 1
            break
    if start is None:
        return ""
    out = []
    for line in lines[start:]:
        if any(marker in line.casefold() for marker in _FOOTER_MARKERS):
            break
        if line != "&nbsp;":
            out.append(line)
    return "\n".join(out).strip()


class HelloWorldChannel(Channel):
    name = "helloworld"
    description = (
        "HelloWorld.rs — IT poslovi u Srbiji sa podacima o platama: pretraga, "
        "najnoviji oglasi, čitanje oglasa i wage statistika po poziciji"
    )

    level = "default"
    actions = (
        Action(
            "search",
            "Search IT jobs by technology tag; falls back to scoped web search",
            (
                Param("query", "keywords or technology, e.g. python, devops, react"),
                Param("limit", "max listings", required=False, type=int, default=10),
            ),
            (("site+exa", "_search"),),
            live_test={"query": "python", "limit": 3},
            timeout=45,
        ),
        Action(
            "latest",
            "Newest IT job listings (site default order)",
            (Param("limit", "max listings", required=False, type=int, default=10),),
            (("site", "_latest"),),
            live_test={"limit": 3},
            timeout=45,
        ),
        Action(
            "read",
            "Read one job: company, posted date, remote flag and full description",
            (Param("target", "job URL as returned by search/latest (helloworld.rs/posao/...)"),),
            (("site", "_read_job"),),
            live_test={"target": "https://www.helloworld.rs/posao/Conversational-AI-Engineer/CREATEQ/768844"},
            timeout=45,
        ),
        Action(
            "wage",
            "Published salary statistics for a role (EUR): min, mean, median, max, 95% CI, sample size",
            (Param("role", "role name, e.g. 'senior backend developer'"),),
            (("site", "_wage"),),
            live_test={"role": "senior backend developer"},
            timeout=45,
        ),
    )

    def can_handle(self, url: str) -> bool:
        return host_matches(url, _HOST)

    # ------------------------------------------------------------------ #
    # Unified entry backends
    # ------------------------------------------------------------------ #

    def _search(self, *, query: str, limit: int, timeout: float) -> list:
        if not query or not query.strip():
            raise ReachError(BAD_INPUT, "query must not be empty")
        slug = _slugify(query)
        items = []
        if slug:
            try:
                items = _parse_jobs(_fetch(f"{_JOBS}{slug}", timeout), limit)
            except ReachError:
                items = []
        if not items:
            items = self._search_exa(query.strip(), limit, timeout)
        if not items:
            raise ReachError(NOT_FOUND, f"No HelloWorld.rs jobs for: {query}")
        return items[:limit]

    @staticmethod
    def _search_exa(query: str, limit: int, timeout: float) -> list:
        from .web import _exa_call, _parse_exa_text

        objective = (
            "Only pages from helloworld.rs (HelloWorld.rs IT job board, Serbia) "
            "should rank first. Exclude other job boards and non-job pages."
        )
        text = _exa_call(
            "web_search_exa",
            {"query": f"{query} helloworld.rs posao", "objective": objective,
             "numResults": max(limit * 2, 10)},
            timeout,
        )
        return [
            item
            for item in _parse_exa_text(text)
            if host_matches(str(item.get("url") or ""), _HOST)
        ][:limit]

    def _latest(self, *, limit: int, timeout: float) -> list:
        items = _parse_jobs(_fetch(_JOBS, timeout), limit)
        if not items:
            raise ReachError(UPSTREAM_BROKEN, "No job links on the HelloWorld.rs listing page")
        return items

    def _read_job(self, *, target: str, timeout: float) -> list:
        try:
            url = normalize_public_http_url(target)
        except ValueError:
            raise ReachError(BAD_INPUT, "target must be a public http(s) URL") from None
        if not host_matches(url, _HOST) or "/posao/" not in url:
            raise ReachError(BAD_INPUT, "Expected a helloworld.rs/posao/... job URL")
        html = _fetch(url, timeout)
        job = _jsonld_job(html) or {}
        segments = url.split("/posao/", 1)[-1].split("/")
        company = _slug_to_title(segments[1]) if len(segments) > 1 else None
        title = str(job.get("title") or "").strip() or company
        organization = job.get("hiringOrganization") or {}
        company = str(organization.get("name") or "").strip() or company
        posted = str(job.get("datePosted") or "").strip() or None
        expires = str(job.get("validThrough") or "").strip() or None
        remote = str(job.get("jobLocationType") or "").upper() == "TELECOMMUTE"
        body = _job_body_text(html)
        header = " | ".join(p for p in (
            company,
            f"Posted: {posted}" if posted else None,
            f"Valid through: {expires}" if expires else None,
            "Remote: yes" if remote else None,
        ) if p)
        text = "\n\n".join(p for p in (header, body) if p) or None
        return [
            make_item(
                title=title or None,
                url=url,
                published_at=posted,
                text=text,
                raw={
                    "source": "helloworld-job",
                    "id": segments[-1] if segments else None,
                    "company": company,
                    "remote": remote or None,
                    "valid_through": expires,
                },
            )
        ]

    def _wage(self, *, role: str, timeout: float) -> list:
        if not role or not role.strip():
            raise ReachError(BAD_INPUT, "role must not be empty")
        slug = _slugify(role)
        html = _fetch(f"{_PLATE}{slug}", timeout)
        marker = re.search(r'"searchCriteriaResult"\s*:\s*', html)
        if not marker:
            raise ReachError(
                UPSTREAM_BROKEN,
                f"No wage data block on the HelloWorld.rs plate page for '{role}'",
            )
        try:
            results, _ = json.JSONDecoder().raw_decode(html, marker.end())
        except ValueError:
            raise ReachError(UPSTREAM_BROKEN, "Wage data on the plate page is not valid JSON") from None
        if not isinstance(results, list) or not results or not isinstance(results[0], dict):
            raise ReachError(NOT_FOUND, f"No wage data for role: {role}")
        row = results[0]
        title = str(row.get("title") or "").strip() or _slug_to_title(role)
        stats = {
            key: row.get(key)
            for key in ("minWage", "meanWage", "medianWage", "maxWage",
                        "clt95low", "clt95high", "sampleSize")
        }
        text = (
            f"Median {stats['medianWage']} € · min {stats['minWage']} € · "
            f"max {stats['maxWage']} € · mean {stats['meanWage']} € "
            f"(sample {stats['sampleSize']}, 95% CI {stats['clt95low']}–{stats['clt95high']} €)"
        )
        return [
            make_item(
                title=f"Wages: {title}",
                url=f"{_PLATE}{slug}",
                text=text,
                raw={"source": "helloworld-wages", "role": role, **stats},
            )
        ]