# Remove the Chinese channels (phase 2) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** The six channels that serve a Chinese-speaking audience (bilibili, boss, v2ex, xiaohongshu, xiaoyuzhou and xueqiu) leave the registry, the code, the tests and the documentation, together with their private tools. Nineteen channels stay.

**Architecture:** A pure removal with no migration code. Tests come first: Task 1 moves every remaining test to channels that stay, Task 2 pins the removal with three new tests and a package-wide guard before the channels go. The report tables, the skill and the documentation lose the entries of the six in both editions.

**Tech Stack:** Python 3.10+, pytest, ruff, mypy. No new dependencies.

**Spec:** `docs/superpowers/specs/2026-12-18-serbian-localization-design.md`, section "Phase 2: remove the Chinese channels". This plan starts where the phase 1 plan ends, on `feat/serbian-language-layer`: 830 tests passing, ruff and mypy clean.

## Global Constraints

- Work on `feat/remove-chinese-channels`, created from `feat/serbian-language-layer`. Phase 1 is not touched. Nothing is merged into `main` and nothing is pushed without the user's word.
- Every edit is in this document as a marker (see "Markers used in this plan"). Apply the markers exactly, in order; nothing else changes.
- Deleted for good: the six channel modules, `agent_reach/backends/boss_native.py`, `agent_reach/scripts/transcribe_xiaoyuzhou.sh`, `agent_reach/runtime/no_browser_cookies/` and the six channels' test modules.
- Kept untouched on purpose: the regular expressions that match Chinese-language login walls and captchas in `runtime/public_web.py` and `backends/opencli.py`, and the Chinese-LinkedIn workaround in `backends/opencli.py`; the native-login layer (`runtime/sessions.py`, the `--sync` path of `login`, the `session` and `login_argv` attributes of `Channel`), which no remaining channel uses but which this plan does not remove; `docs/plans/` and the upstream part of `CHANGELOG.md` (history); the English text of `agent-reach channels`, `doctor --text` and `check --text`.
- The three local gates do not build the wheel. The wheel check of CI (`.github/workflows/pytest.yml`) asserted two of the deleted files; Task 2 makes it assert that they are absent. That check was replicated locally on the finished tree on 2026-12-18.
- Existing installs need no migration: `manage.sync()` reports each saved channel this version does not register, and `tools.prune()` removes a private tool that no channel needs. Task 2 locks this with tests.
- Code, comments and commit subjects are English. The Serbian and the English edition of the skill stay parallel: the same content goes out of both.
- Gates, green before every commit: `pytest tests -q -p no:cacheprovider`, `ruff check .` (line length 100, rules E, F, I), `mypy agent_reach`.
- `tests/test_auth_guidance_policy.py` scans every `.md` under `README*.md`, `docs/` and `agent_reach/skill/`, including this plan. In documentation: never tell a reader to install the package by its PyPI name (install commands carry the GitHub URL), never put a value after `agent-reach configure <key>`, and never describe an automatic or scan-a-code login on a line that mentions Xiaohongshu.
- Commits follow Conventional Commits in English, one per task.

## Markers used in this plan

An executor reading the file sees HTML comments that carry no instructions for them:

- `<!-- file: path -->` before a block: the block is the complete new content of the file.
- `<!-- replace: path -->` before two blocks: replace the first block (it occurs exactly once) with the second.
- `<!-- replace-all: path -->` before two blocks: replace every occurrence.
- `<!-- replace-inline: path -->` before two blocks: replace the first block, which may be part of a line (it occurs exactly once), with the second; both blocks are used verbatim.
- `<!-- append: path -->` before a block: add the block at the end of the file.
- `<!-- cut: path -->` before a block: delete the listed line ranges of the file as it is at that moment, bottom-up. Each line of the block is `start-end`, a tab, the beginning of the first line, a tab, and the whole last line; both are a check that the range is the intended one.
- `<!-- delete: path -->` alone: remove the file.

---

### Task 1: The tests use only the remaining channels

**Files:** `tests/conftest.py`, `tests/test_channel_contracts.py`, `tests/test_browser_slots.py`, `tests/test_run_windows.py`, `tests/test_unified_entry.py`, `tests/test_native_access_errors.py`, `tests/test_release_policy.py`, `tests/test_search_harness.py`, `tests/test_channels.py`, `tests/test_url_security.py`, `tests/test_session_onboarding.py`, `tests/test_security_report_fixes.py`, `tests/test_manage.py`, `tests/test_i18n.py`; deleted: `tests/test_bilibili_login.py`, `tests/test_boss_channel.py`, `tests/test_v2ex_channel.py`, `tests/test_xiaohongshu_comments.py`, `tests/test_xiaohongshu_read.py`, `tests/test_xueqiu_channel.py`

Tests that borrowed a removed channel as an example take one that stays and keep what they
verify: `cloakbrowser` for the pip tool, `reddit` for the browser-login site, `linkedin` for a
second OpenCLI site. The fake channels of `tests/test_manage.py` are renamed (`vid` stays, `bili`
becomes `cap`, `bili2` becomes `cap2`); the executable of the pip tool keeps its real name. The
autouse fixture that isolated the Xueqiu cookie jar goes with the module it isolated, and the six
channels' own test modules go with the channels. Two assertions replace the cover the removed
lines gave: `install_spec` for a tool without constraints and for a URL package, and `resolve`
for a command whose name differs from its tool's. A new test pins the autouse fixture that keeps
the suite English on a Serbian machine. The runtime still has all 25 channels after this task,
so the suite is green at once.

- [ ] **Step 1: Apply every marker of this task**

<!-- cut: tests/conftest.py -->
```python
116-126		
```

<!-- replace: tests/test_channel_contracts.py -->
```python
    assert "xiaoyuzhou" in names
```
```python
    assert "news" in names
```

<!-- replace: tests/test_channel_contracts.py -->
```python
        "bilibili": "https://www.bilibili.com/video/BV1xx411",
```
```python
```

<!-- replace: tests/test_channel_contracts.py -->
```python
        "xiaohongshu": "https://www.xiaohongshu.com/explore/123",
```
```python
```

<!-- replace: tests/test_channel_contracts.py -->
```python
        "xueqiu": "https://xueqiu.com/S/SH600519",
```
```python
```

<!-- replace-all: tests/test_browser_slots.py -->
```python
"xiaohongshu"
```
```python
"reddit"
```

<!-- replace-all: tests/test_run_windows.py -->
```python
xiaohongshu
```
```python
reddit
```

<!-- replace: tests/test_unified_entry.py -->
```python
from agent_reach.channels.v2ex import _parse_topic_id
```
```python
```

<!-- cut: tests/test_unified_entry.py -->
```python
325-331	def test_v2ex_topic_id_forms()	
```

<!-- replace-all: tests/test_unified_entry.py -->
```python
xiaohongshu
```
```python
reddit
```

<!-- replace: tests/test_native_access_errors.py -->
```python
from agent_reach.channels import github, xueqiu, youtube
```
```python
from agent_reach.channels import github, youtube
```

<!-- cut: tests/test_native_access_errors.py -->
```python
35-59	def _http_error(	
68-87		
```

<!-- replace: tests/test_release_policy.py -->
```python
    from agent_reach.channels.xiaohongshu import XiaoHongShuChannel
    ch = XiaoHongShuChannel()
    state.mutate(lambda data: data["channels"].update(xiaohongshu={"added_at": state.now()}))
```
```python
    from agent_reach.channels.reddit import RedditChannel
    ch = RedditChannel()
    state.mutate(lambda data: data["channels"].update(reddit={"added_at": state.now()}))
```

<!-- replace-all: tests/test_release_policy.py -->
```python
xiaohongshu.com
```
```python
reddit.com
```

<!-- cut: tests/test_release_policy.py -->
```python
53-79	def test_boss_detail_uses_upstream_browser_adapter_without_native_http	
```

<!-- replace: tests/test_search_harness.py -->
```python
from agent_reach.channels.boss import BossChannel
```
```python
```

<!-- cut: tests/test_search_harness.py -->
```python
82-99	def test_boss_native_cdp_maps_results	
141-152		
```

<!-- replace: tests/test_channels.py -->
```python
from agent_reach.channels.v2ex import V2EXChannel
```
```python
```

<!-- replace: tests/test_channels.py -->
```python
from agent_reach.channels.xueqiu import XueqiuChannel
```
```python
```

<!-- cut: tests/test_channels.py -->
```python
48-153	class TestV2EXChannel:	
```

