---
name: agent-reach
description: >
  Read-only: search, read, comments, subtitles. Use when the
  user mentions or pastes a link from Serbian sources: N1, RTS, Danas, Nova, Vreme, RSE, BIRN
  (news); Raskrikavanje, Istinomer (fact-checks); Infostud, Startit, Joberty, HelloWorld.rs
  (jobs, salaries, reviews); Fond za inovacionu delatnost (startup funding); 4zida, CityExpert,
  nekretnine.rs (real estate); EPS (power outages); NBS (exchange rates); RHMZ (weather);
  data.gov.rs (open data); KupujemProdajem, PolovniAutomobili (classifieds); TikTok trends; or from X/Twitter, Reddit, YouTube (subtitles, transcripts), GitHub, Hacker News,
  InfoQ, OSV (package vulnerabilities), LinkedIn, Instagram, Facebook; or says "search, look up,
  read this" when your own search or fetch fails or misses the body; or wants to install, add or remove a platform, log in or out, check
  status, update or uninstall AIvidi. Never posts, comments, likes or messages; never logs
  in for the user or asks for passwords. Public content: prefer your own tools; Reach fills the
  gaps.
metadata:
  homepage: https://github.com/acailic/aividi
  version: "{{VERSION}}"
---

# AIvidi

One command for every platform: `aividi` (the old name `agent-reach` works the same). Read-only; prints one JSON object by default.

## Choosing a route

Use this local skill: say "using the aividi skill (channel X)" first (once invoked, these rules apply for the whole session), then route as follows:

- For public content, use your own search/read tools first (optionally `site:domain`). Check body text, comments and subtitles separately; when they are enough, answer directly without adding channels or logging in.
- Use Reach when your tools are unavailable, the result lacks what the user needs, or the user wants a site action a channel declares. Unsure of actions and params? Run `aividi channels`.
- An added channel (a default one, or one added with `add`) sends search/read straight to its site tool. For channels not added yet, search/read first try anonymous public web access; results mark it with `backend: public-web`. `--backend public-web` limits to public web; `--backend <backend>` picks a site tool.
- A platform name or link only identifies the source; it never triggers install or login by itself.
- Snippets, page shells, comment counts and subtitle track lists are not body text, comments or subtitles; say which you have. If the user skips login, still deliver the public results already gathered.

```bash
aividi channels                      # actions and params per channel
aividi <channel> <action> [args]     # e.g. aividi news search "inflacija" --limit 5
aividi read <url>                    # picks the channel from the URL
aividi briefing --city Beograd       # news, rates, weather and air (outages with --street)
```

## Results and errors

- `ok: true` → content in `items`; each has `title / url / author / published_at / text`, upstream data in `raw`.
- `ok: false` → branch on `error.code` and follow `error.hint`:

| error.code | What to do |
|---|---|
| `NEED_SETUP` | Missing dependency or key. Run `aividi add <channel>` as hinted; for a key, the user provides it, then `aividi configure <key>` |
| `NEED_LOGIN` | Keep existing results and tell the user login is needed; `aividi login <channel>` opens the browser and the user logs in themselves. Never log in for the user or ask for a password |
| `UPSTREAM_BROKEN` | This platform is temporarily not working; `message` is what was reported. Tell the user which platform is unavailable and roughly why, by platform name, without naming tools; run `aividi update` once, after the user agrees, only if the message points to an outdated tool; never retry in a loop |
| `TIMEOUT` | Check the failed stage and channel status (`aividi doctor --text`); do not retry or reopen windows in a loop |
| `RATE_LIMITED` | The platform rate-limited; Reach paused the channel. Wait `retry_after_seconds`; do not switch backends. When the limit is Exa's (the message starts with "Exa"), only searches through Exa are paused, in every channel, and the other actions (`latest`, `read`) keep working; search with your own tool |
| `PLATFORM_BLOCKED` | The platform wants verification (captcha/risk check). Stop; the user resolves it on the official page. Do not switch accounts or backends |
| `BUSY` | The browser stayed full for the 2-minute wait in line, or the user has a login window open. Retry later, or after the user says they are logged in; do not close the window or switch profiles |
| `NOT_FOUND` | Content does not exist; check the link or ID |
| `BAD_INPUT` | Wrong arguments; run `aividi channels` for usage |

