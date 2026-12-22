# -*- coding: utf-8 -*-
"""Serbian public holidays, non-working days, long weekends and school holidays.

No network: the rules are computed here, and the dates that a rulebook sets each
year are kept in tables that need a yearly update.

- Zakon o državnim i drugim praznicima u Republici Srbiji (Sl. glasnik RS 43/2001,
  101/2007, 92/2011). Non-working for everyone: Nova godina 1-2 Jan, Sretenje 15-16 Feb,
  Praznik rada 1-2 May, Dan primirja 11 Nov (since 2012), Orthodox Christmas 7 Jan and
  Orthodox Easter from Good Friday to Easter Monday. When a state (not religious)
  holiday falls on a Sunday, the first following working day is off. Members of a
  faith may also take their own days off: Catholic Christmas and Easter, the first
  day of Ramazanski and Kurban-bajram, Yom Kippur, and the first day of the krsna slava.
- Easter: Gregorian and Julian computus (the Julian date is shifted by 13 days, right
  for 1900-2099). Fixed Orthodox feasts are Julian dates shifted the same way.
- Ramazanski bajram, Kurban-bajram and Yom Kippur follow lunar calendars; `_LUNAR`
  holds 2026 and 2027 (the 2026/2027 dates are those in the school-calendar rulebook).
- School holidays: Pravilnik o kalendaru obrazovno-vaspitnog rada osnovne škole za
  školsku 2026/2027. godinu ("Sl. glasnik RS - Prosvetni glasnik" 3/2026) and the AP
  Vojvodina rulebook ("Sl. list APV" 33/2026), checked 2026-12-22 on paragraf.rs.
"""

from __future__ import annotations

import re
from datetime import date, timedelta
from typing import Dict, List, Optional, Tuple

from agent_reach.runtime.result import BAD_INPUT, NOT_FOUND, ReachError, make_item
from agent_reach.utils.text import cyrillic_to_latin

from .base import Action, Channel, Param

_LAW = ("Zakon o državnim i drugim praznicima u Republici Srbiji "
        "(Sl. glasnik RS 43/2001, 101/2007, 92/2011)")
_FIRST_YEAR, _LAST_YEAR = 2012, 2099

_WEEKDAYS = ("ponedeljak", "utorak", "sreda", "četvrtak", "petak", "subota", "nedelja")
_MONTHS = ("januar", "februar", "mart", "april", "maj", "jun", "jul", "avgust", "septembar",
           "oktobar", "novembar", "decembar")

