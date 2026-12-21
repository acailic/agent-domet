# Novi srpski izvori za Agent Reach i nalazi u postojećim kanalima (2026-12-18)

Dopuna istraživanja `2026-12-17-persona-search-needs.md`. Ono je gledalo profesionalne
persone (developeri, arhitekte, marketing, PM); ovo gleda **svakodnevne potrebe korisnika u
Srbiji** i proverava postojeće kanale uživo. Svaki izvor je proveren živim HTTP pozivom
18.12.2026 (status, tip odgovora, robots.txt). Oznaka **(hipoteza)** znači procenu autora,
ne proveren podatak.

## 1. Kratak rezime

- **Najveći dobitak za najviše ljudi:** planirana isključenja struje (EPS Distribucija),
  zvanični kurs dinara (NBS), vreme + upozorenja + kvalitet vazduha, i više medija u `news`
  kanalu. Sve četiri rute rade javno, bez ključa i bez prijave.
- **Ćirilica je bila slepa tačka:** `infostud search "програмер"` je vraćao `BAD_INPUT`
  („query has no searchable characters“) jer je slug brisao ćirilicu; isti kod koristi
  `helloworld`. **Popravljeno u ovoj sesiji** (`cyrillic_to_latin` u `utils/text.py`).
  Obrnut problem postoji na data.gov.rs: tamo pretraga radi **samo** ćirilicom.
- **Exa ograničenje gasi ceo kanal na sat vremena:** kada besplatni Exa MCP vrati limit na
  `search`, dispečer upisuje cooldown za ceo kanal (`dispatch._remember` → `cooldowns`), pa
  i `news latest` / `factcheck latest` (RSS, ne Exa) vraćaju `RATE_LIMITED` 3600 s.
  Reprodukovano uživo. Predlog ispravke u sekciji 3.
- Kupindo/Limundo pretraga i JN portal su zabranjeni u robots.txt; Halo oglasi, Cenoteka,
  AMSS i aerodrom vraćaju 403 — ne graditi, ili samo eksperimentalno.

## 2. Nalazi u postojećim kanalima

| # | Kanal | Nalaz | Dokaz (18.12.2026) | Status |
|---|---|---|---|---|
| 1 | `infostud`, `helloworld` | Ćirilični upit odbijen kao `BAD_INPUT` | `infostud search "програмер"` → `BAD_INPUT` | **popravljeno**, testovi u `test_infostud_channel.py` |
| 2 | dispečer (svi kanali sa Exa pretragom) | Exa limit na `search` pauzira ceo kanal 1 h, i RSS `latest` | `news search` → Exa limit; zatim `news latest` → `RATE_LIMITED`, hint „Wait 3532 seconds“ | **popravljeno**, sekcija 3 |
| 3 | `infostud` | Opšti upiti vraćaju nerelevantne oglase | `search programer` → „Prodajni savetnik“ ×3 (352 rezultata); `search developer` → „Growth Marketing Manager“; `php programer` je tačan | **urađeno** (18.12.2026): sajt traži po celom tekstu i ređa po datumu (`sort=relevance` ništa ne menja); `search` sada preuređuje po poklapanju naslova, pozicije i tagova i čita do tri strane |
| 4 | `helloworld wage` | Ćirilični ili fonetski nazivi pozicija ne nalaze ništa | `wage "бекенд девелопер"` → `NOT_FOUND` (slug `bekend-developer`) | dokumentovano u tutorijalu; moguće: mapa srpskih naziva → engleskih |
| 5 | `startutfunds programs` | Sajt Fonda sporo odgovara | prvi poziv `TIMEOUT`, drugi sa `--timeout 60` uspeo (14 programa) | predlog: veći podrazumevani timeout za tu akciju |
| 6 | `news latest` | N1 feed meša englesko izdanje (`n1info.rs/english/...`) | prvi naslov u mešanoj listi bio je na engleskom | predlog: filtrirati `/english/` ili dodati `lang` parametar |
| 7 | `joberty` | Kombinacija filtera lako da 0 rezultata, a `NOT_FOUND` je konačan kod | `--domain DevOps --days 7D` → `NOT_FOUND` (API: 2 DevOps oglasa ukupno) | očekivano; README primer zameniti onim koji vraća rezultate |

## 3. Exa cooldown po provajderu, ne po kanalu (**urađeno** 18.12.2026: `web.EXA_SCOPE`, `dispatch.pause_provider`)