On `PLATFORM_BLOCKED`, `RATE_LIMITED`, `NEED_LOGIN` or `BUSY`, stop this attempt; do not retry with other accounts, backends or browsers. A network failure or a failure on one machine does not mean "the platform requires login".

## Memory and the daily briefing

- Reach keeps no user profile. You remember the user's city, street (for `struja`), currencies and the topics they follow in your own memory, and only when the user agrees; when you do not know one, ask once. Pass those values as arguments.
- For "what is new" and repeated checks, add `--new` to any action: only items an earlier run of the same request (same channel, action and parameters, `--limit` aside) did not return come back. `meta.new` gives `first_run`, `new` and `seen_before`; the first run returns everything. An empty list with `ok: true` means nothing new.
- For a daily briefing, run `aividi briefing --city <place> --street <street> [--area beograd|novisad|kragujevac|nis|kraljevo] [--currency eur,usd] [--source <source>] [--news N] [--new]`. It returns news, the NBS rates, the forecast and air quality, and planned power outages in one answer. Each item has `raw.section` and `raw.action`, and `meta.sections` says for each part whether it worked and, if not, why. A failed part does not fail the briefing. With `--new`, news and outages show only what is new; rates and weather always show.

## Login and the dedicated browser

All browser channels share one dedicated browser (CloakBrowser preferred, falling back to installed Chrome). It runs headless by default, closes after 10 idle minutes and reopens on the next call. Calls may run in parallel, including from subagents: up to 2 per platform and 4 in total run at once, the rest wait in line, and two searches on the same platform start at least 10 seconds apart.

The first time a site is used, if the user's Chrome is connected to the OpenCLI extension, that site's login is copied once into the dedicated browser and reused afterwards; only that site is copied and the source browser is untouched. Only when the login has expired or there is no source to copy from does the user run `aividi login <channel>` and log in themselves. Refreshing, choosing a source and logging out are in [Sessions](references/sessions_en.md): read it when the user wants to log in, log out or switch accounts, or on `NEED_LOGIN`.

## Platform notes

