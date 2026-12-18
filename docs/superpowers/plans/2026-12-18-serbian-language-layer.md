# Serbian language layer (phase 1) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Everything a user or an agent reads directly exists in Serbian (primary) and English, chosen from the locale, and Serbian channels come first in the registry.

**Architecture:** A new `agent_reach/runtime/i18n.py` resolves `ui_lang()` and holds the short UI strings outside the report. `onboarding.py` renders the installation report from tables that carry both editions of each string. The skill and its three reference documents become Serbian + English editions. Code-level messages become English. No channel behaviour and no JSON field changes.

**Tech Stack:** Python 3.10+, pytest, ruff, mypy. No new dependencies.

**Spec:** `docs/superpowers/specs/2026-12-18-serbian-localization-design.md`. Removing the Chinese channels is phase 2 and a separate plan: in this plan they stay registered and are described in both editions.

## Global Constraints

- Language rule: text shown to the user directly (installation report, skill, references) exists in Serbian (primary) and English. JSON output, exceptions and log lines are English. Code, identifiers and commit subjects are English.
- `ui_lang()` returns `"sr"` or `"en"` only: `AGENT_REACH_LANG` wins, then `LC_ALL`, `LC_MESSAGES`, `LANG` (first value that starts with a language code not followed by a letter); anything else is `"en"`.
- No channel behaviour changes. The only JSON text changes are Chinese strings becoming English.
- The regular expressions in `agent_reach/runtime/public_web.py` and `agent_reach/backends/opencli.py` are not touched.
- Names stay `agent-reach` (package, command, skill). No version bump, no release.
- Gates, green before every commit: `pytest tests -q` (780 passed at baseline), `ruff check .` (line length 100, rules E, F, I), `mypy agent_reach`.
- `tests/test_auth_guidance_policy.py` scans every `.md` under `README*.md`, `docs/` and `agent_reach/skill/`, including this plan. In documentation: never tell a reader to install the package by its PyPI name (install commands carry the GitHub URL), never put a value after `agent-reach configure <key>`, and never describe an automatic or scan-a-code login on a line that mentions Xiaohongshu.
- Commits follow Conventional Commits in English. Nothing is committed until the user has approved execution.
- Phase 1 leaves the tree consistent: every registered channel is described in both editions.

## Markers used in this plan

An executor reading the file sees HTML comments that carry no instructions for them:

- `<!-- file: path -->` before a block: the block is the complete new content of the file.
- `<!-- replace: path -->` before two blocks: replace the first block (it occurs exactly once) with the second.
- `<!-- replace-all: path -->` before two blocks: replace every occurrence.
- `<!-- replace-inline: path -->` before two blocks: replace the first block, which may be part
  of a line (it occurs exactly once), with the second; both blocks are used verbatim.
- `<!-- append: path -->` before a block: add the block at the end of the file.

---

### Task 1: Environment, baseline and the first commits

**Files:** none in the code; `.venv/` (gitignored) is created if missing.

- [ ] **Step 1: Create the virtualenv when it does not exist**

Run: `ls .venv/bin/python || python3 -m venv .venv && .venv/bin/python -m pip install -q -c constraints.txt -e ".[dev]"`
Expected: no output, exit code 0.

- [ ] **Step 2: Run the three gates and record the baseline**

Run:
```bash
.venv/bin/python -m pytest tests -q -p no:cacheprovider
.venv/bin/ruff check .
.venv/bin/mypy agent_reach
```
Expected: `780 passed`, `All checks passed!`, `Success: no issues found in 61 source files`.

- [ ] **Step 3: Commit the douyin removal on its own, on the user's word**

The working tree holds a finished, uncommitted removal of the douyin channel. Ask the user before running anything. If they agree:

```bash
git switch -c feat/serbian-language-layer
git add README.md agent_reach/channels/__init__.py agent_reach/channels/douyin.py \
  agent_reach/runtime/cli.py agent_reach/runtime/onboarding.py agent_reach/runtime/sessions.py \
  agent_reach/runtime/tools.py agent_reach/skill/SKILL.md agent_reach/skill/SKILL_en.md \
  agent_reach/skill/references/capabilities.md docs/README_en.md llms.txt tests/test_douyin_channel.py
git commit -m "feat: remove the douyin channel"
```

If they prefer it folded into the first task commit instead, skip this step and add the same paths in Task 2.

- [ ] **Step 4: Commit the spec and this plan, on the same word**

```bash
git add docs/superpowers
git commit -m "docs: add Serbian localization spec and phase 1 plan"
```

---

### Task 2: `runtime/i18n.py`: the language and the short UI strings

**Files:**
- Create: `agent_reach/runtime/i18n.py`
- Create: `tests/test_i18n.py`
- Modify: `tests/conftest.py` (append one fixture)
- Modify: `agent_reach/runtime/manage.py` (import, `render_skill`, remove `_skill_lang`)
- Modify: `agent_reach/runtime/cli.py` (import, two console lines)
- Modify: `tests/test_manage.py:585`, `:590`, `:640`

**Interfaces:**
- Consumes: nothing.
- Produces: `i18n.ui_lang() -> str` (`"sr"` or `"en"`); `i18n.MESSAGES: Dict[str, Dict[str, str]]`; `i18n.message(message_id: str, lang: Optional[str] = None) -> str` with ids `setup_incomplete`, `report_saved`, `report_write_error`, `login_browser_path`; `manage.render_skill(lang: Optional[str] = None) -> str` (signature unchanged).

- [ ] **Step 1: Write the failing tests**

<!-- file: tests/test_i18n.py -->
```python
# -*- coding: utf-8 -*-
"""User-facing text exists in Serbian and English, and never in Chinese."""

import re
from pathlib import Path

import pytest

from agent_reach.runtime import i18n

ROOT = Path(__file__).resolve().parents[1]
SKILL_DIR = ROOT / "agent_reach" / "skill"

#: Chinese characters, Japanese kana and Korean hangul: none belongs in this fork's text.
_CJK = re.compile(r"[\u3040-\u30ff\u3400-\u4dbf\u4e00-\u9fff\uac00-\ud7af]")


def has_cjk(text: str) -> bool:
    return _CJK.search(text) is not None


@pytest.fixture
def clean_language_env(monkeypatch):
    """No explicit language and no locale: ui_lang() sees only what a test sets."""
    for var in ("AGENT_REACH_LANG", "LC_ALL", "LC_MESSAGES", "LANG"):
        monkeypatch.delenv(var, raising=False)
    return monkeypatch


@pytest.mark.parametrize(
    ("variables", "expected"),
    [
        ({"AGENT_REACH_LANG": "sr"}, "sr"),
        ({"AGENT_REACH_LANG": "SR_RS.UTF-8"}, "sr"),
        ({"AGENT_REACH_LANG": "fr", "LANG": "sr_RS.UTF-8"}, "sr"),
        ({"AGENT_REACH_LANG": "en", "LC_ALL": "sr_RS.UTF-8"}, "en"),
        ({"LC_ALL": "sr_RS.UTF-8", "LANG": "en_US.UTF-8"}, "sr"),
        ({"LC_MESSAGES": "en_US.UTF-8", "LANG": "sr_RS.UTF-8"}, "en"),
        ({"LANG": "zh_CN.UTF-8"}, "en"),
        ({"LANG": "C"}, "en"),
        ({}, "en"),
    ],
)
def test_ui_lang_picks_the_first_variable_that_names_a_language(clean_language_env, variables, expected):
    for name, value in variables.items():
        clean_language_env.setenv(name, value)
    assert i18n.ui_lang() == expected


def test_ui_lang_needs_a_language_not_just_its_first_letters(clean_language_env):
    clean_language_env.setenv("LANG", "environment")
    assert i18n.ui_lang() == "en"


def test_every_message_exists_in_both_languages():
    for message_id, editions in i18n.MESSAGES.items():
        assert set(editions) == set(i18n.LANGS), message_id
        assert all(editions[lang].strip() for lang in i18n.LANGS), message_id


def test_message_follows_the_given_or_ui_language(monkeypatch):
    monkeypatch.setenv("AGENT_REACH_LANG", "sr")
    assert i18n.message("report_saved") == i18n.MESSAGES["report_saved"]["sr"]
    assert i18n.message("report_saved", "en") == i18n.MESSAGES["report_saved"]["en"]


def test_render_skill_defaults_to_the_ui_language(monkeypatch):
    from agent_reach.runtime import manage

    monkeypatch.setenv("AGENT_REACH_LANG", "sr")
    assert manage.render_skill() == manage.render_skill("sr")
    monkeypatch.setenv("AGENT_REACH_LANG", "en")
    assert manage.render_skill() == manage.render_skill("en")


def test_setup_text_console_lines_follow_the_ui_language(capsys, monkeypatch):
    from agent_reach.runtime import cli, manage
    from agent_reach.runtime.result import ReachError

    monkeypatch.setenv("AGENT_REACH_LANG", "sr")
    monkeypatch.setattr(manage, "setup", lambda: {
        "default_channels": [],
        "installation_report": {"markdown": "REPORT", "path": "/tmp/r.md", "write_error": "NOT SAVED"},
    })
    assert cli.main(["setup", "--text"]) == 0
    assert capsys.readouterr().out == "REPORT\nPuni izveštaj je sačuvan: /tmp/r.md\n\nNOT SAVED\n"

    def broken():
        raise ReachError("UPSTREAM_BROKEN", "install failed")

    monkeypatch.setattr(manage, "setup", broken)
    assert cli.main(["setup", "--text"]) == 1
    assert capsys.readouterr().out == "Instalacija nije završena: UPSTREAM_BROKEN install failed\n\n"
```

- [ ] **Step 2: Run them to verify they fail**

Run: `.venv/bin/python -m pytest tests/test_i18n.py -q`
Expected: collection error, `ImportError: cannot import name 'i18n' from 'agent_reach.runtime'` (the package exists, the module does not).

- [ ] **Step 3: Create `i18n.py`**

<!-- file: agent_reach/runtime/i18n.py -->
```python
"""Language of the text a user reads directly: the installation report and the skill.

Serbian is the primary edition and English the second. Everything inside the
JSON output stays English; this module only decides which edition to render.
"""

from __future__ import annotations

import os
import re
from typing import Dict, Optional

#: Supported editions, primary first.
LANGS = ("sr", "en")

#: The explicit override, then the locale variables in order of precedence.
_VARIABLES = ("AGENT_REACH_LANG", "LC_ALL", "LC_MESSAGES", "LANG")

#: A language code at the start of a locale value, not followed by another letter.
_LANGUAGE = re.compile(r"(sr|en)(?![a-z])")


def _named(value: Optional[str]) -> Optional[str]:
    """The supported language a locale value names, or None when it names none."""
    lowered = (value or "").strip().lower()
    match = _LANGUAGE.match(lowered)
    return match.group(1) if match else None


def ui_lang() -> str:
    """'sr' or 'en': AGENT_REACH_LANG wins, then the locale; anything else is English."""
    for name in _VARIABLES:
        lang = _named(os.environ.get(name))
        if lang:
            return lang
    return "en"


#: Short UI strings outside the installation report, by message id and edition.
MESSAGES: Dict[str, Dict[str, str]] = {
    "setup_incomplete": {
        "sr": "Instalacija nije završena",
        "en": "Setup did not complete",
    },
    "report_saved": {"sr": "Puni izveštaj je sačuvan", "en": "Full report saved"},
    "report_write_error": {
        "sr": "Izveštaj o instalaciji nije mogao da se sačuva; cela tabela je i dalje u "
              "installation_report.markdown.",
        "en": "The installation report could not be saved; the full table is still in "
              "installation_report.markdown.",
    },
    "login_browser_path": {
        "sr": "Samo preko pregledača, ako je potrebno",
        "en": "Browser path only, if required",
    },
}


def message(message_id: str, lang: Optional[str] = None) -> str:
    """One UI string in `lang` (default: the user's language)."""
    return MESSAGES[message_id][lang or ui_lang()]
```

- [ ] **Step 4: Pin the suite to English**

Tests assert English text whatever locale the machine runs; tests for Serbian set the variable themselves.

<!-- append: tests/conftest.py -->


```python


@pytest.fixture(autouse=True)
def english_ui(monkeypatch):
    """Tests assert English UI text whatever locale the machine runs; Serbian tests override."""
    monkeypatch.setenv("AGENT_REACH_LANG", "en")
```

- [ ] **Step 5: Wire `manage.py` and `cli.py` to it**

<!-- replace: agent_reach/runtime/manage.py -->
```python
from . import state, tools, update_notice
from .result import BAD_INPUT, NEED_SETUP, UPSTREAM_BROKEN, ReachError
```
```python
from . import state, tools, update_notice
from .i18n import message, ui_lang
from .result import BAD_INPUT, NEED_SETUP, UPSTREAM_BROKEN, ReachError
```

<!-- replace: agent_reach/runtime/manage.py -->
```python
def _skill_lang() -> str:
    for var in ("AGENT_REACH_LANG", "LC_ALL", "LC_MESSAGES", "LANG"):
        v = os.environ.get(var, "").strip().lower()
        if v.startswith("en"):
            return "en"
    return "zh"


def render_skill(lang: Optional[str] = None) -> str:
    from importlib.resources import files

    lang = lang or _skill_lang()
    template = files("agent_reach").joinpath("skill").joinpath("SKILL_en.md" if lang == "en" else "SKILL.md").read_text("utf-8")
    labels = {"default": "default", "optional": "optional", "experimental": "experimental"}
    rows = ["| channel | level | actions | login |", "|---|---|---|---|"]
    for ch in _channels():
        login = f"`agent-reach login {ch.name}`" if _has_login(ch) else "-"
        if ch.name == "reddit":
            login = "浏览器路径按需" if lang == "zh" else "Browser path only, if required"
```
```python
def render_skill(lang: Optional[str] = None) -> str:
    from importlib.resources import files

    lang = lang or ui_lang()
    template = files("agent_reach").joinpath("skill").joinpath("SKILL_en.md" if lang == "en" else "SKILL.md").read_text("utf-8")
    labels = {"default": "default", "optional": "optional", "experimental": "experimental"}
    rows = ["| channel | level | actions | login |", "|---|---|---|---|"]
    for ch in _channels():
        login = f"`agent-reach login {ch.name}`" if _has_login(ch) else "-"
        if ch.name == "reddit":
            login = message("login_browser_path", lang)
```

<!-- replace: agent_reach/runtime/cli.py -->
```python
from .dispatch import DEFAULT_TIMEOUT, find_action, run_action
from .result import (
```
```python
from .dispatch import DEFAULT_TIMEOUT, find_action, run_action
from .i18n import message
from .result import (
```

<!-- replace: agent_reach/runtime/cli.py -->
```python
                sys.stdout.write(f"安装未完成：{err.code} {err.message}\n{err.hint or ''}\n")
```
```python
                sys.stdout.write(f"{message('setup_incomplete')}: {err.code} {err.message}\n{err.hint or ''}\n")
```

<!-- replace: agent_reach/runtime/cli.py -->
```python
                sys.stdout.write(f"\n完整报告已保存：{report['path']}\n")
```
```python
                sys.stdout.write(f"\n{message('report_saved')}: {report['path']}\n")
```

- [ ] **Step 6: Update the three assertions in `test_manage.py` that name the old text**

