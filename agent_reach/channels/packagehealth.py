# -*- coding: utf-8 -*-
"""Known vulnerabilities in open-source packages, from OSV.dev (no key).

``POST https://api.osv.dev/v1/query`` with a package (and optionally a version)
returns the advisories that affect it (GitHub Security Advisories, PyPA, Go,
RustSec, ...); ``GET /v1/vulns/<id>`` returns one advisory. OSV answers ``{}``
both for a package with no known advisory and for a name it does not know, so
an empty result is not proof that a package is safe. robots.txt: api.osv.dev
has none (404), checked 2026-12-18. deps.dev (versions, licences) and PyPI's JSON
API were considered and left out: their robots.txt disallows them.
"""

import json
import re
from typing import Dict, List, Optional
from urllib.parse import quote, urlsplit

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

_API = "https://api.osv.dev/v1"
_OSV_PAGE = "https://osv.dev/vulnerability/{}"
_UA = "Mozilla/5.0 (compatible; agent-reach)"
_MAX_BYTES = 16 * 1024 * 1024
_MAX_PAGES = 5
_SNIPPET = 600
_MAX_REFERENCES = 20
_ID_RE = re.compile(r"^[A-Za-z][A-Za-z0-9]*-[A-Za-z0-9._:-]+$")
_PATH_RE = re.compile(r"^/vulnerability/([A-Za-z][A-Za-z0-9]*-[A-Za-z0-9._:-]+)/?$")
#: OSV ecosystem names, plus the words people use for them.
_ECOSYSTEMS: Dict[str, str] = {
    "pypi": "PyPI", "pip": "PyPI", "python": "PyPI",
    "npm": "npm", "node": "npm", "js": "npm", "javascript": "npm",
    "go": "Go", "golang": "Go",
    "crates.io": "crates.io", "cargo": "crates.io", "rust": "crates.io", "crates": "crates.io",
    "maven": "Maven", "java": "Maven",
    "nuget": "NuGet", "dotnet": "NuGet", ".net": "NuGet",
    "rubygems": "RubyGems", "gem": "RubyGems", "ruby": "RubyGems",
    "packagist": "Packagist", "composer": "Packagist", "php": "Packagist",
    "pub": "Pub", "dart": "Pub",
    "hex": "Hex", "elixir": "Hex", "erlang": "Hex",
    "hackage": "Hackage", "haskell": "Hackage",
    "cran": "CRAN", "r": "CRAN",
    "swifturl": "SwiftURL", "swift": "SwiftURL",
}
_ECOSYSTEM_HELP = "PyPI, npm, Go, crates.io, Maven, NuGet, RubyGems, Packagist, Pub, Hex, Hackage, CRAN"


def _request(method: str, url: str, timeout: float, body: Optional[dict] = None) -> dict:
    budget = max(1.0, min(float(timeout), 30.0))
    headers = {"User-Agent": _UA, "Accept": "application/json"}
    try:
        resp = requests.request(method, url, headers=headers, json=body, timeout=budget)
    except requests.Timeout as exc:
        raise ReachError(TIMEOUT, "OSV did not answer in time") from exc
    except requests.RequestException as exc:
        raise ReachError(UPSTREAM_BROKEN, f"network error: {exc}") from exc
    if resp.status_code == 404:
        raise ReachError(NOT_FOUND, "OSV has no such advisory",
                         hint="Check the id (GHSA-..., CVE-..., PYSEC-...) or search with vulns.")
    if resp.status_code == 429:
        raise ReachError(RATE_LIMITED, "HTTP 429 from OSV")
    if resp.status_code == 400:
        raise ReachError(BAD_INPUT, f"OSV rejected the query: {resp.text[:200]}")
    if resp.status_code >= 400:
        raise ReachError(UPSTREAM_BROKEN, f"HTTP {resp.status_code} from OSV")
    if len(resp.content) > _MAX_BYTES:
        raise ReachError(UPSTREAM_BROKEN, f"response exceeds {_MAX_BYTES} bytes")
    try:
        data = json.loads(resp.content.decode("utf-8", errors="replace"))
    except json.JSONDecodeError:
        raise ReachError(UPSTREAM_BROKEN, "OSV answered with invalid JSON") from None
    if not isinstance(data, dict):
        raise ReachError(UPSTREAM_BROKEN, "OSV answered with an unexpected payload")
    return data


