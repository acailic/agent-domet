# Serbian localization: language layer and removal of the Chinese channels

**Date:** 2026-12-18
**Status:** phase 1 and phase 2 implemented on `feat/serbian-language-layer` and on `feat/remove-chinese-channels` stacked on it, and merged into `main` on the user's word on 2026-12-18
**Scope:** `agent-domet` (the Serbian-first fork of Panniantong/Agent-Reach)

## Problem

The fork is Serbian-first at the channel level (11 Serbian channels), but everything
around the channels is still Chinese:

- The installation report, its greeting, status labels and capability tables are Chinese
  (`agent_reach/runtime/onboarding.py`). So are two console lines in `runtime/cli.py`
  (`setup --text`), the `write_error` line in `runtime/manage.py`, and exception messages in
  `config.py`, `utils/paths.py`, `channels/web.py` and `runtime/public_web.py`.
- The agent-facing skill is chosen by `_skill_lang()` in `runtime/manage.py`: English when a
  locale variable starts with `en`, Chinese for everything else. A Serbian locale
  (`sr_RS.UTF-8`) therefore gets the Chinese `SKILL.md`. Neither edition's `description`,
  which is what an agent matches on, mentions any Serbian channel. The three reference
  documents are Chinese only, and `capabilities.md` lists no Serbian channel.
- Six Chinese channels are still registered: `bilibili` and `v2ex` at level `default`,
  plus `xiaohongshu`, `boss`, `xueqiu` and `xiaoyuzhou`. They appear in
  `agent-reach channels`, `doctor`, the skill table and the installation report.
- `ALL_CHANNELS` lists Serbian channels after the global ones, although README and
  CLAUDE.md say Serbian channels come first.
- The dedicated browser is launched with `locale="zh-CN"` (`runtime/browser_watcher.py`).

## Goals

1. A user on a Serbian locale reads the installation report and gets the skill in Serbian;
   every other locale gets English. Chinese is never selected.
2. An agent recognises from the skill `description` that Serbian requests and links are
   covered.
3. No Chinese channel is registered, and no Chinese-only tool or backend ships.
4. Serbian channels come first everywhere the registry order is shown.

## Non-goals

- Renaming the package, the `agent-reach` command or the skill.
- New channels (TikTok, more news portals, exchange rates): separate specs.
- Any change to channel behaviour or to the JSON output contract, apart from translating
   Chinese message strings to English.
- A version bump or a release. Installation tracks `main`.

## Language rule

This one rule decides every string in the project:

| Where the string ends up | Language |
|---|---|
| Shown to the user directly: installation report (its Markdown and its `write_error` line), skill, reference documents | Serbian (primary) and English |
| JSON output (`error.message`, `error.hint`, `meta.note`), exceptions, log lines | English |
| Code, identifiers, commit subjects | English (unchanged) |

Serbian and English are both complete editions of the same content. The project convention
"Serbian-first with an English edition" now applies to runtime text, not only to the README.

## Phase 1: language layer

Phase 1 leaves the tree consistent on its own: every registered channel is still described
in both editions.

### Language selection: `runtime/i18n.py`

A new small module so that `manage.py`, `onboarding.py` and `cli.py` can import it without
import cycles. It holds `ui_lang()` and `MESSAGES`.

`ui_lang() -> str` returns `"sr"` or `"en"`:

1. `AGENT_REACH_LANG`, then `LC_ALL`, `LC_MESSAGES`, then `LANG`: the first of the four that
   is set and starts with `sr` gives `"sr"`; the first that starts with `en` gives `"en"`.
   A variable with any other value is skipped.
2. If none names a supported language: `"en"`.

It replaces `_skill_lang()` in `manage.py`, which is deleted.

`MESSAGES` is a dict of message id to `{"sr": ..., "en": ...}` for the short UI strings that
live outside the report: the two `setup --text` console lines (`cli.py`, "setup incomplete"
and "full report saved"), the skill table's Reddit login label (`manage.py`, today a `zh`/`en`
ternary) and any future one-liner. `message(id, lang=None)` returns the string.

### Skill: `agent_reach/skill/`

| File | Today | After phase 1 |
|---|---|---|
| `SKILL.md` | Chinese edition | Serbian edition |
| `SKILL_en.md` | English edition | English edition, updated |

`SKILL.md` is written from `SKILL_en.md`, which is complete and parallel. Both editions get
the same three changes:

- **`description`** lists the Serbian sources so an agent can match on them: news (N1 Info,
  RTS, Danas, Nova.rs, Vreme, RSE, BIRN), fact-checking (Raskrikavanje, Istinomer), jobs and
  salaries (Infostud, Startit, Joberty, HelloWorld.rs), startup funding (Fond za inovacionu
  delatnost), real estate (4zida.rs, CityExpert, nekretnine.rs), classifieds
  (KupujemProdajem, PolovniAutomobili), the TikTok trending-songs chart, followed by the
  global platforms already listed. Site names are the same in both editions; the verbs are
  in the edition's language. Each description stays under 1024 characters, the limit of the
  Agent Skills frontmatter.
- **The MCP-first routing (steps 1 and 2 of "Choosing a route") is removed.** This fork
  ships no MCP server, and the upstream hosted MCP does not know the Serbian channels.
  The remaining step becomes the route.
- **Platform notes** carry the notes the README gives per channel: Startit has few remote
  listings, `factcheck` reads `istinomer.rs` through the web route, `helloworld wage`
  returns the site's EUR figures, `latest` and `watch` cover 4zida only, and
  `kupujemprodajem` and `polovniautomobili` are experimental behind Cloudflare. The
  Xiaohongshu and Boss Zhipin notes stay as one-liners until phase 2 removes the channels.

Also in both editions: the command example uses a Serbian channel
(`agent-reach news search "inflacija" --limit 5`), and `metadata.homepage` points to
`https://github.com/acailic/agent-domet`.

`render_skill(lang=None)` in `manage.py` keeps its signature and picks `SKILL.md` for `sr`
and `SKILL_en.md` for `en`.

### Reference documents: `agent_reach/skill/references/`

The installer copies the reference files one by one with `iterdir()` and `read_text()`
(`manage.py`, `place_skill`), so the directory stays flat. The existing `SKILL_en.md` /
`README_en.md` naming is reused:

| Serbian (primary) | English |
|---|---|
| `capabilities.md` | `capabilities_en.md` |
| `sessions.md` | `sessions_en.md` |
| `maintenance.md` | `maintenance_en.md` |

- `capabilities.md` / `capabilities_en.md` are rewritten: one row per registered channel in
  registry order, "what is reachable publicly" and "what Reach adds, and its limits". The
  wording comes from the channel sections of `README.md` and `docs/README_en.md`.
- `sessions.md` and `maintenance.md` are translated. Their Chinese-platform lines are
  translated faithfully in phase 1 and removed in phase 2.
- `SKILL_en.md` links to the `_en` files; `SKILL.md` links to the others.

### Runtime strings

`runtime/onboarding.py`:

- `installation_report(result, lang=None)`: greeting, legend, status labels, upgrade lines
  and footer come from per-language tables. `lang` defaults to `ui_lang()`. The report's
  `write_error` line (`manage.py`) is rendered in the same language as the report, because
  `setup --text` prints it under the report.
- The per-channel tables (`_DISPLAY_NAMES`, `_QUICK_ACCESS`, `_PUBLIC_ACCESS`,
  `_CAPABILITY_LIMITS`) become `{"sr": {...}, "en": {...}}`. Every registered channel gets an
  entry in the first three; `_CAPABILITY_LIMITS` has an entry only where a real limit exists,
  as today. The Serbian entries are written from the README channel sections. Chinese channel
  entries are translated in phase 1 and deleted in phase 2.
- `capability_summary()` fills the setup **JSON**, so its text is always English: the default
  public-access line, the policy message, the authentication note and the evidence note become
  English constants, and the per-channel values always read from the `en` table.

English, no language switch:

- `config.py` (11 messages), `utils/paths.py` (15 messages and default labels),
  `runtime/sessions.py` (the `clear_session` label), `channels/web.py` (the Jina anti-bot
  message and a docstring), `runtime/public_web.py` (the `meta.access.note`).
- `channels/base.py`: the `description` comment example.

Kept as they are: the regular expressions in `runtime/public_web.py` and
`backends/opencli.py` that detect Chinese-language login walls and captchas. They match page
content, not UI text.

`runtime/browser_watcher.py`: `locale="zh-CN"` becomes `locale="en-US"`. The fork's users do
not read Chinese, and the `zh-CN` locale is why upstream needs a workaround for Chinese
LinkedIn pages (commit `6e9b8b3`). The workaround in `backends/opencli.py` is not touched.

### Registry order: `channels/__init__.py`

