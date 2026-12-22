# Potrebe za pretragom po personama — prilike za nove kanale (2026-12-17)

Istraživanje: koje pretrage četiri profesionalne persone (developeri, softverske arhitekte,
marketing menadžeri, product menadžeri) zaista rade, gde ih danas rade i šta nedostaje
agentima — globalno i sa srpskim uglom. Svaka bitna tvrdnja nosi inline citat [n] ka
primarnom izvoru (lista na kraju). Tvrdnje označene sa **(hipoteza)** su zaključci autora
istraživanja, a ne činjenice iz izvora. Tehnička izvodljivost je proveravana živim
pozivima javnim API-jevima gde je to bilo moguće (17.12.2026).

## 1. Kratak rezime

- **Developeri sve više traže odgovore preko AI, ali im ne veruju.** 84% ispitanika SO
  ankete koristi ili planira AI alate; „search for answers" je ubedljivo naj-AI-izovanija
  aktivnost, dok 66% navodi frustraciju „skoro tačno, ali ne sasvim" odgovorima, a 46%
  aktivno ne veruje tačnosti AI izlaza [1]. JetBrains: 85% developera redovno koristi AI,
  a „pretraga razvojnih informacija po internetu" je među top-5 aktivnosti koje delegiraju
  AI-ju [2]. **Prilika: kanali za verifikaciju AI odgovora** (Stack Overflow, HN, GitHub
  issues) — ne još jedan opšti web search.
- **Stack Exchange i HN Algolia imaju besplatne javne API-je bez prijave** — oba živa
  proverena [6][7]. Najjeftiniji veliki dobitak za developerske persone.
- **Marketing je u SEO/AEO tranziciji:** preko 92% marketera planira ili već radi SEO za
  tradicionalne i AI pretraživače, ~30% beleži pad organskog saobraćaja zbog AI alata [3].
  Trend/keyword podaci (Google Trends) su ključni, ali zvanični API je još uvek
  ograničena alfa [11] — kanal bi morao na nezvanične rute (rizik).
- **PM-ovi imaju problem „feedback → odluka":** samo 34% timova redovno prikuplja uvide i
  koristi ih za prioritizaciju; 47.1% već koristi AI za sažimanje korisničkog feedback-a
  [5]. **Review mining (app store-ovi, G2, Reddit) je najveći PM gap.** Apple-ov RSS
  recenzija radi javno, uključujući srpski (RS) storefront — živo provereno [13].
- **Srbija: oglasi i plate su već pokriveni** (infostud, helloworld `wage`, joberty,
  startit), ali **recenzije poslodavaca nisu** — HelloWorld `/utisci` stranice su javne
  (provereno) [17], Joberty javno prikazuje anonimne utiske [16], a ogledalofirme.com
  pokriva plate/komentare za firme širom Balkana van IT-a [18].
- **Meta Ad Library API ima zamku za Srbiju:** komercijalne reklame se preko API-ja
  vraćaju samo ako su dosegnule EU lokacije; za RS (van EU) API daje samo političke/issue
  reklame [12]. Za srpsko tržište ostaje UI scrape — težak, ali vredan za marketing.
- **G2 ima zvanični API i MCP server**, ali je okrenut G2 kupcima (podaci o proizvodima,
  kategorijama, recenzijama, buyer intent) [15] — nije besplatan javni izvor; Capterra
  nema javni API (hipoteza na osnovu odsustva dokumentacije; scrape alati postoje).
- **Rangiranje (vrednost × izvodljivost):** stackoverflow → hackernews → appreviews →
  package-health (OSV/deps.dev) → poslodavac (SR recenzije) → github-code → producthunt →
  infoq/radar → adlibrary → trends → g2 → apr (detalji u sekciji 5).

## 2. Persone

### 2.1 Developeri / softverske inženjeri

**Tipovi pretraga (konkretni upiti):**
- Lookup greške: `"TypeError: cannot unpack non-sequence"`, tačan stack trace,
  `"ECONNRESET node 22"` — traži se isti simptom + rešenje.