<!-- replace: tests/test_url_security.py -->
```python
from agent_reach.channels.bilibili import BilibiliChannel
```
```python
```

<!-- replace: tests/test_url_security.py -->
```python
from agent_reach.channels.v2ex import V2EXChannel
```
```python
```

<!-- replace: tests/test_url_security.py -->
```python
from agent_reach.channels.xiaohongshu import XiaoHongShuChannel
```
```python
```

<!-- replace: tests/test_url_security.py -->
```python
from agent_reach.channels.xiaoyuzhou import XiaoyuzhouChannel
```
```python
```

<!-- replace: tests/test_url_security.py -->
```python
from agent_reach.channels.xueqiu import XueqiuChannel
```
```python
```

<!-- cut: tests/test_url_security.py -->
```python
20-24	        (XiaoHongShuChannel(), "https://www.xiaohongshu.com/explore/1"),	        (XueqiuChannel(), "https://stock.xueqiu.com/v5/stock/quote"),
39-44	        (XiaoHongShuChannel(), "https://xiaohongshu.com.evil.test/explore/1"),	        (XueqiuChannel(), "https://xueqiu.com@evil.test/S/SH600519"),
74-78	        (	        ),
79-83	        (	        ),
110-111	        (V2EXChannel(), "v2ex.com"),	        (XiaoyuzhouChannel(), "xiaoyuzhoufm.com"),
```

<!-- replace-all: tests/test_session_onboarding.py -->
```python
from agent_reach.channels.xiaohongshu import XiaoHongShuChannel
```
```python
from agent_reach.channels.reddit import RedditChannel
```

<!-- replace-all: tests/test_session_onboarding.py -->
```python
XiaoHongShuChannel()
```
```python
RedditChannel()
```

<!-- replace-all: tests/test_session_onboarding.py -->
```python
xiaohongshu
```
```python
reddit
```

<!-- cut: tests/test_session_onboarding.py -->
```python
274-303		    assert out[0]['text']=='Saved native login works'
313-330		    sync.assert_called_once_with()
```

<!-- cut: tests/test_security_report_fixes.py -->
```python
3-54	import os	
```

<!-- replace: tests/test_security_report_fixes.py -->
```python
"""Fixes from the 1.6.1 private security report."""


def test_cdp_only_connects_to_our_loopback_port
```
```python
"""Fixes from the 1.6.1 private security report."""

import pytest

from agent_reach.runtime import cdp, tools


def test_cdp_only_connects_to_our_loopback_port
```

<!-- replace: tests/test_manage.py -->
```python
    env["system"]["bili"] = "/usr/bin/bili"
    assert tools.resolve("bili") == "/usr/bin/bili"
```
```python
    env["system"]["cloakbrowser"] = "/usr/bin/cloakbrowser"
    assert tools.resolve("cloakbrowser") == "/usr/bin/cloakbrowser"
```

<!-- replace: tests/test_manage.py -->
```python
tools._private_bin(tools.TOOLS["bili-cli"], "bili"))
```
```python
tools._private_bin(tools.TOOLS["cloakbrowser"], "cloakbrowser"))
```

<!-- replace: tests/test_manage.py -->
```python
    data["tools"]["bili-cli"] = {"spec": "bilibili-cli==0.6.2", "owner": "agent-reach", "scope": "private"}
```
```python
    data["tools"]["cloakbrowser"] = {"spec": "cloakbrowser==0.6.3", "owner": "agent-reach", "scope": "private"}
```

<!-- replace: tests/test_manage.py -->
```python
    assert tools.install_spec(tools.TOOLS["bili-cli"]) == "bilibili-cli==0.6.2"
    spec = tools.install_spec(tools.TOOLS["boss-agent-cli"])
    assert "git+" not in spec and spec.endswith("/4c991b77086a203173bf08a4cb64a23af6514fe6.zip")
```
```python
    assert tools.install_spec(tools.TOOLS["cloakbrowser"]) == "cloakbrowser==0.6.3"
    # Without a tested version, a floor or an exclusion, the spec is the plain package name.
    assert tools.install_spec(tools.TOOLS["ffmpeg"]) == "imageio-ffmpeg"
    url = "pkg @ https://example.invalid/pkg.zip"
    assert tools.install_spec(tools.Tool("d", "pip", url, ("d",))) == url
```

<!-- replace-all: tests/test_manage.py -->
```python
tools.resolve("bili")
```
```python
tools.resolve("cloakbrowser")
```

<!-- replace: tests/test_manage.py -->
```python
"log in to bili"
```
```python
"log in to cap"
```

<!-- replace-all: tests/test_manage.py -->
```python
"bili"
```
```python
"cap"
```

<!-- replace-all: tests/test_manage.py -->
```python
bili2
```
```python
cap2
```

<!-- replace-all: tests/test_manage.py -->
```python
Bili2
```
```python
Cap2
```

<!-- replace-all: tests/test_manage.py -->
```python
Bili
```
```python
Cap
```

<!-- replace-all: tests/test_manage.py -->
```python
bili-cli
```
```python
cloakbrowser
```

<!-- replace-all: tests/test_manage.py -->
```python
xiaoyuzhou
```
```python
retired
```

<!-- replace: tests/test_manage.py -->
```python
    (state.root() / "config.yaml").write_text("twitter_auth_token: t\nxueqiu_cookie: c\n")
    result = manage.migrate()
    assert result["suggested_channels"] == ["twitter", "xueqiu"]
```
```python
    (state.root() / "config.yaml").write_text("twitter_auth_token: t\n")
    result = manage.migrate()
    assert result["suggested_channels"] == ["twitter"]
```

<!-- replace: tests/test_channels.py -->
```python
"""Tests for channel registry basics, URL routing and Xueqiu session helpers."""
```
```python
"""Tests for channel registry basics and URL routing."""
```

<!-- replace: tests/test_channels.py -->
```python
        assert "v2ex" in names
```
```python
        assert "linkedin" in names
```

<!-- replace: tests/test_channels.py -->
```python
        assert not ch.can_handle("https://v2ex.com/t/123")
```
```python
        assert not ch.can_handle("https://www.linkedin.com/in/example")
```

<!-- replace: tests/test_native_access_errors.py -->
```python
from agent_reach.runtime.result import ReachError, classify
```
```python
from agent_reach.runtime.result import ReachError
```

<!-- replace: tests/test_release_policy.py -->
```python
import json
import time
```
```python
import time
```

<!-- replace-all: tests/test_release_policy.py -->
```python
bili-cli
```
```python
retired-tool
```

<!-- replace: tests/test_search_harness.py -->
```python
("Boss rejected the current browser environment", "PLATFORM_BLOCKED"),
```
```python
("The site rejected the current browser environment", "PLATFORM_BLOCKED"),
```

<!-- replace: tests/test_search_harness.py -->
```python
opencli_call("boss", ["search", "Python"], timeout=1)
```
```python
opencli_call("linkedin", ["jobs", "Python"], timeout=1)
```

<!-- replace: tests/test_session_onboarding.py -->
```python
'reddit':{'blocked':True},'bilibili':{'source':'manual'},'reddit':{'source':'previous','copied_cookies':10}}))
```
```python
'twitter':{'blocked':True},'linkedin':{'source':'manual'},'reddit':{'source':'previous','copied_cookies':10}}))
```

<!-- replace: tests/test_session_onboarding.py -->
```python
assert saved['session_reuse']['reddit']['blocked']
```
```python
assert saved['session_reuse']['twitter']['blocked']
```

<!-- replace: tests/test_session_onboarding.py -->
```python
assert saved['session_reuse']['bilibili']['source']=='manual'
```
```python
assert saved['session_reuse']['linkedin']['source']=='manual'
```

<!-- replace: tests/test_manage.py -->
```python
login_argv = ("cap", "login")
```
```python
login_argv = ("cloakbrowser", "login")
```

<!-- replace: tests/test_manage.py -->
```python
tools.ensure("cloakbrowser")
    assert tools.resolve("cloakbrowser") == str(
```
```python
tools.ensure("cloakbrowser")
    tools.ensure("node")
    assert tools.resolve("npm") == str(
        tools._private_bin(tools.TOOLS["node"], "npm"))
    assert tools.resolve("cloakbrowser") == str(
```