`ALL_CHANNELS` is reordered to:

1. Serbian, level `default`, in README order: `news`, `factcheck`, `infostud`, `startit`,
   `joberty`, `helloworld`, `startutfunds`, `nekretnine`.
2. Serbian, `experimental`: `kupujemprodajem`, `polovniautomobili`, `tiktokcharts`.
3. Global, `default`: `github`, `youtube`, `web`.
4. Global, `optional`: `reddit`, `linkedin`.
5. Global, `experimental`: `twitter`, `facebook`, `instagram`.
6. The Chinese channels, last, until phase 2 deletes them.

The order is display order: `agent-reach channels`, the skill table, `doctor`, the
installation report. It does not change which channel `read <url>` picks, because `web` is
the fallback for every URL and the hosts of the Serbian and the global channels do not
overlap.

### Phase 1 tests

New `tests/test_i18n.py`:

- `ui_lang()`: `AGENT_REACH_LANG` wins over the locale variables; a `sr` locale gives `sr`;
  `en`, `zh` and an unset locale give `en`; an unsupported value in one variable falls
  through to the next.
- `render_skill("sr")` and `render_skill("en")` contain no CJK characters and the table
  starts with the Serbian default channels.
- No file under `agent_reach/skill/` contains CJK characters.
- The installation report renders in Serbian and in English, with the Serbian display names.
- Invariants: `MESSAGES` and each per-channel table have identical keys for `sr` and `en`;
  every channel key in a per-channel table is a registered channel.

Updated tests, intent unchanged:

- `tests/test_manage.py`: the report assertions (lines 572 to 607), the `("zh", "en")`
  language parametrization of `render_skill` (line 640) and the two MCP assertions of
  `test_skill_lists_every_channel_and_has_no_placeholders` (lines 645 and 646).
- `tests/test_config.py`: the six `ConfigSecurityError` message matches (the text comes from
  `utils/paths.py`).
- `tests/test_web_channel.py`: the Jina anti-bot message match (line 279).
- `tests/conftest.py`: an autouse fixture sets `AGENT_REACH_LANG=en`, so that tests assert
  English text whatever locale the machine runs. Tests for Serbian set the variable themselves.

Chinese strings that are data stay: the detector fixtures in `test_auth_guidance_policy.py`
and `test_search_harness.py`, and the Shenzhen location in `test_public_first.py`.

A test pins `locale="en-US"` in `_launch_cloak`.

### Phase 1 documentation

- `README.md`, `docs/README_en.md`, `llms.txt`: one short passage saying that the
  installation report and the skill exist in Serbian and English, and that
  `AGENT_REACH_LANG=sr` or `=en` overrides the automatic choice.
- `CLAUDE.md`: the language rule in Conventions; the skill row of the Layout table says
  "sr + en"; the reference file naming.
- `CHANGELOG.md`: one bullet under "Srpski:" and one under "English:" in
  "[Unreleased] — Serbian fork".

## Phase 2: remove the Chinese channels

### Deleted

| Path | Why |
|---|---|
| `agent_reach/channels/{bilibili,boss,xueqiu,xiaohongshu,xiaoyuzhou,v2ex}.py` | the channels |
| `agent_reach/backends/boss_native.py` | used only by `boss` |
| `agent_reach/scripts/transcribe_xiaoyuzhou.sh` | orphaned podcast script; nothing calls it |
| `agent_reach/runtime/no_browser_cookies/` | stands in for `browser-cookie3` on `bili-cli`'s `PYTHONPATH` only |
| `tests/test_bilibili_login.py`, `test_boss_channel.py`, `test_v2ex_channel.py`, `test_xiaohongshu_comments.py`, `test_xiaohongshu_read.py`, `test_xueqiu_channel.py` | the channels' tests |

### Edited

- `channels/__init__.py`: the six imports and entries.
- `backends/__init__.py`: the docstring.
- `runtime/tools.py`: `bili-cli` and `boss-agent-cli` leave `TOOLS`. `cloakbrowser` is then
  the only pip tool.
- `runtime/onboarding.py`: `cdp_url`, `validate_cdp`, `cdp_status` and `require_boss_cdp`
  are deleted (only `boss` calls them); the Chinese entries of the per-channel tables go.
- `runtime/sessions.py`: the `bili-cli` branches of `session_env` and `has_login_state`.
- `runtime/dispatch.py` and `runtime/manage.py`: `"boss-agent-cli"` leaves the two
  browser-backend sets.
