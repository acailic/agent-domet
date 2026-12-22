"""Unified entry for AIvidi.

Agent commands:      <channel> <action>, read <url>, channels
Management commands: setup, add, remove, login, logout, browser, skill, doctor,
                     check, update, uninstall, configure, version

Everything prints one JSON object to stdout so agents never parse prose; logs
go to stderr. Exit code 0 = ok, 1 = error. Exceptions for humans: `help`, and
`--text` on <channel> <action>, read, setup, doctor and check (readable text in the
UI language; the exit code stays the same). `login` shows the upstream's interactive
output (QR codes, prompts) on stderr so stdout still carries only the JSON.

When a newer release is known (cached by an explicit update --check), every JSON object carries meta.update = {current, latest, notes}.
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from typing import Dict, List, Optional, Sequence, cast

from agent_reach.channels import canonical_name, get_all_channels
from agent_reach.channels.base import Action, Channel
from agent_reach.utils.process import utf8_subprocess_env

from . import browser
from .dispatch import DEFAULT_TIMEOUT, find_action, run_action
from .i18n import MESSAGES, message, ui_lang
from .result import (
    BAD_INPUT,
    DEFAULT_HINTS,
    NEED_SETUP,
    SCHEMA_VERSION,
    UPSTREAM_BROKEN,
    ReachError,
    envelope,
)
from .sessions import clear_session, has_login_state, import_legacy_state, session_env

_MANAGEMENT = (
    "setup", "add", "remove", "update", "doctor", "uninstall", "configure", "version",
)

#: Budget for rebuilding a session after a native login exited 0 with no credential.
_RECOVER_TIMEOUT = 30.0

HELP_EN = """aividi — internet access for AI agents (JSON output; --text for people)

For agents:
  aividi channels                    list channels, actions, params
  aividi <channel> <action> [args] [--text]   e.g. aividi github search python
  aividi read <url> [--text]         read a link with the matching channel
  --text                                  readable output instead of JSON (same exit code);
                                          colours in a terminal, NO_COLOR=1 turns them off
  --new                                   only items an earlier run of the same request did not return
  aividi briefing [--city PLACE] [--street STREET [--area beograd]] [--currency eur,usd]
                       [--new] [--text]   news, NBS rates, weather and air, power outages in one
  Search/read try declared public web routes first; --backend selects a site tool
  --backend public-web                  public access only; no browser fallback

For the user:
  aividi setup [--text [--details]]  install defaults and skill; --text prints a short receipt, --details the full table
  aividi add <channel>               install channel dependencies and prepare its browser
  aividi remove <channel>            remove a channel (defaults too) and what only it used
  aividi login|logout <channel>      log in (the user does it) / forget the login
  aividi browser setup|status|stop   headless shared browser; login opens a window
  aividi browser profiles|use ID    choose an existing local login source
  aividi skill [link|unlink <dir>]   where the agent skill is; link it for another AI, or unlink one for good
  aividi doctor [--text]             status of every channel and installed tool versions (no network)
  aividi check [channel] [--text]    live-test channels; --search tests search/jobs only
  aividi update [--check]            upgrade AIvidi, every added channel's tools and the skill
  aividi configure <key> [value]     groq-key | openai-key | proxy | github-token | browser-port
  aividi uninstall [--dry-run]       remove everything AIvidi installed
"""

HELP_SR = """aividi — pristup internetu za AI agente (JSON izlaz; --text za ljude)

Za agente:
  aividi channels                    lista kanala, akcija i parametara
  aividi <kanal> <akcija> [argumenti] [--text]   npr. aividi news latest --limit 5
  aividi read <url> [--text]         čita link kanalom koji ga prepoznaje
  --text                                  čitljiv ispis umesto JSON-a (isti izlazni kod);
                                          boje u terminalu, NO_COLOR=1 ih isključuje
  --new                                   samo ono što isti upit ranije nije vratio
  aividi briefing [--city MESTO] [--street ULICA [--area beograd]] [--currency eur,usd]
                       [--new] [--text]   vesti, kurs NBS, vreme i vazduh, isključenja struje odjednom
  Pretraga i čitanje prvo idu javnim web putem; --backend bira alat sajta
  --backend public-web                  samo javni pristup, bez pregledača

