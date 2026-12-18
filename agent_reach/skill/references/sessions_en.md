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