<!-- append: tests/test_i18n.py -->
```python


def test_the_suite_stays_english_on_a_serbian_machine(monkeypatch):
    """Other tests assert English UI text; the autouse fixture keeps them green on any locale."""
    for var in ("LC_ALL", "LC_MESSAGES", "LANG"):
        monkeypatch.setenv(var, "sr_RS.UTF-8")
    assert i18n.ui_lang() == "en"
```

<!-- delete: tests/test_bilibili_login.py -->

<!-- delete: tests/test_boss_channel.py -->

<!-- delete: tests/test_v2ex_channel.py -->

<!-- delete: tests/test_xiaohongshu_comments.py -->

<!-- delete: tests/test_xiaohongshu_read.py -->

<!-- delete: tests/test_xueqiu_channel.py -->

- [ ] **Step 2: Run the three gates**

```bash
.venv/bin/python -m pytest tests -q -p no:cacheprovider
.venv/bin/ruff check .
.venv/bin/mypy agent_reach
```
Expected: 735 passed (830 minus the tests of the six deleted modules, plus one new test), `All checks passed!`, `Success: no issues found in 62 source files`. The runtime still has all 25 channels, so nothing is red in this task.

- [ ] **Step 3: Commit**

```bash
git add -A tests/conftest.py tests/test_channel_contracts.py tests/test_browser_slots.py tests/test_run_windows.py tests/test_unified_entry.py tests/test_native_access_errors.py tests/test_release_policy.py tests/test_search_harness.py tests/test_channels.py tests/test_url_security.py tests/test_session_onboarding.py tests/test_security_report_fixes.py tests/test_manage.py tests/test_i18n.py tests/test_bilibili_login.py tests/test_boss_channel.py tests/test_v2ex_channel.py tests/test_xiaohongshu_comments.py tests/test_xiaohongshu_read.py tests/test_xueqiu_channel.py
git commit -m "test: use only the remaining channels in the test suite"
```

### Task 2: Remove the six channels, their tools and their report entries

**Files:** `tests/test_registry_order.py`, `tests/test_manage.py`, `tests/test_i18n.py`, `agent_reach/channels/__init__.py`, `agent_reach/runtime/tools.py`, `agent_reach/runtime/sessions.py`, `agent_reach/runtime/manage.py`, `agent_reach/runtime/dispatch.py`, `agent_reach/runtime/cli.py`, `agent_reach/runtime/state.py`, `agent_reach/runtime/legacy.py`, `agent_reach/backends/__init__.py`, `agent_reach/channels/base.py`, `agent_reach/runtime/onboarding.py`, `.github/workflows/pytest.yml`, `.github/release-acceptance.json`, `agent_reach/skill/references/capabilities.md`, `agent_reach/skill/references/capabilities_en.md`; deleted: `agent_reach/channels/bilibili.py`, `agent_reach/channels/boss.py`, `agent_reach/channels/xueqiu.py`, `agent_reach/channels/xiaohongshu.py`, `agent_reach/channels/xiaoyuzhou.py`, `agent_reach/channels/v2ex.py`, `agent_reach/backends/boss_native.py`, `agent_reach/scripts/transcribe_xiaoyuzhou.sh`, `agent_reach/runtime/no_browser_cookies/browser_cookie3.py`

Three tests pin the removal before it happens: none of the six names is registered, `sync()` drops
a saved `bilibili` together with its private `bili-cli`, and `migrate()` never suggests a channel
that is not registered. The no-Chinese guard grows from ten modules to every `.py`, `.md` and `.sh`
file of the package, with an allowlist of exactly the two detector modules. Then the channels go:
the registry, the two private tools, the branches that served them in `tools.py`, `sessions.py`,
`dispatch.py` and `manage.py`, the Boss CDP helpers, the six entries of every report table in
`onboarding.py` and the six rows of both capability tables. The wheel check in
`.github/workflows/pytest.yml` asserted two of the deleted files and now asserts that they are
absent; the release acceptance manifest loses the rows and waivers of the six. Existing installs
need no migration code: `sync()` already reports a saved channel this version does not register,
and `tools.prune()` removes a private tool that no channel needs.

- [ ] **Step 1: Add the tests first**

<!-- append: tests/test_registry_order.py -->
```python


REMOVED = ("bilibili", "boss", "v2ex", "xiaohongshu", "xiaoyuzhou", "xueqiu")


def test_the_chinese_channels_are_no_longer_registered():
    from agent_reach.channels import get_channel

    names = {channel.name for channel in ALL_CHANNELS}
    assert not names & set(REMOVED)
    assert all(get_channel(name) is None for name in REMOVED)
    assert len(names) == 19
```

<!-- append: tests/test_manage.py -->
```python


def test_update_drops_a_channel_this_version_no_longer_has_and_removes_its_private_tool(env):
    state.mutate(lambda data: (
        data["channels"].update({"bilibili": {"added_at": "2026-01-01T00:00:00Z"}}),
        data["tools"].update({"bili-cli": {"owner": "agent-reach", "scope": "private",
                                           "version": "0.6.2"}})))
    (tools.tool_dir("bili-cli") / "bin").mkdir(parents=True)
    out = manage.sync()
    assert out["dropped_channels"] == ["bilibili"]
    assert "bili-cli" in out["removed_tools"] and not tools.tool_dir("bili-cli").exists()
    saved = state.load()
    assert "bilibili" not in saved["channels"] and "bili-cli" not in saved["tools"]
    assert any("bilibili" in action for action in out["user_actions"])
    assert "bili-cli" not in tools.TOOLS, "the tool of a removed channel is no longer shipped"


def test_migration_never_suggests_a_channel_that_is_not_registered(env, monkeypatch):
    (state.root()).mkdir(parents=True, exist_ok=True)
    (state.root() / "config.yaml").write_text(
        "twitter_auth_token: t\nxueqiu_cookie: c\nxhs_cookie: x\n")
    # every command an older release may have left on PATH is still there
    monkeypatch.setattr(manage.shutil, "which", lambda cmd, *a, **k: f"/usr/bin/{cmd}")
    result = manage.migrate()
    assert result["suggested_channels"] == ["reddit", "twitter"]
```

<!-- replace: tests/test_i18n.py -->
```python
@pytest.mark.parametrize("module", [
    "runtime/i18n.py", "runtime/onboarding.py", "runtime/manage.py", "runtime/cli.py",
    "runtime/sessions.py", "runtime/browser_watcher.py", "config.py", "utils/paths.py",
    "channels/web.py", "channels/base.py",
])
def test_code_outside_the_detectors_contains_no_chinese(module):
    path = ROOT / "agent_reach" / module
    assert not has_cjk(path.read_text(encoding="utf-8")), path
```
```python
#: The two modules that match Chinese-language login walls and captchas on purpose.
DETECTORS = {"runtime/public_web.py", "backends/opencli.py"}
PACKAGE_TEXT = sorted(
    str(path.relative_to(ROOT / "agent_reach"))
    for path in (ROOT / "agent_reach").rglob("*")
    if path.suffix in (".py", ".md", ".sh")
    and path.relative_to(ROOT / "agent_reach").as_posix() not in DETECTORS
)


@pytest.mark.parametrize("relative", PACKAGE_TEXT)
def test_package_text_contains_no_chinese_outside_the_detectors(relative):
    path = ROOT / "agent_reach" / relative
    assert not has_cjk(path.read_text(encoding="utf-8")), path
```

- [ ] **Step 2: Run them to verify they fail**

Run: `.venv/bin/python -m pytest tests/test_i18n.py tests/test_manage.py tests/test_registry_order.py -q -p no:cacheprovider`
Expected: 10 failures: the three new tests (`test_the_chinese_channels_are_no_longer_registered`, `test_update_drops_a_channel_this_version_no_longer_has_and_removes_its_private_tool`, `test_migration_never_suggests_a_channel_that_is_not_registered`), and `test_package_text_contains_no_chinese_outside_the_detectors` for `backends/boss_native.py`, `channels/bilibili.py`, `channels/boss.py`, `channels/xiaohongshu.py`, `channels/xiaoyuzhou.py`, `channels/xueqiu.py` and `scripts/transcribe_xiaoyuzhou.sh`.

- [ ] **Step 3: Remove the channels**