Danas (`agent_reach/runtime/dispatch.py`): svaki `RATE_LIMITED` iz bilo koje akcije upisuje
`cooldowns[<kanal>]`, a `cooldown(<kanal>)` blokira sve akcije tog kanala 3600 s. To je
ispravno za platforme sa nalogom (X, Reddit), ali ne i kada limit dolazi od Exa-e, servisa
koji deli više kanala, dok `latest`/`read` idu direktno na sajtove.

Predlog (mali, izolovan):

1. `web._exa_error` za limit postavlja oznaku provajdera (npr. `ReachError(..., scope="exa")`
   ili poseban kod u `hint`).
2. `_remember` za takvu grešku upisuje `cooldowns["provider:exa"]` umesto `cooldowns[<kanal>]`.
3. `_exa_call` pre mrežnog poziva proverava `cooldown("provider:exa")` i odmah vraća
   `RATE_LIMITED` (bez trošenja limita), za **sve** kanale koji koriste Exa.
4. Testovi: limit u `news search` ne blokira `news latest`; drugi Exa kanal (`factcheck search`)
   je odmah blokiran; postojeći cooldown testovi za platforme ostaju zeleni.

Dodatno (opciono): `agent-reach configure exa-key` — Exa nudi besplatan nalog sa sopstvenim
limitom (poruka greške to i kaže: `https://mcp.exa.ai/mcp?exaApiKey=...`). Ključ bi se čuvao
kao i ostali (`groq-key`, `github-token`).

## 4. Novi izvori — provereno uživo

### 4.1 Svakodnevni život (najširi krug korisnika)

| Predlog kanala | Izvor | Provera | robots.txt | Ruta | Nivo |
|---|---|---|---|---|---|
| `struja` (**urađeno**, 18.12.2026) | EPS Distribucija — planirana isključenja | `elektrodistribucija.rs/planirana-iskljucenja-beograd/Dan_0_Iskljucenja.htm` → 200, HTML tabela (ćirilica): opština, vreme, ulice; `Dan_0`…`Dan_3` = danas…+3 dana; regioni `planirana-iskljucenja-srbija/{NoviSad,Kragujevac,Nis,Kraljevo}_Dan_0_Iskljucenja.htm` → 200 | nema (`/robots.txt` vraća stranicu greške) | statični HTML | default |
| `kurs` | NBS — zvanična kursna lista | `webappcenter.nbs.rs/ExchangeRateWebApp/ExchangeRate/IndexByDate?...` → 200, lista br. 241 sa srednjim kursom (EUR 117,7827), uz CSV/XML izvoz | — | HTML/CSV | default |
| `kurs` (rezerva) | kurs.resenje.org (nezvaničan API nad NBS podacima) | `/api/v1/currencies/eur/rates/today` → 200 JSON: `exchange_middle` 117.786, kupovni/prodajni, efektiva | — | JSON | rezervni backend |
| `vreme` | Open-Meteo (prognoza + geokodiranje) | `api.open-meteo.com/v1/forecast` → 200 JSON; geokodiranje `Kragujevac` sa `language=sr` → `country_code: RS`, opština | — | JSON, bez ključa (besplatni API samo za nekomercijalnu upotrebu, do 10.000 poziva dnevno, podaci pod CC BY 4.0 — provereno na open-meteo.com/en/terms 18.12.2026) | default |
| `vreme upozorenja` | Meteoalarm — feed za Srbiju | `feeds.meteoalarm.org/api/v1/warnings/feeds-serbia` → 200 JSON (`warnings`) | — | JSON | default |
| `vreme vazduh` | Open-Meteo Air Quality | `air-quality-api.open-meteo.com/v1/air-quality` → 200: Beograd PM2.5 94,4 µg/m³, EAQI 82 u trenutku provere | — | JSON | default |
| — | RHMZ (hidmet.gov.rs) | stranice 200, ali podaci se iscrtavaju skriptom; `prognoza_gradovi.php` → 404 | dozvoljeno sve | JS | samo `read` preko web kanala |
| — | BVK kvarovi | `bvk.rs/kvarovi-na-mrezi/` → 200, ali poslednji unos 29.09.2026 — zastarelo | dozvoljeno | HTML | ne graditi dok se ne nađe ažuran izvor |

Primeri komandi (predlog):

```bash
agent-reach struja iskljucenja beograd --dan 1 --ulica "Nemanjina"
agent-reach kurs danas eur
agent-reach vreme prognoza Kragujevac
agent-reach vreme vazduh Beograd
agent-reach vreme upozorenja
```

