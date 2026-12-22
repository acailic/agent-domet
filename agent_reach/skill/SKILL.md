---
name: agent-reach
description: >
  Samo-čitanje: pretraga, čitanje, komentari, titlovi. Koristi kad korisnik
  pomene ili nalepi link sa srpskih izvora: N1, RTS, Danas, Nova, Vreme, RSE, BIRN (vesti);
  Raskrikavanje, Istinomer (provera činjenica); Infostud, Startit, Joberty, HelloWorld.rs
  (poslovi, plate, utisci); Fond za inovacionu delatnost (startapi); 4zida, CityExpert, nekretnine.rs
  (nekretnine); EPS (struja); NBS (kurs); RHMZ (vreme); data.gov.rs (otvoreni podaci);
  KupujemProdajem, PolovniAutomobili (oglasnici); TikTok trend pesme; ili sa X/Twitter, Reddit,
  YouTube (transkripcija), GitHub, Hacker News, InfoQ, OSV (ranjivosti), LinkedIn, Instagram,
  Facebook; ili kaže „nađi, pretraži,
  pročitaj“, a sopstvena pretraga ne uspeva ili ne daje ceo tekst; ili želi da
  instalira, doda ili ukloni platformu, da se prijavi ili odjavi, vidi status, nadogradi ili
  ukloni AIvidi. Nikad ne objavljuje, ne komentariše, ne lajkuje, ne šalje poruke; ne
  prijavljuje se umesto korisnika i ne traži lozinke. Javni sadržaj: prvo sopstveni alati,
  Reach dopunjuje.
metadata:
  homepage: https://github.com/acailic/aividi
  version: "{{VERSION}}"
---

# AIvidi

Jedna komanda za sve platforme: `aividi` (stari naziv `agent-reach` radi isto). Samo čitanje; podrazumevano ispisuje jedan JSON objekat.

## Izbor puta

Koristi ovaj lokalni skill: prvo reci „koristim aividi skill (kanal X)“ (kad se jednom pozove, ova pravila važe do kraja sesije), pa postupaj ovako:

- Za javni sadržaj prvo koristi sopstvenu pretragu i čitanje (po potrebi sa `site:domen`). Odvojeno proveri tekst, komentare i titlove; kad su dovoljni, odgovori direktno, bez dodavanja kanala i bez prijave.
- Reach koristi kad tvoji alati nisu dostupni, rezultat nema ono što korisniku treba, ili korisnik traži akciju na sajtu koju kanal objavljuje. Nisi siguran koje akcije i parametri postoje? Pokreni `aividi channels`.
- Dodat kanal (podrazumevan ili dodat sa `add`) šalje pretragu i čitanje direktno svom alatu. Za kanale koji još nisu dodati, pretraga i čitanje prvo probaju anonimni javni pristup; rezultati to označavaju sa `backend: public-web`. `--backend public-web` ograničava na javni web; `--backend <backend>` bira alat sajta.
- Ime platforme ili link samo identifikuju izvor; nikad sami ne pokreću instalaciju ili prijavu.
- Izvodi, ljuske stranica, brojevi komentara i liste titlova nisu tekst, komentari ni titlovi; reci šta imaš. Ako korisnik preskoči prijavu, ipak isporuči javne rezultate koje već imaš.

```bash
aividi channels                      # akcije i parametri po kanalu
aividi <kanal> <akcija> [argumenti]   # npr. aividi news search "inflacija" --limit 5
aividi read <url>                    # bira kanal po linku
aividi briefing --city Beograd       # vesti, kurs, vreme i vazduh (i struja uz --street)
```

## Rezultati i greške

- `ok: true` → sadržaj je u `items`; svaka stavka ima `title / url / author / published_at / text`, a sirovi podaci u `raw`.
- `ok: false` → postupaj prema `error.code` i prati `error.hint`:

| error.code | Šta da uradiš |
|---|---|
| `NEED_SETUP` | Nedostaje zavisnost ili ključ. Pokreni `aividi add <kanal>` kako hint kaže; ključ unosi korisnik, zatim `aividi configure <ključ>` |
| `NEED_LOGIN` | Zadrži postojeće rezultate i reci korisniku da je potrebna prijava; `aividi login <kanal>` otvara pregledač i korisnik se sam prijavljuje. Nikad se ne prijavljuj umesto korisnika i ne traži lozinku |
| `UPSTREAM_BROKEN` | Platforma trenutno ne radi; `message` sadrži ono što je prijavljeno. Reci korisniku koja platforma nije dostupna i otprilike zašto, imenom platforme, bez imena alata; `aividi update` pokreni jednom, tek kad korisnik pristane, i samo ako poruka ukazuje na zastareo alat; nikad ne ponavljaj u petlji |
| `TIMEOUT` | Proveri u kom stadijumu je pao poziv i status kanala (`aividi doctor --text`); ne ponavljaj i ne otvaraj prozore u petlji |
| `RATE_LIMITED` | Platforma je ograničila broj zahteva; Reach je pauzirao kanal. Čekaj `retry_after_seconds`; ne menjaj backend. Ako je limit Exa-in (poruka počinje sa „Exa“), pauzirane su samo pretrage preko Exa-e u svim kanalima, a ostale akcije (`latest`, `read`) rade; za pretragu koristi sopstveni alat |
| `PLATFORM_BLOCKED` | Platforma traži verifikaciju (captcha ili provera rizika). Stani; korisnik to rešava na zvaničnoj stranici. Ne menjaj nalog ni backend |
| `BUSY` | Pregledač je ostao popunjen i tokom 2 minuta čekanja u redu, ili korisnik ima otvoren prozor za prijavu. Pokušaj kasnije, ili kad korisnik kaže da se prijavio; ne zatvaraj prozor i ne menjaj profil |
| `NOT_FOUND` | Sadržaj ne postoji; proveri link ili ID |
| `BAD_INPUT` | Pogrešni argumenti; pokreni `aividi channels` za upotrebu |

Kad dobiješ `PLATFORM_BLOCKED`, `RATE_LIMITED`, `NEED_LOGIN` ili `BUSY`, zaustavi ovaj pokušaj; ne ponavljaj sa drugim nalogom, backendom ni pregledačem. Greška na mreži ili na jednom računaru ne znači da „platforma zahteva prijavu“.

## Pamćenje i dnevni pregled

- Reach ne čuva profil korisnika. Grad, ulicu (za `struja`), valute i teme koje korisnik prati pamti ti, u svojoj memoriji, i to samo kad korisnik pristane; ako nešto ne znaš, pitaj jednom. Te vrednosti prosleđuj kao argumente.
- Za „šta ima novo“ i ponovljene provere dodaj `--new` bilo kojoj akciji: vraćaju se samo stavke koje isti upit (isti kanal, akcija i parametri, bez `--limit`) ranije nije vratio. `meta.new` daje `first_run`, `new` i `seen_before`; prvo pokretanje vraća sve. Prazna lista sa `ok: true` znači da nema ničeg novog.
- Za dnevni pregled pokreni `aividi briefing --city <mesto> --street <ulica> [--area beograd|novisad|kragujevac|nis|kraljevo] [--currency eur,usd] [--source <izvor>] [--news N] [--new]`. Daje vesti, kurs NBS, prognozu i kvalitet vazduha i planirana isključenja struje u jednom odgovoru. Svaka stavka ima `raw.section` i `raw.action`, a `meta.sections` za svaki deo kaže da li je uspeo i zašto nije. Deo koji nije uspeo ne obara ceo pregled. Sa `--new` vesti i isključenja pokazuju samo novo, a kurs i vreme uvek.

## Prijava i namenski pregledač

Svi kanali koji koriste pregledač dele jedan namenski pregledač (po mogućnosti CloakBrowser, inače instalirani Chrome). Podrazumevano radi bez prozora, zatvara se posle 10 minuta neaktivnosti i ponovo se otvara pri sledećem pozivu. Pozivi mogu da teku paralelno, i iz podagenata: najviše 2 po platformi i 4 ukupno odjednom, ostali čekaju u redu, a dve pretrage na istoj platformi počinju najmanje 10 sekundi jedna posle druge.

