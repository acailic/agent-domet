# -*- coding: utf-8 -*-
"""Dedicated tests for the ``struja`` channel (EPS Distribucija planned outages).

The fixtures copy the structure of the real pages (2026-12-18): a title row with
the date, a header row, then one row per outage. Belgrade pages have three
columns and an ISO date; the regional pages add an "Огранак" (branch) column and
write the date as ``18.12.2026.``. ``_fetch`` is stubbed per URL.
"""

from unittest.mock import patch

import pytest

from agent_reach.channels import struja
from agent_reach.channels.struja import StrujaChannel
from agent_reach.runtime.dispatch import run_action
from agent_reach.runtime.result import BAD_INPUT, NOT_FOUND, UPSTREAM_BROKEN, ReachError

_TD = '<TD width="15%" align="middle" valign="top" bgcolor="#ffffff">'


def _row(*cells):
    return "<TR bgcolor=\"#DDDDDD\">" + "".join(f"{_TD}{c}</TD>" for c in cells) + "</TR>"


def _page(title, header, rows):
    head = "".join(
        f'<td align="middle" bgcolor="#e21212"><font class="tekst"><b>'
        f'<font color="#ffffff" size="1">{h}</font></b></font></td>' for h in header
    )
    return (
        "\ufeff<HTML><BODY><TABLE><TR bgcolor=\"#DDDDDD\"><TD><B>" + title + "</B></TD></TR></TABLE>"
        "<TABLE><tr height=\"20\">" + head + "</tr>" + "".join(rows) + "</TABLE></BODY></HTML>"
    )


BEOGRAD_DAN_0 = _page(
    "БЕОГРАД - Планирана искључења за датум: 2026-12-18",
    ["Општина", "Време", "Улице"],
    [
        _row("Савски венац", "09:00 - 14:00", "БАЛКАНСКА: 52,  НЕМАЊИНА: 3-5,"),
        _row("Земун", "09:00 - 11:00", " Насеље БАТАЈНИЦА: КРАЉА РАДОСЛАВА : 165,"),
        _row("Звездара", "08:30 - 14:00", "ЂОРЂА ОГЊАНОВИЋА: 2-10, ЋИРИЛА И МЕТОДИЈА: 1"),
    ],
)

BEOGRAD_DAN_2 = _page(
    "БЕОГРАД - Планирана искључења за датум: 2026-12-20",
    ["Општина", "Време", "Улице"],
    [_row("Савски венац", "10:00 - 12:00", "МИХАИЛА АВРАМОВИЋА: 28,")],
)

NOVISAD_DAN_0 = _page(
    "НОВИ САД - Планирана искључења за датум: 18.12.2026.",
    ["Огранак", "Општина", "Време", "Улице"],
    [
        _row("Нови Сад", "Сремски Карловци", "10:30 - 11:30",
             "Сремски Карловци: Делови Следећих улица: Петроварадинска"),
        _row("Нови Сад", "Нови Сад", "08:30 - 09:30", "Нови Сад: Лазе Лазаревића 1-39 и 4-44"),
    ],
)


def _empty(name, date):
    return _page(f"{name} - Планирана искључења за датум: {date}",
                 ["Огранак", "Општина", "Време", "Улице"], [])


def _pages():
    """Every URL the channel may fetch, with today's (2026-12-18) fixtures."""
    pages = {}
    for key in struja.REGIONS:
        for day in range(4):
            pages[struja._page_url(key, day)] = _empty(key.upper(), f"{18 + day}.12.2026.")
    pages[struja._page_url("beograd", 0)] = BEOGRAD_DAN_0
    pages[struja._page_url("beograd", 1)] = _page(
        "БЕОГРАД - Планирана искључења за датум: 2026-12-19", ["Општина", "Време", "Улице"], [])
    pages[struja._page_url("beograd", 2)] = BEOGRAD_DAN_2
    pages[struja._page_url("beograd", 3)] = _page(
        "БЕОГРАД - Планирана искључења за датум: 2026-12-21", ["Општина", "Време", "Улице"], [])
    pages[struja._page_url("novi-sad", 0)] = NOVISAD_DAN_0
    return pages


@pytest.fixture
def fetched():
    """Stub `_fetch` with the fixtures and record which URLs were requested."""
    pages = _pages()
    seen = []

    def fake(url, timeout):
        seen.append(url)
        return pages[url]

    with patch.object(struja, "_fetch", side_effect=fake):
        yield seen


# --- parsing ---


