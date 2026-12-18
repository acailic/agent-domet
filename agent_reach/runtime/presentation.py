# -*- coding: utf-8 -*-
"""Readable rendering of action results for people (`--text`).

JSON stays the default output and the contract for agents; this module only turns one
action envelope into numbered, readable results. Labels follow the UI language; the
content (titles, texts, error messages, hints) is shown as it came, with terminal
control sequences removed because it comes from other sites.

Two layouts: plain (pipes and files; stable, one item field per line) and pretty (an
interactive terminal: a header, colours, text wrapped to the window, local dates).
`terminal_style()` picks one; `NO_COLOR` turns colours off and `FORCE_COLOR` turns the
pretty layout on outside a terminal.
"""

from __future__ import annotations

import os
import re
import shutil
import sys
import textwrap
from dataclasses import dataclass
from datetime import datetime
from typing import IO, List, Optional

from .i18n import message, ui_lang

#: ANSI CSI and OSC sequences, then any other two-character escape.
_ESCAPES = re.compile(r"\x1b\[[0-?]*[ -/]*[@-~]|\x1b\][^\x07\x1b\n]*(?:\x07|\x1b\\)?|\x1b[^\n]?")
#: C0 controls except tab and newline, DEL, and C1 controls.
_CONTROLS = re.compile(r"[\x00-\x08\x0b-\x1f\x7f-\x9f]")
_INDENT = "   "
#: SGR codes by role; only the renderer's own labels are coloured, never content as such.
_SGR = {
    "number": "1;36",
    "title": "1",
    "url": "36",
    "meta": "2",
    "header": "2",
    "error": "1;31",
    "label": "33",
}
_MAX_WIDTH = 100
_MIN_WIDTH = 40


@dataclass(frozen=True)
class Style:
    """Layout of `render`: plain by default; pretty for an interactive terminal."""

    pretty: bool = False
    color: bool = False
    width: int = _MAX_WIDTH
    rule: str = "─"


PLAIN = Style()


def clean(text: object) -> str:
    """Untrusted text without terminal control sequences; line breaks and tabs stay."""
    if text is None:
        return ""
    value = str(text).replace("\r\n", "\n")
    return _CONTROLS.sub("", _ESCAPES.sub("", value))


def _env_on(name: str) -> bool:
    return os.environ.get(name, "") not in ("", "0")


def _ansi_ok() -> bool:
    """Whether the console shows ANSI colours; Windows needs them switched on first."""
    if sys.platform != "win32":
        return os.environ.get("TERM") != "dumb"
    try:
        import ctypes

        kernel32 = ctypes.windll.kernel32
        handle = kernel32.GetStdHandle(-11)  # STD_OUTPUT_HANDLE
        mode = ctypes.c_uint32()
        if not kernel32.GetConsoleMode(handle, ctypes.byref(mode)):
            return False
        return bool(kernel32.SetConsoleMode(handle, mode.value | 0x0004))  # VT processing
    except (AttributeError, OSError):
        return False


def terminal_style(stream: Optional[IO[str]] = None) -> Style:
    """Pretty layout for an interactive terminal (or `FORCE_COLOR`), plain otherwise."""
    stream = stream or sys.stdout
    try:
        interactive = bool(stream.isatty())
    except (AttributeError, ValueError):
        interactive = False
    forced = _env_on("FORCE_COLOR") or _env_on("CLICOLOR_FORCE")
    if not (interactive or forced):
        return PLAIN
    color = not os.environ.get("NO_COLOR") and (forced or _ansi_ok())
    columns = shutil.get_terminal_size((_MAX_WIDTH, 24)).columns
    try:
        "─·".encode(getattr(stream, "encoding", None) or "utf-8")
        rule = "─"
    except (UnicodeEncodeError, LookupError):
        rule = "-"
    return Style(pretty=True, color=bool(color),
                 width=max(_MIN_WIDTH, min(columns, _MAX_WIDTH)), rule=rule)


def _paint(text: str, role: str, style: Style) -> str:
    if not style.color or not text:
        return text
    return f"\x1b[{_SGR[role]}m{text}\x1b[0m"


def _wrap(text: str, width: int) -> List[str]:
    """One paragraph line wrapped to `width`; long words such as URLs are never split."""
    return textwrap.wrap(text, max(width, 20), break_long_words=False,
                         break_on_hyphens=False) or [""]


