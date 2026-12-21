# Tutorijali — Agent Reach u svakodnevnom radu

[English](tutorials_en.md) · [README](../README.md)

Kratka, praktična uputstva: od instalacije do gotovih „recepata“ za vesti, posao, plate,
stanove, isključenja struje, kurs dinara, vreme i vazduh, otvorene podatke, startap fondove i proveru činjenica. Kanali i akcije iz primera provereni su uživo 18.12.2026; čitljiv ispis `--text` je noviji i
proveren je testovima.

Agent Reach možete da koristite na dva načina:

1. **Preko svog AI agenta (najlakše).** Pišete običnim jezikom, na srpskom, a agent sam
   poziva `agent-reach`. Ne morate da pamtite nijednu komandu.
2. **Iz terminala.** Sami kucate `agent-reach <kanal> <akcija>` i dobijate JSON, ili
   čitljiv tekst kada dodate `--text`. Korisno za skripte, automatska obaveštenja i proveru
   šta agent vidi.

---

## 0. Instalacija (oko 5 minuta)

**Najlakše:** pošaljite ovu poruku svom agentu (Claude Code, Codex, Cursor…):

```
Instaliraj Agent Reach: https://raw.githubusercontent.com/acailic/agent-domet/main/docs/install.md
```

Agent sve uradi sam i na kraju prikaže kratku potvrdu: šta je instalirano, nekoliko primera šta
da ga pitate i kako da proverite status. Punu tabelu mogućnosti dobijate kad je zatražite.

**Ručno, iz terminala:**

```bash
uv tool install https://github.com/acailic/agent-domet/archive/refs/heads/main.zip
agent-reach setup --text   # uključuje podrazumevane kanale, postavlja skill i ispisuje kratku potvrdu
agent-reach doctor --text  # status kanala, bez mreže
agent-reach check --text   # uživo testira kanale
```

> ⚠️ Paket `agent-reach` na PyPI-ju **nije** ovaj projekat. Instalirajte samo sa GitHub-a.

Nemate `uv`? Na macOS-u/Linuxu: `curl -LsSf https://astral.sh/uv/install.sh | sh`.

---

## 1. Rad preko agenta — primeri poruka

Agent dobija uputstvo (skill) koje mu kaže kada i kako da koristi Agent Reach. Vi samo pitate:

| Vi napišete | Agent pokreće |
|---|---|
| „Šta je novo danas u Srbiji?“ | `agent-reach news latest --limit 10` |
| „Šta piše BIRN ove nedelje?“ | `agent-reach news latest --source birn --limit 5` |
| „Da li je tačno da …? Proveri na Raskrikavanju.“ | `agent-reach factcheck search "…"` |
| „Nađi mi remote Python poslove u Srbiji.“ | `agent-reach joberty search python --location "Remote (Serbia)"` |
| „Kolika je plata senior backend developera?“ | `agent-reach helloworld wage "senior backend developer"` |
| „Dvosoban stan na Podbari, do 140.000 €.“ | `agent-reach nekretnine search "dvosoban stan Podbara Novi Sad"` |
| „Da li će sutra nestati struje u Nemanjinoj?“ | `agent-reach struja search "Nemanjina" --day sutra` |
| „Koliko je 250 evra u dinarima po kursu NBS?“ | `agent-reach kurs convert 250 evra` |
| „Kakvo će vreme biti vikendom na Zlatiboru?“ | `agent-reach vreme forecast Zlatibor --days 4` |
| „Da li je danas vazduh u Beogradu loš?“ | `agent-reach vreme air Beograd` |
| „Kakvi su utisci zaposlenih o Endavi?“ | `agent-reach poslodavac reviews Endava --text` |
| „Nađi otvorene podatke o budžetu Kragujevca.“ | `agent-reach opendata search "budžet Kragujevca"` |
| „Ima li državnih fondova za moj startap?“ | `agent-reach startutfunds programs` |
| „Prepiši mi titl sa ovog YouTube videa.“ | `agent-reach youtube subtitle <link> --lang sr` |
| „Pročitaj mi ovaj članak: <link>“ | `agent-reach read <link>` |
| „Šta se na Hacker News-u priča o Postgres backup-u?“ | `agent-reach hackernews search "postgres backup"` |
| „Ima li poznatih ranjivosti u requests 2.19.0?“ | `agent-reach packagehealth vulns requests --version 2.19.0` |
| „Šta ima novo o Javi na InfoQ-u?“ | `agent-reach infoq latest --topic Java` |
| „Gde je httpx definisao AsyncClient?“ | `agent-reach github code "class AsyncClient" --repo encode/httpx` |