<!-- replace: tests/test_manage.py -->
```python
    assert '完整报告已保存：' in text
```
```python
    assert '\nFull report saved: ' in text
```

<!-- replace: tests/test_manage.py -->
```python
    assert payload['result']['installation_report']['markdown'] == text.split('\n完整报告已保存：')[0]
```
```python
    assert payload['result']['installation_report']['markdown'] == text.split('\nFull report saved: ')[0]
```

<!-- replace: tests/test_manage.py -->
```python
    for lang in ("zh", "en"):
        text = manage.render_skill(lang)
```
```python
    for lang in ("sr", "en"):
        text = manage.render_skill(lang)
```

- [ ] **Step 7: Run the tests**

Run: `.venv/bin/python -m pytest tests/test_i18n.py tests/test_manage.py -q`
Expected: all pass.

- [ ] **Step 8: Run the gates**

Run the three gate commands from Global Constraints. Expected: 794 passed (780 + 14 new), ruff and mypy clean.

- [ ] **Step 9: Commit**

```bash
git add agent_reach/runtime/i18n.py agent_reach/runtime/manage.py agent_reach/runtime/cli.py tests/test_i18n.py tests/conftest.py tests/test_manage.py
git commit -m "feat: choose the UI language, Serbian or English, in one place"
```

---

### Task 3: Serbian channels first in the registry

**Files:**
- Modify: `agent_reach/channels/__init__.py` (the `ALL_CHANNELS` list only)
- Test: `tests/test_registry_order.py`

**Interfaces:**
- Consumes: nothing.
- Produces: `ALL_CHANNELS` order used by `agent-reach channels`, the skill table, `doctor` and the installation report.

- [ ] **Step 1: Write the failing test**

<!-- file: tests/test_registry_order.py -->
```python
"""Serbian channels come first in every list built from the registry."""

from agent_reach.channels import ALL_CHANNELS

SERBIAN_DEFAULT = ["news", "factcheck", "infostud", "startit", "joberty", "helloworld",
                   "startutfunds", "nekretnine"]
SERBIAN_EXPERIMENTAL = ["kupujemprodajem", "polovniautomobili", "tiktokcharts"]
GLOBAL = ["github", "youtube", "web", "reddit", "linkedin", "twitter", "facebook", "instagram"]


def test_serbian_channels_come_first_then_the_global_ones():
    names = [channel.name for channel in ALL_CHANNELS]
    assert names[:11] == SERBIAN_DEFAULT + SERBIAN_EXPERIMENTAL
    assert names[11:19] == GLOBAL
```

- [ ] **Step 2: Run it to verify it fails**

Run: `.venv/bin/python -m pytest tests/test_registry_order.py -q`
Expected: FAIL, `assert ['github', 'twitter', ...][:11] == ['news', 'factcheck', ...]`.

- [ ] **Step 3: Reorder the registry**

Only the `ALL_CHANNELS` list changes; imports stay as they are.

<!-- replace: agent_reach/channels/__init__.py -->
```python
ALL_CHANNELS: List[Channel] = [
    GitHubChannel(),
    TwitterChannel(),
    YouTubeChannel(),
    RedditChannel(),
    FacebookChannel(),
    InstagramChannel(),
    BilibiliChannel(),
    XiaoHongShuChannel(),
    LinkedInChannel(),
    BossChannel(),
    V2EXChannel(),
    XueqiuChannel(),
    XiaoyuzhouChannel(),
    NewsChannel(),
    FactcheckChannel(),
    PolovniAutomobiliChannel(),
    KupujemProdajemChannel(),
    InfostudChannel(),
    StartitChannel(),
    JobertyChannel(),
    HelloWorldChannel(),
    StartutfundsChannel(),
    NekretnineChannel(),
    TikTokChartsChannel(),
    WebChannel(),
]
```
```python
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
    BilibiliChannel(),
    XiaoHongShuChannel(),
    BossChannel(),
    V2EXChannel(),
    XueqiuChannel(),
    XiaoyuzhouChannel(),
]
```

- [ ] **Step 4: Run the tests and the gates**

Run: `.venv/bin/python -m pytest tests -q -p no:cacheprovider`, then ruff and mypy.
Expected: 795 passed, ruff and mypy clean.

- [ ] **Step 5: Commit**

```bash
git add agent_reach/channels/__init__.py tests/test_registry_order.py
git commit -m "refactor: list Serbian channels first in the registry"
```

---

### Task 4: The skill in Serbian and English

**Files:**
- Modify (whole file): `agent_reach/skill/SKILL.md`
- Modify (whole file): `agent_reach/skill/SKILL_en.md`
- Modify: `tests/test_i18n.py` (append)
- Modify: `tests/test_manage.py:645-646`

**Interfaces:**
- Consumes: `manage.render_skill(lang)` (Task 2); the registry order (Task 3).
- Produces: `SKILL.md` = Serbian edition, `SKILL_en.md` = English edition, both with `{{CHANNEL_TABLE}}` and `{{VERSION}}` placeholders. Links go to `references/<name>.md` from Serbian and `references/<name>_en.md` from English; those files are created in Task 5.

- [ ] **Step 1: Write the failing tests**

<!-- append: tests/test_i18n.py -->
```python


def _description(edition: str) -> str:
    """The folded `description` field of one skill edition's frontmatter."""
    import yaml

    text = (SKILL_DIR / edition).read_text(encoding="utf-8")
    return yaml.safe_load(text.split("---\n", 2)[1])["description"]


SERBIAN_TRIGGERS = ("N1", "RTS", "Danas", "Infostud", "Startit", "Joberty", "HelloWorld.rs",
                    "Raskrikavanje", "Istinomer", "4zida", "CityExpert", "KupujemProdajem",
                    "PolovniAutomobili", "TikTok")


@pytest.mark.parametrize("edition", ["SKILL.md", "SKILL_en.md"])
def test_skill_description_names_the_serbian_sources_and_stays_under_the_limit(edition):
    description = _description(edition)
    for name in SERBIAN_TRIGGERS:
        assert name in description, f"{edition}: {name}"
    assert len(description) <= 1024, edition  # the Agent Skills frontmatter limit


@pytest.mark.parametrize("edition", ["SKILL.md", "SKILL_en.md"])
def test_skill_routes_locally_and_names_its_own_fork(edition):
    text = (SKILL_DIR / edition).read_text(encoding="utf-8")
    assert "MCP" not in text
    assert "Panniantong" not in text


@pytest.mark.parametrize("lang", ["sr", "en"])
def test_rendered_skill_has_no_chinese_and_starts_with_the_serbian_channels(lang):
    from agent_reach.channels import ALL_CHANNELS
    from agent_reach.runtime import manage

    text = manage.render_skill(lang)
    assert not has_cjk(text)
    # The channel table is the one with this header; the error-code table comes earlier.
    lines = text.splitlines()
    names = []
    for line in lines[lines.index("| channel | level | actions | login |") + 2:]:
        if not line.startswith("| "):
            break
        names.append(line.split("|")[1].strip())
    serbian = [channel.name for channel in ALL_CHANNELS[:11]]
    assert names[:11] == serbian
```

- [ ] **Step 2: Run them to verify they fail**

Run: `.venv/bin/python -m pytest tests/test_i18n.py -q`
Expected: 4 failures: both editions fail both tests. Neither description names the Serbian sources, and both texts still contain "MCP" and "Panniantong".

- [ ] **Step 3: Write the Serbian edition**

<!-- file: agent_reach/skill/SKILL.md -->
````markdown
---
name: agent-reach
description: >
  Samo-čitanje sa platformi: pretraga, čitanje, komentari, titlovi, poslovi i plate. Koristi
  kad korisnik pomene ili nalepi link sa srpskih izvora: N1, RTS, Danas, Nova, Vreme, RSE, BIRN
  (vesti); Raskrikavanje, Istinomer (provera činjenica); Infostud, Startit, Joberty,
  HelloWorld.rs (poslovi, plate); Fond za inovacionu delatnost (startapi); 4zida, CityExpert,
  nekretnine.rs (nekretnine); KupujemProdajem, PolovniAutomobili (oglasnici); TikTok trend
  pesme; ili sa X/Twitter, Reddit, YouTube (titlovi, transkripcija), GitHub, LinkedIn,
  Instagram, Facebook; ili kaže „nađi, pretraži, pogledaj, pročitaj“, a sopstvena pretraga ili
  čitanje nije dostupno, ne uspeva ili ne daje ceo tekst; ili želi da instalira, doda ili ukloni
  platformu, da se prijavi ili odjavi, da vidi status, da nadogradi ili ukloni Agent Reach.
  Nikad ne objavljuje, ne komentariše, ne lajkuje, ne šalje poruke; ne prijavljuje se umesto
  korisnika i ne traži lozinke. Javni sadržaj: prvo sopstveni alati; Reach popunjava rupice.
metadata:
  homepage: https://github.com/acailic/agent-domet
  version: "{{VERSION}}"
---

# Agent Reach

Jedna komanda za sve platforme: `agent-reach`. Samo čitanje; podrazumevano ispisuje jedan JSON objekat.

## Izbor puta

Koristi ovaj lokalni skill: prvo reci „koristim agent-reach skill (kanal X)“ (kad se jednom pozove, ova pravila važe do kraja sesije), pa postupaj ovako:

- Za javni sadržaj prvo koristi sopstvenu pretragu i čitanje (po potrebi sa `site:domen`). Odvojeno proveri tekst, komentare i titlove; kad su dovoljni, odgovori direktno, bez dodavanja kanala i bez prijave.
- Reach koristi kad tvoji alati nisu dostupni, rezultat nema ono što korisniku treba, ili korisnik traži akciju na sajtu koju kanal objavljuje. Nisi siguran koje akcije i parametri postoje? Pokreni `agent-reach channels`.
- Dodat kanal (podrazumevan ili dodat sa `add`) šalje pretragu i čitanje direktno svom alatu. Za kanale koji još nisu dodati, pretraga i čitanje prvo probaju anonimni javni pristup; rezultati to označavaju sa `backend: public-web`. `--backend public-web` ograničava na javni web; `--backend <backend>` bira alat sajta.
- Ime platforme ili link samo identifikuju izvor; nikad sami ne pokreću instalaciju ili prijavu.
- Izvodi, ljuske stranica, brojevi komentara i liste titlova nisu tekst, komentari ni titlovi; reci šta imaš. Ako korisnik preskoči prijavu, ipak isporuči javne rezultate koje već imaš.

```bash
agent-reach channels                      # akcije i parametri po kanalu
agent-reach <kanal> <akcija> [argumenti]   # npr. agent-reach news search "inflacija" --limit 5
agent-reach read <url>                    # bira kanal po linku
```

## Rezultati i greške

- `ok: true` → sadržaj je u `items`; svaka stavka ima `title / url / author / published_at / text`, a sirovi podaci u `raw`.
- `ok: false` → grani se po `error.code` i prati `error.hint`:

| error.code | Šta da uradiš |
|---|---|
| `NEED_SETUP` | Nedostaje zavisnost ili ključ. Pokreni `agent-reach add <kanal>` kako hint kaže; ključ unosi korisnik, zatim `agent-reach configure <ključ>` |
| `NEED_LOGIN` | Zadrži postojeće rezultate i reci korisniku da je potrebna prijava; `agent-reach login <kanal>` otvara pregledač i korisnik se sam prijavljuje. Nikad se ne prijavljuj umesto korisnika i ne traži lozinku |
| `UPSTREAM_BROKEN` | Platforma trenutno ne radi; `message` sadrži ono što je prijavljeno. Reci korisniku koja platforma nije dostupna i otprilike zašto, imenom platforme, bez imena alata; `agent-reach update` pokreni jednom, tek kad korisnik pristane, i samo ako poruka ukazuje na zastareo alat; nikad ne ponavljaj u petlji |
| `TIMEOUT` | Proveri u kom stadijumu je pao poziv i status kanala (`agent-reach doctor --text`); ne ponavljaj i ne otvaraj prozore u petlji |
| `RATE_LIMITED` | Platforma je ograničila broj zahteva; Reach je pauzirao kanal. Čekaj `retry_after_seconds`; ne menjaj backend |
| `PLATFORM_BLOCKED` | Platforma traži verifikaciju (captcha ili provera rizika). Stani; korisnik to rešava na zvaničnoj stranici. Ne menjaj nalog ni backend |
| `BUSY` | Pregledač je ostao popunjen i tokom 2 minuta čekanja u redu, ili korisnik ima otvoren prozor za prijavu. Pokušaj kasnije, ili kad korisnik kaže da se prijavio; ne zatvaraj prozor i ne menjaj profil |
| `NOT_FOUND` | Sadržaj ne postoji; proveri link ili ID |
| `BAD_INPUT` | Pogrešni argumenti; pokreni `agent-reach channels` za upotrebu |

Kad dobiješ `PLATFORM_BLOCKED`, `RATE_LIMITED`, `NEED_LOGIN` ili `BUSY`, zaustavi ovaj pokušaj; ne ponavljaj sa drugim nalogom, backendom ni pregledačem. Greška na mreži ili na jednom računaru ne znači da „platforma zahteva prijavu“.

## Prijava i namenski pregledač

Svi kanali koji koriste pregledač dele jedan namenski pregledač (po mogućnosti CloakBrowser, inače instalirani Chrome). Podrazumevano radi bez prozora, zatvara se posle 10 minuta neaktivnosti i ponovo se otvara pri sledećem pozivu. Pozivi mogu da teku paralelno, i iz podagenata: najviše 2 po platformi i 4 ukupno odjednom, ostali čekaju u redu, a dve pretrage na istoj platformi počinju najmanje 10 sekundi jedna posle druge.

Prvi put kad se neki sajt koristi, ako je korisnikov Chrome povezan sa OpenCLI ekstenzijom, prijava za taj sajt se jednom kopira u namenski pregledač i posle se koristi ta kopija; kopira se samo taj sajt, a izvorni pregledač se ne dira. Tek kad je prijava istekla ili nema odakle da se kopira, korisnik pokreće `agent-reach login <kanal>` i prijavljuje se sam. Osvežavanje, izbor izvora i odjava su u [Sesije](references/sessions.md): čitaj to kad korisnik želi da se prijavi, odjavi ili promeni nalog, ili kad dobiješ `NEED_LOGIN`.

## Napomene o platformama

- Startit ima malo remote oglasa: kad ih nema, `latest --rad remote` vraća `NOT_FOUND`; za remote poslove koristi `joberty --location "Remote (Serbia)"`.
- `factcheck`: članci sa `istinomer.rs` idu preko web rute jer je domen iza Cloudflare-a; `istinomer.org` daje HTML direktno.
- `helloworld wage` vraća statistiku jedne pozicije u EUR, onako kako je sajt objavljuje; slug pošalji kao na sajtu (`senior-backend-developer`).
- `nekretnine`: `latest` i `watch` pokrivaju samo 4zida; CityExpert i nekretnine.rs pokrivaju `search` i `read`.
- `kupujemprodajem` i `polovniautomobili` su eksperimentalni: sajtovi su iza Cloudflare-a, pa su `UPSTREAM_BROKEN` i `PLATFORM_BLOCKED` mogući.
- Xiaohongshu `read` vraća samo tekstualni opis; nikad ne tvrdi da razumeš slike ni video.
- Kad rezultat pretrage na Boss Zhipinu ima `salary_encoded=true`, nikad ne pogodaj cifre plate; čitaj link oglasa za čitljivu platu u detaljima.
- Šta svaka platforma nudi javno, a šta Reach dodaje, je u [Obim mogućnosti](references/capabilities.md): čitaj kad korisnik pita „šta može da dobije“ ili „da li je kompletno“, ili kad treba da proceniš potpunost.

