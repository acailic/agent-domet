# Obim mogućnosti

Čitaj ovo kad korisnik pita „šta može da se dobije“ ili „da li je rezultat kompletan“, ili kad treba proceniti potpunost rezultata. Tabela su objavljene mogućnosti, a ne garancija da je svaki put, nalog i sadržaj pročitan.

## Tri nivoa

- **Javna putanja koju agent može da proba**: agentov sopstveni alat za web, nativni alat ili javni interfejs možda već pokriva zadatak; ne traži instalaciju pregledača ni prijavu. Odgovori prema dokazu koji je stvarno dobijen.
- **Šta Reach dodaje**: akcije koje tekuće izdanje objavljuje, vidite `agent-reach channels`. Kad je potrebno podešavanje, prvo se koristi sesija sačuvana u namenskom pregledaču; korisnik se sam prijavljuje tek kad izabrani put stvarno traži prijavu.
- **Provereno na ovom računaru**: samo akcije koje su nedavno uspele na lokalnoj probi; instalacija, sačuvana sesija i dostupnost mreže nisu isto što i uspeh akcije.

## Kanali u ovom izdanju

| Kanal | Javna putanja koju agent može da proba | Šta Reach dodaje i gde je granica |
|---|---|---|
| news | RSS feedovi i stranice članaka su javni | `latest`/`search`/`read`; `search` je preko Exa-a ograničen na navedene domene, pa nije pretraga svih srpskih medija |
| factcheck | RSS feedovi Raskrikavanja i Istinomera su javni | `latest`/`search`/`read`; članci sa `istinomer.rs` idu preko web rute |
| infostud | Stranice oglasa su javan HTML | `search`/`read`: naslov, firma, lokacija, plata u RSD, rok |
| startit | Stranice oglasa su javan HTML | `latest`/`search`/`read`; remote oglasi su retki, bez njih `NOT_FOUND` |
| joberty | Javni JSON API na `backend.joberty.com` | `search`/`latest`/`read`, sa filterima lokacije, oblasti, senioriteta i starosti oglasa |
| helloworld | Stranice oglasa i plata su javne | `search`/`latest`/`read`/`wage`; `wage` daje statistiku jedne pozicije u EUR |
| startutfunds | Stranice programa Fonda za inovacionu delatnost su javne | `programs`/`search`/`read`; privatni VC fondovi nemaju javnu bazu |
| nekretnine | Sitemap najnovijih oglasa na 4zidi je javan | `search`/`latest`/`read`/`watch`; `latest` i `watch` pokrivaju samo 4zida |
| kupujemprodajem | Stranice pretrage sadrže javan SSR JSON | `search`/`read`; eksperimentalno: Cloudflare i robots.txt koji ograničava AI crawlere |
| polovniautomobili | Stranice oglasa su javne | `search`/`read`; eksperimentalno: stranice idu preko Jina Reader-a zbog Cloudflare-a |
| tiktokcharts | Besplatna svetska top 10 lista na Tokchartu je javna | `top`: samo pesme, svetski top 10, dnevno |
| github | Javni repozitorijumi, README, issue-i i PR-ovi | pretraga repozitorijuma, čitanje repozitorijuma, issue-a i PR-ova sa vraćenim komentarima; privatna prava se procenjuju posebno |
| youtube | Pretraga, naslov, opis; nativni alat možda može da dobije deo komentara i tekst titlova | `search`/`read`/`subtitle`/`transcribe`; nema jedinstvene akcije `comments`; lista numera nije tekst titlova, a bez titlova transkripcija zavisi od odgovarajućeg alata |
| web | Agent ima sopstvenu pretragu i čitanje | Reach `search`/`read` je anonimna rezerva; izvodi, ljuske stranica i stranice za verifikaciju nisu ceo tekst |
| reddit | Pretraga, tekst objave, deo komentara; neki javni JSON sadrži ID-jeve roditelja | pretraga/čitanje/subreddit u pregledaču; prijava zavisi od izabranog puta; ne garantuje kompletno stablo komentara ni sve odgovore; nema komentarisanja |
| linkedin | Pretraga javnih oglasa, čitanje javnog opisa posla | `jobs`/`read` prvo probaju javni web; uz `opencli` se ide direktno na sajt; nema garancije da je svaki oglas čitljiv |
| twitter | Javni pojedinačni postovi na koje pretraga naiđe; deo zvaničnih javnih umetaka daje ceo tekst | `search`/`profile`/`tweets`/`thread`; čitljiv pojedinačni post ne znači da je niz odgovora čitljiv; ne garantuje kompletno stablo komentara |
| facebook | Deo indeksa ili HTML izvodi; izvod može biti odsečen | `search`/`profile`; nema jedinstvene akcije za detalje ni komentare; izvod iz pretrage nije ceo tekst |
| instagram | Deo indeksa i površni podaci profila; HTML ljuska aplikacije nije objava | `search` traži korisnike, `profile` čita profil, `posts` daje opise objava zadatog korisnika; nema jedinstvene akcije za komentare; ne tvrdi da razume slike ni video |
| bilibili | Pretraga, opis; deo javnih interfejsa vraća komentare i ID-jeve roditelja | `search`/`read`/`hot`/`subtitle`; nema jedinstvene akcije `comments`; titlovi zavise od videa i puta pristupa |
| xiaohongshu | Javne liste ili indeksi možda imaju ID beleške, autora i naslov; prazna polja se ne pogađaju | `search`/`read`/`comments`: tekstualni opis, komentari najvišeg nivoa i učitani odgovori; ne garantuje sve komentare, ne tvrdi da razume slike ni video |
| boss | U indeksu pretrage možda ima sažetaka oglasa | `search`/`read` za listu oglasa i opis posla; cifre se ne pogađaju iz kodirane plate; rezervna mogućnost detalja zavisi od kanala |
| v2ex | Tema, tekst i javni odgovori | `hot`/`node`/`read`/`user`; vraćeno je ono što je u ovom odgovoru; skriveni ili izostavljeni odgovori nisu garantovani |
| xueqiu | Deo javnih kotacija i indeksa | `quote`/`search`/`hot_posts`/`hot_stocks`; kotacije i sadržaj zajednice posebno se proveravaju |
| xiaoyuzhou | Naslov i opis epizode | `transcribe` pretvara celu epizodu u tekst; korisnik obezbeđuje Groq ključ (`agent-reach configure groq-key`) |

Kad je prijava omogućena, kaži „ove akcije u pregledaču se mogu isprobati“, a ne „posle prijave rade svi komentari“. Ako korisnik preskoči prijavu, isporuči javni dokaz koji već postoji.