#: Non-working state holidays; the Sunday rule applies to these only.
_STATE: Tuple[Tuple[int, int, str], ...] = (
    (1, 1, "Nova godina"),
    (1, 2, "Nova godina, drugi dan"),
    (2, 15, "Sretenje — Dan državnosti Srbije"),
    (2, 16, "Sretenje — Dan državnosti Srbije, drugi dan"),
    (5, 1, "Praznik rada"),
    (5, 2, "Praznik rada, drugi dan"),
    (11, 11, "Dan primirja u Prvom svetskom ratu"),
)
#: State holidays observed as working days.
_WORKING: Tuple[Tuple[int, int, str], ...] = (
    (1, 27, "Savindan (Dan duhovnosti)"),
    (4, 22, "Dan sećanja na žrtve holokausta, genocida i drugih žrtava fašizma u Drugom "
            "svetskom ratu"),
    (5, 9, "Dan pobede"),
    (6, 28, "Vidovdan (spomen na Kosovsku bitku)"),
    (10, 21, "Dan sećanja na srpske žrtve u Drugom svetskom ratu"),
)
#: Major fixed Orthodox feasts (Gregorian dates, 1900-2099); working days.
_CHURCH: Tuple[Tuple[int, int, str], ...] = (
    (1, 8, "Sabor Presvete Bogorodice (drugi dan Božića)"),
    (1, 9, "Sveti Stefan (Stevanjdan, treći dan Božića)"),
    (1, 14, "Sveti Vasilije Veliki (Mali Božić, pravoslavna Nova godina)"),
    (1, 19, "Bogojavljenje"),
    (1, 20, "Sveti Jovan Krstitelj (Jovanjdan)"),
    (1, 27, "Sveti Sava"),
    (2, 15, "Sretenje Gospodnje"),
    (3, 22, "Sveti četrdeset mučenika (Mladenci)"),
    (4, 7, "Blagovesti"),
    (5, 6, "Sveti velikomučenik Georgije (Đurđevdan)"),
    (5, 12, "Sveti Vasilije Ostroški"),
    (6, 3, "Sveti car Konstantin i carica Jelena"),
    (6, 28, "Vidovdan (Sveti knez Lazar)"),
    (7, 7, "Rođenje Svetog Jovana Krstitelja (Ivanjdan)"),
    (7, 12, "Sveti apostoli Petar i Pavle (Petrovdan)"),
    (8, 2, "Sveti prorok Ilija (Ilindan)"),
    (8, 19, "Preobraženje Gospodnje"),
    (8, 28, "Uspenje Presvete Bogorodice (Velika Gospojina)"),
    (9, 11, "Usekovanje glave Svetog Jovana Krstitelja"),
    (9, 21, "Rođenje Presvete Bogorodice (Mala Gospojina)"),
    (9, 27, "Vozdviženje Časnog krsta (Krstovdan)"),
    (10, 14, "Pokrov Presvete Bogorodice"),
    (10, 27, "Sveta Petka"),
    (10, 31, "Sveti apostol i jevanđelist Luka (Lučindan)"),
    (11, 8, "Sveti velikomučenik Dimitrije (Mitrovdan)"),
    (11, 21, "Sveti arhangel Mihailo (Aranđelovdan)"),
    (12, 4, "Vavedenje Presvete Bogorodice"),
    (12, 19, "Sveti Nikola (Nikoljdan)"),
)
#: Lunar-calendar days off for members of a faith, by year.
_LUNAR: Dict[int, Tuple[Tuple[int, int, str], ...]] = {
    2026: ((3, 20, "Ramazanski bajram, prvi dan"), (5, 27, "Kurban-bajram, prvi dan"),
           (9, 21, "Jom Kipur")),
    2027: ((3, 9, "Ramazanski bajram, prvi dan"), (5, 16, "Kurban-bajram, prvi dan"),
           (10, 11, "Jom Kipur")),
}

_SCHOOL_SOURCES = {
    "srbija": "https://www.paragraf.rs/propisi/"
              "pravilnik-o-kalendaru-obrazovno-vaspitnog-rada-osnovne-skole-srbija.html",
    "vojvodina": "https://www.paragraf.rs/propisi/"
                 "pravilnik-o-skolskom-kalendaru-za-osnovne-skole-ap-vojvodina.html",
}
#: (kind, name, first day, last day) per school year and region; primary schools.
_SCHOOL: Dict[str, Dict[str, Tuple[Tuple[str, str, str, str], ...]]] = {
    "2026/2027": {
        "srbija": (
            ("nastava", "Prvo polugodište", "2026-09-01", "2026-12-30"),
            ("raspust", "Jesenji raspust", "2026-11-11", "2026-11-13"),
            ("raspust", "Zimski raspust", "2026-12-31", "2027-01-15"),
            ("nastava", "Drugo polugodište", "2027-01-18", "2027-06-11"),
            ("raspust", "Sretenjski raspust", "2027-02-15", "2027-02-19"),
            ("raspust", "Prolećni raspust", "2027-04-30", "2027-05-04"),
            ("nastava", "Kraj nastave za osmi razred", "2027-05-28", "2027-05-28"),
            ("raspust", "Letnji raspust", "2027-06-14", "2027-08-31"),
        ),
        "vojvodina": (
            ("nastava", "Prvo polugodište", "2026-09-01", "2026-12-23"),
            ("raspust", "Jesenji raspust", "2026-11-11", "2026-11-13"),
            ("raspust", "Zimski raspust", "2026-12-24", "2027-01-08"),
            ("nastava", "Drugo polugodište", "2027-01-11", "2027-06-11"),
            ("raspust", "Sretenjski raspust", "2027-02-15", "2027-02-19"),
            ("raspust", "Neradni dani za katolički Uskrs", "2027-03-26", "2027-03-29"),
            ("raspust", "Prolećni raspust", "2027-04-30", "2027-05-04"),
            ("nastava", "Kraj nastave za osmi razred", "2027-05-28", "2027-05-28"),
            ("raspust", "Letnji raspust", "2027-06-14", "2027-08-31"),
        ),
    },
}

