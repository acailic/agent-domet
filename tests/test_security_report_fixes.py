"""Fixes from the 1.6.1 private security report."""

import pytest

from agent_reach.runtime import cdp, tools


def test_cdp_only_connects_to_our_loopback_port(monkeypatch):
    monkeypatch.setattr(cdp, "_json", lambda path: {"webSocketDebuggerUrl": "ws://10.0.0.9:9999/devtools/browser/x"})
    seen = []

    def fake_connect(addr, timeout):
        seen.append(addr)
        raise OSError("stop")

    monkeypatch.setattr(cdp.socket, "create_connection", fake_connect)
    assert cdp.call("Browser.getVersion") is None
    ours = cdp.urlparse(cdp.CDP_URL)
    assert seen == [(ours.hostname, ours.port)]


def test_cloakbrowser_install_keeps_a_compatible_playwright(monkeypatch, tmp_path):
    tool = tools.TOOLS["cloakbrowser"]
    monkeypatch.setattr(tools, "tool_dir", lambda name: tmp_path / name)
    py = tmp_path / tool.name / "venv" / ("Scripts/python.exe" if tools._WIN else "bin/python")
    py.parent.mkdir(parents=True)
    py.write_text("")
    calls = []
    monkeypatch.setattr(tools, "_run", lambda argv, **kwargs: calls.append(argv) or "")
    tools._install_pip(tool)
    assert "cloakbrowser==0.6.3" in calls[0] and "playwright<1.65.0" in calls[0]


@pytest.mark.parametrize("playwright, reinstall", [("1.65.2", True), ("1.64.1", False)])
def test_existing_cloakbrowser_copy_is_repaired_only_when_broken(monkeypatch, tmp_path, playwright, reinstall):
    monkeypatch.setattr(tools, "tool_dir", lambda name: tmp_path / name)
    site = tmp_path / "cloakbrowser" / "venv" / ("Lib" if tools._WIN else "lib/python3.13") / "site-packages"
    (site / f"playwright-{playwright}.dist-info").mkdir(parents=True)
    monkeypatch.setattr(tools, "_private_bin", lambda tool, c: tmp_path)  # exists
    entry = {"owner": tools.OURS, "version": "0.6.3"}
    monkeypatch.setattr(tools.state, "load", lambda: {"tools": {"cloakbrowser": entry}})
    installed = []
    monkeypatch.setattr(tools, "_install", lambda tool, **k: installed.append(tool.name))
    monkeypatch.setattr(tools, "record", lambda name, version, **k: {"tool": name})
    monkeypatch.setattr(tools, "_private_version", lambda tool: "0.6.3")
    tools.ensure("cloakbrowser")
    assert installed == (["cloakbrowser"] if reinstall else [])
