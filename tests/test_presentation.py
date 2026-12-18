# -*- coding: utf-8 -*-
"""Tests for `--text` output and the short installation summary."""

import json

import pytest

from agent_reach.channels.base import Action, Channel, Param
from agent_reach.runtime import cli
from agent_reach.runtime.onboarding import installation_summary
from agent_reach.runtime.presentation import clean, render
from agent_reach.runtime.result import NOT_FOUND, ReachError, make_item

LONG = "\n".join(f"Pasus {n}: " + "reč " * 60 for n in range(1, 25))  # ~7000 characters


class FakeChannel(Channel):
    name = "fake"
    description = "fake"
    level = "default"
    actions = (
        Action("search", "search",
               (Param("query", "q"), Param("limit", "n", required=False, type=int, default=3)),
               (("first", "_search"),)),
        Action("read", "read", (Param("target", "t"),), (("first", "_read"),)),
    )

    def __init__(self, items=None, error=None):
        self.items = items if items is not None else []
        self.error = error
        self.calls = []

    def can_handle(self, url: str) -> bool:
        return url.startswith("https://fake.test/")

    def _search(self, **kwargs):
        self.calls.append(kwargs)
        if self.error:
            raise self.error
        return self.items

    def _read(self, **kwargs):
        self.calls.append(kwargs)
        return [make_item(title="Članak", url=kwargs["target"], text=LONG)]


@pytest.fixture
def fake(monkeypatch):
    from agent_reach.runtime import update_notice

    channel = FakeChannel(items=[
        make_item(title="Prva vest", url="https://fake.test/1", author="N1",
                  published_at="2026-12-18T10:00:00Z", text="Prvi red\n\n\tdrugi red",
                  raw={"secret": "RAW-ONLY"}),
        make_item(title=None, url=None, text=None),
    ])
    monkeypatch.setattr(cli, "unified_channels", lambda: [channel])
    monkeypatch.setattr(update_notice, "notice", lambda: None)
    monkeypatch.setenv("AGENT_REACH_LANG", "en")
    return channel


# --- CLI: JSON stays the default ---


def test_without_text_the_output_is_the_same_json(fake, capsys):
    assert cli.main(["fake", "search", "python"]) == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["ok"] is True
    assert payload["items"][0]["raw"] == {"secret": "RAW-ONLY"}
    assert fake.calls == [{"query": "python", "limit": 3, "timeout": fake.calls[0]["timeout"]}]


def test_text_prints_numbered_readable_results(fake, capsys):
    assert cli.main(["fake", "search", "python", "--text"]) == 0
    out = capsys.readouterr().out
    assert out == (
        "1. Prva vest\n"
        "   https://fake.test/1\n"
        "   N1 · 2026-12-18T10:00:00Z\n"
        "\n"
        "   Prvi red\n"
        "\n"
        "   \tdrugi red\n"
        "\n"
        "2. (untitled)\n"
    )
    assert "RAW-ONLY" not in out
    assert "text" not in fake.calls[0], "the backend never sees the output flag"


def test_text_flag_may_come_anywhere_before_the_end_of_options(fake, capsys):
    assert cli.main(["fake", "--text", "search", "--limit", "2", "python"]) == 0
    assert capsys.readouterr().out.startswith("1. Prva vest\n")
    assert fake.calls[0]["limit"] == 2


def test_text_after_double_dash_is_a_literal_query(fake, capsys):
    assert cli.main(["fake", "search", "--", "--text"]) == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["ok"] is True
    assert fake.calls[0]["query"] == "--text"
    assert "text" not in fake.calls[0]


def test_text_mode_does_not_leak_into_the_next_call(fake, capsys):
    assert cli.main(["fake", "search", "a", "--text"]) == 0
    assert not capsys.readouterr().out.startswith("{")
    assert cli.main(["fake", "search", "a"]) == 0
    assert json.loads(capsys.readouterr().out)["ok"] is True


def test_empty_result_in_both_languages(fake, capsys, monkeypatch):
    fake.items = []
    assert cli.main(["fake", "search", "x", "--text"]) == 0
    assert capsys.readouterr().out == "No results.\n"
    monkeypatch.setenv("AGENT_REACH_LANG", "sr")
    assert cli.main(["fake", "search", "x", "--text"]) == 0
    assert capsys.readouterr().out == "Nema rezultata.\n"


def test_read_text_keeps_the_full_article(fake, capsys):
    assert cli.main(["read", "https://fake.test/clanak", "--text"]) == 0
    out = capsys.readouterr().out
    assert out.startswith("1. Članak\n   https://fake.test/clanak\n\n")
    body = "\n".join(line[3:] for line in out.splitlines()[3:])
    assert body == LONG


