# Kanali

[← README](../README.md) · [Tutorijali](tutorials.md) · [English](channels_en.md)

Detaljan opis svih kanala: akcije, parametri, primeri i ograničenja.

Ovaj fork dodaje srpske kanale i `tiktokcharts` (TikTok trend lista preko javnog sajta); svetski kanali (YouTube, GitHub, Instagram…) su ista komanda kao u upstream projektu i na kraju su, kao dodatni. Komanda `agent-reach channels` vraća sve kanale na vašoj instalaciji, sa akcijama i parametrima.

Nivoi: **podrazumevano** (radi odmah posle instalacije), **opciono** (`agent-reach add <kanal>`), **eksperimentalno** (radi, ali platforme aktivno blokiraju automatizaciju i kanal može da prestane da radi bez najave).

## Srpski kanali

### news — srpske i regionalne vesti

Pretraga i čitanje članaka iz 17 redakcija: N1 Info, RTS, Danas, Nova.rs, Vreme, Radio Slobodna Evropa (srpska služba), BIRN/Balkan Insight, Politika, Blic, B92, Nedeljnik, KRIK, CINS, Cenzolovka, Radar, Netokracija (tehnologija i startapi) i Bizlife (biznis). Većina ima RSS; pretragu pokriva Agent Reach jer nijedan sajt nema javnu pretragu koju može da pozove. Politika se pretražuje i čita, ali nema svoj feed u `latest`: njen robots.txt zabranjuje `*/rss` za sve agente.

- `latest [limit] [source]` — najnoviji naslovi. `source` bira jedan izvor (`n1` | `rts` | `danas` | `nova` | `vreme` | `rse` | `birn` | `blic` | `b92` | `nedeljnik` | `krik` | `cins` | `cenzolovka` | `radar` | `netokracija` | `bizlife`), grupu (`istrazivacko` = BIRN, KRIK, CINS; `biznis` = Bizlife, Netokracija) ili listu odvojenu zarezima (`krik,cins`); podrazumevano (`all`) spaja sve izvore i naslove bira naizmenično (round-robin), pa lista sa malim limitom obuhvata više redakcija (RSS feedovi + naslovna strana RTS-a; ako jedan izvor padne, ostali i dalje rade).
- `search <query> [limit]` — pretraga članaka preko Exa-a, ograničena na domene iznad.
- `read <url>` — pun tekst članka, očišćen od navigacije i kolačića; ako je izvučeni tekst prekratak, pokušava se ponovo preko web rute.

```bash
agent-reach news latest --limit 10
agent-reach news latest --source birn --limit 5
agent-reach news latest --source istrazivacko --limit 5
agent-reach news latest --source blic,b92,krik --limit 6
agent-reach news search Beograd --limit 5
agent-reach read https://n1info.rs/vesti/...
```

### factcheck — provera činjenica (Raskrikavanje + Istinomer)

Kanal za verifikaciju: najnoviji fact-checkovi i pretraga po tvrdnji, korisno kao izvor provere za agentske tvrdnje.

- `latest [limit]` — najnoviji fact-checkovi iz oba feeda (Raskrikavanje RSS + Istinomer RSS; jedan na drugi nadovezani).
- `search <query> [limit]` — pretraga fact-checkova preko Exa-a, ograničena na `raskrikavanje.rs` i `istinomer.org`/`istinomer.rs`.
- `read <url>` — pun tekst fact-checka.

```bash
agent-reach factcheck latest --limit 5
agent-reach factcheck search "izborne prevare"
agent-reach read https://istinomer.org/...
```

Napomena: `istinomer.rs` (gde feedovi vode) iza je Cloudflare-a; članci sa tog domena čitaju se preko web rute (Jina), dok `istinomer.org` daje HTML direktno.

### infostud — poslovi u Srbiji (Poslovi.infostud.com)

Najveći srpski oglasnik za posao. Pretraga ide preko sajtovih sopstvenih slug URL-ova (`/oglasi-za-posao-<query>?scope=full`), uz automatsku transliteraciju dijakritika (č→c, đ→dj, š→s).