<!-- file: agent_reach/channels/__init__.py -->
```python
# -*- coding: utf-8 -*-
"""
Channel registry — every platform exposed by `agent-reach <channel> <action>`.
"""

from typing import List, Optional

from .base import Channel
from .facebook import FacebookChannel
from .factcheck import FactcheckChannel
from .github import GitHubChannel
from .helloworld import HelloWorldChannel
from .infostud import InfostudChannel
from .instagram import InstagramChannel
from .joberty import JobertyChannel
from .kupujemprodajem import KupujemProdajemChannel
from .linkedin import LinkedInChannel
from .nekretnine import NekretnineChannel
from .news import NewsChannel
from .polovniautomobili import PolovniAutomobiliChannel
from .reddit import RedditChannel
from .startit import StartitChannel
from .startutfunds import StartutfundsChannel
from .tiktokcharts import TikTokChartsChannel
from .twitter import TwitterChannel
from .web import WebChannel
from .youtube import YouTubeChannel

#: Display order everywhere: Serbian default, Serbian experimental, global default,
#: global optional, global experimental. `read <url>` is not affected: web is the
#: fallback for every URL and the hosts of the groups do not overlap.
ALL_CHANNELS: List[Channel] = [
    NewsChannel(),
    FactcheckChannel(),
    InfostudChannel(),
    StartitChannel(),
    JobertyChannel(),
    HelloWorldChannel(),
    StartutfundsChannel(),
    NekretnineChannel(),
    KupujemProdajemChannel(),
    PolovniAutomobiliChannel(),
    TikTokChartsChannel(),
    GitHubChannel(),
    YouTubeChannel(),
    WebChannel(),
    RedditChannel(),
    LinkedInChannel(),
    TwitterChannel(),
    FacebookChannel(),
    InstagramChannel(),
]


def get_channel(name: str) -> Optional[Channel]:
    """Get a channel by name."""
    for ch in ALL_CHANNELS:
        if ch.name == name:
            return ch
    return None


def get_all_channels() -> List[Channel]:
    """Get all registered channels."""
    return ALL_CHANNELS


__all__ = [
    "Channel",
    "ALL_CHANNELS",
    "get_channel",
    "get_all_channels",
]
```

<!-- delete: agent_reach/channels/bilibili.py -->

<!-- delete: agent_reach/channels/boss.py -->

<!-- delete: agent_reach/channels/xueqiu.py -->

<!-- delete: agent_reach/channels/xiaohongshu.py -->

<!-- delete: agent_reach/channels/xiaoyuzhou.py -->

<!-- delete: agent_reach/channels/v2ex.py -->

<!-- delete: agent_reach/backends/boss_native.py -->

<!-- delete: agent_reach/scripts/transcribe_xiaoyuzhou.sh -->

<!-- delete: agent_reach/runtime/no_browser_cookies/browser_cookie3.py -->

<!-- replace: agent_reach/runtime/tools.py -->
```python
        Tool("bili-cli", "pip", "bilibili-cli", ("bili",), tested="0.6.2"),
```
```python
```

<!-- replace: agent_reach/runtime/tools.py -->
```python
        Tool(
            "boss-agent-cli", "pip",
            "boss-agent-cli @ https://github.com/can4hou6joeng4/boss-agent-cli/archive/4c991b77086a203173bf08a4cb64a23af6514fe6.zip",
            ("boss",),
        ),
```
```python
```

<!-- replace: agent_reach/runtime/tools.py -->
```python
    pinned_mismatch = False
    if private_ok and tool.name == "boss-agent-cli":
        venv = tool_dir(tool.name) / "venv"
        sources = list(venv.glob("**/boss_agent_cli-*.dist-info/direct_url.json"))
        expected = tool.package.split(" @ ", 1)[-1].strip()
        try:
            source = json.loads(sources[0].read_text()) if sources else {}
            commit = expected.rsplit("/", 1)[-1].removesuffix(".zip")
            pinned_mismatch = not (source.get("url") == expected or
                source.get("vcs_info", {}).get("commit_id") == commit)
        except (OSError, ValueError):
            pinned_mismatch = True
```
```python
```

<!-- replace: agent_reach/runtime/tools.py -->
```python
    if not private_ok or not ours or upgrade or pinned_mismatch or bad_dep:
```
```python
    if not private_ok or not ours or upgrade or bad_dep:
```

<!-- replace: agent_reach/runtime/sessions.py -->
```python
    env = {"HOME": home, "USERPROFILE": home}
    if tool == "bili-cli":
        # bili-cli falls back to reading the user's own browser cookies with
        # browser-cookie3, which on Windows finds them without HOME. Shadow that
        # module so the import fails and bili-cli uses only its saved login.
        env["PYTHONPATH"] = str(Path(__file__).parent / "no_browser_cookies")
    return env
```
```python
    return {"HOME": home, "USERPROFILE": home}
```

<!-- replace: agent_reach/runtime/sessions.py -->
```python
    root = sessions_root() / tool
    if tool == "bili-cli":
        # A QR flow can exit successfully while saving an empty credential.
        # Read access requires sessdata; file presence alone is not a login.
        try:
            data = json.loads((root / ".bilibili-cli" / "credential.json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return False
        sessdata = data.get("sessdata") if isinstance(data, dict) else None
        return isinstance(sessdata, str) and bool(sessdata.strip())
    return root.is_dir() and any(p.is_file() for p in root.rglob("*"))
```
```python
    root = sessions_root() / tool
    return root.is_dir() and any(p.is_file() for p in root.rglob("*"))
```

<!-- replace: agent_reach/runtime/manage.py -->
```python
if relevant & {"opencli", "boss-agent-cli"} else None
```
```python
if "opencli" in relevant else None
```

<!-- replace: agent_reach/runtime/manage.py -->
```python
_LEGACY_KEYS = {"twitter_auth_token": "twitter", "twitter_ct0": "twitter", "xueqiu_cookie": "xueqiu",
                "xhs_cookie": "xiaohongshu"}
_LEGACY_COMMANDS = {"twitter": "twitter", "xhs": "xiaohongshu", "opencli": "xiaohongshu", "rdt": "reddit",
                    "bili": "bilibili", "boss": "boss"}
```
```python
_LEGACY_KEYS = {"twitter_auth_token": "twitter", "twitter_ct0": "twitter"}
_LEGACY_COMMANDS = {"twitter": "twitter", "rdt": "reddit"}
```

<!-- replace: agent_reach/runtime/dispatch.py -->
```python
browser_action = any(b[0] in {"opencli", "boss-agent-cli"} for b in action.backends)
```
```python
browser_action = any(b[0] == "opencli" for b in action.backends)
```

<!-- replace: agent_reach/runtime/cli.py -->
```python
  agent-reach <channel> <action> [args]   e.g. agent-reach bilibili search python
```
```python
  agent-reach <channel> <action> [args]   e.g. agent-reach github search python
```

<!-- replace: agent_reach/runtime/state.py -->
```python
"channels": {"bilibili": {"added_at"
```
```python
"channels": {"reddit": {"added_at"
```

<!-- replace: agent_reach/runtime/state.py -->
```python
"tools": {"bili-cli": {"owner"
```
```python
"tools": {"cloakbrowser": {"owner"
```

<!-- replace: agent_reach/runtime/state.py -->
```python
"version": "0.6.2"}},
```
```python
"version": "0.6.3"}},
```

<!-- replace: agent_reach/runtime/state.py -->
```python
"checks": {"bilibili": {"at"
```
```python
"checks": {"reddit": {"at"
```

<!-- replace: agent_reach/runtime/legacy.py -->
```python
the user's other tools (twitter-cli, bili, ...) and data are never touched.
```
```python
the user's other tools (twitter-cli, ...) and data are never touched.
```

<!-- replace: agent_reach/backends/__init__.py -->
```python
(e.g. OpenCLI covers xiaohongshu/reddit/twitter/facebook/instagram through
```
```python
(e.g. OpenCLI covers reddit/twitter/facebook/instagram through
```

<!-- replace: agent_reach/channels/base.py -->
```python
Each channel represents a platform (YouTube, GitHub, V2EX, ...) and declares:
```
```python
Each channel represents a platform (news, GitHub, YouTube, ...) and declares:
```

<!-- replace: agent_reach/runtime/onboarding.py -->
```python
    auth_actions = {'bilibili': ['subtitle'], 'xueqiu': ['hot_posts', 'hot_stocks']}.get(
            ch.name, names if can_login else [])
```
```python
    auth_actions = names if can_login else []
```

<!-- replace: agent_reach/runtime/onboarding.py -->
```python
such as Twitter and Xiaohongshu, now use Agent "
```
```python
such as Twitter and Reddit, now use Agent "
```

