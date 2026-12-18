# -*- coding: utf-8 -*-
"""Dedicated tests for the ``packagehealth`` channel (OSV.dev).

Fixtures copy the OSV API shapes from 2026-12-18; ``_request`` is stubbed. The live
smoke test is ``agent-reach check packagehealth --text``.
"""

from unittest.mock import patch

import pytest

from agent_reach.channels import packagehealth
from agent_reach.channels.packagehealth import PackagehealthChannel
from agent_reach.runtime.dispatch import run_action
from agent_reach.runtime.result import BAD_INPUT, NOT_FOUND, ReachError


def _vuln(vid, *, aliases=(), summary=None, published="2025-06-09T19:06:08Z", fixed="2.32.4",
          name="requests", ecosystem="PyPI", label="MODERATE"):
    vuln = {
        "id": vid, "aliases": list(aliases), "published": published,
        "modified": "2026-10-19T20:00:04Z", "details": "Requests may leak .netrc credentials. " * 30,
        "severity": [{"type": "CVSS_V3", "score": "CVSS:3.1/AV:N/AC:H/PR:N/UI:R/S:U/C:H/I:N/A:N"}],
        "affected": [
            {"package": {"name": name, "ecosystem": ecosystem},
             "ranges": [{"type": "ECOSYSTEM", "events": [{"introduced": "0"}, {"fixed": fixed}]},
                        {"type": "GIT", "events": [{"introduced": "0"}, {"fixed": "96ba401c"}]}]},
            {"package": {"name": "other", "ecosystem": "npm"},
             "ranges": [{"type": "SEMVER", "events": [{"fixed": "9.9.9"}]}]},
        ],
        "references": [{"type": "WEB", "url": "https://github.com/psf/requests/pull/6965"},
                       {"type": "PACKAGE", "url": "https://pypi.org/project/requests"}],
    }
    if summary:
        vuln["summary"] = summary
    if label:
        vuln["database_specific"] = {"severity": label, "cwe_ids": ["CWE-522"]}
    return vuln


GHSA = _vuln("GHSA-9hjg-9r4m-mvj7", aliases=("CVE-2024-47081", "PYSEC-2026-1872"),
             summary="Requests vulnerable to .netrc credentials leak via malicious URLs")
PYSEC = _vuln("PYSEC-2026-1872", aliases=("CVE-2024-47081", "GHSA-9hjg-9r4m-mvj7"),
              published="2026-07-07T16:02:54Z", label=None)
OLDER = _vuln("GHSA-x84v-xcm2-53pg", aliases=("CVE-2018-18074",), summary="Insufficiently "
              "Protected Credentials in Requests", published="2018-10-29T19:06:59Z", fixed="2.20.0",
              label="HIGH")


def _osv(*pages, vuln=None):
    calls = []

    def fake(method, url, timeout, body=None):
        calls.append((method, url, dict(body or {})))
        if method == "GET":
            if vuln is None:
                raise ReachError(NOT_FOUND, "OSV has no such advisory")
            return vuln
        return pages[min(len(calls) - 1, len(pages) - 1)]

    return fake, calls


def test_vulns_merges_aliases_sorts_newest_first_and_lists_fixes():
    fake, calls = _osv({"vulns": [PYSEC, OLDER, GHSA]})
    with patch.object(packagehealth, "_request", fake):
        items = PackagehealthChannel()._vulns(package="requests", version="2.19.0",
                                              ecosystem="pip", limit=20, timeout=5)
    assert calls == [("POST", "https://api.osv.dev/v1/query",
                      {"package": {"name": "requests", "ecosystem": "PyPI"}, "version": "2.19.0"})]
    assert [i["raw"]["id"] for i in items] == ["GHSA-9hjg-9r4m-mvj7", "GHSA-x84v-xcm2-53pg"]
    first = items[0]
    assert first["title"] == ("GHSA-9hjg-9r4m-mvj7: Requests vulnerable to .netrc credentials "
                              "leak via malicious URLs")
    assert first["url"] == "https://osv.dev/vulnerability/GHSA-9hjg-9r4m-mvj7"
    assert first["raw"]["fixed"] == ["2.32.4"], "only this package, no git commits"
    assert first["text"].startswith(
        "Severity: MODERATE (CVSS:3.1/AV:N/AC:H/PR:N/UI:R/S:U/C:H/I:N/A:N)\n"
        "Fixed in: 2.32.4\nAliases: CVE-2024-47081, PYSEC-2026-1872\n\n")
    assert first["text"].endswith("…")
    assert first["raw"]["cwe_ids"] == ["CWE-522"]