_KINDS = ("neradni", "pripadnici", "radni", "crkveni", "sve")
_KIND_LABELS = {
    "drzavni": "neradni dan (državni praznik)",
    "verski": "neradni dan (verski praznik)",
    "prenet": "neradni dan (praznik pada u nedelju)",
    "pripadnici": "neradni samo za pripadnike te vere",
    "radni": "praznuje se radno",
    "crkveni": "pravoslavni crkveni praznik (radni dan)",
}
_NONWORKING = frozenset({"drzavni", "verski", "prenet"})


# -- calendar arithmetic --


def orthodox_easter(year: int) -> date:
    """Orthodox Easter (Julian computus) as a Gregorian date, valid 1900-2099."""
    a, b, c = year % 4, year % 7, year % 19
    d = (19 * c + 15) % 30
    e = (2 * a + 4 * b - d + 34) % 7
    month, day = divmod(d + e + 114, 31)
    return date(year, month, day + 1) + timedelta(days=13)


def catholic_easter(year: int) -> date:
    """Western Easter (anonymous Gregorian computus)."""
    a = year % 19
    b, c = divmod(year, 100)
    d, e = divmod(b, 4)
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i, k = divmod(c, 4)
    m = (32 + 2 * e + 2 * i - h - k) % 7
    n = (a + 11 * h + 22 * m) // 451
    month, day = divmod(h + m - 7 * n + 114, 31)
    return date(year, month, day + 1)


def holidays(year: int) -> List[Tuple[date, str, str]]:
    """Every (date, name, kind) of a year, sorted by date."""
    _check_year(year)
    out: List[Tuple[date, str, str]] = []
    for month, day, name in _STATE:
        out.append((date(year, month, day), name, "drzavni"))
    out.append((date(year, 1, 7), "Božić (pravoslavni)", "verski"))
    easter = orthodox_easter(year)
    for shift, name in ((-2, "Veliki petak"), (-1, "Velika subota"), (0, "Vaskrs"),
                        (1, "Vaskršnji ponedeljak")):
        out.append((easter + timedelta(days=shift), f"{name} (pravoslavni)", "verski"))
    off = {d for d, _, kind in out}
    moved: List[Tuple[date, str, str]] = []
    for day_, name, kind in sorted(out):
        if kind != "drzavni" or day_.weekday() != 6:
            continue
        nxt = day_ + timedelta(days=1)
        while nxt.weekday() >= 5 or nxt in off:
            nxt += timedelta(days=1)
        off.add(nxt)
        moved.append((nxt, f"{name} (prenet sa nedelje)", "prenet"))
    out += moved
    western = catholic_easter(year)
    out.append((date(year, 12, 25), "Božić (katolički)", "pripadnici"))
    for shift, name in ((-2, "Veliki petak"), (0, "Uskrs"), (1, "Uskršnji ponedeljak")):
        out.append((western + timedelta(days=shift), f"{name} (katolički)", "pripadnici"))
    for month, day, name in _LUNAR.get(year, ()):
        out.append((date(year, month, day), name, "pripadnici"))
    for month, day, name in _WORKING:
        out.append((date(year, month, day), name, "radni"))
    for month, day, name in _CHURCH:
        out.append((date(year, month, day), name, "crkveni"))
    for shift, name in ((-8, "Lazareva subota"), (-7, "Cveti"), (39, "Spasovdan"),
                        (49, "Duhovi (Trojice)")):
        out.append((easter + timedelta(days=shift), name, "crkveni"))
    return sorted(out, key=lambda h: (h[0], h[2] not in _NONWORKING))


