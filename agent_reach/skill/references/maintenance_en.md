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