def test_errors_render_code_message_and_next_step(fake, capsys, monkeypatch):
    fake.error = ReachError(NOT_FOUND, "nothing for x", hint="try a shorter query")
    assert cli.main(["fake", "search", "x", "--text"]) == 1
    assert capsys.readouterr().out == "Error: NOT_FOUND\nnothing for x\nNext step: try a shorter query\n"

    monkeypatch.setenv("AGENT_REACH_LANG", "sr")
    assert cli.main(["fake", "search", "x", "--text"]) == 1
    assert capsys.readouterr().out == "Greška: NOT_FOUND\nnothing for x\nSledeći korak: try a shorter query\n"


@pytest.mark.parametrize("args", [
    ["fake", "search", "x", "--limit", "--text"],     # argparse: --limit without a value
    ["fake", "search", "x", "--nope", "--text"],      # unknown flag
    ["fake", "--text"],                               # missing action
    ["fake", "find", "--text"],                       # unknown action
    ["read", "--text"],                               # read without a URL
])
def test_input_errors_render_as_text_when_asked(fake, capsys, args):
    assert cli.main(args) == 1
    out = capsys.readouterr().out
    assert out.startswith("Error: BAD_INPUT\n")
    assert not out.lstrip().startswith("{")


# --- renderer ---


def test_clean_removes_terminal_controls_and_keeps_layout():
    dirty = "\x1b[31mcrveno\x1b[0m \x1b]0;naslov\x07ok\x9b2J\x07\x00 tab\tred\r\nnovi red ✅ Ђорђе"
    assert clean(dirty) == "crveno ok2J tab\tred\nnovi red ✅ Ђорђе"
    assert clean(None) == ""
    assert clean("\x1b]8;;http://x\x1b\\link\x1b]8;;\x1b\\") == "link"


def test_render_tolerates_missing_fields_and_shows_notes_and_update():
    payload = {
        "ok": True,
        "items": [{"title": "\x1b[2Jnaslov"}, "plain"],
        "meta": {"access": {"note": "Public web results; site ranking is not guaranteed."},
                 "warnings": ["2 of 20 EPS pages failed"],
                 "update": {"current": "1.6.2", "latest": "1.7.0"}},
    }
    out = render(payload, "en")
    assert out == (
        "1. naslov\n\n2. plain\n\n"
        "Note: Public web results; site ranking is not guaranteed.\n"
        "Note: 2 of 20 EPS pages failed\n\n"
        "A new version 1.7.0 is available (you have 1.6.2); run `agent-reach update`.\n"
    )
    assert render({"ok": False}, "sr") == "Greška: ?\n"
    assert render({"ok": True, "meta": None}, "en") == "No results.\n"


# --- installation summary ---


def _result(ok=("news", "joberty", "kurs", "web", "github"), failed=(), verified=(), **extra):
    rows = [{"channel": name, "ok": True, "tools": []} for name in ok]
    rows += [{"channel": name, "ok": False, "tools": [],
              "error": {"code": "UPSTREAM_BROKEN", "message": f"{name} tool failed",
                        "hint": f"Run agent-reach add {name}"}} for name in failed]
    return {"version": "1.6.2", "default_channels": rows, "user_actions": [],
            "migration": None, "old_copies": {"removed": [], "failed": []},
            "capability_summary": {"channels": [
                {"channel": name, "verified_actions": ["latest"]} for name in verified]},
            **extra}


def test_summary_healthy_in_english_and_serbian():
    en = installation_summary(_result(), "en")
    assert en.splitlines() == [
        "Agent Reach 1.6.2 — default channels installed: 5.",
        "",
        "Try asking your agent:",
        "- \"What are today's top news stories in Serbia?\"",
        "- \"Find remote Python jobs in Serbia.\"",
        "- \"What is today's euro exchange rate?\"",
        "",
        "Installed is not the same as live-tested; nothing has been live-tested yet.",
        "More status: `agent-reach doctor --text`",
    ]
    sr = installation_summary(_result(verified=("news", "kurs")), "sr")
    assert sr.splitlines()[0] == "Agent Reach 1.6.2 — instalirani podrazumevani kanali: 5."
    assert "- „Koje su danas glavne vesti?“" in sr
    assert "Proba uživo je prošla za: Vesti, Kursna lista (NBS)." in sr
    assert "nije testirano" not in sr
    assert sr.endswith("Detaljniji status: `agent-reach doctor --text`\n")
    assert len(sr.splitlines()) <= 12


def test_summary_examples_come_only_from_installed_channels():
    text = installation_summary(_result(ok=("web", "github"), failed=("news",)), "en")
    assert "news stories" not in text
    assert "Read this link" in text and "GitHub" in text


def test_summary_lists_every_failed_install_without_one_step_left():
    text = installation_summary(_result(ok=("web",), failed=("news", "kurs")), "en")
    assert text.startswith(
        "Agent Reach 1.6.2 — default channels installed: 1 of 3; not installed: 2.\n")
    assert "Not installed:\n- News: UPSTREAM_BROKEN — news tool failed\n  Run agent-reach add news" in text
    assert "UPSTREAM_BROKEN — kurs tool failed\n  Run agent-reach add kurs" in text
    assert "one step left" not in text
    sr = installation_summary(_result(ok=("web",), failed=("news", "kurs")), "sr")
    assert "Nije instalirano:" in sr and "još jedan korak" not in sr


