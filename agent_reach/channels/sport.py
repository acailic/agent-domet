# -*- coding: utf-8 -*-
"""Sport — results, fixtures and tables for Serbian clubs and the national team.

Source: TheSportsDB's v1 JSON API with its documented free key ``123``
(``https://www.thesportsdb.com/api/v1/json/123/``): "We offer a free API that
anyone can use", up to 30 requests a minute (docs_api_guide, checked 2026-12-22).
robots.txt allows every path for every agent except a few named crawlers
(not ours) and signals ``ai-input=yes``.

The free key returns only the latest result and the next fixture of a team
(``eventslast.php``, ``eventsnext.php``) and league tables (``lookuptable.php``).
Tennis players have no match lists on the free key, so Đoković is not covered.
Kick-off times are UTC (``strTimestamp``) and are shown in Belgrade time.
"""

from __future__ import annotations

import json
import unicodedata
from datetime import date, datetime, timedelta, timezone, tzinfo
from typing import Dict, List, Optional, Tuple
from urllib.parse import quote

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
from agent_reach.utils.text import cyrillic_to_latin

from .base import Action, Channel, Param

_API = "https://www.thesportsdb.com/api/v1/json/123"
_SITE = "https://www.thesportsdb.com"
_UA = "aividi (+https://github.com/acailic/aividi)"
_MAX_BYTES = 2 * 1024 * 1024

_SPORTS = {"fudbal": "Soccer", "football": "Soccer", "soccer": "Soccer",
           "kosarka": "Basketball", "basketball": "Basketball"}
_SPORT_NAMES = {"Soccer": "fudbal", "Basketball": "košarka"}
#: Folded name -> team id per sport, so common names need no search request.
_ALIASES: Dict[str, Dict[str, str]] = {
    "zvezda": {"Soccer": "133987", "Basketball": "136096"},
    "crvena zvezda": {"Soccer": "133987", "Basketball": "136096"},
    "partizan": {"Soccer": "133960", "Basketball": "136102"},
    "srbija": {"Soccer": "136140"},
    "reprezentacija": {"Soccer": "136140"},
    "orlovi": {"Soccer": "136140"},
}
#: League key -> (id, sport, display name).
_LEAGUES: Dict[str, Tuple[str, str, str]] = {
    "superliga": ("4671", "Soccer", "Superliga Srbije"),
    "euroleague": ("4546", "Basketball", "Evroliga"),
    "evroliga": ("4546", "Basketball", "Evroliga"),
}
_WEEKDAYS = ("ponedeljak", "utorak", "sreda", "četvrtak", "petak", "subota", "nedelja")
_MONTHS = ("januar", "februar", "mart", "april", "maj", "jun", "jul", "avgust", "septembar",
           "oktobar", "novembar", "decembar")


def _fold(text: object) -> str:
    text = unicodedata.normalize("NFKD", cyrillic_to_latin(str(text or "")).replace("đ", "dj"))
    text = "".join(c for c in text if not unicodedata.combining(c)).lower()
    return " ".join(text.replace("-", " ").split())


def _belgrade() -> tzinfo:
    try:
        from zoneinfo import ZoneInfo

        return ZoneInfo("Europe/Belgrade")
    except Exception:  # noqa: BLE001 - no tz database (e.g. Windows without tzdata)
        return timezone(timedelta(hours=1))


def _fetch(path: str, timeout: float) -> dict:
    """GET one API path; the body is read in chunks up to `_MAX_BYTES`."""
    url = f"{_API}/{path}"
    try:
        resp = requests.get(url, headers={"User-Agent": _UA, "Accept": "application/json"},
                            timeout=max(1.0, min(float(timeout), 30.0)), stream=True)
    except requests.Timeout as exc:
        raise ReachError(TIMEOUT, "TheSportsDB did not answer in time") from exc
    except requests.RequestException as exc:
        raise ReachError(UPSTREAM_BROKEN, f"network error: {exc}") from exc
    with resp:
        if resp.status_code == 429:
            raise ReachError(RATE_LIMITED, "HTTP 429 from TheSportsDB (free key: 30 requests "
                                           "a minute)", hint="Wait a minute and try again.")
        if resp.status_code >= 400:
            raise ReachError(UPSTREAM_BROKEN, f"HTTP {resp.status_code} from TheSportsDB")
        body = bytearray()
        try:
            for chunk in resp.iter_content(65536):
                body += chunk
                if len(body) > _MAX_BYTES:
                    raise ReachError(UPSTREAM_BROKEN, f"response exceeds {_MAX_BYTES} bytes")
        except requests.RequestException as exc:
            raise ReachError(UPSTREAM_BROKEN, f"network error: {exc}") from exc
    text = bytes(body).decode("utf-8", errors="replace").strip()
    if not text or text.startswith("error code"):
        raise ReachError(RATE_LIMITED, "TheSportsDB is limiting requests (free key: 30 a minute)",
                         hint="Wait a minute and try again.")
    try:
        data = json.loads(text)
    except json.JSONDecodeError:
        raise ReachError(UPSTREAM_BROKEN, "TheSportsDB answered with invalid JSON") from None
    if not isinstance(data, dict):
        raise ReachError(UPSTREAM_BROKEN, "TheSportsDB answered with an unexpected payload")
    return data


