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
