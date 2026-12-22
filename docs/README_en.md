<h1 align="center">AIvidi</h1>

<p align="center">
  <strong>The Serbian internet for AI agents</strong><br>
  News, jobs and salaries, real estate, power outages, official exchange rates and open data — through one CLI.
</p>

<p align="center">
  <a href="https://acailic.github.io/aividi/">Website</a> · <a href="#quick-start">Quick Start</a> · <a href="#what-it-covers">What it covers</a> · <a href="channels_en.md">Channels</a> · <a href="tutorials_en.md">Tutorials</a> · <a href="#security">Security</a> · <a href="../README.md">Srpski</a>
</p>

<p align="center">
  <a href="https://github.com/acailic/aividi/actions/workflows/pytest.yml"><img src="https://github.com/acailic/aividi/actions/workflows/pytest.yml/badge.svg" alt="CI"></a>
  <a href="https://www.python.org/"><img src="https://img.shields.io/badge/Python-3.10+-blue.svg" alt="Python 3.10+"></a>
  <a href="../LICENSE"><img src="https://img.shields.io/badge/License-MIT-blue.svg" alt="MIT License"></a>
</p>

---

**AIvidi** gives AI agents (Claude Code, Codex, Cursor…) access to Serbian sources that built-in web search covers poorly. You ask in plain words; the agent runs one command and gets structured JSON.

![AIvidi in a terminal: planned power outages, salaries and long weekends](assets/demo.gif)

- **15 Serbian channels**, no login and no API key.
- **Latin and Cyrillic** — power outages, open data, weather and job search accept both scripts.
- **Read-only** — it never posts, comments or sends messages.
- **For people too** — add `--text` for readable terminal output.

## Quick Start

1. Send this message to your AI agent:

   ```
   Install AIvidi: https://raw.githubusercontent.com/acailic/aividi/main/docs/install.md
   ```

2. When the agent confirms the installation, ask it, for example:

   - "Is there a power cut in Nemanjina street tomorrow?"
   - "How much is 500 euros in dinars at the NBS rate?"
   - "Find remote Python jobs in Serbia and compare the salaries."
   - "What do employees say about Endava?"
   - "Tell me when a new apartment for rent appears."
   - "What are KRIK and CINS reporting today?"

Use the message above to install or update. Requires Python 3.10+ on Linux, macOS or Windows. [Language, management and removal](management.md).

## What it covers