<!-- replace: agent_reach/runtime/onboarding.py -->
```python
"- Platforme koje zahtevaju prijavu, kao Twitter i Xiaohongshu, sada koriste "
```
```python
"- Platforme koje zahtevaju prijavu, kao Twitter i Reddit, sada koriste "
```

<!-- replace: agent_reach/runtime/onboarding.py -->
```python
"- Command-line tools you installed yourself earlier (such as twitter-cli, "
                       "bili) were left as they are; nothing was deleted.",
```
```python
"- Command-line tools you installed yourself earlier (such as twitter-cli) "
                       "were left as they are; nothing was deleted.",
```

<!-- replace: agent_reach/runtime/onboarding.py -->
```python
"- Komandni alati koje ste ranije sami instalirali (npr. twitter-cli, bili) "
                       "nisu dirani; ništa nije obrisano."),
```
```python
"- Komandni alati koje ste ranije sami instalirali (npr. twitter-cli) "
                       "nisu dirani; ništa nije obrisano."),
```

<!-- replace: agent_reach/runtime/sessions.py -->
```python
import json
import shutil
```
```python
import shutil
```

<!-- cut: agent_reach/runtime/onboarding.py -->
```python
79-83	    'bilibili': _pair(	        "vraćaju komentare i odgovore."),
84-86	    'xiaoyuzhou': _pair(	        "Transkripcija zahteva Groq ključ; instalacija kanala ne zahteva prijavu."),
87-91	    'v2ex': _pair(	        "posebnu proveru."),
102-106	    'xiaohongshu': _pair(	        "su tekst i komentari čitljivi."),
122-126	    'boss': _pair(	        "provere."),
127-131	    'xueqiu': _pair(	        "po izabranom putu."),
174-180	    'bilibili': [_pair(	                       "ceo video sa više delova.")],
189-192	    'xiaohongshu': [_pair(	                          "ne obećava kompletan izvoz.")],
205-208	    'boss': [_pair(	                   "garantuje da platforma i dalje dozvoljava pristup.")],
209-211	    'v2ex': [_pair(	                   "Potpunost odgovora treba proveriti kroz straničenje i stvarni broj vraćenih.")],
245-246	    'bilibili': (_pair(	                 _pair("❌ read subtitles", "❌ čitajte titlove")),
247-249	    'xiaohongshu': (_pair(	                          "❌ pretraga na sajtu, čitajte tekst, vidite komentare")),
250-251	    'boss': (_pair(	             _pair("❌ in-site search, read details", "❌ pretraga na sajtu, čitajte detalje")),
252-252	    'v2ex': (_pair(	    'v2ex': (_pair("✅ read topics, see replies", "✅ čitajte teme, vidite odgovore"), _NONE),
253-254	    'xueqiu': (_pair(	               _pair("❌ see hot posts, see hot stocks", "❌ vidite popularne postove i deonice")),
255-255	    'xiaoyuzhou': (_pair(	    'xiaoyuzhou': (_pair("🔑 transcription needs a key", "🔑 transkripcija traži ključ"), _NONE),
278-278	    'bilibili': _pair(	    'bilibili': _pair("Bilibili", "Bilibili"),
279-279	    'xiaohongshu': _pair(	    'xiaohongshu': _pair("Xiaohongshu", "Xiaohongshu"),
280-280	    'boss': _pair(	    'boss': _pair("Boss Zhipin", "Boss Zhipin"),
281-281	    'v2ex': _pair(	    'v2ex': _pair("V2EX", "V2EX"),
282-282	    'xueqiu': _pair(	    'xueqiu': _pair("Xueqiu", "Xueqiu"),
283-283	    'xiaoyuzhou': _pair(	    'xiaoyuzhou': _pair("Xiaoyuzhou FM", "Xiaoyuzhou FM"),
500-540		    return browser.CDP_URL
```

<!-- replace: agent_reach/runtime/onboarding.py -->
```python
"""Read-only session discovery and explicit connection choices. Never logs a user in.
```
```python
"""The installation report and the setup capability summary. Never logs a user in.
```

<!-- replace: agent_reach/runtime/onboarding.py -->
```python
import json
import urllib.request
from datetime import datetime
from typing import Dict, List, Optional
from urllib.parse import urlsplit

from agent_reach.utils.url import host_matches

from .i18n import ui_lang
from .result import BAD_INPUT, ReachError
```
```python
from datetime import datetime
from typing import Dict, List, Optional

from .i18n import ui_lang
```

<!-- replace: agent_reach/runtime/manage.py -->
```python
"to open the shared dedicated browser or native login flow.")
```
```python
"to open the shared dedicated browser.")
```

<!-- replace: agent_reach/runtime/onboarding.py -->
```python
'may_enable_actions': [name for name in auth_actions if name in names],
```
```python
'may_enable_actions': list(auth_actions),
```

<!-- replace: agent_reach/runtime/onboarding.py -->
```python
    'legend': _pair("✅ no login needed; ❌ try after logging in; 🔑 needs a key; — no extra login.",
                    "✅ bez prijave; ❌ probajte posle prijave; 🔑 potreban ključ; — bez dodatne "
                    "prijave."),
```
```python
    'legend': _pair("✅ no login needed; ❌ try after logging in; — no extra login.",
                    "✅ bez prijave; ❌ probajte posle prijave; — bez dodatne prijave."),
```

<!-- replace: .github/workflows/pytest.yml -->
```text
          assert "agent_reach/channels/xiaoyuzhou.py" in names
          assert "agent_reach/scripts/transcribe_xiaoyuzhou.sh" in names
          for retired in ("agent_reach/mcp_server.py", "agent_reach/runtime/ask.py",
                          "agent_reach/backends/cloak_worker.py", "agent_reach/runtime/opencli_compat.py"):
```
```text
          for retired in ("agent_reach/mcp_server.py", "agent_reach/runtime/ask.py",
                          "agent_reach/backends/cloak_worker.py", "agent_reach/runtime/opencli_compat.py",
                          "agent_reach/channels/xiaoyuzhou.py", "agent_reach/scripts/transcribe_xiaoyuzhou.sh",
                          "agent_reach/backends/boss_native.py",
                          "agent_reach/runtime/no_browser_cookies/browser_cookie3.py"):
```

