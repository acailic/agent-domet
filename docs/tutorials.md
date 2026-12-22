# Tutorijali — AIvidi u svakodnevnom radu

[English](tutorials_en.md) · [README](../README.md)

Kratka, praktična uputstva: od instalacije do gotovih „recepata“ za vesti, posao, plate,
stanove, isključenja struje, kurs dinara, vreme i vazduh, otvorene podatke, startap fondove i proveru činjenica. Kanali i akcije iz primera provereni su uživo 18.12.2026; čitljiv ispis `--text` je noviji i
proveren je testovima.

AIvidi možete da koristite na dva načina:

1. **Preko svog AI agenta (najlakše).** Pišete običnim jezikom, na srpskom, a agent sam
   poziva `aividi`. Ne morate da pamtite nijednu komandu.
2. **Iz terminala.** Sami kucate `aividi <kanal> <akcija>` i dobijate JSON, ili
   čitljiv tekst kada dodate `--text`. Korisno za skripte, automatska obaveštenja i proveru
   šta agent vidi.

---

## 0. Instalacija (oko 5 minuta)

**Najlakše:** pošaljite ovu poruku svom agentu (Claude Code, Codex, Cursor…):

```
Instaliraj AIvidi: https://raw.githubusercontent.com/acailic/aividi/main/docs/install.md
```

Agent sve uradi sam i na kraju prikaže kratku potvrdu: šta je instalirano, nekoliko primera šta
da ga pitate i kako da proverite status. Punu tabelu mogućnosti dobijate kad je zatražite.

**Ručno, iz terminala:**

```bash
uv tool install https://github.com/acailic/aividi/archive/refs/heads/main.zip
aividi setup --text   # uključuje podrazumevane kanale, postavlja skill i ispisuje kratku potvrdu
aividi doctor --text  # status kanala, bez mreže
aividi check --text   # uživo testira kanale
```

> ⚠️ Paket `agent-reach` na PyPI-ju **nije** ovaj projekat. Instalirajte samo sa GitHub-a.

Nemate `uv`? Na macOS-u/Linuxu: `curl -LsSf https://astral.sh/uv/install.sh | sh`.

---

## 1. Rad preko agenta — primeri poruka

Agent dobija uputstvo (skill) koje mu kaže kada i kako da koristi AIvidi. Vi samo pitate:

| Vi napišete | Agent pokreće |
|---|---|
| „Šta je novo danas u Srbiji?“ | `aividi news latest --limit 10` |
| „Šta piše BIRN ove nedelje?“ | `aividi news latest --source birn --limit 5` |
| „Koji su sledeći neradni dani? Kako da spojim vikend?“ | `aividi praznici next` · `aividi praznici bridges` |
| „Kad počinje zimski raspust u Vojvodini?“ | `aividi praznici school --region vojvodina` |
| „Gde je najjeftiniji iPhone 15 128GB?“ | `aividi cene search "iphone 15 128gb"` |
| „Kako je igrala Zvezda i kad je sledeća utakmica?“ | `aividi sport team zvezda` |
| „Da li je tačno da …? Proveri na Raskrikavanju.“ | `aividi factcheck search "…"` |
| „Nađi mi remote Python poslove u Srbiji.“ | `aividi joberty search python --location "Remote (Serbia)"` |
| „Kolika je plata senior backend developera?“ | `aividi helloworld wage "senior backend developer"` |
| „Dvosoban stan na Podbari, do 140.000 €.“ | `aividi nekretnine search "dvosoban stan Podbara Novi Sad"` |
| „Da li će sutra nestati struje u Nemanjinoj?“ | `aividi struja search "Nemanjina" --day sutra` |
| „Koliko je 250 evra u dinarima po kursu NBS?“ | `aividi kurs convert 250 evra` |
| „Kakvo će vreme biti vikendom na Zlatiboru?“ | `aividi vreme forecast Zlatibor --days 4` |
| „Da li je danas vazduh u Beogradu loš?“ | `aividi vreme air Beograd` |
| „Kakvi su utisci zaposlenih o Endavi?“ | `aividi poslodavac reviews Endava --text` |
| „Nađi otvorene podatke o budžetu Kragujevca.“ | `aividi opendata search "budžet Kragujevca"` |
| „Ima li državnih fondova za moj startap?“ | `aividi startutfunds programs` |
| „Prepiši mi titl sa ovog YouTube videa.“ | `aividi youtube subtitle <link> --lang sr` |
| „Pročitaj mi ovaj članak: <link>“ | `aividi read <link>` |
| „Šta se na Hacker News-u priča o Postgres backup-u?“ | `aividi hackernews search "postgres backup"` |
| „Ima li poznatih ranjivosti u requests 2.19.0?“ | `aividi packagehealth vulns requests --version 2.19.0` |
| „Šta ima novo o Javi na InfoQ-u?“ | `aividi infoq latest --topic Java` |
| „Gde je httpx definisao AsyncClient?“ | `aividi github code "class AsyncClient" --repo encode/httpx` |

