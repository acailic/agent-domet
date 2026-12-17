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

Tabela pokriva kanale dokumentovane u ovom README-u. Komanda `agent-reach channels` vraća sve kanale na vašoj instalaciji, sa akcijama i parametrima.

| Kanal | Nivo | Akcije | Šta treba |
|---|---|---|---|
| news | podrazumevano | `search`, `latest`, `read` — N1 Info i RTS: pretraga, najnoviji naslovi, čitanje članaka | ništa |
| infostud | podrazumevano | `search`, `read` — poslovi u Srbiji (Poslovi.infostud.com): pretraga poslova, čitanje oglasa (plata, firma, lokacija, opis) | ništa |
| startit | podrazumevano | `latest`, `search`, `read` — Startit Poslovi: najnoviji IT oglasi sa filterima `rad` (remote/hibrid/onsite) i `senioritet`, pretraga po ključnoj reči, čitanje oglasa (rok, lokacija, link za prijavu) | ništa |
| joberty | podrazumevano | `search`, `latest`, `read` — Joberty: IT poslovi preko javnog JSON API-ja; pretraga po ključnoj reči, gradu (uklj. `Remote (Serbia)`), domenu i senioritetu; čitanje oglasa sa opisom i linkom za prijavu | ništa |
| startutfunds | podrazumevano | `programs`, `search`, `read` — finansiranje startapa u Srbiji: zvanični programi Fonda za inovacionu delatnost (iznosi, uslovi podobnosti) i pretraga izvora finansiranja | ništa |
| polovniautomobili | eksperimentalno | `search`, `read` — pretraga i čitanje oglasa polovnih automobila (cena, specifikacije, opis) | ništa; sajt koristi Cloudflare, stranice se čitaju preko Jina Reader-a |
| kupujemprodajem | eksperimentalno | `search`, `read` — pretraga i čitanje oglasa (cena, lokacija, opis, specifikacije automobila) | ništa; lična upotreba niskog intenziteta — robots.txt sajta ograničava AI crawlere |
| github | podrazumevano | `search`, `read` — pretraga repozitorijuma, README, issue/PR sa komentarima | ništa |
| youtube | podrazumevano | `read`, `search`, `subtitle`, `transcribe` — metapodaci, titlovi, govor u tekst | `transcribe` traži Groq ili OpenAI ključ |
| web | podrazumevano | `search`, `read` — web pretraga (Exa) i čitanje stranica (Jina Reader, rezerva Exa) | ništa |
| reddit | opciono | `search`, `read`, `subreddit` — pretraga, post sa komentarima, sadržaj subreddita | prijava |
| linkedin | opciono | `jobs`, `read` — pretraga poslova i detalji oglasa | javni oglasi bez prijave; pretraga traži prijavu |
| twitter | eksperimentalno | `search`, `profile`, `tweets`, `thread` — pretraga, profil, tvitovi korisnika, nit | prijava |
| facebook | eksperimentalno | `search`, `profile` — pretraga i profil stranice | prijava |
| instagram | eksperimentalno | `search`, `profile`, `posts` — pretraga korisnika, profil, objave | prijava |

- **podrazumevano** — radi odmah posle instalacije; uklanja se komandom `agent-reach remove <kanal>`.
- **opciono** — uključuje se komandom `agent-reach add <kanal>`; zavisnosti se instaliraju automatski.
- **eksperimentalno** — radi, ali platforme aktivno blokiraju automatizaciju, pa kanal može da prestane da radi bez najave.

Detalji za `news`: `latest` kombinuje N1 RSS i naslovnu stranu RTS-a; `search` koristi Exa sa rezultatima ograničenim na `n1info.rs` i `rts.rs`; `read` parsira stranicu direktno, uz web rezervu ako je izvučeni tekst prekratak.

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