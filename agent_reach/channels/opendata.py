# -*- coding: utf-8 -*-
"""data.gov.rs — the Serbian open data portal (Portal otvorenih podataka).

The portal runs uData; its public JSON API needs no key:
``/api/1/datasets/?q=<query>&page_size=N`` searches, ``/api/1/datasets/<slug>/``
returns one dataset with its resources (CSV, XLSX, JSON... download links).
Its search indexes the Cyrillic text, so a Latin query finds nothing
(``budžet`` → 0, ``буџет`` → 167); ``search`` also runs the Cyrillic form of a
Latin query and merges both. robots.txt: none (the path serves the home page),
checked 2026-12-18.
"""

import json
import re
from concurrent.futures import ThreadPoolExecutor
from typing import List, Optional
from urllib.parse import quote, urlencode, urlsplit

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
from agent_reach.utils.text import cyrillic_to_latin, latin_to_cyrillic
from agent_reach.utils.url import host_matches, normalize_public_http_url

from .base import Action, Channel, Param

_API = "https://data.gov.rs/api/1"
_UA = "Mozilla/5.0 (compatible; agent-reach)"
_MAX_BYTES = 8 * 1024 * 1024
_MAX_PAGE_SIZE = 50
_MAX_RESOURCES = 100
_SNIPPET = 500
_LATIN_RE = re.compile(r"[A-Za-zČčĆćĐđŠšŽž]")
_SLUG_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]*$")
_DATASET_PATH_RE = re.compile(r"/datasets/([A-Za-z0-9][A-Za-z0-9_-]*)/?$")
_NOT_FOUND_HINT = (
    "data.gov.rs indexes Cyrillic text: write the query with diacritics (budžet) or in "
    "Cyrillic (буџет); one or two key words work best."
)


def _fetch(url: str, timeout: float) -> str:
    budget = max(1.0, min(float(timeout), 30.0))
    try:
        resp = requests.get(url, headers={"User-Agent": _UA, "Accept": "application/json"},
                            timeout=budget)
    except requests.Timeout as exc:
        raise ReachError(TIMEOUT, "data.gov.rs did not answer in time") from exc
    except requests.RequestException as exc:
        raise ReachError(UPSTREAM_BROKEN, f"network error: {exc}") from exc
    if resp.status_code == 404:
        raise ReachError(NOT_FOUND, f"HTTP 404: {url}")
    if resp.status_code == 429:
        raise ReachError(RATE_LIMITED, "HTTP 429 from data.gov.rs")
    if resp.status_code >= 400:
        raise ReachError(UPSTREAM_BROKEN, f"HTTP {resp.status_code}: {url}")
    if len(resp.content) > _MAX_BYTES:
        raise ReachError(UPSTREAM_BROKEN, f"response exceeds {_MAX_BYTES} bytes")
    return resp.content.decode("utf-8", errors="replace")


def _json(text: str) -> dict:
    try:
        data = json.loads(text)
    except json.JSONDecodeError:
        raise ReachError(UPSTREAM_BROKEN, "data.gov.rs answered with invalid JSON") from None
    if not isinstance(data, dict):
        raise ReachError(UPSTREAM_BROKEN, "data.gov.rs answered with an unexpected payload")
    return data


def _queries(query: str) -> List[str]:
    """The query as typed, plus its Cyrillic form when it has Latin letters;
    the Cyrillic form goes first because most of the portal is Cyrillic."""
    if not _LATIN_RE.search(query):
        return [query]
    cyrillic = latin_to_cyrillic(query)
    return [cyrillic, query] if cyrillic != query else [query]


def _formats(dataset: dict) -> List[str]:
    return sorted({str(res.get("format") or "").lower() for res in dataset.get("resources") or []
                   if isinstance(res, dict) and res.get("format")})


def _organization(dataset: dict) -> Optional[str]:
    org = dataset.get("organization")
    if isinstance(org, dict):
        return org.get("name")
    owner = dataset.get("owner")
    if isinstance(owner, dict):
        return " ".join(str(owner.get(k) or "") for k in ("first_name", "last_name")).strip() or None
    return None


def _dataset_raw(dataset: dict) -> dict:
    title = str(dataset.get("title") or "").strip()
    return {
        "source": "data-gov-rs",
        "id": dataset.get("id"),
        "slug": dataset.get("slug"),
        "title_latin": cyrillic_to_latin(title),
        "organization": _organization(dataset),
        "formats": _formats(dataset),
        "resources": len(dataset.get("resources") or []),
        "frequency": dataset.get("frequency"),
        "license": dataset.get("license"),
        "last_update": dataset.get("last_update"),
        "tags": dataset.get("tags") or [],
    }


def _dataset_url(dataset: dict) -> Optional[str]:
    return dataset.get("page") or (
        f"https://data.gov.rs/sr/datasets/{dataset['slug']}/" if dataset.get("slug") else None)


