"""Record real `aividi` output for the demo page (docs/index.html).

Runs each demo command against the editable install with a throwaway HOME, Serbian UI and
the pretty coloured `--text` layout, and writes the lines as HTML into docs/demo-data.js.
ANSI colours are mapped to the `.c-*` classes of docs/demo.css.

    .venv/bin/python scripts/capture-demo.py            # all demos
    .venv/bin/python scripts/capture-demo.py kurs json  # only these, merged into the file
    .venv/bin/python scripts/capture-demo.py --channels       # docs/channels-data.js, all
    .venv/bin/python scripts/capture-demo.py --channels kurs  # only these, merged into the file

`--channels` feeds the channel browser: each command runs once as JSON, and the text view is
rendered from that same envelope, so both views always show one result.
"""

import argparse
import datetime
import html
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
COLUMNS = 88
#: The command as the transcript shows it; the binary in .venv may still carry the old name.
COMMAND = "aividi"
DEFAULT_CLI = next(
    p for p in (ROOT / ".venv" / "bin" / n for n in (COMMAND, "agent-reach")) if p.exists()
)

INSTALL_URL = "https://github.com/acailic/aividi/archive/refs/heads/main.zip"

#: demo id -> argv. `--text` demos are shown as the terminal prints them; "json" is the
#: agent-facing envelope, pretty-printed.
DEMOS = {
    "vesti": ["news", "latest", "--limit", "7", "--text"],
    "krikbirn": [
        ["news", "latest", "--source", "krik", "--limit", "3", "--text"],
        ["news", "latest", "--source", "birn", "--limit", "3", "--text"],
    ],
    "senior": [
        ["joberty", "search", "developer", "--location", "Belgrade (Serbia)",
         "--seniority", "Senior", "--limit", "4", "--text"],
        ["joberty", "search", "software engineer", "--location", "Remote (Serbia)",
         "--seniority", "Senior", "--limit", "3", "--text"],
    ],
    "podbara": [
        ["nekretnine", "watch", "--query", "podbara", "--limit", "4", "--text"],
        ["nekretnine", "read",
         "https://www.4zida.rs/prodaja-stanova/podbara-gradske-lokacije-novi-sad/dvosoban-stan/6b2974e763e0368d780fdea0",
         "--text"],
        ["nekretnine", "read",
         "https://www.4zida.rs/prodaja-stanova/podbara-gradske-lokacije-novi-sad/jednoiposoban-stan/6b295073803c29b75c013f50",
         "--text"],
    ],
    "praznici": ["praznici", "next", "--limit", "3", "--text"],
    "wage": ["helloworld", "wage", "senior backend developer", "--text"],
    "joberty": [
        "joberty",
        "search",
        "python",
        "--location",
        "Belgrade (Serbia)",
        "--limit",
        "5",
        "--text",
    ],
    "struja": ["struja", "search", "Gružanska", "--day", "sutra", "--text"],
    "sport": ["sport", "team", "zvezda", "--sport", "fudbal", "--text"],
    "json": ["kurs", "rates", "--currency", "eur"],
    "kurs": ["kurs", "convert", "500", "evra", "--text"],
    "news": ["news", "latest", "--source", "birn", "--limit", "5", "--text"],
    "factcheck": ["factcheck", "latest", "--limit", "3", "--text"],
    "infostud": ["infostud", "search", "medicinska sestra", "--limit", "4", "--text"],
    "startit": ["startit", "latest", "--senioritet", "senior", "--text"],
    "poslodavac": ["poslodavac", "reviews", "Endava", "--limit", "4", "--text"],
    "startupfunds": ["startupfunds", "programs", "--text"],
    "nekretnine": ["nekretnine", "watch", "--query", "izdavanje", "--limit", "3", "--text"],
    "vreme": ["vreme", "air", "Beograd", "--text"],
    "opendata": ["opendata", "search", "budžet", "--limit", "5", "--text"],
    "kupujemprodajem": ["kupujemprodajem", "search", "skuter", "--limit", "3", "--text"],
    "polovniautomobili": [
        "polovniautomobili",
        "read",
        "https://www.polovniautomobili.com/auto-oglasi/30608133/kia-sportage-17-crdi-rata-200e",
        "--text",
    ],
}

