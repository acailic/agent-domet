# Capability scope

Read this when the user asks "what can it get" or "is the result complete", or when you need to judge how complete a result is. The table lists declared capabilities, not a guarantee that every network, account and piece of content has been read.

## Three levels

- **Public route the agent can try**: the agent's own web tool, a native tool or a public interface may already cover the task; it asks for no browser installation and no login. Answer by the evidence that was actually obtained.
- **What Reach adds**: the actions the current release declares, see `aividi channels`. When setup is needed, the session saved in the dedicated browser is used first; the user logs in themselves only when the chosen path really requires it.
- **Verified on this machine**: only actions that recently passed a local live test; installation, a saved session and network reachability are not the same as a working action.

## Channels in this release

| Channel | Public route the agent can try | What Reach adds, and where the limit is |
|---|---|---|
| news | RSS feeds and article pages are public | `latest`/`search`/`read`; `search` goes through Exa scoped to the listed domains, so it is not a search of all Serbian media |
| factcheck | The RSS feeds of Raskrikavanje and Istinomer are public | `latest`/`search`/`read`; articles on `istinomer.rs` go through the web route |
| infostud | Listing pages are public HTML | `search`/`read`: title, company, location, salary in RSD, deadline; `search` puts ads with the query in the title first (`raw.match.title`), because the site matches the whole text and sorts by date |
| startit | Listing pages are public HTML | `latest`/`search`/`read`; remote listings are rare, `NOT_FOUND` when there are none |
| poslodavac | HelloWorld.rs company pages are public HTML and Joberty has a public JSON API | `reviews` (employee reviews and interview experiences, from both sites or `--source`), company `search`, `read` of a company page; a rating is the site's own scale, and without a login Joberty gives only the two newest reviews of each type |
| joberty | The public JSON API at `backend.joberty.com` | `search`/`latest`/`read`, with location, field, seniority and listing-age filters |
| helloworld | Job and salary pages are public | `search`/`latest`/`read`/`wage`; `wage` gives one role's statistics in EUR |
| startutfunds | The Innovation Fund program pages are public | `programs`/`search`/`read`; private VC funds have no public database |
| nekretnine | The 4zida newest-listings sitemap is public | `search`/`latest`/`read`/`watch`; `latest` and `watch` cover 4zida only |
| struja | EPS Distribucija publishes the planned outages as public HTML tables | `latest`/`search` by area, day and street (Latin or Cyrillic); planned outages only, today to +3 days, five areas; no unplanned faults |
| kurs | The NBS exchange-rate list is public, with a CSV download for every day | `rates`/`convert` for any day up to today (on weekends the last list applies); official NBS rates only, no bank or exchange-office rates |
| vreme | Open-Meteo and Meteoalarm are public JSON without keys | `forecast`/`air` for any place (Latin, Cyrillic or `lat,lon`), `warnings` for the eleven RHMZ regions; forecast and air are model data, not station readings; Open-Meteo is free for non-commercial use only |
| praznici | Computed offline from the holiday law and the school-calendar rulebooks | `list`/`next`/`day`/`bridges`/`school`: non-working days (with the Sunday rule), long weekends, school holidays for Serbia and Vojvodina, Orthodox feasts; school holidays for 2026/2027 only, Islamic and Jewish holidays for 2026–2027 |
| sport | TheSportsDB's documented free key, 30 requests a minute | `team` (latest result and next fixture: zvezda, partizan, srbija or any club, football and basketball) and `table` (SuperLiga, EuroLeague); no live scores and no tennis |
| opendata | The data.gov.rs uData API is public JSON without a key | `search` (a Latin query also runs in Cyrillic) and `read` (the dataset description and resource links: CSV, XLSX, JSON); it does not open the files |
| kupujemprodajem | Search pages carry public SSR JSON | `search`/`read`; experimental: Cloudflare, and a robots.txt that restricts AI crawlers |
| polovniautomobili | Listing pages are public | `search`/`read`; experimental: pages go through Jina Reader because of Cloudflare |
| cene | Kliklak's catalog is public; Gigatron and Tehnomanija forbid site search (robots.txt) and use Cloudflare, so their prices come from Exa's search index | `search`: prices from Kliklak, Gigatron, Tehnomanija and KupujemProdajem, cheapest first, EUR converted at the NBS rate; experimental, compare only, never buys; eponuda is not covered |
| tiktokcharts | Tokchart's free worldwide top 10 is public | `top`: songs only, worldwide top 10, daily |
| github | Public repositories, README, issues and PRs | repository search, repository/issue/PR reads with returned comments; private access is judged separately; `code` searches text in files, needs a login (gh or a token) and allows 10 requests per minute |
| youtube | Search, title, description; a native tool may get some comments and subtitle text | `search`/`read`/`subtitle`/`transcribe`; no unified `comments` action; a track list is not subtitle text, and without subtitles transcription depends on the tool |
| web | The agent has its own search and page reading | Reach `search`/`read` is the anonymous fallback; snippets, page shells and verification pages are not full text |
| hackernews | The Algolia HN Search API is public JSON without a key | `search` (stories, comments, Show HN, Ask HN; by relevance or date), `top` (the front page), `read` (a story with its comment tree, up to 200 comments) |
| infoq | The InfoQ RSS feed is public | `latest` with an optional `--topic` (free-form tags, matched as a substring) and `read` for one article; no search, the feed carries about 15 items |
| packagehealth | The OSV.dev API is public JSON without a key | `vulns` (advisories for a package or a version, with the versions that fix them; PyPI, npm, Go, crates.io, Maven…), `read` (one advisory); an empty result is not proof that a package is safe |
| reddit | Search, post body, some comments; some public JSON carries parent IDs | browser `search`/`read`/`subreddit`; login depends on the chosen path; no complete comment tree or all replies guaranteed; no commenting |
| linkedin | Search public jobs, read a public job description | `jobs`/`read` try the public web first; `opencli` goes to the site directly; not every job is guaranteed readable |
| twitter | Public single posts that search finds; some official public embeds return full text | `search`/`profile`/`tweets`/`thread`; a readable single post does not mean the reply stream is readable; no complete comment tree guaranteed |
| facebook | Some index or HTML snippets; a snippet may be cut | `search`/`profile`; no unified detail or comments action; a search snippet is not full text |
| instagram | Some index and shallow profile data; the HTML app shell is not a post | `search` finds users, `profile` reads a profile, `posts` gives the descriptions of a user's posts; no unified comments action; never claims to understand images or video |

When a login is available, say "these browser actions can be tried", not "all comments work after login". If the user skips the login, deliver the public evidence already gathered.