- `cene search <product>` compares prices at Kliklak, Gigatron, Tehnomanija and KupujemProdajem and returns links; it never buys or fills a cart. Gigatron and Tehnomanija prices (`raw.price_from: search-index`) can be out of date: say so. A shop that did not answer is in `meta.warnings`.
- Startit has few remote listings: when there are none, `latest --rad remote` returns `NOT_FOUND`; for remote jobs use `joberty --location "Remote (Serbia)"`.
- `poslodavac reviews <company>` merges reviews from HelloWorld.rs and Joberty (`--source` keeps one site); `search` finds a company under the name the site uses, and `read` reads a company page. Ratings are each site's own scale; these are employee and candidate opinions, not official data. Without a login Joberty gives only the two newest reviews of each type.
- `factcheck`: articles on `istinomer.rs` go through the web route because the domain sits behind Cloudflare; `istinomer.org` serves HTML directly.
- `helloworld wage` returns the statistics of one role in EUR, as the site publishes them; send the slug as on the site (`senior-backend-developer`).
- `nekretnine`: `latest` and `watch` cover 4zida only; CityExpert and nekretnine.rs are covered by `search` and `read`.
- `struja`: EPS planned outages only, today to +3 days, for five areas (Belgrade, Novi Sad, Kragujevac, Niš, Kraljevo); unplanned faults are not covered. `search` takes a street, settlement or municipality, in Latin or Cyrillic.
- `kurs`: official NBS rates (middle, foreign-currency, cash) for any day up to today; on weekends and holidays the last list applies, and `raw.date` says which. `convert 100 EUR` uses the middle rate; bank and exchange-office rates are not included.
- `vreme`: `forecast` and `air` take a place in Latin, Cyrillic or as `lat,lon` (Serbia is searched first); they are Open-Meteo model data, not RHMZ station readings. `warnings` returns active RHMZ warnings (yellow and up by default) by region (Banat, Bačka, Beograd, Srem, Šumadija…), not by town; with none it returns `NOT_FOUND`.
- `opendata`: data.gov.rs indexes Cyrillic, so a Latin query also runs in Cyrillic; a query without diacritics (`budzet`) finds little, so write `budžet` or `буџет`. `read` returns the dataset description and resource links (CSV, XLSX, JSON); open a file with your own tools.
- `hackernews`: `search` finds stories (default), comments, Show HN or Ask HN, by relevance or `--sort date`; `top` is the current front page; `read` returns the story, then its comments in order (depth in `raw.depth`, up to 200).
- `infoq`: `latest` returns the newest articles (about 15 in the feed), and `--topic Java` filters the free-form tags by substring; `read` reads one article. There is no search; robots.txt asks for a 3 second pause between requests, so do not read many articles in a row.
- `packagehealth vulns <package> [--version X] [--ecosystem npm]`: OSV advisories with the versions that fix them (`raw.fixed`); the default ecosystem is PyPI. An empty result means OSV knows no advisory or the name is wrong, so never present it as proof that a package is safe.
- `infostud search`: the site matches the whole ad text and sorts by date; Reach puts ads with the query in the title first, and `raw.match.title` 0 means the query appears only somewhere in the ad text.
- `kupujemprodajem` and `polovniautomobili` are experimental: the sites sit behind Cloudflare, so `UPSTREAM_BROKEN` and `PLATFORM_BLOCKED` are possible.
- `github code <text> [--lang Python] [--repo owner/repo]`: searches text in files; it needs a login (gh or a token) and allows 10 requests per minute, so do not retry in a loop. `raw.repository` and `raw.path` say where the hit is, and `text` holds the fragments.
- What each platform offers publicly and what Reach adds is in [Capability scope](references/capabilities_en.md): read it when the user asks "what can it get / is it complete" or you need to judge completeness.

## Channels

{{CHANNEL_TABLE}}

`default` channels are installed by default and can be removed; updates never add a removed one back. The `login` column is the authentication entry point, not a prerequisite for public content.

## After installation

After `aividi setup` (and after `aividi update` when it returns `installation_report`), show `result.installation_report.summary` to the user as is; when it is missing, show `result.installation_report.markdown`. No additions, removals, reordering, extra greeting or tables. The program generates it. Show the full table (`result.installation_report.markdown`, also saved at `installation_report.path`) only when the user asks for details.

## When the user wants to manage AIvidi

| User says | You run |
|---|---|
| Add a platform | `aividi add <channel>`; dependencies install automatically. Tell the user only what they must do (log in or provide a key) |
| Remove a platform | `aividi remove <channel>` |
| Log in / login expired | `aividi login <channel>`; the user logs in themselves in the window that opens |
| Log out | `aividi logout <channel>` |
| Status / what works | `aividi doctor --text`; for a live test `aividi check <channel> --text` |
| Upgrade / update | `aividi update` |
| Uninstall | show `aividi uninstall --dry-run` first, then `aividi uninstall` once they confirm |
| Another AI should use it | `aividi skill link <that AI's skills folder>`; `aividi skill` shows where it is placed now |
| An AI should not get it user-wide (e.g. registered per project) | `aividi skill unlink <that AI's skills folder>`; setup and update no longer put it back |

Troubleshooting, browser maintenance and uninstall details are in [Maintenance](references/maintenance_en.md): read it when an update fails, the browser will not start, or the user wants to uninstall.

## When there is a new version

Any result with `meta.update` means a newer version exists. Mention it once per conversation, in the user's language and plain words:

1. AIvidi has a new version (`meta.update.latest`).
2. What changed: 1 to 3 short points from `meta.update.notes`.
3. Ask whether to update; run `aividi update` only after the user agrees.

## Red lines

- Read only. Never post, comment, like or message.
- Never log in for the user; never ask for or print passwords, cookies or other credentials.
- Ordinary queries never change dependencies or update automatically.
