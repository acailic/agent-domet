# Plan: kanali za pretrage po personama (2026-12-17)

**Cilj:** implementirati nove kanale iz istraživanja
`docs/research/2026-12-17-persona-search-needs.md` (12 rangiranih prilika,
vrednost × izvodljivost), u četiri faze — od besplatnih javnih API-ja do
izvora koje treba samo pratiti. Svaki kanal poštuje princip repoa: javne
rute, bez plaćenih zidova, bez zaobilaženja prijava, robots.txt proveren.

**Arhitektura:** postojeći `Channel` ugovor (`agent_reach/channels/base.py`):
subclass sa `name`, `description` (srpski), `level`, `actions` (Action/Param,
`backends` redosled sa fallback-om, `live_test` za `agent-reach check`),
registracija u `ALL_CHANNELS` (`channels/__init__.py`). Rezultati kroz
`make_item` / `ReachError` (`runtime/result.py`); HTTP preko `_fetch` iz
`news.py` ili `httpx` obrasca postojećih kanala; blokirani sajtovi kroz
Jina Reader rutu Web kanala (obrazac: polovniautomobili, kupujemprodajem).

**Tech stack:** Python standard library + postojeće zavisnosti; bez novih
paketa gde je moguće. Testovi: offline fixture po kanalu (`tests/test_<ime>_channel.py`),
`uv run --extra dev pytest` (ceo suite mora ostati zelen, uklj.
`test_channel_contracts.py` i `test_release_policy.py`).

**Pravila rada:** feature grana po fazi (nikad direktno na main); commit tek
kad su offline testovi zeleni; release gate traži žive dokaze po akciji
(`agent-reach check`) — unit testovi nisu dokaz da kanal radi.

---

## Faza 0 — priprema (preduslov)

1. Repo trenutno ima neizcommit-ovane izmene (`README.md`, `channels/news.py`,
   `docs/README_en.md`, `tests/test_news_channel.py`) iz paralelne sesije.
   Prvo njih završiti/commit-ovati ili eksplicitno odvojiti — novi rad ne sme
   da ih pomeša u svoje commit-ove.
2. Otvoriti granu `feat/persona-search-channels` (ili po fazi:
   `feat/phase1-verification-channels` itd.).
3. Za svaki novi sajt pre implementacije: pročitati robots.txt i zabeležiti
   datum provere u docstring modula (obrazac: `helloworld.py`).

## Faza 1 — kanali za verifikaciju (javni API-ji, bez ključa)

> **Status 18.12.2026** (grana `feat/phase1-verification-channels`). Pre implementacije
> ponovo su provereni API-ji i robots.txt:
>
> - `hackernews` — **urađeno**: Algolia API (bez robots.txt; HN zabranjuje samo akcione
>   putanje). Akcije `search`, `top` (umesto posebnog `show` tipa ima `--type show|ask`), `read`.
> - `packagehealth` — **urađeno, samo OSV**: `vulns` i `read`. Akcija `versions` je izostavljena:
>   `api.deps.dev/robots.txt` ima `Disallow: /`, a `pypi.org/robots.txt` zabranjuje
>   `/pypi/*/json`. OSV daje isti advisory pod više id-jeva (GHSA, PYSEC, CVE), pa se spajaju
>   po aliasima.
> - `stackoverflow` — **ne gradi se**: `stackoverflow.com/robots.txt` ima `Disallow: /` za sve
>   i `Content-signal: search=no, ai-train=no`; API nema robots.txt, ali je signal sajta jasan
>   (isti princip kao izostavljeni Insajder).
> - `appreviews` — **ne gradi se**: `itunes.apple.com/robots.txt` zabranjuje `/search*` i
>   `/*/rss/*`, a `apps.apple.com/robots.txt` `*/search?*` i `/api/*`.

Najveća vrednost po jedinici truda; svi API-ji živo provereni 17.12.2026
(u istraživanju). Redosled implementacije: 1.1 → 1.4.

