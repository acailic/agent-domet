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
