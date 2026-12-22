import json

from agent_reach.channels import get_channel
from agent_reach.runtime import browser, cli, manage, sessions, state
from agent_reach.runtime.i18n import ui_lang


def test_language_precedence(monkeypatch):
    monkeypatch.setenv("AGENT_REACH_LANG", "sr")
    assert ui_lang() == "sr"
    monkeypatch.setenv("AIVIDI_LANG", "en")
    assert ui_lang() == "en"


def test_existing_directory_is_reused_until_new_directory_exists(isolated_home):
    old, new = isolated_home / ".agent-reach", isolated_home / ".aividi"
    assert state.root() == new
    old.mkdir()
    assert state.root() == old
    assert browser.browser_root() == old / "browser"
    assert sessions.session_dir("example") == old / "sessions" / "example"
    new.mkdir()
    assert state.root() == new


def test_legacy_channel_state_and_alias(isolated_home):
    old = isolated_home / ".agent-reach"
    old.mkdir()
    (old / "state.json").write_text(json.dumps({
        "channels": {"startutfunds": {"added_at": "then"}},
        "checks": {"startutfunds": {"ok": True}},
    }))
    data = state.load()
    assert data["channels"] == {"startupfunds": {"added_at": "then"}}
    assert data["checks"] == {"startupfunds": {"ok": True}}
    channel = get_channel("startupfunds")
    assert channel and channel is get_channel("startutfunds") is cli._channel("startutfunds")
    manage.remove("startutfunds")
    assert "startupfunds" in state.load()["removed_defaults"]
    manage.add("startutfunds")
    assert list(state.load()["channels"]) == ["startupfunds"]


def test_old_opt_out_survives_upgrade():
    state.save({"removed_defaults": ["startutfunds"]})
    assert not manage.is_added(get_channel("startupfunds"))