#: channel -> argv for the channel browser, in page order.
CHANNELS = {
    "news": ["latest", "--limit", "3"],
    "factcheck": ["latest", "--limit", "3"],
    "infostud": ["search", "medicinska sestra", "--limit", "3"],
    "startit": ["latest", "--senioritet", "senior", "--limit", "3"],
    "joberty": ["search", "python", "--location", "Belgrade (Serbia)", "--limit", "3"],
    "helloworld": ["wage", "senior backend developer"],
    "poslodavac": ["reviews", "Endava", "--limit", "3"],
    "nekretnine": ["watch", "--query", "izdavanje", "--limit", "3"],
    "polovniautomobili": [
        "read",
        "https://www.polovniautomobili.com/auto-oglasi/30608133/kia-sportage-17-crdi-rata-200e",
    ],
    "kupujemprodajem": ["search", "skuter", "--limit", "3"],
    "cene": ["search", "iphone 15 128gb", "--limit", "3"],
    "struja": ["search", "Gružanska", "--day", "sutra"],
    "kurs": ["convert", "500", "evra"],
    "vreme": ["air", "Beograd"],
    "praznici": ["next", "--limit", "3"],
    "sport": ["team", "zvezda", "--sport", "fudbal"],
    "opendata": ["search", "budžet", "--limit", "3"],
    "startupfunds": ["programs"],
}
#: A real failure for the JSON contract section: the message names the valid actions.
ERROR_EXAMPLE = ["vreme", "now", "Beograd"]

#: SGR codes of runtime/presentation.py -> CSS class on docs/demo.css.
SGR_CLASS = {"1;36": "n", "1": "t", "36": "u", "2": "m", "1;31": "e", "33": "l"}
SGR = re.compile(r"\x1b\[([0-9;]*)m")


def to_html(text: str) -> list:
    """Coloured text as one HTML string per line; spans never cross a line in `--text` output."""
    out: list = []
    for line in text.split("\n"):
        parts, stack, pos = [], [], 0
        for match in SGR.finditer(line):
            parts.append(html.escape(line[pos : match.start()]))
            code = match.group(1)
            if code == "0":
                parts.extend("</span>" * len(stack))
                stack.clear()
            elif code in SGR_CLASS:
                parts.append(f'<span class="c-{SGR_CLASS[code]}">')
                stack.append(code)
            pos = match.end()
        parts.append(html.escape(line[pos:]))
        parts.extend("</span>" * len(stack))
        out.append("".join(parts).rstrip())
    while out and not out[-1]:
        out.pop()
    return out


def quote(arg: str) -> str:
    return f'"{arg}"' if " " in arg else arg


def record(cli: Path, args: list, home: str | None = None, keep=None, transform=None) -> dict:
    env = dict(os.environ)
    own_home = home is None
    if own_home:
        home = os.path.realpath(tempfile.mkdtemp(prefix="agent-reach-demo-"))
    env.update(
        HOME=home,
        AIVIDI_LANG="sr",
        AGENT_REACH_NO_UPDATE_CHECK="1",
        FORCE_COLOR="1",
        COLUMNS=str(COLUMNS),
    )
    env.pop("NO_COLOR", None)
    try:
        started = time.monotonic()
        proc = subprocess.run(
            [str(cli), *args], env=env, capture_output=True, text=True, timeout=120, cwd=ROOT
        )
        elapsed = round(time.monotonic() - started, 1)
    finally:
        if own_home:
            shutil.rmtree(home, ignore_errors=True)
    if proc.returncode and not proc.stdout.strip():
        sys.exit(f"{args[0]}: {proc.stderr.strip()[:500]}")
    out = proc.stdout.replace(home, "~")
    if args[-1] != "--text":
        out = json.dumps(json.loads(out), ensure_ascii=False, indent=2)
    elif keep is not None:
        out = "\n".join(line for line in out.split("\n") if keep(SGR.sub("", line)))
    if transform is not None:
        out = "\n".join(transform(line) for line in out.split("\n"))
    return {
        "cmd": " ".join([COMMAND, *(quote(a) for a in args)]),
        "lang": "text" if args[-1] == "--text" else "json",
        "lines": to_html(out),
        "seconds": elapsed,
    }