Saveti za bolje odgovore:

- **Budite konkretni.** „PHP programer Niš“ daje bolje rezultate od „programer“: Infostud traži
  po celom tekstu oglasa, pa Agent Reach prvo daje oglase sa upitom u naslovu, a posle njih
  i one iz drugih oblasti.
- **Ćirilica i latinica rade obe** za pretrage poslova (`infostud`, `helloworld`) i isključenja
  struje (`struja`).
- **Za plate koristite engleske nazive pozicija** („backend developer“, ne „бекенд девелопер“),
  jer ih HelloWorld tako vodi.
- Recite agentu i šta da uradi sa rezultatima: „napravi tabelu“, „sažmi u 5 tačaka“,
  „uporedi sa prošlom nedeljom“.

---

## 2. Rad iz terminala

Svaka komanda ima isti oblik i podrazumevano ispisuje **jedan JSON objekat**:

```bash
agent-reach <kanal> <akcija> [argumenti] [--limit N] [--timeout SEKUNDE] [--text]
agent-reach channels        # svi kanali, akcije i parametri (uvek tačno za vašu verziju)
agent-reach read <url>      # kanal se bira sam, po linku
```

Odgovor uvek ima ista polja: `ok` (uspeh da/ne), `items` (rezultati: `title`, `url`,
`published_at`, `text`, `raw`) i `error` (`code`, `message`, `hint`) kada nešto ne uspe.

### Čitljiv ispis: `--text`

JSON je namenjen agentima. Za ljude, dodajte `--text` bilo kojoj akciji ili komandi `read`:
dobijate numerisane rezultate sa naslovom, linkom, autorom i datumom i punim tekstom, bez
JSON-a. Greška se ispisuje kao kod, poruka i sledeći korak. U terminalu je ispis u bojama, sa
zaglavljem (kanal, broj rezultata, trajanje), tekstom prelomljenim po širini prozora i datumima
po lokalnom vremenu. Kada ga preusmerite u fajl ili drugi program, ostaje običan tekst.
`NO_COLOR=1` isključuje boje, a `FORCE_COLOR=1` ih uključuje i van terminala (npr. za `less -R`).

```bash
agent-reach news latest --source birn --limit 2 --text
agent-reach read https://n1info.rs/vesti/... --text
```

Ispis izgleda ovako (skraćeno; ovo je običan raspored, onakav kad se izlaz preusmeri u fajl):

```
1. Serbia’s Year of Turmoil, Fire and Political Earthquake
   https://balkaninsight.com/2026/12/18/serbias-year-of-turmoil-...
   2026-12-18T07:00:00+00:00

   …tekst članka…
```

Ako tražite baš reč `--text`, stavite je posle `--`: `agent-reach web search -- --text`.
Recepti za automatizaciju (cron, dnevni pregled) filtriraju JSON alatom `jq`; samo za njih je
potreban `jq` (`brew install jq` ili `sudo apt install jq`).

---

## 3. Recepti

### 3.1 Jutarnji pregled vesti

```bash
agent-reach news latest --limit 10 --text                 # mešano iz svih redakcija
agent-reach news latest --source rts --limit 5 --text     # jedan izvor, npr. n1, rts, politika, blic, b92, krik…
agent-reach news latest --source istrazivacko --text      # grupa: BIRN, KRIK, CINS (biznis = Bizlife, Netokracija)
agent-reach news latest --source politika,blic --text     # više izvora, odvojeno zarezima
agent-reach news search "Bor" --limit 5 --text            # pretraga po temi (preko Exa-e, vidi napomenu u odeljku 5)
agent-reach read https://n1info.rs/...    # ceo tekst članka, bez reklama i kolačića
```

Poruka agentu: *„Sažmi najvažnije vesti dana u 5 tačaka, sa linkovima.“*

### 3.2 Provera činjenica

```bash
agent-reach factcheck latest --limit 5 --text
agent-reach factcheck search "izborne prevare" --text
```

