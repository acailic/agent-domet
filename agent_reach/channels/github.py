# -*- coding: utf-8 -*-
"""GitHub — repositories, code, issues and PRs via gh CLI, falling back to the REST API."""

from __future__ import annotations

import html
import json
import os
import re
import urllib.error
from typing import Optional
from urllib.parse import urlencode

from agent_reach.runtime.result import (
    BAD_INPUT,
    NEED_SETUP,
    NOT_FOUND,
    RATE_LIMITED,
    UPSTREAM_BROKEN,
    ReachError,
    make_item,
)
from agent_reach.runtime.run import CommandFailed, http_request, run_cmd

from .base import Action, Channel, Param

_API = "https://api.github.com"
_TARGET_RE = re.compile(
    r"^(?:https?://(?:www\.)?github\.com/)?([\w.-]+)/([\w.-]+?)(?:\.git)?"
    r"(?:/(?:issues|pull)/(\d+))?/?(?:[?#].*)?$"
)
_README_MAX_CHARS = 50_000
#: Code search returns highlighted fragments only with this Accept header.
_CODE_ACCEPT = "application/vnd.github.text-match+json"
#: Code search has no anonymous access and a bucket of its own: 10 requests per
#: minute, separate from the core limit (checked 2026-12-21).
_CODE_NEEDS_AUTH = "GitHub code search needs a login: gh, or a token for the REST API"
_CODE_LIMIT = "GitHub code search allows 10 requests per minute; wait a minute before retrying"
_CODE_HINT = ("Ask the user to run `gh auth login` or set GH_TOKEN; never log in for them. "
              "Repository and issue reads keep working without a login.")
_EM_RE = re.compile(r"</?em>")
_FRAGMENT_MAX_CHARS = 500

_GH_READ_ONLY_ENV = {
    # gh 2.92 creates ~/.local/state/gh/device-id even for `--version` unless
    # telemetry is disabled. These are documented gh environment controls.
    "GH_TELEMETRY": "false",
    "DO_NOT_TRACK": "true",
    "GH_NO_UPDATE_NOTIFIER": "1",
    "GH_NO_EXTENSION_UPDATE_NOTIFIER": "1",
}


def _parse_target(target: str):
    """owner/repo, a repo link, or an issue/PR link → (owner, repo, number|None)."""
    m = _TARGET_RE.match(str(target).strip())
    if not m:
        raise ReachError(BAD_INPUT, "target must be owner/repo or a github.com repo/issue/PR link")
    owner, repo, number = m.groups()
    # Dot-only segments are never valid names. Without this check,
    # "../zen" builds "/repos/../zen", which the API normalises to "/zen".
    if owner.strip(".") == "" or repo.strip(".") == "":
        raise ReachError(BAD_INPUT, "target owner and repo cannot consist only of dots")
    return owner, repo, int(number) if number else None


def _gh_get(path: str, timeout: float, accept: str = "application/vnd.github+json") -> bytes:
    try:
        out = run_cmd(
            ["gh", "api", "-H", f"Accept: {accept}", path],
            timeout=timeout,
            env=_GH_READ_ONLY_ENV,
        )
    except CommandFailed as exc:
        err = exc.stderr.lower()
        if "http 404" in err or "not found" in err:
            raise ReachError(NOT_FOUND, exc.message) from None
        if "gh auth login" in err or "authentication" in err:
            raise ReachError(NEED_SETUP, "gh has no usable credentials; try the public GitHub API") from None
        if "rate limit" in err:
            raise ReachError(RATE_LIMITED, exc.message) from None
        raise
    return out.encode("utf-8")


def _api_get(path: str, timeout: float, accept: str = "application/vnd.github+json") -> bytes:
    headers = {"Accept": accept, "User-Agent": "agent-reach"}
    token = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
    if not token:
        from agent_reach.config import Config

        token = Config(read_only=True).get("github_token")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    try:
        return http_request(f"{_API}{path}", timeout=timeout, headers=headers)
    except urllib.error.HTTPError as exc:
        if exc.code == 404:
            raise ReachError(NOT_FOUND, "GitHub API returned HTTP 404") from None
        if exc.code == 429 or (exc.code == 403 and (
            exc.headers.get("X-RateLimit-Remaining") == "0" or exc.headers.get("Retry-After")
        )):
            raise ReachError(RATE_LIMITED, "GitHub API rate limit (60/hour without a token)") from None
        if exc.code == 403:
            raise ReachError(UPSTREAM_BROKEN, "GitHub API denied this request (HTTP 403); no rate-limit evidence") from None
        raise


