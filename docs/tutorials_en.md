# Tutorials — AIvidi for everyday use

[Srpski](tutorials.md) · [README](README_en.md)

Short, practical guides: from installation to ready-made "recipes" for news, jobs, salaries,
apartments, power outages, exchange rates, weather and air quality, open data, startup funding and fact-checking. The channels and actions in the examples were checked live on 2026-12-18; the readable
`--text` output is newer and is covered by tests.

You can use AIvidi in two ways:

1. **Through your AI agent (easiest).** You write in plain language, in Serbian or English,
   and the agent calls `aividi` itself. You do not have to remember any command.
2. **From the terminal.** You type `aividi <channel> <action>` yourself and get JSON,
   or readable text when you add `--text`. Useful for scripts, automatic alerts and checking
   what the agent sees.

---

## 0. Installation (about 5 minutes)

**Easiest:** send this message to your agent (Claude Code, Codex, Cursor…):

```
Install AIvidi: https://raw.githubusercontent.com/acailic/aividi/main/docs/install.md
```

The agent does everything and ends with a short receipt: what was installed, a few things to
ask it and how to check the status. The full capability table is there when you ask for it.

**By hand, from the terminal:**

```bash
uv tool install https://github.com/acailic/aividi/archive/refs/heads/main.zip
aividi setup --text   # turns on the default channels, installs the skill, prints a short receipt
aividi doctor --text  # channel status, no network
aividi check --text   # live-tests the channels
```

> ⚠️ The PyPI package named `agent-reach` is **not** this project. Install from GitHub only.

No `uv`? On macOS/Linux: `curl -LsSf https://astral.sh/uv/install.sh | sh`.

---

## 1. Working through the agent — example messages

The agent gets a skill that tells it when and how to use AIvidi. You just ask:

| You write | The agent runs |
|---|---|
| "What's new in Serbia today?" | `aividi news latest --limit 10` |
| "What has BIRN published this week?" | `aividi news latest --source birn --limit 5` |
| "Is it true that …? Check Raskrikavanje." | `aividi factcheck search "…"` |
| "Find remote Python jobs in Serbia." | `aividi joberty search python --location "Remote (Serbia)"` |
| "What does a senior backend developer earn?" | `aividi helloworld wage "senior backend developer"` |
| "Two-room flat in Podbara, up to €140,000." | `aividi nekretnine search "dvosoban stan Podbara Novi Sad"` |
| "What are the next days off? How do I bridge a long weekend?" | `aividi praznici next` · `aividi praznici bridges` |
| "When does the winter school break start in Vojvodina?" | `aividi praznici school --region vojvodina` |
| "Where is the cheapest iPhone 15 128GB?" | `aividi cene search "iphone 15 128gb"` |
| "How did Zvezda do, and when is the next match?" | `aividi sport team zvezda` |
| "Will the power be off on Nemanjina tomorrow?" | `aividi struja search "Nemanjina" --day sutra` |
| "How much is 250 euros in dinars at the NBS rate?" | `aividi kurs convert 250 evra` |
| "What will the weather be like on Zlatibor this weekend?" | `aividi vreme forecast Zlatibor --days 4` |
| "Is the air in Belgrade bad today?" | `aividi vreme air Beograd` |
| "What do employees say about Endava?" | `aividi poslodavac reviews Endava --text` |
| "Find open data on the Kragujevac budget." | `aividi opendata search "budžet Kragujevca"` |
| "Are there public funds for my startup?" | `aividi startutfunds programs` |
| "Transcribe the subtitles of this YouTube video." | `aividi youtube subtitle <link> --lang sr` |
| "Read this article for me: <link>" | `aividi read <link>` |
| "What does Hacker News say about Postgres backups?" | `aividi hackernews search "postgres backup"` |
| "Are there known vulnerabilities in requests 2.19.0?" | `aividi packagehealth vulns requests --version 2.19.0` |
| "What is new about Java on InfoQ?" | `aividi infoq latest --topic Java` |
| "Where does httpx define AsyncClient?" | `aividi github code "class AsyncClient" --repo encode/httpx` |

Tips for better answers:

- **Be specific.** "PHP programer Niš" works better than "programer": Infostud matches the
  whole ad text, so AIvidi puts ads with the query in the title first and the ones from
  other fields after them.
- **Cyrillic and Latin both work** for job searches (`infostud`, `helloworld`) and power
  outages (`struja`).
- **Use English job titles for salaries** ("backend developer", not "бекенд девелопер"):
  that is how HelloWorld names them.
- Tell the agent what to do with the results: "make a table", "summarise in 5 bullets",
  "compare with last week".

---

## 2. Working from the terminal