def test_parse_belgrade_page():
    url = struja._page_url("beograd", 0)
    items = struja._parse_page(BEOGRAD_DAN_0, region="beograd", day=0, url=url)
    assert len(items) == 3
    first = items[0]
    assert first["title"] == "Савски венац — 2026-12-18 09:00–14:00"
    assert first["url"] == url
    assert first["text"] == "БАЛКАНСКА: 52, НЕМАЊИНА: 3-5,"
    raw = first["raw"]
    assert raw["source"] == "eps-distribucija"
    assert raw["region"] == "beograd"
    assert raw["day"] == 0
    assert raw["date"] == "2026-12-18"
    assert raw["branch"] is None
    assert raw["municipality"] == "Савски венац"
    assert raw["start"] == "2026-12-18T09:00"
    assert raw["end"] == "2026-12-18T14:00"
    assert items[1]["text"] == "Насеље БАТАЈНИЦА: КРАЉА РАДОСЛАВА : 165,"


def test_parse_regional_page_with_branch_and_dotted_date():
    items = struja._parse_page(NOVISAD_DAN_0, region="novi-sad", day=0,
                               url=struja._page_url("novi-sad", 0))
    assert [i["raw"]["municipality"] for i in items] == ["Сремски Карловци", "Нови Сад"]
    assert items[0]["raw"]["branch"] == "Нови Сад"
    assert items[0]["raw"]["date"] == "2026-12-18"
    assert items[0]["raw"]["start"] == "2026-12-18T10:30"


def test_parse_page_without_outages_is_empty():
    assert struja._parse_page(_empty("НИШ", "19.12.2026."), region="nis", day=1, url="u") == []


@pytest.mark.parametrize("html", [
    "<html><body>Server Error</body></html>",
    _page("НИШ - нешто друго", ["Огранак", "Општина", "Време", "Улице"], []),
    _page("НИШ - Планирана искључења за датум: 19.12.2026.", ["Колона"], []),
], ids=["no-table", "no-date", "unknown-header"])
def test_parse_page_rejects_an_unknown_format(html):
    with pytest.raises(ReachError) as exc:
        struja._parse_page(html, region="nis", day=1, url="u")
    assert exc.value.code == UPSTREAM_BROKEN


def test_time_without_a_range_keeps_the_text():
    html = _page("НИШ - Планирана искључења за датум: 19.12.2026.",
                 ["Огранак", "Општина", "Време", "Улице"],
                 [_row("Ниш", "Пантелеј", "по потреби", "део Стружишта;")])
    item = struja._parse_page(html, region="nis", day=1, url="u")[0]
    assert item["title"] == "Пантелеј — 2026-12-19 по потреби"
    assert item["raw"]["start"] is None and item["raw"]["end"] is None


# --- input normalisation ---


@pytest.mark.parametrize(("text", "expected"), [
    ("НЕМАЊИНА", "nemanjina"),
    ("Ćirila i Metodija", "cirila i metodija"),
    ("ЂОРЂА  Огњановића", "djordja ognjanovica"),
    ("КРАЉА РАДОСЛАВА : 165,", "kralja radoslava 165"),
    ("Lj nj dž", "lj nj dz"),
])
def test_fold(text, expected):
    assert struja._fold(text) == expected


@pytest.mark.parametrize(("value", "expected"), [
    (None, list(struja.REGIONS)),
    ("all", list(struja.REGIONS)),
    ("Beograd", ["beograd"]),
    ("bg", ["beograd"]),
    ("Novi Sad", ["novi-sad"]),
    ("нови сад", ["novi-sad"]),
    ("novisad", ["novi-sad"]),
    ("Niš", ["nis"]),
    ("Ниш", ["nis"]),
    ("Kraljevo", ["kraljevo"]),
])
def test_parse_region(value, expected):
    assert struja._parse_region(value) == expected


def test_parse_region_rejects_unknown_values():
    with pytest.raises(ReachError) as exc:
        struja._parse_region("Subotica")
    assert exc.value.code == BAD_INPUT
    assert "beograd" in exc.value.message


@pytest.mark.parametrize(("value", "days", "date"), [
    (None, [0, 1, 2, 3], None),
    ("all", [0, 1, 2, 3], None),
    ("0", [0], None),
    ("3", [3], None),
    ("danas", [0], None),
    ("sutra", [1], None),
    ("сутра", [1], None),
    ("prekosutra", [2], None),
    ("tomorrow", [1], None),
    ("2026-12-20", [0, 1, 2, 3], "2026-12-20"),
])
def test_parse_day(value, days, date):
    assert struja._parse_day(value) == (days, date)


@pytest.mark.parametrize("value", ["4", "-1", "juče", "20.12.2026"])
def test_parse_day_rejects_unknown_values(value):
    with pytest.raises(ReachError) as exc:
        struja._parse_day(value)
    assert exc.value.code == BAD_INPUT


# --- latest ---


