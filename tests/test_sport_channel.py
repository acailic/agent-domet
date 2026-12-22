# -*- coding: utf-8 -*-
"""sport: TheSportsDB free API, stubbed."""

from unittest.mock import patch

import pytest

from agent_reach.channels import sport
from agent_reach.channels.sport import SportChannel
from agent_reach.runtime.dispatch import run_action
from agent_reach.runtime.result import BAD_INPUT, NOT_FOUND, RATE_LIMITED, ReachError

LAST_FOOTBALL = {"results": [{
    "idEvent": "2491305", "strHomeTeam": "Partizan Belgrade", "idHomeTeam": "133960",
    "strAwayTeam": "Radnički Niš", "idAwayTeam": "134030", "intHomeScore": "1",
    "intAwayScore": "0", "strTimestamp": "2026-11-28T17:30:00", "strLeague": "Serbian Super Liga",
    "intRound": "17", "strVenue": "Stadion Partizana", "strStatus": "Match Finished"}]}
NEXT_FOOTBALL = {"events": [{
    "idEvent": "2491319", "strHomeTeam": "Partizan Belgrade", "idHomeTeam": "133960",
    "strAwayTeam": "Mladost Lučani", "idAwayTeam": "134027", "intHomeScore": None,
    "intAwayScore": None, "strTimestamp": "2027-07-06T17:00:00", "strLeague": "Serbian Super Liga",
    "intRound": "19"}]}
LAST_BASKET = {"results": [{
    "idEvent": "2565605", "strHomeTeam": "KK Partizan", "idHomeTeam": "136102",
    "strAwayTeam": "FC Barcelona Basquet", "intHomeScore": "83", "intAwayScore": "76",
    "strTimestamp": "2026-12-11T19:45:00", "strLeague": "EuroLeague Basketball"}]}
TABLE = {"table": [
    {"intRank": "1", "idTeam": "133987", "strTeam": "Crvena Zvezda", "intPoints": "52",
     "intPlayed": "18", "intWin": "17", "intDraw": "1", "intLoss": "0", "intGoalsFor": "46",
     "intGoalsAgainst": "6", "strForm": "WWWWW", "dateUpdated": "2026-12-15 14:01:03"},
    {"intRank": "2", "idTeam": "134022", "strTeam": "Vojvodina", "intPoints": "21",
     "intPlayed": "18", "intWin": "6", "intDraw": "3", "intLoss": "9", "intGoalsFor": "20",
     "intGoalsAgainst": "25"},
]}


@pytest.fixture
def api():
    answers = {
        "eventslast.php?id=133960": LAST_FOOTBALL,
        "eventsnext.php?id=133960": NEXT_FOOTBALL,
        "eventslast.php?id=136102": LAST_BASKET,
        "eventsnext.php?id=136102": {"events": None},
        "lookuptable.php?l=4671&s=2026-2027": TABLE,
        "searchteams.php?t=Vojvodina": {"teams": [
            {"idTeam": "134022", "strTeam": "Vojvodina", "strSport": "Soccer"},
            {"idTeam": "999", "strTeam": "Vojvodina HC", "strSport": "Ice Hockey"}]},
        "eventslast.php?id=134022": {"results": None},
        "eventsnext.php?id=134022": {"events": None},
        "searchteams.php?t=Nepostojeci": {"teams": None},
    }
    asked = []

    def fetch(path, timeout):
        asked.append(path)
        if path not in answers:
            raise AssertionError(f"unexpected request {path}")
        return answers[path]

    with patch.object(sport, "_fetch", fetch):
        yield asked


def _run(action, **params):
    return run_action(SportChannel(), action, params)