Za korisnika:
  aividi setup [--text [--details]]  instalira podrazumevane kanale i skill; --text ispisuje kratku potvrdu, --details punu tabelu
  aividi add <kanal>                 instalira zavisnosti kanala i priprema pregledač
  aividi remove <kanal>              uklanja kanal (i podrazumevani) i ono što je samo on koristio
  aividi login|logout <kanal>        prijava (prijavljujete se vi) / zaboravljanje prijave
  aividi browser setup|status|stop   deljeni pregledač bez prozora; prijava otvara prozor
  aividi browser profiles|use ID     izbor postojećeg lokalnog izvora prijave
  aividi skill [link|unlink <dir>]   gde je skill za agenta; poveže ga sa drugim AI-jem ili trajno ukloni
  aividi doctor [--text]             status svih kanala i verzije instaliranih alata (bez mreže)
  aividi check [kanal] [--text]      proba kanala uživo; --search proverava samo pretragu/poslove
  aividi update [--check]            nadogradnja AIvidi-a, alata dodatih kanala i skill-a
  aividi configure <ključ> [vrednost] groq-key | openai-key | proxy | github-token | browser-port
  aividi uninstall [--dry-run]       uklanja sve što je AIvidi instalirao
"""

#: Backwards-compatible name: the English edition.
HELP = HELP_EN


def help_text(lang: Optional[str] = None) -> str:
    """`aividi help` in the UI language."""
    return HELP_SR if (lang or ui_lang()) == "sr" else HELP_EN


def unified_channels() -> List[Channel]:
    """Channels exposed on the command line."""
    return get_all_channels()


def _channel(name: str) -> Optional[Channel]:
    return next((ch for ch in unified_channels() if ch.name == canonical_name(name)), None)


def _mgmt(action: str, fn, *args, **kwargs) -> int:
    """Run a management function and print {schema_version, ok, action, result, error}."""
    try:
        result, error = fn(*args, **kwargs), None
    except ReachError as err:
        result = None
        error = {"code": err.code, "message": err.message, "hint": err.hint or DEFAULT_HINTS.get(err.code, "")}
    return _emit({"schema_version": SCHEMA_VERSION, "ok": error is None, "action": action,
                  "result": result, "error": error})


class _ArgError(Exception):
    pass


class _Parser(argparse.ArgumentParser):
    """argparse that raises instead of printing usage and exiting."""

    def error(self, message: str):
        raise _ArgError(message)


#: Attach meta.update to JSON output (off for `update`, which reports versions itself).
_SHOW_NOTICE = True


def _emit(payload: dict, text: bool = False) -> int:
    """Print one result: JSON by default, readable text with `text` (same exit code)."""
    if _SHOW_NOTICE:
        from .update_notice import notice

        info = notice()
        if info:
            meta = payload.get("meta")
            payload["meta"] = {**(meta if isinstance(meta, dict) else {}), "update": info}
    encoding = getattr(sys.stdout, "encoding", None) or "utf-8"
    if text:
        from .presentation import render, terminal_style

        output = render(payload, style=terminal_style(sys.stdout))
        try:
            output.encode(encoding)
        except UnicodeEncodeError:
            output = output.encode(encoding, errors="replace").decode(encoding)
        sys.stdout.write(output)
    else:
        output = json.dumps(payload, ensure_ascii=False)
        try:
            output.encode(encoding)
        except UnicodeEncodeError:
            output = json.dumps(payload, ensure_ascii=True)
        sys.stdout.write(output + "\n")
    sys.stdout.flush()
    return 0 if payload.get("ok") else 1


def _take_flags(args: Sequence[str], *names: str) -> tuple:
    """Remove the given local flags before the first `--`; from `--` on, all stays literal."""
    rest: List[str] = []
    found: set = set()
    for index, arg in enumerate(args):
        if arg == "--":
            rest.extend(args[index:])
            break
        if arg in names:
            found.add(arg)
        else:
            rest.append(arg)
    return rest, found


def _take_text_flag(args: Sequence[str]) -> tuple:
    """Remove `--text` before the first `--`; everything from `--` on stays literal."""
    rest, found = _take_flags(args, "--text")
    return rest, "--text" in found


def _usage(channel: Channel, action: Action) -> str:
    parts = ["aividi", channel.name, action.name]
    for p in action.params:
        parts.append(f"<{p.name}>" if p.required else f"[--{p.name} {p.name.upper()}]")
    return " ".join(parts)


def _bad_input(channel: Optional[str], action: Optional[str], message: str,
               text: bool = False) -> int:
    return _emit(envelope(channel=channel, action=action, error=ReachError(BAD_INPUT, message)),
                 text)


def _parse_action_args(action: Action, args: Sequence[str]) -> Dict[str, object]:
    parser = _Parser(prog=action.name, add_help=False)
    for p in action.params:
        if p.required:
            # Join extra words so an unquoted multi-word query still works.
            parser.add_argument(p.name, nargs="+" if p.type is str else None)
        else:
            parser.add_argument(f"--{p.name}", dest=p.name, default=None)
    parser.add_argument("--backend", choices=[b[0] for b in action.backends] +
                        (["public-web"] if action.public_web else []), default=None)
    parser.add_argument("--timeout", type=float, default=action.timeout or DEFAULT_TIMEOUT)
    ns = vars(parser.parse_args(list(args)))
    for p in action.params:
        if p.required and p.type is str and isinstance(ns.get(p.name), list):
            ns[p.name] = " ".join(ns[p.name])
    return ns


def _cmd_action(channel: Channel, args: Sequence[str]) -> int:
    args, flags = _take_flags(args, "--text", "--new")
    text, new = "--text" in flags, "--new" in flags
    if not args or args[0].startswith("-"):
        valid = ", ".join(a.name for a in channel.actions)
        return _bad_input(channel.name, None, f"missing action for {channel.name}; valid: {valid}",
                          text)
    action = find_action(channel, args[0])
    if action is None:
        # Let run_action produce the standard unknown-action envelope.
        return _emit(run_action(channel, args[0], {}), text)
    try:
        ns = _parse_action_args(action, args[1:])
    except _ArgError as exc:
        return _bad_input(channel.name, action.name, f"{exc}; usage: {_usage(channel, action)}",
                          text)
    timeout = cast(float, ns.pop("timeout"))
    backend = cast(Optional[str], ns.pop("backend"))
    payload = run_action(channel, action.name, ns, timeout=timeout, only_backend=backend)
    if new:
        from .seen import only_new

        payload = only_new(payload, channel.name, action.name, ns)
    return _emit(payload, text)


def _cmd_briefing(args: Sequence[str]) -> int:
    from .briefing import DEFAULT_NEWS, build

    args, flags = _take_flags(args, "--text", "--new")
    text = "--text" in flags
    parser = _Parser(prog="briefing", add_help=False)
    parser.add_argument("--city", default=None)
    parser.add_argument("--street", default=None)
    parser.add_argument("--area", default=None)
    parser.add_argument("--currency", default=None)
    parser.add_argument("--source", default=None)
    parser.add_argument("--news", type=int, default=DEFAULT_NEWS)
    parser.add_argument("--timeout", type=float, default=DEFAULT_TIMEOUT)
    try:
        ns = parser.parse_args(list(args))
    except _ArgError as exc:
        return _bad_input(None, "briefing", f"{exc}; usage: aividi briefing [--city PLACE] "
                          "[--street STREET [--area AREA]] [--currency eur,usd] "
                          "[--source SOURCE] [--news N] [--new] [--text]", text)
    channels = {ch.name: ch for ch in unified_channels()}
    return _emit(build(channels.get, city=ns.city, street=ns.street, area=ns.area,
                       currency=ns.currency,
                       source=ns.source, news=ns.news, new="--new" in flags,
                       timeout=ns.timeout), text)


def _cmd_read(args: Sequence[str]) -> int:
    args, text = _take_text_flag(args)
    parser = _Parser(prog="read", add_help=False)
    parser.add_argument("url")
    parser.add_argument("--backend", default=None)
    parser.add_argument("--timeout", type=float, default=DEFAULT_TIMEOUT)
    try:
        ns = parser.parse_args(list(args))
    except _ArgError as exc:
        return _bad_input(None, "read", f"{exc}; usage: aividi read <url>", text)
    readers = [ch for ch in unified_channels() if find_action(ch, "read")]
    specific = [ch for ch in readers if ch.name != "web"]
    target = next((ch for ch in specific if ch.can_handle(ns.url)), None)
    if target is not None and target.name == "reddit" and ns.backend in ("jina", "exa"):
        target = next((ch for ch in readers if ch.name == "web"), None) or target
    target = target or next((ch for ch in readers if ch.name == "web"), None)
    if target is None:
        return _bad_input(None, "read", "no channel can read this URL", text)
    return _emit(run_action(target, "read", {"target": ns.url}, timeout=ns.timeout,
                            only_backend=ns.backend), text)


def _cmd_channels(_args: Sequence[str]) -> int:
    channels = []
    for ch in unified_channels():
        channels.append(
            {
                "name": ch.name,
                "description": ch.description,
                "level": ch.level,
                "login": _login_info(ch),
                "actions": [
                    {
                        "name": a.name,
                        "help": a.help,
                        "usage": _usage(ch, a),
                        "params": [
                            {
                                "name": p.name,
                                "help": p.help,
                                "required": p.required,
                                "type": p.type.__name__,
                                "default": p.default,
                            }
                            for p in a.params
                        ],
                        "backends": [label for label, _ in a.backends],
                        "public_web": list(a.public_web),
                    }
                    for a in ch.actions
                ],
            }
        )
    return _emit(
        {
            "schema_version": SCHEMA_VERSION,
            "ok": True,
            "commands": {
                "read": "aividi read <url>  (picks the channel from the URL)",
                "action": "aividi <channel> <action> [args] [--timeout SECONDS]",
            },
            "channels": channels,
        }
    )


def _cmd_check(args: Sequence[str]) -> int:
    from . import manage

    parser = _Parser(prog="check", add_help=False)
    parser.add_argument("channels", nargs="*")
    parser.add_argument("--text", action="store_true")
    parser.add_argument("--timeout", type=float, default=60.0)
    parser.add_argument("--search", action="store_true", help="Verify search/jobs through the normal route only")
    try:
        ns = parser.parse_args(list(args))
        out = manage.run_checks(ns.channels or None, timeout=ns.timeout, search_only=ns.search)
    except _ArgError as exc:
        return _bad_input(None, "check", str(exc))
    except ReachError as err:
        return _bad_input(None, "check", err.message)
    if ns.text:
        by_action: Dict[tuple, bool] = {}
        for r in out["results"]:
            mark = message("check_pass") if r["passed"] else message("check_fail")
            why = "" if r["passed"] else f"  {r['error']['code']}: {r['error']['message']}"
            sys.stdout.write(f"{mark}  {r['channel']} {r['action']} [{r['backend']}] {r['elapsed_ms']}ms{why}\n")
            key = (r["channel"], r["action"])
            by_action[key] = by_action.get(key, False) or r["passed"]
        total = message("check_total").format(working=sum(by_action.values()),
                                              total=len(by_action))
        sys.stdout.write(f"\n{total}\n")
        return 0 if out["ok"] else 1
    return _emit({"schema_version": SCHEMA_VERSION, **out})


def _cmd_doctor(args: Sequence[str]) -> int:
    from . import manage

    parser = _Parser(prog="doctor", add_help=False)
    parser.add_argument("--text", action="store_true")
    try:
        ns = parser.parse_args(list(args))
    except _ArgError as exc:
        return _bad_input(None, "doctor", str(exc))
    if not ns.text:
        return _mgmt("doctor", manage.doctor)
    result = manage.doctor()
    sys.stdout.write(f"AIvidi {result['version']}\n\n")

    def label(prefix: str, value: str) -> str:
        key = f"{prefix}_{value}"
        return message(key) if key in MESSAGES else value

    rows = [(label("status", c["status"]), label("level", c["level"]), c) for c in result["channels"]]
    status_width = max([12, *(len(status) for status, _, _ in rows)])
    level_width = max([13, *(len(level) for _, level, _ in rows)])
    channel_width = max([12, *(len(c["channel"]) for _, _, c in rows)])
    for status, level, c in rows:
        extra = "; ".join(c["problems"]) or c.get("hint", "")
        if c["regressed"]:
            extra = f"{message('regressed')} {extra}"
        sys.stdout.write(f"{status:<{status_width}} {c['channel']:<{channel_width}} {level:<{level_width}} "
                         f"{extra}\n")
    if result["tools"]:
        sys.stdout.write(f"\n{message('tools')}\n")
        for t in result["tools"]:
            sys.stdout.write(f"{t['tool']:<16} {str(t.get('version') or '?'):<12} {t.get('owner', '')}\n")
    return 0


def _cmd_skill(args: Sequence[str]) -> int:
    from . import manage

    if not args:
        return _mgmt("skill", manage.skill_status)
    if args[0] not in ("link", "unlink") or len(args) != 2:
        return _bad_input(None, "skill", "usage: aividi skill [link|unlink <skills-dir>]")
    if args[0] == "unlink":
        return _mgmt("skill unlink", manage.unlink_skill, args[1])
    return _mgmt("skill link", manage.link_skill, args[1])


def _cmd_management(head: str, args: Sequence[str]) -> int:
    from agent_reach import __version__

    from . import manage

    parser = _Parser(prog=head, add_help=False)
    if head == "setup":
        parser.add_argument("--text", action="store_true")
        parser.add_argument("--details", action="store_true")
    elif head in ("add", "remove"):
        parser.add_argument("channel")
        if head == "add":
            parser.add_argument("--allow-upgrade", action="store_true")
    elif head == "update":
        parser.add_argument("--check", action="store_true")
        parser.add_argument("--sync-only", action="store_true")
    elif head == "uninstall":
        parser.add_argument("--dry-run", action="store_true")
    elif head == "configure":
        parser.add_argument("key")
        parser.add_argument("value", nargs="?")
        parser.add_argument("--stdin", action="store_true")
    try:
        ns = parser.parse_args(list(args))
    except _ArgError as exc:
        return _bad_input(None, head, str(exc))
    if head == "setup":
        if ns.details and not ns.text:
            return _bad_input(None, head, message("details_needs_text", "en"))
        if ns.text:
            try:
                result = manage.setup()
            except ReachError as err:
                sys.stdout.write(f"{message('setup_incomplete')}: {err.code} {err.message}\n{err.hint or ''}\n")
                return 1
            report = result['installation_report']
            if ns.details:
                sys.stdout.write(report['markdown'])
            else:
                sys.stdout.write(report.get('summary') or report['markdown'])
            if report.get('path'):
                sys.stdout.write(f"\n{message('report_saved')}: {report['path']}\n")
            if report.get('write_error'):
                sys.stdout.write(f"\n{report['write_error']}\n")
            return 0 if all(row['ok'] for row in result['default_channels']) else 1
        return _mgmt(head, manage.setup)
    if head == "add":
        return _mgmt(head, manage.add, ns.channel, allow_upgrade=ns.allow_upgrade)
    if head == "remove":
        return _mgmt(head, manage.remove, ns.channel)
    if head == "update":
        if ns.sync_only:
            return _mgmt(head, manage.sync)
        return _mgmt(head, manage.update, check_only=ns.check)
    if head == "uninstall":
        return _mgmt(head, manage.uninstall, dry_run=ns.dry_run)
    if head == "configure":
        value = ns.value
        if ns.stdin:
            if sys.stdin.isatty() and ns.key.endswith("-key"):
                import getpass

                value = getpass.getpass(f"{ns.key}: ").strip()
            else:
                value = sys.stdin.read().strip()
        elif value is None and sys.stdin.isatty():
            import getpass

            value = getpass.getpass(f"{ns.key}: ").strip()
        return _mgmt(head, manage.configure, ns.key, value or "")
    return _mgmt(head, lambda: {"version": __version__, "install_method": manage.install_method()})


def _apply_saved_proxy() -> None:
    """Use the proxy saved by `configure proxy` unless the shell already sets one."""
    # Local browser/MCP endpoints must never be sent through the outbound proxy.
    bypass = list(dict.fromkeys(x.strip() for key in ("NO_PROXY", "no_proxy")
                               for x in os.environ.get(key, "").split(",") if x.strip()))
    for host in ("localhost", "127.0.0.1", "::1"):
        if host not in bypass:
            bypass.append(host)
    os.environ["NO_PROXY"] = os.environ["no_proxy"] = ",".join(bypass)
    if os.environ.get("HTTPS_PROXY") or os.environ.get("https_proxy"):
        return
    try:
        from agent_reach.config import Config

        proxy = Config(read_only=True).get("proxy")
    except Exception:  # noqa: BLE001
        return
    if proxy:
        os.environ["HTTPS_PROXY"] = os.environ["HTTP_PROXY"] = str(proxy)


def _login_info(ch: Channel):
    if ch.login_url:
        return {"via": "browser", "logged_in": None, "command": f"aividi login {ch.name}"}
    if ch.session:
        return {"via": "session", "logged_in": has_login_state(ch.session), "command": f"aividi login {ch.name}"}
    return None


def _login_channel(cmd: str, args: Sequence[str]):
    parser = _Parser(prog=cmd, add_help=False)
    parser.add_argument("channel")
    if cmd == "login":
        parser.add_argument("--import-existing", action="store_true")
        parser.add_argument("--sync", action="store_true")
    ns = parser.parse_args(list(args))
    ch = _channel(ns.channel)
    if ch is None:
        raise _ArgError(f"unknown channel: {ns.channel}")
    if cmd == "logout" and not (ch.session or ch.logout_keys or ch.login_url):
        hint = " Log out in the AIvidi browser window instead." if ch.login_url else ""
        raise _ArgError(f"{ch.name} has no login state managed by AIvidi.{hint}")
    if cmd == "login" and not (ch.session or ch.login_url):
        raise _ArgError(f"{ch.name} has no login managed by AIvidi")
    return ch, ns


def _cmd_login(args: Sequence[str]) -> int:
    try:
        ch, ns = _login_channel("login", args)
    except _ArgError as exc:
        return _bad_input(None, "login", str(exc))
    if ns.import_existing and ch.login_url:
        from . import session_reuse
        return _mgmt("reuse login", session_reuse.prepare, ch.name, force=True)
    if ns.import_existing and ch.session:
        copied = import_legacy_state(ch.session, ch.legacy_state)
        if copied:
            return _emit(envelope(channel=ch.name, action="login", backend=ch.session,
                                  items=[{"imported": copied}]))
    if ch.login_url and not ns.sync:
        try:
            from . import manage
            manage.add(ch.name)
            from .browser_binding import exclusive_browser
            with exclusive_browser():  # opening the window may restart the browser
                browser.start(ch.login_url)
            from . import state
            state.mutate(lambda data: data.setdefault("session_reuse", {}).__setitem__(ch.name, {"source": "manual", "at": state.now()}))
        except ReachError as err:
            return _emit(envelope(channel=ch.name, action="login", error=err))
        from . import manage

        nxt = manage.browser_login_next(ch)
        return _emit(envelope(channel=ch.name, action="login", backend="agent-reach-browser",
                              items=[{"opened": ch.login_url, "next": nxt}]))
    try:
        synced = ch.sync_login()
    except ReachError as err:
        return _emit(envelope(channel=ch.name, action="login", error=err))
    if synced is not None:
        return _emit(envelope(channel=ch.name, action="login", backend="agent-reach-browser", items=[synced]))
    if not ch.login_argv:
        return _bad_input(ch.name, "login", f"{ch.name} has nothing to sync; just log in in the AIvidi browser")
    from .tools import resolve

    exe = resolve(ch.login_argv[0])
    if not exe:
        return _emit(envelope(channel=ch.name, action="login", error=ReachError(
            NEED_SETUP, f"{ch.login_argv[0]} is not installed", hint=f"Run `aividi add {ch.name}` first.")))
    from .browser import CDP_URL
    from .sessions import session_dir

    argv = [a.replace("{session}", str(session_dir(ch.session))).replace("{cdp_url}", CDP_URL)
            for a in ch.login_argv[1:]]
    env = utf8_subprocess_env()
    if ch.session_home:
        env.update(session_env(ch.session))
    # Interactive: the user sees the QR code / prompts on stderr; stdout stays JSON.
    code = subprocess.call([exe, *argv], env=env, stdout=sys.stderr, stderr=sys.stderr)
    if code == 0 and not has_login_state(ch.session) and ch.recover_login(_RECOVER_TIMEOUT):
        # The upstream CLI claimed success but saved nothing; the channel rebuilt
        # the session from a connected browser instead of asking for another scan.
        if has_login_state(ch.session):
            return _emit(envelope(channel=ch.name, action="login", backend=ch.session,
                                  items=[{"logged_in": True, "recovered_from": "local-browser"}]))
    if code != 0 or not has_login_state(ch.session):
        return _emit(envelope(channel=ch.name, action="login",
                              error=ReachError(UPSTREAM_BROKEN, f"login did not complete (exit {code})",
                                               hint=ch.login_upstream_hint or None)))
    from . import state
    state.mutate(lambda data: data.setdefault("session_reuse", {}).__setitem__(ch.name, {"source": "manual", "at": state.now()}))
    return _emit(envelope(channel=ch.name, action="login", backend=ch.session, items=[{"logged_in": True}]))


def _cmd_logout(args: Sequence[str]) -> int:
    try:
        ch, _ = _login_channel("logout", args)
    except _ArgError as exc:
        return _bad_input(None, "logout", str(exc))
    removed = clear_session(ch.session) if ch.session else False
    if ch.login_url:
        from . import manage, state
        browser.clear_site(manage.site_domains(ch))
        # Retired per-site snapshots must not revive a login after logout.
        legacy = state.root() / "sessions" / (ch.name + "-cloak")
        if state.owned_path(legacy):
            manage._remove(legacy)
        def forget(saved):
            saved["checks"].pop(ch.name, None)
            saved.setdefault("session_reuse", {})[ch.name] = {"blocked": True, "at": state.now()}
            saved.get("reuse_sources", {}).pop(ch.name, None)
            saved.setdefault("session_migrations", {})[ch.name] = {"at": state.now(), "logged_out": True}
            saved.setdefault("session_revisions", {})[ch.name] = state.now()
        state.mutate(forget)
        removed = True
    if ch.logout_keys:
        from agent_reach.config import Config

        cfg = Config()
        for key in ch.logout_keys:
            if cfg.get(key):
                cfg.delete(key)
                removed = True
    if not ch.login_url:
        from . import state
        state.mutate(lambda data: data.setdefault("session_reuse", {}).__setitem__(ch.name, {"blocked": True, "at": state.now()}))
    return _emit(envelope(channel=ch.name, action="logout", backend=ch.session or "config", items=[{"removed": removed}]))


def _cmd_browser(args: Sequence[str]) -> int:
    parser = _Parser(prog="browser", add_help=False)
    parser.add_argument("op", choices=("setup", "status", "stop", "profiles", "use"))
    parser.add_argument("--retry-cloak", action="store_true")
    parser.add_argument("profile", nargs="?")
    try:
        ns = parser.parse_args(list(args))
        if ns.retry_cloak and ns.op != "setup":
            raise _ArgError("--retry-cloak applies only to browser setup")
        if ns.op in ("profiles", "use"):
            from . import session_reuse
            if ns.op == "use":
                if not ns.profile:
                    raise _ArgError("browser use requires a connected profile ID")
                return _mgmt("browser use", session_reuse.use, ns.profile)
            return _mgmt("browser profiles", lambda: {"profiles": session_reuse.profiles()})
        if ns.profile:
            raise _ArgError("a profile ID applies only to browser use")
        if ns.op in ("setup", "stop"):
            from .browser_binding import exclusive_browser
            def run(fn, **kw):
                with exclusive_browser():
                    return fn(**kw)
            if ns.op == "setup":
                return _mgmt("browser setup", run, browser.setup, retry_cloak=ns.retry_cloak)
            return _mgmt("browser stop", run, browser.stop)
        return _mgmt("browser " + ns.op, getattr(browser, ns.op))
    except _ArgError as exc:
        return _bad_input(None, "browser", str(exc))


def main(argv: Sequence[str]) -> int:
    global _SHOW_NOTICE

    if not argv or argv[0] in ("help", "-h", "--help"):
        sys.stdout.write(help_text())
        return 0
    from . import tools

    tools.extend_path()
    _SHOW_NOTICE = argv[0] != "update"
    _apply_saved_proxy()
    head, rest = argv[0], argv[1:]
    if head == "channels":
        return _cmd_channels(rest)
    if head == "check":
        return _cmd_check(rest)
    if head == "read":
        return _cmd_read(rest)
    if head == "briefing":
        return _cmd_briefing(rest)
    if head == "login":
        return _cmd_login(rest)
    if head == "logout":
        return _cmd_logout(rest)
    if head == "browser":
        return _cmd_browser(rest)
    if head == "doctor":
        return _cmd_doctor(rest)
    if head == "skill":
        return _cmd_skill(rest)
    if head in _MANAGEMENT:
        return _cmd_management(head, rest)
    channel = _channel(head)
    if channel is None:
        return _bad_input(None, head, f"unknown command or channel: {head}; run `aividi help`")
    return _cmd_action(channel, rest)