Every command has the same shape and by default prints **one JSON object**:

```bash
aividi <channel> <action> [arguments] [--limit N] [--timeout SECONDS] [--text]
aividi channels        # every channel, action and parameter (always right for your version)
aividi read <url>      # picks the channel from the link
```

The answer always has the same fields: `ok` (success yes/no), `items` (results: `title`,
`url`, `published_at`, `text`, `raw`) and `error` (`code`, `message`, `hint`) when something fails.

### Readable output: `--text`

JSON is meant for agents. For people, add `--text` to any action or to `read`: you get
numbered results with the title, link, author and date and the full text, without JSON. An
error prints as its code, message and next step. In a terminal the output is in colour, with a
header (channel, result count, time taken), text wrapped to the window and dates in local time.
Piped into a file or another program it stays plain text. `NO_COLOR=1` turns colours off and
`FORCE_COLOR=1` turns them on outside a terminal (for `less -R`, say).

```bash
aividi news latest --source birn --limit 2 --text
aividi read https://n1info.rs/vesti/... --text
```

The output looks like this (shortened; this is the plain layout you get when piping into a file):

```
1. Serbia’s Year of Turmoil, Fire and Political Earthquake
   https://balkaninsight.com/2026/12/18/serbias-year-of-turmoil-...
   2026-12-18T07:00:00+00:00

   …article text…
```

To search for the word `--text` itself, put it after `--`: `aividi web search -- --text`.
The automation recipes that filter the JSON use `jq` (`brew install jq` or
`sudo apt install jq`); the daily briefing in section 4 works without it.

### Only what is new: `--new`

Add `--new` to any action and you get only what an earlier run of the same request did not
return. The first run returns everything and remembers what it saw; each later run returns only
new items, or "Nothing new since the previous run." The same request means the same channel,
action and parameters; `--limit` does not count. Only short fingerprints (hashes) of the links
are kept, in `~/.agent-reach/seen.json`; queries and titles are not.

```bash
aividi joberty search python --new --text
aividi factcheck latest --limit 5 --new --text
aividi news latest --source istrazivacko --new --text
```

### Daily briefing: `briefing`

One command gives the news, the NBS exchange rates, the forecast and air quality for your place,
and planned power outages for your street:

```bash
aividi briefing --city Beograd --street Nemanjina --area beograd --text
```

- `--city` adds today's forecast and air quality; `--street` adds power outages, and `--area`
  (`beograd`, `novisad`, `kragujevac`, `nis`, `kraljevo`) narrows them to one area.
- `--currency eur,usd` picks the currencies (euro, dollar and franc by default); `--source` and
  `--news N` pick the news (5 by default).
- With `--new`, news and outages show only what is new since the previous briefing; rates and
  weather always show.
- When one part fails (say the NBS site does not answer), the others still show, and that part
  carries its error.