### 1.1 `stackoverflow` (DEV/ARC) — level: default

- **Izvor:** Stack Exchange API 2.3, `GET /2.3/search/advanced`
  (`q`, `tagged`, `accepted`, `sort=votes`, `site=stackoverflow`).
  Besplatno, anonimno; kvota ~300 req/dan po IP bez ključa — poštovati
  `backoff` polje u odgovoru (mapirati na retryable `ReachError`).
- **Akcije:**
  - `search query [--tagged] [--accepted] [--limit=10]` → pitanja sa
    score/accepted statusom; `live_test={"query": "asyncio timeout", "limit": 3}`.
  - `read url` → pitanje + prihvaćen odgovor + top odgovori
    (`/questions/{ids}/answers?filter=withbody`); HTML body očistiti u tekst.
- **`can_handle`:** stackoverflow.com i ostali Stack Exchange domeni
  (opciono: `site` param za ceo SE).
- **Testovi:** fixture JSON odgovora (search + answers), backoff greška,
  prazan rezultat → `NOT_FOUND`, parsiranje HTML body-ja.
- **Rizik:** nizi; API stabilan godinama. Bez ključa je dovoljno za start;
  `needs_key` ne postavljati.

### 1.2 `hackernews` (DEV/ARC/PM) — level: default

- **Izvor:** Algolia HN API, `GET https://hn.algolia.com/api/v1/search`
  (`query`, `tags=story|comment|show_hn`, `numericFilters`). Javan, bez ključa.
- **Akcije:**
  - `search query [--type story|comment|show] [--limit=10]` → priče/komentari
    sa poenima, brojem komentara, URL-om i HN diskusijom;
    `live_test={"query": "postgres", "limit": 3}`.
  - `read url` → stavka + stablo komentara (`/api/v1/items/<id>`), tekst
    preveden iz HTML-a.
- **`can_handle`:** news.ycombinator.com/item?id=…
- **Testovi:** fixture search/items, `show_hn` tag filter, prazan rezultat.
- **Rizik:** nizak; Algolia limit ~10k req/h — dovoljno.

### 1.3 `packagehealth` (DEV/ARC) — level: default

- **Izvori:** OSV `POST https://api.osv.dev/v1/query` (package+version →
  ranjivosti) i deps.dev `GET https://api.deps.dev/v3/...` (verzije,
  deprecated status, licence). Oba anonimno, živo proverena.
- **Akcije:**
  - `vulns package version [--ecosystem pip|npm|...]` → CVE/GHSA lista sa
    fix verzijama; `live_test={"package": "requests", "version": "2.19.0"}`.
  - `versions package [--ecosystem]` → verzije + default/deprecated status
    (deps.dev v3; ecosystem mapirati na deps.dev sistem: PYPI, NPM…).
- **`can_handle`:** osv.dev/vulnerability/… i deps.dev/… URL-ovi.
- **Testovi:** fixture OSV odgovora (sa i bez ranjivosti), nepoznat paket →
  `NOT_FOUND`, pogrešan ecosystem → `BAD_INPUT` kroz `validate_params`.
- **Rizik:** nizak; dva API-ja u jednom kanalu, bez auth.

### 1.4 `appreviews` (PM/MKT) — level: default

- **Izvor:** Apple iTunes customer-reviews RSS/JSON po storefront-u:
  `https://itunes.apple.com/<cc>/rss/customerreviews/id=<appId>/sortBy=mostRecent/json`
  — radi javno i za `rs` (živo provereno). Feed daje ~50 najnovijih po
  stranici; dokumentovati ograničenje u help tekstu.
- **Akcije:**
  - `search app [--store rs|us|…] [--limit=10]` → recenzije (ocena, verzija,
    naslov, tekst, datum). `app` je naziv ili numerički id; naziv rešavati
    preko iTunes Search API (`itunes.apple.com/search?term=…&entity=software`,
    javan) pa uzeti id. `live_test={"app": "whatsapp", "store": "rs", "limit": 3}`.
  - `read url` → App Store stranica aplikacije (osnovni podaci + ocena).