def test_vulns_follows_page_tokens_and_honours_the_limit():
    fake, calls = _osv({"vulns": [GHSA], "next_page_token": "t1"}, {"vulns": [OLDER]})
    with patch.object(packagehealth, "_request", fake):
        items = PackagehealthChannel()._vulns(package="requests", version=None, ecosystem="PyPI",
                                              limit=5, timeout=5)
    assert len(calls) == 2 and calls[1][2]["page_token"] == "t1"
    assert "version" not in calls[0][2]
    assert len(items) == 2
    fake, calls = _osv({"vulns": [GHSA, OLDER], "next_page_token": "t1"})
    with patch.object(packagehealth, "_request", fake):
        assert len(PackagehealthChannel()._vulns(package="requests", version=None,
                                                 ecosystem="PyPI", limit=1, timeout=5)) == 1
    assert len(calls) == 1


def test_no_known_advisory_is_an_empty_success():
    fake, _ = _osv({})
    with patch.object(packagehealth, "_request", fake):
        out = run_action(PackagehealthChannel(), "vulns", {"package": "requests",
                                                           "version": "2.33.1"})
    assert out["ok"] is True and out["items"] == []


@pytest.mark.parametrize("ecosystem, expected", [
    ("npm", "npm"), ("NODE", "npm"), ("crates.io", "crates.io"), ("rust", "crates.io"),
    ("go", "Go"), ("Maven", "Maven"), ("composer", "Packagist"),
])
def test_ecosystem_names_and_aliases(ecosystem, expected):
    fake, calls = _osv({})
    with patch.object(packagehealth, "_request", fake):
        PackagehealthChannel()._vulns(package="x", version=None, ecosystem=ecosystem, limit=3,
                                      timeout=5)
    assert calls[0][2]["package"]["ecosystem"] == expected


def test_unknown_ecosystem_and_empty_package_are_bad_input():
    with pytest.raises(ReachError) as exc:
        PackagehealthChannel()._vulns(package="x", version=None, ecosystem="cobol", limit=3,
                                      timeout=5)
    assert exc.value.code == BAD_INPUT and "PyPI, npm" in exc.value.message
    with pytest.raises(ReachError) as empty:
        PackagehealthChannel()._vulns(package=" ", version=None, ecosystem="PyPI", limit=3,
                                      timeout=5)
    assert empty.value.code == BAD_INPUT


def test_pypi_names_match_case_and_separators():
    vuln = _vuln("GHSA-1", name="Django_Filter")
    fake, _ = _osv({"vulns": [vuln]})
    with patch.object(packagehealth, "_request", fake):
        items = PackagehealthChannel()._vulns(package="django-filter", version=None,
                                              ecosystem="PyPI", limit=3, timeout=5)
    assert items[0]["raw"]["fixed"] == ["2.32.4"]


def test_read_shows_details_affected_packages_and_references():
    fake, calls = _osv(vuln=GHSA)
    with patch.object(packagehealth, "_request", fake):
        items = PackagehealthChannel()._read(
            target="https://osv.dev/vulnerability/GHSA-9hjg-9r4m-mvj7", timeout=5)
    assert calls == [("GET", "https://api.osv.dev/v1/vulns/GHSA-9hjg-9r4m-mvj7", {})]
    text = items[0]["text"]
    assert "Affected:\n- PyPI requests: fixed in 2.32.4\n- npm other: fixed in 9.9.9" in text
    assert "References:\n- https://github.com/psf/requests/pull/6965" in text
    assert items[0]["raw"]["affected"][0] == {"name": "requests", "ecosystem": "PyPI",
                                              "fixed": ["2.32.4"]}


@pytest.mark.parametrize("target", ["CVE-2024-47081", "PYSEC-2026-1872", "GHSA-9hjg-9r4m-mvj7"])
def test_read_accepts_bare_ids(target):
    fake, calls = _osv(vuln=GHSA)
    with patch.object(packagehealth, "_request", fake):
        PackagehealthChannel()._read(target=target, timeout=5)
    assert calls[0][1].endswith("/vulns/" + target)


@pytest.mark.parametrize("target", ["https://example.com/vulnerability/GHSA-1",
                                    "https://osv.dev/list?q=requests", "requests"])
def test_read_rejects_other_targets(target):
    with pytest.raises(ReachError) as exc:
        PackagehealthChannel()._read(target=target, timeout=5)
    assert exc.value.code == BAD_INPUT


def test_can_handle_only_advisory_pages():
    channel = PackagehealthChannel()
    assert channel.can_handle("https://osv.dev/vulnerability/GHSA-9hjg-9r4m-mvj7")
    assert not channel.can_handle("https://osv.dev/list")
    assert not channel.can_handle("https://example.com/vulnerability/GHSA-1")


def test_dispatcher_envelope_and_defaults():
    fake, calls = _osv({"vulns": [GHSA]})
    with patch.object(packagehealth, "_request", fake):
        out = run_action(PackagehealthChannel(), "vulns", {"package": "requests"})
    assert out["ok"] is True and out["backend"] == "osv-api"
    assert calls[0][2]["package"]["ecosystem"] == "PyPI"