def _ecosystem(value: str) -> str:
    text = str(value or "").strip()
    if text in _ECOSYSTEMS.values():
        return text
    mapped = _ECOSYSTEMS.get(text.lower())
    if not mapped:
        raise ReachError(BAD_INPUT, f"unknown ecosystem '{text}'; use one of: {_ECOSYSTEM_HELP}")
    return mapped


def _same_package(name: str, other: str, ecosystem: str) -> bool:
    if ecosystem == "PyPI":  # PEP 503: case, '-', '_' and '.' do not matter
        return re.sub(r"[-_.]+", "-", name).lower() == re.sub(r"[-_.]+", "-", other).lower()
    return name.lower() == other.lower() if ecosystem in ("npm", "NuGet") else name == other


def _fixed_versions(vuln: dict, package: Optional[str] = None,
                    ecosystem: Optional[str] = None) -> List[str]:
    """Versions that fix the advisory, for one package or for all affected packages."""
    fixed: List[str] = []
    for affected in vuln.get("affected") or []:
        if not isinstance(affected, dict):
            continue
        pkg = affected.get("package") or {}
        if package and ecosystem and not (
                pkg.get("ecosystem") == ecosystem
                and _same_package(str(pkg.get("name") or ""), package, ecosystem)):
            continue
        for rng in affected.get("ranges") or []:
            for event in (rng or {}).get("events") or []:
                version = (event or {}).get("fixed")
                if version and version not in fixed and rng.get("type") != "GIT":
                    fixed.append(str(version))
    return fixed


def _severity(vuln: dict) -> Optional[str]:
    label = (vuln.get("database_specific") or {}).get("severity")
    vectors = [str(s.get("score")) for s in vuln.get("severity") or []
               if isinstance(s, dict) and s.get("score")]
    parts = [str(label)] if label else []
    if vectors:
        parts.append(f"({vectors[0]})" if parts else vectors[0])
    return " ".join(parts) or None


def _title(vuln: dict) -> str:
    summary = " ".join(str(vuln.get("summary") or "").split())
    return f"{vuln.get('id')}: {summary}" if summary else str(vuln.get("id"))


def _aliases(vuln: dict) -> List[str]:
    return [str(alias) for alias in vuln.get("aliases") or [] if alias]


def _merge_aliases(vulns: List[dict]) -> List[dict]:
    """One record per advisory: databases publish the same issue under several ids
    (GHSA-..., PYSEC-..., CVE-...) that list each other as aliases. The GitHub record
    is kept first because it carries a summary and a severity label."""
    def rank(vuln: dict) -> int:
        return 0 if str(vuln.get("id")).startswith("GHSA-") else 1

    seen: set = set()
    kept: List[dict] = []
    for vuln in sorted(vulns, key=rank):
        keys = {str(vuln.get("id")), *_aliases(vuln)}
        if keys & seen:
            continue
        seen |= keys
        kept.append(vuln)
    return kept


def _vuln_id(target: str) -> str:
    text = str(target or "").strip()
    if _ID_RE.match(text):
        return text
    try:
        url = normalize_public_http_url(text)
    except ValueError:
        raise ReachError(BAD_INPUT, "target must be an OSV advisory id or osv.dev URL") from None
    if not host_matches(url, "osv.dev"):
        raise ReachError(BAD_INPUT, "Expected an osv.dev/vulnerability/<id> URL")
    match = _PATH_RE.match(urlsplit(url).path)
    if not match:
        raise ReachError(BAD_INPUT, "Expected an osv.dev/vulnerability/<id> URL")
    return match.group(1)