- **`can_handle`:** apps.apple.com/…
- **Testovi:** fixture RSS JSON (uklj. RS), fixture search-by-name, app bez
  recenzija → prazan rezultat/`NOT_FOUND`, nepoznata prodavnica → `BAD_INPUT`.
- **Google Play:** NE graditi u ovoj fazi (nema javnog API-ja za tuđe
  recenzije; nezvanični scraper-i = eksperimentalno, posebna odluka kasnije).
- **Rizik:** nizak za Apple; jedina nepoznanica je stabilnost RSS-a po
  storefront-u — `check` pokriva.

**Izlaz faze 1:** 4 kanala, svi `default`, offline testovi zeleni + živi
`agent-reach check` dokaz po akciji; README/README_en dopune; jedan PR.

## Faza 2 — lokalni izvori + postojeća infrastruktura

> **Status 22.12.2026** (grana `feat/phase2-local-channels`; plan implementacije:
> `docs/superpowers/plans/2026-12-22-phase2-local-channels.md`). Pre implementacije
> ponovo su provereni izvori i robots.txt:
>
> - `poslodavac` — **urađeno na HelloWorld.rs + Joberty**: akcije `reviews company
>   [--limit] [--source helloworld|joberty]`, `search company` i `read <url>` (stranica
>   kompanije sa oba sajta). HelloWorld služi deset kartica utisaka i intervjua po stranici
>   (`/utisci/<pomeraj>`, čitaju se najviše tri). Joberty ima javnu JSON rutu za utiske
>   (`/api/v1/companies/all?search=` pa `/companies/<id>/reviews`), ali bez prijave daje samo
>   dva najnovija utiska jedne vrste i ponavlja ih na svakoj sledećoj strani; svih šest vrsta je
>   javno (o firmi, intervju, kultura, plata, proizvod, svrha), pa jedna firma daje najviše
>   dvanaest utiska. Naziv firme se prvo poklapa sa srpskim podružnicama, jer Joberty istu firmu
>   vodi po državama („Endava“ znači Endava Serbia, ne istoimeni unos u inostranstvu). Kanal je
>   registrovan pre `joberty` i `helloworld`, jer preuzima samo njihove strane firmi.
> - ogledalofirme.com — **ne gradi se**: pet utisaka po stranici, bez paginacije, bez
>   robots.txt, previše tanki podaci za prvu verziju.
> - `github code` — **urađeno**: `code query [--lang] [--repo] [--limit]`. Pretraga koda nema
>   anonimni pristup i ima svoj limit (10 zahteva u minuti, živo provereno); bez prijave vraća
>   `NEED_SETUP` sa uputstvom, a 403/429 se javlja kao `RATE_LIMITED`. Na mašini bez tokena
>   `check` za REST backend prikazuje `NEED_SETUP`, što je ispravan rezultat za taj backend.
> - `infoq` — **urađeno, samo RSS**: `latest [--topic] [--limit]` i `read` (članak iz HTML-a
>   preko JSON-LD podataka, Jina kao rezerva). Oznake su slobodne i traže se po delu reči;
>   www.infoq.com traži `Crawl-delay: 3`. Tech Radar nije rađen (struktura neproverena).

### 2.1 `poslodavac` (sve persone, SR) — level: default

Lokalni favorit iz istraživanja: due diligence o firmama, jedina
persona-relevantna srpska praznina.

- **Izvori:**
  - HelloWorld `/kompanija/<ime>/<id>/utisci` — javno HTML, živo provereno;
    robots.txt brani *submission* putanje (već zabeleženo u `helloworld.py`),
    čitanje javnih stranica je u skladu sa postojećim pristupom.
  - Joberty — javni anonimni utisci; kanal već koristi
    `backend.joberty.com` JSON API za poslove. **Prvi korak: proveriti da li
    postoji javna JSON ruta za recenzije** (hipoteza iz istraživanja); ako
    ne, HTML/Jina ruta.
  - ogledalofirme.com — plate/komentari za ne-IT Balkan; struktura nije
    proverena — istražiti pre implementacije; ako je nestabilan, izbaciti iz
    prve verzije i kanal graditi na HelloWorld+Joberty.
