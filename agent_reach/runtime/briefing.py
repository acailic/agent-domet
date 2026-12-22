# -*- coding: utf-8 -*-
"""`aividi briefing`: one daily overview from several channels in one envelope.

Sections, in order: Serbian news (`news latest`), the NBS exchange rates
(`kurs rates`), the weather and air quality for a place (`vreme forecast`,
`vreme air`, only with ``city``) and planned power outages for a street
(`struja search`, only with ``street``; ``area`` narrows it to one EPS area). AIvidi keeps no profile: the agent
passes the user's city, street and currencies from its own memory. The sections
run in parallel; each item carries ``raw.section`` (channel) and ``raw.action``.
``meta.sections`` lists every section with its status and, for a failed one, its
error; NOT_FOUND counts as an empty section (no outage on that street is an
answer), and the briefing still succeeds as long as one section returned. With ``new`` the news and
power-outage sections show only what earlier briefings with the same arguments
have not shown (`runtime/seen.py`).
"""

from __future__ import annotations

import time
from concurrent.futures import ThreadPoolExecutor
from typing import Callable, Dict, List, Optional, Tuple

from agent_reach.channels.base import Channel

from .dispatch import run_action
from .result import BAD_INPUT, NOT_FOUND, UPSTREAM_BROKEN, ReachError, envelope

DEFAULT_CURRENCIES = "eur,usd,chf"
DEFAULT_NEWS = 5
_STRUJA_LIMIT = 10
#: Sections whose items are news-like and can be filtered with `new`.
_NEW_SECTIONS = frozenset({("news", "latest"), ("struja", "search")})

Call = Tuple[str, str, Dict[str, object]]


def plan(*, city: Optional[str], street: Optional[str], currency: Optional[str],
         source: Optional[str], news: int, area: Optional[str] = None) -> List[Call]:
    """The (channel, action, params) calls of one briefing, in display order."""
    if news < 1:
        raise ReachError(BAD_INPUT, f"news must be 1 or more, got {news}",
                         hint="Use --news 1 or more, or leave it out for the default (5).")
    news_params: Dict[str, object] = {"limit": news}
    if source:
        news_params["source"] = source
    calls: List[Call] = [("news", "latest", news_params),
                         ("kurs", "rates", {"currency": currency or DEFAULT_CURRENCIES})]
    if city:
        calls += [("vreme", "forecast", {"place": city, "days": 1}),
                  ("vreme", "air", {"place": city})]
    if street:
        struja: Dict[str, object] = {"query": street, "limit": _STRUJA_LIMIT}
        if area:
            struja["region"] = area
        calls.append(("struja", "search", struja))
    return calls


def build(lookup: Callable[[str], Optional[Channel]], *, city: Optional[str] = None,
          street: Optional[str] = None, area: Optional[str] = None,
          currency: Optional[str] = None, source: Optional[str] = None,
          news: int = DEFAULT_NEWS, new: bool = False, timeout: float = 30.0) -> dict:
    """Run every section of the briefing and merge them into one envelope."""
    from .seen import only_new

    started = time.monotonic()
    try:
        calls = plan(city=city, street=street, currency=currency, source=source, news=news,
                     area=area)
    except ReachError as exc:
        return envelope(channel=None, action="briefing", error=exc)

    def run(call: Call) -> dict:
        name, action, params = call
        channel = lookup(name)
        if channel is None:
            return envelope(channel=name, action=action,
                            error=ReachError(UPSTREAM_BROKEN, f"channel {name} is not available"))
        return run_action(channel, action, dict(params), timeout=timeout)

    with ThreadPoolExecutor(max_workers=len(calls)) as pool:
        results = list(pool.map(run, calls))

    items: List[dict] = []
    sections: List[dict] = []
    warnings: List[str] = []
    for (name, action, params), payload in zip(calls, results):
        if new and (name, action) in _NEW_SECTIONS:
            # Own ledger entries: a `news latest --new` run does not empty the briefing.
            payload = only_new(payload, f"briefing/{name}", action, params)
        meta = payload.get("meta") or {}
        section: Dict[str, object] = {"channel": name, "action": action,
                                      "ok": bool(payload.get("ok"))}
        if payload.get("ok"):
            found = payload.get("items") or []
            section["count"] = len(found)
            if "new" in meta:
                section["new"] = meta["new"]
            for item in found:
                raw = item.get("raw") if isinstance(item.get("raw"), dict) else {}
                items.append({**item, "raw": {**raw, "section": name, "action": action}})
        elif (payload.get("error") or {}).get("code") == NOT_FOUND:
            # Nothing to report is an answer here: no outage on the street, no news.
            section.update(ok=True, count=0)
        else:
            section["error"] = payload.get("error") or {}
        warnings += [w for w in meta.get("warnings") or [] if isinstance(w, str)]
        sections.append(section)

    elapsed = int((time.monotonic() - started) * 1000)
    if not any(section["ok"] for section in sections):
        first = next(s["error"] for s in sections if not s["ok"])
        out = envelope(channel=None, action="briefing", elapsed_ms=elapsed,
                       error=ReachError(str(first.get("code") or UPSTREAM_BROKEN),
                                        f"every briefing section failed; first: "
                                        f"{first.get('message')}", hint=first.get("hint")))
    else:
        out = envelope(channel=None, action="briefing", items=items, elapsed_ms=elapsed)
    out["meta"]["sections"] = sections
    if warnings:
        out["meta"]["warnings"] = warnings
    return out
