# -*- coding: utf-8 -*-
"""`--new` (runtime/seen.py) and `aividi briefing` (runtime/briefing.py), offline."""

import json
import os
import stat

import pytest

from agent_reach.channels.base import Action, Channel, Param
from agent_reach.runtime import briefing, cli, seen, state
from agent_reach.runtime.presentation import render
from agent_reach.runtime.result import NOT_FOUND, TIMEOUT, ReachError, make_item


def _item(n, **extra):
    return make_item(title=f"Vest {n}", url=f"https://fake.test/{n}", **extra)


class FakeChannel(Channel):
    name = "fake"
    description = "fake"
    level = "default"
    actions = (
        Action("search", "search",
               (Param("query", "q"), Param("limit", "n", required=False, type=int, default=10),
                Param("source", "s", required=False)),
               (("first", "_search"),)),
    )

    def __init__(self):
        self.items = []

    def can_handle(self, url):
        return False

    def _search(self, **kwargs):
        return list(self.items)


@pytest.fixture
def fake(monkeypatch):
    from agent_reach.runtime import update_notice

    channel = FakeChannel()
    monkeypatch.setattr(cli, "unified_channels", lambda: [channel])
    monkeypatch.setattr(update_notice, "notice", lambda: None)
    for name in ("FORCE_COLOR", "CLICOLOR_FORCE", "NO_COLOR"):
        monkeypatch.delenv(name, raising=False)
    return channel


def _run(args, capsys):
    code = cli.main(args)
    return code, json.loads(capsys.readouterr().out)


# --- --new -----------------------------------------------------------------


def test_new_first_run_returns_everything_then_only_new_items(fake, capsys):
    fake.items = [_item(1), _item(2)]
    code, first = _run(["fake", "search", "ai", "--new"], capsys)
    assert code == 0 and [i["title"] for i in first["items"]] == ["Vest 1", "Vest 2"]
    assert first["meta"]["new"] == {"first_run": True, "new": 2, "seen_before": 0}

    fake.items = [_item(3), _item(1), _item(2)]
    code, second = _run(["fake", "search", "ai", "--new"], capsys)
    assert code == 0 and [i["title"] for i in second["items"]] == ["Vest 3"]
    assert second["meta"]["new"] == {"first_run": False, "new": 1, "seen_before": 2}

    code, third = _run(["fake", "search", "ai", "--new"], capsys)
    assert code == 0 and third["ok"] is True and third["items"] == []


def test_new_keys_the_request_but_not_its_limit(fake, capsys):
    fake.items = [_item(1)]
    _run(["fake", "search", "ai", "--new"], capsys)
    _, same = _run(["fake", "search", "ai", "--limit", "5", "--new"], capsys)
    assert same["items"] == [] and same["meta"]["new"]["first_run"] is False
    _, other_query = _run(["fake", "search", "ml", "--new"], capsys)
    assert other_query["meta"]["new"]["first_run"] is True
    _, other_source = _run(["fake", "search", "ai", "--source", "n1", "--new"], capsys)
    assert other_source["meta"]["new"]["first_run"] is True


def test_without_new_nothing_is_recorded_or_filtered(fake, capsys):
    fake.items = [_item(1)]
    _run(["fake", "search", "ai", "--new"], capsys)
    _, plain = _run(["fake", "search", "ai"], capsys)
    assert [i["title"] for i in plain["items"]] == ["Vest 1"] and "new" not in plain["meta"]


def test_new_after_double_dash_is_part_of_the_query(fake, capsys):
    fake.items = [_item(1)]
    _run(["fake", "search", "--", "--new"], capsys)
    assert not seen.ledger_path().exists()


def test_a_failed_run_leaves_the_ledger_alone():
    failed = {"ok": False, "items": [], "meta": {}, "error": {"code": TIMEOUT}}
    assert seen.only_new(failed, "fake", "search", {"query": "ai"}) is failed
    assert not seen.ledger_path().exists()


def test_ledger_is_private_holds_only_hashes_and_is_owned_for_uninstall():
    payload = {"ok": True, "items": [_item(1)], "meta": {}}
    seen.only_new(payload, "fake", "search", {"query": "tajni upit"})
    path = seen.ledger_path()
    text = path.read_text(encoding="utf-8")
    assert "tajni upit" not in text and "fake.test" not in text
    if os.name == "posix":
        assert stat.S_IMODE(path.stat().st_mode) == 0o600
    assert state.owned_path(path)


def test_item_identity_prefers_raw_id_then_url_title_and_date():
    by_id = make_item(title="a", url="https://fake.test/1", raw={"id": 7})
    assert seen.item_id(by_id) == seen.item_id(make_item(title="b", url="https://fake.test/1",
                                                         raw={"id": 7}))
    assert seen.item_id(by_id) != seen.item_id(make_item(title="a", url="https://fake.test/1",
                                                         raw={"id": 8}))
    page = "https://eps.test/Beograd_Dan_1.htm"
    assert seen.item_id(make_item(title="Zvezdara 10-12", url=page)) != seen.item_id(
        make_item(title="Vračar 10-12", url=page))


