<h1 align="center">AIvidi</h1>

<p align="center">
  <strong>Srpski internet za AI agente</strong><br>
  Vesti, poslovi i plate, nekretnine, isključenja struje, kurs NBS i otvoreni podaci — kroz jedan CLI.
</p>

<p align="center">
  <a href="#brzi-početak">Brzi početak</a> · <a href="#šta-pokriva">Šta pokriva</a> · <a href="docs/kanali.md">Kanali</a> · <a href="docs/tutorials.md">Tutorijali</a> · <a href="#bezbednost">Bezbednost</a> · <a href="docs/README_en.md">English</a>
</p>

<p align="center">
  <a href="https://github.com/acailic/aividi/actions/workflows/pytest.yml"><img src="https://github.com/acailic/aividi/actions/workflows/pytest.yml/badge.svg" alt="CI"></a>
  <a href="https://www.python.org/"><img src="https://img.shields.io/badge/Python-3.10+-blue.svg" alt="Python 3.10+"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-blue.svg" alt="MIT License"></a>
</p>

---

**AIvidi** (komanda: `aividi`; stari naziv `agent-reach` i dalje radi) daje AI agentima (Claude Code, Codex, Cursor…) pristup srpskim izvorima koje ugrađena web pretraga slabo pokriva. Pitate običnim rečima, a agent pokreće jednu komandu i dobija strukturiran JSON.

- **15 srpskih kanala**, bez prijave i bez API ključa.
- **Latinica i ćirilica** — isključenja struje, otvoreni podaci, vreme i pretraga poslova prihvataju oba pisma.
- **Samo čitanje** — ne objavljuje, ne komentariše i ne šalje poruke.
- **I za ljude** — uz `--text` isti rezultat dobijate kao čitljiv ispis u terminalu.

## Brzi početak

1. Pošaljite ovu poruku svom AI agentu:

   ```
   Instaliraj AIvidi: https://raw.githubusercontent.com/acailic/aividi/main/docs/install.md
   ```

2. Kad agent potvrdi instalaciju, pitajte ga, na primer:

   - „Da li sutra nestaje struja u Nemanjinoj?“
   - „Koliko je 500 evra u dinarima po kursu NBS?“
   - „Nađi remote Python poslove u Srbiji i uporedi plate.“
   - „Šta zaposleni kažu o firmi Endava?“
   - „Javi mi kad se pojavi novi stan za izdavanje.“
   - „Šta danas pišu KRIK i CINS?“

## Šta pokriva