class PackagehealthChannel(Channel):
    name = "packagehealth"
    description = (
        "Known vulnerabilities in open-source packages (OSV.dev): advisories for a package or "
        "one version, with the versions that fix them; PyPI, npm, Go, crates.io, Maven and more"
    )

    level = "default"
    actions = (
        Action(
            "vulns",
            "Advisories that affect a package (or one version of it), newest first, with fixes",
            (
                Param("package", "package name, e.g. requests, lodash, github.com/gin-gonic/gin"),
                Param("version", "only advisories that affect this version", required=False),
                Param("ecosystem", f"default PyPI; one of {_ECOSYSTEM_HELP}", required=False,
                      default="PyPI"),
                Param("limit", "max advisories (default 20)", required=False, type=int,
                      default=20),
            ),
            (("osv-api", "_vulns"),),
            live_test={"package": "requests", "version": "2.19.0", "limit": 3},
        ),
        Action(
            "read",
            "One advisory: details, affected packages with fixed versions, references",
            (Param("target", "advisory id (GHSA-..., CVE-..., PYSEC-...) or osv.dev URL"),),
            (("osv-api", "_read"),),
        ),
    )

    def can_handle(self, url: str) -> bool:
        if not host_matches(url, "osv.dev"):
            return False
        try:
            return bool(_PATH_RE.match(urlsplit(url).path))
        except ValueError:
            return False

    def _vulns(self, *, package: str, version: Optional[str], ecosystem: str, limit: int,
               timeout: float) -> list:
        name = str(package or "").strip()
        if not name:
            raise ReachError(BAD_INPUT, "package is required")
        system = _ecosystem(ecosystem)
        query: dict = {"package": {"name": name, "ecosystem": system}}
        if version:
            query["version"] = str(version).strip()
        vulns: List[dict] = []
        for _ in range(_MAX_PAGES):
            data = _request("POST", f"{_API}/query", timeout, query)
            vulns += [v for v in data.get("vulns") or [] if isinstance(v, dict) and v.get("id")]
            token = data.get("next_page_token")
            if not token or len(_merge_aliases(vulns)) >= limit:
                break
            query["page_token"] = token
        vulns = _merge_aliases(vulns)
        vulns.sort(key=lambda v: str(v.get("published") or v.get("modified") or ""), reverse=True)
        items = []
        for vuln in vulns[:limit]:
            fixed = _fixed_versions(vuln, name, system)
            severity = _severity(vuln)
            details = " ".join(str(vuln.get("details") or "").split())
            if len(details) > _SNIPPET:
                details = details[:_SNIPPET].rstrip() + "…"
            facts = []
            if severity:
                facts.append(f"Severity: {severity}")
            facts.append(f"Fixed in: {', '.join(fixed)}" if fixed else "Fixed in: no fixed version listed")
            if _aliases(vuln):
                facts.append(f"Aliases: {', '.join(_aliases(vuln))}")
            items.append(make_item(
                title=_title(vuln),
                url=_OSV_PAGE.format(quote(str(vuln["id"]))),
                published_at=vuln.get("published") or vuln.get("modified"),
                text="\n".join(facts) + (f"\n\n{details}" if details else ""),
                raw={"source": "osv", "id": vuln["id"], "aliases": _aliases(vuln),
                     "package": name, "ecosystem": system, "version": query.get("version"),
                     "fixed": fixed, "severity": severity,
                     "cwe_ids": (vuln.get("database_specific") or {}).get("cwe_ids") or [],
                     "modified": vuln.get("modified")},
            ))
        return items

    def _read(self, *, target: str, timeout: float) -> list:
        vuln_id = _vuln_id(target)
        vuln = _request("GET", f"{_API}/vulns/{quote(vuln_id)}", timeout)
        if not vuln.get("id"):
            raise ReachError(UPSTREAM_BROKEN, "OSV returned no advisory record")
        affected_lines, affected_raw = [], []
        for affected in vuln.get("affected") or []:
            pkg = (affected or {}).get("package") or {}
            if not pkg.get("name"):
                continue
            fixed = _fixed_versions({"affected": [affected]})
            affected_raw.append({"name": pkg.get("name"), "ecosystem": pkg.get("ecosystem"),
                                 "fixed": fixed})
            affected_lines.append(f"- {pkg.get('ecosystem')} {pkg.get('name')}: fixed in "
                                  f"{', '.join(fixed) if fixed else 'no fixed version listed'}")
        references = [str(ref.get("url")) for ref in vuln.get("references") or []
                      if isinstance(ref, dict) and ref.get("url")][:_MAX_REFERENCES]
        sections = [str(vuln.get("details") or "").strip()]
        severity = _severity(vuln)
        if severity:
            sections.append(f"Severity: {severity}")
        if _aliases(vuln):
            sections.append(f"Aliases: {', '.join(_aliases(vuln))}")
        if affected_lines:
            sections.append("Affected:\n" + "\n".join(affected_lines))
        if references:
            sections.append("References:\n" + "\n".join(f"- {url}" for url in references))
        return [make_item(
            title=_title(vuln),
            url=_OSV_PAGE.format(quote(str(vuln["id"]))),
            published_at=vuln.get("published") or vuln.get("modified"),
            text="\n\n".join(part for part in sections if part) or None,
            raw={"source": "osv", "id": vuln["id"], "aliases": _aliases(vuln),
                 "severity": severity, "affected": affected_raw, "references": references,
                 "cwe_ids": (vuln.get("database_specific") or {}).get("cwe_ids") or [],
                 "modified": vuln.get("modified"), "withdrawn": vuln.get("withdrawn")},
        )]