def test_a_new_outage_on_a_known_page_is_new():
    from agent_reach.channels import struja

    def page(*rows):
        cells = "".join(f"<TR><TD>{m}</TD><TD>08:00 - 12:00</TD><TD>{s}</TD></TR>"
                        for m, s in rows)
        return ("<TABLE><TR><TD>БЕОГРАД - Планирана искључења за датум: 2026-12-24</TD></TR>"
                "<TR><TD>Општина</TD><TD>Време</TD><TD>Улице</TD></TR>" + cells + "</TABLE>")

    url = "https://eps.test/Beograd_Dan_1.htm"
    first = struja._parse_page(page(("Звездара", "БУЛЕВАР: 1")), region="beograd", day=1,
                               url=url)
    seen.only_new({"ok": True, "items": first, "meta": {}}, "struja", "search", {})
    both = struja._parse_page(page(("Звездара", "БУЛЕВАР: 1"), ("Звездара", "УСТАНИЧКА: 5")),
                              region="beograd", day=1, url=url)
    out = seen.only_new({"ok": True, "items": both, "meta": {}}, "struja", "search", {})
    assert [i["text"] for i in out["items"]] == ["УСТАНИЧКА: 5"]


def test_ledger_caps_ids_per_request_and_requests(monkeypatch):
    monkeypatch.setattr(seen, "_MAX_IDS", 3)
    monkeypatch.setattr(seen, "_MAX_REQUESTS", 2)
    seen.only_new({"ok": True, "items": [_item(n) for n in range(5)], "meta": {}},
                  "fake", "search", {"query": "a"})
    for query in ("b", "c"):
        seen.only_new({"ok": True, "items": [_item(9)], "meta": {}},
                      "fake", "search", {"query": query})
    data = json.loads(seen.ledger_path().read_text(encoding="utf-8"))
    assert len(data["requests"]) == 2
    assert all(len(entry["ids"]) <= 3 for entry in data["requests"].values())


def test_a_corrupt_ledger_starts_over():
    path = seen.ledger_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("{not json", encoding="utf-8")
    payload = seen.only_new({"ok": True, "items": [_item(1)], "meta": {}}, "fake", "search", {})
    assert payload["meta"]["new"]["first_run"] is True


def test_new_text_messages(fake, capsys, monkeypatch):
    fake.items = [_item(1)]
    cli.main(["fake", "search", "ai", "--new", "--text"])
    assert "First run with --new" in capsys.readouterr().out
    cli.main(["fake", "search", "ai", "--new", "--text"])
    assert capsys.readouterr().out == "Nothing new since the previous run.\n"
    monkeypatch.setenv("AGENT_REACH_LANG", "sr")
    cli.main(["fake", "search", "ai", "--new", "--text"])
    assert capsys.readouterr().out == "Nema novih rezultata od prošlog puta.\n"


# --- briefing ----------------------------------------------------------------


_INTS = frozenset({"limit", "days"})


class Section(Channel):
    description = "section"
    level = "default"

    def __init__(self, name, actions):
        self.name = name
        self.behaviour = {}
        self.calls = []
        self.actions = tuple(
            Action(action, action,
                   tuple(Param(p, p, required=False, type=int if p in _INTS else str)
                         for p in params),
                   (("first", "_go"),))
            for action, params in actions)

    def can_handle(self, url):
        return False

    def _go(self, **kwargs):
        kwargs.pop("timeout", None)
        self.calls.append(kwargs)
        result = self.behaviour.get(tuple(sorted(kwargs)), self.behaviour.get("default", []))
        if isinstance(result, ReachError):
            raise result
        return result


@pytest.fixture
def sections():
    news = Section("news", [("latest", ("limit", "source"))])
    kurs = Section("kurs", [("rates", ("currency",))])
    vreme = Section("vreme", [("forecast", ("place", "days")), ("air", ("place",))])
    struja = Section("struja", [("search", ("query", "limit", "region"))])
    news.behaviour["default"] = [_item(1), _item(2)]
    kurs.behaviour["default"] = [make_item(title="1 EUR = 117.79 RSD", url="https://nbs.test/")]
    vreme.behaviour["default"] = [make_item(title="Beograd, sada: 12 °C", url="https://api.test/")]
    struja.behaviour["default"] = ReachError(NOT_FOUND, "no outages")
    return {s.name: s for s in (news, kurs, vreme, struja)}


def test_plan_adds_weather_and_outages_only_when_asked():
    base = briefing.plan(city=None, street=None, currency=None, source=None, news=5)
    assert [(c, a) for c, a, _ in base] == [("news", "latest"), ("kurs", "rates")]
    assert base[1][2] == {"currency": "eur,usd,chf"}
    full = briefing.plan(city="Niš", street="Obrenovićeva", currency="eur", source="n1",
                         news=3, area="nis")
    assert [(c, a) for c, a, _ in full] == [("news", "latest"), ("kurs", "rates"),
                                            ("vreme", "forecast"), ("vreme", "air"),
                                            ("struja", "search")]
    assert full[0][2] == {"limit": 3, "source": "n1"}
    assert full[4][2] == {"query": "Obrenovićeva", "limit": 10, "region": "nis"}