- `runtime/manage.py`: `_LEGACY_KEYS` loses `xueqiu_cookie` and `xhs_cookie`;
  `_LEGACY_COMMANDS` loses `xhs`, `opencli`, `bili` and `boss`. `migrate()` turns these into
  `suggested_channels`, which must not name a channel that no longer exists.
- `runtime/state.py`, `runtime/legacy.py`, `runtime/cli.py`: docstring and usage examples
  name channels that stay.
- `SKILL.md`, `SKILL_en.md`, `capabilities.md`, `capabilities_en.md`: the lines and rows of
  the six channels.

### Existing installs

No migration code. `agent-reach update` already runs `sync()`, which drops saved channels
this version does not register and reports each one to the user, then calls `tools.prune()`,
which removes a private tool that no added channel needs and tolerates names that are no
longer in `TOOLS`. A test locks this in.

### Phase 2 tests

- The 15 remaining test files that name a Chinese channel change their example, keeping
  each test's intent: `cloakbrowser` for the pip tool, `reddit` for the browser-login site
  and the OpenCLI cookie export, `github` or `web` for a channel without login.
- New: none of the six names is in `ALL_CHANNELS` or resolved by `get_channel`; `sync()` on
  a saved state that contains `bilibili` and a private `bili-cli` drops the channel and
  removes the tool; `migrate()` never suggests a channel that is not registered.
- The no-CJK guard extends from `skill/` to every `.py`, `.md` and `.sh` file under
  `agent_reach/`, with an allowlist of exactly `runtime/public_web.py` and
  `backends/opencli.py`.

### Phase 2 documentation

`README.md`, `docs/README_en.md`, `llms.txt`, `docs/troubleshooting.md`,
`docs/cloakbrowser.md`, `scripts/accept-search.py` and `scripts/record_release_acceptance.py`
lose their v2ex, bilibili, boss and bili-cli lines. `CHANGELOG.md` gets its two bullets.
The wheel check in `.github/workflows/pytest.yml` asserted two of the deleted files and
`.github/release-acceptance.json` still listed their actions; both lose them, and
`record_release_acceptance.py` carries a waiver over only for an action this release has.

## Deliberately untouched

- The Chinese-LinkedIn-page workaround in `backends/opencli.py`.
- The login-wall and captcha regular expressions.
- The native-login layer: `runtime/sessions.py`, the `--sync` path of `login`, and the
  `session`, `login_argv`, `logout_keys` and `needs_key` attributes of `Channel`. After
  phase 2 no channel uses them; whether to delete the layer is a separate decision.
- `docs/plans/` and the upstream part of `CHANGELOG.md`: history.
- The text output of `agent-reach channels`, `doctor --text` and `check --text`: it is read
  by agents and stays English.

## Rollout and upstream policy

- One spec, two plans, two branches: `feat/remove-chinese-channels` starts from
  `feat/serbian-language-layer` and stays stacked on it. Each merges into `main`, phase 1
  first, and only on the user's word.
- Before plan 1: the douyin removal that is now uncommitted becomes its own commit
  (`feat: remove the douyin channel`), once the gates pass with it. This happens only on
  the user's word.
- Step 0 of plan 1: a `.venv` with `pip install -c constraints.txt -e ".[dev]"` and a recorded
  baseline. Recorded on 2026-12-18 with the uncommitted douyin removal in the tree:
  780 tests passed, `ruff check .` and `mypy agent_reach` clean.
- `CLAUDE.md` gets a short "Upstream merges" section: a conflict in a file this fork
  deleted is resolved by keeping the deletion; upstream changes for removed channels are
  dropped; upstream changes to shared code are kept.

## Verification

Gates for each phase, all green before its merge:

```bash
pytest tests -q
ruff check .
mypy agent_reach
```

Manual check after phase 1, in a throwaway `HOME` the way `test.sh` does it so that nothing
is written into the real `~/.agent-reach`: `LANG=sr_RS.UTF-8 agent-reach setup --text` prints
the Serbian report with Serbian channels first; `LANG=en_US.UTF-8` prints English.

## Success criteria

1. No Chinese text reaches a user or an agent: report, skill, references, console lines and
   JSON messages contain none, except the two detector modules.
2. `agent-reach channels` lists Serbian channels first and no Chinese channel.
3. A Serbian locale gets the Serbian report and skill; every other locale gets English.
4. Both phases pass all three gates.