<!-- file: .github/release-acceptance.json -->
```text
{
 "source_sha256": "b137c007a4de7fd2ff95bd08ee8e8b1548f2c8f1fa729cf79cac5d0a30d1825b",
 "release_ready": true,
 "pending": [],
 "waived": [
  {
   "channel": "reddit",
   "action": "subreddit",
   "reason": "Reddit's site tool returns HTML instead of data and subreddit has no public-web route yet; approved to ship untested in 1.6.1 and 1.6.2"
  },
  {
   "channel": "instagram",
   "action": "search",
   "reason": "No Instagram login on the test machine; approved to ship untested in 1.6.1 and 1.6.2"
  },
  {
   "channel": "instagram",
   "action": "profile",
   "reason": "No Instagram login on the test machine; approved to ship untested in 1.6.1 and 1.6.2"
  },
  {
   "channel": "instagram",
   "action": "posts",
   "reason": "No Instagram login on the test machine; approved to ship untested in 1.6.1 and 1.6.2"
  },
  {
   "channel": "twitter",
   "action": "search",
   "reason": "X login on the test machine has expired; approved to ship untested in 1.6.2"
  },
  {
   "channel": "twitter",
   "action": "profile",
   "reason": "X login on the test machine has expired; approved to ship untested in 1.6.2"
  },
  {
   "channel": "twitter",
   "action": "tweets",
   "reason": "X login on the test machine has expired; approved to ship untested in 1.6.2"
  },
  {
   "channel": "twitter",
   "action": "thread",
   "reason": "X login on the test machine has expired; approved to ship untested in 1.6.2"
  },
  {
   "channel": "youtube",
   "action": "read",
   "reason": "YouTube's bot check blocks the test network's exit IP (newer yt-dlp fails the same way); approved to ship untested in 1.6.2"
  },
  {
   "channel": "youtube",
   "action": "subtitle",
   "reason": "YouTube's bot check blocks the test network's exit IP (newer yt-dlp fails the same way); approved to ship untested in 1.6.2"
  },
  {
   "channel": "youtube",
   "action": "transcribe",
   "reason": "YouTube's bot check blocks the test network's exit IP (newer yt-dlp fails the same way); approved to ship untested in 1.6.2"
  }
 ],
 "results": [
  {
   "channel": "facebook",
   "action": "profile",
   "method": "real-cli",
   "backend": "opencli",
   "item_count": 1,
   "at": "2026-12-12T06:58:48.047200+00:00",
   "os": "Darwin",
   "source_sha256": "b137c007a4de7fd2ff95bd08ee8e8b1548f2c8f1fa729cf79cac5d0a30d1825b",
   "passed": true,
   "error": null
  },
  {
   "channel": "facebook",
   "action": "search",
   "method": "real-cli",
   "backend": "public-web",
   "item_count": 2,
   "at": "2026-12-12T06:58:38.930552+00:00",
   "os": "Darwin",
   "source_sha256": "b137c007a4de7fd2ff95bd08ee8e8b1548f2c8f1fa729cf79cac5d0a30d1825b",
   "passed": true,
   "error": null
  },
  {
   "channel": "github",
   "action": "read",
   "method": "real-cli",
   "backend": "gh",
   "item_count": 1,
   "at": "2026-12-12T06:56:46.201179+00:00",
   "os": "Darwin",
   "source_sha256": "b137c007a4de7fd2ff95bd08ee8e8b1548f2c8f1fa729cf79cac5d0a30d1825b",
   "passed": true,
   "error": null
  },
  {
   "channel": "github",
   "action": "search",
   "method": "real-cli",
   "backend": "gh",
   "item_count": 2,
   "at": "2026-12-12T06:56:42.347249+00:00",
   "os": "Darwin",
   "source_sha256": "b137c007a4de7fd2ff95bd08ee8e8b1548f2c8f1fa729cf79cac5d0a30d1825b",
   "passed": true,
   "error": null
  },
  {
   "channel": "instagram",
   "action": "posts",
   "method": "real-cli",
   "backend": null,
   "item_count": 0,
   "at": "2026-12-12T06:59:07.101080+00:00",
   "os": "Darwin",
   "source_sha256": "b137c007a4de7fd2ff95bd08ee8e8b1548f2c8f1fa729cf79cac5d0a30d1825b",
   "passed": false,
   "error": "NEED_LOGIN"
  },
  {
   "channel": "instagram",
   "action": "profile",
   "method": "real-cli",
   "backend": null,
   "item_count": 0,
   "at": "2026-12-12T06:59:03.295963+00:00",
   "os": "Darwin",
   "source_sha256": "b137c007a4de7fd2ff95bd08ee8e8b1548f2c8f1fa729cf79cac5d0a30d1825b",
   "passed": false,
   "error": "NEED_LOGIN"
  },
  {
   "channel": "instagram",
   "action": "search",
   "method": "real-cli",
   "backend": null,
   "item_count": 0,
   "at": "2026-12-12T06:58:56.951620+00:00",
   "os": "Darwin",
   "source_sha256": "b137c007a4de7fd2ff95bd08ee8e8b1548f2c8f1fa729cf79cac5d0a30d1825b",
   "passed": false,
   "error": "NEED_LOGIN"
  },
  {
   "channel": "linkedin",
   "action": "jobs",
   "method": "real-cli",
   "backend": "opencli",
   "item_count": 2,
   "at": "2026-12-12T06:59:35.846263+00:00",
   "os": "Darwin",
   "source_sha256": "b137c007a4de7fd2ff95bd08ee8e8b1548f2c8f1fa729cf79cac5d0a30d1825b",
   "passed": true,
   "error": null
  },
  {
   "channel": "linkedin",
   "action": "read",
   "method": "real-cli",
   "backend": "public-web",
   "item_count": 1,
   "at": "2026-12-12T06:59:59.258202+00:00",
   "os": "Darwin",
   "source_sha256": "b137c007a4de7fd2ff95bd08ee8e8b1548f2c8f1fa729cf79cac5d0a30d1825b",
   "passed": true,
   "error": null
  },
  {
   "channel": "reddit",
   "action": "read",
   "method": "real-cli",
   "backend": "opencli",
   "item_count": 1,
   "at": "2026-12-12T06:57:49.698767+00:00",
   "os": "Darwin",
   "source_sha256": "b137c007a4de7fd2ff95bd08ee8e8b1548f2c8f1fa729cf79cac5d0a30d1825b",
   "passed": true,
   "error": null
  },
  {
   "channel": "reddit",
   "action": "search",
   "method": "real-cli",
   "backend": "public-web",
   "item_count": 2,
   "at": "2026-12-12T06:57:39.954010+00:00",
   "os": "Darwin",
   "source_sha256": "b137c007a4de7fd2ff95bd08ee8e8b1548f2c8f1fa729cf79cac5d0a30d1825b",
   "passed": true,
   "error": null
  },
  {
   "channel": "reddit",
   "action": "subreddit",
   "method": "real-cli",
   "backend": null,
   "item_count": 0,
   "at": "2026-12-12T06:57:59.556330+00:00",
   "os": "Darwin",
   "source_sha256": "b137c007a4de7fd2ff95bd08ee8e8b1548f2c8f1fa729cf79cac5d0a30d1825b",
   "passed": false,
   "error": "UPSTREAM_BROKEN"
  },
  {
   "channel": "twitter",
   "action": "profile",
   "method": "real-cli",
   "backend": null,
   "item_count": 0,
   "at": "2026-12-12T07:02:17.352197+00:00",
   "os": "Darwin",
   "source_sha256": "b137c007a4de7fd2ff95bd08ee8e8b1548f2c8f1fa729cf79cac5d0a30d1825b",
   "passed": false,
   "error": "NEED_LOGIN"
  },
  {
   "channel": "twitter",
   "action": "search",
   "method": "real-cli",
   "backend": null,
   "item_count": 0,
   "at": "2026-12-12T07:02:06.972417+00:00",
   "os": "Darwin",
   "source_sha256": "b137c007a4de7fd2ff95bd08ee8e8b1548f2c8f1fa729cf79cac5d0a30d1825b",
   "passed": false,
   "error": "UPSTREAM_BROKEN"
  },
  {
   "channel": "twitter",
   "action": "tweets",
   "method": "real-cli",
   "backend": null,
   "item_count": 0,
   "at": "2026-12-12T07:02:25.238590+00:00",
   "os": "Darwin",
   "source_sha256": "b137c007a4de7fd2ff95bd08ee8e8b1548f2c8f1fa729cf79cac5d0a30d1825b",
   "passed": false,
   "error": "UPSTREAM_BROKEN"
  },
  {
   "channel": "web",
   "action": "read",
   "method": "real-cli",
   "backend": "exa",
   "item_count": 1,
   "at": "2026-12-12T07:00:29.516732+00:00",
   "os": "Darwin",
   "source_sha256": "b137c007a4de7fd2ff95bd08ee8e8b1548f2c8f1fa729cf79cac5d0a30d1825b",
   "passed": true,
   "error": null
  },
  {
   "channel": "web",
   "action": "search",
   "method": "real-cli",
   "backend": "exa",
   "item_count": 2,
   "at": "2026-12-12T07:00:26.863868+00:00",
   "os": "Darwin",
   "source_sha256": "b137c007a4de7fd2ff95bd08ee8e8b1548f2c8f1fa729cf79cac5d0a30d1825b",
   "passed": true,
   "error": null
  },
  {
   "channel": "youtube",
   "action": "read",
   "method": "real-cli",
   "backend": null,
   "item_count": 0,
   "at": "2026-12-12T07:02:28.654509+00:00",
   "os": "Darwin",
   "source_sha256": "b137c007a4de7fd2ff95bd08ee8e8b1548f2c8f1fa729cf79cac5d0a30d1825b",
   "passed": false,
   "error": "PLATFORM_BLOCKED"
  },
  {
   "channel": "youtube",
   "action": "search",
   "method": "real-cli",
   "backend": "yt-dlp",
   "item_count": 2,
   "at": "2026-12-12T07:02:32.332855+00:00",
   "os": "Darwin",
   "source_sha256": "b137c007a4de7fd2ff95bd08ee8e8b1548f2c8f1fa729cf79cac5d0a30d1825b",
   "passed": true,
   "error": null
  },
  {
   "channel": "youtube",
   "action": "subtitle",
   "method": "real-cli",
   "backend": null,
   "item_count": 0,
   "at": "2026-12-12T07:02:35.802846+00:00",
   "os": "Darwin",
   "source_sha256": "b137c007a4de7fd2ff95bd08ee8e8b1548f2c8f1fa729cf79cac5d0a30d1825b",
   "passed": false,
   "error": "PLATFORM_BLOCKED"
  },
  {
   "channel": "youtube",
   "action": "transcribe",
   "method": "real-cli",
   "backend": null,
   "item_count": 0,
   "at": "2026-12-12T07:02:40.137231+00:00",
   "os": "Darwin",
   "source_sha256": "b137c007a4de7fd2ff95bd08ee8e8b1548f2c8f1fa729cf79cac5d0a30d1825b",
   "passed": false,
   "error": "UPSTREAM_BROKEN"
  }
 ]
}
```

