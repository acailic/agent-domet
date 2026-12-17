# -*- coding: utf-8 -*-
"""Tests for the ``joberty`` channel (backend.joberty.com JSON API).

Tests stub ``joberty._fetch_json`` with fixtures modelled on real API
output and verify slug/URL building, item shaping, filter wiring and
error mapping offline.
"""

from unittest.mock import patch

import pytest

from agent_reach.channels import joberty as jb
from agent_reach.channels.joberty import JobertyChannel
from agent_reach.runtime.dispatch import run_action
from agent_reach.runtime.result import BAD_INPUT, NOT_FOUND, UPSTREAM_BROKEN, ReachError

JOB = {
    "id": 84006,
    "type": "PREMIUM",
    "domains": ["Cyber security"],
    "expirationDate": 1799967600000,
    "companyId": 406,
    "companyName": "Logifuture RS doo",
    "logo": "iVBORw0KGgo=",
    "technologies": ["DevOps", "SIEM"],
    "seniority": "Intermediate",
    "cities": ["Belgrade (Serbia)", "Kragujevac (Serbia)"],
    "website": "www.logifuture.com",
    "companyRate": 4.0,
    "jobTitle": "Information Security Engineer",
    "companyUrlName": "logifuture-rs-doo",
}

DETAIL = {
    "saved": False,
    "applied": False,
    "text": "<h3>Description</h3>\r\n<p>We are looking for an Information Security Engineer.</p>",
    "domains": ["Cyber security"],
    "industry": "Gaming",
    "technologies": ["DevOps", "SIEM"],
    "seniority": "Intermediate",
    "applyUrl": "https://apply.workable.com/logifuture/j/11B066C8BC",
    "id": 84006,
    "type": "PREMIUM",
    "expirationDate": 1799967600000,
    "companyId": 406,
    "companyName": "Logifuture RS doo",
    "logo": "iVBORw0KGgo=",
    "cities": ["Belgrade (Serbia)", "Kragujevac (Serbia)"],
    "website": "www.logifuture.com",
    "companyRate": 4.0,
    "jobTitle": "Information Security Engineer",
    "companyUrlName": "logifuture-rs-doo",
}

JOB_URL = "https://www.joberty.com/sr/job/logifuture-rs-doo/information-security-engineer/84006"


# --- can_handle ---


def test_can_handle_matches_joberty_hosts():
    ch = JobertyChannel()
    assert ch.can_handle(JOB_URL) is True
    assert ch.can_handle("https://joberty.com/sr/IT-jobs") is True
    for url in ["https://example.com", "https://joberty.com.evil.test/", ""]:
        assert ch.can_handle(url) is False, url


# --- helpers ---


@pytest.mark.parametrize(
    "title, expected",
    [
        ("Information Security Engineer", "information-security-engineer"),
        ("Software Python Engineer (GPU Cloud)", "software-python-engineer-(gpu-cloud)"),
        ("Full Stack Mobile Developer (Java & React Native)", "full-stack-mobile-developer-(java-&-react-native)"),
        ("Data Analyst (Fabric) - Mid/ Senior", "data-analyst-(fabric)---mid--senior"),
        ("Specijalist računovodstvenih projekata", "specijalist-računovodstvenih-projekata"),
        ("C# Developer", "c-developer"),
    ],
)
def test_job_slug(title, expected):
    assert jb._job_slug(title) == expected


def test_job_url():
    assert jb._job_url(JOB) == JOB_URL


def test_ms_to_iso():
    assert jb._ms_to_iso(1799967600000) == "2027-01-14"
    assert jb._ms_to_iso(None) is None
    assert jb._ms_to_iso("abc") is None
    assert jb._ms_to_iso(0) is None


def test_html_to_text():
    text = jb._html_to_text(DETAIL["text"])
    assert "We are looking for an Information Security Engineer." in text
    assert "<" not in text


# --- list item ---


def test_list_item_shape():
    item = jb._list_item(JOB)
    assert item["title"] == "Information Security Engineer"
    assert item["url"] == JOB_URL
    assert "Logifuture RS doo" in item["text"]
    assert "Belgrade (Serbia)" in item["text"]
    assert "Intermediate" in item["text"]
    raw = item["raw"]
    assert raw["id"] == 84006
    assert raw["expires"] == "2027-01-14"
    assert raw["technologies"] == ["DevOps", "SIEM"]