def _local_date(value: str, lang: str) -> str:
    """An ISO timestamp in local time ("18.12.2026. 10:00" / "2026-12-18 10:00")."""
    try:
        moment = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return value
    if len(value) <= 10:
        return moment.strftime("%d.%m.%Y." if lang == "sr" else "%Y-%m-%d")
    if moment.tzinfo is not None:
        moment = moment.astimezone()
    return moment.strftime("%d.%m.%Y. %H:%M" if lang == "sr" else "%Y-%m-%d %H:%M")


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


def _pretty_item_lines(number: int, item: object, lang: str, style: Style,
                       indent: str) -> List[str]:
    """The same fields as `_item_lines`, wrapped to the terminal and coloured."""
    if not isinstance(item, dict):
        item = {"title": clean(item)}
    body = style.width - len(indent)
    title = clean(item.get("title")).strip() or message("untitled", lang)
    head = f"{number}.".ljust(len(indent))
    lines = [(_paint(head, "number", style) if i == 0 else indent) + _paint(part, "title", style)
             for i, part in enumerate(_wrap(" ".join(title.split()), body))]
    url = clean(item.get("url")).strip()
    if url:
        lines.append(indent + _paint(url, "url", style))
    published = clean(item.get("published_at")).strip()
    byline = " · ".join(part for part in (clean(item.get("author")).strip(),
                                          _local_date(published, lang) if published else "")
                        if part)
    if byline:
        lines += [indent + _paint(part, "meta", style) for part in _wrap(byline, body)]
    text = clean(item.get("text")).strip("\n")
    if text.strip():
        lines.append("")
        for line in text.split("\n"):
            lines += [indent + part if part else "" for part in _wrap(line, body)]
    return lines


def _notes(meta: dict, lang: str, style: Style = PLAIN) -> List[str]:
    notes = []
    access = meta.get("access")
    if isinstance(access, dict) and isinstance(access.get("note"), str) and access["note"].strip():
        notes.append(access["note"])
    warnings = meta.get("warnings")
    if isinstance(warnings, list):
        notes += [w for w in warnings if isinstance(w, str) and w.strip()]
    label = _paint(message("note", lang), "label", style)
    return [f"{label}: {clean(note).strip()}" for note in notes]


def _header(payload: dict, meta: dict, count: int, lang: str, style: Style) -> List[str]:
    from .onboarding import _DISPLAY_NAMES

    channel = clean(payload.get("channel")).strip()
    names = _DISPLAY_NAMES.get(channel)
    parts = [names[lang] if names else channel, clean(payload.get("action")).strip()]
    parts = [part for part in parts if part]
    parts.append(f"{message('results', lang)}: {count}")
    elapsed = meta.get("elapsed_ms")
    if isinstance(elapsed, (int, float)) and not isinstance(elapsed, bool):
        parts.append(f"{elapsed / 1000:.1f} s")
    text = " · ".join(parts) if style.rule == "─" else " - ".join(parts)
    return [_paint(text, "header", style),
            _paint(style.rule * min(style.width, len(text)), "header", style), ""]


def render(payload: dict, lang: Optional[str] = None, style: Style = PLAIN) -> str:
    """One action envelope as readable text, ending in a single newline."""
    lang = lang or ui_lang()
    meta = payload.get("meta")
    meta = meta if isinstance(meta, dict) else {}
    lines: List[str] = []
    if payload.get("ok"):
        items = payload.get("items") or []
        if style.pretty:
            lines += _header(payload, meta, len(items), lang, style)
        if not items:
            lines.append(message("no_results", lang))
        indent = " " * max(len(_INDENT), len(f"{len(items)}. "))
        for number, item in enumerate(items, 1):
            if number > 1:
                lines.append("")
            lines += (_pretty_item_lines(number, item, lang, style, indent) if style.pretty
                      else _item_lines(number, item, lang))
        notes = _notes(meta, lang, style)
        if notes:
            lines += ["", *notes]
    else:
        error = payload.get("error")
        error = error if isinstance(error, dict) else {}
        label = _paint(message("error", lang), "error", style)
        lines.append(f"{label}: {clean(error.get('code')) or '?'}")
        text = clean(error.get("message")).strip()
        if text:
            lines.append(text)
        hint = clean(error.get("hint")).strip()
        if hint:
            lines.append(f"{_paint(message('next_step', lang), 'label', style)}: {hint}")
    update = meta.get("update")
    if isinstance(update, dict) and update.get("latest"):
        notice = message("update_available", lang).format(
            current=clean(update.get("current")), latest=clean(update.get("latest")))
        lines += ["", _paint(notice, "label", style)]
    return "\n".join(lines).rstrip("\n") + "\n"