## Kanali

{{CHANNEL_TABLE}}

Kanali nivoa `default` se instaliraju podrazumevano i mogu da se uklone; ažuriranje nikad ne vraća uklonjeni. Kolona `login` je ulazna tačka za prijavu, ne uslov za javni sadržaj.

## Posle instalacije

Posle `agent-reach setup`, prikaži korisniku `result.installation_report.markdown` onakav kakav je: bez dodavanja, izbacivanja, promene redosleda, dodatnog pozdrava ili tabela. Program ga generiše.

## Kad korisnik želi da upravlja Agent Reach-om

| Korisnik kaže | Ti pokrećeš |
|---|---|
| Dodaj platformu | `agent-reach add <kanal>`; zavisnosti se instaliraju same. Reci korisniku samo šta mora da uradi (da se prijavi ili da unese ključ) |
| Ukloni platformu | `agent-reach remove <kanal>` |
| Prijava / prijava je istekla | `agent-reach login <kanal>`; korisnik se sam prijavljuje u prozoru koji se otvori |
| Odjava | `agent-reach logout <kanal>` |
| Status / šta radi | `agent-reach doctor --text`; za probu uživo `agent-reach check <kanal> --text` |
| Nadogradnja | `agent-reach update` |
| Uklanjanje | prvo prikaži `agent-reach uninstall --dry-run`, pa tek posle potvrde `agent-reach uninstall` |
| Da i drugi AI koristi Agent Reach | `agent-reach skill link <folder veština tog AI-ja>`; `agent-reach skill` pokazuje gde je sada |
| Da jedan AI ne dobija skill na nivou korisnika (npr. registrovan po projektu) | `agent-reach skill unlink <folder veština tog AI-ja>`; setup i update ga više ne vraćaju |

Rešavanje problema, održavanje pregledača i detalji uklanjanja su u [Održavanje](references/maintenance.md): čitaj kad ažuriranje ne uspe, kad se pregledač ne pokreće ili kad korisnik želi da ukloni Agent Reach.

## Kad postoji nova verzija

Svaki rezultat sa `meta.update` znači da postoji novija verzija. Pomeni je jednom po razgovoru, jezikom korisnika, običnim rečima:

1. Agent Reach ima novu verziju (`meta.update.latest`).
2. Šta se promenilo: 1 do 3 kratke tačke iz `meta.update.notes`.
3. Pitaj da li da se ažurira; `agent-reach update` pokreni tek posle saglasnosti.

## Crvene linije

- Samo čitanje. Nikad ne objavljuj, komentariši, lajkuj niti šalji poruke.
- Nikad se ne prijavljuj umesto korisnika; nikad ne traži ni ispisuj lozinke, kolačiće ni druge podatke za prijavu.
- Obični upiti ne menjaju zavisnosti i ne ažuriraju sami.
````

- [ ] **Step 4: Update the English edition**

<!-- file: agent_reach/skill/SKILL_en.md -->
````markdown
---
name: agent-reach
description: >
  Read-only access to platform content: search, read, comments, subtitles, jobs and salaries.
  Use when the user mentions or pastes a link from Serbian sources: N1, RTS, Danas, Nova, Vreme,
  RSE, BIRN (news); Raskrikavanje, Istinomer (fact-checks); Infostud, Startit, Joberty,
  HelloWorld.rs (jobs, salaries); Innovation Fund (startup funding); 4zida, CityExpert,
  nekretnine.rs (real estate); KupujemProdajem, PolovniAutomobili (classifieds); TikTok trending
  songs; or from X/Twitter, Reddit, YouTube (subtitles, transcripts), GitHub, LinkedIn, Instagram,
  Facebook; or says "search, look up, read this" while your own web search or fetch is unavailable,
  fails or misses the body; or wants to install, add or remove a platform, log in or out, check
  status, update or uninstall Agent Reach. Never posts, comments, likes or messages; never logs in
  for the user or asks for passwords. Public content: prefer your own tools; Reach fills the gaps.
metadata:
  homepage: https://github.com/acailic/agent-domet
  version: "{{VERSION}}"
---

# Agent Reach

One command for every platform: `agent-reach`. Read-only; prints one JSON object by default.

## Choosing a route

Use this local skill: say "using the agent-reach skill (channel X)" first (once invoked, these rules apply for the whole session), then route as follows:

- For public content, use your own search/read tools first (optionally `site:domain`). Check body text, comments and subtitles separately; when they are enough, answer directly without adding channels or logging in.
- Use Reach when your tools are unavailable, the result lacks what the user needs, or the user wants a site action a channel declares. Unsure of actions and params? Run `agent-reach channels`.
- An added channel (a default one, or one added with `add`) sends search/read straight to its site tool. For channels not added yet, search/read first try anonymous public web access; results mark it with `backend: public-web`. `--backend public-web` limits to public web; `--backend <backend>` picks a site tool.
- A platform name or link only identifies the source; it never triggers install or login by itself.
- Snippets, page shells, comment counts and subtitle track lists are not body text, comments or subtitles; say which you have. If the user skips login, still deliver the public results already gathered.

```bash
agent-reach channels                      # actions and params per channel
agent-reach <channel> <action> [args]     # e.g. agent-reach news search "inflacija" --limit 5
agent-reach read <url>                    # picks the channel from the URL
```

## Results and errors

- `ok: true` → content in `items`; each has `title / url / author / published_at / text`, upstream data in `raw`.
- `ok: false` → branch on `error.code` and follow `error.hint`:

| error.code | What to do |
|---|---|
| `NEED_SETUP` | Missing dependency or key. Run `agent-reach add <channel>` as hinted; for a key, the user provides it, then `agent-reach configure <key>` |
| `NEED_LOGIN` | Keep existing results and tell the user login is needed; `agent-reach login <channel>` opens the browser and the user logs in themselves. Never log in for the user or ask for a password |
| `UPSTREAM_BROKEN` | This platform is temporarily not working; `message` is what was reported. Tell the user which platform is unavailable and roughly why, by platform name, without naming tools; run `agent-reach update` once, after the user agrees, only if the message points to an outdated tool; never retry in a loop |
| `TIMEOUT` | Check the failed stage and channel status (`agent-reach doctor --text`); do not retry or reopen windows in a loop |
| `RATE_LIMITED` | The platform rate-limited; Reach paused the channel. Wait `retry_after_seconds`; do not switch backends |
| `PLATFORM_BLOCKED` | The platform wants verification (captcha/risk check). Stop; the user resolves it on the official page. Do not switch accounts or backends |
| `BUSY` | The browser stayed full for the 2-minute wait in line, or the user has a login window open. Retry later, or after the user says they are logged in; do not close the window or switch profiles |
| `NOT_FOUND` | Content does not exist; check the link or ID |
| `BAD_INPUT` | Wrong arguments; run `agent-reach channels` for usage |

On `PLATFORM_BLOCKED`, `RATE_LIMITED`, `NEED_LOGIN` or `BUSY`, stop this attempt; do not retry with other accounts, backends or browsers. A network failure or a failure on one machine does not mean "the platform requires login".

## Login and the dedicated browser

All browser channels share one dedicated browser (CloakBrowser preferred, falling back to installed Chrome). It runs headless by default, closes after 10 idle minutes and reopens on the next call. Calls may run in parallel, including from subagents: up to 2 per platform and 4 in total run at once, the rest wait in line, and two searches on the same platform start at least 10 seconds apart.

The first time a site is used, if the user's Chrome is connected to the OpenCLI extension, that site's login is copied once into the dedicated browser and reused afterwards; only that site is copied and the source browser is untouched. Only when the login has expired or there is no source to copy from does the user run `agent-reach login <channel>` and log in themselves. Refreshing, choosing a source and logging out are in [Sessions](references/sessions_en.md): read it when the user wants to log in, log out or switch accounts, or on `NEED_LOGIN`.

## Platform notes

- Startit has few remote listings: when there are none, `latest --rad remote` returns `NOT_FOUND`; for remote jobs use `joberty --location "Remote (Serbia)"`.
- `factcheck`: articles on `istinomer.rs` go through the web route because the domain sits behind Cloudflare; `istinomer.org` serves HTML directly.
- `helloworld wage` returns the statistics of one role in EUR, as the site publishes them; send the slug as on the site (`senior-backend-developer`).
- `nekretnine`: `latest` and `watch` cover 4zida only; CityExpert and nekretnine.rs are covered by `search` and `read`.
- `kupujemprodajem` and `polovniautomobili` are experimental: the sites sit behind Cloudflare, so `UPSTREAM_BROKEN` and `PLATFORM_BLOCKED` are possible.
- Xiaohongshu read returns text descriptions only; never claim to understand the images or video.
- When a Boss Zhipin search result has `salary_encoded=true`, never guess the salary digits; read the job link for the readable salary in the detail.
- What each platform offers publicly and what Reach adds is in [Capability scope](references/capabilities_en.md): read it when the user asks "what can it get / is it complete" or you need to judge completeness.

## Channels

{{CHANNEL_TABLE}}

`default` channels are installed by default and can be removed; updates never add a removed one back. The `login` column is the authentication entry point, not a prerequisite for public content.

## After installation

After `agent-reach setup`, show `result.installation_report.markdown` to the user as is: no additions, removals, reordering, extra greeting or tables. The program generates it.

## When the user wants to manage Agent Reach

| User says | You run |
|---|---|
| Add a platform | `agent-reach add <channel>`; dependencies install automatically. Tell the user only what they must do (log in or provide a key) |
| Remove a platform | `agent-reach remove <channel>` |
| Log in / login expired | `agent-reach login <channel>`; the user logs in themselves in the window that opens |
| Log out | `agent-reach logout <channel>` |
| Status / what works | `agent-reach doctor --text`; for a live test `agent-reach check <channel> --text` |
| Upgrade / update | `agent-reach update` |
| Uninstall | show `agent-reach uninstall --dry-run` first, then `agent-reach uninstall` once they confirm |
| Another AI should use it | `agent-reach skill link <that AI's skills folder>`; `agent-reach skill` shows where it is placed now |
| An AI should not get it user-wide (e.g. registered per project) | `agent-reach skill unlink <that AI's skills folder>`; setup and update no longer put it back |

Troubleshooting, browser maintenance and uninstall details are in [Maintenance](references/maintenance_en.md): read it when an update fails, the browser will not start, or the user wants to uninstall.

## When there is a new version

Any result with `meta.update` means a newer version exists. Mention it once per conversation, in the user's language and plain words:

1. Agent Reach has a new version (`meta.update.latest`).
2. What changed: 1 to 3 short points from `meta.update.notes`.
3. Ask whether to update; run `agent-reach update` only after the user agrees.

## Red lines

- Read only. Never post, comment, like or message.
- Never log in for the user; never ask for or print passwords, cookies or other credentials.
- Ordinary queries never change dependencies or update automatically.
````

- [ ] **Step 5: Replace the two MCP assertions in `test_manage.py`**

<!-- replace: tests/test_manage.py -->
```python
        assert "Agent Reach MCP" in text
        assert "references/*.md" in text
```
```python
        assert "MCP" not in text
        assert "references/" in text
```

- [ ] **Step 6: Run the tests**

Run: `.venv/bin/python -m pytest tests/test_i18n.py tests/test_manage.py -q`
Expected: all pass, including the description length test. The links to the `_en` reference files are checked in Task 5, which creates those files, so this commit is green.

- [ ] **Step 7: Commit**

```bash
git add agent_reach/skill/SKILL.md agent_reach/skill/SKILL_en.md tests/test_i18n.py tests/test_manage.py
git commit -m "feat: Serbian skill edition with Serbian triggers; drop MCP-first routing"
```

---

### Task 5: Reference documents in both editions

**Files:**
- Modify (whole file): `agent_reach/skill/references/capabilities.md`
- Create: `agent_reach/skill/references/capabilities_en.md`
- Modify (whole file): `agent_reach/skill/references/sessions.md`
- Create: `agent_reach/skill/references/sessions_en.md`
- Modify (whole file): `agent_reach/skill/references/maintenance.md`
- Create: `agent_reach/skill/references/maintenance_en.md`
- Modify: `tests/test_i18n.py` (append)

**Interfaces:**
- Consumes: the registry order (Task 3); the links written in Task 4.
- Produces: six flat files under `references/` (the installer copies that directory file by file).

- [ ] **Step 1: Write the failing tests**

<!-- append: tests/test_i18n.py -->
```python


def test_skill_files_contain_no_chinese():
    for path in sorted(SKILL_DIR.rglob("*.md")):
        assert not has_cjk(path.read_text(encoding="utf-8")), path


@pytest.mark.parametrize("edition", ["capabilities.md", "capabilities_en.md"])
def test_capabilities_cover_every_registered_channel_in_registry_order(edition):
    from agent_reach.channels import ALL_CHANNELS

    text = (SKILL_DIR / "references" / edition).read_text(encoding="utf-8")
    rows = [line for line in text.splitlines() if line.startswith("| ")]
    assert [row.split("|")[1].strip() for row in rows[1:]] == [ch.name for ch in ALL_CHANNELS]


@pytest.mark.parametrize("edition", ["SKILL.md", "SKILL_en.md"])
def test_skill_editions_link_only_existing_references(edition):
    text = (SKILL_DIR / edition).read_text(encoding="utf-8")
    for target in re.findall(r"\]\((references/[^)]+)\)", text):
        assert (SKILL_DIR / target).is_file(), target
```

- [ ] **Step 2: Run them to verify they fail**

Run: `.venv/bin/python -m pytest tests/test_i18n.py -q`
Expected: FAIL: the three Chinese reference files contain CJK; `capabilities_en.md` is missing; `SKILL_en.md` links to `references/*_en.md`, which do not exist yet.

- [ ] **Step 3: Write `capabilities.md` (Serbian)**

Rows follow the registry order: the registry name in the first column.