def test_briefing_merges_sections_and_treats_not_found_as_empty(sections):
    out = briefing.build(sections.get, city="Beograd", street="Nemanjina")
    assert out["ok"] is True and out["channel"] is None and out["action"] == "briefing"
    assert [(s["channel"], s["action"], s["ok"], s["count"]) for s in out["meta"]["sections"]] == [
        ("news", "latest", True, 2), ("kurs", "rates", True, 1), ("vreme", "forecast", True, 1),
        ("vreme", "air", True, 1), ("struja", "search", True, 0)]
    assert {(i["raw"]["section"], i["raw"]["action"]) for i in out["items"]} == {
        ("news", "latest"), ("kurs", "rates"), ("vreme", "forecast"), ("vreme", "air")}
    assert sections["struja"].calls == [{"query": "Nemanjina", "limit": 10, "region": None}]


def test_a_failed_section_is_reported_and_the_briefing_still_succeeds(sections):
    sections["kurs"].behaviour["default"] = ReachError(TIMEOUT, "NBS did not answer")
    out = briefing.build(sections.get)
    kurs = out["meta"]["sections"][1]
    assert out["ok"] is True and kurs["ok"] is False and kurs["error"]["code"] == TIMEOUT
    assert "1 EUR" not in json.dumps(out["items"])


def test_every_section_failing_fails_the_briefing(sections):
    for name in ("news", "kurs"):
        sections[name].behaviour["default"] = ReachError(TIMEOUT, f"{name} down")
    out = briefing.build(sections.get)
    assert out["ok"] is False and out["error"]["code"] == TIMEOUT
    assert "every briefing section failed" in out["error"]["message"]
    assert len(out["meta"]["sections"]) == 2


def test_briefing_new_filters_news_and_outages_but_not_rates(sections):
    first = briefing.build(sections.get, new=True)
    assert first["meta"]["sections"][0]["new"]["first_run"] is True
    second = briefing.build(sections.get, new=True)
    news, kurs = second["meta"]["sections"][:2]
    assert news["count"] == 0 and news["new"]["seen_before"] == 2
    assert kurs["count"] == 1 and "new" not in kurs


def test_briefing_new_does_not_share_entries_with_plain_commands(sections):
    seen.only_new({"ok": True, "items": [_item(1), _item(2)], "meta": {}},
                  "news", "latest", {"limit": 5})
    out = briefing.build(sections.get, new=True)
    assert out["meta"]["sections"][0]["count"] == 2


def test_briefing_rejects_a_bad_news_count(sections):
    out = briefing.build(sections.get, news=0)
    assert out["ok"] is False and out["error"]["code"] == "BAD_INPUT"
    assert "news must be 1 or more" in out["error"]["message"]


def test_briefing_cli_passes_arguments_and_renders_sections(sections, monkeypatch, capsys):
    from agent_reach.runtime import update_notice

    monkeypatch.setattr(cli, "unified_channels", lambda: list(sections.values()))
    monkeypatch.setattr(update_notice, "notice", lambda: None)
    monkeypatch.setenv("AGENT_REACH_LANG", "sr")
    for name in ("FORCE_COLOR", "CLICOLOR_FORCE", "NO_COLOR"):
        monkeypatch.delenv(name, raising=False)
    code = cli.main(["briefing", "--city", "Novi Sad", "--street", "Bulevar", "--area",
                     "novisad", "--currency", "eur", "--news", "1", "--text"])
    out = capsys.readouterr().out
    assert code == 0
    assert sorted(sections["vreme"].calls, key=len) == [{"place": "Novi Sad"},
                                                        {"place": "Novi Sad", "days": 1}]
    assert sections["struja"].calls == [{"query": "Bulevar", "limit": 10, "region": "novisad"}]
    assert sections["kurs"].calls == [{"currency": "eur"}]
    assert out.index("== Vesti ==") < out.index("== Kursna lista NBS ==") < out.index(
        "== Prognoza ==") < out.index("== Kvalitet vazduha ==") < out.index(
        "== Planirana isključenja struje ==")
    assert "Nema planiranih isključenja za tu ulicu" in out
    assert "https://api.test/" not in out and "https://nbs.test/" not in out
    assert "https://fake.test/1" in out


def test_briefing_cli_rejects_unknown_options(capsys):
    code, payload = _run(["briefing", "--town", "Beograd"], capsys)
    assert code == 1 and payload["error"]["code"] == "BAD_INPUT"
    assert "usage: aividi briefing" in payload["error"]["message"]


def test_failed_section_renders_its_error():
    payload = {"ok": True, "channel": None, "action": "briefing", "items": [],
               "meta": {"sections": [{"channel": "kurs", "action": "rates", "ok": False,
                                      "error": {"code": "TIMEOUT", "message": "NBS slow"}}]}}
    assert render(payload, "en") == "== NBS exchange rates ==\nError: TIMEOUT NBS slow\n"