def _sport(value: Optional[str]) -> Optional[str]:
    if value in (None, ""):
        return None
    sport = _SPORTS.get(_fold(value))
    if sport is None:
        raise ReachError(BAD_INPUT, "sport must be fudbal or kosarka")
    return sport


def _kickoff(event: dict) -> Tuple[Optional[datetime], bool]:
    """Kick-off in UTC and whether its time of day is known."""
    stamp = str(event.get("strTimestamp") or "").strip()
    known = bool(stamp)
    if not stamp:
        day, clock = event.get("dateEvent"), str(event.get("strTime") or "")
        known = clock not in ("", "00:00:00")
        stamp = f"{day}T{clock if known else '00:00:00'}" if day else ""
    try:
        moment = datetime.fromisoformat(stamp.replace("Z", "").split("+")[0])
    except ValueError:
        return None, False
    return moment.replace(tzinfo=timezone.utc), known


def _when(moment: Optional[datetime], known: bool) -> str:
    if moment is None:
        return "termin nije objavljen"
    local = moment.astimezone(_belgrade()) if known else moment
    clock = f" u {local:%H:%M}" if known else ""
    return (f"{_WEEKDAYS[local.weekday()]}, {local.day}. {_MONTHS[local.month - 1]} "
            f"{local.year}.{clock}")


def _score(value: object) -> Optional[str]:
    return None if value in (None, "") else str(value)


def _event_item(event: dict, which: str, team: dict) -> dict:
    home, away = event.get("strHomeTeam") or "?", event.get("strAwayTeam") or "?"
    home_score, away_score = _score(event.get("intHomeScore")), _score(event.get("intAwayScore"))
    moment, known = _kickoff(event)
    if which == "last" and home_score is not None and away_score is not None:
        title = f"{home} {home_score}:{away_score} {away}"
    else:
        title = f"{home} – {away}"
    league = event.get("strLeague") or ""
    round_ = event.get("intRound")
    parts = [("Poslednja utakmica" if which == "last" else "Sledeća utakmica"), league]
    if round_ not in (None, "", "0"):
        parts.append(f"{round_}. kolo")
    parts.append(_when(moment, known))
    if event.get("strVenue"):
        parts.append(str(event["strVenue"]))
    return make_item(
        title=title,
        url=f"{_SITE}/event/{event.get('idEvent')}" if event.get("idEvent") else None,
        published_at=moment.strftime("%Y-%m-%dT%H:%M:%SZ") if moment else None,
        text=", ".join(p for p in parts if p),
        raw={"id": event.get("idEvent"), "kind": which, "team": team.get("strTeam"),
             "team_id": team.get("idTeam"), "sport": _SPORT_NAMES.get(str(team.get("strSport")),
                                                                      team.get("strSport")),
             "league": league or None, "home": home, "away": away,
             "home_score": home_score, "away_score": away_score,
             "status": event.get("strStatus") or None, "source": "thesportsdb"},
    )


def _points(n: int) -> str:
    if n % 10 == 1 and n % 100 != 11:
        return f"{n} bod"
    if 2 <= n % 10 <= 4 and not 12 <= n % 100 <= 14:
        return f"{n} boda"
    return f"{n} bodova"


def _int(value: object) -> int:
    try:
        return int(str(value))
    except (TypeError, ValueError):
        return 0


def _season(today: Optional[date] = None) -> str:
    today = today or datetime.now(_belgrade()).date()
    start = today.year if today.month >= 7 else today.year - 1
    return f"{start}-{start + 1}"