<!-- file: agent_reach/skill/references/capabilities.md -->
```markdown
# Obim mogućnosti

Čitaj ovo kad korisnik pita „šta može da se dobije“ ili „da li je rezultat kompletan“, ili kad treba proceniti potpunost rezultata. Tabela su objavljene mogućnosti, a ne garancija da je svaki put, nalog i sadržaj pročitan.

## Tri nivoa

- **Javna putanja koju agent može da proba**: agentov sopstveni alat za web, nativni alat ili javni interfejs možda već pokriva zadatak; ne traži instalaciju pregledača ni prijavu. Odgovori prema dokazu koji je stvarno dobijen.
- **Šta Reach dodaje**: akcije koje tekuće izdanje objavljuje, vidite `agent-reach channels`. Kad je potrebno podešavanje, prvo se koristi sesija sačuvana u namenskom pregledaču; korisnik se sam prijavljuje tek kad izabrani put stvarno traži prijavu.
- **Provereno na ovom računaru**: samo akcije koje su nedavno uspele na lokalnoj probi; instalacija, sačuvana sesija i dostupnost mreže nisu isto što i uspeh akcije.

## Kanali u ovom izdanju

| Kanal | Javna putanja koju agent može da proba | Šta Reach dodaje i gde je granica |
|---|---|---|
| news | RSS feedovi i stranice članaka su javni | `latest`/`search`/`read`; `search` je preko Exa-a ograničen na navedene domene, pa nije pretraga svih srpskih medija |
| factcheck | RSS feedovi Raskrikavanja i Istinomera su javni | `latest`/`search`/`read`; članci sa `istinomer.rs` idu preko web rute |
| infostud | Stranice oglasa su javan HTML | `search`/`read`: naslov, firma, lokacija, plata u RSD, rok |
| startit | Stranice oglasa su javan HTML | `latest`/`search`/`read`; remote oglasi su retki, bez njih `NOT_FOUND` |
| joberty | Javni JSON API na `backend.joberty.com` | `search`/`latest`/`read`, sa filterima lokacije, oblasti, senioriteta i starosti oglasa |
| helloworld | Stranice oglasa i plata su javne | `search`/`latest`/`read`/`wage`; `wage` daje statistiku jedne pozicije u EUR |
| startutfunds | Stranice programa Fonda za inovacionu delatnost su javne | `programs`/`search`/`read`; privatni VC fondovi nemaju javnu bazu |
| nekretnine | Sitemap najnovijih oglasa na 4zidi je javan | `search`/`latest`/`read`/`watch`; `latest` i `watch` pokrivaju samo 4zida |
| kupujemprodajem | Stranice pretrage sadrže javan SSR JSON | `search`/`read`; eksperimentalno: Cloudflare i robots.txt koji ograničava AI crawlere |
| polovniautomobili | Stranice oglasa su javne | `search`/`read`; eksperimentalno: stranice idu preko Jina Reader-a zbog Cloudflare-a |
| tiktokcharts | Besplatna svetska top 10 lista na Tokchartu je javna | `top`: samo pesme, svetski top 10, dnevno |
| github | Javni repozitorijumi, README, issue-i i PR-ovi | pretraga repozitorijuma, čitanje repozitorijuma, issue-a i PR-ova sa vraćenim komentarima; privatna prava se procenjuju posebno |
| youtube | Pretraga, naslov, opis; nativni alat možda može da dobije deo komentara i tekst titlova | `search`/`read`/`subtitle`/`transcribe`; nema jedinstvene akcije `comments`; lista numera nije tekst titlova, a bez titlova transkripcija zavisi od odgovarajućeg alata |
| web | Agent ima sopstvenu pretragu i čitanje | Reach `search`/`read` je anonimna rezerva; izvodi, ljuske stranica i stranice za verifikaciju nisu ceo tekst |
| reddit | Pretraga, tekst objave, deo komentara; neki javni JSON sadrži ID-jeve roditelja | pretraga/čitanje/subreddit u pregledaču; prijava zavisi od izabranog puta; ne garantuje kompletno stablo komentara ni sve odgovore; nema komentarisanja |
| linkedin | Pretraga javnih oglasa, čitanje javnog opisa posla | `jobs`/`read` prvo probaju javni web; uz `opencli` se ide direktno na sajt; nema garancije da je svaki oglas čitljiv |
| twitter | Javni pojedinačni postovi na koje pretraga naiđe; deo zvaničnih javnih umetaka daje ceo tekst | `search`/`profile`/`tweets`/`thread`; čitljiv pojedinačni post ne znači da je niz odgovora čitljiv; ne garantuje kompletno stablo komentara |
| facebook | Deo indeksa ili HTML izvodi; izvod može biti odsečen | `search`/`profile`; nema jedinstvene akcije za detalje ni komentare; izvod iz pretrage nije ceo tekst |
| instagram | Deo indeksa i površni podaci profila; HTML ljuska aplikacije nije objava | `search` traži korisnike, `profile` čita profil, `posts` daje opise objava zadatog korisnika; nema jedinstvene akcije za komentare; ne tvrdi da razume slike ni video |
| bilibili | Pretraga, opis; deo javnih interfejsa vraća komentare i ID-jeve roditelja | `search`/`read`/`hot`/`subtitle`; nema jedinstvene akcije `comments`; titlovi zavise od videa i puta pristupa |
| xiaohongshu | Javne liste ili indeksi možda imaju ID beleške, autora i naslov; prazna polja se ne pogađaju | `search`/`read`/`comments`: tekstualni opis, komentari najvišeg nivoa i učitani odgovori; ne garantuje sve komentare, ne tvrdi da razume slike ni video |
| boss | U indeksu pretrage možda ima sažetaka oglasa | `search`/`read` za listu oglasa i opis posla; cifre se ne pogađaju iz kodirane plate; rezervna mogućnost detalja zavisi od kanala |
| v2ex | Tema, tekst i javni odgovori | `hot`/`node`/`read`/`user`; vraćeno je ono što je u ovom odgovoru; skriveni ili izostavljeni odgovori nisu garantovani |
| xueqiu | Deo javnih kotacija i indeksa | `quote`/`search`/`hot_posts`/`hot_stocks`; kotacije i sadržaj zajednice posebno se proveravaju |
| xiaoyuzhou | Naslov i opis epizode | `transcribe` pretvara celu epizodu u tekst; korisnik obezbeđuje Groq ključ (`agent-reach configure groq-key`) |

Kad je prijava omogućena, kaži „ove akcije u pregledaču se mogu isprobati“, a ne „posle prijave rade svi komentari“. Ako korisnik preskoči prijavu, isporuči javni dokaz koji već postoji.
```

- [ ] **Step 4: Write `capabilities_en.md`**

<!-- file: agent_reach/skill/references/capabilities_en.md -->
```markdown
# Capability scope

Read this when the user asks "what can it get" or "is the result complete", or when you need to judge how complete a result is. The table lists declared capabilities, not a guarantee that every network, account and piece of content has been read.

## Three levels

- **Public route the agent can try**: the agent's own web tool, a native tool or a public interface may already cover the task; it asks for no browser installation and no login. Answer by the evidence that was actually obtained.
- **What Reach adds**: the actions the current release declares, see `agent-reach channels`. When setup is needed, the session saved in the dedicated browser is used first; the user logs in themselves only when the chosen path really requires it.
- **Verified on this machine**: only actions that recently passed a local live test; installation, a saved session and network reachability are not the same as a working action.

## Channels in this release

| Channel | Public route the agent can try | What Reach adds, and where the limit is |
|---|---|---|
| news | RSS feeds and article pages are public | `latest`/`search`/`read`; `search` goes through Exa scoped to the listed domains, so it is not a search of all Serbian media |
| factcheck | The RSS feeds of Raskrikavanje and Istinomer are public | `latest`/`search`/`read`; articles on `istinomer.rs` go through the web route |
| infostud | Listing pages are public HTML | `search`/`read`: title, company, location, salary in RSD, deadline |
| startit | Listing pages are public HTML | `latest`/`search`/`read`; remote listings are rare, `NOT_FOUND` when there are none |
| joberty | The public JSON API at `backend.joberty.com` | `search`/`latest`/`read`, with location, field, seniority and listing-age filters |
| helloworld | Job and salary pages are public | `search`/`latest`/`read`/`wage`; `wage` gives one role's statistics in EUR |
| startutfunds | The Innovation Fund program pages are public | `programs`/`search`/`read`; private VC funds have no public database |
| nekretnine | The 4zida newest-listings sitemap is public | `search`/`latest`/`read`/`watch`; `latest` and `watch` cover 4zida only |
| kupujemprodajem | Search pages carry public SSR JSON | `search`/`read`; experimental: Cloudflare, and a robots.txt that restricts AI crawlers |
| polovniautomobili | Listing pages are public | `search`/`read`; experimental: pages go through Jina Reader because of Cloudflare |
| tiktokcharts | Tokchart's free worldwide top 10 is public | `top`: songs only, worldwide top 10, daily |
| github | Public repositories, README, issues and PRs | repository search, repository/issue/PR reads with returned comments; private access is judged separately |
| youtube | Search, title, description; a native tool may get some comments and subtitle text | `search`/`read`/`subtitle`/`transcribe`; no unified `comments` action; a track list is not subtitle text, and without subtitles transcription depends on the tool |
| web | The agent has its own search and page reading | Reach `search`/`read` is the anonymous fallback; snippets, page shells and verification pages are not full text |
| reddit | Search, post body, some comments; some public JSON carries parent IDs | browser `search`/`read`/`subreddit`; login depends on the chosen path; no complete comment tree or all replies guaranteed; no commenting |
| linkedin | Search public jobs, read a public job description | `jobs`/`read` try the public web first; `opencli` goes to the site directly; not every job is guaranteed readable |
| twitter | Public single posts that search finds; some official public embeds return full text | `search`/`profile`/`tweets`/`thread`; a readable single post does not mean the reply stream is readable; no complete comment tree guaranteed |
| facebook | Some index or HTML snippets; a snippet may be cut | `search`/`profile`; no unified detail or comments action; a search snippet is not full text |
| instagram | Some index and shallow profile data; the HTML app shell is not a post | `search` finds users, `profile` reads a profile, `posts` gives the descriptions of a user's posts; no unified comments action; never claims to understand images or video |
| bilibili | Search, description; some public endpoints return comments and parent IDs | `search`/`read`/`hot`/`subtitle`; no unified `comments` action; subtitles vary by video and access path |
| xiaohongshu | Public lists or indexes may carry note ID, author and title; empty fields are never guessed | `search`/`read`/`comments`: text description, top-level comments and loaded replies; not all comments guaranteed, no claim of understanding images or video |
| boss | Search indexes may hold job snippets | `search`/`read` for the listing and the job description; digits are never guessed from an encoded salary; the detail fallback depends on the channel |
| v2ex | Topic, body and public replies | `hot`/`node`/`read`/`user`; what this response contains; hidden or missing replies are not guaranteed |
| xueqiu | Some public quotes and index data | `quote`/`search`/`hot_posts`/`hot_stocks`; quotes and community content are verified separately |
| xiaoyuzhou | Episode title and description | `transcribe` turns the whole episode into text; the user provides a Groq key (`agent-reach configure groq-key`) |

When a login is available, say "these browser actions can be tried", not "all comments work after login". If the user skips the login, deliver the public evidence already gathered.
```

- [ ] **Step 5: Write `sessions.md` and `sessions_en.md`**

<!-- file: agent_reach/skill/references/sessions.md -->
```markdown
# Sesije i namenski pregledač

Čitaj ovo kad korisnik želi da se prijavi, odjavi ili promeni nalog, ili kad rezultat vrati `NEED_LOGIN`.

## Namenski pregledač

- Svi kanali koji koriste pregledač dele jedan namenski profil, odvojen od korisnikovog svakodnevnog Chrome-a; program ne zatvara ni ne menja korisnikov svakodnevni pregledač.
- Jezgro je po mogućnosti CloakBrowser; kad preuzimanje ili instalacija ne uspe, koristi se već instalirani Chrome i taj rezervni put se pamti, da se ne preuzima svaki put. Kad se mreža popravi, `agent-reach browser setup --retry-cloak` pokušava ponovo.
- `agent-reach add <kanal>` sam priprema Node, OpenCLI, jezgro i ekstenziju. Alati se instaliraju u verzijama testiranim za ovo izdanje. Na Windowsu, kod rezervnog puta preko Chrome-a, korisnik možda jednom mora da klikne „Add to Chrome“.
- Podrazumevano radi bez prozora. Samo `agent-reach login <kanal>` prikazuje prozor; dok je prozor otvoren, upiti koriste taj prozor i ne zatvaraju ga, a za vreme prijave sačekaj da korisnik kaže da je gotovo. Kad se prozor zatvori, sledeći upiti se vraćaju na rad bez prozora.
- Posle 10 minuta neaktivnosti sam se zatvara, a pri sledećem pozivu ponovo se otvara; stvarni rad na stranicama i Reach pozivi resetuju tajmer. Za vreme prijave stanje se povremeno čuva, pa korisnik ne mora da zatvara prozor.
- Paralelno je dozvoljeno: najviše 2 poziva po platformi i 4 ukupno, višak čeka u redu najviše 2 minuta, pa tek onda dobija `BUSY`. Dve pretrage na istoj platformi počinju najmanje 10 sekundi jedna posle druge. Otvaranje prozora za prijavu, odjava i reinstalacija pregledača čekaju da tekući upiti završe.
- `agent-reach browser status` prikazuje stanje, `browser setup` priprema jezgro i ekstenziju, `browser stop` zatvara pregledač koji program vodi.

## Automatsko korišćenje postojeće prijave

1. Kad se neki sajt prvi put koristi, ako je korisnikov Chrome povezan sa OpenCLI ekstenzijom, program jednom kopira prijavu za taj sajt (samo kolačići tog sajta) u namenski pregledač. Ne kopira ceo profil pregledača, druge sajtove ni skladište lozinki, i ne dira izvorni pregledač.
2. Posle uspešnog kopiranja uvek se koristi sačuvana sesija; kopiranje se ne ponavlja posle nekog vremena. Postojanje kolačića ne znači da je prijava važeća; to meri stvarni rezultat akcije.
3. Kad korisnikov Chrome nije povezan sa ekstenzijom, automatsko korišćenje se ne može obećati, niti to znači da korisnik nije prijavljen; tada se koristi sesija koju je Reach sačuvao.
4. Kad je na računaru više pregledača prijavljeno na taj sajt: `agent-reach browser profiles` izlistava izvore, `agent-reach browser use <ID>` bira jedan; ne prebacuje se nasumično.
5. `agent-reach login <kanal> --import-existing` namerno kopira prijavu za taj sajt još jednom, bez otvaranja prozora. Kad nema prijave za korišćenje ili OpenCLI Bridge ne radi, vraća `NEED_SETUP`, a sačuvana sesija ostaje nepromenjena.
6. Kad je korisnik sam prijavljen u namenskom prozoru, ili je pokrenuo `logout` / `remove`, automatsko kopiranje se više ne radi, da se odjavljena prijava ne bi vratila.

## Kad je potrebna prijava samog korisnika

- Traži prijavu samo kad je stvarno vraćen `NEED_LOGIN` i kad preostali zadatak zaista zahteva taj put. Dugme za prijavu pored teksta nije zahtev za prijavu.
- `agent-reach login <kanal>` otvara namenski pregledač na stranici za prijavu tog sajta, a korisnik se sam prijavljuje. Ti se ne prijavljuješ umesto korisnika, ne tražiš lozinku i ne ispisuješ kolačiće.
- Ako `next` u rezultatu navodi dalje korake, uradi ih; neki kanali sa nativnim alatima (npr. Xueqiu) posle prijave traže još `agent-reach login <kanal> --sync`.
- Kad korisnik završi, ponovo pokreni prvobitnu akciju da proveriš.

## Razlike između platformi

- Pretraga unutar Boss Zhipina ide preko OpenCLI-ja, u deljenom namenskom pregledaču. Ako detalj oglasa pogrešno traži prijavu zbog uzvodnog alata, ne traži od korisnika da se prijavljuje više puta.
- Bilibili predaje postojeću prijavu zvaničnom alatu komandne linije Bilibilija samo pri čitanju titlova; obična pretraga ne priprema pregledač.
- Akcije zajednice na Xueqiu zahtevaju prijavu; sesija ističe posle nekoliko sati, pa se korak prijave ponavlja.

## Odjava i uklanjanje

- `agent-reach logout <kanal>`: briše prijavu za taj sajt iz namenskog pregledača i stanje samog kanala; ostali sajtovi ostaju.
- `agent-reach remove <kanal>`: uklanja kanal, a s njim i prijavu i skladište tog sajta; ostali sajtovi ostaju. Ako čišćenje ne uspe, zapis kanala ostaje i vraća se greška; korisnik može da pokuša ponovo.
- Posle oba se prijava za taj sajt više ne kopira automatski.
```

