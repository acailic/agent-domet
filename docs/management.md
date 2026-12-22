# AIvidi user guide

## Installation and language

Follow the [quick start](README_en.md#quick-start). Whether you're installing or upgrading, this one command is all you need.

The agent does the rest. Along the way you may be asked to:

- **Let it run commands**: if the agent says it can't run commands, turn on command execution in its settings.
- **Allow installing uv**: uv is a small tool that installs command-line programs; no admin password needed. The agent installs it first if it's missing and tells you.
- **Pick optional channels**: afterwards the agent shows a short receipt: how many default channels were installed, a few things to ask and how to check the status; the full capability table is there on request, along with what else you can add. Pick now, or later just say "add reddit"; one command sets it up.

The installation report and the skill your agent receives exist in Serbian and English. By default they follow the system language: Serbian on Serbian systems, English everywhere else. Set `AIVIDI_LANG=sr` or `AIVIDI_LANG=en` to choose. The skill is a file written by `aividi setup`, `update` and `skill link`, so a language set later applies the next time one of them runs.

About logins: some platforms reuse the logins already on your computer. Want a specific account instead, such as a secondary one? Just tell your agent. The agent never logs in for you and never asks for your password.

> ⚠️ The PyPI package named `agent-reach` is NOT this project. Don't install it from PyPI; use the GitHub URL in install.md.

---

The `agent-reach` command and `AGENT_REACH_LANG` still work. `AIVIDI_LANG` takes priority. The `startupfunds` channel accepts the old spelling `startutfunds`.

New installs use `~/.aividi/`. Existing installs keep using `~/.agent-reach/` for settings, sessions and tools. If both exist, `~/.aividi/` wins.

After a 1.6.x upgrade, `uv tool list` may show both packages. Removing the old uv tool can delete both launchers. Repeat the [forced install](install.md#update) to restore them.

## Management

Just tell your agent in plain words:

| You say | What it does |
|---|---|
| "How is AIvidi doing?" | tells you which channels work right now, and which worked before but broke since |
| "Add LinkedIn" / "Remove LinkedIn" | turns it on and installs what it needs / turns it off and clears its login and private tools |
| "My LinkedIn login expired" / "Switch accounts" / "Log out" | opens a login window where you sign in yourself / clears that site's login |
| "Upgrade AIvidi" | updates the program and every channel's tools in one go, and tells you anything left to do |
| "Uninstall AIvidi" | lists what would be removed first, and removes it once you confirm |
| "Let my other AI use it too" | gives that AI its own copy of the instructions |

When something goes wrong, your agent tells you which platform, why, and what to do next. Common problems: [troubleshooting.md](troubleshooting.md).

---

## Uninstall

Preview the list with `aividi uninstall --dry-run`. Run `aividi uninstall` to remove the listed data. For a uv installation, remove the program with `uv tool uninstall aividi`.