- Poređenje biblioteka: `"pydantic vs attrs 2026"`, `"is X still maintained"`,
  `"requests alternatives"` — zdravlje paketa, verzije, breaking changes.
- Primeri upotrebe API-ja: `"httpx async stream example"` — zvanični docs + tuđi kod.
- Bezbednost/zavisnosti: `"lodash 4.17.20 CVE"`, `"koja verzija requests ima ranjivost"`.
- Karijera/plate: `"senior backend developer plata Beograd"`, `"remote python jobs Serbia"`.

**Gde ih danas rade:** Stack Overflow i Google/Perplexity za greške; GitHub (issues, code
search) za primere i bug-ove; zvanična dokumentacija; Hacker News i Reddit za poređenja i
iskustva; AI asistenti kao prvi sloj. SO anketa: „search for answers" je aktivnost sa
najviše AI delegacije (54.1% „mostly AI" + 55.8% „partially AI") [1]; JetBrains navodi
internet-pretragu razvojnih informacija među top-5 delegiranih aktivnosti [2]. Ali 75.3%
developera bi i dalje pitalo čoveka „kad ne veruje AI odgovoru" [1] — potreba za proverljivim, zajednički ocenjenim izvorima ostaje.

**Šta nedostaje agentima (agent-domet kontekst):**
- Nema strukturiranog SO kanala: Stack Exchange API `/2.3/search/advanced` daje `q`,
  `tagged`, `accepted=true`, sortiranje po glasovima — besplatno, anonimno, živo
  provereno [6]. Docs čak nude i zvanični MCP server [6].
- GitHub kanal pokriva repo/issue/PR čitanje, ali **code search traži autentifikaciju**
  (živo vraća 401 bez tokena) [8] — `gh` CLI već postoji kao zavisnost kanala, pa je
  proširenje jeftino.
- HN nema kanal: Algolia API je javan, bez ključa, pretraga priča/komentara sa filterima
  — živo provereno [7].
- Reddit kanal je opcion i traži prijavu (README) — nije pouzdan default.
- Nema kanala za zdravlje paketa: OSV (`api.osv.dev/v1/query`) i deps.dev
  (`api.deps.dev/v3`) rade anonimno — živo provereno [9][10].

### 2.2 Softverske arhitekte

**Tipovi pretraga:**
- Adoption/status tehnologije: `"is Kafka still the default for event streaming"`,
  `"Quarkus vs Spring Boot"` — trend i zrelost, ne samo tutorial.
- Trade-off studije i ADR obrasci: `"multi-tenant Postgres schema isolation"`,
  `"monolith vs microservices case study"`.
- Rizik zavisnosti: licence, održavanje, ranjivosti (`"log4j alternatives license"`).
- Vendor/cloud ograničenja i cenovnici: `"AWS Lambda concurrency limits pricing"`.
- Benchmarks plata/tima za planiranje: JetBrains IT Salary Calculator [2], HelloWorld
  `wage` za Srbiju (već pokriveno, README).

**Gde ih danas rade:** ThoughtWorks Technology Radar, InfoQ (članci/prezentacije),
Hacker News diskusije, inženjerski blogovi (Uber/Netflix/Slack), zvanični docs i pricing
stranice, OSV/NVD za bezbednost. **(Hipoteza:** ovo je standardna praksa arhitekata;
ankete [1][2] mere developere u celini, ne arhitekte posebno — direktan podatak o
arhitektonskim pretragama nije nađen u primarnim izvorima.)

**Šta nedostaje agentima:**
- InfoQ ima javni RSS (`feed.infoq.com`, živo provereno) [21] — nema kanala; Tech Radar
  se može čitati kao običan web sadržaj, ali bez strukturiranog „adopt/trial/assess"
  izvlačenja (hipoteza: scrape je izvodljiv).
- HN diskusije ( Algolia [7]) su najbrži put do „šta praktičari misle o X" — nedostaju.
- OSV + deps.dev daju mašinski čitljiv rizik/zavisnosti [9][10] — nedostaju.
- GitHub issue/PR čitanje već postoji (README) i pokriva deo „kako je X rešio Y".