<!-- cut: agent_reach/skill/references/capabilities.md -->
```text
34-39	| bilibili |	| xiaoyuzhou | Naslov i opis epizode | `transcribe` pretvara celu epizodu u tekst; korisnik obezbeđuje Groq ključ (`agent-reach configure groq-key`) |
```

<!-- cut: agent_reach/skill/references/capabilities_en.md -->
```text
34-39	| bilibili |	| xiaoyuzhou | Episode title and description | `transcribe` turns the whole episode into text; the user provides a Groq key (`agent-reach configure groq-key`) |
```

- [ ] **Step 4: Remove the two directories the deletions left behind**

Run: `rm -rf agent_reach/scripts agent_reach/runtime/no_browser_cookies`
Expected: no output. Both hold at most a gitignored `__pycache__` of the deleted module, so this changes no commit.

- [ ] **Step 5: Run the three gates**

```bash
.venv/bin/python -m pytest tests -q -p no:cacheprovider
.venv/bin/ruff check .
.venv/bin/mypy agent_reach
```
Expected: 788 passed (735 + 3 new tests; the guard now has 60 parameters, one per text file of the package outside the two detectors, instead of 10 modules), `All checks passed!`, `Success: no issues found in 54 source files` (eight were deleted).

- [ ] **Step 6: Commit**

```bash
git add -A tests/test_registry_order.py tests/test_manage.py tests/test_i18n.py agent_reach/channels/__init__.py agent_reach/channels/bilibili.py agent_reach/channels/boss.py agent_reach/channels/xueqiu.py agent_reach/channels/xiaohongshu.py agent_reach/channels/xiaoyuzhou.py agent_reach/channels/v2ex.py agent_reach/backends/boss_native.py agent_reach/scripts/transcribe_xiaoyuzhou.sh agent_reach/runtime/no_browser_cookies/browser_cookie3.py agent_reach/runtime/tools.py agent_reach/runtime/sessions.py agent_reach/runtime/manage.py agent_reach/runtime/dispatch.py agent_reach/runtime/cli.py agent_reach/runtime/state.py agent_reach/runtime/legacy.py agent_reach/backends/__init__.py agent_reach/channels/base.py agent_reach/runtime/onboarding.py .github/workflows/pytest.yml .github/release-acceptance.json agent_reach/skill/references/capabilities.md agent_reach/skill/references/capabilities_en.md
git commit -m "feat: remove the six Chinese channels and their tools"
```

### Task 3: The skill and its references lose the six channels

**Files:** `agent_reach/skill/SKILL.md`, `agent_reach/skill/SKILL_en.md`, `agent_reach/skill/references/sessions.md`, `agent_reach/skill/references/sessions_en.md`

The same lines go in the Serbian and the English edition: the Xiaohongshu and Boss notes of the
skill, the three rows of the capability table, and the paragraph on platform differences in the
sessions reference, whose only examples were Boss, Bilibili and Xueqiu. The rule about `next`
stays, without the Xueqiu example.

- [ ] **Step 1: Apply every marker of this task**

<!-- cut: agent_reach/skill/SKILL.md -->
```text
72-73	- Xiaohongshu `read` vraća	- Kad rezultat pretrage na Boss Zhipinu ima `salary_encoded=true`, nikad ne pogodaj cifre plate; čitaj link oglasa za čitljivu platu u detaljima.
```

<!-- cut: agent_reach/skill/SKILL_en.md -->
```text
72-73	- Xiaohongshu read returns text descriptions only	- When a Boss Zhipin search result has `salary_encoded=true`, never guess the salary digits; read the job link for the readable salary in the detail.
```

<!-- replace: agent_reach/skill/references/sessions.md -->
```text
- Ako `next` u rezultatu navodi dalje korake, uradi ih; neki kanali sa nativnim alatima (npr. Xueqiu) posle prijave traže još `agent-reach login <kanal> --sync`.
```
```text
- Ako `next` u rezultatu navodi dalje korake, uradi ih.
```

<!-- cut: agent_reach/skill/references/sessions.md -->
```text
31-36	## Razlike između platformi	
```

<!-- replace: agent_reach/skill/references/sessions_en.md -->
```text
- When `next` in the result names further steps, do them; some channels with native tools (Xueqiu, for example) need `agent-reach login <channel> --sync` once more after the login.
```
```text
- When `next` in the result names further steps, do them.
```

<!-- cut: agent_reach/skill/references/sessions_en.md -->
```text
31-36	## Differences between platforms	
```

- [ ] **Step 2: Run the three gates**

```bash
.venv/bin/python -m pytest tests -q -p no:cacheprovider
.venv/bin/ruff check .
.venv/bin/mypy agent_reach
```
Expected: 788 passed, `All checks passed!`, `Success: no issues found in 54 source files`.

- [ ] **Step 3: Commit**

```bash
git add -A agent_reach/skill/SKILL.md agent_reach/skill/SKILL_en.md agent_reach/skill/references/sessions.md agent_reach/skill/references/sessions_en.md
git commit -m "docs: drop the removed channels from the skill and its references"
```

### Task 4: README, docs, scripts and the changelog

**Files:** `README.md`, `docs/README_en.md`, `docs/troubleshooting.md`, `docs/cloakbrowser.md`, `docs/install.md`, `scripts/accept-search.py`, `scripts/record_release_acceptance.py`, `tests/test_release_policy.py`, `CLAUDE.md`, `CHANGELOG.md`, `docs/superpowers/specs/2026-12-18-serbian-localization-design.md`

The two README tables lose their V2EX and Bilibili rows. The troubleshooting page loses the Boss
paragraph and a sentence about a login option that no longer exists. `CLAUDE.md` gets the
"Upstream merges" section the spec asks for. The release scripts lose the removed channels and the
episode option that only Xiaoyuzhou used, and a re-recording carries a waiver over only for an
action this release still has; a test written first pins that. `CHANGELOG.md` gets one bullet per
language, and the spec records how the two phases were branched and what is left open.

- [ ] **Step 1: Add the test first**

<!-- append: tests/test_release_policy.py -->
```python


def test_rerecording_drops_waivers_of_actions_this_release_no_longer_has():
    from scripts.record_release_acceptance import carried_waivers

    gone = {"channel": "retired", "action": "search", "reason": "the channel was removed"}
    kept = {"channel": "reddit", "action": "read", "reason": "blocked on the test machine"}
    assert carried_waivers({"waived": [gone, kept]}, {("reddit", "read")}) == [kept]
    assert carried_waivers({}, set()) == []
```

- [ ] **Step 2: Run it to verify it fails**

Run: `.venv/bin/python -m pytest tests/test_release_policy.py -q -p no:cacheprovider`
Expected: 1 failure: `test_rerecording_drops_waivers_of_actions_this_release_no_longer_has` (`ImportError`: `carried_waivers` does not exist yet).

- [ ] **Step 3: Apply the rest of the task**

<!-- replace: README.md -->
```text
| v2ex | podrazumevano | vruće teme, nodovi, teme sa odgovorima, korisnici | ništa |
```
```text
```

<!-- replace: README.md -->
```text
| bilibili | podrazumevano | pretraga, metapodaci, trending, titlovi | titlovi traže prijavu (QR) |
```
```text
```

<!-- replace: docs/README_en.md -->
```text
| v2ex | default | hot topics, nodes, topics with replies, users | nothing |
```
```text
```

<!-- replace: docs/README_en.md -->
```text
| bilibili | default | search, video info, trending, subtitles | nothing; subtitles need a login (QR scan) |
```
```text
```

<!-- cut: docs/troubleshooting.md -->
```text
47-48	Boss requires an existing CDP BOSS page.	
```

<!-- replace: docs/troubleshooting.md -->
```text
LinkedIn/Bilibili preserve existing native sessions. `login CHANNEL --native` explicitly runs their own authentication if necessary. Saved state is not proof of authentication
```
```text
Saved state is not proof of authentication
```