- `search <query> [limit]` — oglasi za posao: naslov, firma, lokacija, plata (RSD), kategorija, datum objave. Sajt traži po celom tekstu oglasa i ređa po datumu, pa Agent Reach preuređuje rezultate: prvo oglasi sa rečima upita u naslovu, poziciji ili tagovima, zatim oni sa njima u lokaciji, kategoriji ili firmi, pa ostali. `raw.match` kaže koliko reči je nađeno (`title`, `other`); kad prva strana nema dovoljno pogodaka, čitaju se i strane 2 i 3.
- `read <url>` — pun oglas: opis posla, plata, firma, lokacija, rok za prijavu, smena, da li je potreban CV, remote/hybrid oznake.

```bash
agent-reach infostud search "python developer" --limit 5
agent-reach infostud read https://poslovi.infostud.com/posao/.../770923
```

### startit — IT poslovi (Startit Poslovi)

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

### poslodavac — utisci o poslodavcima (HelloWorld.rs, Joberty)

Utisci zaposlenih i iskustva sa intervjua o kompanijama, sa dva sajta koja ih objavljuju bez prijave: HelloWorld.rs (javan HTML) i Joberty (javni JSON API, sa utiscima o firmi, intervjuima, kulturom i platama). Naziv kompanije se traži na svakom sajtu posebno, pa `reviews` spaja ono što oba znaju.

- `reviews <kompanija> [limit] [source]` — utisci i iskustva sa intervjua: pozicija, ocena (skala 1–5), preporuka, plusevi i minusi, odgovor kompanije. `source` = `helloworld` | `joberty`.
- `search <kompanija> [limit]` — kompanije na oba sajta, sa ocenom i brojem utisaka.
- `read <url>` — utisci sa stranice kompanije (`helloworld.rs/kompanija/...` ili `joberty.com/sr/it-company/...`).

```bash
agent-reach poslodavac reviews Endava --limit 6 --text
agent-reach poslodavac reviews "Vega IT" --source helloworld
agent-reach poslodavac search HTEC
agent-reach read https://www.helloworld.rs/kompanija/Endava/36/utisci
```

Napomena: to su mišljenja zaposlenih i kandidata onako kako su objavljena, a ne zvanični podaci. Joberty bez prijave daje samo dva najnovija utiska svake vrste (o firmi, intervju, kultura, plata…), najviše dvanaest; naziv kompanije se traži po srpskim podružnicama prvo, jer Joberty istu firmu vodi po državama.

### joberty — IT poslovi (Joberty)

Joberty je svetski IT oglasnik sa jakom prisutnošću u Srbiji. Sajt je SPA, ali podatke daje preko javnog JSON API-ja (`backend.joberty.com`) — bez prijave i bez ključeva.

- `search <query> [limit] [location] [domain] [seniority] [days]` — pretraga po ključnoj reči (naslov, opis, tehnologije).
  - `location` — grad, npr. `Belgrade (Serbia)`, `Novi Sad (Serbia)`, ili `Remote (Serbia)` za remote poslove za kandidate u Srbiji.
  - `domain` — oblast: `DevOps`, `Backend`, `Frontend`, `Fullstack`, `QA`, `Mobile`, `Cyber security`, `Data Science`…
  - `seniority` — `Internship` | `Junior` | `Intermediate` | `Senior`.
  - `days` — starost oglasa: `1D` | `3D` | `7D` | `15D`.
- `latest [limit] [...]` — najnoviji oglasi, isti filteri.
- `read <url>` — pun opis, tehnologije, senioritet, gradovi, website kompanije, rok trajanja i link za prijavu.

```bash
agent-reach joberty search engineer --location "Remote (Serbia)"
agent-reach joberty latest --days 7D
agent-reach joberty read https://www.joberty.com/sr/job/.../84006
```

### helloworld — IT poslovi i plate (HelloWorld.rs)

HelloWorld.rs je IT oglasnik koji javno objavljuje podatke o platama. Stranice su server-rendered; oglasi žive na `/posao/<naslov>/<firma>/<id>`, a plate na `/plate/<pozicija>`.

- `search <query> [limit]` — pretraga po tehnologiji (slug stranica `/oglasi-za-posao/<tag>`, npr. `python`, `devops`); ako tag ne postoji, pada na Exa pretragu ograničenu na `helloworld.rs`.
- `latest [limit]` — najnoviji oglasi (sajtovi podrazumevani redosled).
- `read <url>` — pun oglas: firma, datum objave, rok, remote oznaka i opis (JSON-LD `JobPosting` + tekst stranice).
- `wage <role>` — plata za poziciju (EUR): median, min, max, mean, 95% CI i veličina uzorka — podaci koje sajt javno objavljuje.