def _gh_code_get(path: str, timeout: float) -> bytes:
    """Code search through gh: a rejected login is a setup problem, the limit is the search's own."""
    try:
        return _gh_get(path, timeout, accept=_CODE_ACCEPT)
    except CommandFailed as exc:
        if "http 401" in exc.stderr.lower():
            raise ReachError(NEED_SETUP, _CODE_NEEDS_AUTH, hint=_CODE_HINT) from None
        raise
    except ReachError as exc:
        # A logged-out gh and a rejected token are the same thing for code search.
        if exc.code == NEED_SETUP:
            raise ReachError(NEED_SETUP, _CODE_NEEDS_AUTH, hint=_CODE_HINT) from None
        if exc.code == RATE_LIMITED:
            raise ReachError(RATE_LIMITED, _CODE_LIMIT) from None
        raise


def _api_code_get(path: str, timeout: float) -> bytes:
    """Code search through the REST API: 401 means no token, not a broken upstream."""
    try:
        return _api_get(path, timeout, accept=_CODE_ACCEPT)
    except urllib.error.HTTPError as exc:
        if exc.code == 401:
            raise ReachError(NEED_SETUP, _CODE_NEEDS_AUTH, hint=_CODE_HINT) from None
        raise
    except ReachError as exc:
        if exc.code == RATE_LIMITED:
            raise ReachError(RATE_LIMITED, _CODE_LIMIT) from None
        raise


def _code_item(hit: dict) -> dict:
    """One file hit: where it is, plus the highlighted fragments as plain text."""
    repository = hit.get("repository") or {}
    full_name = repository.get("full_name")
    path = str(hit.get("path") or "")
    fragments = []
    for match in hit.get("text_matches") or []:
        if not isinstance(match, dict):
            continue
        fragment = " ".join(html.unescape(_EM_RE.sub("", str(match.get("fragment") or ""))).split())
        if fragment:
            fragments.append(fragment[:_FRAGMENT_MAX_CHARS])
    return make_item(
        title=f"{full_name}: {path}" if full_name else path or hit.get("name"),
        url=hit.get("html_url"),
        author=(repository.get("owner") or {}).get("login"),
        text="\n…\n".join(fragments) or None,
        raw={
            "repository": full_name,
            "path": path,
            "sha": hit.get("sha"),
            "score": hit.get("score"),
            "matches": len(fragments),
        },
    )


def _repo_item(repo: dict, readme: str | None = None) -> dict:
    return make_item(
        title=repo.get("full_name"),
        url=repo.get("html_url"),
        author=(repo.get("owner") or {}).get("login"),
        published_at=repo.get("created_at"),
        text=readme or repo.get("description"),
        raw={
            k: repo.get(k)
            for k in ("description", "stargazers_count", "forks_count", "language",
                      "topics", "pushed_at", "open_issues_count", "archived")
        }
        | {"license": (repo.get("license") or {}).get("spdx_id")},
    )


