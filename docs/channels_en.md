# Channels

[← README](README_en.md) · [Tutorials](tutorials_en.md) · [Srpski](kanali.md)

Every channel in detail: actions, params, examples and limits.

This fork adds the Serbian channels; the global ones (YouTube, GitHub, Instagram, …) are the same commands as upstream and are listed at the end as additional. `agent-reach channels` returns everything installed on your machine, with actions and params.

Levels: **default** (works right after install), **optional** (`agent-reach add <channel>`), **experimental** (works, but the platform fights automation harder and it can break at any time).

## Serbian channels

### news — Serbian and regional news

Search and reading for 17 outlets: N1 Info, RTS, Danas, Nova.rs, Vreme, Radio Slobodna Evropa (Serbian service), BIRN/Balkan Insight, Politika, Blic, B92, Nedeljnik, KRIK, CINS, Cenzolovka, Radar, Netokracija (tech and startups) and Bizlife (business). Most outlets publish RSS; Agent Reach covers search because none of them has a public search endpoint it may call. Politika is searched and read but has no feed in `latest`: its robots.txt disallows `*/rss` for every agent.

- `latest [limit] [source]` — newest headlines. `source` picks one outlet (`n1` | `rts` | `danas` | `nova` | `vreme` | `rse` | `birn` | `blic` | `b92` | `nedeljnik` | `krik` | `cins` | `cenzolovka` | `radar` | `netokracija` | `bizlife`), a group (`istrazivacko` = BIRN, KRIK, CINS; `biznis` = Bizlife, Netokracija) or a comma-separated list (`krik,cins`); the default (`all`) merges every source and interleaves them round-robin, so a small limit still spans several outlets (RSS feeds + the RTS front page; if one fails the others still work).
- `search <query> [limit]` — article search through Exa, scoped to the domains above.
- `read <url>` — full article text, cleaned of navigation and cookie banners; retries through the web route if the extracted text is too short.

```bash
agent-reach news latest --limit 10
agent-reach news latest --source birn --limit 5
agent-reach news latest --source istrazivacko --limit 5
agent-reach news latest --source blic,b92,krik --limit 6
agent-reach news search Beograd --limit 5
agent-reach read https://n1info.rs/vesti/...
```

### factcheck — fact-checking (Raskrikavanje + Istinomer)

The verification channel: newest fact-checks and claim search, useful as a verification source for agent claims.

- `latest [limit]` — newest fact-checks from both feeds (Raskrikavanje RSS + Istinomer RSS; merged, one failure does not stop the other).
- `search <query> [limit]` — fact-check search through Exa, scoped to `raskrikavanje.rs` and `istinomer.org`/`istinomer.rs`.
- `read <url>` — full fact-check text.

```bash
agent-reach factcheck latest --limit 5
agent-reach factcheck search "election fraud claims"
agent-reach read https://istinomer.org/...
```

Note: `istinomer.rs` (where the feeds link) sits behind Cloudflare; articles from that domain are read through the web route (Jina), while `istinomer.org` serves HTML directly.

### infostud — jobs in Serbia (Poslovi.infostud.com)

The largest Serbian job board. Search goes through the site's own slug URLs (`/oglasi-za-posao-<query>?scope=full`) and handles Serbian diacritics (č→c, đ→dj, š→s).

- `search <query> [limit]` — job listings: title, company, location, salary (RSD), category, posted date. The site matches the whole ad text and sorts by date, so Agent Reach re-ranks the results: ads with the query words in the title, position or tags first, then those with them in the location, category or company, then the rest. `raw.match` says how many words were found (`title`, `other`); when page 1 has too few hits, pages 2 and 3 are read too.
- `read <url>` — the full ad: job description, salary, company, location, application deadline, shift, CV requirement, remote/hybrid flags.

```bash
agent-reach infostud search "python developer" --limit 5
agent-reach infostud read https://poslovi.infostud.com/posao/.../770923
```