#: Channels live-checked during the install recording; doctor then shows only what passed.
INSTALL_CHECKS = ("news", "kurs", "vreme", "praznici", "joberty", "sport")


def record_install(cli: Path) -> dict:
    """The install message as three commands: uv tool install, setup, doctor.

    uv installs into throwaway tool dirs so the recording never touches the real install;
    setup and doctor share one throwaway HOME so doctor shows the post-setup state.
    The transcript stays short: no dependency list, no caveats, and doctor lists only
    channels verified live during the recording.
    """
    steps = []
    tmp = Path(os.path.realpath(tempfile.mkdtemp(prefix="agent-reach-install-")))
    try:
        bin_dir = tmp / "bin"
        bin_dir.mkdir()
        env = dict(os.environ)
        env.update(
            UV_TOOL_DIR=str(tmp / "tools"),
            UV_TOOL_BIN_DIR=str(bin_dir),
            PATH=f"{bin_dir}{os.pathsep}{os.environ['PATH']}",
            FORCE_COLOR="1",
            COLUMNS=str(COLUMNS),
        )
        env.pop("NO_COLOR", None)
        started = time.monotonic()
        proc = subprocess.run(
            ["uv", "tool", "install", INSTALL_URL],
            env=env, capture_output=True, text=True, timeout=600, cwd=ROOT,
        )
        elapsed = round(time.monotonic() - started, 1)
        if proc.returncode:
            sys.exit(f"uv tool install: {proc.stderr.strip()[:500]}")
        uv_lines = [
            line for line in (proc.stdout + proc.stderr).split("\n")
            if SGR.sub("", line).strip().startswith(("Resolved", "Installed", "+ aividi"))
        ]
        steps.append({
            "cmd": f"uv tool install {INSTALL_URL}",
            "lang": "text",
            "lines": to_html("\n".join(uv_lines)),
            "seconds": elapsed,
        })
        home = str(tmp / "home")
        os.mkdir(home)

        def keep_setup(line: str) -> bool:
            text = line.strip()
            return (not text or text.startswith("AIvidi")
                    or text.startswith("Probajte") or text.startswith("- "))

        steps.append(record(cli, ["setup", "--text"], home=home, keep=keep_setup))
        for channel in INSTALL_CHECKS:
            record(cli, ["check", channel, "--text"], home=home)

        def keep_doctor(line: str) -> bool:
            text = line.strip()
            return not text or text.startswith("AIvidi") or text.startswith("radi ")

        # doctor sizes its columns for every channel, but the demo keeps only the passing
        # rows; collapse the leftover column padding so those rows read compactly.
        steps.append(record(cli, ["doctor", "--text"], home=home, keep=keep_doctor,
                            transform=lambda line: re.sub(r" {2,}", " ", line)))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return {"steps": steps}


def record_demo(cli: Path, entry) -> dict:
    """One command, or several recorded as steps of a single agent turn."""
    if entry and isinstance(entry[0], list):
        return {"steps": [record(cli, argv) for argv in entry]}
    return record(cli, entry)


def run_json(cli: Path, args: list) -> dict:
    """One command's envelope, run with a throwaway HOME; failures are envelopes too."""
    with tempfile.TemporaryDirectory(prefix="agent-reach-demo-") as home:
        env = dict(os.environ, HOME=home, AIVIDI_LANG="sr", AGENT_REACH_NO_UPDATE_CHECK="1")
        proc = subprocess.run(
            [str(cli), *args], env=env, capture_output=True, text=True, timeout=120, cwd=ROOT
        )
    try:
        return json.loads(proc.stdout)
    except ValueError:
        sys.exit(f"{args[0]}: {proc.stderr.strip()[:500]}")