| What you need | Channel | Source |
|---|---|---|
| News from 17 outlets | [`news`](channels_en.md#news--serbian-and-regional-news) | N1, RTS, Danas, Politika, Blic, KRIK, CINS, BIRN… |
| Fact-checking | [`factcheck`](channels_en.md#factcheck--fact-checking-raskrikavanje--istinomer) | Raskrikavanje, Istinomer |
| Jobs in Serbia | [`infostud`](channels_en.md#infostud--jobs-in-serbia-posloviinfostudcom) · [`startit`](channels_en.md#startit--it-jobs-startit-poslovi) · [`joberty`](channels_en.md#joberty--it-jobs-joberty) · [`helloworld`](channels_en.md#helloworld--it-jobs-and-salaries-helloworldrs) | Infostud, Startit, Joberty, HelloWorld.rs |
| IT salaries by role | [`helloworld`](channels_en.md#helloworld--it-jobs-and-salaries-helloworldrs) | HelloWorld.rs |
| Employer and interview reviews | [`poslodavac`](channels_en.md#poslodavac--employer-reviews-helloworldrs-joberty) | HelloWorld.rs, Joberty |
| Real estate and new-listing alerts | [`nekretnine`](channels_en.md#nekretnine--real-estate-in-serbia-4zidars-cityexpert-nekretniners) | 4zida.rs, CityExpert, nekretnine.rs |
| Planned power outages by street | [`struja`](channels_en.md#struja--planned-power-outages-eps-distribucija) | EPS Distribucija |
| Official dinar rates and conversion | [`kurs`](channels_en.md#kurs--nbs-exchange-rates) | National Bank of Serbia |
| Forecast, air quality, warnings | [`vreme`](channels_en.md#vreme--forecast-air-quality-and-warnings) | Open-Meteo, RHMZ (Meteoalarm) |
| Days off, long weekends, school holidays | [`praznici`](channels_en.md#praznici--holidays-days-off-and-school-holidays) | The holiday law, school-calendar rulebooks |
| Results and tables: Zvezda, Partizan, the national team | [`sport`](channels_en.md#sport--results-fixtures-and-tables) | TheSportsDB |
| Government open data | [`opendata`](channels_en.md#opendata--serbian-open-data-portal-datagovrs) | data.gov.rs |
| Startup grants and funds | [`startupfunds`](channels_en.md#startupfunds--startup-funding-in-serbia) | Innovation Fund, Startap Portal |
| Classifieds and used cars | [`kupujemprodajem`](channels_en.md#kupujemprodajem--classifieds-experimental) ⚠️ · [`polovniautomobili`](channels_en.md#polovniautomobili--used-cars-experimental) ⚠️ | KupujemProdajem, Polovni automobili |
| Price comparison across shops | [`cene`](channels_en.md#cene--price-comparison-across-shops-experimental) ⚠️ | Kliklak, Gigatron, Tehnomanija, KupujemProdajem |

⚠️ Experimental: the site restricts automated access, so the channel can stop working without notice.

Actions, params and limits of every channel: **[channels_en.md](channels_en.md)**.

**Global channels:** web search, YouTube (subtitles and transcripts), GitHub, Hacker News, InfoQ and package vulnerabilities work right away; Reddit, LinkedIn, X, Facebook and Instagram are added when needed. [Full list](channels_en.md#additional-global-channels).

## Terminal examples

```bash
aividi struja search "Nemanjina" --day sutra --text       # power outages by street, tomorrow
aividi kurs convert 500 eur --text                        # conversion at the NBS middle rate
aividi joberty search python --location "Remote (Serbia)" # remote jobs for candidates in Serbia
aividi helloworld wage "senior backend developer"         # salary statistics for a role
aividi nekretnine watch --query izdavanje                 # only listings not seen before (rentals)
aividi opendata search "budžet" --limit 5                 # datasets on data.gov.rs
aividi news latest --source istrazivacko --limit 5        # investigative: BIRN, KRIK and CINS
aividi read https://n1info.rs/vesti/...                   # any link; the channel is picked for you
aividi briefing --city Beograd --street Nemanjina --text  # news, rates, weather, outages at once
aividi joberty search python --new --text                 # only what you have not seen yet
```

A command is always `aividi <channel> <action> [args]`; `aividi channels` lists everything on your installation. The output is one JSON object (`ok`, `items`, `error`).

Ready-made recipes, a daily briefing and automatic alerts: **[Tutorials](tutorials_en.md)**.

## How it works

### Every platform = an ordered list of tools (primary + fallbacks)

Each action on each platform has an ordered list of tools to try. Reading a GitHub issue tries the `gh` CLI first and falls back to the GitHub API; reading a web page tries Jina Reader, then Exa.

```mermaid
flowchart LR
    A[Agent] -->|aividi channel action| B[AIvidi]
    B --> C{try in order}
    C -->|preferred| D[upstream tool 1]
    C -->|fallback on failure| E[upstream tool 2]
    D --> F[result]
    E --> F
    F --> A
```

Platforms change and tools break all the time. Switching tools only means updating that list; the way your agent uses AIvidi stays the same.

---

## Security

- **Read-only**: it searches and reads; it never posts, comments, likes or sends messages.
- **It never logs in for you or asks for your password.** Some platforms reuse a login already on your computer (that one site only, your browser unchanged); a login window opens only when you really need to sign in again, and you do it yourself.
- **The dedicated browser is open to this computer only**; other machines can't connect to it.
- **Use a secondary account.** The reused login is usually your main account, and platforms may restrict accounts used for automation. To switch, just tell your agent.
- **Never paste keys into a chat**: run `aividi configure groq-key` in your own terminal to enter one.

## Credits

This is the Serbian edition of [Panniantong/Agent-Reach](https://github.com/Panniantong/Agent-Reach): it adds the Serbian channels, `tiktokcharts`, and the installation report and skill in Serbian and English.

The project is independent and not affiliated with the institutions, media or sites it reads. For important decisions, check the original site.

Tools used: [OpenCLI](https://github.com/jackwener/opencli) · [yt-dlp](https://github.com/yt-dlp/yt-dlp) · [Jina Reader](https://github.com/jina-ai/reader) · [Exa](https://exa.ai) · [GitHub CLI](https://cli.github.com) · [uv](https://docs.astral.sh/uv/)

## Feedback

Missing a Serbian source, or a channel stopped working? Open a [GitHub Issue](https://github.com/acailic/aividi/issues). For code contributions see [CONTRIBUTING.md](../CONTRIBUTING.md).

## License

[MIT](../LICENSE)
