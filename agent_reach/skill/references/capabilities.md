# Obim mogućnosti

Čitaj ovo kad korisnik pita „šta može da se dobije“ ili „da li je rezultat kompletan“, ili kad treba proceniti potpunost rezultata. Tabela su objavljene mogućnosti, a ne garancija da je svaki put, nalog i sadržaj pročitan.

## Tri nivoa

- **Javna putanja koju agent može da proba**: agentov sopstveni alat za web, nativni alat ili javni interfejs možda već pokriva zadatak; ne traži instalaciju pregledača ni prijavu. Odgovori prema dokazu koji je stvarno dobijen.
- **Šta Reach dodaje**: akcije koje tekuće izdanje objavljuje, vidi `aividi channels`. Kad je potrebno podešavanje, prvo se koristi sesija sačuvana u namenskom pregledaču; korisnik se sam prijavljuje tek kad izabrani put stvarno traži prijavu.
- **Provereno na ovom računaru**: samo akcije koje su nedavno uspele na lokalnoj probi; instalacija, sačuvana sesija i dostupnost mreže nisu isto što i uspeh akcije.

## Kanali u ovom izdanju

| Kanal | Javna putanja koju agent može da proba | Šta Reach dodaje i gde je granica |
|---|---|---|
| news | RSS feedovi i stranice članaka su javni | `latest`/`search`/`read`; `search` je preko Exa-a ograničen na navedene domene, pa nije pretraga svih srpskih medija |
| factcheck | RSS feedovi Raskrikavanja i Istinomera su javni | `latest`/`search`/`read`; članci sa `istinomer.rs` idu preko web rute |
| infostud | Stranice oglasa su javan HTML | `search`/`read`: naslov, firma, lokacija, plata u RSD, rok; `search` prvo daje oglase sa upitom u naslovu (`raw.match.title`), jer sajt traži po celom tekstu i ređa po datumu |
| startit | Stranice oglasa su javan HTML | `latest`/`search`/`read`; remote oglasi su retki, bez njih `NOT_FOUND` |
| poslodavac | Stranice kompanija na HelloWorld.rs su javan HTML, a Joberty ima javni JSON API | `reviews` (utisci zaposlenih i iskustva sa intervjua, sa oba sajta ili `--source`), `search` kompanija, `read` stranice kompanije; ocena je skala samog sajta, a Joberty bez prijave daje samo dva najnovija utiska svake vrste |
| joberty | Javni JSON API na `backend.joberty.com` | `search`/`latest`/`read`, sa filterima lokacije, oblasti, senioriteta i starosti oglasa |
| helloworld | Stranice oglasa i plata su javne | `search`/`latest`/`read`/`wage`; `wage` daje statistiku jedne pozicije u EUR |
| startupfunds | Stranice programa Fonda za inovacionu delatnost su javne | `programs`/`search`/`read`; privatni VC fondovi nemaju javnu bazu |
| nekretnine | Sitemap najnovijih oglasa na 4zidi je javan | `search`/`latest`/`read`/`watch`; `latest` i `watch` pokrivaju samo 4zida |
| struja | EPS Distribucija objavljuje planirana isključenja kao javne HTML tabele | `latest`/`search` po području, danu i ulici (latinica ili ćirilica); samo planirana isključenja, danas do +3 dana, pet područja; bez kvarova |
| kurs | Kursna lista NBS je javna, sa CSV preuzimanjem za svaki dan | `rates`/`convert` za bilo koji dan do danas (vikendom važi poslednja lista); samo zvanični kurs NBS, bez kurseva banaka i menjačnica |
| vreme | Open-Meteo i Meteoalarm su javni JSON bez ključeva | `forecast`/`air` za bilo koje mesto (latinica, ćirilica ili `lat,lon`), `warnings` za jedanaest regiona RHMZ; prognoza i vazduh su podaci modela, ne merenja stanica; Open-Meteo je besplatan samo za nekomercijalnu upotrebu |
| praznici | Računa se bez mreže, po Zakonu o državnim i drugim praznicima i pravilnicima o školskom kalendaru | `list`/`next`/`day`/`bridges`/`school`: neradni dani (i prenos sa nedelje), spajanje vikenda, raspusti za Srbiju i Vojvodinu, pravoslavni praznici; raspusti samo za 2026/2027, islamski i jevrejski praznici za 2026–2027 |
| sport | Besplatni javni ključ TheSportsDB-a, 30 zahteva u minutu | `team` (poslednji rezultat i sledeća utakmica: zvezda, partizan, srbija ili bilo koji klub, fudbal i košarka) i `table` (Superliga, Evroliga); bez rezultata uživo i bez tenisa |
| opendata | uData API portala data.gov.rs je javni JSON bez ključa | `search` (latinični upit ide i ćirilicom) i `read` (opis skupa i linkovi resursa: CSV, XLSX, JSON); same fajlove ne otvara |
| kupujemprodajem | Stranice pretrage sadrže javan SSR JSON | `search`/`read`; eksperimentalno: Cloudflare i robots.txt koji ograničava AI crawlere |
| polovniautomobili | Stranice oglasa su javne | `search`/`read`; eksperimentalno: stranice idu preko Jina Reader-a zbog Cloudflare-a |
| cene | Katalog Kliklaka je javan; Gigatron i Tehnomanija zabranjuju pretragu sajta (robots.txt) i koriste Cloudflare, pa njihove cene dolaze iz indeksa Exa pretrage | `search`: cene iz Kliklaka, Gigatrona, Tehnomanije i KupujemProdajem, najjeftinije prvo, EUR preračunat po kursu NBS; eksperimentalno, samo poređenje, nikad kupovina; eponuda nije pokrivena |
| tiktokcharts | Besplatna svetska top 10 lista na Tokchartu je javna | `top`: samo pesme, svetski top 10, dnevno |
| github | Javni repozitorijumi, README, issue-i i PR-ovi | pretraga repozitorijuma, čitanje repozitorijuma, issue-a i PR-ova sa vraćenim komentarima; privatna prava se procenjuju posebno; `code` traži tekst u fajlovima, traži prijavu (gh ili token) i dozvoljava 10 zahteva u minuti |
| youtube | Pretraga, naslov, opis; nativni alat možda može da dobije deo komentara i tekst titlova | `search`/`read`/`subtitle`/`transcribe`; nema jedinstvene akcije `comments`; lista numera nije tekst titlova, a bez titlova transkripcija zavisi od odgovarajućeg alata |
| web | Agent ima sopstvenu pretragu i čitanje | Reach `search`/`read` je anonimna rezerva; izvodi, ljuske stranica i stranice za verifikaciju nisu ceo tekst |
| hackernews | Algolia HN Search API je javni JSON bez ključa | `search` (priče, komentari, Show HN, Ask HN; po relevantnosti ili datumu), `top` (naslovna strana), `read` (priča sa stablom komentara, do 200 komentara) |
| infoq | RSS feed InfoQ-a je javan | `latest` sa opcionalnim `--topic` (slobodne oznake, traži se deo reči) i `read` za jedan članak; nema pretrage, feed ima oko 15 stavki |
| packagehealth | OSV.dev API je javni JSON bez ključa | `vulns` (upozorenja za paket ili verziju, sa verzijama koje ih ispravljaju; PyPI, npm, Go, crates.io, Maven…), `read` (jedno upozorenje); prazan rezultat nije dokaz da je paket bezbedan |
| reddit | Pretraga, tekst objave, deo komentara; neki javni JSON sadrži ID-jeve roditelja | pretraga/čitanje/subreddit u pregledaču; prijava zavisi od izabranog puta; ne garantuje kompletno stablo komentara ni sve odgovore; nema komentarisanja |
| linkedin | Pretraga javnih oglasa, čitanje javnog opisa posla | `jobs`/`read` prvo probaju javni web; uz `opencli` se ide direktno na sajt; nema garancije da je svaki oglas čitljiv |
| twitter | Javni pojedinačni postovi na koje pretraga naiđe; deo zvaničnih javnih umetaka daje ceo tekst | `search`/`profile`/`tweets`/`thread`; čitljiv pojedinačni post ne znači da je niz odgovora čitljiv; ne garantuje kompletno stablo komentara |
| facebook | Deo indeksa ili HTML izvodi; izvod može biti odsečen | `search`/`profile`; nema jedinstvene akcije za detalje ni komentare; izvod iz pretrage nije ceo tekst |
| instagram | Deo indeksa i površni podaci profila; HTML ljuska aplikacije nije objava | `search` traži korisnike, `profile` čita profil, `posts` daje opise objava zadatog korisnika; nema jedinstvene akcije za komentare; ne tvrdi da razume slike ni video |

Kad je prijava omogućena, kaži „ove akcije u pregledaču se mogu isprobati“, a ne „posle prijave rade svi komentari“. Ako korisnik preskoči prijavu, isporuči javni dokaz koji već postoji.