Prvi put kad se neki sajt koristi, ako je korisnikov Chrome povezan sa OpenCLI ekstenzijom, prijava za taj sajt se jednom kopira u namenski pregledač i posle se koristi ta kopija; kopira se samo taj sajt, a izvorni pregledač se ne dira. Tek kad je prijava istekla ili nema odakle da se kopira, korisnik pokreće `aividi login <kanal>` i prijavljuje se sam. Osvežavanje, izbor izvora i odjava su u [Sesije](references/sessions.md): čitaj to kad korisnik želi da se prijavi, odjavi ili promeni nalog, ili kad dobiješ `NEED_LOGIN`.

## Napomene o platformama

- `cene search <proizvod>` poredi cene u Kliklaku, Gigatronu, Tehnomaniji i na KupujemProdajem i vraća linkove; nikad ne kupuje i ne puni korpu. Cene Gigatrona i Tehnomanije (`raw.price_from: search-index`) mogu da kasne: reci to korisniku. Prodavnica koja nije odgovorila je u `meta.warnings`.
- Startit ima malo remote oglasa: kad ih nema, `latest --rad remote` vraća `NOT_FOUND`; za remote poslove koristi `joberty --location "Remote (Serbia)"`.
- `poslodavac reviews <kompanija>` spaja utiske sa HelloWorld.rs i Joberty-ja (`--source` uzima jedan sajt); `search` pronalazi kompaniju pod nazivom koji sajt koristi, a `read` čita stranicu kompanije. Ocene su skala samog sajta; to su utisci zaposlenih i kandidata, a ne zvanični podaci. Joberty bez prijave daje samo dva najnovija utiska svake vrste.
- `factcheck`: članci sa `istinomer.rs` idu preko web rute jer je domen iza Cloudflare-a; `istinomer.org` daje HTML direktno.
- `helloworld wage` vraća statistiku jedne pozicije u EUR, onako kako je sajt objavljuje; slug pošalji kao na sajtu (`senior-backend-developer`).
- `nekretnine`: `latest` i `watch` pokrivaju samo 4zida; CityExpert i nekretnine.rs pokrivaju `search` i `read`.
- `struja`: samo planirana isključenja EPS-a, danas do +3 dana, za pet područja (Beograd, Novi Sad, Kragujevac, Niš, Kraljevo); kvarove ne pokriva. `search` prihvata ulicu, naselje ili opštinu, latinicom ili ćirilicom.
- `kurs`: zvanični kurs NBS (srednji, devize, efektiva) za bilo koji dan do danas; vikendom i praznikom važi poslednja lista, a `raw.date` kaže koja. `convert 100 EUR` računa po srednjem kursu; kursevi banaka i menjačnica nisu uključeni.
- `vreme`: `forecast` i `air` primaju mesto latinicom, ćirilicom ili kao `lat,lon` (prvo se traži u Srbiji); to su podaci modela Open-Meteo, a ne merenja RHMZ. `warnings` daje aktivna upozorenja RHMZ (podrazumevano žuta i viša) po regionima (Banat, Bačka, Beograd, Srem, Šumadija…), ne po gradovima; kad ih nema, vraća `NOT_FOUND`.
- `opendata`: data.gov.rs indeksira ćirilicu, pa se latinični upit traži i ćirilicom; upit bez dijakritika (`budzet`) nalazi malo, pa piši `budžet` ili `буџет`. `read` daje opis skupa i linkove resursa (CSV, XLSX, JSON); fajl otvori svojim alatom.
- `hackernews`: `search` traži priče (podrazumevano), komentare, Show HN ili Ask HN, po relevantnosti ili `--sort date`; `top` je trenutna naslovna strana; `read` daje priču pa komentare redom (dubina u `raw.depth`, najviše 200).
- `infoq`: `latest` daje najnovije članke (oko 15 u feedu), a `--topic Java` filtrira slobodne oznake po delu reči; `read` čita jedan članak. Nema pretrage; robots.txt traži pauzu od 3 sekunde između zahteva, pa ne čitaj više članaka zaredom.
- `packagehealth vulns <paket> [--version X] [--ecosystem npm]`: upozorenja iz OSV-a sa verzijama koje ih ispravljaju (`raw.fixed`); podrazumevani ekosistem je PyPI. Prazan rezultat znači da OSV ne zna ni za jedno upozorenje ili da je naziv pogrešan, pa ga ne predstavljaj kao dokaz da je paket bezbedan.
- `infostud search`: sajt traži po celom tekstu oglasa i ređa po datumu; Reach prvo daje oglase sa upitom u naslovu, a `raw.match.title` 0 znači da se upit pojavljuje samo negde u tekstu oglasa.
- `kupujemprodajem` i `polovniautomobili` su eksperimentalni: sajtovi su iza Cloudflare-a, pa su `UPSTREAM_BROKEN` i `PLATFORM_BLOCKED` mogući.
- `github code <tekst> [--lang Python] [--repo vlasnik/repo]`: traži tekst u fajlovima; traži prijavu (gh ili token) i dozvoljava 10 zahteva u minuti, pa ne ponavljaj u petlji. `raw.repository` i `raw.path` kažu gde je pogodak, a `text` daje izvode.
- Šta svaka platforma nudi javno, a šta Reach dodaje, je u [Obim mogućnosti](references/capabilities.md): čitaj kad korisnik pita „šta može da dobije“ ili „da li je kompletno“, ili kad treba da proceniš potpunost.