Poruka agentu: *„Pročitaj ovaj članak i proveri na Raskrikavanju i Istinomeru da li su
glavne tvrdnje već proveravane.“*

### 3.3 Traženje posla

| Kanal | Za šta |
|---|---|
| `infostud` | svi poslovi u Srbiji, i van IT-a |
| `joberty` | IT poslovi; filteri `--location`, `--domain`, `--seniority`, `--days` |
| `startit` | IT poslovi; filteri `--rad remote/hibrid/onsite`, `--senioritet` |
| `helloworld` | IT poslovi + **plate** (`wage`) |

```bash
agent-reach infostud search "vozač C kategorije" --limit 5 --text
agent-reach infostud search "php програмер" --limit 5 --text           # ćirilica radi
agent-reach joberty search engineer --location "Remote (Serbia)" --text
agent-reach joberty latest --days 7D --limit 10 --text              # oglasi iz poslednjih 7 dana
agent-reach startit latest --senioritet senior --limit 5 --text
agent-reach infostud read https://poslovi.infostud.com/posao/...   # ceo oglas
```

**Koliko da tražim?**

```bash
agent-reach helloworld wage "backend developer" \
  | jq -r '.items[0].raw | "Medijana: \(.medianWage) EUR, raspon \(.minWage)–\(.maxWage) (uzorak \(.sampleSize))"'
# Medijana: 1812 EUR, raspon 637–5000 (uzorak 118)
```

Poruka agentu: *„Nađi 10 remote backend poslova, za svaki pročitaj oglas i napravi tabelu:
firma, tehnologije, senioritet, plata ako je navedena. Uporedi sa medijanom sa HelloWorld-a.“*

### 3.4 Stan: pretraga i obaveštenje o novim oglasima

```bash
agent-reach nekretnine search "troiposoban stan Vračar" --limit 5 --text
agent-reach nekretnine latest --limit 10 --text
agent-reach nekretnine read https://www.4zida.rs/prodaja-stanova/...
```

`watch` vraća **samo oglase koje prethodno pokretanje još nije videlo**. Prvo pokretanje
samo pamti trenutno stanje; posle toga dobijate samo nove oglase.

```bash
agent-reach nekretnine watch --query izdavanje --limit 5
```

Automatski, svakog sata, sa obaveštenjem u fajl (`crontab -e`). Cron ne vidi vaš uobičajeni
`PATH`, pa ga red postavlja sam (`uv` instalira u `~/.local/bin`, Homebrew u `/opt/homebrew/bin`):

```cron
0 * * * * PATH="$HOME/.local/bin:/opt/homebrew/bin:$PATH"; agent-reach nekretnine watch --query izdavanje --limit 20 | jq -r '.items[] | "\(.title) \(.url)"' >> ~/novi-stanovi.txt
```

### 3.5 Isključenja struje

EPS Distribucija objavljuje planirana isključenja za danas i naredna tri dana, za Beograd,
Novi Sad, Kragujevac, Niš i Kraljevo (sa ograncima: Jagodina, Čačak, Zaječar…). Ulicu
možete da pišete latinicom ili ćirilicom, sa kvačicama ili bez njih.

```bash
agent-reach struja search "Nemanjina" --text                          # moja ulica, sva područja, 4 dana
agent-reach struja search "Батајница" --day sutra --text              # naselje, samo sutra
agent-reach struja latest --region "Novi Sad" --day danas --text      # sve za jedno područje i dan
```

`--region`: `beograd` | `novi-sad` | `kragujevac` | `nis` | `kraljevo` | `all`;
`--day`: `0`–`3` (0 = danas) | `danas` | `sutra` | `prekosutra` | `all` | datum `YYYY-MM-DD`.
Vreme isključenja je u `raw.start` i `raw.end`. Kvarove (neplanirane nestanke) EPS ne objavljuje
u ovim tabelama.

Obaveštenje svako veče u 20 h ako je za sutra najavljeno isključenje u vašoj ulici
(`crontab -e`; zamenite ulicu svojom):

```cron
0 20 * * * PATH="$HOME/.local/bin:/opt/homebrew/bin:$PATH"; agent-reach struja search "Nemanjina" --region beograd --day sutra | jq -r 'select(.ok) | .items[] | "\(.title): \(.text)"' >> ~/struja.txt
```