def record_channels(cli: Path, wanted: list, out: Path) -> None:
    sys.path.insert(0, str(ROOT))
    from agent_reach.runtime.presentation import Style, render

    data: dict = {"channels": {}}
    if out.exists():
        data = json.loads(out.read_text(encoding="utf-8").split("=", 1)[1].rstrip().rstrip(";"))
    today = datetime.date.today().isoformat()
    actions = {
        c["name"]: [a["name"] for a in c["actions"]]
        for c in run_json(cli, ["channels"])["channels"]
    }
    failed = []
    for name in wanted or CHANNELS:
        args = [name, *CHANNELS[name]]
        envelope = run_json(cli, args)
        if not envelope["ok"]:
            # keep the previous recording: a source that is down today still works tomorrow
            failed.append(name)
            print(f"{name:18} FAILED  {envelope['error']['code']}: {envelope['error']['message'][:90]}")
            continue
        text = render(envelope, "sr", Style(pretty=True, color=True, width=COLUMNS))
        data["channels"][name] = {
            "cmd": " ".join([COMMAND, *(quote(a) for a in args)]),
            "captured": today,
            "actions": actions[name],
            "text": to_html(text),
            "json": json.dumps(envelope, ensure_ascii=False, indent=2),
        }
        print(f"{name:18} {len(envelope['items'])} items")
    data["channels"] = {n: data["channels"][n] for n in CHANNELS if n in data["channels"]}
    data["error"] = {
        "cmd": " ".join([COMMAND, *ERROR_EXAMPLE]),
        "json": json.dumps(run_json(cli, ERROR_EXAMPLE), ensure_ascii=False, indent=2),
    }
    out.write_text(
        "// Recorded by scripts/capture-demo.py --channels; do not edit by hand.\n"
        f"window.CHANNEL_DATA = {json.dumps(data, ensure_ascii=False, indent=1)};\n",
        encoding="utf-8",
    )
    print(f"wrote {out.relative_to(ROOT)}")
    if failed:
        sys.exit(f"not recorded: {', '.join(failed)}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--cli", type=Path, default=DEFAULT_CLI)
    parser.add_argument("--out", type=Path, default=ROOT / "docs" / "demo-data.js")
    parser.add_argument(
        "--channels", action="store_true",
        help="record docs/channels-data.js instead; DEMO is then a channel name",
    )
    parser.add_argument(
        "demos",
        nargs="*",
        metavar="DEMO",
        help="record only these demos; others in the file are kept",
    )
    args = parser.parse_args()
    known = CHANNELS if args.channels else ["install", *DEMOS]
    unknown = [name for name in args.demos if name not in known]
    if unknown:
        parser.error(f"unknown: {', '.join(unknown)}; choose from {', '.join(known)}")
    if args.channels:
        record_channels(args.cli, args.demos, ROOT / "docs" / "channels-data.js")
        return
    wanted = args.demos or ["install", *DEMOS]
    existing = {}
    if args.demos and args.out.exists():
        existing = json.loads(
            args.out.read_text(encoding="utf-8").split("=", 1)[1].rstrip().rstrip(";")
        )["demos"]
    demos = {}
    if "install" in wanted or "install" in existing:
        demos["install"] = record_install(args.cli) if "install" in wanted else existing["install"]
    demos.update({
        name: (record_demo(args.cli, DEMOS[name]) if name in wanted else existing[name])
        for name in DEMOS
        if name in wanted or name in existing
    })
    body = json.dumps(
        {"captured": datetime.date.today().isoformat(), "columns": COLUMNS, "demos": demos},
        ensure_ascii=False,
        indent=1,
    )
    args.out.write_text(
        "// Recorded by scripts/capture-demo.py; do not edit by hand.\n"
        f"window.DEMO_DATA = {body};\n",
        encoding="utf-8",
    )
    for name, demo in demos.items():
        if "steps" in demo:
            lines = sum(len(s["lines"]) for s in demo["steps"])
            seconds = sum(s["seconds"] for s in demo["steps"])
            print(f"{name:10} {lines:3} lines  {seconds:4.1f} s  ({len(demo['steps'])} commands)")
        else:
            print(f"{name:10} {len(demo['lines']):3} lines  {demo['seconds']:4.1f} s  {demo['cmd']}")
    print(f"wrote {args.out.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
