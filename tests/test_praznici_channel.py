# -*- coding: utf-8 -*-
"""praznici: holidays computed offline from the holiday law and school calendars."""

from datetime import date

import pytest

from agent_reach.channels import praznici
from agent_reach.channels.praznici import PrazniciChannel
from agent_reach.runtime.dispatch import run_action
from agent_reach.runtime.result import BAD_INPUT, NOT_FOUND


@pytest.fixture
def channel():
    return PrazniciChannel()


def _run(channel, action, **params):
    return run_action(channel, action, params)


@pytest.mark.parametrize("year, orthodox, western", [
    (2024, date(2024, 5, 5), date(2024, 3, 31)),
    (2025, date(2025, 4, 20), date(2025, 4, 20)),
    (2026, date(2026, 4, 12), date(2026, 4, 5)),
    (2027, date(2027, 5, 2), date(2027, 3, 28)),
])
def test_easter_dates(year, orthodox, western):
    assert praznici.orthodox_easter(year) == orthodox
    assert praznici.catholic_easter(year) == western


@pytest.mark.parametrize("sunday, day_off", [
    (date(2026, 2, 15), date(2026, 2, 17)),   # 16 Feb is already the second day
    (date(2018, 11, 11), date(2018, 11, 12)),
    (date(2022, 1, 2), date(2022, 1, 3)),     # 1 Jan on Saturday moves nothing
    (date(2027, 5, 2), date(2027, 5, 4)),     # 3 May is Easter Monday
])
def test_a_state_holiday_on_sunday_frees_the_next_working_day(sunday, day_off):
    days = praznici.nonworking_days(sunday.year)
    assert sunday in days and day_off in days
    assert any("prenet sa nedelje" in name for name in days[day_off])


def test_saturday_and_religious_holidays_do_not_move():
    days = praznici.nonworking_days(2024)
    assert date(2024, 1, 7) in days            # Orthodox Christmas on a Sunday
    assert date(2024, 1, 8) not in days
    days_2022 = praznici.nonworking_days(2022)
    assert [d for d in days_2022 if d.month == 1 and d.day <= 4] == [
        date(2022, 1, 1), date(2022, 1, 2), date(2022, 1, 3)]


def test_armistice_day_counts_from_2012():
    assert date(2012, 11, 12) in praznici.nonworking_days(2012)  # 11 Nov 2012 was a Sunday
    with pytest.raises(praznici.ReachError):
        praznici.holidays(2011)


def test_list_defaults_to_days_off_for_everyone(channel):
    out = _run(channel, "list", year="2027")
    assert out["ok"] is True
    dates = [item["raw"]["date"] for item in out["items"]]
    assert dates[:3] == ["2027-01-01", "2027-01-02", "2027-01-07"]
    assert "2027-05-04" in dates and "2027-12-25" not in dates
    assert all(item["raw"]["nonworking"] for item in out["items"])
    assert out["items"][0]["title"] == "petak, 1. januar 2027. — Nova godina"


def test_list_kinds(channel):
    faiths = {i["raw"]["name"] for i in _run(channel, "list", year="2027",
                                             kind="pripadnici")["items"]}
    assert {"Božić (katolički)", "Uskrs (katolički)", "Ramazanski bajram, prvi dan",
            "Kurban-bajram, prvi dan", "Jom Kipur"} <= faiths
    working = {i["raw"]["name"] for i in _run(channel, "list", year="2027", kind="radni")["items"]}
    assert "Dan pobede" in working
    church = {i["raw"]["date"]: i["raw"]["name"] for i in _run(
        channel, "list", year="2027", kind="crkveni")["items"]}
    assert church["2027-12-19"] == "Sveti Nikola (Nikoljdan)"
    assert church["2027-06-10"] == "Spasovdan"            # Easter + 39 days
    everything = _run(channel, "list", year="2027", kind="sve")["items"]
    assert len(everything) > len(church) + len(faiths)
    assert _run(channel, "list", kind="nesto")["error"]["code"] == BAD_INPUT
    assert _run(channel, "list", year="27")["error"]["code"] == BAD_INPUT


def test_next_crosses_into_the_next_year(channel):
    out = _run(channel, "next", **{"from": "2027-12-20", "limit": 3})
    assert [i["raw"]["date"] for i in out["items"]] == ["2028-01-01", "2028-01-02",
                                                         "2028-01-03"]


def test_day_says_whether_it_is_a_working_day(channel):
    moved = _run(channel, "day", date="4.5.2027.")["items"][0]
    assert moved["raw"]["working"] is False and "neradni dan" in moved["title"]
    weekday = _run(channel, "day", date="2027-03-09")["items"][0]
    assert weekday["raw"]["working"] is True and weekday["title"].endswith("radni dan")
    assert "Ramazanski bajram" in weekday["text"]
    saturday = _run(channel, "day", date="2027-01-09")["items"][0]
    assert saturday["raw"]["weekend"] is True and "subota" in saturday["title"]
    assert _run(channel, "day", date="31.2.2027")["error"]["code"] == BAD_INPUT


def test_bridges_suggest_days_of_leave(channel):
    out = _run(channel, "bridges", year="2027")
    found = {tuple(i["raw"]["leave_days"]): i["raw"]["days_off"] for i in out["items"]}
    assert found[("2027-01-08",)] == 4                     # Thursday Christmas
    assert found[("2027-11-12",)] == 4                     # Thursday Armistice Day
    assert out["items"][0]["title"].startswith("Uzmite 1 dan (pet 8. januar) → 4 dana")
    wider = _run(channel, "bridges", year="2027", max_days=3)
    assert len(wider["items"]) > len(out["items"])
    assert _run(channel, "bridges", year="2027", max_days=5)["error"]["code"] == BAD_INPUT


def test_school_calendar_by_region(channel):
    serbia = {i["raw"]["name"]: (i["raw"]["from"], i["raw"]["to"]) for i in _run(
        channel, "school", year="2026/2027")["items"]}
    assert serbia["Zimski raspust"] == ("2026-12-31", "2027-01-15")
    vojvodina = _run(channel, "school", region="vojvodina", year="2026-2027")["items"]
    assert {i["raw"]["name"]: i["raw"]["from"] for i in vojvodina}["Zimski raspust"] == \
        "2026-12-24"
    assert all("paragraf.rs" in i["url"] for i in vojvodina)
    missing = _run(channel, "school", year="2030/2031")
    assert missing["error"]["code"] == NOT_FOUND and "2026/2027" in missing["error"]["message"]
    assert _run(channel, "school", region="kosovo")["error"]["code"] == BAD_INPUT


def test_items_have_stable_ids_for_new(channel):
    first = _run(channel, "list", year="2027")["items"]
    assert len({i["raw"]["id"] for i in first}) == len(first)
    assert channel.can_handle("https://example.com") is False
