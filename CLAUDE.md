# Agent Reach (agent-domet)

Serbian-first fork of Panniantong/agent-reach. One read-only CLI, `agent-reach <channel> <action> [args]`,
that prints exactly one JSON object per command so an AI agent never parses free text.

## Tech stack
- Python >= 3.10; runtime deps are `requests`, `loguru`, `pyyaml`, `yt-dlp[default]` (`pyproject.toml`).
- Build backend hatchling. Dev tools: `pytest`, `ruff` (rules E, F, I; line length 100), `mypy` (3.10 target, `tests/` excluded).
- Web search goes through Exa's hosted MCP (`_EXA_MCP` in `agent_reach/channels/web.py`); page reading through Jina Reader (`r.jina.ai`).
- Optional keys via `agent-reach configure <key>`: `groq-key`, `openai-key`, `github-token`, `proxy`, `browser-port`.

## Commands
- Install editable with dev tools: `pip install -c constraints.txt -e ".[dev]"`
- Tests: `pytest tests -q` — offline unit tests. CI runs them on Python 3.10–3.13 (Ubuntu) and 3.13 (macOS).
- Lint: `ruff check .`
- Types: `mypy agent_reach` — a CI gate, keep it clean.
- Clean-environment integration test: `./test.sh`

## Layout
| Path | Purpose |
|---|---|
| `agent_reach/cli.py` | Console entry point (`agent-reach`); UTF-8 console fix and logging, then `runtime.cli.main(argv)`. |
| `agent_reach/runtime/cli.py` | Command routing: `channels`, `read`, `check`, `doctor`, `skill`, `login`/`logout`/`browser`, management, `<channel> <action>`. |
| `agent_reach/runtime/dispatch.py` | `run_action()`: validates params, tries backends in order, public-web first/fallback, cooldowns and backend pauses. |
| `agent_reach/runtime/result.py` | The JSON envelope, `ReachError`, error codes, `FINAL_CODES`, `make_item()`. |
| `agent_reach/runtime/manage.py` | `setup`/`add`/`remove`/`doctor`/`update`/`configure`, skill placement, saved state. |
| `agent_reach/runtime/browser.py`, `tools.py`, `sessions.py`, `state.py` | Shared browser, external tool installs, per-channel login sessions, state ledger. |
| `agent_reach/runtime/i18n.py` | `ui_lang()` (Serbian or English, from `AGENT_REACH_LANG` or the locale) and `MESSAGES`, the short UI strings outside the report. |
| `agent_reach/channels/` | One module per platform; `base.py` defines `Channel`, `Action`, `Param`; `ALL_CHANNELS` in `__init__.py` is the registry. |
| `agent_reach/backends/` | Adapters for external tools (OpenCLI, CloakBrowser). |
| `agent_reach/skill/` | The agent-facing skill in two editions, `SKILL.md` (Serbian) and `SKILL_en.md`, that `agent-reach setup` places into agent skill directories; references are `name.md` and `name_en.md`. |
| `tests/` | Offline unit tests, `test_<channel>_channel.py` per channel. |

## Adding or changing a channel
1. Create `agent_reach/channels/<name>.py` with a `Channel` subclass: `name`, English `description`, `level`, `actions`.
   - `level`: `"default"` works right after install, `"optional"` needs `agent-reach add`,
     `"experimental"` means the site actively blocks automation.
2. Each `Action(name, help, params, backends, live_test=...)` points at a method `_<action>` that takes
   keyword-only params plus `timeout` and returns a list of `make_item(...)`.
3. Fail with `raise ReachError(CODE, "message")` using the codes in `runtime/result.py`; never surface raw HTML or tracebacks.
4. Register it in `agent_reach/channels/__init__.py` (import + `ALL_CHANNELS`).
5. Add `tests/test_<name>_channel.py`: stub the network (`patch.object(module, "_fetch", ...)`, `web._exa_call`)
   with inline HTML/RSS fixtures; cover `can_handle()` and the dispatcher envelope.
6. Document it in `docs/kanali.md` (Serbian, primary), `docs/channels_en.md` and `llms.txt`, and add it to the
   overview table in `README.md` and `docs/README_en.md`;
   Serbian channels come first, global ones last.
7. Add it to both editions of the report tables in `runtime/onboarding.py` (display name, public
   access, quick access) and to `skill/references/capabilities.md` and `capabilities_en.md`;
   `tests/test_i18n.py` fails until both are complete.

## Conventions
- Output contract: `{schema_version, ok, channel, action, backend, items, meta, error}`; exit code is 0 iff `ok`.
  Agents branch on `ok` and `error.code`.
- Read-only by design: no posting, commenting, liking or logging in on the user's behalf; never ask for passwords.
- URLs: validate with `agent_reach/utils/url.py` (`normalize_public_http_url`, `host_matches`); public http(s) only.
- Text a user reads directly (installation report, skill, references) has a Serbian (primary) and an
  English edition; pick the language with `ui_lang()`, never by hand. Messages in JSON output,
  exceptions and log lines are English; the report text in the setup result
  (`installation_report.markdown`, `write_error`) follows the UI language.
- Code, identifiers, channel descriptions and commit subjects are English; README and user docs are
  Serbian-first with an English edition.
- Commits follow Conventional Commits (`feat:`, `fix:`, `docs:`, `refactor:`), usually without a scope.

## Upstream merges

- A conflict in a file this fork deleted (douyin and the Chinese channels) is resolved by keeping
  the deletion.
- Upstream changes that only concern a removed channel are dropped: its module, its rows in
  `runtime/onboarding.py`, the skill references and the docs.
- Upstream changes to shared code are kept, and the three gates decide.
