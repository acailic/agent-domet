# -*- coding: utf-8 -*-
"""Tests for the ``helloworld`` channel (HelloWorld.rs IT jobs + wage data).

All tests stub the network layer (``helloworld._fetch`` / ``web._exa_call``)
so shaping logic runs offline; the live smoke test is
``agent-reach check helloworld --text``.
"""

from unittest.mock import patch

import pytest

from agent_reach.channels import helloworld as hw_mod
from agent_reach.channels.helloworld import HelloWorldChannel
from agent_reach.runtime.dispatch import run_action
from agent_reach.runtime.result import BAD_INPUT, NOT_FOUND, UPSTREAM_BROKEN, ReachError

LISTING_SAMPLE = """
<html><body>
<a href="/posao/Conversational-AI-Engineer/CREATEQ/768844?disable_saved_search=1&amp;ilist=11">x</a>
<a href="/posao/Conversational-AI-Engineer/CREATEQ/768844">duplikat</a>
<a href="/posao/Agentic-AI-Engineer-Global-Sea-Logistics/KuehneNagel-d.o.o/771434?ilist=12">y</a>
<a href="/oglasi-za-posao/python">nav</a>
</body></html>"""


def test_can_handle_matches_helloworld_hosts():
    ch = HelloWorldChannel()
    for url in [
        "https://www.helloworld.rs/posao/X/Y/1",
        "https://helloworld.rs/oglasi-za-posao/",
        "https://alttab.helloworld.rs/faq",
    ]:
        assert ch.can_handle(url) is True, url
    for url in ["https://example.com", "https://helloworld.rs.evil.test/", ""]:
        assert ch.can_handle(url) is False, url


def test_parse_jobs_dedupes_and_maps_slugs():
    items = hw_mod._parse_jobs(LISTING_SAMPLE, limit=10)
    assert len(items) == 2
    assert items[0]["title"] == "Conversational AI Engineer"
    assert items[0]["url"] == "https://www.helloworld.rs/posao/Conversational-AI-Engineer/CREATEQ/768844"
    assert items[0]["raw"]["company"] == "CREATEQ"
    assert items[1]["title"] == "Agentic AI Engineer Global Sea Logistics"
    assert items[1]["raw"]["company"] == "KuehneNagel d.o.o"


def test_latest_through_dispatcher_respects_limit():
    with patch.object(hw_mod, "_fetch", return_value=LISTING_SAMPLE):
        out = run_action(HelloWorldChannel(), "latest", {"limit": 1})
    assert out["ok"] is True
    assert len(out["items"]) == 1


def test_search_uses_tag_page_first():
    ch = HelloWorldChannel()
    with patch.object(hw_mod, "_fetch", return_value=LISTING_SAMPLE) as fetch:
        items = ch._search(query="conversational ai engineer", limit=5, timeout=10)
    assert len(items) == 2
    assert fetch.call_args.args[0].endswith("/oglasi-za-posao/conversational-ai-engineer")


def test_search_falls_back_to_exa_when_tag_page_fails():
    ch = HelloWorldChannel()
    exa = (
        "Title: DevOps\nURL: https://www.helloworld.rs/posao/DevOps/X/999\nPublished: 2026-12-01\n\n"
        "Title: Tuđi\nURL: https://example.com/x\n"
    )
    with patch.object(hw_mod, "_fetch", side_effect=ReachError(NOT_FOUND, "404")), \
         patch("agent_reach.channels.web._exa_call", return_value=exa):
        items = ch._search(query="kubernetes", limit=5, timeout=10)
    assert [i["url"] for i in items] == ["https://www.helloworld.rs/posao/DevOps/X/999"]


def test_search_raises_when_both_routes_empty():
    ch = HelloWorldChannel()
    with patch.object(hw_mod, "_fetch", return_value="<html></html>"), \
         patch("agent_reach.channels.web._exa_call", return_value="Title: Ništa\nURL: https://example.com/"):
        with pytest.raises(ReachError) as exc:
            ch._search(query="xyzxyz", limit=5, timeout=10)
    assert exc.value.code == NOT_FOUND


JOB_HTML = """
<html><head>
<script type="application/ld+json">{"@context":"http://schema.org/","@type":"JobPosting",
"title":"Conversational AI Engineer",
"description":"Kompanija CREATEQ raspisuje oglas.",
"hiringOrganization":{"@type":"Organization","name":"CREATEQ"},
"datePosted":"2026-11-25","validThrough":"2026-12-26T00:00:00","jobLocationType":"TELECOMMUTE"}</script>
</head><body>
<div>25.11.2026.</div>
<p>Develop, maintain and improve conversational solutions in Cognigy platforms for our clients.</p>
<p>Translate business requirements into a maintainable technical design and explain trade-offs.</p>
<div>This site is protected by reCAPTCHA and the Google Privacy Policy apply.</div>
</body></html>"""


def test_read_job_extracts_jsonld_and_body():
    ch = HelloWorldChannel()
    with patch.object(hw_mod, "_fetch", return_value=JOB_HTML):
        items = ch._read_job(
            target="https://www.helloworld.rs/posao/Conversational-AI-Engineer/CREATEQ/768844",
            timeout=10,
        )
    item = items[0]
    assert item["title"] == "Conversational AI Engineer"
    assert item["published_at"] == "2026-11-25"
    assert item["raw"]["company"] == "CREATEQ"
    assert item["raw"]["remote"] is True
    assert "Posted: 2026-11-25" in item["text"]
    assert "Develop, maintain and improve conversational solutions" in item["text"]
    assert "reCAPTCHA" not in item["text"]


def test_read_job_rejects_foreign_hosts():
    ch = HelloWorldChannel()
    with patch.object(hw_mod, "_fetch") as fetch:
        with pytest.raises(ReachError) as exc:
            ch._read_job(target="https://example.com/posao/X/Y/1", timeout=10)
    assert exc.value.code == BAD_INPUT
    fetch.assert_not_called()


PLATE_HTML = """
<html><body><script>
window.__data = {"searchCriteriaResult":[{"title":"Senior Backend developer","id":49760990,
"minWage":760,"maxWage":4257,"meanWage":2309.88,"medianWage":2229,"sampleSize":36,
"clt95low":2027.99,"clt95high":2591.77,"companyData":null}],"homepage":false};
</script></body></html>"""


def test_wage_extracts_statistics():
    ch = HelloWorldChannel()
    with patch.object(hw_mod, "_fetch", return_value=PLATE_HTML):
        items = ch._wage(role="senior backend developer", timeout=10)
    item = items[0]
    assert item["title"] == "Wages: Senior Backend developer"
    assert item["url"] == "https://www.helloworld.rs/plate/senior-backend-developer"
    assert item["raw"]["medianWage"] == 2229
    assert item["raw"]["sampleSize"] == 36
    assert "2229 €" in item["text"]


def test_wage_raises_without_data_block():
    ch = HelloWorldChannel()
    with patch.object(hw_mod, "_fetch", return_value="<html><body>nema podataka</body></html>"):
        with pytest.raises(ReachError) as exc:
            ch._wage(role="unicorn trainer", timeout=10)
    assert exc.value.code == UPSTREAM_BROKEN