- **Akcije:**
  - `reviews company [--limit=10]` → utisci (ocena, tekst, datum, izvor);
    `live_test={"company": "Endava", "limit": 3}`.
  - `search company` → nađene firme sa linkovima ka utiscima (HelloWorld
    kompanijski imenik + Joberty pretraga).
- **Implementacija:** proći kroz postojeće `helloworld.py`/`joberty.py`
  obrasce (slug, `_fetch`, Jina fallback); razmotriti proširenje postojećih
  kanala akcijom `reviews` umesto novog kanala — **odluka: novi kanal
  `poslodavac`** jer agregira tri izvora i ima drugaciji `can_handle` domen.
- **Testovi:** fixture HTML/JSON po izvoru, deduplikacija firmi, izvor bez
  utisaka → `NOT_FOUND`, fallback redosled backends.
- **Rizik:** srednji (HTML scraping); Jina ruta kao fallback po obrascu repoa.

### 2.2 `github-code` (DEV) — proširenje postojećeg `github` kanala

- **Izvor:** GitHub code search API — traži auth (401 bez tokena, živo
  provereno); `gh` CLI je već primarni alat github kanala, pa je ovo samo
  nova akcija, bez novog kanala.
- **Akcija:** `code query [--lang] [--repo] [--limit=10]` → fragmenti koda
  sa repo/putanjom/URL-om; `live_test` sa stabilnim upitom (npr.
  `httpx.AsyncClient` u javnom repo-u).
- **Napomene:** stroži rate limit za code search (10 req/min auth) —
  mapirati 403/429 na retryable grešku; bez tokena jasna poruka
  (`BAD_INPUT`/auth guidance, ne tihi pad).
- **Testovi:** fixture code-search odgovora, 401/403 putanje, lang filter.

### 2.3 `infoq` (ARC) — level: default (RSS deo)

- **Izvor:** InfoQ RSS `https://feed.infoq.com/` — javan, živo provereno.
- **Akcije:**
  - `latest [--topic architecture|…] [--limit=10]` → članci iz feed-a
    (naslov, datum, sažetak, URL); topic filter na kategorijama feed-a.
  - `read url` → članak preko postojeće web/Jina rute.
- **Tech Radar:** odložiti u zasebnu akciju `radar` (scrape
  thoughtworks.com/radar — struktura javna ali nepromenjena godinama;
  označiti hipotezu dok se ne proveri). RSS deo ide sada, radar kasnije.
- **Testovi:** fixture RSS-a, prazan topic filter, read fallback.

**Izlaz faze 2:** `poslodavac` + `infoq` kanali, `github code` akcija;
živi check dokazi; README dopune (srpski deo posebno za poslodavac).

## Faza 3 — kanali sa tokenom (optional)

### 3.1 `producthunt` (PM/MKT) — level: optional, `needs_key`

- **Izvor:** PH API v2 GraphQL, OAuth developer token (besplatan, ali
  jednokratno podešavanje preko `agent-reach configure`); rate limit po
  aplikaciji.
- **Akcije:**
  - `latest [--topic] [--limit=10]` → lansiranja (naziv, tagline, glasovi,
    URL); `live_test` sa stabilnim topic-om.
  - `search query` → proizvodi/lansiranja.
- **Implementacija:** `needs_key="producthunt_token"`, `setup_problems`
  dok ključ nije unet; GraphQL upiti kao konstante u modulu.
- **Testovi:** fixture GraphQL odgovora, greška bez ključa, rate limit.

## Faza 4 — pratiti, ne graditi sada (evidentirati odluku)

