# -*- coding: utf-8 -*-
"""Plain-text rendering of action results for people in a terminal (`--text`).

JSON stays the default output and the contract for agents; this module only turns one
action envelope into numbered, readable results. Labels follow the UI language; the
content (titles, texts, error messages, hints) is shown as it came, with terminal
control sequences removed because it comes from other sites.
"""

from __future__ import annotations

import re
from typing import List, Optional

from .i18n import message, ui_lang

#: ANSI CSI and OSC sequences, then any other two-character escape.
_ESCAPES = re.compile(r"\x1b\[[0-?]*[ -/]*[@-~]|\x1b\][^\x07\x1b\n]*(?:\x07|\x1b\\)?|\x1b[^\n]?")
#: C0 controls except tab and newline, DEL, and C1 controls.
_CONTROLS = re.compile(r"[\x00-\x08\x0b-\x1f\x7f-\x9f]")
_INDENT = "   "


def clean(text: object) -> str:
    """Untrusted text without terminal control sequences; line breaks and tabs stay."""
    if text is None:
        return ""
    value = str(text).replace("\r\n", "\n")
    return _CONTROLS.sub("", _ESCAPES.sub("", value))


def _item_lines(number: int, item: object, lang: str) -> List[str]:
    if not isinstance(item, dict):
        return [f"{number}. {clean(item)}"]
    title = clean(item.get("title")).strip() or message("untitled", lang)
    lines = [f"{number}. {title}"]
    url = clean(item.get("url")).strip()
    if url:
        lines.append(_INDENT + url)
    byline = " · ".join(part for part in (clean(item.get("author")).strip(),
                                          clean(item.get("published_at")).strip()) if part)
    if byline:
        lines.append(_INDENT + byline)
    text = clean(item.get("text")).strip("\n")
    if text.strip():
        lines.append("")
        lines += [(_INDENT + line) if line.strip() else "" for line in text.split("\n")]
    return lines


def _notes(meta: dict, lang: str) -> List[str]:
    notes = []
    access = meta.get("access")
    if isinstance(access, dict) and isinstance(access.get("note"), str) and access["note"].strip():
        notes.append(access["note"])
    warnings = meta.get("warnings")
    if isinstance(warnings, list):
        notes += [w for w in warnings if isinstance(w, str) and w.strip()]
    return [f"{message('note', lang)}: {clean(note).strip()}" for note in notes]


def render(payload: dict, lang: Optional[str] = None) -> str:
    """One action envelope as plain text, ending in a single newline."""
    lang = lang or ui_lang()
    meta = payload.get("meta")
    meta = meta if isinstance(meta, dict) else {}
    lines: List[str] = []
    if payload.get("ok"):
        items = payload.get("items") or []
        if not items:
            lines.append(message("no_results", lang))
        for number, item in enumerate(items, 1):
            if number > 1:
                lines.append("")
            lines += _item_lines(number, item, lang)
        notes = _notes(meta, lang)
        if notes:
            lines += ["", *notes]
    else:
        error = payload.get("error")
        error = error if isinstance(error, dict) else {}
        lines.append(f"{message('error', lang)}: {clean(error.get('code')) or '?'}")
        text = clean(error.get("message")).strip()
        if text:
            lines.append(text)
        hint = clean(error.get("hint")).strip()
        if hint:
            lines.append(f"{message('next_step', lang)}: {hint}")
    update = meta.get("update")
    if isinstance(update, dict) and update.get("latest"):
        lines += ["", message("update_available", lang).format(
            current=clean(update.get("current")), latest=clean(update.get("latest")))]
    return "\n".join(lines).rstrip("\n") + "\n"