# --- search / latest ---


def test_search_via_dispatcher():
    payload = {"totalPage": 1, "totalElements": 1, "items": [JOB]}
    with patch.object(jb, "_fetch_json", return_value=payload) as fetch:
        out = run_action(JobertyChannel(), "search", {"query": "devops", "limit": 5})
    assert out["ok"] is True
    assert out["backend"] == "api-json"
    assert len(out["items"]) == 1
    called = fetch.call_args.args[0]
    assert "search=devops" in called
    assert "pageSize=5" in called
    assert "sort=created" in called


def test_search_encodes_remote_location():
    payload = {"totalPage": 1, "totalElements": 1, "items": [JOB]}
    with patch.object(jb, "_fetch_json", return_value=payload) as fetch:
        run_action(
            JobertyChannel(),
            "search",
            {"query": "engineer", "limit": 5, "location": "Remote (Serbia)"},
        )
    called = fetch.call_args.args[0]
    assert "location=Remote+%28Serbia%29" in called


def test_latest_builds_filter_query():
    payload = {"totalPage": 1, "totalElements": 1, "items": [JOB]}
    with patch.object(jb, "_fetch_json", return_value=payload) as fetch:
        out = run_action(
            JobertyChannel(),
            "latest",
            {"limit": 3, "domain": "DevOps", "seniority": "Senior", "days": "7D"},
        )
    assert out["ok"] is True
    called = fetch.call_args.args[0]
    assert "domains=DevOps" in called
    assert "seniority=Senior" in called
    assert "days=7D" in called


def test_search_rejects_empty_query():
    out = run_action(JobertyChannel(), "search", {"query": ""})
    assert out["ok"] is False
    assert out["error"]["code"] == BAD_INPUT


def test_search_rejects_bad_days():
    out = run_action(JobertyChannel(), "latest", {"limit": 3, "days": "9D"})
    assert out["ok"] is False
    assert out["error"]["code"] == BAD_INPUT


def test_empty_results_raise_not_found():
    with patch.object(jb, "_fetch_json", return_value={"totalPage": 0, "totalElements": 0, "items": []}):
        with pytest.raises(ReachError) as exc:
            JobertyChannel()._search(query="ferrari", limit=5, timeout=20)
    assert exc.value.code == NOT_FOUND


def test_malformed_response_raises_upstream_broken():
    with patch.object(jb, "_fetch_json", return_value={"error": "nope"}):
        with pytest.raises(ReachError) as exc:
            JobertyChannel()._latest(limit=5, timeout=20)
    assert exc.value.code == UPSTREAM_BROKEN


# --- read ---


def test_read_job_returns_full_description():
    with patch.object(jb, "_fetch_json", return_value=DETAIL) as fetch:
        items = JobertyChannel()._read_job(target=JOB_URL, timeout=20)
    assert fetch.call_args.args[0] == f"{jb._API}/84006"
    item = items[0]
    assert item["title"] == "Information Security Engineer"
    assert "We are looking for an Information Security Engineer." in item["text"]
    assert "Apply: https://apply.workable.com/logifuture/j/11B066C8BC" in item["text"]
    assert "Valid until: 2027-01-14" in item["text"]
    raw = item["raw"]
    assert raw["apply_url"] == "https://apply.workable.com/logifuture/j/11B066C8BC"
    assert raw["seniority"] == "Intermediate"


def test_read_job_rejects_foreign_hosts():
    with patch.object(jb, "_fetch_json") as fetch:
        with pytest.raises(ReachError) as exc:
            JobertyChannel()._read_job(target="https://example.com/sr/job/x/y/1", timeout=20)
    assert exc.value.code == BAD_INPUT
    fetch.assert_not_called()


def test_read_job_rejects_url_without_id():
    with pytest.raises(ReachError) as exc:
        JobertyChannel()._read_job(target="https://www.joberty.com/sr/IT-jobs", timeout=20)
    assert exc.value.code == BAD_INPUT


def test_read_job_via_dispatcher():
    with patch.object(jb, "_fetch_json", return_value=DETAIL):
        out = run_action(JobertyChannel(), "read", {"target": JOB_URL})
    assert out["ok"] is True
    assert out["backend"] == "api-json"
    assert len(out["items"]) == 1