### 2.3 Marketing menadžeri

**Tipovi pretraga:**
- Keyword/trend istraživanje: `"google trends elektroprivreda srbija"`, sezonalnost
  upita, poređenje termina po regionima.
- Konkurentske reklame: `"koje oglase vrti konkurent na Facebook/Instagram"`, kreativa,
  ponude, CTA.
- Konkurentski cenovnici/positioning: `"competitor pricing page"`, paketi, promene.
- Review mining za poruke (VOC): šta kupci hvale/kude na G2/Capterra/app store-ovima.
- Brand monitoring i PR: vesti, fact-check, društvene mreže.
- SEO/AEO praćenje: kako se sajt kotira u AI odgovorima i pretrazi.

**Gde ih danas rade:** Google Trends, Ahrefs/SEMrush (plaćeni), Meta Ad Library, TikTok
Creative Center, G2/Capterra, Google/Perplexity, društvene mreže. HubSpot izveštaj
(3.400 marketera): >92% planira ili već koristi SEO za tradicionalne i AI pretraživače;
~30% beleži pad search saobraćaja jer potrošači prelaze na AI alate; ~24% istražuje
prilagođavanje SEO strategije generativnom AI-ju [3][4].

**Šta nedostaje agentima:**
- **Trends:** zvanični API postoji od 24.07.2025, ali je alfa sa prijavom i „veoma
  ograničenim brojem testera"; nudi 1800 dana istorije, konzistentno skaliranje i
  ISO 3166-2 regione [11]. Za agenta danas: nezvanične rute (npr. pytrends-pristup) —
  krhko **(hipoteza o izvodljivosti; sajt Trends podržava RS geo — nije direktno
  provereno u ovom istraživanju)**.
- **Ad Library:** API (`ads_archive`) traži access token; `ad_type=ALL` postoji, ali
  reklame koje nisu dosegnule EU lokacije vraćaju se **samo** ako su o društvenim
  pitanjima/izborima/politici [12]. RS je u listi zemalja, ali je van EU — za srpske
  komercijalne reklame API ne pomaže; ostaje javni UI (facebook.com/ads/library) preko
  browser/Jina ruta. EU komercijalne reklame jesu dostupne preko API-ja [12].
- **G2/Capterra:** G2 API postoji (proizvodi, kategorije, recenzije) + G2 MCP server,
  ali je namenjen G2 kupcima/custom workflow-ima [15]; javni besplatni pristup nije
  dokumentovan. Scrape je ToS-rizičan **(hipoteza)**.
- Ahrefs/SEMrush su plaćeni API-ji — van domašaja „bez plaćenih zidova" principa
  **(hipoteza o cenama; nije proveravano cenovnicima u ovom istraživanju)**.
- Vesti/brand monitoring za Srbiju je već pokriven (`news`, `factcheck`, README).

### 2.4 Product menadžeri

**Tipovi pretraga:**
- Konkurentske feature/cenovnik matrice: `"competitor X pricing tiers"`, `"X vs Y
  features"`.
- Review mining: `"app store reviews competitor"`, `"šta korisnici mrze kod X"`,
  tema reklamacija kroz stotine recenzija.
- Lansiranja i trendovi: `"Product Hunt launches AI agents"`, HN „Show HN".
- Tržišni pomaci i izveštaji: kompetitivni pomaci, industrijski podaci.
- Salary/team benchmarking za planiranje tima.

**Gde ih danas rade:** G2/Capterra, Product Hunt, app store recenzije, Reddit,
konkurentski sajtovi, industrijski izveštaji, interne analitike. PLA/PM izveštaj
(~250 product profesionalaca, sa ProductPlan-om): 72.2% PM-ova troši ≤25% vremena na
strategiju; samo 34% timova redovno prikuplja uvide **i** koristi ih za prioritizaciju,
18.9% prikuplja ali ne uspeva da ih pretvori u odluke, 12.3% nema konzistentan proces;
47.1% koristi AI za sažimanje feedback-a, 40.2% za pretvaranje sirovog feedback-a u
strukturirane uvide [5]. Najčešći kriterijum prioritizacije je customer impact (58.2%),
a 30.7% navodi tržišne/kompetitivne pomake kao uticaj na strategiju [5].