<!-- replace: docs/cloakbrowser.md -->
```text
and OpenCLI/boss-agent-cli supply website extraction
```
```text
and OpenCLI supplies website extraction
```

<!-- replace: docs/cloakbrowser.md -->
```text
prepares/reopens the same profile. BOSS uses this browser's CDP endpoint. On Windows
```
```text
prepares/reopens the same profile. On Windows
```

<!-- replace: docs/cloakbrowser.md -->
```text
on Twitter, Xiaohongshu, Facebook and BOSS and, unlike 1.8.7,
```
```text
on Twitter, Xiaohongshu, Facebook and, unlike 1.8.7,
```

<!-- replace: docs/install.md -->
```text
e.g. "add Xiaohongshu" → `agent-reach add <channel>`; "remove V2EX" → `agent-reach remove <channel>`.
```
```text
e.g. "add reddit" → `agent-reach add <channel>`; "remove linkedin" → `agent-reach remove <channel>`.
```

<!-- replace: docs/install.md -->
```text
a Groq key for Xiaoyuzhou transcription
```
```text
a Groq key for YouTube transcription
```

<!-- replace: scripts/accept-search.py -->
```python
default=['github','twitter','youtube','bilibili','xiaohongshu','linkedin','boss','xueqiu','web']
```
```python
default=['github','twitter','youtube','linkedin','web']
```

<!-- replace: scripts/record_release_acceptance.py -->
```python
    python scripts/record_release_acceptance.py --episode <xiaoyuzhou episode URL>
```
```python
```

<!-- replace: scripts/record_release_acceptance.py -->
```python
    ("xiaohongshu", "read"): ("search", "target", None),
```
```python
```

<!-- replace: scripts/record_release_acceptance.py -->
```python
    ("xiaohongshu", "comments"): ("search", "target", None),
```
```python
```

<!-- replace: scripts/record_release_acceptance.py -->
```python
    ("boss", "read"): ("search", "target", None),
```
```python
```

<!-- replace: scripts/record_release_acceptance.py -->
```python
    parser.add_argument("--episode", default="", help="a public Xiaoyuzhou episode URL for transcribe")
```
```python
```

<!-- replace: scripts/record_release_acceptance.py -->
```python
                if (ch.name, action.name) == ("xiaoyuzhou", "transcribe"):
                    fixed = {"target": ns.episode} if ns.episode else None
```
```python
```

<!-- replace: scripts/record_release_acceptance.py -->
```python
reason = "needs --episode" if ch.name == "xiaoyuzhou" else f"no {source} result to read"
```
```python
reason = f"no {source} result to read"
```

<!-- replace: scripts/record_release_acceptance.py -->
```python
def main() -> int:
```
```python
def carried_waivers(old: dict, required: set) -> list:
    """Maintainer decisions survive re-recording, for actions this release still has."""
    return [w for w in old.get("waived") or [] if (w.get("channel"), w.get("action")) in required]


def main() -> int:
```

<!-- replace: scripts/record_release_acceptance.py -->
```python
    waived = old.get("waived") or []  # maintainer decisions survive re-recording
```
```python
    waived = carried_waivers(old, required)
```

<!-- replace: CLAUDE.md -->
```text
| `agent_reach/backends/` | Adapters for external tools (OpenCLI, CloakBrowser, Boss CLI). |
```
```text
| `agent_reach/backends/` | Adapters for external tools (OpenCLI, CloakBrowser). |
```

<!-- append: CLAUDE.md -->
```text

## Upstream merges

- A conflict in a file this fork deleted (douyin and the Chinese channels) is resolved by keeping
  the deletion.
- Upstream changes that only concern a removed channel are dropped: its module, its rows in
  `runtime/onboarding.py`, the skill references and the docs.
- Upstream changes to shared code are kept, and the three gates decide.
```

<!-- replace: CHANGELOG.md -->
```text
Srpski:

- Izveštaj posle instalacije,
```
```text
Srpski:

- Uklonjeni su kineski kanali (Bilibili, Boss Zhipin, V2EX, Xiaohongshu, Xiaoyuzhou i Xueqiu) zajedno sa svojim alatima; ažuriranje uklanja dodate kanale i alate koje ovo izdanje više nema.
- Izveštaj posle instalacije,
```

<!-- replace: CHANGELOG.md -->
```text
English:

- The installation report,
```
```text
English:

- The Chinese channels (Bilibili, Boss Zhipin, V2EX, Xiaohongshu, Xiaoyuzhou and Xueqiu) are removed together with their tools; an update drops added channels and tools this release no longer has.
- The installation report,
```

<!-- replace: docs/superpowers/specs/2026-12-18-serbian-localization-design.md -->
```text
**Status:** design approved in conversation; implementation not started
```
```text
**Status:** phase 1 and phase 2 implemented, on `feat/serbian-language-layer` and on `feat/remove-chinese-channels` stacked on it; neither is merged into `main`
```

<!-- replace: docs/superpowers/specs/2026-12-18-serbian-localization-design.md -->
```text
- One spec, two plans, two branches: `feat/serbian-language-layer` merges into `main`
  before `feat/remove-chinese-channels` starts.
```
```text
- One spec, two plans, two branches: `feat/remove-chinese-channels` starts from
  `feat/serbian-language-layer` and stays stacked on it. Each merges into `main`, phase 1
  first, and only on the user's word.
```

<!-- replace: docs/superpowers/specs/2026-12-18-serbian-localization-design.md -->
```text
lose their v2ex, bilibili, boss and bili-cli lines. `CHANGELOG.md` gets its two bullets.
```
```text
lose their v2ex, bilibili, boss and bili-cli lines. `CHANGELOG.md` gets its two bullets.
The wheel check in `.github/workflows/pytest.yml` asserted two of the deleted files and
`.github/release-acceptance.json` still listed their actions; both lose them, and
`record_release_acceptance.py` carries a waiver over only for an action this release has.
```

<!-- replace: docs/superpowers/specs/2026-12-18-serbian-localization-design.md -->
```text
- The login-wall and captcha regular expressions.
```
```text
- The login-wall and captcha regular expressions.
- The native-login layer: `runtime/sessions.py`, the `--sync` path of `login`, and the
  `session`, `login_argv`, `logout_keys` and `needs_key` attributes of `Channel`. After
  phase 2 no channel uses them; whether to delete the layer is a separate decision.
```

- [ ] **Step 4: Run the three gates**

```bash
.venv/bin/python -m pytest tests -q -p no:cacheprovider
.venv/bin/ruff check .
.venv/bin/mypy agent_reach
```
Expected: 789 passed (788 + 1 new test), `All checks passed!`, `Success: no issues found in 54 source files`.

- [ ] **Step 5: Commit**

```bash
git add -A README.md docs/README_en.md docs/troubleshooting.md docs/cloakbrowser.md docs/install.md scripts/accept-search.py scripts/record_release_acceptance.py tests/test_release_policy.py CLAUDE.md CHANGELOG.md docs/superpowers/specs/2026-12-18-serbian-localization-design.md
git commit -m "docs: drop the removed channels from README, docs and scripts"
```

---

## Final check

- [ ] **The three gates, once more on the finished branch**

```bash
.venv/bin/python -m pytest tests -q -p no:cacheprovider
.venv/bin/ruff check .
.venv/bin/mypy agent_reach
```
Expected: 789 passed, `All checks passed!`, `Success: no issues found in 54 source files`.

- [ ] **A look at the result, in a throwaway `HOME` so that nothing is written into the real `~/.agent-reach`**

Run: `HOME=$(mktemp -d) AGENT_REACH_NO_UPDATE_CHECK=1 .venv/bin/agent-reach channels | .venv/bin/python -c "import json,sys; d=json.load(sys.stdin); names=[c['name'] for c in d['channels']]; print(len(names), names)"`
Expected: `19 ['news', 'factcheck', 'infostud', 'startit', 'joberty', 'helloworld', 'startutfunds', 'nekretnine', 'kupujemprodajem', 'polovniautomobili', 'tiktokcharts', 'github', 'youtube', 'web', 'reddit', 'linkedin', 'twitter', 'facebook', 'instagram']`.

- [ ] **The suite is green under a Serbian locale too**

Run: `LC_ALL=sr_RS.UTF-8 LANG=sr_RS.UTF-8 .venv/bin/python -m pytest tests -q -p no:cacheprovider`
Expected: 789 passed, `All checks passed!`, `Success: no issues found in 54 source files`.