### 4.2 Država i javni podaci

| Predlog | Izvor | Provera | robots.txt | Napomena |
|---|---|---|---|---|
| `opendata` | data.gov.rs (uData API) | `/api/1/datasets/?q=` → 200 JSON, 3556 skupova; **`q=budzet` → 0, `q=буџет` → rezultati** | nema | upit transliterovati latinica → ćirilica (`lj`, `nj`, `dž` su dvoznaci, prihvatljiva aproksimacija) |
| `zakoni` | Pravno-informacioni sistem RS | početna 200 | `/robots.txt` preusmerava (302); sadrži `Allow: /eli/rep/*` | čitanje po ELI linku; pretraga preko Exa-e ograničene na domen; 18.12.2026: i ELI stranica je JavaScript aplikacija (ista ljuska od 13 KB), pa tekst zakona traži pregledač |
| `euprava` | eUprava (opisi usluga, postupci) | početna 200, 127 KB HTML | nije nađen | „kako da izvadim…“ pitanja; pretraga preko Exa-e po domenu |
| — | sr.wikipedia API | `w/api.php?action=query&list=search` → 200 JSON | — | korisno, ali agenti već imaju opšti web |
| — | Portal sudova (portal.sud.rs) | 200 | — | praćenje predmeta po broju — lični podaci, kasnije |
| — | APR | React SPA; finansijski izveštaji iza captcha-e | — | ne graditi (vidi prethodno istraživanje) |
| — | Portal javnih nabavki (jnportal.ujn.gov.rs) | 200 | **`Disallow: /`** (osim početne) | ne graditi |

### 4.3 Mediji — proširenje `news` kanala

RSS proveren (200, `application/rss+xml` ili `text/xml`):

| Izvor | Feed | robots.txt | Profil |
|---|---|---|---|
| Politika | `politika.rs/rss/` | **`*`: zabranjeno `*/rss`** (uz `/api/v1`, `*/CKEditor`, `/swift`; `Crawl-delay: 2`) — provera 21.12.2026; 18.12. je pogrešno pročitano kao samo `/api/v1`, pa je feed bio dodat u `news` i 21.12. uklonjen | dnevni list; čitanje i pretraga, bez feeda |
| Blic | `blic.rs/rss/danasnje-vesti` | `Allow: /` | dnevni list |
| B92 | `b92.net/info/rss/vesti.xml` | `*`: zabranjeno samo `/ajax` | portal |
| Nedeljnik | `nedeljnik.rs/feed/` | — | nedeljnik |
| Insajder | `insajder.net/feed` | **zabranjuje ClaudeBot, GPTBot, anthropic-ai — izostavljen** | istraživačko |
| KRIK | `krik.rs/feed/` | dozvoljeno sve | istraživačko |
| CINS | `cins.rs/feed/` | dozvoljeno sve | istraživačko |
| Cenzolovka | `cenzolovka.rs/feed/` | — | mediji, sloboda govora |
| Radar | `radar.nova.rs/feed/` | — | nedeljnik |
| Netokracija | `netokracija.rs/feed` | — | tehnologija, startapi |
| Bizlife | `bizlife.rs/feed/` | — | biznis |
| Ozon Press | `ozonpress.net/feed/` | — | lokalno (Čačak) |

Nisu radili: eKapija i Južne vesti (403), 021.rs (`/rss` → 404, verovatno druga putanja),
Euronews Srbija i Novosti (`/rss` vraća HTML, ne feed). Predlog: dodati izvore kao nove
vrednosti `--source` (npr. `politika`, `blic`, `b92`, `krik`, `cins`, `insajder`) i grupe
(`--source istrazivacko` = BIRN + KRIK + CINS + Insajder) **(hipoteza o korisnosti grupa)**.

### 4.4 Kupovina, saobraćaj — ne graditi sada