def test_latest_covers_every_region_and_day_by_default(fetched):
    items = StrujaChannel()._latest(limit=50, timeout=10)
    assert len(fetched) == 20
    assert [i["raw"]["municipality"] for i in items] == [
        "Савски венац", "Земун", "Звездара", "Сремски Карловци", "Нови Сад", "Савски венац"]
    assert [i["raw"]["date"] for i in items] == ["2026-12-18"] * 5 + ["2026-12-20"]


def test_latest_one_region_and_day_fetches_one_page(fetched):
    items = StrujaChannel()._latest(limit=50, timeout=10, region="novi sad", day="danas")
    assert fetched == [struja._page_url("novi-sad", 0)]
    assert len(items) == 2


def test_latest_by_date_keeps_only_that_date(fetched):
    items = StrujaChannel()._latest(limit=50, timeout=10, region="beograd", day="2026-12-20")
    assert [i["raw"]["date"] for i in items] == ["2026-12-20"]
    assert items[0]["raw"]["day"] == 2


def test_latest_respects_the_limit(fetched):
    assert len(StrujaChannel()._latest(limit=2, timeout=10)) == 2


def test_latest_without_outages_is_not_found(fetched):
    with pytest.raises(ReachError) as exc:
        StrujaChannel()._latest(limit=10, timeout=10, region="nis")
    assert exc.value.code == NOT_FOUND


def test_latest_survives_one_failing_page():
    pages = _pages()

    def fake(url, timeout):
        if url == struja._page_url("beograd", 0):
            raise ReachError(UPSTREAM_BROKEN, "HTTP 500")
        return pages[url]

    with patch.object(struja, "_fetch", side_effect=fake):
        items = StrujaChannel()._latest(limit=50, timeout=10)
    assert [i["raw"]["municipality"] for i in items] == ["Сремски Карловци", "Нови Сад", "Савски венац"]


def test_search_reports_failed_pages_instead_of_not_found():
    """No match while a page failed must not read as "no outage on your street"."""
    pages = _pages()

    def fake(url, timeout):
        if url == struja._page_url("beograd", 0):
            raise ReachError(UPSTREAM_BROKEN, "HTTP 500")
        return pages[url]

    with patch.object(struja, "_fetch", side_effect=fake):
        with pytest.raises(ReachError) as exc:
            StrujaChannel()._search(query="nemanjina", limit=10, timeout=10)
    assert exc.value.code == UPSTREAM_BROKEN
    assert "1 of 20 EPS pages failed" in exc.value.message


def test_latest_fails_when_every_page_fails():
    with patch.object(struja, "_fetch", side_effect=ReachError(UPSTREAM_BROKEN, "down")):
        with pytest.raises(ReachError) as exc:
            StrujaChannel()._latest(limit=10, timeout=10, region="beograd")
    assert exc.value.code == UPSTREAM_BROKEN


# --- search ---


@pytest.mark.parametrize("query", ["nemanjina", "Немањина", "NEMANJINA 3-5", "savski venac balkanska"])
def test_search_matches_latin_and_cyrillic(fetched, query):
    items = StrujaChannel()._search(query=query, limit=10, timeout=10)
    assert [i["raw"]["municipality"] for i in items] == ["Савски венац"]
    assert items[0]["raw"]["date"] == "2026-12-18"


def test_search_folds_diacritics_and_dj(fetched):
    for query in ("Djordja Ognjanovica", "Ćirila", "cirila i metodija"):
        items = StrujaChannel()._search(query=query, limit=10, timeout=10, region="beograd")
        assert [i["raw"]["municipality"] for i in items] == ["Звездара"], query


def test_search_matches_the_municipality_and_branch(fetched):
    items = StrujaChannel()._search(query="Sremski Karlovci", limit=10, timeout=10)
    assert [i["raw"]["municipality"] for i in items] == ["Сремски Карловци"]


def test_search_requires_every_word(fetched):
    with pytest.raises(ReachError) as exc:
        StrujaChannel()._search(query="zemun balkanska", limit=10, timeout=10)
    assert exc.value.code == NOT_FOUND


def test_search_rejects_an_empty_query(fetched):
    with pytest.raises(ReachError) as exc:
        StrujaChannel()._search(query=" ,. ", limit=10, timeout=10)
    assert exc.value.code == BAD_INPUT
    assert fetched == []


# --- channel and dispatcher wiring ---


def test_can_handle_is_false():
    assert StrujaChannel().can_handle(struja._page_url("beograd", 0)) is False


def test_search_via_dispatcher(fetched):
    out = run_action(StrujaChannel(), "search", {"query": "Немањина", "region": "beograd"})
    assert out["ok"] is True
    assert out["backend"] == "eps-html"
    assert out["items"][0]["raw"]["municipality"] == "Савски венац"


def test_latest_via_dispatcher_reports_bad_input():
    out = run_action(StrujaChannel(), "latest", {"region": "Subotica"})
    assert out["ok"] is False
    assert out["error"]["code"] == BAD_INPUT
