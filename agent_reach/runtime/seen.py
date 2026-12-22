# -*- coding: utf-8 -*-
"""`--new`: return only the items an earlier run of the same request did not return.

The ledger is ``~/.agent-reach/seen.json``, owner-only, registered for uninstall. It
keeps, per request (channel, action and parameters except ``limit``), a short hash of
every item it has returned; it never stores the query text, titles or URLs. The first
run of a request returns everything and starts its record. Caps keep the file small:
``_MAX_IDS`` hashes per request and ``_MAX_REQUESTS`` requests, oldest dropped first.
"""

from __future__ import annotations

import hashlib
import json
import time
from pathlib import Path
from typing import Callable, List, Tuple, TypeVar

from agent_reach.utils.paths import (
    PrivatePathError,
    atomic_write_private_text,
    make_private_dir,
    read_small_text_no_follow,
)

from . import state
from .result import ReachError

T = TypeVar("T")
_MAX_IDS = 500
_MAX_REQUESTS = 100
_MAX_BYTES = 2 * 1024 * 1024
#: Parameters that change how many items come back, not which request this is.
_IGNORED_PARAMS = frozenset({"limit"})


def ledger_path() -> Path:
    return state.root() / "seen.json"


def _load() -> dict:
    try:
        text = read_small_text_no_follow(ledger_path(), max_bytes=_MAX_BYTES)
        data = json.loads(text) if text else {}
    except (OSError, ValueError, PrivatePathError):
        data = {}
    if not isinstance(data, dict) or not isinstance(data.get("requests"), dict):
        data = {"version": 1, "requests": {}}
    return data


def _mutate(change: Callable[[dict], T]) -> T:
    from .browser_binding import execution_lock

    for _ in range(100):
        try:
            with execution_lock("reach-seen-write"):
                data = _load()
                result = change(data)
                make_private_dir(state.root())
                atomic_write_private_text(ledger_path(), json.dumps(data, ensure_ascii=False))
                return result
        except ReachError as exc:
            if exc.code != "BUSY":
                raise
            time.sleep(0.05)
    raise ReachError("BUSY", "the --new ledger is being updated by another command")


def request_key(channel: str, action: str, params: dict) -> str:
    """The same request gets the same key, whatever its limit or parameter order.

    Unset parameters (None) do not count, so `--source x` and no source differ but
    an omitted option and its absence are the same request.
    """
    relevant = {k: v for k, v in sorted(params.items())
                if k not in _IGNORED_PARAMS and v is not None}
    text = json.dumps([channel, action, relevant], sort_keys=True, default=str,
                      ensure_ascii=False)
    return hashlib.sha256(text.encode()).hexdigest()[:16]


def item_id(item: object) -> str:
    """A short hash of what identifies an item.

    A channel-supplied ``raw.id`` wins (with the URL), because several items can
    share one page: every outage on an EPS page, every rate on the NBS list. Without
    one, the URL, title and date together identify the item, so a second item on a
    known page is still new.
    """
    if not isinstance(item, dict):
        basis = json.dumps(item, sort_keys=True, default=str)
    elif isinstance(item.get("raw"), dict) and item["raw"].get("id") is not None:
        basis = f"id:{item['raw']['id']}|url:{item.get('url')}"
    else:
        basis = f"url:{item.get('url')}|title:{item.get('title')}|{item.get('published_at')}"
    return hashlib.sha256(basis.encode()).hexdigest()[:16]


def _remember(data: dict, key: str, channel: str, action: str,
              ids: List[str]) -> Tuple[bool, set]:
    requests = data["requests"]
    entry = requests.get(key)
    first = not isinstance(entry, dict)
    before = set(entry.get("ids") or []) if not first else set()
    old = list(entry.get("ids") or []) if not first else []
    requests[key] = {"channel": channel, "action": action, "at": state.now(),
                     "ids": list(dict.fromkeys(ids + old))[:_MAX_IDS]}
    if len(requests) > _MAX_REQUESTS:
        for stale in sorted(requests, key=lambda k: str(requests[k].get("at")))[
                :len(requests) - _MAX_REQUESTS]:
            del requests[stale]
    return first, before


def only_new(payload: dict, channel: str, action: str, params: dict) -> dict:
    """Drop the items an earlier run of this request returned; record the rest.

    A failed result is returned untouched and leaves the ledger as it was. ``meta.new``
    says whether this was the first run and how many items were new or already seen.
    """
    if not payload.get("ok"):
        return payload
    items = list(payload.get("items") or [])
    ids = [item_id(item) for item in items]
    meta = payload.setdefault("meta", {})
    try:
        state.remember_path(ledger_path(), "--new ledger")
        first, before = _mutate(
            lambda data: _remember(data, request_key(channel, action, params), channel, action,
                                   ids))
    except (OSError, PrivatePathError, ValueError) as exc:
        meta.setdefault("warnings", []).append(
            f"--new could not use its ledger ({exc}); showing every item")
        return payload
    fresh = items if first else [item for item, i in zip(items, ids) if i not in before]
    payload["items"] = fresh
    meta["new"] = {"first_run": first, "new": len(fresh), "seen_before": len(items) - len(fresh)}
    return payload