### startit — IT jobs (Startit Poslovi)

The Startit center's IT job board: engineering and technical roles, often at international companies with offices in Serbia.

- `latest [limit] [rad] [senioritet]` — newest listings. Filters: `rad` = `remote` | `hibrid` | `onsite`; `senioritet` = `junior` | `medior` | `senior` | `staff` | `menadzment`.
- `search <query> [limit]` — keyword search (titles and tags).
- `read <url>` — full job description, application deadline, location and the external apply link.

```bash
agent-reach startit latest --rad remote
agent-reach startit latest --senioritet senior --limit 5
agent-reach startit search embedded
```

Note: remote listings on Startit are rare — when there are none the command returns a clear `NOT_FOUND`; use the Joberty filter below for remote work.

### poslodavac — employer reviews (HelloWorld.rs, Joberty)

Employee reviews and interview experiences about companies, from the two sites that publish them without a login: HelloWorld.rs (public HTML) and Joberty (public JSON API, with reviews about the company, interviews, culture and salaries). The company name is looked up on each site separately, so `reviews` merges what both know.

- `reviews <company> [limit] [source]` — reviews and interview experiences: position, rating (1–5 scale), recommendation, pros and cons, company reply. `source` = `helloworld` | `joberty`.
- `search <company> [limit]` — companies on both sites, with their rating and review count.
- `read <url>` — the reviews of a company page (`helloworld.rs/kompanija/...` or `joberty.com/sr/it-company/...`).

```bash
agent-reach poslodavac reviews Endava --limit 6 --text
agent-reach poslodavac reviews "Vega IT" --source helloworld
agent-reach poslodavac search HTEC
agent-reach read https://www.helloworld.rs/kompanija/Endava/36/utisci
```

Note: these are employee and candidate opinions as published, not official data. Without a login Joberty gives only the two newest reviews of each type (about the company, interview, culture, salary…), twelve at most; a company name is matched against Serbian offices first, because Joberty lists the same company per country.

### joberty — IT jobs (Joberty)

Joberty is a global IT job board with a strong Serbian presence. The site is an SPA, but it serves its data through a public JSON API (`backend.joberty.com`) — no login, no keys.

- `search <query> [limit] [location] [domain] [seniority] [days]` — keyword search (titles, descriptions, technologies).
  - `location` — a city, e.g. `Belgrade (Serbia)`, `Novi Sad (Serbia)`, or `Remote (Serbia)` for remote jobs for candidates in Serbia.
  - `domain` — field: `DevOps`, `Backend`, `Frontend`, `Fullstack`, `QA`, `Mobile`, `Cyber security`, `Data Science`…
  - `seniority` — `Internship` | `Junior` | `Intermediate` | `Senior`.
  - `days` — listing age: `1D` | `3D` | `7D` | `15D`.
- `latest [limit] [...]` — newest listings, same filters.
- `read <url>` — full description, technologies, seniority, cities, company website, expiration and the apply link.

```bash
agent-reach joberty search engineer --location "Remote (Serbia)"
agent-reach joberty latest --days 7D
agent-reach joberty read https://www.joberty.com/sr/job/.../84006
```

### helloworld — IT jobs and salaries (HelloWorld.rs)

HelloWorld.rs is an IT job board that publishes salary data. Pages are server-rendered; jobs live at `/posao/<title>/<company>/<id>` and wage pages at `/plate/<role>`.