## Kanali

{{CHANNEL_TABLE}}

Kanali nivoa `default` se instaliraju podrazumevano i mogu da se uklone; ažuriranje nikad ne vraća uklonjeni. Kolona `login` je ulazna tačka za prijavu, ne uslov za javni sadržaj.

## Posle instalacije

Posle `aividi setup` (i posle `aividi update` kad vrati `installation_report`), prikaži korisniku `result.installation_report.summary` onakav kakav je; ako ga nema, prikaži `result.installation_report.markdown`. Bez dodavanja, izbacivanja, promene redosleda, dodatnog pozdrava ili tabela. Program ga generiše. Punu tabelu (`result.installation_report.markdown`, sačuvanu i na `installation_report.path`) prikaži samo kad korisnik zatraži detalje.

## Kad korisnik želi da upravlja AIvidi-om

| Korisnik kaže | Ti pokrećeš |
|---|---|
| Dodaj platformu | `aividi add <kanal>`; zavisnosti se instaliraju same. Reci korisniku samo šta mora da uradi (da se prijavi ili da unese ključ) |
| Ukloni platformu | `aividi remove <kanal>` |
| Prijava / prijava je istekla | `aividi login <kanal>`; korisnik se sam prijavljuje u prozoru koji se otvori |
| Odjava | `aividi logout <kanal>` |
| Status / šta radi | `aividi doctor --text`; za probu uživo `aividi check <kanal> --text` |
| Nadogradnja | `aividi update` |
| Uklanjanje | prvo prikaži `aividi uninstall --dry-run`, pa tek posle potvrde `aividi uninstall` |
| Da i drugi AI koristi AIvidi | `aividi skill link <folder veština tog AI-ja>`; `aividi skill` pokazuje gde je sada |
| Da jedan AI ne dobija skill na nivou korisnika (npr. registrovan po projektu) | `aividi skill unlink <folder veština tog AI-ja>`; setup i update ga više ne vraćaju |

Rešavanje problema, održavanje pregledača i detalji uklanjanja su u [Održavanje](references/maintenance.md): čitaj kad ažuriranje ne uspe, kad se pregledač ne pokreće ili kad korisnik želi da ukloni AIvidi.

## Kad postoji nova verzija

Svaki rezultat sa `meta.update` znači da postoji novija verzija. Pomeni je jednom po razgovoru, jezikom korisnika, običnim rečima:

1. AIvidi ima novu verziju (`meta.update.latest`).
2. Šta se promenilo: 1 do 3 kratke tačke iz `meta.update.notes`.
3. Pitaj da li da se ažurira; `aividi update` pokreni tek posle saglasnosti.

## Crvene linije

- Samo čitanje. Nikad ne objavljuj, komentariši, lajkuj niti šalji poruke.
- Nikad se ne prijavljuj umesto korisnika; nikad ne traži ni ispisuj lozinke, kolačiće ni druge podatke za prijavu.
- Obični upiti ne menjaju zavisnosti i ne ažuriraju sami.