| Prilika | Status | Razlog / okidač za gradnju |
|---------|--------|----------------------------|
| `adlibrary` (MKT) | eksperimentalno, odloženo | API za RS vraća samo političke reklame (ne-EU pravilo); komercijalne zahtevaju UI scrape koji Meta blokira. Okidač: dokazana stabilna browser/Jina ruta ili promena API pravila. EU tržišta rade uz token — ako se traži, graditi EU-only varijantu. |
| `trends` (MKT/PM) | odloženo | Zvanični API alfa sa prijavom; nezvanične rute krhke. Okidač: javni/beta pristup Trends API-ju. |
| `g2` (PM/MKT) | odloženo | API namenjen G2 kupcima; scrape ToS-rizičan. Okidač: javni pristup ili kupovina G2 paketa (poslovna odluka). |
| `apr` (SR B2B) | odloženo | Finansijski izveštaji iza captcha-e. Okidač: provera da li je osnovni registar (MB/PIB/naziv) automatizabilan bez captcha-e — mala istraživačka spike sesija pre bilo kakve gradnje. |
| Google Play recenzije | odloženo | Nema javnog API-ja; nezvanični scraper-i krhki. Okidač: stabilan scraper ili zvanična ruta. |
| Monitoring cenovnika (watch) | ideja | Generalizacija `watch` primitiva iz nekretnina na proizvoljne stranice (cenovnici konkurenata). Zaseban plan kad faze 1–3 prođu. |

## Presek kroz sve faze

- **Testovi:** po kanalu offline fixture testovi (bez mreže u pytest-u);
  postojeći ugovorni testovi (`test_channel_contracts.py`,
  `test_release_policy.py`, `test_public_first.py`) moraju ostati zeleni.
  Pokretanje: `uv run --extra dev pytest`.
- **Živa provera:** `agent-reach check <kanal>` po akciji pre merge-a;
  rezultat zabeležiti u PR opisu (šta je prošlo, šta nije — bez lažnih
  tvrdnji o release-u).
- **Dokumentacija:** README.md (srpski) i docs/README_en.md dopune za svaki
  novi kanal u istom PR-u; `llms.txt` ako listing kanala tamo postoji.
- **Bezbednost/pristup:** robots.txt po sajtu sa datumom u docstring-u;
  javne rute only; nema plaćenih zidova; ToS-rizični scrape-ovi ne ulaze
  u default nivoe.
- **Commit/PR:** jedan PR po fazi, feature grana, bez tagovanja/release-a
  dok release gate (živi dokazi po akciji) ne prođe.

## Prihvatni kriterijumi

1. Faze 1–3: ukupno 7 novih kanala (`stackoverflow`, `hackernews`,
   `packagehealth`, `appreviews`, `poslodavac`, `infoq`, `producthunt`)
   + `github code` akcija, svi registrovani u `ALL_CHANNELS`.
2. Svaka akcija ima `live_test` i prolazi `agent-reach check` (ili je
   eksplicitno označena kao pending/blocked u PR-u).
3. Ceo offline suite zelen; nema novih zavisnosti osim ako je neophodno
   (tada obrazloženje u PR-u).
4. README (sr/en) ažuriran; faza 4 odluke evidentirane (ovaj dokument).
5. Nijedan kanal ne krši robots.txt niti zaobilazi prijavu/plaćeni zid.

## Procena redosleda i obima

| Faza | Obim | Okvirna težina |
|------|------|----------------|
| 0 | priprema, grana, commit postojećih izmena | mala |
| 1 | 4 kanala × (modul + fixture testovi + check) | srednja — svi API-ji trivialni JSON/RSS |
| 2 | poslodavac (3 izvora, scraping) + github code + infoq | srednja — poslodavac nosi rizik |
| 3 | producthunt (GraphQL + configure tok) | mala–srednja |
| 4 | samo evidencija + opciono APR spike | mala |

Preporuka: faze 1 i 2 isporučiti kao dva PR-a uzastopno; fazu 3 tek kad
token tok bude dogovoren; fazu 4 revidirati na mesečnom nivou.