<!-- file: agent_reach/skill/references/sessions_en.md -->
```markdown
# Sessions and the dedicated browser

Read this when the user wants to log in, log out or switch accounts, or when a result returns `NEED_LOGIN`.

## The dedicated browser

- Every browser channel shares one dedicated profile, separate from the user's everyday Chrome; the program never closes or changes the user's everyday browser.
- The engine is CloakBrowser when possible; when downloading or installing it fails, the installed Chrome is used and that fallback is remembered, so nothing is downloaded every time. Once the network is fixed, `agent-reach browser setup --retry-cloak` tries again.
- `agent-reach add <channel>` prepares Node, OpenCLI, the engine and the extension by itself. Tools are installed at the versions tested for this release. On Windows, with the Chrome fallback, the user may have to click "Add to Chrome" once.
- It runs without a window by default. Only `agent-reach login <channel>` shows a window; while that window is open, queries use it and never close it, and during a login you wait until the user says it is done. Once the window closes, later queries go back to running without a window.
- It closes itself after 10 idle minutes and reopens on the next call; real page activity and Reach calls reset the timer. During a login the state is saved periodically, so the user need not close the window.
- Parallel calls are allowed: at most 2 per platform and 4 in total, the rest wait in line for at most 2 minutes and only then get `BUSY`. Two searches on the same platform start at least 10 seconds apart. Opening a login window, logging out and reinstalling the browser wait for running queries to finish.
- `agent-reach browser status` shows the state, `browser setup` prepares the engine and the extension, `browser stop` closes the browser the program runs.

## Reusing an existing login automatically

1. The first time a site is used, if the user's Chrome is connected to the OpenCLI extension, the program copies that site's login once (only that site's cookies) into the dedicated browser. It copies neither the whole browser profile nor other sites nor the password store, and it leaves the source browser untouched.
2. After a successful copy the saved session is always reused; the copy is not repeated over time. Cookies being present does not mean the login is valid; the real result of an action is the measure.
3. When the user's Chrome is not connected to the extension, automatic reuse cannot be promised, and it does not mean the user is not logged in; the session Reach saved is used then.
4. When several browsers on the machine are logged in to that site: `agent-reach browser profiles` lists the sources, `agent-reach browser use <ID>` picks one; never switch at random.
5. `agent-reach login <channel> --import-existing` deliberately copies that site's login once more, without opening a window. When there is no login to reuse, or the OpenCLI Bridge is not running, it returns `NEED_SETUP` and the saved session stays unchanged.
6. Once the user has logged in themselves in the dedicated window, or has run `logout` / `remove`, nothing is copied automatically any more, so a logged-out login is not brought back.

## When the user has to log in

- Ask for a login only when `NEED_LOGIN` was really returned and the remaining task really needs that path. A login button next to the text is not a request to log in.
- `agent-reach login <channel>` opens the dedicated browser on that site's login page, and the user logs in themselves. You never log in for the user, never ask for a password and never print cookies.
- When `next` in the result names further steps, do them; some channels with native tools (Xueqiu, for example) need `agent-reach login <channel> --sync` once more after the login.
- When the user is done, run the original action again to verify.

## Differences between platforms

- In-site search on Boss Zhipin goes through OpenCLI, in the shared dedicated browser. When a job detail wrongly asks for a login because of the upstream tool, do not make the user log in again and again.
- Bilibili hands an existing login to Bilibili's official command-line tool only when subtitles are read; an ordinary search prepares no browser.
- Xueqiu community actions need a login; the session expires after a few hours, so the login step is repeated.

## Logging out and removing

- `agent-reach logout <channel>`: clears that site's login from the dedicated browser and the channel's own state; other sites stay.
- `agent-reach remove <channel>`: removes the channel and with it that site's login and storage; other sites stay. When the cleanup fails, the channel record stays and an error is returned; the user can retry.
- After either, that site's login is no longer copied automatically.
```

- [ ] **Step 6: Write `maintenance.md` and `maintenance_en.md`**

<!-- file: agent_reach/skill/references/maintenance.md -->
```markdown
# Održavanje

Čitaj ovo kad ažuriranje ne uspe, kad se pregledač ne pokreće, kad kanal prijavi grešku ili kad korisnik želi da ukloni program.

- Ažuriranje: `agent-reach update` nadograđuje Agent Reach, alate dodatih kanala i skill; `agent-reach update --check` samo proverava da li postoji nova verzija. Pokreće se tek kad korisnik pristane.
- Status: `agent-reach doctor --text` čita lokalno stanje, bez mreže; `agent-reach check <kanal> --text` jednom testira uživo (`--search` testira samo pretragu i poslove). Uspešna instalacija nije isto što i prošla proba.
- Pregledač: `agent-reach browser status` prikazuje stanje, `browser setup` priprema jezgro i ekstenziju, `browser stop` zatvara; posle neuspelog preuzimanja CloakBrowser-a, kad se mreža popravi, `browser setup --retry-cloak`.
- Razlikuj gde je došlo do greške: preuzimanje zavisnosti, veza sa pregledačem, prijava, učitavanje stranice i ograničenje broja zahteva su odvojeni; mrežni istek vremena nije istekla prijava.
- Greška u uzvodnom alatu: zapiši grešku i verziju, pa pokreni `agent-reach update` jednom, kad korisnik pristane; ne menja se instalaciona datoteka uzvodnog alata i ne ponavlja se u petlji.
- `PLATFORM_BLOCKED`, `RATE_LIMITED`, `NEED_LOGIN` i `BUSY` zaustavljaju ovaj pokušaj; nastavi se tek kad korisnik to reši, bez ponovnog otvaranja prozora.
- Ključevi i proxy: `agent-reach configure groq-key | openai-key | proxy | github-token`; vrednosti unosi sam korisnik.
- Sukob portova (`Port <n> belongs to an unmanaged browser`): drugi program zauzima port namenskog pregledača (podrazumevano 9222). Ne zatvaraj taj korisnikov program; kad korisnik pristane, `agent-reach configure browser-port <slobodan port>`.
- Uklanjanje: prvo prikaži korisniku obim sa `agent-reach uninstall --dry-run`, pa tek posle potvrde pokreni `agent-reach uninstall`. Briše se samo ono što je Reach sam instalirao; ostali korisnikovi fajlovi i pregledači ostaju.
```

<!-- file: agent_reach/skill/references/maintenance_en.md -->
```markdown
# Maintenance

Read this when an update fails, the browser will not start, a channel reports an error, or the user wants to uninstall.

- Update: `agent-reach update` upgrades Agent Reach, the tools of added channels and the skill; `agent-reach update --check` only looks for a newer version. Run it only after the user agrees.
- Status: `agent-reach doctor --text` reads the local state without the network; `agent-reach check <channel> --text` runs one live test (`--search` tests search and jobs only). A successful installation is not the same as a passed live test.
- Browser: `agent-reach browser status` shows the state, `browser setup` prepares the engine and the extension, `browser stop` closes it; after a failed CloakBrowser download, once the network is fixed, `browser setup --retry-cloak`.
- Tell the stages apart: a dependency download, the browser connection, a login, a page load and a rate limit are separate things; a network timeout is not an expired login.
- An upstream tool failing: note the error and the version, then run `agent-reach update` once, after the user agrees; the upstream tool's installation files are not edited and nothing is retried in a loop.
- `PLATFORM_BLOCKED`, `RATE_LIMITED`, `NEED_LOGIN` and `BUSY` stop this attempt; continue only after the user has handled it, without reopening windows again and again.
- Keys and proxy: `agent-reach configure groq-key | openai-key | proxy | github-token`; the values come from the user.
- Port conflict (`Port <n> belongs to an unmanaged browser`): another program occupies the dedicated browser's port (9222 by default). Do not close the user's program; after the user agrees, `agent-reach configure browser-port <free port>`.
- Uninstall: first show the user the scope with `agent-reach uninstall --dry-run`, and run `agent-reach uninstall` only after they confirm. Only what Reach installed itself is removed; the user's other files and browsers stay.
```

- [ ] **Step 7: Run the tests and the gates**

Run: `.venv/bin/python -m pytest tests -q -p no:cacheprovider`, then ruff and mypy.
Expected: 806 passed (801 + 2 link tests + 1 skill-files test + 2 capabilities tests), ruff and mypy clean.

- [ ] **Step 8: Commit**

```bash
git add agent_reach/skill/references tests/test_i18n.py
git commit -m "docs: Serbian and English editions of the skill references"
```

---

### Task 6: The installation report in Serbian or English

**Files:**
- Modify (whole file): `agent_reach/runtime/onboarding.py`
- Modify: `agent_reach/runtime/manage.py:758` (the `write_error` line)
- Modify: `tests/test_i18n.py` (append)
- Modify: `tests/test_manage.py:572`, `:578`, `:582-583`, `:607`

**Interfaces:**
- Consumes: `i18n.ui_lang()`, `i18n.message()` (Task 2).
- Produces: `installation_report(result: dict, lang: Optional[str] = None) -> str`; `capability_summary(channels, statuses) -> dict` (signature unchanged, text now English); module tables keyed by channel name whose values are `{"en": ..., "sr": ...}`: `_PUBLIC_ACCESS`, `_DISPLAY_NAMES`, `_STATUS_LABELS` (one pair), `_QUICK_ACCESS` (a pair for the public cell and a pair for the login cell), `_CAPABILITY_LIMITS` (a list of pairs).

- [ ] **Step 1: Write the failing tests**

<!-- append: tests/test_i18n.py -->
```python


def _setup_result(failing=()):
    """A setup result for the real registry: every default channel installed, or one failing."""
    from agent_reach.channels import ALL_CHANNELS
    from agent_reach.runtime.onboarding import capability_summary

    defaults = [{"channel": ch.name, "ok": ch.name not in failing, "tools": [],
                 "error": {"code": "UPSTREAM_BROKEN"}} for ch in ALL_CHANNELS if ch.level == "default"]
    return {"version": "9.9.9", "default_channels": defaults,
            "capability_summary": capability_summary(ALL_CHANNELS, [])}


@pytest.mark.parametrize(("lang", "title", "header", "first_row"), [
    ("sr", "**Agent Reach 9.9.9: instalacija je završena.**",
     "| Platforma | Šta radi bez prijave | Šta probati posle prijave |", "| Vesti | ✅ sve, bez prijave | — |"),
    ("en", "**Agent Reach 9.9.9: installation complete.**",
     "| Platform | What works without a login | What to try after logging in |",
     "| News | ✅ everything, no login | — |"),
])
def test_installation_report_exists_in_both_languages(lang, title, header, first_row):
    from agent_reach.runtime.onboarding import installation_report

    text = installation_report(_setup_result(), lang)
    assert title in text and text.count(header) == 1
    assert first_row in text
    assert not has_cjk(text)


def test_installation_report_names_a_failed_install_and_the_language_defaults_to_the_ui(monkeypatch):
    from agent_reach.runtime.onboarding import installation_report

    text = installation_report(_setup_result(failing={"infostud"}), "sr")
    assert "Infostud (instalacija nije uspela: UPSTREAM_BROKEN)" in text
    monkeypatch.setenv("AGENT_REACH_LANG", "sr")
    assert installation_report(_setup_result()) == installation_report(_setup_result(), "sr")


def test_report_tables_cover_exactly_the_registered_channels_in_both_editions():
    from agent_reach.channels import ALL_CHANNELS
    from agent_reach.runtime import onboarding

    names = {channel.name for channel in ALL_CHANNELS}
    for table in (onboarding._PUBLIC_ACCESS, onboarding._DISPLAY_NAMES, onboarding._QUICK_ACCESS):
        assert set(table) == names
    assert set(onboarding._CAPABILITY_LIMITS) <= names


def _pairs(value):
    if isinstance(value, dict):
        return [value]
    return [pair for item in value for pair in _pairs(item)]


def test_every_report_string_has_a_serbian_and_an_english_edition():
    from agent_reach.runtime import onboarding

    tables = (onboarding._PUBLIC_ACCESS, onboarding._CAPABILITY_LIMITS, onboarding._QUICK_ACCESS,
              onboarding._DISPLAY_NAMES, onboarding._STATUS_LABELS, onboarding._TEXT)
    for table in tables:
        for name, value in table.items():
            pairs = _pairs(value) if not isinstance(value, str) else [onboarding._pair(value, value)]
            assert pairs, name
            for pair in pairs:
                assert set(pair) == {"sr", "en"}, (name, pair)
                assert all(pair[lang].strip() for lang in ("sr", "en")), (name, pair)


def test_setup_json_carries_english_only():
    from agent_reach.channels import ALL_CHANNELS
    from agent_reach.runtime.onboarding import capability_summary

    summary = capability_summary(ALL_CHANNELS, [{"channel": "twitter", "status": "needs_login"}])
    assert [entry["channel"] for entry in summary["channels"]] == [ch.name for ch in ALL_CHANNELS]
    assert "Reach" in summary["message"] and not has_cjk(summary["message"])
    assert not has_cjk(summary["evidence_note"])
    for entry in summary["channels"]:
        assert not has_cjk(entry["public_access"]) and not any(has_cjk(x) for x in entry["limits"])
        assert not has_cjk(entry["authentication"]["note"])
```

- [ ] **Step 2: Run them to verify they fail**

Run: `.venv/bin/python -m pytest tests/test_i18n.py -q`
Expected: 5 failures: `installation_report()` takes no `lang` (the two language-parametrized report tests and the failed-install test), the tables miss the Serbian channels and have no editions. The setup JSON test passes already: that text was English before this phase.

- [ ] **Step 3: Rewrite `onboarding.py`**

The four CDP helpers at the bottom stay as they are until phase 2.