def test_alias_covers_football_and_basketball_without_a_search(api):
    out = _run("team", name="Партизан")
    assert out["ok"] is True
    assert [i["title"] for i in out["items"]] == [
        "Partizan Belgrade 1:0 Radnički Niš", "Partizan Belgrade – Mladost Lučani",
        "KK Partizan 83:76 FC Barcelona Basquet"]
    assert not any(p.startswith("searchteams") for p in api)
    first = out["items"][0]
    assert first["text"] == ("Poslednja utakmica, Serbian Super Liga, 17. kolo, subota, "
                             "28. novembar 2026. u 18:30, Stadion Partizana")
    assert first["published_at"] == "2026-11-28T17:30:00Z"
    assert first["url"] == "https://www.thesportsdb.com/event/2491305"
    assert first["raw"]["team"] == "Partizan Belgrade" and first["raw"]["sport"] == "fudbal"
    assert "u 19:00" in out["items"][1]["text"]        # summer time in Belgrade


def test_sport_filter_and_club_prefix(api):
    assert len(_run("team", name="partizan", sport="fudbal")["items"]) == 2
    basket = _run("team", name="KK Partizan")["items"]
    assert [i["raw"]["sport"] for i in basket] == ["košarka"]
    assert _run("team", name="srbija", sport="kosarka")["error"]["code"] == NOT_FOUND
    assert _run("team", name="zvezda", sport="tenis")["error"]["code"] == BAD_INPUT


def test_other_clubs_are_searched_and_limited_to_football_and_basketball(api):
    out = _run("team", name="Vojvodina")
    assert out["error"]["code"] == NOT_FOUND
    assert "eventslast.php?id=999" not in api
    assert _run("team", name="Nepostojeci")["error"]["code"] == NOT_FOUND


def test_table(api, monkeypatch):
    monkeypatch.setattr(sport, "_season", lambda today=None: "2026-2027")
    out = _run("table", limit=5)
    assert [i["title"] for i in out["items"]] == ["Crvena Zvezda — 52 boda, 1. mesto",
                                                  "Vojvodina — 21 bod, 2. mesto"]
    assert out["items"][0]["text"] == ("Superliga Srbije 2026-2027: odigrano 18, učinak 17-1-0, "
                                       "46:6, forma WWWWW")
    assert out["items"][0]["raw"]["points"] == 52
    assert _run("table", league="nba")["error"]["code"] == BAD_INPUT


def test_points_wording():
    assert [sport._points(n) for n in (1, 2, 5, 11, 12, 21, 22, 25)] == [
        "1 bod", "2 boda", "5 bodova", "11 bodova", "12 bodova", "21 bod", "22 boda", "25 bodova"]


def test_season_turns_in_july():
    from datetime import date
    assert sport._season(date(2026, 12, 22)) == "2026-2027"
    assert sport._season(date(2027, 6, 30)) == "2026-2027"
    assert sport._season(date(2027, 7, 1)) == "2027-2028"


class _Resp:
    def __init__(self, status, body):
        self.status_code, self._body = status, body

    def iter_content(self, size):
        yield self._body

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


@pytest.mark.parametrize("status, body, code", [
    (429, b"error code: 1015", RATE_LIMITED),
    (200, b"error code: 1015", RATE_LIMITED),
    (200, b"", RATE_LIMITED),
    (200, b"<html>", "UPSTREAM_BROKEN"),
    (500, b"", "UPSTREAM_BROKEN"),
])
def test_fetch_maps_errors(status, body, code):
    with patch.object(sport.requests, "get", lambda *a, **k: _Resp(status, body)):
        with pytest.raises(ReachError) as failed:
            sport._fetch("x", 5)
    assert failed.value.code == code


def test_fetch_stops_at_the_size_limit(monkeypatch):
    monkeypatch.setattr(sport, "_MAX_BYTES", 10)
    with patch.object(sport.requests, "get", lambda *a, **k: _Resp(200, b"{" + b" " * 20 + b"}")):
        with pytest.raises(ReachError) as failed:
            sport._fetch("x", 5)
    assert failed.value.code == "UPSTREAM_BROKEN"