- `search <query> [limit]` — search by technology (the site's `/oglasi-za-posao/<tag>` slug pages, e.g. `python`, `devops`); when no tag matches, falls back to Exa search scoped to `helloworld.rs`.
- `latest [limit]` — newest listings (the site's default order).
- `read <url>` — the full job: company, posted date, validity, remote flag and description (JSON-LD `JobPosting` + page text).
- `wage <role>` — salary statistics for a role (EUR): median, min, max, mean, 95% CI and sample size — the salary data the site publishes.

```bash
agent-reach helloworld search python --limit 5
agent-reach helloworld latest --limit 5
agent-reach helloworld wage "senior backend developer"
agent-reach helloworld read https://www.helloworld.rs/posao/...
```

Note: wages on the site are in EUR; `wage` returns the statistics of one role — the slug is sent as on the site (`senior-backend-developer`).

### startutfunds — startup funding in Serbia

Which funds and programs finance startups in Serbia — the official source (Innovation Fund of Serbia) plus search over the other sources.

- `programs` — every official FID program with links: Mini Grants, Matching Grants, Serbia Ventures (up to €5,000,000 per venture-capital fund), Serbia Ventures AI, AI vaučeri, Inovacioni vaučeri, Katapult, Smart Start, ExpoTech, GovTech, Technology Transfer Program, Startup Centers, Innovation Academy.
- `search <query> [limit]` — Exa search scoped to Serbian funding sources: `startap.gov.rs` (Startap Portal), `badideas.fund` (quarterly funding reports), `ventu.rs`, `fakturko.io`, `forbes.n1info.rs`, `startech.org.rs`.
- `read <url>` — a program page: funding amount, eligibility conditions, description and deadlines.

```bash
agent-reach startutfunds programs
agent-reach startutfunds read https://www.inovacionifond.rs/lat/program/serbia-ventures
agent-reach startutfunds search "seed fond za startape"
```

Private VC funds (Fifth Quarter Ventures, Cyberfoils, Green Ventures…) have no public database; use `startutfunds search` or `web search` for those.

### nekretnine — real estate in Serbia (4zida.rs, CityExpert, nekretnine.rs)

Price and listing tracking for Serbian real estate, plus an alert primitive ("tell me when X appears"): an agent runs `watch` periodically (e.g. from its own cron) and gets only the new listings.

- `search <query> [limit]` — listing search through Exa, scoped to `4zida.rs`, `cityexpert.rs` and `nekretnine.rs`.
- `latest [limit]` — newest listings (the 4zida newest-ads sitemap, newest first; ~650 entries).
- `read <url>` — the full ad: price (JSON-LD `Offer`), area, rooms, location and description. `nekretnine.rs` pages go through Jina Reader (the site sits behind DataDome).
- `watch [limit] [query]` — the alert primitive: returns only listings the previous `watch` run has not seen. The first run baselines the sitemap and returns the current newest ads; seen URLs are kept in `~/.agent-reach/state.json` (`watch.nekretnine`). `query` filters on a URL substring (e.g. a city or `izdavanje`).

```bash
agent-reach nekretnine search "troiposoban stan Vračar" --limit 5
agent-reach nekretnine latest --limit 10
agent-reach nekretnine watch --query izdavanje --limit 5
agent-reach nekretnine read https://www.4zida.rs/prodaja-stanova/...
agent-reach read https://cityexpert.rs/prodaja-nekretnina/beograd/...
```

Note: `latest` and `watch` cover 4zida (the only one of the three with a public newest-ads feed); CityExpert and nekretnine.rs are covered by `search` and `read`. Average price-per-square-meter pages live on 4zida at `/prosecna-cena-kvadrata-nekretnine/...` and can be read with `read <url>`.

### struja — planned power outages (EPS Distribucija)

Planned power outages for today and the next three days, as EPS Distribucija publishes them for five areas: Belgrade, Novi Sad, Kragujevac, Niš and Kraljevo (with their branches, e.g. Jagodina, Čačak, Zaječar). The tables are in Cyrillic; search takes Latin or Cyrillic, with or without diacritics.

- `latest [limit] [region] [day]` — every outage for an area and day. `region`: `all` | `beograd` | `novi-sad` | `kragujevac` | `nis` | `kraljevo`; `day`: `0`–`3` (0 = today) | `danas` | `sutra` | `prekosutra` | `all` | a date `YYYY-MM-DD`. Default: every area, all four days.
- `search <query> [limit] [region] [day]` — outages for a street, settlement or municipality; every word of the query must match ("Nemanjina", "Немањина", "savski venac balkanska").

Each item has the municipality, branch, date, time (`raw.start`/`raw.end`) and the list of streets and house numbers.

```bash
agent-reach struja search "Nemanjina"
agent-reach struja search "Батајница" --day sutra
agent-reach struja latest --region "Novi Sad" --day danas
agent-reach struja latest --region kraljevo --day prekosutra
```

Note: planned outages only; EPS does not publish unplanned faults in these tables.

### kurs — NBS exchange rates

The official dinar exchange rates from the National Bank of Serbia, for today or any earlier day. On weekends and holidays the last list before that day applies, and `raw.date` says which; future dates return `BAD_INPUT`. When the NBS site is down, the same data comes from kurs.resenje.org.

- `rates [currency] [date] [kind]` — the rate list. `currency`: all (default) or comma-separated codes (`eur,usd,chf`); `date`: `YYYY-MM-DD`, `dd.mm.yyyy`, `danas` or `juce`; `kind`: `srednji` (middle, default), `devize` (buying and selling) or `efektiva` (cash).
- `convert <amount> <currency> [to] [date]` — conversion at the middle rate; `to` defaults to RSD. Serbian words work too: `evra`, `dinara`, `dolara`, `franaka`.

```bash
agent-reach kurs rates --currency eur,usd,chf
agent-reach kurs rates --currency EUR --kind efektiva
agent-reach kurs rates --currency EUR --date 01.12.2026
agent-reach kurs convert 100 evra
agent-reach kurs convert 50000 dinara --to usd
```

Note: official NBS rates only; bank and exchange-office rates are not included.

### vreme — forecast, air quality and warnings

Forecast and air quality come from Open-Meteo (model data, CC BY 4.0), and the RHMZ warnings from Meteoalarm. A place is given in Latin, Cyrillic or as `lat,lon`; Serbia is searched first, then the world.

- `forecast <place> [days]` — current weather and a daily forecast (1–16 days, default 3): conditions, min/max temperature, precipitation and its probability, wind, sunrise and sunset.
- `air <place>` — the current European Air Quality Index (EAQI) with its band (dobar … izuzetno loš), PM2.5, PM10, NO2, O3, SO2 and the highest EAQI in the next 24 hours.
- `warnings [region] [level] [day]` — active RHMZ warnings, yellow and up by default. `region`: Banat, Bačka, Beograd, Istočna Srbija, Jugoistočna Srbija, Jugozapadna Srbija, Kosovo i Metohija, Pomoravlje, Srem, Šumadija, Zapadna Srbija; `level`: 1–4 or `zuto`, `narandzasto`, `crveno`; `day`: `danas`, `sutra`, `prekosutra` or `YYYY-MM-DD`. With no warnings it returns `NOT_FOUND`.

```bash
agent-reach vreme forecast Kragujevac --days 3
agent-reach vreme forecast "Златибор" --days 1
agent-reach vreme air Beograd
agent-reach vreme warnings
agent-reach vreme warnings --region Banat --day sutra
```

Note: Open-Meteo's free API is for non-commercial use only (up to 10,000 calls a day). Forecast and air quality are model data, not RHMZ or SEPA station readings.

### opendata — Serbian open data portal (data.gov.rs)

Datasets from state bodies, cities and municipalities through the public uData API, without a key. The portal indexes Cyrillic text, so Agent Reach also runs a Latin query in Cyrillic (`budžet` → `буџет`) and merges the results.

- `search <query> [limit]` — datasets: title, organization, formats (CSV, XLSX, JSON…), last change and a short description; `raw.title_latin` gives the title in Latin.
- `read <url>` — the full dataset description, then each resource with its download link, format and size. `agent-reach read <data.gov.rs link>` works too.

```bash
agent-reach opendata search "budžet" --limit 5
agent-reach opendata search "kvalitet vazduha"
agent-reach opendata read https://data.gov.rs/sr/datasets/kvalitet-vazdukha/
```

Note: a query without diacritics (`budzet`) finds little, because it cannot be turned into Cyrillic reliably; write `budžet` or `буџет`. The channel does not open the files themselves.

### kupujemprodajem — classifieds (experimental)

The largest Serbian classifieds board (KP). Data is read from the site's SSR JSON (`__NEXT_DATA__`).

- `search <query> [limit]` — ads: title, price, location, short description.
- `read <url>` — the full ad: price, location, description, specifications (for cars: year, displacement, km, fuel).

```bash
agent-reach kupujemprodajem search "skuter" --limit 5
agent-reach kupujemprodajem read https://www.kupujemprodajem.com/oglas/...
```

Limits: the site's robots.txt bans AI crawlers — this is personal low-rate use (a deliberate fork decision, December 2026); the site uses Cloudflare, so the channel can break at any time.

### polovniautomobili — used cars (experimental)

Used cars from Serbia (polovniautomobili.com). Pages are read through Jina Reader because the site uses Cloudflare.

- `search <query> [limit]` — listings: title, price, location, short description.
- `read <url>` — the full listing: price, make/model, year, displacement, km, fuel, gearbox, seller type (private / dealer), description and equipment.

```bash
agent-reach polovniautomobili search "golf 7" --limit 5
agent-reach polovniautomobili read https://www.polovniautomobili.com/...
```

## tiktokcharts — TikTok trending songs (experimental)

TikTok publishes no public song chart, so the trending-songs list is read from Tokchart. Pages go through Jina Reader because the site blocks plain HTTP clients; the free chart covers the worldwide top 10 and refreshes daily.

- `top [limit]` — currently most popular songs: rank, title and artist, genre and movement since yesterday.

```bash
agent-reach tiktokcharts top
agent-reach tiktokcharts top --limit 3
```

## Additional (global) channels

Same commands as the upstream project; use them when you don't need Serbian content.

| Channel | Level | What it does | Needs |
|---|---|---|---|
| github | default | search repos and code, read a repo/README, read issues and PRs with comments | nothing; `code` needs a login (gh or a token) |
| youtube | default | video info, search, subtitles, speech-to-text | nothing; speech-to-text needs a Groq or OpenAI key |
| web | default | web search, page reading (fallback) | nothing |
| hackernews | default | search stories and comments (Show HN, Ask HN), the front page, a story with its comment tree (Algolia API) | nothing |
| infoq | default | the latest InfoQ articles with a topic filter (RSS feed) and single-article reads | nothing |
| packagehealth | default | known vulnerabilities of a package or one version, with the versions that fix them (OSV.dev; PyPI, npm, Go, crates.io, Maven…) | nothing |
| reddit | optional | search posts, read text/comments, browse a subreddit | login |
| linkedin | optional | search jobs, read job details | public jobs need nothing; in-site search needs a login |
| twitter | experimental | search tweets, profiles, user tweets, threads | login |
| facebook | experimental | search, profiles | login |
| instagram | experimental | user search, profiles, user posts | login |

```bash
agent-reach hackernews search "postgres backup" --type ask --text
agent-reach hackernews top --limit 5 --text
agent-reach infoq latest --topic Java --limit 5 --text
agent-reach infoq read https://www.infoq.com/news/2026/12/groundcover-investigations/ --text
agent-reach packagehealth vulns requests --version 2.19.0 --text
agent-reach packagehealth vulns lodash --ecosystem npm --version 4.17.20 --text
agent-reach github code "class AsyncClient" --repo encode/httpx --lang Python --text
```

An empty `packagehealth` result means OSV knows no advisory (or the package name is wrong), not that the package is safe.

Default channels work right after install and can be removed (`agent-reach remove <channel>`); optional ones are turned on with "add XX".