<!-- file: agent_reach/runtime/onboarding.py -->
```python
"""Read-only session discovery and explicit connection choices. Never logs a user in.

The installation report is shown to the user directly, so each of its strings exists in
Serbian and English (`_pair` holds both editions). The setup JSON is always English.
Which edition is rendered is decided in runtime/i18n.py.
"""
import json
import urllib.request
from datetime import datetime
from typing import Dict, List, Optional
from urllib.parse import urlsplit

from agent_reach.utils.url import host_matches

from .i18n import ui_lang
from .result import BAD_INPUT, ReachError

Pair = Dict[str, str]


def _pair(en: str, sr: str) -> Pair:
    """Both editions of one string, keyed by language."""
    return {"en": en, "sr": sr}


_NONE = _pair("—", "—")
_EVERYTHING = _pair("✅ everything, no login", "✅ sve, bez prijave")
_EVERYTHING_EXPERIMENTAL = _pair("✅ everything, no login (experimental)",
                                 "✅ sve, bez prijave (eksperimentalno)")

# These describe public routes an agent can try, not authenticated Reach readiness.
# A successful sample depends on the tool, network exit, content and platform response.
_PUBLIC_ACCESS: Dict[str, Pair] = {
    'news': _pair(
        "RSS feeds and article pages are public; the agent's own fetch can read them.",
        "RSS feedovi i stranice članaka su javni; agent ih može da pročita sopstvenim alatima."),
    'factcheck': _pair(
        "Both RSS feeds are public; istinomer.rs sits behind Cloudflare.",
        "Oba RSS feeda su javna; istinomer.rs je iza Cloudflare-a."),
    'infostud': _pair(
        "Listing pages are public server-rendered HTML.",
        "Stranice oglasa su javan HTML renderovan na serveru."),
    'startit': _pair(
        "Listing pages are public server-rendered HTML.",
        "Stranice oglasa su javan HTML renderovan na serveru."),
    'joberty': _pair(
        "The public JSON API at backend.joberty.com answers without a login or keys.",
        "Javni JSON API na backend.joberty.com odgovara bez prijave i bez ključeva."),
    'helloworld': _pair(
        "Job and salary pages are public server-rendered HTML.",
        "Stranice oglasa i plata su javan HTML renderovan na serveru."),
    'startutfunds': _pair(
        "The Innovation Fund program pages are public.",
        "Stranice programa Fonda za inovacionu delatnost su javne."),
    'nekretnine': _pair(
        "The 4zida newest-listings sitemap is public; nekretnine.rs sits behind DataDome.",
        "Sitemap najnovijih oglasa na 4zidi je javan; nekretnine.rs su iza DataDome-a."),
    'kupujemprodajem': _pair(
        "Search pages carry public SSR JSON, but the site is behind Cloudflare and its "
        "robots.txt restricts AI crawlers.",
        "Stranice pretrage sadrže javan SSR JSON, ali je sajt iza Cloudflare-a, a robots.txt "
        "ograničava AI crawlere."),
    'polovniautomobili': _pair(
        "Listing pages are public, but the site uses Cloudflare.",
        "Stranice oglasa su javne, ali sajt koristi Cloudflare."),
    'tiktokcharts': _pair(
        "Tokchart's free worldwide top 10 is public.",
        "Besplatna svetska top 10 lista na Tokchartu je javna."),
    'github': _pair(
        "Public repositories, README files, issues, PRs and public comments can be read from "
        "the web or through public APIs first.",
        "Javni repozitorijumi, README, issue-i, PR-ovi i javni komentari mogu prvo da se "
        "pročitaju sa weba ili preko javnih API-ja."),
    'youtube': _pair(
        "Public search and descriptions can be read first; native tools can sometimes fetch "
        "comments, subtitles and timestamps.",
        "Javna pretraga i opisi mogu prvo da se pročitaju; nativni alati ponekad mogu da dohvate "
        "komentare, titlove i vremenske oznake."),
    'bilibili': _pair(
        "Public search, descriptions and statistics can be read first; some public endpoints "
        "return comments and replies.",
        "Javna pretraga, opisi i statistika mogu prvo da se pročitaju; neki javni endpointi "
        "vraćaju komentare i odgovore."),
    'xiaoyuzhou': _pair(
        "Transcription needs a Groq key; installing the channel needs no login.",
        "Transkripcija zahteva Groq ključ; instalacija kanala ne zahteva prijavu."),
    'v2ex': _pair(
        "Public topic bodies and some replies can be read first; completeness and paging need "
        "a separate check.",
        "Javne teme i deo odgovora mogu prvo da se pročitaju; potpunost i straničenje traže "
        "posebnu proveru."),
    'reddit': _pair(
        "Public search, bodies and some comments can be read first; some public JSON includes "
        "comments and parent_id.",
        "Javna pretraga, tekst objava i deo komentara mogu prvo da se pročitaju; neki javni "
        "JSON sadrži komentare i parent_id."),
    'twitter': _pair(
        "Public search snippets and some single posts can be tried first; public embeds do not "
        "provide the reply stream.",
        "Izvodi iz javne pretrage i pojedinačni postovi mogu prvo da se probaju; javni "
        "embedovi ne daju niz odgovora."),
    'xiaohongshu': _pair(
        "The public discovery page may list note IDs and authors; this does not mean the body "
        "or the comments are readable.",
        "Javna stranica za otkrivanje može da izlista ID-jeve beležaka i autore; to ne znači da "
        "su tekst i komentari čitljivi."),
    'instagram': _pair(
        "Public search or profile info can be tried first; the HTML may be only an app shell, "
        "so captions and comments are not verified.",
        "Javna pretraga ili podaci profila mogu prvo da se probaju; HTML može biti samo ljuska "
        "aplikacije, pa opisi i komentari nisu provereni."),
    'facebook': _pair(
        "Public search snippets can be tried first; post bodies and comments depend on the "
        "page and the access path.",
        "Izvodi iz javne pretrage mogu prvo da se probaju; tekst objava i komentari zavise od "
        "stranice i puta pristupa."),
    'linkedin': _pair(
        "Public jobs can be searched and read first; a job sample was read without a login on "
        "2026-10-21, which does not guarantee every job is readable.",
        "Javni oglasi za posao mogu prvo da se pretraže i pročitaju; uzorak oglasa je pročitan "
        "bez prijave 2026-10-21, što ne garantuje da je svaki oglas čitljiv."),
    'boss': _pair(
        "Public job indexes and pages can be tried first; no anonymous acceptance was made "
        "this round.",
        "Javni indeksi i stranice oglasa mogu prvo da se probaju; ove runde nije bilo anonimne "
        "provere."),
    'xueqiu': _pair(
        "Public stock quotes and name search can be tried first; community content is judged "
        "by the chosen path.",
        "Javne kotacije i pretraga naziva mogu prvo da se probaju; sadržaj zajednice se procenjuje "
        "po izabranom putu."),
    'web': _pair(
        "Use the agent's own web search and fetch first; call Reach only for what is left.",
        "Prvo koristite sopstvenu pretragu i čitanje agenta; Reach zovite samo za ostatak."),
}

_CAPABILITY_LIMITS: Dict[str, List[Pair]] = {
    'news': [_pair("search is scoped to the listed domains, so it is not a search of all Serbian "
                   "media.",
                   "`search` je ograničen na navedene domene, pa nije pretraga svih srpskih medija.")],
    'factcheck': [_pair("Articles on istinomer.rs are read through the web route.",
                        "Članci sa `istinomer.rs` čitaju se preko web rute.")],
    'startit': [_pair("Remote listings are rare; with none, `latest --rad remote` returns NOT_FOUND.",
                      "Remote oglasi su retki; kad ih nema, `latest --rad remote` vraća NOT_FOUND.")],
    'helloworld': [_pair("`wage` returns one role's statistics in EUR, as the site publishes them.",
                         "`wage` vraća statistiku jedne pozicije u EUR, onako kako ih sajt "
                         "objavljuje.")],
    'startutfunds': [_pair("Private VC funds have no public database; use `search` or `web search`.",
                           "Privatni VC fondovi nemaju javnu bazu; koristite `search` ili "
                           "`web search`.")],
    'nekretnine': [_pair("`latest` and `watch` cover 4zida only; CityExpert and nekretnine.rs are "
                         "`search` and `read` only.",
                         "`latest` i `watch` pokrivaju samo 4zida; CityExpert i nekretnine.rs "
                         "pokrivaju samo `search` i `read`.")],
    'kupujemprodajem': [_pair("Experimental: the site uses Cloudflare and its robots.txt restricts "
                              "AI crawlers; personal low-rate use.",
                              "Eksperimentalno: sajt koristi Cloudflare, a robots.txt ograničava "
                              "AI crawlere; lična upotreba niskog intenziteta.")],
    'polovniautomobili': [_pair("Experimental: pages go through Jina Reader because the site uses "
                                "Cloudflare.",
                                "Eksperimentalno: stranice idu preko Jina Reader-a jer sajt "
                                "koristi Cloudflare.")],
    'tiktokcharts': [_pair("Songs only: the free chart covers the worldwide top 10 and refreshes "
                           "daily.",
                           "Samo pesme: besplatna lista pokriva svetski top 10 i osvežava se "
                           "dnevno.")],
    'youtube': [_pair("read returns metadata and the description; there is no separate comments "
                      "action.",
                      "`read` vraća metapodatke i opis; nema posebne akcije `comments`."),
                _pair("Subtitles depend on the tracks available; transcription also needs a "
                      "configured service and quota, and a login does not guarantee subtitles.",
                      "Titlovi zavise od dostupnih numera; transkripcija traži i podešen servis "
                      "sa kvotom, a prijava ne garantuje titlove.")],
    'bilibili': [_pair("read returns metadata and the description; there is no separate comments "
                       "action.",
                       "`read` vraća metapodatke i opis; nema posebne akcije `comments`."),
                 _pair("subtitle currently reads the subtitles of the first part; it may require "
                       "a login and does not cover a whole multi-part video.",
                       "`subtitle` čita titlove prvog dela; može da zahteva prijavu i ne pokriva "
                       "ceo video sa više delova.")],
    'reddit': [_pair("read promises only the posts and comments it returns; no complete comment "
                     "tree, no commenting.",
                     "`read` obećava samo objave i komentare koje vraća; bez kompletnog stabla "
                     "komentara, bez komentarisanja.")],
    'twitter': [_pair("thread covers only the replies actually returned; no complete reply stream, "
                      "no posting.",
                      "`thread` pokriva samo odgovore koji su stvarno vraćeni; bez kompletnog niza "
                      "odgovora, bez objavljivanja.")],
    'xiaohongshu': [_pair("Reports only the body, loaded comments and replies actually read; no "
                          "complete export promised.",
                          "Izveštava samo stvarno pročitan tekst, učitane komentare i odgovore; "
                          "ne obećava kompletan izvoz.")],
    'instagram': [_pair("search finds users; there is no arbitrary post read or separate comments "
                        "action.",
                        "`search` traži korisnike; nema čitanje proizvoljne objave ni posebnu "
                        "akciju `comments`.")],
    'facebook': [_pair("Only search and profile are declared; no separate post read or comment "
                       "export promised.",
                       "Objavljuju se samo `search` i `profile`; ne obećava se posebno čitanje "
                       "objava ni izvoz komentara.")],
    'linkedin': [_pair("Only job search and job-description reads are declared; no contacts or "
                       "feed scraping.",
                       "Objavljuju se samo pretraga poslova i čitanje opisa posla; bez kontakata "
                       "ni čitanja feeda.")],
    'boss': [_pair("Only job search and job-description reads are declared; a login does not "
                   "guarantee the platform keeps allowing access.",
                   "Objavljuju se samo pretraga poslova i čitanje opisa posla; prijava ne "
                   "garantuje da platforma i dalje dozvoljava pristup.")],
    'v2ex': [_pair("Whether replies are complete must be checked against paging and the count "
                   "actually returned.",
                   "Potpunost odgovora treba proveriti kroz straničenje i stvarni broj vraćenih.")],
}

# Public web options and authenticated Reach actions; detailed limits stay in capability_summary.
_QUICK_ACCESS: Dict[str, tuple] = {
    'news': (_EVERYTHING, _NONE),
    'factcheck': (_EVERYTHING, _NONE),
    'infostud': (_EVERYTHING, _NONE),
    'startit': (_EVERYTHING, _NONE),
    'joberty': (_EVERYTHING, _NONE),
    'helloworld': (_EVERYTHING, _NONE),
    'startutfunds': (_EVERYTHING, _NONE),
    'nekretnine': (_EVERYTHING, _NONE),
    'kupujemprodajem': (_EVERYTHING_EXPERIMENTAL, _NONE),
    'polovniautomobili': (_EVERYTHING_EXPERIMENTAL, _NONE),
    'tiktokcharts': (_EVERYTHING_EXPERIMENTAL, _NONE),
    'github': (_pair("✅ find projects, read docs, see discussions and comments",
                     "✅ nađi projekte, čitaj dokumentaciju, vidi diskusije i komentare"), _NONE),
    'youtube': (_pair("✅ find videos, read descriptions, read subtitles",
                      "✅ nađi videe, čitaj opise, čitaj titlove"), _NONE),
    'web': (_pair("✅ search, read pages", "✅ pretraga, čitanje stranica"), _NONE),
    'reddit': (_pair("✅ search posts, read bodies, see comments",
                     "✅ pretraži objave, čitaj tekst, vidi komentare"), _NONE),
    'linkedin': (_pair("✅ find jobs, read public details", "✅ nađi poslove, čitaj javne detalje"),
                 _pair("❌ in-site search", "❌ pretraga na sajtu")),
    'twitter': (_pair("✅ search snippets, try the original",
                      "✅ izvodi iz pretrage, probaj original"),
                _pair("❌ search tweets, see activity, see replies",
                      "❌ pretraga tvitova, aktivnost, odgovori")),
    'facebook': (_pair("✅ search snippets", "✅ izvodi iz pretrage"),
                 _pair("❌ in-site search, see pages", "❌ pretraga na sajtu, stranice")),
    'instagram': (_pair("✅ read bios", "✅ čitaj biografije"),
                  _pair("❌ find users, see profiles, see posts",
                        "❌ traži korisnike, vidi profile, vidi objave")),
    'bilibili': (_pair("✅ find videos, read descriptions", "✅ nađi videe, čitaj opise"),
                 _pair("❌ read subtitles", "❌ čitaj titlove")),
    'xiaohongshu': (_pair("✅ search snippets, find links", "✅ izvodi iz pretrage, nađi linkove"),
                    _pair("❌ in-site search, read bodies, see comments",
                          "❌ pretraga na sajtu, čitaj tekst, vidi komentare")),
    'boss': (_pair("✅ search titles, find links", "✅ pretraži naslove, nađi linkove"),
             _pair("❌ in-site search, read details", "❌ pretraga na sajtu, čitaj detalje")),
    'v2ex': (_pair("✅ read topics, see replies", "✅ čitaj teme, vidi odgovore"), _NONE),
    'xueqiu': (_pair("✅ find stocks, check quotes", "✅ nađi deonice, proveri kotacije"),
               _pair("❌ see hot posts, see hot stocks", "❌ vidi popularne postove i deonice")),
    'xiaoyuzhou': (_pair("🔑 transcription needs a key", "🔑 transkripcija traži ključ"), _NONE),
}

_DISPLAY_NAMES: Dict[str, Pair] = {
    'news': _pair("News", "Vesti"),
    'factcheck': _pair("Fact-checking", "Provera činjenica"),
    'infostud': _pair("Infostud", "Infostud"),
    'startit': _pair("Startit", "Startit"),
    'joberty': _pair("Joberty", "Joberty"),
    'helloworld': _pair("HelloWorld.rs", "HelloWorld.rs"),
    'startutfunds': _pair("Startup funding", "Finansiranje startapa"),
    'nekretnine': _pair("Real estate", "Nekretnine"),
    'kupujemprodajem': _pair("KupujemProdajem", "KupujemProdajem"),
    'polovniautomobili': _pair("PolovniAutomobili", "PolovniAutomobili"),
    'tiktokcharts': _pair("TikTok trending songs", "TikTok trend pesme"),
    'github': _pair("GitHub", "GitHub"),
    'youtube': _pair("YouTube", "YouTube"),
    'web': _pair("Web", "Web"),
    'reddit': _pair("Reddit", "Reddit"),
    'linkedin': _pair("LinkedIn", "LinkedIn"),
    'twitter': _pair("X / Twitter", "X / Twitter"),
    'facebook': _pair("Facebook", "Facebook"),
    'instagram': _pair("Instagram", "Instagram"),
    'bilibili': _pair("Bilibili", "Bilibili"),
    'xiaohongshu': _pair("Xiaohongshu", "Xiaohongshu"),
    'boss': _pair("Boss Zhipin", "Boss Zhipin"),
    'v2ex': _pair("V2EX", "V2EX"),
    'xueqiu': _pair("Xueqiu", "Xueqiu"),
    'xiaoyuzhou': _pair("Xiaoyuzhou FM", "Xiaoyuzhou FM"),
}

_STATUS_LABELS: Dict[str, Pair] = {
    'not_added': _pair("not added; add it when needed", "nije dodato; dodajte po potrebi"),
    'needs_setup': _pair("needs setup", "čeka podešavanje"),
    'unverified': _pair("added, not live-tested yet", "dodato, još nije testirano uživo"),
    'ready': _pair("live test passed", "proba uživo je prošla"),
    'search_ready': _pair("only search passed a live test", "samo pretraga je prošla probu uživo"),
    'needs_login': _pair("the tested action needs a login", "testirana akcija zahteva prijavu"),
    'cooldown': _pair("paused for now", "pauzirano"),
    'needs_user_action': _pair("waiting for the user to verify", "čeka da korisnik verifikuje"),
    'broken': _pair("not working right now", "trenutno ne radi"),
}

#: Strings of the report itself, by id.
_TEXT: Dict[str, Pair] = {
    'complete': _pair("installation complete", "instalacija je završena"),
    'incomplete': _pair("one step left", "još jedan korak do kraja"),
    'ready': _pair("Default features: {installed}/{total} ready.",
                   "Podrazumevane funkcije: {installed}/{total} spremno."),
    'install_failed': _pair("install failed", "instalacija nije uspela"),
    'kept_removed': _pair("kept removed by the user", "ostalo uklonjeno po izboru korisnika"),
    'legend': _pair("✅ no login needed; ❌ try after logging in; 🔑 needs a key; — no extra login.",
                    "✅ bez prijave; ❌ probajte posle prijave; 🔑 potreban ključ; — bez dodatne "
                    "prijave."),
    'tested': _pair("Tested and passing: {names}. The rest has not been live-tested one by one.",
                    "Testirano i prolazi: {names}. Ostalo nije pojedinačno testirano uživo."),
    'not_tested': _pair("Nothing has been live-tested one by one yet.",
                        "Još ništa nije pojedinačno testirano uživo."),
    'notes': _pair("Snippets, titles and links come from a search engine first; comments are only "
                   "what was actually read, and subtitles need the video to have them.",
                   "Izvodi, naslovi i linkovi prvo dolaze sa pretraživača; komentari su samo ono "
                   "što je stvarno pročitano, a za titlove video mora da ih ima."),
    'prompt': _pair("**Tell us what you want to look up.** An existing login is reused first; a "
                    "window opens only when you really must log in.",
                    "**Recite šta želite da potražite.** Prvo se pokušava sa postojećom prijavom; "
                    "prozor se otvara tek kad zaista morate da se prijavite."),
}

_HEADER = (_pair("Platform", "Platforma"),
           _pair("What works without a login", "Šta radi bez prijave"),
           _pair("What to try after logging in", "Šta probati posle prijave"))

_GREETINGS = (
    (5, 11, _pair("Good morning. What shall we look up? ☀️",
                  "Dobro jutro. Šta da potražimo? ☀️")),
    (11, 14, _pair("Good day. What shall we look up?", "Dobar dan. Šta da potražimo?")),
    (14, 18, _pair("Good afternoon. What shall we look up?", "Dobro popodne. Šta da potražimo?")),
    (18, 22, _pair("Good evening. What shall we look up?", "Dobro veče. Šta da potražimo?")),
)
_NIGHT_GREETING = _pair("It is late. What shall we look up? 🌙", "Kasno je. Šta da potražimo? 🌙")

_DEFAULT_PUBLIC_ACCESS = "Try the agent's own public search and fetch first."
_AUTHENTICATION_NOTE = ("When the selected path for the remaining task actually requires "
                        "authentication, reuse the authorized session first, then ask the user "
                        "to log in; actions still need verification after the login.")
_SUMMARY_MESSAGE = ("Use the agent's own public search and fetch first; Reach adds what is "
                    "missing, and installation does not require logging in to each platform.")
_EVIDENCE_NOTE = ("Public-path notes come from samples and access conditions; they do not "
                  "replace a live Reach acceptance on this machine. A network error, 403, timeout "
                  "or captcha alone does not prove that a login is required.")


def _local_greeting(lang: Optional[str] = None) -> str:
    """Use the installing computer's clock and timezone, without a network lookup."""
    hour = datetime.now().hour
    for start, end, text in _GREETINGS:
        if start <= hour < end:
            return text[lang or ui_lang()]
    return _NIGHT_GREETING[lang or ui_lang()]


def _upgrade_lines(result, lang: Optional[str] = None) -> List[str]:
    """Only for users coming from 1.5: what was kept, what changed, what is left to do."""
    migration = result.get('migration')
    if not migration:
        return []
    lang = lang or ui_lang()
    lines = [_UPGRADE_TEXT['title'][lang], '',
             _UPGRADE_TEXT['kept'][lang],
             _UPGRADE_TEXT['rss'][lang],
             _UPGRADE_TEXT['browser'][lang],
             _UPGRADE_TEXT['own_tools'][lang]]
    suggested = [_DISPLAY_NAMES.get(n, _pair(n, n))[lang] for n in migration.get('suggested_channels') or []]
    if suggested:
        lines.append(_UPGRADE_TEXT['suggested'][lang].format(names=', '.join(suggested)))
    old = result.get('old_copies') or {}
    if old.get('removed'):
        lines.append(_UPGRADE_TEXT['old_removed'][lang])
    for item in old.get('failed') or []:
        from .legacy import manual_command
        lines.append(_UPGRADE_TEXT['old_failed'][lang].format(command=manual_command(item)))
    return lines + ['']


_UPGRADE_TEXT: Dict[str, Pair] = {
    'title': _pair("**This upgrade came from the old version (1.5):**",
                   "**Ova nadogradnja je došla sa stare verzije (1.5):**"),
    'kept': _pair("- Your keys and settings were kept.",
                  "- Vaši ključevi i podešavanja su sačuvani."),
    'rss': _pair("- RSS subscriptions and Exa web-wide search are no longer offered separately; "
                 "use \"Web\" to search and read pages.",
                 "- RSS pretplate i Exa pretraga celog weba više se ne nude posebno; za pretragu i "
                 "čitanje stranica koristite „Web“."),
    'browser': _pair("- Platforms that need a login, such as Twitter and Xiaohongshu, now use Agent "
                     "Reach's own dedicated browser; the first time, it tries to reuse the login "
                     "from your Chrome.",
                     "- Platforme koje zahtevaju prijavu, kao Twitter i Xiaohongshu, sada koriste "
                     "sopstveni namenski pregledač Agent Reach-a; pri prvom korišćenju pokušava da "
                     "iskoristi prijavu iz vašeg Chrome-a."),
    'own_tools': _pair("- Command-line tools you installed yourself earlier (such as twitter-cli, "
                       "bili) were left as they are; nothing was deleted.",
                       "- Komandne alate koje ste ranije sami instalirali (npr. twitter-cli, bili) "
                       "ništa nije diralo; nisu obrisani."),
    'suggested': _pair("- You used to use {names}; to keep using them, just say \"add XX\".",
                       "- Ranije ste koristili {names}; ako želite da ih i dalje koristite, recite "
                       "„dodaj XX“."),
    'old_removed': _pair("- The old program copies were deleted and will no longer conflict with "
                         "the new version.",
                         "- Stare kopije programa su obrisane i više neće smetati novoj verziji."),
    'old_failed': _pair("- An old copy could not be removed; run: `{command}`",
                        "- Stara kopija nije mogla da se obriše; pokrenite: `{command}`"),
}


def installation_report(result: dict, lang: Optional[str] = None) -> str:
    """Render one short receipt; keep detailed evidence in the structured summary."""
    lang = lang or ui_lang()

    def cell(value) -> str:
        return str(value).replace('|', r'\|').replace('\n', ' ')

    entries = result['capability_summary']['channels']
    installs = {row['channel']: row for row in result['default_channels']}
    installed = sum(bool(row['ok']) for row in installs.values())
    completed = all(row['ok'] for row in installs.values())
    lines = [
        _local_greeting(lang), '',
        f"**Agent Reach {result['version']}: {_TEXT['complete' if completed else 'incomplete'][lang]}.** "
        f"{_TEXT['ready'][lang].format(installed=installed, total=len(installs))}", '',
        *_upgrade_lines(result, lang),
        _TEXT['legend'][lang], '',
        '| ' + ' | '.join(cell(pair[lang]) for pair in _HEADER) + ' |', '|---|---|---|',
    ]
    for entry in sorted(entries, key=lambda item: item['level'] != 'default'):
        name = entry['channel']
        label = _DISPLAY_NAMES.get(name, _pair(name, name))[lang]
        item = installs.get(name)
        if entry['level'] == 'default':
            if item and not item['ok']:
                label += (f" ({_TEXT['install_failed'][lang]}: "
                          f"{item.get('error', {}).get('code', 'UNKNOWN')})")
            elif not item:
                label += f" ({_TEXT['kept_removed'][lang]})"
        elif entry['reach_status'] in {'needs_setup', 'needs_login', 'cooldown', 'needs_user_action',
                                       'broken'}:
            label += f" ({_STATUS_LABELS[entry['reach_status']][lang]})"
        public, login = _QUICK_ACCESS.get(
            name, (_pair(entry['public_access'], entry['public_access']), _NONE))
        lines.append('| ' + ' | '.join(cell(value) for value in (label, public[lang], login[lang]))
                     + ' |')
    verified = [entry for entry in entries if entry['verified_actions']]
    if verified:
        names = '; '.join(
            _DISPLAY_NAMES.get(entry['channel'], _pair(entry['channel'], entry['channel']))[lang]
            + ':' + '/'.join(entry['verified_actions']) for entry in verified)
        lines += ['', _TEXT['tested'][lang].format(names=names)]
    else:
        lines += ['', _TEXT['not_tested'][lang]]
    lines += [_TEXT['notes'][lang], '', _TEXT['prompt'][lang]]
    return '\n'.join(lines) + '\n'


def capability_summary(channels, statuses) -> dict:
    """Describe public options, declared actions and local evidence without any I/O.

    Management supplies status records so this summary cannot initiate discovery,
    installation, login or a live request. Actions always come from the registry.
    The result is part of the setup JSON, so its text is English whatever the UI language.
    """
    by_name = {entry['channel']: entry for entry in statuses}
    entries = []
    for ch in channels:
        current = by_name.get(ch.name, {})
        names = [action.name for action in ch.actions]
        can_login = bool(ch.login_url or ch.login_argv)
        auth_actions = {'bilibili': ['subtitle'], 'xueqiu': ['hot_posts', 'hot_stocks']}.get(
            ch.name, names if can_login else [])
        entries.append({
            'channel': ch.name,
            'level': ch.level,
            'reach_status': current.get('status', 'unverified'),
            'verified_actions': current.get('verified_actions', []),
            'actions': [{'action': action.name, 'detail': action.help} for action in ch.actions],
            'public_access': _PUBLIC_ACCESS.get(ch.name, _pair(_DEFAULT_PUBLIC_ACCESS,
                                                               _DEFAULT_PUBLIC_ACCESS))['en'],
            'authentication': {
                'when': 'only_if_required',
                'may_enable_actions': [name for name in auth_actions if name in names],
                'note': _AUTHENTICATION_NOTE,
            },
            'limits': [pair['en'] for pair in _CAPABILITY_LIMITS.get(ch.name, [])],
        })
    message = [_SUMMARY_MESSAGE]
    for entry in entries:
        actions = '/'.join(action['action'] for action in entry['actions'])
        status = _STATUS_LABELS.get(entry['reach_status'])
        status_label = status['en'] if status else entry['reach_status']
        limits = ' '.join(entry['limits'])
        message.append(f"{entry['channel']}: {entry['public_access']} Reach {actions} "
                       f"({status_label}). {limits}")
    return {
        'policy': 'public_first; login_only_for_remaining_task_when_required',
        'evidence_note': _EVIDENCE_NOTE,
        'channels': entries,
        'message': '\n'.join(message),
    }


def cdp_url():
    from .browser import CDP_URL
    return validate_cdp(CDP_URL)


def validate_cdp(value):
    try:
        u = urlsplit(value)
        valid = (u.scheme == 'http' and u.hostname in {'localhost', '127.0.0.1', '::1'}
                 and u.port and not u.username and not u.password and not u.query
                 and not u.fragment and u.path in ('', '/'))
    except (TypeError, ValueError):
        valid = False
    if not valid:
        raise ReachError(BAD_INPUT, 'CDP must be a loopback HTTP address with an explicit port')
    return value.rstrip('/')


def cdp_status():
    url = cdp_url()
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    try:
        with opener.open(url + '/json/list', timeout=2) as resp:
            tabs = json.loads(resp.read(1024 * 1024))
        found = isinstance(tabs, list) and any(
            isinstance(t, dict) and t.get('type') == 'page'
            and host_matches(t.get('url', ''), 'zhipin.com') for t in tabs)
        return {'endpoint': url, 'connected': isinstance(tabs, list), 'boss_tab_present': bool(found)}
    except (OSError, ValueError):
        return {'endpoint': url, 'connected': False, 'boss_tab_present': False}


def require_boss_cdp():
    from . import browser, session_reuse
    session_reuse.prepare("boss")
    if not cdp_status()['boss_tab_present']:
        browser.open_url('https://www.zhipin.com/web/geek/jobs')
    browser.touch()
    return browser.CDP_URL
```