def nonworking_days(year: int) -> Dict[date, List[str]]:
    days: Dict[date, List[str]] = {}
    for day_, name, kind in holidays(year):
        if kind in _NONWORKING:
            days.setdefault(day_, []).append(name)
    return days


# -- input --


def _check_year(year: int) -> None:
    if not _FIRST_YEAR <= year <= _LAST_YEAR:
        raise ReachError(BAD_INPUT, f"year must be {_FIRST_YEAR}-{_LAST_YEAR}, got {year}")


def _year(value: Optional[str]) -> int:
    if value in (None, ""):
        return date.today().year
    if not re.fullmatch(r"\d{4}", str(value).strip()):
        raise ReachError(BAD_INPUT, f"year must be four digits, e.g. 2027, got {value!r}")
    year = int(str(value).strip())
    _check_year(year)
    return year


def _date(value: Optional[str]) -> date:
    text = cyrillic_to_latin(str(value or "")).strip().lower().replace("č", "c").replace(
        "ć", "c").replace("š", "s").replace("ž", "z").replace("đ", "dj")
    today = date.today()
    if text in ("", "danas", "today"):
        return today
    if text in ("sutra", "tomorrow"):
        return today + timedelta(days=1)
    if text in ("juce", "yesterday"):
        return today - timedelta(days=1)
    match = re.fullmatch(r"(\d{4})-(\d{1,2})-(\d{1,2})", text)
    if match:
        y, m, d = (int(g) for g in match.groups())
    else:
        match = re.fullmatch(r"(\d{1,2})\.\s*(\d{1,2})\.\s*(\d{4})\.?", text)
        if not match:
            raise ReachError(BAD_INPUT, "date must be YYYY-MM-DD, dd.mm.yyyy, danas or sutra")
        d, m, y = (int(g) for g in match.groups())
    try:
        return date(y, m, d)
    except ValueError:
        raise ReachError(BAD_INPUT, f"no such date: {value}") from None


def _kind(value: Optional[str]) -> str:
    kind = (value or "neradni").strip().lower()
    if kind not in _KINDS:
        raise ReachError(BAD_INPUT, f"kind must be one of: {', '.join(_KINDS)}")
    return kind


def _wanted(kind: str, chosen: str) -> bool:
    if chosen == "sve":
        return True
    if chosen == "neradni":
        return kind in _NONWORKING
    return kind == chosen


# -- formatting --


def human(day_: date) -> str:
    """'petak, 1. januar 2027.'"""
    return f"{_WEEKDAYS[day_.weekday()]}, {day_.day}. {_MONTHS[day_.month - 1]} {day_.year}."


def _short(day_: date) -> str:
    return f"{_WEEKDAYS[day_.weekday()][:3]} {day_.day}. {_MONTHS[day_.month - 1]}"


def _holiday_item(day_: date, name: str, kind: str) -> dict:
    return make_item(
        title=f"{human(day_)} — {name}",
        published_at=day_.isoformat(),
        text=_KIND_LABELS[kind],
        raw={"id": f"{day_.isoformat()}|{name}", "date": day_.isoformat(),
             "weekday": _WEEKDAYS[day_.weekday()], "name": name, "kind": kind,
             "nonworking": kind in _NONWORKING, "source": _LAW},
    )