**Šta nedostaje agentima:**
- **App store recenzije:** Apple-ov javni RSS po storefront-u radi — uključujući `rs`
  (Srbiju); živo provereno vraća ocenu, verziju, naslov i tekst recenzije [13]. Google
  Play nema javni API za tuđe recenzije **(hipoteza; postoje nezvanični scraper-i)** —
  teža ruta.
- **Product Hunt:** API v2 (GraphQL) postoji, traži OAuth/developer token; rate limit po
  aplikaciji [14] — izvodljivo uz jednokratno podešavanje tokena.
- **G2:** isto kao marketing — API namenjen kupcima [15], gap za nezavisnog agenta.
- Reddit (rudarenje iskustava) traži prijavu u postojećem kanalu (README).
- HN „Show HN" / lansiranja — Algolia API javan [7], nedostaje kanal.
- Konkurentski cenovnici: `web read` (Jina/Exa) već pokriva čitanje stranica (README);
  gap je više u **monitoringu promena** (watch primitiv postoji za nekretnine, README —
  može se generalizovati **(hipoteza)**).

## 3. Srbija: lokalno specifično, pokriveno vs. praznine

**Već pokriveno postojećim kanalima (README ovog repoa):**
- Poslovi svih kategorija (uklj. ne-IT): `infostud` (Poslovi.infostud.com, slug pretraga).
  Napomena: „Poslovi.infostud ne-IT" **nije** praznina — kanal ne filtrira samo IT.
- IT poslovi + javne plate: `helloworld` (`wage` vraća EUR statistiku), `joberty`
  (javni JSON API, remote filteri), `startit`.
- Vesti/PR/brand monitoring: `news` (N1, RTS, Danas, Nova, Vreme, RSE, BIRN) + `factcheck`.
- Cene fizičkih proizvoda (konkurentski cenovnici, retail istraživanje):
  `kupujemprodajem`, `polovniautomobili` (eksperimentalno, Cloudflare/robots rizik).
- Nekretnine (cene kvadrata, alerti): `nekretnine` sa `watch` primitivom.
- Finansiranje startapa: `startutfunds` (FID programi).