def _slug_from_target(target: str) -> str:
    text = str(target or "").strip()
    if _SLUG_RE.match(text):
        return text
    try:
        url = normalize_public_http_url(text)
    except ValueError:
        raise ReachError(BAD_INPUT, "target must be a data.gov.rs dataset URL or slug") from None
    if not host_matches(url, "data.gov.rs"):
        raise ReachError(BAD_INPUT, "Expected a data.gov.rs dataset URL")
    match = _DATASET_PATH_RE.search(urlsplit(url).path)
    if not match:
        raise ReachError(BAD_INPUT, "Expected a dataset URL (.../datasets/<slug>/); run search first")
    return match.group(1)


class OpendataChannel(Channel):
    name = "opendata"
    description = (
        "Serbian open data portal (data.gov.rs): search datasets in Latin or Cyrillic and list "
        "their downloadable resources (CSV, XLSX, JSON)"
    )

    level = "default"
    actions = (
        Action(
            "search",
            "Search datasets by keyword (a Latin query also runs in Cyrillic)",
            (
                Param("query", "keywords, e.g. budžet, kvalitet vazduha, буџет"),
                Param("limit", "max datasets (default 10)", required=False, type=int, default=10),
            ),
            (("udata-api", "_search"),),
            live_test={"query": "budžet", "limit": 3},
        ),
        Action(
            "read",
            "One dataset: full description, then each resource with its download URL and format",
            (Param("target", "data.gov.rs dataset URL or slug"),),
            (("udata-api", "_read"),),
        ),
    )

    def can_handle(self, url: str) -> bool:
        if not host_matches(url, "data.gov.rs"):
            return False
        try:
            return bool(_DATASET_PATH_RE.search(urlsplit(url).path))
        except ValueError:
            return False

    # -- search --

    def _search(self, *, query: str, limit: int, timeout: float) -> list:
        text = str(query or "").strip()
        if not text:
            raise ReachError(BAD_INPUT, "query is required")
        size = max(1, min(int(limit), _MAX_PAGE_SIZE))

        def load(q: str):
            url = f"{_API}/datasets/?{urlencode({'q': q, 'page_size': size})}"
            try:
                data = _json(_fetch(url, timeout))
            except ReachError as exc:
                return None, exc
            found = data.get("data")
            if not isinstance(found, list):
                return None, ReachError(UPSTREAM_BROKEN, "data.gov.rs search has no data list")
            return found, None

        queries = _queries(text)
        with ThreadPoolExecutor(max_workers=len(queries)) as pool:
            results = list(pool.map(load, queries))
        errors = [error for _, error in results if error is not None]
        if len(errors) == len(results):
            raise errors[0]
        seen, items = set(), []
        for found, _ in results:
            for dataset in found or []:
                if not isinstance(dataset, dict) or dataset.get("id") in seen:
                    continue
                seen.add(dataset.get("id"))
                raw = _dataset_raw(dataset)
                description = " ".join(str(dataset.get("description") or "").split())
                if len(description) > _SNIPPET:
                    description = description[:_SNIPPET].rstrip() + "…"
                header = " | ".join(part for part in (raw["organization"],
                                                      ", ".join(raw["formats"])) if part)
                items.append(make_item(
                    title=str(dataset.get("title") or "").strip() or None,
                    url=_dataset_url(dataset),
                    published_at=dataset.get("last_modified"),
                    text="\n\n".join(part for part in (header, description) if part) or None,
                    raw=raw,
                ))
        if not items:
            raise ReachError(NOT_FOUND, f"No data.gov.rs datasets for: {text}", hint=_NOT_FOUND_HINT)
        return items[:limit]

    # -- read --

    def _read(self, *, target: str, timeout: float) -> list:
        slug = _slug_from_target(target)
        dataset = _json(_fetch(f"{_API}/datasets/{quote(slug)}/", timeout))
        if not dataset.get("id"):
            raise ReachError(UPSTREAM_BROKEN, "data.gov.rs returned no dataset record")
        raw = _dataset_raw(dataset)
        items = [make_item(
            title=str(dataset.get("title") or "").strip() or None,
            url=_dataset_url(dataset),
            published_at=dataset.get("last_modified"),
            text=str(dataset.get("description") or "").strip() or None,
            raw={**raw, "kind": "dataset"},
        )]
        for resource in (dataset.get("resources") or [])[:_MAX_RESOURCES]:
            if not isinstance(resource, dict) or not resource.get("url"):
                continue
            items.append(make_item(
                title=str(resource.get("title") or "").strip() or None,
                url=resource.get("url"),
                published_at=resource.get("last_modified"),
                text=str(resource.get("description") or "").strip() or None,
                raw={"source": "data-gov-rs", "kind": "resource", "dataset": raw["slug"],
                     "format": str(resource.get("format") or "").lower() or None,
                     "filesize": resource.get("filesize"), "type": resource.get("type"),
                     "mime": resource.get("mime"), "latest": resource.get("latest")},
            ))
        return items
