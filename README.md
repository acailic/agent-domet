<h1 align="center">👁️ Agent Reach</h1>

<p align="center">
  <strong>Internet pristup za AI agente — platforme koje agent sam ne može da dohvati</strong>
</p>

<p align="center">
  <a href="#instalacija">Instalacija</a> · <a href="docs/README_en.md">English</a>
</p>

<p align="center">
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-blue.svg?style=for-the-badge" alt="MIT License"></a>
  <a href="https://www.python.org/"><img src="https://img.shields.io/badge/Python-3.10+-green.svg?style=for-the-badge&logo=python&logoColor=white" alt="Python 3.10+"></a>
</p>

---

## Šta je Agent Reach?

Agent Reach je CLI koji AI agentu daje pristup sadržaju sa platformi do kojih agent inače ne može da dođe: X/Twitter, Reddit, YouTube, LinkedIn, GitHub, N1 Info i RTS. Agent pokreće jednu komandu, a alat ispisuje jedan JSON objekat (`ok`, `result`, `error.hint`) na stdout — bez parsiranja teksta.

```bash
agent-reach <kanal> <akcija> [argumenti]
```

Primeri koje možete pokrenuti odmah:

```bash
agent-reach channels                          # lista kanala, akcija i parametara
agent-reach news latest                       # najnoviji naslovi: N1 Info + RTS
agent-reach news search Beograd --limit 5     # pretraga N1 Info i RTS članaka
agent-reach read https://n1info.rs/vesti/...  # čitanje članka (kanal se bira po URL-u)
agent-reach youtube subtitle <link> --lang en # titl videa kao tekst
agent-reach github read yt-dlp/yt-dlp         # README repozitorijuma sa metapodacima
agent-reach web search "python asyncio"       # web pretraga preko Exa
```

## Šta agent dobija

Ugrađena pretraga i čitanje stranica (Claude Code, Codex, OpenClaw i slični agenti) ne pokrivaju:

- **Sadržaj iza prijave** — pretraga i profili na X/Twitter-u, Reddit postovi sa komentarima, LinkedIn oglasi za posao.
- **Video i audio** — YouTube metapodaci, titlovi (ručni i automatski) i transkript govora u tekst.
- **Srpske vesti** — N1 Info i RTS nemaju sopstvenu pretragu; tu pretragu pokriva Agent Reach preko Exa i vraća naslove i članke očišćene od navigacije i kolačića.
- **Srpski poslovi i finansiranje startapa** — oglasi sa Infostud-a, Startita i Joberty-ja (uklj. filtere za remote poslove) i zvanični programi Fonda za inovacionu delatnost sa iznosima i uslovima.
- **Struktuirani podaci** — GitHub repozitorijumi, issue-i i PR-ovi sa komentarima, umesto sirovog HTML-a.

## Kanali

Ovaj fork dodaje srpske kanale i `tiktokcharts` (TikTok trend lista preko javnog sajta); svetski kanali (YouTube, GitHub, Instagram…) su ista komanda kao u upstream projektu i na kraju su, kao dodatni. Komanda `agent-reach channels` vraća sve kanale na vašoj instalaciji, sa akcijama i parametrima.

Nivoi: **podrazumevano** (radi odmah posle instalacije), **opciono** (`agent-reach add <kanal>`), **eksperimentalno** (radi, ali platforme aktivno blokiraju automatizaciju i kanal može da prestane da radi bez najave).

### Srpski kanali

#### news — srpske vesti (N1 Info + RTS)

Pretraga i čitanje članaka N1 Info i RTS-a. Ni jedan sajt nema sopstvenu javnu pretragu, pa je pokriva Agent Reach.

- `latest [limit]` — najnoviji naslovi: N1 Info RSS + naslovna strana RTS-a (jedan na drugi nadovezani; ako jedan izvor padne, drugi i dalje radi).
- `search <query> [limit]` — pretraga članaka preko Exa-a, ograničena na `n1info.rs` i `rts.rs`.
- `read <url>` — pun tekst članka, očišćen od navigacije i kolačića; ako je izvučeni tekst prekratak, pokušava se ponovo preko web rute.

```bash
agent-reach news latest --limit 10
agent-reach news search Beograd --limit 5
agent-reach read https://n1info.rs/vesti/...
```

#### infostud — poslovi u Srbiji (Poslovi.infostud.com)