Poruka agentu: *„Da li je ove nedelje planirano isključenje struje u Ulici Nemanjina u Beogradu?
Ako jeste, napiši kada i koliko dugo.“*

### 3.6 Kurs dinara (NBS)

```bash
agent-reach kurs rates --currency eur,usd,chf --text          # srednji kurs za danas
agent-reach kurs rates --currency EUR --kind efektiva --text  # kupovni i prodajni za gotovinu
agent-reach kurs rates --currency EUR --date 13.12.2026 --text  # nedelja: važi lista od petka (raw.date)
agent-reach kurs convert 100 evra --text                      # 100 EUR = 11778.60 RSD
agent-reach kurs convert 50000 dinara --to usd --text
```

Ovo je zvanični kurs NBS; banke i menjačnice imaju svoje kurseve. Za datum u budućnosti
dobija se `BAD_INPUT`.

### 3.7 Vreme, vazduh i upozorenja

```bash
agent-reach vreme forecast Kragujevac --days 3 --text          # sada + tri dana
agent-reach vreme forecast "Ниш" --days 1 --text               # ćirilica radi
agent-reach vreme air Beograd --text                           # EAQI, PM2.5, PM10 i najveći EAQI za 24 h
agent-reach vreme warnings --text                              # aktivna upozorenja RHMZ (žuto i više)
agent-reach vreme warnings --region Banat --day sutra --text
```

Upozorenja su po regionima RHMZ (Banat, Bačka, Beograd, Srem, Šumadija…), ne po gradovima:
Novi Sad je u Bačkoj, Pančevo u Banatu. Kad upozorenja nema, dobija se `NOT_FOUND`, što
znači „nema upozorenja“, a ne grešku. Prognoza i vazduh su podaci modela Open-Meteo, čiji je
besplatni API samo za nekomercijalnu upotrebu.

Obaveštenje svako jutro u 7 h kada je vazduh u Beogradu loš ili gori (EAQI 60 i više):

```cron
0 7 * * * PATH="$HOME/.local/bin:/opt/homebrew/bin:$PATH"; agent-reach vreme air Beograd | jq -r 'select(.ok) | .items[0] | select(.raw.european_aqi >= 60) | .title' >> ~/vazduh.txt
```

### 3.8 Otvoreni podaci (data.gov.rs)

```bash
agent-reach opendata search "budžet" --limit 5 --text           # latinica se traži i ćirilicom
agent-reach opendata search "kvalitet vazduha" --text
agent-reach opendata read https://data.gov.rs/sr/datasets/kvalitet-vazdukha/ --text   # linkovi za preuzimanje
```

Portal indeksira ćirilicu: upit bez kvačica (`budzet`) nalazi malo, pa pišite `budžet` ili
`буџет`. `read` vraća linkove resursa (CSV, XLSX); fajl zatim otvorite svojim alatom, na
primer `curl -O <link>`.

### 3.9 Novac za startap

```bash
agent-reach startutfunds programs --timeout 60     # zvanični programi Fonda za inovacionu delatnost
agent-reach startutfunds search "seed fond za startape" --text
agent-reach startutfunds read https://www.inovacionifond.rs/lat/program/serbia-ventures
```

Sajt Fonda ume da odgovara sporo; ako dobijete `TIMEOUT`, ponovite sa većim `--timeout`.

### 3.10 Oglasi i automobili (eksperimentalno)

```bash
agent-reach kupujemprodajem search "skuter" --limit 5 --text
agent-reach polovniautomobili search "golf 7" --limit 5 --text
```

Ovi sajtovi aktivno blokiraju automatizaciju: koristite ih retko, za lične pretrage. Kanal
može da prestane da radi bez najave.

### 3.11 YouTube: titl, transkript, sažetak

```bash
agent-reach youtube subtitle https://www.youtube.com/watch?v=... --lang sr
agent-reach youtube transcribe https://www.youtube.com/watch?v=...   # traži Groq/OpenAI ključ
```

Ključ unosite sami, u terminalu (nikad u čet): `agent-reach configure groq-key`.

Poruka agentu: *„Skini titl sa ovog predavanja i napravi beleške sa vremenskim oznakama.“*

### 3.12 Bilo koji link

```bash
agent-reach read https://www.rts.rs/vesti/...
agent-reach read https://cityexpert.rs/prodaja-nekretnina/beograd/...
agent-reach read https://example.com/neki-clanak    # nepoznat sajt → web kanal (čist tekst)
```