- [ ] **Step 4: Render `write_error` through the same messages**

<!-- replace: agent_reach/runtime/manage.py -->
```python
        report["write_error"] = "安装报告未能保存；完整表格仍在 installation_report.markdown。"
```
```python
        report["write_error"] = message("report_write_error")
```

- [ ] **Step 5: Update the report assertions in `test_manage.py`**

<!-- replace: tests/test_manage.py -->
```python
    assert '安装失败：UPSTREAM_BROKEN' in report['markdown']
```
```python
    assert '(install failed: UPSTREAM_BROKEN)' in report['markdown']
```

<!-- replace: tests/test_manage.py -->
```python
    monkeypatch.setattr(onboarding, '_local_greeting', lambda: '早上好呀，想搜点什么？☀️')
```
```python
    monkeypatch.setattr(onboarding, '_local_greeting', lambda lang=None: 'Dobro jutro. Šta da potražimo? ☀️')
```

<!-- replace: tests/test_manage.py -->
```python
    assert text.startswith('早上好呀，想搜点什么？☀️\n')
    assert '| 平台 | 不登录可以查什么 | 需要登录后再试 |' in text
```
```python
    assert text.startswith('Dobro jutro. Šta da potražimo? ☀️\n')
    assert '| Platform | What works without a login | What to try after logging in |' in text
```