| Izvor | Provera | Razlog |
|---|---|---|
| Kupindo / Limundo | 200 | robots.txt: `Disallow: /pretraga.php`, `/pretraga` — pretraga zabranjena |
| Halo oglasi | 403 | Cloudflare; samo eksperimentalno preko Jina rute |
| Cenoteka (cene u marketima) | 403 | isto |
| AMSS (granični prelazi, stanje puteva) | 403 | isto |
| Aerodrom Nikola Tesla (beg.aero) | 403 | isto |
| Srbijavoz | 200, robots dozvoljava sve (`webapi1.srbvoz.rs` nema robots.txt) | provereno 18.12.2026: stanice daje JSON (`/RedvoznjeSV/api/stanica/?term=`), presedanja `api/presedanje`, a direktni vozovi su na `/direktni/<od>/<šifra>/<do>/<šifra>/<dd.mm.yyyy>/<hhmm>/sr`; za Beograd Centar → Novi Sad stranica i API nisu vratili nijedan voz, pa izvor nije pouzdan za kanal dok se to ne razjasni |

## 5. Rangiranje (vrednost × izvodljivost, 1–5)

| # | Predlog | V | I | V×I | Za koga |
|---|---|---|---|---|---|
| 1 | Exa cooldown po provajderu (ispravka) — **urađeno** | 5 | 5 | 25 | svi koji koriste `news`/`factcheck` |
| 2 | `struja` (EPS isključenja) — **urađeno** | 5 | 5 | 25 | svako domaćinstvo |
| 3 | `news` + 10 izvora — **urađeno** (Insajder izostavljen: robots.txt zabranjuje ClaudeBot/GPTBot) | 4 | 5 | 20 | čitaoci vesti, PR, marketing |
| 4 | `kurs` (NBS + rezerva) — **urađeno** | 4 | 5 | 20 | svi; cene, plate u EUR |
| 5 | `vreme` (prognoza, upozorenja, vazduh) — **urađeno** | 4 | 5 | 20 | svi; zimi zagađenje vazduha |
| 6 | `opendata` (data.gov.rs) — **urađeno** | 3 | 5 | 15 | novinari, istraživači, analitičari |
| 7 | `infostud` rangiranje po relevantnosti — **urađeno** | 4 | 4 | 16 | tražioci posla |
| 8 | `poslodavac` (iz prethodnog istraživanja) | 4 | 4 | 16 | tražioci posla |
| 9 | `zakoni` | 4 | 3 | 12 | svi; pravna pitanja |
| 10 | `euprava` | 4 | 3 | 12 | svi; administrativni postupci |
| 11 | Srbijavoz red vožnje | 3 | 2 | 6 | putnici |

Svaki novi kanal prati pravila iz `CLAUDE.md`: `Channel` podklasa, `make_item`, `ReachError`,
testovi sa offline fiksturama, upis u `onboarding.py` (oba izdanja izveštaja),
`capabilities.md`/`capabilities_en.md`, README (srpski prvo), `docs/README_en.md`, `llms.txt`.
Pre implementacije ponovo proveriti robots.txt i upisati datum u docstring modula.

## 6. Izvori (provereno 18.12.2026)

1. EPS Distribucija — planirana isključenja, Beograd: https://elektrodistribucija.rs/planirana-iskljucenja-beograd/Dan_0_Iskljucenja.htm
2. EPS Distribucija — planirana isključenja, Novi Sad: https://elektrodistribucija.rs/planirana-iskljucenja-srbija/NoviSad_Dan_0_Iskljucenja.htm
3. NBS — kursna lista po datumu: https://webappcenter.nbs.rs/ExchangeRateWebApp/ExchangeRate/IndexByDate
4. kurs.resenje.org API: https://kurs.resenje.org/api/v1/currencies/eur/rates/today
5. Open-Meteo prognoza: https://api.open-meteo.com/v1/forecast
6. Open-Meteo geokodiranje: https://geocoding-api.open-meteo.com/v1/search
7. Open-Meteo kvalitet vazduha: https://air-quality-api.open-meteo.com/v1/air-quality
8. Meteoalarm — Srbija: https://feeds.meteoalarm.org/api/v1/warnings/feeds-serbia
9. data.gov.rs API: https://data.gov.rs/api/1/datasets/
10. Pravno-informacioni sistem RS: https://www.pravno-informacioni-sistem.rs/
11. eUprava: https://euprava.gov.rs/
12. BVK — kvarovi na mreži: https://www.bvk.rs/kvarovi-na-mrezi/
13. RSS feedovi iz tabele u 4.3 (Politika, Blic, B92, Nedeljnik, Insajder, KRIK, CINS, Cenzolovka, Radar, Netokracija, Bizlife, Ozon Press)
14. robots.txt: kupindo.com, limundo.com, jnportal.ujn.gov.rs, bvk.rs, hidmet.gov.rs, politika.rs, b92.net, blic.rs, krik.rs, cins.rs