```bash
agent-reach helloworld search python --limit 5
agent-reach helloworld latest --limit 5
agent-reach helloworld wage "senior backend developer"
agent-reach helloworld read https://www.helloworld.rs/posao/...
```

Napomena: plate na sajt su u EUR; `wage` vraća statistiku jedne pozicije — slug se šalje kao na sajtu (`senior-backend-developer`).

### startutfunds — finansiranje startapa u Srbiji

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

### nekretnine — nekretnine u Srbiji (4zida.rs, CityExpert, nekretnine.rs)

Praćenje cena i oglasa za nekretnine, plus primitiv za upozorenja („javi mi se kada se pojavi X"): agent pokreće `watch` periodično (npr. preko svog cron-a) i dobija samo nove oglase.

- `search <query> [limit]` — pretraga oglasa preko Exa-a, ograničena na `4zida.rs`, `cityexpert.rs` i `nekretnine.rs`.
- `latest [limit]` — najnoviji oglasi (4zida sitemap najnovijih oglasa, newest first; ~650 zapisa).
- `read <url>` — pun oglas: cena (JSON-LD `Offer`), kvadratura, sobe, lokacija i opis. Za `nekretnine.rs` stranice idu preko Jina Reader-a (sajt je iza DataDome-a).
- `watch [limit] [query]` — alert primitiv: vraća samo oglase koje prethodni `watch` nije video. Prvi pokretaj postavlja osnovu i vraća trenutne najnovije oglase; viđeni URL-ovi se čuvaju u `~/.agent-reach/state.json` (`watch.nekretnine`). `query` filtrira po podnizu URL-a (npr. grad ili `izdavanje`).

```bash
agent-reach nekretnine search "troiposoban stan Vračar" --limit 5
agent-reach nekretnine latest --limit 10
agent-reach nekretnine watch --query izdavanje --limit 5
agent-reach nekretnine read https://www.4zida.rs/prodaja-stanova/...
agent-reach read https://cityexpert.rs/prodaja-nekretnina/beograd/...
```

Napomena: `latest` i `watch` pokrivaju 4zida (jedini od tri sajtova sa javnim feedom najnovijih oglasa); CityExpert i nekretnine.rs pokrivaju `search` i `read`. Prosečne cene kvadrata su na 4zida stranicama `/prosecna-cena-kvadrata-nekretnine/...` i čitaju se preko `read <url>`.

### struja — planirana isključenja struje (EPS Distribucija)

Planirana isključenja struje za danas i naredna tri dana, onako kako ih EPS Distribucija objavljuje za pet područja: Beograd, Novi Sad, Kragujevac, Niš i Kraljevo (sa pripadajućim ograncima, npr. Jagodina, Čačak, Zaječar). Tabele su na ćirilici; pretraga prihvata i latinicu i ćirilicu, sa kvačicama ili bez njih.

- `latest [limit] [region] [day]` — sva isključenja za područje i dan. `region`: `all` | `beograd` | `novi-sad` | `kragujevac` | `nis` | `kraljevo`; `day`: `0`–`3` (0 = danas) | `danas` | `sutra` | `prekosutra` | `all` | datum `YYYY-MM-DD`. Podrazumevano: sva područja, sva četiri dana.
- `search <query> [limit] [region] [day]` — isključenja za ulicu, naselje ili opštinu; sve reči upita moraju da se poklope („Nemanjina“, „Немањина“, „savski venac balkanska“).

Svaka stavka ima opštinu, ogranak, datum, vreme (`raw.start`/`raw.end`) i spisak ulica i brojeva.

```bash
agent-reach struja search "Nemanjina"
agent-reach struja search "Батајница" --day sutra
agent-reach struja latest --region "Novi Sad" --day danas
agent-reach struja latest --region kraljevo --day prekosutra
```

Napomena: pokriva samo planirana isključenja; kvarove i nestanke van plana EPS ne objavljuje u ovim tabelama.

### kurs — kursna lista NBS

Zvanični kurs dinara sa sajta Narodne banke Srbije, za danas ili bilo koji raniji dan. Vikendom i praznikom važi poslednja lista pre tog dana, a `raw.date` kaže koja; budući datumi vraćaju `BAD_INPUT`. Ako je sajt NBS nedostupan, isti podaci dolaze sa kurs.resenje.org.

- `rates [currency] [date] [kind]` — kursna lista. `currency`: sve (podrazumevano) ili oznake odvojene zarezima (`eur,usd,chf`); `date`: `YYYY-MM-DD`, `dd.mm.yyyy`, `danas` ili `juce`; `kind`: `srednji` (podrazumevano), `devize` (kupovni i prodajni) ili `efektiva` (gotovina).
- `convert <amount> <currency> [to] [date]` — preračunavanje po srednjem kursu; `to` je podrazumevano RSD. Prihvata i reči: `evra`, `dinara`, `dolara`, `franaka`.

```bash
agent-reach kurs rates --currency eur,usd,chf
agent-reach kurs rates --currency EUR --kind efektiva
agent-reach kurs rates --currency EUR --date 01.12.2026
agent-reach kurs convert 100 evra
agent-reach kurs convert 50000 dinara --to usd
```

Napomena: samo zvanični kurs NBS; kursevi banaka i menjačnica nisu uključeni.

### vreme — prognoza, kvalitet vazduha i upozorenja

Prognoza i kvalitet vazduha dolaze sa Open-Meteo-a (podaci modela, CC BY 4.0), a upozorenja RHMZ sa Meteoalarm-a. Mesto se zadaje latinicom, ćirilicom ili kao `lat,lon`; prvo se traži u Srbiji, pa u svetu.

- `forecast <place> [days]` — trenutno vreme i prognoza po danima (1–16, podrazumevano 3): opis, min/max temperatura, padavine i verovatnoća, vetar, izlazak i zalazak sunca.
- `air <place>` — trenutni evropski indeks kvaliteta vazduha (EAQI) sa ocenom (dobar … izuzetno loš), PM2.5, PM10, NO2, O3, SO2 i najveći EAQI u narednih 24 sata.
- `warnings [region] [level] [day]` — aktivna upozorenja RHMZ, podrazumevano žuta i viša. `region`: Banat, Bačka, Beograd, Istočna Srbija, Jugoistočna Srbija, Jugozapadna Srbija, Kosovo i Metohija, Pomoravlje, Srem, Šumadija, Zapadna Srbija; `level`: 1–4 ili `zuto`, `narandzasto`, `crveno`; `day`: `danas`, `sutra`, `prekosutra` ili `YYYY-MM-DD`. Kad upozorenja nema, vraća `NOT_FOUND`.

```bash
agent-reach vreme forecast Kragujevac --days 3
agent-reach vreme forecast "Златибор" --days 1
agent-reach vreme air Beograd
agent-reach vreme warnings
agent-reach vreme warnings --region Banat --day sutra
```

Napomena: besplatni Open-Meteo API je samo za nekomercijalnu upotrebu (do 10.000 poziva dnevno). Prognoza i vazduh su podaci modela, a ne merenja stanica RHMZ i SEPA.

### opendata — Portal otvorenih podataka (data.gov.rs)

Skupovi podataka državnih organa, gradova i opština preko javnog uData API-ja, bez ključa. Portal indeksira ćirilični tekst, pa Agent Reach latinični upit traži i ćirilicom (`budžet` → `буџет`) i spaja rezultate.

- `search <query> [limit]` — skupovi podataka: naslov, organizacija, formati (CSV, XLSX, JSON…), datum izmene i kratak opis; `raw.title_latin` daje naslov latinicom.
- `read <url>` — ceo opis skupa, pa svaki resurs sa linkom za preuzimanje, formatom i veličinom. Radi i `agent-reach read <link sa data.gov.rs>`.

```bash
agent-reach opendata search "budžet" --limit 5
agent-reach opendata search "kvalitet vazduha"
agent-reach opendata read https://data.gov.rs/sr/datasets/kvalitet-vazdukha/
```

Napomena: upit bez dijakritika (`budzet`) nalazi malo, jer se ne može pouzdano prevesti u ćirilicu; pišite `budžet` ili `буџет`. Same fajlove kanal ne otvara.

### kupujemprodajem — oglasnik (eksperimentalno)

Najveći srpski oglasnik (KP). Podaci se čitaju iz sajtovog SSR JSON-a (`__NEXT_DATA__`).

- `search <query> [limit]` — oglasi: naslov, cena, lokacija, kratak opis.
- `read <url>` — pun oglas: cena, lokacija, opis, specifikacije (kod automobila: godište, kubikaža, km, gorivo).

```bash
agent-reach kupujemprodajem search "skuter" --limit 5
agent-reach kupujemprodajem read https://www.kupujemprodajem.com/oglas/...
```

Ograničenja: robots.txt sajta ograničava AI crawlere — ovo je lična upotreba niskog intenziteta (namerna odluka autora forka, decembar 2026); sajt koristi Cloudflare, pa kanal može da prestane da radi.

### polovniautomobili — polovni automobili (eksperimentalno)

Polovni automobili iz Srbije (polovniautomobili.com). Stranice se čitaju preko Jina Reader-a jer sajt koristi Cloudflare.

- `search <query> [limit]` — oglasi: naslov, cena, lokacija, kratak opis.
- `read <url>` — pun oglas: cena, marka i model, godište, kubikaža, km, gorivo, menjač, tip prodavca (privatno lice / diler), opis i oprema.

```bash
agent-reach polovniautomobili search "golf 7" --limit 5
agent-reach polovniautomobili read https://www.polovniautomobili.com/...
```

## tiktokcharts — TikTok trending pesme (eksperimentalno)

TikTok ne objavljuje javnu listu pesama, pa se trend lista čita sa sajta Tokchart. Stranice idu preko Jina Reader-a jer sajt blokira obične HTTP klijente; besplatna lista pokriva top 10 pesama sveta i osvežava se dnevno.

- `top [limit]` — trenutno najpopularnije pesme na TikToku: mesto, naziv i izvođač, žanr i pomeraj u odnosu na juče.

```bash
agent-reach tiktokcharts top
agent-reach tiktokcharts top --limit 3
```

## Dodatni kanali (svetski)

Iste komande kao u upstream projektu; koriste se kada agentu ne treba srpski sadržaj.

| Kanal | Nivo | Šta radi | Šta treba |
|---|---|---|---|
| github | podrazumevano | pretraga repozitorijuma i koda, README, issue/PR sa komentarima | ništa; `code` traži prijavu (gh ili token) |
| youtube | podrazumevano | metapodaci, pretraga, titlovi, govor u tekst | `transcribe` traži Groq ili OpenAI ključ |
| web | podrazumevano | web pretraga (Exa) i čitanje stranica (Jina Reader, rezerva Exa) | ništa |
| hackernews | podrazumevano | pretraga priča i komentara (Show HN, Ask HN), naslovna strana, priča sa stablom komentara (Algolia API) | ništa |
| infoq | podrazumevano | najnoviji članci InfoQ-a sa filterom teme (RSS feed) i čitanje jednog članka | ništa |
| packagehealth | podrazumevano | poznate ranjivosti paketa ili jedne verzije, sa verzijama koje ih ispravljaju (OSV.dev; PyPI, npm, Go, crates.io, Maven…) | ništa |
| reddit | opciono | pretraga postova, čitanje teksta/komentara, subreddit | prijava |
| linkedin | opciono | pretraga poslova, detalji oglasa | javni oglasi bez prijave; pretraga traži prijavu |
| twitter | eksperimentalno | pretraga tvitova, profili, tvitovi korisnika, niti | prijava |
| facebook | eksperimentalno | pretraga, profili stranica | prijava |
| instagram | eksperimentalno | pretraga korisnika, profili, objave korisnika | prijava |

```bash
agent-reach hackernews search "postgres backup" --type ask --text
agent-reach hackernews top --limit 5 --text
agent-reach infoq latest --topic Java --limit 5 --text
agent-reach infoq read https://www.infoq.com/news/2026/12/groundcover-investigations/ --text
agent-reach packagehealth vulns requests --version 2.19.0 --text
agent-reach packagehealth vulns lodash --ecosystem npm --version 4.17.20 --text
agent-reach github code "class AsyncClient" --repo encode/httpx --lang Python --text
```

Prazan rezultat za `packagehealth` znači da OSV ne zna ni za jedno upozorenje (ili da je naziv paketa pogrešan), a ne da je paket sigurno bezbedan.