Najveći srpski oglasnik za posao. Pretraga ide preko sajtovih sopstvenih slug URL-ova (`/oglasi-za-posao-<query>?scope=full`), sa podržanim đakovima (č→c, đ→dj, š→s).

- `search <query> [limit]` — oglasi za posao: naslov, firma, lokacija, plata (RSD), kategorija, datum objave.
- `read <url>` — pun oglas: opis posla, plata, firma, lokacija, rok za prijavu, smena, da li je potreban CV, remote/hybrid oznake.

```bash
agent-reach infostud search "python developer" --limit 5
agent-reach infostud read https://poslovi.infostud.com/posao/.../770923
```

#### startit — IT poslovi (Startit Poslovi)

IT oglasnik Startit centra: programerski i tehnički poslovi, često iz međunarodnih kompanija sa kancelarijama u Srbiji.

- `latest [limit] [rad] [senioritet]` — najnoviji oglasi. Filteri: `rad` = `remote` | `hibrid` | `onsite`; `senioritet` = `junior` | `medior` | `senior` | `staff` | `menadzment`.
- `search <query> [limit]` — pretraga po ključnoj reči (naslov i tagovi).
- `read <url>` — pun opis posla, rok za prijavu, lokacija i eksterni link za prijavu.

```bash
agent-reach startit latest --rad remote
agent-reach startit latest --senioritet senior --limit 5
agent-reach startit search embedded
```

Napomena: remote oglasi na Startitu su retki — kada ih nema, komanda vraća jasan `NOT_FOUND`, a za remote koristite Joberty filter ispod.

#### joberty — IT poslovi (Joberty)

Joberty je svetski IT oglasnik sa jakom prisutnošću u Srbiji. Sajt je SPA, ali podatke daje preko javnog JSON API-ja (`backend.joberty.com`) — bez prijave i bez ključeva.

- `search <query> [limit] [location] [domain] [seniority] [days]` — pretraga po ključnoj reči (naslov, opis, tehnologije).
  - `location` — grad, npr. `Belgrade (Serbia)`, `Novi Sad (Serbia)`, ili `Remote (Serbia)` za remote poslovi za kandidate u Srbiji.
  - `domain` — oblast: `DevOps`, `Backend`, `Frontend`, `Fullstack`, `QA`, `Mobile`, `Cyber security`, `Data Science`…
  - `seniority` — `Internship` | `Junior` | `Intermediate` | `Senior`.
  - `days` — starost oglasa: `1D` | `3D` | `7D` | `15D`.
- `latest [limit] [...]` — najnoviji oglasi, isti filteri.
- `read <url>` — pun opis, tehnologije, senioritet, gradovi, website kompanije, rok trajanja i link za prijavu.

```bash
agent-reach joberty search engineer --location "Remote (Serbia)"
agent-reach joberty latest --domain DevOps --days 7D
agent-reach joberty read https://www.joberty.com/sr/job/.../84006
```

#### startutfunds — finansiranje startapa u Srbiji

Koji fondovi i programi daju novac startapima u Srbiji — zvanični izvor (Fond za inovacionu delatnost) plus pretraga ostalih izvora.

- `programs` — spisak svih zvaničnih FID programa sa linkovima: Mini Grants, Matching Grants, Serbia Ventures (do 5.000.000 EUR po fondu preduzetničkog kapitala), Serbia Ventures AI, AI vaučeri, Inovacioni vaučeri, Katapult, Smart Start, ExpoTech, GovTech, Program transfera tehnologije, Startap centri, Inovaciona akademija.
- `search <query> [limit]` — pretraga preko Exa-a, ograničena na srpske izvore finansiranja: `startap.gov.rs` (Startap Portal), `badideas.fund` (kvartalni izveštaji o finansiranju), `ventu.rs`, `fakturko.io`, `forbes.n1info.rs`, `startech.org.rs`.
- `read <url>` — stranica programa: iznos finansiranja, uslovi podobnosti, opis i rokovi.

```bash
agent-reach startutfunds programs
agent-reach startutfunds read https://www.inovacionifond.rs/lat/program/serbia-ventures
agent-reach startutfunds search "seed fond za startape"
```

Private VC fondovi (Fifth Quarter Ventures, Cyberfoils, Green Ventures…) nemaju javnu bazu podataka; za njih koristite `startutfunds search` ili `web search`.

#### kupujemprodajem — oglasnik (eksperimentalno)