class SportChannel(Channel):
    name = "sport"
    description = (
        "Serbian sport: the latest result and next fixture of Crvena zvezda, Partizan "
        "(football and basketball), the national team or any club, and league tables "
        "(SuperLiga, EuroLeague), via TheSportsDB's free API"
    )
    level = "default"
    actions = (
        Action(
            "team",
            "Latest result and next fixture of a team: zvezda, partizan, srbija or any club "
            "name; --sport fudbal|kosarka (default both)",
            (
                Param("name", "team, e.g. zvezda, partizan, srbija, Vojvodina, KK Partizan"),
                Param("sport", "fudbal | kosarka (default both)", required=False),
            ),
            (("thesportsdb", "_team"),),
            live_test={"name": "partizan", "sport": "fudbal"},
        ),
        Action(
            "table",
            "League table: superliga (default) or euroleague",
            (
                Param("league", "superliga (default) | euroleague", required=False,
                      default="superliga"),
                Param("season", "season, e.g. 2026-2027 (default the current one)",
                      required=False),
                Param("limit", "how many places", required=False, type=int, default=20),
            ),
            (("thesportsdb", "_table"),),
            live_test={"limit": 3},
        ),
    )

    def can_handle(self, url: str) -> bool:
        return False

    def _teams(self, name: str, sport: Optional[str], timeout: float) -> List[dict]:
        folded = _fold(name)
        wanted = sport
        for prefix, kind in (("fk ", "Soccer"), ("kk ", "Basketball")):
            if folded.startswith(prefix):
                folded, wanted = folded[len(prefix):], wanted or kind
        alias = _ALIASES.get(folded)
        if alias:
            chosen = [(kind, team_id) for kind, team_id in alias.items()
                      if wanted in (None, kind)]
            if not chosen:
                raise ReachError(NOT_FOUND, f"no {_SPORT_NAMES[str(wanted)]} team for {name!r}")
            return [{"idTeam": team_id, "strSport": kind, "strTeam": None}
                    for kind, team_id in chosen]
        found = _fetch(f"searchteams.php?t={quote(name.strip())}", timeout).get("teams") or []
        teams = [t for t in found if isinstance(t, dict)
                 and t.get("strSport") in ("Soccer", "Basketball")
                 and wanted in (None, t.get("strSport"))]
        if not teams:
            raise ReachError(NOT_FOUND, f"no football or basketball team named {name!r} on "
                                        "TheSportsDB",
                             hint="Try the club's usual name, e.g. Vojvodina, Čukarički, "
                                  "KK Partizan.")
        return teams[:2]

    def _team(self, *, name: str, timeout: float, sport: Optional[str] = None) -> list:
        if not name.strip():
            raise ReachError(BAD_INPUT, "name is required")
        items: List[dict] = []
        for team in self._teams(name, _sport(sport), timeout):
            team_id = team["idTeam"]
            last = _fetch(f"eventslast.php?id={team_id}", timeout).get("results") or []
            upcoming = _fetch(f"eventsnext.php?id={team_id}", timeout).get("events") or []
            if team.get("strTeam") is None:
                sample = (last or upcoming or [{}])[0]
                team["strTeam"] = next(
                    (sample.get(k) for k in ("strHomeTeam", "strAwayTeam")
                     if sample.get(f"id{k[3:]}") == team_id), None) or name
            items += [_event_item(e, "last", team) for e in last[:1] if isinstance(e, dict)]
            items += [_event_item(e, "next", team) for e in upcoming[:1] if isinstance(e, dict)]
        if not items:
            raise ReachError(NOT_FOUND, f"no recent or upcoming matches for {name!r}")
        return items

    def _table(self, *, timeout: float, league: Optional[str] = "superliga",
               season: Optional[str] = None, limit: int = 20) -> list:
        key = _fold(league or "superliga").replace(" ", "")
        if key not in _LEAGUES:
            raise ReachError(BAD_INPUT, "league must be superliga or euroleague")
        league_id, _, label = _LEAGUES[key]
        chosen = (season or "").strip().replace("/", "-") or _season()
        rows = _fetch(f"lookuptable.php?l={league_id}&s={quote(chosen)}", timeout).get(
            "table") or []
        items = []
        for row in rows[:limit]:
            if not isinstance(row, dict):
                continue
            points = _int(row.get("intPoints"))
            played, win = _int(row.get("intPlayed")), _int(row.get("intWin"))
            draw, loss = _int(row.get("intDraw")), _int(row.get("intLoss"))
            record = f"{win}-{draw}-{loss}" if draw else f"{win}-{loss}"
            items.append(make_item(
                title=f"{row.get('strTeam')} — {_points(points)}, {row.get('intRank')}. mesto",
                url=f"{_SITE}/team/{row.get('idTeam')}" if row.get("idTeam") else None,
                published_at=(str(row.get("dateUpdated")).replace(" ", "T") + "Z")
                if row.get("dateUpdated") else None,
                text=f"{label} {chosen}: odigrano {played}, učinak {record}, "
                     f"{_int(row.get('intGoalsFor'))}:{_int(row.get('intGoalsAgainst'))}"
                     + (f", forma {row['strForm']}" if row.get("strForm") else ""),
                raw={"id": f"{league_id}|{chosen}|{row.get('idTeam')}",
                     "rank": _int(row.get("intRank")), "team": row.get("strTeam"),
                     "team_id": row.get("idTeam"), "points": points, "played": played,
                     "win": win, "draw": draw, "loss": loss,
                     "for": _int(row.get("intGoalsFor")),
                     "against": _int(row.get("intGoalsAgainst")),
                     "form": row.get("strForm") or None, "group": row.get("strGroup") or None,
                     "league": label, "season": chosen, "source": "thesportsdb"},
            ))
        if not items:
            raise ReachError(NOT_FOUND, f"no {label} table for {chosen}")
        return items