---

## 4. Automatski dnevni pregled

Skripta `~/bin/jutro.sh` koja svako jutro pravi beleške:

```bash
#!/bin/sh
export PATH="$HOME/.local/bin:/opt/homebrew/bin:/usr/local/bin:$PATH"   # cron ima kratak PATH
OUT=~/Pregled/$(date +%F).md
mkdir -p ~/Pregled
{
  echo "# Pregled $(date +%d.%m.%Y)"
  echo "## Vesti"
  agent-reach news latest --limit 10 | jq -r '.items[] | "- [\(.title)](\(.url))"'
  echo "## Provera činjenica"
  agent-reach factcheck latest --limit 3 | jq -r '.items[] | "- [\(.title)](\(.url))"'
  echo "## Struja sutra (Nemanjina)"
  agent-reach struja search "Nemanjina" --day sutra | jq -r '.items[] | "- \(.title): \(.text)"'
  echo "## Kurs NBS"
  agent-reach kurs rates --currency eur,usd,chf | jq -r '.items[] | "- \(.title)"'
  echo "## Vreme i vazduh"
  agent-reach vreme forecast Beograd --days 1 | jq -r '.items[] | "- \(.title)"'
  agent-reach vreme air Beograd | jq -r '.items[] | "- \(.title)"'
  echo "## Novi IT poslovi (7 dana)"
  agent-reach joberty latest --days 7D --limit 10 | jq -r '.items[] | "- [\(.title)](\(.url))"'
} > "$OUT"
```

```bash
chmod +x ~/bin/jutro.sh
crontab -e     # dodajte red:  0 8 * * * ~/bin/jutro.sh
```

---

## 5. Kada nešto ne radi

Pogledajte `error.code` i `error.hint` u odgovoru:

| Kod | Značenje | Šta da uradite |
|---|---|---|
| `BAD_INPUT` | pogrešni argumenti | `agent-reach channels` pokazuje tačne parametre |
| `NOT_FOUND` | nema rezultata | promenite upit (konkretnije, druga reč) |
| `TIMEOUT` | sajt sporo odgovara | ponovite sa `--timeout 60` |
| `RATE_LIMITED` | previše zahteva | sačekajte nekoliko minuta (vidi napomenu ispod) |
| `UPSTREAM_BROKEN` | sajt je promenio izgled ili je pao | probajte kasnije; ako traje, prijavite issue |
| `PLATFORM_BLOCKED` | sajt blokira automatski pristup | koristite pretragu svog agenta ili `web` kanal |
| `NEED_SETUP` | kanal nije dodat | `agent-reach add <kanal>` |
| `NEED_LOGIN` | potrebna je prijava | `agent-reach login <kanal>` — prijavljujete se **vi**, u prozoru koji se otvori |

**Napomena o pretrazi:** akcije `search` u kanalima `news`, `factcheck`, `nekretnine`,
`startutfunds` i `web` idu preko besplatnog Exa servisa, koji ima zajedničko ograničenje
broja upita. Kada se ono potroši, dobijate `RATE_LIMITED` sa porukom „Exa: You've hit Exa's
free MCP rate limit“, a Agent Reach tada **pauzira sve pretrage preko Exa-e na sat vremena**,
u svim kanalima, bez trošenja novih upita. Ostale akcije (`latest`, `read`, `watch`) i kanali
`infostud`, `joberty`, `startit`, `struja`, `kurs` i `vreme` rade normalno jer čitaju sajtove direktno
(`helloworld search` ide preko Exa-e samo kao rezervni put). `error.hint` kaže koliko sekundi
je ostalo; u međuvremenu agent može da pretražuje svojim alatima. Pretrage preko Exa-e ne
pokrećite u petlji ili skriptama koje se često ponavljaju.

Opšta provera: `agent-reach doctor --text`, pa `agent-reach check --text`.
Više u [troubleshooting.md](troubleshooting.md).

---

## 6. Šta Agent Reach nikad ne radi

- Ne objavljuje, ne komentariše, ne lajkuje i ne šalje poruke.
- Ne traži lozinke i ne prijavljuje se umesto vas.
- Ključeve (Groq, OpenAI, GitHub) unosite sami: `agent-reach configure <ključ>`.