<!-- replace: tests/test_manage.py -->
```python
    assert '| 平台 | 不登录可以查什么 | 需要登录后再试 |' in result['installation_report']['markdown']
```
```python
    assert '| Platform | What works without a login | What to try after logging in |' in result['installation_report']['markdown']
```

- [ ] **Step 6: Run the tests and the gates**

Run: `.venv/bin/python -m pytest tests -q -p no:cacheprovider`, then ruff and mypy.
Expected: 812 passed (806 + 6), ruff and mypy clean.

- [ ] **Step 7: Commit**

```bash
git add agent_reach/runtime/onboarding.py agent_reach/runtime/manage.py tests/test_i18n.py tests/test_manage.py
git commit -m "feat: render the installation report in Serbian or English"
```

---

### Task 7: English messages in code

**Files:**
- Modify: `agent_reach/config.py`, `agent_reach/utils/paths.py`, `agent_reach/runtime/sessions.py`, `agent_reach/channels/web.py`, `agent_reach/runtime/public_web.py`, `agent_reach/channels/base.py`
- Modify: `tests/test_config.py` (6 matches), `tests/test_web_channel.py:279`
- Modify: `tests/test_i18n.py` (append)

- [ ] **Step 1: Write the failing guard**

<!-- append: tests/test_i18n.py -->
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

- [ ] **Step 2: Run it to verify it fails**

Run: `.venv/bin/python -m pytest tests/test_i18n.py -q -k code_outside`
Expected: 5 failures: `runtime/sessions.py`, `config.py`, `utils/paths.py`, `channels/web.py`, `channels/base.py`.

- [ ] **Step 3: Translate the messages**

`config.py`:

<!-- replace-all: agent_reach/config.py -->
```python
"配置文件"
```
```python
"config file"
```

<!-- replace-all: agent_reach/config.py -->
```python
"配置目录"
```
```python
"config directory"
```

<!-- replace: agent_reach/config.py -->
```python
            raise ConfigError("配置文件顶层必须是对象")
        if not all(isinstance(key, str) for key in loaded):
            raise ConfigError("配置文件的键必须是字符串")
```
```python
            raise ConfigError("The top level of the config file must be an object")
        if not all(isinstance(key, str) for key in loaded):
            raise ConfigError("Keys of the config file must be strings")
```

<!-- replace-all: agent_reach/config.py -->
```python
ConfigReadOnlyError("当前配置是只读的，不能保存")
```
```python
ConfigReadOnlyError("This config is read-only; it cannot be saved")
```

<!-- replace-all: agent_reach/config.py -->
```python
ConfigReadOnlyError("当前配置是只读的，不能修改")
```
```python
ConfigReadOnlyError("This config is read-only; it cannot be modified")
```

`utils/paths.py`:

<!-- replace: agent_reach/utils/paths.py -->
```python
def ensure_no_symlink_path(path: str | Path, label: str = "路径") -> Path:
```
```python
def ensure_no_symlink_path(path: str | Path, label: str = "path") -> Path:
```

<!-- replace: agent_reach/utils/paths.py -->
```python
            raise PrivatePathError(f"{label}不能经过符号链接：{current}")
```
```python
            raise PrivatePathError(f"{label} must not pass through a symlink: {current}")
```

<!-- replace-all: agent_reach/utils/paths.py -->
```python
"私密目录"
```
```python
"private directory"
```

<!-- replace-all: agent_reach/utils/paths.py -->
```python
"父目录"
```
```python
"parent directory"
```

<!-- replace-all: agent_reach/utils/paths.py -->
```python
"目标文件"
```
```python
"target file"
```

<!-- replace-all: agent_reach/utils/paths.py -->
```python
"读取路径"
```
```python
"read path"
```

<!-- replace: agent_reach/utils/paths.py -->
```python
            raise PrivatePathError(f"读取目标不是常规文件：{target}")
```
```python
            raise PrivatePathError(f"The read target is not a regular file: {target}")
```

<!-- replace-all: agent_reach/utils/paths.py -->
```python
raise PrivatePathError(f"读取目标超过大小上限：{target}")
```
```python
raise PrivatePathError(f"The read target exceeds the size limit: {target}")
```

`runtime/sessions.py`, `channels/web.py`, `runtime/public_web.py`, `channels/base.py`:

<!-- replace: agent_reach/runtime/sessions.py -->
```python
    ensure_no_symlink_path(root, "登录目录")
```
```python
    ensure_no_symlink_path(root, "login directory")
```

<!-- replace: agent_reach/channels/web.py -->
```python
        """通过 Jina Reader 读取网页，返回 Markdown 全文。"""
```
```python
        """Read the page through Jina Reader and return its Markdown body."""
```

<!-- replace: agent_reach/channels/web.py -->
```python
                "Jina Reader 返回了反爬验证页，未获取到目标内容；"
                "请改用站点专用工具或浏览器读取"
```
```python
                "Jina Reader returned an anti-bot verification page instead of the content; "
                "use the channel's site tool or the browser backend instead"
```

<!-- replace: agent_reach/runtime/public_web.py -->
```python
                "note": "公开网页结果；不保证站内排序、最新状态、全文或全部评论。需要站内数据时指定 --backend。"}
```
```python
                "note": "Public web results; site ranking, freshness, full text and complete "
                        "comments are not guaranteed. Pass --backend for in-site data."}
```

<!-- replace: agent_reach/channels/base.py -->
```python
    description: str = ""             # e.g. "YouTube 视频和字幕"
```
```python
    description: str = ""             # e.g. "YouTube videos and subtitles"
```

- [ ] **Step 4: Update the tests that matched the Chinese text**

<!-- replace-all: tests/test_config.py -->
```python
match="符号链接"
```
```python
match="symlink"
```

<!-- replace: tests/test_config.py -->
```python
match="配置目录"
```
```python
match="config directory"
```

<!-- replace: tests/test_config.py -->
```python
match="常规文件"
```
```python
match="regular file"
```

<!-- replace: tests/test_config.py -->
```python
match="大小上限"
```
```python
match="size limit"
```

<!-- replace: tests/test_web_channel.py -->
```python
        with pytest.raises(RuntimeError, match="反爬验证页"):
```
```python
        with pytest.raises(RuntimeError, match="anti-bot verification page"):
```

- [ ] **Step 5: Run the tests and the gates**

Run: `.venv/bin/python -m pytest tests -q -p no:cacheprovider`, then ruff and mypy.
Expected: 822 passed (812 + 10), ruff and mypy clean.

- [ ] **Step 6: Commit**

```bash
git add agent_reach/config.py agent_reach/utils/paths.py agent_reach/runtime/sessions.py agent_reach/channels/web.py agent_reach/runtime/public_web.py agent_reach/channels/base.py tests/test_config.py tests/test_web_channel.py tests/test_i18n.py
git commit -m "refactor: English messages in config, path, session and web code"
```

---

### Task 8: The dedicated browser gets an `en-US` locale

**Files:**
- Modify: `agent_reach/runtime/browser_watcher.py:89`
- Modify: `tests/test_browser.py:218`

- [ ] **Step 1: Write the failing assertion**

<!-- replace: tests/test_browser.py -->
```python
    assert kwargs["headless"] is True
    assert kwargs["extension_paths"] == [str(browser.extension_dir())]
```
```python
    assert kwargs["headless"] is True
    assert kwargs["locale"] == "en-US"
    assert kwargs["extension_paths"] == [str(browser.extension_dir())]
```

- [ ] **Step 2: Run it to verify it fails**

Run: `.venv/bin/python -m pytest tests/test_browser.py -q -k cloak_launcher`
Expected: FAIL, `assert 'zh-CN' == 'en-US'`.

- [ ] **Step 3: Change the locale**

<!-- replace: agent_reach/runtime/browser_watcher.py -->
```python
        str(browser.profile_dir()), headless=headless, locale="zh-CN",
```
```python
        str(browser.profile_dir()), headless=headless, locale="en-US",
```

- [ ] **Step 4: Run the tests and the gates**

Run the three gates. Expected: 822 passed, ruff and mypy clean.

- [ ] **Step 5: Commit**

```bash
git add agent_reach/runtime/browser_watcher.py tests/test_browser.py
git commit -m "fix: launch the dedicated browser with an en-US locale"
```

---

### Task 9: Documentation

**Files:**
- Modify: `README.md:256`, `docs/README_en.md:260`, `llms.txt:9`, `CLAUDE.md`, `CHANGELOG.md`
- Test: `tests/test_auth_guidance_policy.py` (existing; it scans these files)

- [ ] **Step 1: Tell users how the language is chosen**

<!-- replace: README.md -->
```markdown
Zahtevi: Python 3.10 ili noviji; macOS, Linux ili Windows.
```
```markdown
Zahtevi: Python 3.10 ili noviji; macOS, Linux ili Windows.

Izveštaj posle instalacije i uputstvo koje vaš agent dobija (skill) postoje na srpskom i engleskom. Podrazumevano prate jezik sistema: srpski za srpske sisteme, engleski za sve ostale. Jezik možete da odredite i promenljivom okruženja `AGENT_REACH_LANG=sr` ili `AGENT_REACH_LANG=en`.
```

<!-- replace-inline: docs/README_en.md -->
```markdown
About logins: some platforms reuse the logins already on your computer.
```
```markdown
The installation report and the skill your agent receives exist in Serbian and English. By default they follow the system language: Serbian on Serbian systems, English everywhere else. Set `AGENT_REACH_LANG=sr` or `AGENT_REACH_LANG=en` to choose.

About logins: some platforms reuse the logins already on your computer.
```

<!-- replace: llms.txt -->
```markdown
- `setup` turns on the default channels and places one copy of the skill at `~/.agents/skills/agent-reach/SKILL.md`, linked into the skill folders of other AIs found on the machine; `agent-reach skill link <skills-dir>` adds another AI.
```
```markdown
- `setup` turns on the default channels and places one copy of the skill at `~/.agents/skills/agent-reach/SKILL.md`, linked into the skill folders of other AIs found on the machine; `agent-reach skill link <skills-dir>` adds another AI.
- The installation report and the skill come in Serbian and English, chosen from the system locale (Serbian for `sr`, English otherwise); `AGENT_REACH_LANG=sr` or `=en` overrides. JSON output is always English.
```

- [ ] **Step 2: Record the language rule in `CLAUDE.md`**

<!-- replace: CLAUDE.md -->
```markdown
| `agent_reach/runtime/browser.py`, `tools.py`, `sessions.py`, `state.py` | Shared browser, external tool installs, per-channel login sessions, state ledger. |
```
```markdown
| `agent_reach/runtime/browser.py`, `tools.py`, `sessions.py`, `state.py` | Shared browser, external tool installs, per-channel login sessions, state ledger. |
| `agent_reach/runtime/i18n.py` | `ui_lang()` (Serbian or English, from `AGENT_REACH_LANG` or the locale) and `MESSAGES`, the short UI strings outside the report. |
```

<!-- replace: CLAUDE.md -->
```markdown
| `agent_reach/skill/` | The agent-facing `SKILL.md` (zh + en) that `agent-reach setup` places into agent skill directories. |
```
```markdown
| `agent_reach/skill/` | The agent-facing skill in two editions, `SKILL.md` (Serbian) and `SKILL_en.md`, that `agent-reach setup` places into agent skill directories; references are `name.md` and `name_en.md`. |
```

<!-- replace: CLAUDE.md -->
```markdown
6. Document it in `README.md` (Serbian, primary), `docs/README_en.md` and `llms.txt`;
   Serbian channels come first, global ones last.
```
```markdown
6. Document it in `README.md` (Serbian, primary), `docs/README_en.md` and `llms.txt`;
   Serbian channels come first, global ones last.
7. Add it to both editions of the report tables in `runtime/onboarding.py` (display name, public
   access, quick access) and to `skill/references/capabilities.md` and `capabilities_en.md`;
   `tests/test_i18n.py` fails until both are complete.
```

<!-- replace: CLAUDE.md -->
```markdown
- Code, identifiers, channel descriptions and commit subjects are English; README and user docs are
  Serbian-first with an English edition.
```
```markdown
- Text a user reads directly (installation report, skill, references) has a Serbian (primary) and an
  English edition; pick the language with `ui_lang()`, never by hand. JSON output, exceptions and
  log lines are English.
- Code, identifiers, channel descriptions and commit subjects are English; README and user docs are
  Serbian-first with an English edition.
```

- [ ] **Step 3: Add the changelog bullets**

<!-- replace-inline: CHANGELOG.md -->
```markdown
Srpski:

- Novi srpski kanali:
```
```markdown
Srpski:

- Izveštaj posle instalacije, uputstvo za agenta (skill) i prateći dokumenti su sada na srpskom i engleskom: srpski za srpske sisteme, engleski za ostale, a `AGENT_REACH_LANG` bira jezik. Srpski kanali dolaze prvi u listi kanala. Namenski pregledač koristi `en-US` locale.
- Novi srpski kanali:
```

<!-- replace-inline: CHANGELOG.md -->
```markdown
English:

- New Serbian channels:
```
```markdown
English:

- The installation report, the agent skill and its reference documents are now Serbian and English: Serbian on Serbian systems, English elsewhere, with `AGENT_REACH_LANG` as the override. Serbian channels now come first in the channel list. The dedicated browser uses an `en-US` locale.
- New Serbian channels:
```

- [ ] **Step 4: Run the gates**

Run the three gates. `tests/test_auth_guidance_policy.py` scans every file this task touched.
Expected: 822 passed, ruff and mypy clean.

- [ ] **Step 5: Commit**

```bash
git add README.md docs/README_en.md llms.txt CLAUDE.md CHANGELOG.md
git commit -m "docs: document the Serbian and English editions and the language rule"
```

---

## Final check

- [ ] **Step 1: Confirm the four success criteria of the spec**

Run: `.venv/bin/python -m pytest tests -q -p no:cacheprovider && .venv/bin/ruff check . && .venv/bin/mypy agent_reach`
Expected: 822 passed; ruff and mypy clean.

Run: `.venv/bin/python -m agent_reach.cli channels | head -c 400`
Expected: the first channels in the JSON are `news`, `factcheck`, `infostud`.

- [ ] **Step 2: Manual check in a throwaway HOME**

```bash
HOME=$(mktemp -d) LANG=sr_RS.UTF-8 AGENT_REACH_NO_UPDATE_CHECK=1 .venv/bin/python -m agent_reach.cli setup --text | head -5
HOME=$(mktemp -d) LANG=en_US.UTF-8 AGENT_REACH_NO_UPDATE_CHECK=1 .venv/bin/python -m agent_reach.cli setup --text | head -5
```
Expected: the first prints Serbian (a greeting, then `**Agent Reach 1.6.2: instalacija je završena.**` or `još jedan korak do kraja`, then a table headed `| Platforma | Šta radi bez prijave | Šta probati posle prijave |` with `Vesti` in the first row); the second prints the English edition of the same report with `News` in the first row. Nothing is written to the real `~/.agent-reach`, because `HOME` is temporary.

- [ ] **Step 3: Report to the user**

Report the gate results and the two `setup --text` outputs. Do not merge or push; the user decides when `feat/serbian-language-layer` merges into `main`.