Saveti za bolje odgovore:

- **Budite konkretni.** „PHP programer Niš“ daje bolje rezultate od „programer“: Infostud traži
  po celom tekstu oglasa, pa AIvidi prvo daje oglase sa upitom u naslovu, a posle njih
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
aividi <kanal> <akcija> [argumenti] [--limit N] [--timeout SEKUNDE] [--text]
aividi channels        # svi kanali, akcije i parametri (uvek tačno za vašu verziju)
aividi read <url>      # kanal se bira sam, po linku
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
aividi news latest --source birn --limit 2 --text
aividi read https://n1info.rs/vesti/... --text
```

Ispis izgleda ovako (skraćeno; ovo je običan raspored, onakav kad se izlaz preusmeri u fajl):

```
1. Serbia’s Year of Turmoil, Fire and Political Earthquake
   https://balkaninsight.com/2026/12/18/serbias-year-of-turmoil-...
   2026-12-18T07:00:00+00:00

   …tekst članka…
```

Ako tražite baš reč `--text`, stavite je posle `--`: `aividi web search -- --text`.
Recepti za automatizaciju koji filtriraju JSON koriste `jq` (`brew install jq` ili
`sudo apt install jq`); dnevni pregled iz poglavlja 4 radi i bez njega.

### Samo novo: `--new`

Dodajte `--new` bilo kojoj akciji i dobićete samo ono što isti upit ranije nije vratio.
Prvo pokretanje vraća sve i pamti šta je videlo; svako sledeće vraća samo nove stavke, ili
„Nema novih rezultata od prošlog puta.“ Isti upit znači isti kanal, akciju i parametre;
`--limit` se ne računa. Pamte se samo skraćeni otisci (hash) linkova, u
`~/.agent-reach/seen.json`, a ne upiti ni naslovi.

```bash
aividi joberty search python --new --text
aividi factcheck latest --limit 5 --new --text
aividi news latest --source istrazivacko --new --text
```

### Dnevni pregled: `briefing`

Jedna komanda daje vesti, kursnu listu NBS, prognozu i kvalitet vazduha za vaše mesto i
planirana isključenja struje za vašu ulicu:

```bash
aividi briefing --city Beograd --street Nemanjina --area beograd --text
```

- `--city` dodaje prognozu za danas i kvalitet vazduha; `--street` dodaje isključenja struje,
  a `--area` (`beograd`, `novisad`, `kragujevac`, `nis`, `kraljevo`) ih sužava na jednu oblast.
- `--currency eur,usd` bira valute (podrazumevano evro, dolar i franak), `--source` i `--news N`
  biraju vesti (podrazumevano 5).
- Sa `--new` vesti i isključenja pokazuju samo novo od prošlog pregleda, a kurs i vreme uvek.
- Ako jedan deo ne uspe (na primer sajt NBS ne odgovara), ostali se ipak prikažu, a uz taj deo
  piše greška.

AIvidi ne pamti vaš grad ni ulicu. Recite ih agentu jednom („zapamti da živim u
Nemanjinoj u Beogradu“), pa će ih on prosleđivati.

---

## 3. Recepti

### 3.1 Jutarnji pregled vesti

```bash
aividi news latest --limit 10 --text                 # mešano iz svih redakcija
aividi news latest --source rts --limit 5 --text     # jedan izvor, npr. n1, rts, blic, b92, krik…
aividi news latest --source istrazivacko --text      # grupa: BIRN, KRIK, CINS (biznis = Bizlife, Netokracija)
aividi news latest --source blic,b92 --text          # više izvora, odvojeno zarezima
aividi news search "Bor" --limit 5 --text            # pretraga po temi (preko Exa-e, vidi napomenu u odeljku 5)
aividi read https://n1info.rs/...    # ceo tekst članka, bez reklama i kolačića
```

Poruka agentu: *„Sažmi najvažnije vesti dana u 5 tačaka, sa linkovima.“*

### 3.2 Provera činjenica

```bash
aividi factcheck latest --limit 5 --text
aividi factcheck search "izborne prevare" --text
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
aividi infostud search "vozač C kategorije" --limit 5 --text
aividi infostud search "php програмер" --limit 5 --text           # ćirilica radi
aividi joberty search engineer --location "Remote (Serbia)" --text
aividi joberty latest --days 7D --limit 10 --text              # oglasi iz poslednjih 7 dana
aividi startit latest --senioritet senior --limit 5 --text
aividi infostud read https://poslovi.infostud.com/posao/...   # ceo oglas
```

**Koliko da tražim?**

```bash
aividi helloworld wage "backend developer" \
  | jq -r '.items[0].raw | "Medijana: \(.medianWage) EUR, raspon \(.minWage)–\(.maxWage) (uzorak \(.sampleSize))"'