class GitHubChannel(Channel):
    name = "github"
    description = "GitHub repositories and code"

    level = "default"
    actions = (
        Action(
            "search",
            "Search repositories",
            (
                Param("query", "what to search for"),
                Param("limit", "max results", required=False, type=int, default=5),
            ),
            (("gh", "_gh_search"), ("github-api", "_api_search")),
            live_test={"query": "yt-dlp", "limit": 2},
        ),
        Action(
            "code",
            "Search code (needs a login: gh or a token; 10 requests per minute)",
            (
                Param("query", "text to find in files, e.g. AsyncClient timeout"),
                Param("lang", "language, e.g. Python, Go, Jupyter Notebook", required=False),
                Param("repo", "owner/repo to search in", required=False),
                Param("limit", "max results (default 10)", required=False, type=int, default=10),
            ),
            (("gh", "_gh_code"), ("github-api", "_api_code")),
            live_test={"query": "AsyncClient", "repo": "encode/httpx", "limit": 3},
        ),
        Action(
            "read",
            "Read a repository (with README) or an issue / PR (with comments)",
            (Param("target", "owner/repo, or a repo / issue / PR link"),),
            (("gh", "_gh_read"), ("github-api", "_api_read")),
            live_test={"target": "yt-dlp/yt-dlp"},
        ),
    )

    def can_handle(self, url: str) -> bool:
        from agent_reach.utils.url import host_matches

        return host_matches(url, "github.com")

    # ── unified entry backends ──

    @staticmethod
    def _search(get, query: str, limit: int, timeout: float) -> list:
        path = "/search/repositories?" + urlencode({"q": query, "per_page": limit})
        data = json.loads(get(path, timeout))
        return [_repo_item(r) for r in data.get("items", [])[:limit]]

    @staticmethod
    def _read(get, target: str, timeout: float) -> list:
        owner, repo, number = _parse_target(target)
        if number is None:
            info = json.loads(get(f"/repos/{owner}/{repo}", timeout / 2))
            try:
                readme = get(f"/repos/{owner}/{repo}/readme", timeout / 2, "application/vnd.github.raw")
                readme_text = readme.decode("utf-8", errors="replace")[:_README_MAX_CHARS]
            except ReachError as exc:
                if exc.code != NOT_FOUND:
                    raise
                readme_text = None
            return [_repo_item(info, readme_text)]
        issue = json.loads(get(f"/repos/{owner}/{repo}/issues/{number}", timeout / 2))
        comments = json.loads(get(f"/repos/{owner}/{repo}/issues/{number}/comments?per_page=50", timeout / 2))
        parts = [issue.get("body") or ""]
        for c in comments:
            parts.append(f"\n@{(c.get('user') or {}).get('login', '')}: {c.get('body') or ''}")
        return [
            make_item(
                title=issue.get("title"),
                url=issue.get("html_url"),
                author=(issue.get("user") or {}).get("login"),
                published_at=issue.get("created_at"),
                text="\n".join(parts).strip(),
                raw={
                    "state": issue.get("state"),
                    "labels": [lb.get("name") for lb in issue.get("labels", [])],
                    "comments": issue.get("comments"),
                    "is_pull_request": "pull_request" in issue,
                },
            )
        ]

    def _gh_search(self, *, query: str, limit: int, timeout: float) -> list:
        return self._search(_gh_get, query, limit, timeout)

    def _api_search(self, *, query: str, limit: int, timeout: float) -> list:
        return self._search(_api_get, query, limit, timeout)

    @staticmethod
    def _code(get, query: str, lang: Optional[str], repo: Optional[str], limit: int,
              timeout: float) -> list:
        text = str(query or "").strip()
        if not text:
            raise ReachError(BAD_INPUT, "query is required")
        terms = [text]
        if repo:
            owner, name, number = _parse_target(repo)
            if number is not None:
                raise ReachError(BAD_INPUT, "repo must be owner/repo")
            terms.append(f"repo:{owner}/{name}")
        language = str(lang or "").strip()
        if language:
            terms.append(f'language:"{language}"' if " " in language else f"language:{language}")
        search = " ".join(terms)
        path = "/search/code?" + urlencode({"q": search, "per_page": min(int(limit), 100)})
        hits = json.loads(get(path, timeout)).get("items")
        if not isinstance(hits, list):
            raise ReachError(UPSTREAM_BROKEN, "GitHub code search returned no items list")
        items = [_code_item(hit) for hit in hits if isinstance(hit, dict)]
        if not items:
            raise ReachError(NOT_FOUND, f"No GitHub code results for: {search}",
                             hint="Code search matches text in files; try fewer keywords, or "
                                  "drop --lang or --repo.")
        return items[:limit]

    def _gh_code(self, *, query: str, lang: Optional[str], repo: Optional[str], limit: int,
                 timeout: float) -> list:
        return self._code(_gh_code_get, query, lang, repo, limit, timeout)

    def _api_code(self, *, query: str, lang: Optional[str], repo: Optional[str], limit: int,
                  timeout: float) -> list:
        return self._code(_api_code_get, query, lang, repo, limit, timeout)

    def _gh_read(self, *, target: str, timeout: float) -> list:
        return self._read(_gh_get, target, timeout)

    def _api_read(self, *, target: str, timeout: float) -> list:
        return self._read(_api_get, target, timeout)