@pytest.mark.parametrize("lang, title", [
    ("en", "Agent Reach 1.6.2: no default channel is installed yet."),
    ("sr", "Agent Reach 1.6.2: još nijedan podrazumevani kanal nije instaliran."),
])
def test_summary_with_nothing_installed_claims_nothing(lang, title):
    text = installation_summary(_result(ok=(), failed=("news",)), lang)
    assert text.splitlines()[0] == title
    assert "Try asking" not in text and "Probajte" not in text
    assert "installed:" not in text.splitlines()[0] and "instalirani" not in text
    assert installation_summary(_result(ok=()), lang).splitlines()[0] == title


def test_summary_keeps_user_actions_and_the_migration_notice():
    result = _result(user_actions=["Remove the agent-reach entry in your MCP settings."],
                     migration={"suggested_channels": ["reddit"]},
                     old_copies={"removed": ["/old"], "failed": []})
    text = installation_summary(result, "en")
    assert "Still to do:\n- Remove the agent-reach entry in your MCP settings." in text
    assert "**This upgrade came from the old version (1.5):**" in text
    assert "Reddit" in text
    assert "old program copies were deleted" in text


def test_summary_strips_terminal_escapes_from_install_errors():
    result = _result(ok=("web",), failed=("news",), user_actions=["\x1b]0;x\x07Uradite ovo"])
    result["default_channels"][1]["error"] = {"code": "UPSTREAM_BROKEN",
                                              "message": "uv: \x1b[31mfailed\x1b[0m",
                                              "hint": "\x1b[2Jretry"}
    text = installation_summary(result, "en")
    assert "\x1b" not in text
    assert "- News: UPSTREAM_BROKEN — uv: failed\n  retry" in text
    assert "- Uradite ovo" in text


def test_summary_tolerates_a_sparse_result():
    assert installation_summary({}, "en").splitlines() == [
        "Agent Reach : no default channel is installed yet.",
        "More status: `agent-reach doctor --text`",
    ]


# --- setup --text ---


@pytest.fixture
def fake_setup(monkeypatch):
    from agent_reach.runtime import manage

    calls = []

    def setup():
        calls.append(1)
        return {"default_channels": [{"channel": "news", "ok": True}],
                "installation_report": {"markdown": "FULL TABLE\n", "summary": "SHORT\n",
                                        "path": "/tmp/r.md"}}

    monkeypatch.setattr(manage, "setup", setup)
    monkeypatch.setenv("AGENT_REACH_LANG", "en")
    return calls


def test_setup_text_shows_the_summary_and_details_the_table(fake_setup, capsys):
    assert cli.main(["setup", "--text"]) == 0
    assert capsys.readouterr().out == "SHORT\n\nFull report saved: /tmp/r.md\n"
    assert cli.main(["setup", "--text", "--details"]) == 0
    assert capsys.readouterr().out == "FULL TABLE\n\nFull report saved: /tmp/r.md\n"


def test_setup_details_without_text_is_an_argument_error(fake_setup, capsys):
    assert cli.main(["setup", "--details"]) == 1
    payload = json.loads(capsys.readouterr().out)
    assert payload["error"]["code"] == "BAD_INPUT"
    assert "--text" in payload["error"]["message"]
    assert fake_setup == [], "setup does not run"


def test_help_follows_the_ui_language(capsys, monkeypatch):
    monkeypatch.setenv("AGENT_REACH_LANG", "sr")
    assert cli.main(["help"]) == 0
    assert "Za korisnika:" in capsys.readouterr().out
    monkeypatch.setenv("AGENT_REACH_LANG", "en")
    assert cli.main(["help"]) == 0
    out = capsys.readouterr().out
    assert "For the user:" in out and "--text" in out


def test_doctor_text_columns_follow_the_ui_language(capsys, monkeypatch):
    from agent_reach.runtime import manage

    monkeypatch.setattr(manage, "doctor", lambda: {
        "version": "1.6.2", "tools": [],
        "channels": [
            {"channel": "news", "level": "default", "status": "ready", "problems": [],
             "regressed": False},
            {"channel": "x", "level": "experimental", "status": "not_added", "problems": [],
             "hint": "agent-reach add x", "regressed": False},
        ]})
    monkeypatch.setenv("AGENT_REACH_LANG", "en")
    assert cli.main(["doctor", "--text"]) == 0
    assert capsys.readouterr().out == (
        "Agent Reach 1.6.2\n\n"
        "ready        news         default       \n"
        "not_added    x            experimental  agent-reach add x\n"
    )
    monkeypatch.setenv("AGENT_REACH_LANG", "sr")
    assert cli.main(["doctor", "--text"]) == 0
    assert capsys.readouterr().out == (
        "Agent Reach 1.6.2\n\n"
        "radi         news         podrazumevani   \n"
        "nije dodat   x            eksperimentalni agent-reach add x\n"
    )