**Lokalne praznine (persona-relevantne):**
1. **Recenzije poslodavaca / due diligence o firmama** — sve četiri persone (kandidati,
   arhitekte koje biraju poslodavca/klijenta, marketing/PM koji istražuju B2B kupce):
   - HelloWorld `/kompanija/<ime>/<id>/utisci` — javno čitljivo, živo provereno
     („Iskustva o radu i sa intervjua") [17]. Napomena: robots.txt sajta brani
     *submission* putanje recenzija (docstring `helloworld.py`), čitanje javnih stranica
     je u skladu sa postojećim pristupom kanala.
   - Joberty — javno prikazuje anonimne utiske o IT poslodavcima (proizvod, tehnologije,
     uslovi) [16]; kanal već koristi `backend.joberty.com` JSON API za poslove —
     endpoint za recenzije postoji na sajtu, ali API ruta nije proverena **(hipoteza:
     verovatno postoji javna JSON ruta, treba proveriti)**.
   - ogledalofirme.com — plate i anonimni komentari za firme **širom Balkana, van IT-a**
     [18] — jedini nađeni izvor za ne-IT poslodavce; tehnička struktura nije proverena.
2. **APR — registar firmara i finansijski izveštaji** (B2B due diligence: marketing/PM
   proveravaju klijente/dobavljače, arhitekte vendor rizik): javna pretraga po MB/PIB/
   nazivu [19]; pretraga finansijskih izveštaja traži „Нисам робот" captcha-u [20] —
   **teško** za automatizaciju; osnovni registar možda lakši **(hipoteza)**.
3. **RS App Store recenzije** — PM/marketing VOC za lokalno tržište: Apple RSS sa `rs`
   storefront-om radi javno [13] — direktno upotrebljivo, bez prijave.
4. **Srpski keyword/trend podaci** — Google Trends sa geo=RS: zvanični API alfa [11],
   nezvanične rute krhke; lokalna alternativa nije nađena **(hipoteza: praznina ostaje
   otvorena dok Trends API ne postane javan)**.
5. **Cenovnici domaćih SaaS/usluga** — nema strukturiranog izvora; `web read` pokriva
   pojedinačna čitanja, ali monitoring promena cena bi bio novi primitiv **(hipoteza)**.

## 4. Rangirana lista prilika za nove kanale

Rangirano po **vrednost × izvodljivost** (obe skale 1–5, procena autora; „provereno" =
živ API poziv 17.12.2026). Izvodljivost poštuje princip repoa: javne rute, bez plaćenih
zidova, bez zaobilaženja prijava.

| # | Kanal | Persone | V | I | V×I | Izvor / ruta |
|---|-------|---------|---|---|-----|--------------|
| 1 | `stackoverflow` | DEV, ARC | 5 | 5 | 25 | Stack Exchange API [6] |
| 2 | `hackernews` | DEV, ARC, PM | 4 | 5 | 20 | HN Algolia API [7] |
| 3 | `appreviews` | PM, MKT | 5 | 4 | 20 | Apple RSS (uklj. RS) [13]; Play teže |
| 4 | `packagehealth` | DEV, ARC | 4 | 5 | 20 | OSV + deps.dev API [9][10] |
| 5 | `poslodavac` | sve (SR) | 4 | 4 | 16 | HelloWorld utisci [17], Joberty [16], ogledalofirme [18] |
| 6 | `github-code` | DEV | 4 | 4 | 16 | GitHub code search uz `gh` token [8] |
| 7 | `producthunt` | PM, MKT | 3 | 4 | 12 | PH GraphQL API + token [14] |
| 8 | `infoq` (+ radar) | ARC | 3 | 4 | 12 | InfoQ RSS [21]; Tech Radar scrape |
| 9 | `adlibrary` | MKT | 4 | 2 | 8 | Meta ads_archive [12]; RS samo UI |
| 10 | `trends` | MKT, PM | 4 | 2 | 8 | Trends API alfa [11]; nezvanično krhko |
| 11 | `g2` | PM, MKT | 4 | 1 | 4 | G2 API za kupce [15]; scrape ToS rizik |
| 12 | `apr` | MKT, PM, ARC (SR) | 3 | 1 | 3 | APR pretraga + captcha [19][20] |

**1. `stackoverflow`** — DEV/ARC. Primer: `agent-reach stackoverflow search "asyncio
timeout" --accepted --tagged python`. Izvor: Stack Exchange API `/2.3/search/advanced`
(q, tagged, accepted, sort=votes) — besplatno, anonimno, **provereno** [6]. Vrednost:
direktno gađa 66% „skoro tačno" frustraciju [1] — agent verifikuje AI odgovor naspram
zajednički ocenjenih rešenja. Obrazloženje: najveća vrednost po jedinici truda; API je
stabilan godinama, docs nude i MCP server [6].

**2. `hackernews`** — DEV/ARC/PM. Primer: `agent-reach hackernews search "postgres vs
mysql" --type story`. Izvor: Algolia HN API — javno, bez ključa, **provereno** [7].
Vrednost: diskusije praktičara o tehnologijama (ARC), „Show HN" lansiranja (PM),
sentiment zajednice. Obrazloženje: trivialan JSON API, visok signal/šum.

**3. `appreviews`** — PM/MKT. Primer: `agent-reach appreviews search "notifications"
--app whatsapp --store rs`. Izvor: Apple customer-reviews RSS po storefront-u
(`itunes.apple.com/rs/rss/customerreviews/id=<appId>/sortBy=mostRecent/json`) —
**provereno, radi i za Srbiju** [13]. Google Play: nezvanični scraper-i, eksperimentalno
**(hipoteza)**. Vrednost: PLA podaci pokazuju da je feedback→odluka usko grlo PM timova
[5]; recenzije su najbogatiji javni VOC. Obrazloženje: čist RSS/JSON, bez prijave;
ograničenje: Apple feed daje ~50 najnovijih po stranici (poznato ograničenje feed-a,
vidljivo u odgovoru [13]).

**4. `packagehealth`** — DEV/ARC. Primer: `agent-reach packagehealth vulns requests
2.19.0` ili `... versions npm react`. Izvori: OSV `api.osv.dev/v1/query` i deps.dev
`api.deps.dev/v3` — oba anonimno **proverena** [9][10]. Vrednost: security/maintenance
upiti su česti i agenti ih danas rešavaju halucinacijama; strukturiran odgovor (CVE,
fix verzija, deprecated status) je direktna verifikacija. Obrazloženje: dva besplatna
Google/OSS API-ja, jedan kanal.

**5. `poslodavac`** — sve persone, SR. Primer: `agent-reach poslodavac reviews
"Inovatec"` / `... search "Endava"`. Izvori: HelloWorld `/utisci` (javno HTML,
**provereno**) [17], Joberty anonimni utisci (javni sajt; JSON ruta za recenzije treba
proveriti) [16], ogledalofirme.com za ne-IT Balkan [18]. Vrednost: due diligence o
poslodavcu/klijentu je lokalno specifična i nijedan postojeći kanal je ne pokriva;
Joberty/HelloWorld plate + utisci zajedno daju „kakva je firma" sliku. Obrazloženje:
HelloWorld obrazac već postoji u `helloworld.py`; proširenje je prirodno.

**6. `github-code`** — DEV. Primer: `agent-reach github code "httpx.AsyncClient"
--lang python`. Izvor: GitHub code search API — **traži auth** (401 bez tokena,
provereno) [8]; `gh` CLI je već primarni alat github kanala (README). Vrednost: primeri
upotrebe iz stvarnog koda. Obrazloženje: infrastruktura postoji, treba samo nova akcija;
nije više od toga jer code search ima strože rate limite **(hipoteza)**.

**7. `producthunt`** — PM/MKT. Primer: `agent-reach producthunt latest --topic
artificial-intelligence`. Izvor: PH API v2 GraphQL, OAuth developer token, rate limit po
aplikaciji [14]. Vrednost: lansiranja, konkurentski pomaci, rani trendovi. Obrazloženje:
besplatan token, ali zahteva `configure` korak — nivo „opciono".

**8. `infoq`** (+ Technology Radar) — ARC. Primer: `agent-reach infoq latest --topic
architecture`. Izvor: InfoQ RSS (`feed.infoq.com`, **provereno**) [21]; Tech Radar kao
scrape/read **(hipoteza: stranica je javna i strukturirana)**. Vrednost: adoption
signali i case study-ji za arhitekte. Obrazloženje: RSS je lak; radar deo je srednji.

**9. `adlibrary`** — MKT. Primer: `agent-reach adlibrary search "popust" --country RS`.
Izvor: Meta Ad Library. Zamka: API vraća ne-EU reklame samo ako su političke/issue [12]
— za RS komercijalne reklame ostaje javni UI preko browser/Jina ruta (teško, platforma
blokira automatizaciju — nivo „eksperimentalno"). Za EU tržišta API radi uz token [12].
Vrednost: visoka (konkurentska kreativa je top marketing posao **(hipoteza)**), ali
izvodljivost za SR niska. Obrazloženje: vredi tek kad se dokaže stabilna UI ruta.

**10. `trends`** — MKT/PM. Primer: `agent-reach trends interest "klima uredjaj" --geo
RS --months 12`. Izvor: Google Trends; zvanični API je alfa sa prijavom (1800 dana,
konzistentno skaliranje, ISO 3166-2) [11]. Danas: nezvanične rute (pytrends-tip) —
krhko, Google blokira **(hipoteza)**. Vrednost: visoka (92% marketera radi SEO/AEO [3]);
čekati javni API ili prihvatiti eksperimentalni status.

**11. `g2`** — PM/MKT. Primer: `agent-reach g2 reviews "slack"`. Izvor: G2 API + MCP
server postoje, ali su namenjeni G2 kupcima [15]; javni besplatni pristup nije dokumentovan. Scrape
je ToS-rizičan i platforma aktivno brani **(hipoteza)**. Vrednost visoka (B2B review
mining), izvodljivost danas niska — pratiti, ne graditi.

**12. `apr`** — MKT/PM/ARC (SR). Primer: `agent-reach apr company "Delta Holding"`.
Izvor: APR javna pretraga (MB/PIB/naziv) [19]; finansijski izveštaji iza „Нисам робот"
captcha-e [20]. Vrednost: B2B due diligence (prihod, status firme); izvodljivost niska
zbog captcha-e — možda samo osnovni registar **(hipoteza)**.

## 5. Izvori

1. Stack Overflow Developer Survey 2025 — AI (sekcije 3.1–3.2): https://survey.stackoverflow.co/2025/ai
2. JetBrains — The State of Developer Ecosystem 2025 (blog, 24.534 developera, 194 zemlje): https://blog.jetbrains.com/research/2025/10/state-of-developer-ecosystem-2025/
3. HubSpot — 2026 Marketing Statistics, Trends & Data (citira State of Marketing 2026): https://www.hubspot.com/marketing-statistics
4. HubSpot — 2026 State of Marketing Report (3.400 marketera, 70+ podataka): https://www.hubspot.com/state-of-marketing
5. Product-Led Alliance — 75+ product management statistics (State of Product Management 2026, sa ProductPlan-om, ~250 ispitanika): https://www.productledalliance.com/product-management-statistics/
6. Stack Exchange API 2.3 — /search/advanced (živo provereno anonimno; docs navodi i MCP server): https://api.stackexchange.com/docs/advanced-search
7. Hacker News Search API (Algolia) — /api/v1/search živo provereno: https://hn.algolia.com/api
8. GitHub REST API — search (code search zahteva auth; repo search anoniman — oba živo proverena): https://docs.github.com/en/rest/search/search
9. OSV — Open Source Vulnerabilities, javni API (api.osv.dev/v1/query živo provereno): https://osv.dev/
10. deps.dev — Open Source Insights API (api.deps.dev/v3 živo provereno): https://deps.dev/
11. Google Search Central — Introducing the Google Trends API (alpha), 24.07.2025: https://developers.google.com/search/blog/2025/07/trends-api
12. Meta for Developers — Graph API v27.0, Ads Archive (Ad Library API): https://developers.facebook.com/docs/graph-api/reference/ads_archive/
13. Apple — iTunes customer reviews RSS, RS storefront (živo provereno, WhatsApp id=310633997): https://itunes.apple.com/rs/rss/customerreviews/id=310633997/sortBy=mostRecent/json
14. Product Hunt API v2 (GraphQL, OAuth, rate limits): https://api.producthunt.com/v2/docs
15. G2 — G2 API dokumentacija (product/category/review data, MCP server): https://documentation.g2.com/docs/g2-api
16. Joberty — anonimni utisci o IT poslodavcima (naslovna): https://www.joberty.com/sr/
17. HelloWorld.rs — javna stranica utisaka o kompaniji (živo provereno): https://www.helloworld.rs/kompanija/Inovatec/544/utisci/10
18. Ogledalo firme — plate i anonimni komentari, Balkan: https://ogledalofirme.com/
19. APR — javna pretraga registara: https://pretraga.apr.gov.rs/
20. APR — javno objavljeni finansijski izveštaji i pretrage (pretraga po MB/PIB/nazivu; captcha „Нисам робот" prema opisu pretrage): https://apr.gov.rs/registri/finansijski-izvestaji/javno-objavl%D1%98eni-finansijski-izvestaji-i-ostale-pretrage.2091.html
21. InfoQ RSS feed (živo provereno): https://feed.infoq.com/

*Napomena o lokalnoj pokrivenosti:* postojeći kanali i njihove akcije opisani su u
`README.md` ovog repoa (news, factcheck, infostud, startit, joberty, helloworld,
startutfunds, nekretnine, kupujemprodajem, polovniautomobili, github, web, reddit…).