AIvidi does not remember your city or street. Tell your agent once ("remember that I live
on Nemanjina in Belgrade") and it passes them on.

---

## 3. Recipes

### 3.1 Morning news briefing

```bash
aividi news latest --limit 10 --text                 # mixed across all outlets
aividi news latest --source rts --limit 5 --text     # one outlet, e.g. n1, rts, blic, b92, krik…
aividi news latest --source istrazivacko --text      # a group: BIRN, KRIK, CINS (biznis = Bizlife, Netokracija)
aividi news latest --source blic,b92 --text          # several outlets, comma-separated
aividi news search "Bor" --limit 5 --text            # search by topic (through Exa, see the note in section 5)
aividi read https://n1info.rs/...    # full article text, without ads and cookie banners
```

Message to the agent: *"Summarise today's most important news in 5 bullets, with links."*

### 3.2 Fact-checking

```bash
aividi factcheck latest --limit 5 --text
aividi factcheck search "izborne prevare" --text
```

Message to the agent: *"Read this article and check on Raskrikavanje and Istinomer whether
its main claims have already been fact-checked."*

### 3.3 Job hunting

| Channel | For |
|---|---|
| `infostud` | every job in Serbia, IT and non-IT |
| `joberty` | IT jobs; filters `--location`, `--domain`, `--seniority`, `--days` |
| `startit` | IT jobs; filters `--rad remote/hibrid/onsite`, `--senioritet` |
| `helloworld` | IT jobs + **salaries** (`wage`) |

```bash
aividi infostud search "vozač C kategorije" --limit 5 --text
aividi infostud search "php програмер" --limit 5 --text           # Cyrillic works
aividi joberty search engineer --location "Remote (Serbia)" --text
aividi joberty latest --days 7D --limit 10 --text              # listings from the last 7 days
aividi startit latest --senioritet senior --limit 5 --text
aividi infostud read https://poslovi.infostud.com/posao/...   # full listing
```

**How much should I ask for?**

```bash
aividi helloworld wage "backend developer" \
  | jq -r '.items[0].raw | "Median: \(.medianWage) EUR, range \(.minWage)–\(.maxWage) (sample \(.sampleSize))"'
# Median: 1812 EUR, range 637–5000 (sample 118)
```

Message to the agent: *"Find 10 remote backend jobs, read each listing and make a table:
company, technologies, seniority, salary if stated. Compare with the HelloWorld median."*

### 3.4 Apartments: search and new-listing alerts

```bash
aividi nekretnine search "troiposoban stan Vračar" --limit 5 --text
aividi nekretnine latest --limit 10 --text
aividi nekretnine read https://www.4zida.rs/prodaja-stanova/...
```

`watch` returns **only listings the previous run has not seen**. The first run only records
the current state; after that you get new listings only.

```bash
aividi nekretnine watch --query izdavanje --limit 5
```

Automatically, every hour, appended to a file (`crontab -e`). Cron does not see your usual
`PATH`, so the line sets it (`uv` installs into `~/.local/bin`, Homebrew into `/opt/homebrew/bin`):

```cron
0 * * * * PATH="$HOME/.local/bin:/opt/homebrew/bin:$PATH"; aividi nekretnine watch --query izdavanje --limit 20 | jq -r '.items[] | "\(.title) \(.url)"' >> ~/new-apartments.txt
```

### 3.5 Power outages

EPS Distribucija publishes planned outages for today and the next three days, for Belgrade,
Novi Sad, Kragujevac, Niš and Kraljevo (with their branches: Jagodina, Čačak, Zaječar…). You can
type the street in Latin or Cyrillic, with or without diacritics.

```bash
aividi struja search "Nemanjina" --text                          # my street, every area, 4 days
aividi struja search "Батајница" --day sutra --text              # a settlement, tomorrow only
aividi struja latest --region "Novi Sad" --day danas --text      # everything for one area and day
```

`--region`: `beograd` | `novi-sad` | `kragujevac` | `nis` | `kraljevo` | `all`;
`--day`: `0`–`3` (0 = today) | `danas` | `sutra` | `prekosutra` | `all` | a date `YYYY-MM-DD`.
The outage time is in `raw.start` and `raw.end`. EPS does not publish unplanned faults in these
tables.

An alert every evening at 8 pm when an outage is announced on your street for tomorrow
(`crontab -e`; put your own street in):

```cron
0 20 * * * PATH="$HOME/.local/bin:/opt/homebrew/bin:$PATH"; aividi struja search "Nemanjina" --region beograd --day sutra | jq -r 'select(.ok) | .items[] | "\(.title): \(.text)"' >> ~/power-outages.txt
```

Message to the agent: *"Is a power outage planned on Nemanjina Street in Belgrade this week?
If so, tell me when and for how long."*

### 3.6 Dinar exchange rates (NBS)

```bash
aividi kurs rates --currency eur,usd,chf --text          # today's middle rates
aividi kurs rates --currency EUR --kind efektiva --text  # cash buying and selling rates
aividi kurs rates --currency EUR --date 13.12.2026 --text  # a Sunday: Friday's list applies (raw.date)
aividi kurs convert 100 evra --text                      # 100 EUR = 11778.60 RSD
aividi kurs convert 50000 dinara --to usd --text
```

These are the official NBS rates; banks and exchange offices set their own. A future date returns
`BAD_INPUT`.

### 3.7 Weather, air quality and warnings

```bash
aividi vreme forecast Kragujevac --days 3 --text          # now + three days
aividi vreme forecast "Ниш" --days 1 --text               # Cyrillic works
aividi vreme air Beograd --text                           # EAQI, PM2.5, PM10 and the 24-hour EAQI peak
aividi vreme warnings --text                              # active RHMZ warnings (yellow and up)
aividi vreme warnings --region Banat --day sutra --text
```

Warnings are by RHMZ region (Banat, Bačka, Beograd, Srem, Šumadija…), not by town: Novi Sad
is in Bačka, Pančevo in Banat. With no warnings you get `NOT_FOUND`, which means "no warnings",
not a failure. Forecast and air quality are Open-Meteo model data; its free API is for
non-commercial use only.

An alert every morning at 7 am when Belgrade's air is poor or worse (EAQI 60 and up):

```cron
0 7 * * * PATH="$HOME/.local/bin:/opt/homebrew/bin:$PATH"; aividi vreme air Beograd | jq -r 'select(.ok) | .items[0] | select(.raw.european_aqi >= 60) | .title' >> ~/vazduh.txt
```

### 3.8 Open data (data.gov.rs)

```bash
aividi opendata search "budžet" --limit 5 --text           # a Latin query also runs in Cyrillic
aividi opendata search "kvalitet vazduha" --text
aividi opendata read https://data.gov.rs/sr/datasets/kvalitet-vazdukha/ --text   # download links
```

The portal indexes Cyrillic: a query without diacritics (`budzet`) finds little, so write
`budžet` or `буџет`. `read` returns the resource links (CSV, XLSX); open a file with your own
tools, for example `curl -O <link>`.

### 3.9 Money for a startup

```bash
aividi startutfunds programs --timeout 60     # official Innovation Fund programs
aividi startutfunds search "seed fond za startape" --text
aividi startutfunds read https://www.inovacionifond.rs/lat/program/serbia-ventures
```

The Fund's site can be slow; on `TIMEOUT`, retry with a larger `--timeout`.

### 3.10 Classifieds and cars (experimental)

```bash
aividi kupujemprodajem search "skuter" --limit 5 --text
aividi polovniautomobili search "golf 7" --limit 5 --text
```

These sites actively block automation: use them rarely, for personal searches. The channel
can stop working without notice.

### 3.11 YouTube: subtitles, transcript, summary

```bash
aividi youtube subtitle https://www.youtube.com/watch?v=... --lang sr
aividi youtube transcribe https://www.youtube.com/watch?v=...   # needs a Groq/OpenAI key
```

Enter the key yourself, in the terminal (never in the chat): `aividi configure groq-key`.

Message to the agent: *"Get the subtitles of this lecture and write notes with timestamps."*

### 3.12 Any link

```bash
aividi read https://www.rts.rs/vesti/...
aividi read https://cityexpert.rs/prodaja-nekretnina/beograd/...
aividi read https://example.com/some-article    # unknown site → web channel (clean text)
```

---

## 4. Automatic daily briefing

A script, `~/bin/morning.sh`, that writes notes every morning. With `--new`, each day you get
only the news, fact-checks and jobs you did not see yesterday:

```bash
#!/bin/sh
export PATH="$HOME/.local/bin:/opt/homebrew/bin:/usr/local/bin:$PATH"   # cron has a short PATH
OUT=~/Briefing/$(date +%F).txt
mkdir -p ~/Briefing
{
  aividi briefing --city Beograd --street Nemanjina --area beograd --news 10 --new --text
  echo
  echo "== Fact-checks =="
  aividi factcheck latest --limit 3 --new --text
  echo
  echo "== New IT jobs =="
  aividi joberty latest --days 7D --limit 10 --new --text
} > "$OUT"
```

```bash
chmod +x ~/bin/morning.sh
crontab -e     # add the line:  0 8 * * * ~/bin/morning.sh
```

---

## 5. When something fails

Look at `error.code` and `error.hint` in the answer:

| Code | Meaning | What to do |
|---|---|---|
| `BAD_INPUT` | wrong arguments | `aividi channels` shows the exact parameters |
| `NOT_FOUND` | no results | change the query (more specific, another word) |
| `TIMEOUT` | the site is slow | retry with `--timeout 60` |
| `RATE_LIMITED` | too many requests | wait (see the note below) |
| `UPSTREAM_BROKEN` | the site changed or is down | retry later; if it persists, open an issue |
| `PLATFORM_BLOCKED` | the site blocks automated access | use your agent's own search or the `web` channel |
| `NEED_SETUP` | the channel is not added | `aividi add <channel>` |
| `NEED_LOGIN` | a login is needed | `aividi login <channel>`: **you** log in, in the window that opens |

**About search:** `search` in the `news`, `factcheck`, `nekretnine`, `startutfunds` and `web`
channels goes through Exa's free service, which has a shared query limit. When it runs out,
you get `RATE_LIMITED` with the message "Exa: You've hit Exa's free MCP rate limit", and Agent
Reach then **pauses every search through Exa for one hour**, in every channel, without
spending further requests. The other actions (`latest`, `read`, `watch`) and the `infostud`,
`joberty`, `startit`, `struja`, `kurs` and `vreme` channels keep working because they read the sites directly
(`helloworld search` uses Exa only as a fallback). `error.hint` says how many seconds are left;
meanwhile the agent can search with its own tools. Do not run Exa-backed searches in loops or
frequently repeating scripts.

General check: `aividi doctor --text`, then `aividi check --text`.
More in [troubleshooting.md](troubleshooting.md).

---

## 6. What AIvidi never does

- It never posts, comments, likes or sends messages.
- It never asks for passwords and never logs in for you.
- You enter keys (Groq, OpenAI, GitHub) yourself: `aividi configure <key>`.