Najveći srpski oglasnik (KP). Podaci se čitaju iz sajtovog SSR JSON-a (`__NEXT_DATA__`).

- `search <query> [limit]` — oglasi: naslov, cena, lokacija, kratak opis.
- `read <url>` — pun oglas: cena, lokacija, opis, specifikacije (kod automobila: godište, kubikaža, km, gorivo).

```bash
agent-reach kupujemprodajem search "skuter" --limit 5
agent-reach kupujemprodajem read https://www.kupujemprodajem.com/oglas/...
```

Ograničenja: robots.txt sajta ograničava AI crawlere — ovo je lična upotreba niskog intenziteta (namerna odluka autora forka, decembar 2026); sajt koristi Cloudflare, pa kanal može da prestane da radi.

#### polovniautomobili — polovni automobili (eksperimentalno)

Polovni automobili iz Srbije (polovniautomobili.com). Stranice se čitaju preko Jina Reader-a jer sajt koristi Cloudflare.

- `search <query> [limit]` — oglasi: naslov, cena, lokacija, kratak opis.
- `read <url>` — pun oglas: cena, marko model, godište, kubikaža, km, gorivo, menjač, tip prodavca (privatno lice / diler), opis i oprema.

```bash
agent-reach polovniautomobili search "golf 7" --limit 5
agent-reach polovniautomobili read https://www.polovniautomobili.com/...
```

### tiktokcharts — TikTok trending pesme (eksperimentalno)

TikTok ne objavljuje javnu listu pesama, pa se trend lista čita sa sajta Tokchart. Stranice idu preko Jina Reader-a jer sajt blokira obične HTTP klijente; besplatna lista pokriva top 10 pesama sveta i osvežava se dnevno.

- `top [limit]` — trenutno najpopularnije pesme na TikToku: mesto, naziv i izvođač, žanr i pomeraj u odnosu na juče.

```bash
agent-reach tiktokcharts top
agent-reach tiktokcharts top --limit 3
```

### Dodatni kanali (svetski)

Iste komande kao u upstream projektu; koriste se kada agentu ne treba srpski sadržaj.

| Kanal | Nivo | Šta radi | Šta treba |
|---|---|---|---|
| github | podrazumevano | pretraga repozitorijuma, README, issue/PR sa komentarima | ništa |
| youtube | podrazumevano | metapodaci, pretraga, titlovi, govor u tekst | `transcribe` traži Groq ili OpenAI ključ |
| web | podrazumevano | web pretraga (Exa) i čitanje stranica (Jina Reader, rezerva Exa) | ništa |
| v2ex | podrazumevano | vruće teme, nodovi, teme sa odgovorima, korisnici | ništa |
| bilibili | podrazumevano | pretraga, metapodaci, trending, titlovi | titlovi traže prijavu (QR) |
| reddit | opciono | pretraga postova, čitanje teksta/komentara, subreddit | prijava |
| linkedin | opciono | pretraga poslova, detalji oglasa | javni oglasi bez prijave; pretraga traži prijavu |
| twitter | eksperimentalno | pretraga tvitova, profili, tvitovi korisnika, niti | prijava |
| facebook | eksperimentalno | pretraga, profili stranica | prijava |
| instagram | eksperimentalno | pretraga korisnika, profili, objave korisnika | prijava |

## Instalacija

Pošaljite ovu poruku svom agentu:

```
Instaliraj Agent Reach: https://raw.githubusercontent.com/acailic/agent-domet/main/docs/install.md
```

Ista poruka pokriva i instalaciju i nadogradnju. Agent sve radi sam; tokom procesa može da vas pita:

- **Dozvola za izvršavanje komandi** — ako agent kaže da ne može da pokreće komande, uključite to u njegovim podešavanjima.
- **uv** — mali alat za instalaciju CLI programa, bez administratorske lozinke. Ako ga nemate, agent ga prvo instalira i javi vam.
- **Dodatni kanali** — posle instalacije agent prikazuje šta je uključeno (news, github, youtube, web) i šta još može da se doda.

Zahtevi: Python 3.10 ili noviji; macOS, Linux ili Windows.

> ⚠️ Paket `agent-reach` na PyPI-ju nije ovaj projekat. Instalirajte isključivo preko `install.md` sa GitHub-a.

## Upravljanje

Sve što Agent Reach instalira — alati kanala, prijave, podešavanja — nalazi se u `~/.agent-reach/`. Zato je svaka operacija jedna komanda:

| Komanda | Šta radi |
|---|---|
| `agent-reach doctor --text` | status svih kanala i verzije alata (bez mreže) |
| `agent-reach check --text` | uživo testira kanale; `--search` testira samo pretragu |
| `agent-reach add <kanal>` | uključuje kanal i instalira njegove zavisnosti |
| `agent-reach remove <kanal>` | isključuje kanal i briše alate i prijave koje koristi samo on |
| `agent-reach login <kanal>` | otvara prozor za prijavu, koju obavljate sami |
| `agent-reach logout <kanal>` | briše sačuvanu prijavu za taj kanal |
| `agent-reach configure groq-key` | unos Groq ključa (za transkripciju) |
| `agent-reach update` | nadograđuje program, alate kanala i skill |
| `agent-reach uninstall --dry-run` | prikazuje šta bi bilo obrisano, pre brisanja |

Agentu možete reći i običnim jezikom: „dodaj reddit", „pogledaj status Agent Reach", „obriši prijavu za linkedin", „nadogradi Agent Reach" — agent će to prevesti u odgovarajuću komandu.

## Kako radi

Svaka akcija ima uređenu listu alata; ako primarni alat ne uspe, pokušava se sledeći. Komanda za agenta ostaje ista bez obzira na to koji je alat trenutno u upotrebi.

```mermaid
flowchart LR
    A[Agent] -->|agent-reach kanal akcija| B[Agent Reach]
    B --> C{redom pokušava}
    C -->|primarni alat| D[alat 1]
    C -->|rezerva| E[alat 2]
    D --> F[rezultat]
    E --> F
    F --> A
```

Primeri: `web read` prvo ide na Jina Reader, pa na Exa; `github` prvo pokušava `gh` CLI, pa GitHub API; `news read` prvo parsira stranicu direktno, a ako je izvučeni tekst prekratak, pokušava ponovo kroz web rutu. Konkretan alat možete forsirati sa `--backend <ime>`; `--backend public-web` koristi samo javne rute, bez namenskog pregledača.

## Bezbednost

- **Samo čitanje** — pretraga i čitanje; bez objavljivanja, komentarisanja, lajkova i poruka.
- **Nikad ne traži vašu lozinku** i ne prijavljuje se umesto vas. Neke platforme preuzimaju postojeću prijavu iz vašeg Chrome-a, i to samo za taj sajt. Kada je potrebna nova prijava, otvara se poseban prozor i prijavljujete se sami.
- **Namenski pregledač je dostupan samo sa vašeg računara** — druge mašine ne mogu da mu pristupe.
- **Preporuka: koristite sporedni nalog.** Preuzeta prijava je obično sa glavnog naloga, a platforme mogu da ograniče automatizovani pristup. Recite agentu ako želite drugi nalog.
- **Ključeve ne šaljite u čet** — unesite ih sami u terminalu, npr. `agent-reach configure groq-key`.

Više o sesijama i prijavama: [sessions.md](agent_reach/skill/references/sessions.md). Rešavanje problema: [troubleshooting.md](docs/troubleshooting.md).

### Brisanje

`agent-reach uninstall --dry-run` prvo prikazuje listu svega što bi bilo obrisano, a briše tek posle vaše potvrde. Briše se samo ono što je Agent Reach instalirao — vaši fajlovi i pregledač ostaju netaknuti.

## Razvoj

```bash
git clone https://github.com/acailic/agent-domet.git
cd Agent-Reach
python3 -m venv .venv && source .venv/bin/activate
pip install -c constraints.txt -e ".[dev]"
pytest tests -q
```

Za puni integracioni test u izolovanom okruženju (privremeni venv i `HOME`): `./test.sh`.

## Zahvalnost

Agent Reach je fork projekta [Panniantong/Agent-Reach](https://github.com/Panniantong/Agent-Reach), sa dodatim `news` kanalom i srpskom lokalizacijom README-a.

Korišćeni alati: [OpenCLI](https://github.com/jackwener/opencli) · [yt-dlp](https://github.com/yt-dlp/yt-dlp) · [Jina Reader](https://github.com/jina-ai/reader) · [Exa](https://exa.ai) · [GitHub CLI](https://cli.github.com) · [uv](https://docs.astral.sh/uv/)

## Povratne informacije

Prijave grešaka i predlozi: [GitHub Issues](https://github.com/acailic/agent-domet/issues).

## Licenca

[MIT](LICENSE)