def _off_blocks(start: date, end: date) -> List[Tuple[date, date, List[str]]]:
    """Maximal runs of days off (weekends and non-working holidays) in [start, end]."""
    off: Dict[date, List[str]] = {}
    for year in range(start.year, end.year + 1):
        off.update(nonworking_days(year))
    blocks: List[Tuple[date, date, List[str]]] = []
    day_ = start
    while day_ <= end:
        if day_.weekday() >= 5 or day_ in off:
            first, names = day_, []
            while day_ <= end and (day_.weekday() >= 5 or day_ in off):
                names += [n for n in off.get(day_, []) if n not in names]
                day_ += timedelta(days=1)
            blocks.append((first, day_ - timedelta(days=1), names))
        else:
            day_ += timedelta(days=1)
    return blocks


def _span(first: date, last: date) -> str:
    return _short(first) if first == last else f"{_short(first)} – {_short(last)}"


class PrazniciChannel(Channel):
    name = "praznici"
    description = (
        "Serbian public holidays and non-working days, long weekends to bridge, school "
        "holidays and Orthodox feasts; computed offline from the holiday law"
    )
    level = "default"
    actions = (
        Action(
            "list",
            "Holidays of a year; --kind neradni (default: days off for everyone) | "
            "pripadnici (days off for members of a faith; Islamic and Jewish dates for "
            "2026-2027) | radni (observed as working days) | crkveni (Orthodox feasts) | sve",
            (
                Param("year", "year, e.g. 2027 (default this year)", required=False),
                Param("kind", "neradni (default) | pripadnici | radni | crkveni | sve",
                      required=False, default="neradni"),
            ),
            (("calendar", "_list"),),
            live_test={},
        ),
        Action(
            "next",
            "The next non-working days from a date (default today)",
            (
                Param("from", "YYYY-MM-DD | dd.mm.yyyy | danas | sutra (default today)",
                      required=False),
                Param("limit", "how many days", required=False, type=int, default=5),
            ),
            (("calendar", "_next"),),
            live_test={},
        ),
        Action(
            "day",
            "Is a date a working day? Holidays, weekend and faith days on that date",
            (Param("date", "YYYY-MM-DD | dd.mm.yyyy | danas | sutra"),),
            (("calendar", "_day"),),
            live_test={"date": "danas"},
        ),
        Action(
            "bridges",
            "Long weekends: working days to take off between holidays and weekends "
            "(1-2 days of leave), for a year",
            (
                Param("year", "year, e.g. 2027 (default this year)", required=False),
                Param("max_days", "most days of leave to take (1-3, default 2)",
                      required=False, type=int, default=2),
            ),
            (("calendar", "_bridges"),),
            live_test={},
        ),
        Action(
            "school",
            "School holidays (raspust) and terms of primary schools, school year 2026/2027",
            (
                Param("region", "srbija (default) | vojvodina", required=False,
                      default="srbija"),
                Param("year", "school year, e.g. 2026/2027 (default the current one)",
                      required=False),
            ),
            (("calendar", "_school"),),
            live_test={},
        ),
    )

    def can_handle(self, url: str) -> bool:
        return False

    def _list(self, *, timeout: float, year: Optional[str] = None,
              kind: Optional[str] = None) -> list:
        chosen = _kind(kind)
        number = _year(year)
        return [_holiday_item(d, n, k) for d, n, k in holidays(number) if _wanted(k, chosen)]

    def _next(self, *, timeout: float, limit: int = 5, **params: Optional[str]) -> list:
        start = _date(params.get("from"))
        items: List[dict] = []
        for year in range(start.year, min(start.year + 2, _LAST_YEAR) + 1):
            for day_, name, kind in holidays(year):
                if kind in _NONWORKING and day_ >= start:
                    items.append(_holiday_item(day_, name, kind))
                    if len(items) >= limit:
                        return items
        return items

    def _day(self, *, date: str, timeout: float) -> list:
        day_ = _date(date)
        found = [(n, k) for d, n, k in holidays(day_.year) if d == day_]
        off = [n for n, k in found if k in _NONWORKING]
        weekend = day_.weekday() >= 5
        if off:
            verdict = f"neradni dan: {', '.join(off)}"
        elif weekend:
            verdict = f"neradni dan: {_WEEKDAYS[day_.weekday()]}"
        else:
            verdict = "radni dan"
        lines = [f"{name} — {_KIND_LABELS[kind]}" for name, kind in found
                 if kind not in _NONWORKING]
        return [make_item(
            title=f"{human(day_)} — {verdict}",
            published_at=day_.isoformat(),
            text="\n".join(lines) or None,
            raw={"id": day_.isoformat(), "date": day_.isoformat(),
                 "weekday": _WEEKDAYS[day_.weekday()], "working": not (off or weekend),
                 "weekend": weekend, "holidays": [{"name": n, "kind": k} for n, k in found],
                 "source": _LAW},
        )]

    def _bridges(self, *, timeout: float, year: Optional[str] = None,
                 max_days: int = 2) -> list:
        number = _year(year)
        if not 1 <= max_days <= 3:
            raise ReachError(BAD_INPUT, f"max_days must be 1-3, got {max_days}")
        start = date(number, 1, 1) - timedelta(days=7)
        blocks = _off_blocks(start, date(number, 12, 31) + timedelta(days=7))
        items = []
        for (a_first, a_last, a_names), (b_first, b_last, b_names) in zip(blocks, blocks[1:]):
            gap = (b_first - a_last).days - 1
            names = a_names + [n for n in b_names if n not in a_names]
            if not names or not 1 <= gap <= max_days:
                continue
            leave = [a_last + timedelta(days=i) for i in range(1, gap + 1)]
            if leave[0].year != number:
                continue
            total = (b_last - a_first).days + 1
            word = "dan" if gap == 1 else "dana"
            items.append(make_item(
                title=f"Uzmite {gap} {word} ({', '.join(_short(d) for d in leave)}) → "
                      f"{total} dana slobodno, {_span(a_first, b_last)}",
                published_at=leave[0].isoformat(),
                text=", ".join(names),
                raw={"id": f"{a_first.isoformat()}|{b_last.isoformat()}",
                     "leave_days": [d.isoformat() for d in leave], "leave": gap,
                     "off_from": a_first.isoformat(), "off_to": b_last.isoformat(),
                     "days_off": total, "holidays": names, "source": _LAW},
            ))
        if not items:
            raise ReachError(NOT_FOUND, f"no long weekends with {max_days} or fewer days of "
                                        f"leave in {number}")
        return items

    def _school(self, *, timeout: float, region: Optional[str] = "srbija",
                year: Optional[str] = None) -> list:
        area = cyrillic_to_latin(region or "srbija").strip().lower()
        area = {"ap vojvodina": "vojvodina", "srbija bez vojvodine": "srbija"}.get(area, area)
        if area not in _SCHOOL_SOURCES:
            raise ReachError(BAD_INPUT, "region must be srbija or vojvodina")
        today = date.today()
        school_year = (year or "").strip().replace("-", "/") or (
            f"{today.year}/{today.year + 1}" if today.month >= 9
            else f"{today.year - 1}/{today.year}")
        if school_year not in _SCHOOL:
            known = ", ".join(_SCHOOL)
            raise ReachError(NOT_FOUND, f"no school calendar for {school_year}; known: {known}",
                             hint="The Ministry publishes the next calendar each summer; "
                                  "until Reach is updated, read it on paragraf.rs.")
        items = []
        for kind, name, first, last in _SCHOOL[school_year][area]:
            begin, end = date.fromisoformat(first), date.fromisoformat(last)
            when = human(begin) if begin == end else f"{human(begin)} – {human(end)}"
            items.append(make_item(
                title=f"{name}: {when}",
                url=_SCHOOL_SOURCES[area],
                published_at=first,
                raw={"id": f"{school_year}|{area}|{name}", "school_year": school_year,
                     "region": area, "kind": kind, "name": name, "from": first, "to": last,
                     "days": (end - begin).days + 1},
            ))
        return items