| Šta vam treba | Kanal | Izvor |
|---|---|---|
| Vesti iz 17 redakcija | [`news`](docs/kanali.md#news--srpske-i-regionalne-vesti) | N1, RTS, Danas, Politika, Blic, KRIK, CINS, BIRN… |
| Provera činjenica | [`factcheck`](docs/kanali.md#factcheck--provera-činjenica-raskrikavanje--istinomer) | Raskrikavanje, Istinomer |
| Poslovi u Srbiji | [`infostud`](docs/kanali.md#infostud--poslovi-u-srbiji-posloviinfostudcom) · [`startit`](docs/kanali.md#startit--it-poslovi-startit-poslovi) · [`joberty`](docs/kanali.md#joberty--it-poslovi-joberty) · [`helloworld`](docs/kanali.md#helloworld--it-poslovi-i-plate-helloworldrs) | Infostud, Startit, Joberty, HelloWorld.rs |
| Plate u IT-ju po poziciji | [`helloworld`](docs/kanali.md#helloworld--it-poslovi-i-plate-helloworldrs) | HelloWorld.rs |
| Utisci o poslodavcima i intervjuima | [`poslodavac`](docs/kanali.md#poslodavac--utisci-o-poslodavcima-helloworldrs-joberty) | HelloWorld.rs, Joberty |
| Stanovi i kuće, obaveštenja o novim oglasima | [`nekretnine`](docs/kanali.md#nekretnine--nekretnine-u-srbiji-4zidars-cityexpert-nekretniners) | 4zida.rs, CityExpert, nekretnine.rs |
| Planirana isključenja struje po ulici | [`struja`](docs/kanali.md#struja--planirana-isključenja-struje-eps-distribucija) | EPS Distribucija |
| Zvanični kurs dinara i preračunavanje | [`kurs`](docs/kanali.md#kurs--kursna-lista-nbs) | Narodna banka Srbije |
| Prognoza, kvalitet vazduha, upozorenja | [`vreme`](docs/kanali.md#vreme--prognoza-kvalitet-vazduha-i-upozorenja) | Open-Meteo, RHMZ (Meteoalarm) |
| Neradni dani, spajanje vikenda, školski raspusti | [`praznici`](docs/kanali.md#praznici--praznici-neradni-dani-i-školski-raspusti) | Zakon o praznicima, pravilnici o školskom kalendaru |
| Rezultati i tabele: Zvezda, Partizan, reprezentacija | [`sport`](docs/kanali.md#sport--rezultati-raspored-i-tabele) | TheSportsDB |
| Otvoreni podaci državnih organa | [`opendata`](docs/kanali.md#opendata--portal-otvorenih-podataka-datagovrs) | data.gov.rs |
| Bespovratna sredstva i fondovi za startape | [`startutfunds`](docs/kanali.md#startutfunds--finansiranje-startapa-u-srbiji) | Fond za inovacionu delatnost, Startap Portal |
| Oglasi i polovni automobili | [`kupujemprodajem`](docs/kanali.md#kupujemprodajem--oglasnik-eksperimentalno) ⚠️ · [`polovniautomobili`](docs/kanali.md#polovniautomobili--polovni-automobili-eksperimentalno) ⚠️ | KupujemProdajem, Polovni automobili |
| Poređenje cena u prodavnicama | [`cene`](docs/kanali.md#cene--poređenje-cena-u-prodavnicama-eksperimentalno) ⚠️ | Kliklak, Gigatron, Tehnomanija, KupujemProdajem |

⚠️ Eksperimentalno: sajt ograničava automatizovan pristup, pa kanal može da prestane da radi bez najave.

Akcije, parametri i ograničenja svakog kanala: **[docs/kanali.md](docs/kanali.md)**.

**Svetski kanali:** web pretraga, YouTube (titlovi i transkript), GitHub, Hacker News, InfoQ i ranjivosti paketa rade odmah; Reddit, LinkedIn, X, Facebook i Instagram dodaju se po potrebi. [Ceo spisak](docs/kanali.md#dodatni-kanali-svetski).

## Primeri iz terminala

![AIvidi u terminalu: dnevni pregled, praznici i sport](docs/assets/demo.gif)

```bash
aividi struja search "Nemanjina" --day sutra --text       # isključenja struje po ulici
aividi kurs convert 500 evra --text                       # preračunavanje po srednjem kursu NBS
aividi joberty search python --location "Remote (Serbia)" # remote poslovi za kandidate u Srbiji
aividi helloworld wage "senior backend developer"         # statistika plata za poziciju
aividi nekretnine watch --query izdavanje                 # samo oglasi kojih ranije nije bilo
aividi opendata search "budžet" --limit 5                 # skupovi podataka sa data.gov.rs
aividi news latest --source istrazivacko --limit 5        # BIRN, KRIK i CINS
aividi read https://n1info.rs/vesti/...                   # bilo koji link, kanal se bira sam
aividi briefing --city Beograd --street Nemanjina --text  # vesti, kurs, vreme i struja odjednom
aividi joberty search python --new --text                 # samo ono što još niste videli
```

Oblik komande je uvek `aividi <kanal> <akcija> [argumenti]`, a `aividi channels` ispisuje sve kanale na vašoj instalaciji. Izlaz je jedan JSON objekat (`ok`, `items`, `error`).

Gotovi recepti, dnevni pregled i automatska obaveštenja: **[Tutorijali](docs/tutorials.md)**.

## Instalacija

Pošaljite ovu poruku svom agentu:

```
Instaliraj AIvidi: https://raw.githubusercontent.com/acailic/aividi/main/docs/install.md
```

Ista poruka pokriva i instalaciju i nadogradnju. Agent sve radi sam; tokom procesa može da vas pita:

- **Dozvola za izvršavanje komandi** — ako agent kaže da ne može da pokreće komande, uključite to u njegovim podešavanjima.
- **uv** — mali alat za instalaciju CLI programa, bez administratorske lozinke. Ako ga nemate, agent ga prvo instalira i javi vam.
- **Dodatni kanali** — posle instalacije agent prikazuje kratku potvrdu: koliko je podrazumevanih kanala instalirano, nekoliko primera šta da ga pitate i kako da proverite status. Šta još može da se doda i punu tabelu mogućnosti dobijate kad zatražite.

Zahtevi: Python 3.10 ili noviji; macOS, Linux ili Windows.

Izveštaj posle instalacije i uputstvo koje vaš agent dobija (skill) postoje na srpskom i engleskom. Podrazumevano prate jezik sistema: srpski za srpske sisteme, engleski za sve ostale. Jezik možete da odredite i promenljivom okruženja `AGENT_REACH_LANG=sr` ili `AGENT_REACH_LANG=en`. Skill je datoteka koju upisuju `aividi setup`, `update` i `skill link`, pa jezik izmenjen kasnije važi od sledećeg pokretanja neke od tih komandi.

> ⚠️ Paket `agent-reach` na PyPI-ju nije ovaj projekat. Instalirajte isključivo preko `install.md` sa GitHub-a.

## Upravljanje

Sve što AIvidi instalira — alati kanala, prijave, podešavanja — nalazi se u `~/.agent-reach/`. Zato je svaka operacija jedna komanda:

| Komanda | Šta radi |
|---|---|
| `aividi doctor --text` | status svih kanala i verzije alata (bez mreže) |
| `aividi check --text` | uživo testira kanale; `--search` testira samo pretragu |
| `aividi add <kanal>` | uključuje kanal i instalira njegove zavisnosti |
| `aividi remove <kanal>` | isključuje kanal i briše alate i prijave koje koristi samo on |
| `aividi login <kanal>` | otvara prozor za prijavu, koju obavljate sami |
| `aividi logout <kanal>` | briše sačuvanu prijavu za taj kanal |
| `aividi configure groq-key` | unos Groq ključa (za transkripciju) |
| `aividi update` | nadograđuje program, alate kanala i skill |
| `aividi uninstall --dry-run` | prikazuje šta bi bilo obrisano, pre brisanja |

Agentu možete reći i običnim jezikom: „dodaj reddit", „pogledaj status AIvidi", „obriši prijavu za linkedin", „nadogradi AIvidi" — agent će to prevesti u odgovarajuću komandu.

## Kako radi

Svaka akcija ima uređenu listu alata; ako primarni alat ne uspe, pokušava se sledeći. Komanda za agenta ostaje ista bez obzira na to koji je alat trenutno u upotrebi.

```mermaid
flowchart LR
    A[Agent] -->|aividi kanal akcija| B[AIvidi]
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
- **Ključeve ne šaljite u čet** — unesite ih sami u terminalu, npr. `aividi configure groq-key`.

Više o sesijama i prijavama: [sessions.md](agent_reach/skill/references/sessions.md). Rešavanje problema: [troubleshooting.md](docs/troubleshooting.md).

### Brisanje

`aividi uninstall --dry-run` prvo prikazuje listu svega što bi bilo obrisano, a briše tek posle vaše potvrde. Briše se samo ono što je AIvidi instalirao — vaši fajlovi i pregledač ostaju netaknuti.

## Razvoj

```bash
git clone https://github.com/acailic/aividi.git
cd agent-domet
python3 -m venv .venv && source .venv/bin/activate
pip install -c constraints.txt -e ".[dev]"
pytest tests -q
```

Za puni integracioni test u izolovanom okruženju (privremeni venv i `HOME`): `./test.sh`.

## Zahvalnost

Ovo je srpsko izdanje projekta [Panniantong/Agent-Reach](https://github.com/Panniantong/Agent-Reach): dodaje srpske kanale, `tiktokcharts` i izveštaj o instalaciji i skill na srpskom i engleskom.

Projekat je nezavisan i nije povezan sa institucijama, medijima i sajtovima čije sadržaje čita. Za važne odluke proverite podatak na izvornom sajtu.

Korišćeni alati: [OpenCLI](https://github.com/jackwener/opencli) · [yt-dlp](https://github.com/yt-dlp/yt-dlp) · [Jina Reader](https://github.com/jina-ai/reader) · [Exa](https://exa.ai) · [GitHub CLI](https://cli.github.com) · [uv](https://docs.astral.sh/uv/)

## Povratne informacije

Nedostaje vam neki srpski izvor ili kanal ne radi? Otvorite [GitHub Issue](https://github.com/acailic/aividi/issues). Za doprinos kodu pogledajte [CONTRIBUTING.md](CONTRIBUTING.md).

## Licenca

[MIT](LICENSE)