# Medijana: 1812 EUR, raspon 637–5000 (uzorak 118)
```

Poruka agentu: *„Nađi 10 remote backend poslova, za svaki pročitaj oglas i napravi tabelu:
firma, tehnologije, senioritet, plata ako je navedena. Uporedi sa medijanom sa HelloWorld-a.“*

### 3.4 Stan: pretraga i obaveštenje o novim oglasima

```bash
aividi nekretnine search "troiposoban stan Vračar" --limit 5 --text
aividi nekretnine latest --limit 10 --text
aividi nekretnine read https://www.4zida.rs/prodaja-stanova/...
```

`watch` vraća **samo oglase koje prethodno pokretanje još nije videlo**. Prvo pokretanje
samo pamti trenutno stanje; posle toga dobijate samo nove oglase.

```bash
aividi nekretnine watch --query izdavanje --limit 5
```

Automatski, svakog sata, sa obaveštenjem u fajl (`crontab -e`). Cron ne vidi vaš uobičajeni
`PATH`, pa ga red postavlja sam (`uv` instalira u `~/.local/bin`, Homebrew u `/opt/homebrew/bin`):

```cron
0 * * * * PATH="$HOME/.local/bin:/opt/homebrew/bin:$PATH"; aividi nekretnine watch --query izdavanje --limit 20 | jq -r '.items[] | "\(.title) \(.url)"' >> ~/novi-stanovi.txt
```

### 3.5 Isključenja struje

EPS Distribucija objavljuje planirana isključenja za danas i naredna tri dana, za Beograd,
Novi Sad, Kragujevac, Niš i Kraljevo (sa ograncima: Jagodina, Čačak, Zaječar…). Ulicu
možete da pišete latinicom ili ćirilicom, sa kvačicama ili bez njih.

```bash
aividi struja search "Nemanjina" --text                          # moja ulica, sva područja, 4 dana
aividi struja search "Батајница" --day sutra --text              # naselje, samo sutra
aividi struja latest --region "Novi Sad" --day danas --text      # sve za jedno područje i dan
```

`--region`: `beograd` | `novi-sad` | `kragujevac` | `nis` | `kraljevo` | `all`;
`--day`: `0`–`3` (0 = danas) | `danas` | `sutra` | `prekosutra` | `all` | datum `YYYY-MM-DD`.
Vreme isključenja je u `raw.start` i `raw.end`. Kvarove (neplanirane nestanke) EPS ne objavljuje
u ovim tabelama.

Obaveštenje svako veče u 20 h ako je za sutra najavljeno isključenje u vašoj ulici
(`crontab -e`; zamenite ulicu svojom):

```cron
0 20 * * * PATH="$HOME/.local/bin:/opt/homebrew/bin:$PATH"; aividi struja search "Nemanjina" --region beograd --day sutra | jq -r 'select(.ok) | .items[] | "\(.title): \(.text)"' >> ~/struja.txt
```

Poruka agentu: *„Da li je ove nedelje planirano isključenje struje u Ulici Nemanjina u Beogradu?
Ako jeste, napiši kada i koliko dugo.“*

### 3.6 Kurs dinara (NBS)

```bash
aividi kurs rates --currency eur,usd,chf --text          # srednji kurs za danas
aividi kurs rates --currency EUR --kind efektiva --text  # kupovni i prodajni za gotovinu
aividi kurs rates --currency EUR --date 13.12.2026 --text  # nedelja: važi lista od petka (raw.date)
aividi kurs convert 100 evra --text                      # 100 EUR = 11778.60 RSD
aividi kurs convert 50000 dinara --to usd --text
```

Ovo je zvanični kurs NBS; banke i menjačnice imaju svoje kurseve. Za datum u budućnosti
dobija se `BAD_INPUT`.

### 3.7 Vreme, vazduh i upozorenja

```bash
aividi vreme forecast Kragujevac --days 3 --text          # sada + tri dana
aividi vreme forecast "Ниш" --days 1 --text               # ćirilica radi
aividi vreme air Beograd --text                           # EAQI, PM2.5, PM10 i najveći EAQI za 24 h
aividi vreme warnings --text                              # aktivna upozorenja RHMZ (žuto i više)
aividi vreme warnings --region Banat --day sutra --text
```

Upozorenja su po regionima RHMZ (Banat, Bačka, Beograd, Srem, Šumadija…), ne po gradovima:
Novi Sad je u Bačkoj, Pančevo u Banatu. Kad upozorenja nema, dobija se `NOT_FOUND`, što
znači „nema upozorenja“, a ne grešku. Prognoza i vazduh su podaci modela Open-Meteo, čiji je
besplatni API samo za nekomercijalnu upotrebu.

Obaveštenje svako jutro u 7 h kada je vazduh u Beogradu loš ili gori (EAQI 60 i više):

```cron
0 7 * * * PATH="$HOME/.local/bin:/opt/homebrew/bin:$PATH"; aividi vreme air Beograd | jq -r 'select(.ok) | .items[0] | select(.raw.european_aqi >= 60) | .title' >> ~/vazduh.txt
```

### 3.8 Otvoreni podaci (data.gov.rs)

```bash
aividi opendata search "budžet" --limit 5 --text           # latinica se traži i ćirilicom
aividi opendata search "kvalitet vazduha" --text
aividi opendata read https://data.gov.rs/sr/datasets/kvalitet-vazdukha/ --text   # linkovi za preuzimanje
```

Portal indeksira ćirilicu: upit bez kvačica (`budzet`) nalazi malo, pa pišite `budžet` ili
`буџет`. `read` vraća linkove resursa (CSV, XLSX); fajl zatim otvorite svojim alatom, na
primer `curl -O <link>`.

### 3.9 Novac za startap

```bash
aividi startutfunds programs --timeout 60     # zvanični programi Fonda za inovacionu delatnost
aividi startutfunds search "seed fond za startape" --text
aividi startutfunds read https://www.inovacionifond.rs/lat/program/serbia-ventures
```

Sajt Fonda ume da odgovara sporo; ako dobijete `TIMEOUT`, ponovite sa većim `--timeout`.

### 3.10 Oglasi i automobili (eksperimentalno)

```bash
aividi kupujemprodajem search "skuter" --limit 5 --text
aividi polovniautomobili search "golf 7" --limit 5 --text
```

Ovi sajtovi aktivno blokiraju automatizaciju: koristite ih retko, za lične pretrage. Kanal
može da prestane da radi bez najave.

### 3.11 YouTube: titl, transkript, sažetak

```bash
aividi youtube subtitle https://www.youtube.com/watch?v=... --lang sr
aividi youtube transcribe https://www.youtube.com/watch?v=...   # traži Groq/OpenAI ključ
```

Ključ unosite sami, u terminalu (nikad u čet): `aividi configure groq-key`.

Poruka agentu: *„Skini titl sa ovog predavanja i napravi beleške sa vremenskim oznakama.“*

### 3.12 Bilo koji link

```bash
aividi read https://www.rts.rs/vesti/...
aividi read https://cityexpert.rs/prodaja-nekretnina/beograd/...
aividi read https://example.com/neki-clanak    # nepoznat sajt → web kanal (čist tekst)
```

---

## 4. Automatski dnevni pregled

Skripta `~/bin/jutro.sh` koja svako jutro pravi beleške. Uz `--new` svaki dan dobijate samo
vesti, provere činjenica i poslove koje juče niste videli:

```bash
#!/bin/sh
export PATH="$HOME/.local/bin:/opt/homebrew/bin:/usr/local/bin:$PATH"   # cron ima kratak PATH
OUT=~/Pregled/$(date +%F).txt
mkdir -p ~/Pregled
{
  aividi briefing --city Beograd --street Nemanjina --area beograd --news 10 --new --text
  echo
  echo "== Provera činjenica =="
  aividi factcheck latest --limit 3 --new --text
  echo
  echo "== Novi IT poslovi =="
  aividi joberty latest --days 7D --limit 10 --new --text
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
| `BAD_INPUT` | pogrešni argumenti | `aividi channels` pokazuje tačne parametre |
| `NOT_FOUND` | nema rezultata | promenite upit (konkretnije, druga reč) |
| `TIMEOUT` | sajt sporo odgovara | ponovite sa `--timeout 60` |
| `RATE_LIMITED` | previše zahteva | sačekajte nekoliko minuta (vidi napomenu ispod) |
| `UPSTREAM_BROKEN` | sajt je promenio izgled ili je pao | probajte kasnije; ako traje, prijavite issue |
| `PLATFORM_BLOCKED` | sajt blokira automatski pristup | koristite pretragu svog agenta ili `web` kanal |
| `NEED_SETUP` | kanal nije dodat | `aividi add <kanal>` |
| `NEED_LOGIN` | potrebna je prijava | `aividi login <kanal>` — prijavljujete se **vi**, u prozoru koji se otvori |

**Napomena o pretrazi:** akcije `search` u kanalima `news`, `factcheck`, `nekretnine`,
`startutfunds` i `web` idu preko besplatnog Exa servisa, koji ima zajedničko ograničenje
broja upita. Kada se ono potroši, dobijate `RATE_LIMITED` sa porukom „Exa: You've hit Exa's
free MCP rate limit“, a AIvidi tada **pauzira sve pretrage preko Exa-e na sat vremena**,
u svim kanalima, bez trošenja novih upita. Ostale akcije (`latest`, `read`, `watch`) i kanali
`infostud`, `joberty`, `startit`, `struja`, `kurs` i `vreme` rade normalno jer čitaju sajtove direktno
(`helloworld search` ide preko Exa-e samo kao rezervni put). `error.hint` kaže koliko sekundi
je ostalo; u međuvremenu agent može da pretražuje svojim alatima. Pretrage preko Exa-e ne
pokrećite u petlji ili skriptama koje se često ponavljaju.

Opšta provera: `aividi doctor --text`, pa `aividi check --text`.
Više u [troubleshooting.md](troubleshooting.md).

---

## 6. Šta AIvidi nikad ne radi

- Ne objavljuje, ne komentariše, ne lajkuje i ne šalje poruke.
- Ne traži lozinke i ne prijavljuje se umesto vas.
- Ključeve (Groq, OpenAI, GitHub) unosite sami: `aividi configure <ključ>`.
