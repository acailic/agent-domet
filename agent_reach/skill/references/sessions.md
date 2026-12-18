# Sesije i namenski pregledač

Čitaj ovo kad korisnik želi da se prijavi, odjavi ili promeni nalog, ili kad rezultat vrati `NEED_LOGIN`.

## Namenski pregledač

- Svi kanali koji koriste pregledač dele jedan namenski profil, odvojen od korisnikovog svakodnevnog Chrome-a; program ne zatvara ni ne menja korisnikov svakodnevni pregledač.
- Jezgro je po mogućnosti CloakBrowser; kad preuzimanje ili instalacija ne uspe, koristi se već instalirani Chrome i taj rezervni put se pamti, da se ne preuzima svaki put. Kad se mreža popravi, `agent-reach browser setup --retry-cloak` pokušava ponovo.
- `agent-reach add <kanal>` sam priprema Node, OpenCLI, jezgro i ekstenziju. Alati se instaliraju u verzijama testiranim za ovo izdanje. Na Windowsu, kod rezervnog puta preko Chrome-a, korisnik možda jednom mora da klikne „Add to Chrome“.
- Podrazumevano radi bez prozora. Samo `agent-reach login <kanal>` prikazuje prozor; dok je prozor otvoren, upiti koriste taj prozor i ne zatvaraju ga, a za vreme prijave sačekaj da korisnik kaže da je gotovo. Kad se prozor zatvori, sledeći upiti se vraćaju na rad bez prozora.
- Posle 10 minuta neaktivnosti sam se zatvara, a pri sledećem pozivu ponovo se otvara; stvarni rad na stranicama i Reach pozivi resetuju tajmer. Za vreme prijave stanje se povremeno čuva, pa korisnik ne mora da zatvara prozor.
- Paralelno je dozvoljeno: najviše 2 poziva po platformi i 4 ukupno, višak čeka u redu najviše 2 minuta, pa tek onda dobija `BUSY`. Dve pretrage na istoj platformi počinju najmanje 10 sekundi jedna posle druge. Otvaranje prozora za prijavu, odjava i reinstalacija pregledača čekaju da tekući upiti završe.
- `agent-reach browser status` prikazuje stanje, `browser setup` priprema jezgro i ekstenziju, `browser stop` zatvara pregledač koji program vodi.

## Automatsko korišćenje postojeće prijave

1. Kad se neki sajt prvi put koristi, ako je korisnikov Chrome povezan sa OpenCLI ekstenzijom, program jednom kopira prijavu za taj sajt (samo kolačići tog sajta) u namenski pregledač. Ne kopira ceo profil pregledača, druge sajtove ni skladište lozinki, i ne dira izvorni pregledač.
2. Posle uspešnog kopiranja uvek se koristi sačuvana sesija; kopiranje se ne ponavlja posle nekog vremena. Postojanje kolačića ne znači da je prijava važeća; to meri stvarni rezultat akcije.
3. Kad korisnikov Chrome nije povezan sa ekstenzijom, automatsko korišćenje se ne može obećati, niti to znači da korisnik nije prijavljen; tada se koristi sesija koju je Reach sačuvao.
4. Kad je na računaru više pregledača prijavljeno na taj sajt: `agent-reach browser profiles` izlistava izvore, `agent-reach browser use <ID>` bira jedan; ne prebacuje se nasumično.
5. `agent-reach login <kanal> --import-existing` namerno kopira prijavu za taj sajt još jednom, bez otvaranja prozora. Kad nema prijave za korišćenje ili OpenCLI Bridge ne radi, vraća `NEED_SETUP`, a sačuvana sesija ostaje nepromenjena.
6. Kad je korisnik sam prijavljen u namenskom prozoru, ili je pokrenuo `logout` / `remove`, automatsko kopiranje se više ne radi, da se odjavljena prijava ne bi vratila.

## Kad je potrebna prijava samog korisnika

- Traži prijavu samo kad je stvarno vraćen `NEED_LOGIN` i kad preostali zadatak zaista zahteva taj put. Dugme za prijavu pored teksta nije zahtev za prijavu.
- `agent-reach login <kanal>` otvara namenski pregledač na stranici za prijavu tog sajta, a korisnik se sam prijavljuje. Ti se ne prijavljuješ umesto korisnika, ne tražiš lozinku i ne ispisuješ kolačiće.
- Ako `next` u rezultatu navodi dalje korake, uradi ih; neki kanali sa nativnim alatima (npr. Xueqiu) posle prijave traže još `agent-reach login <kanal> --sync`.
- Kad korisnik završi, ponovo pokreni prvobitnu akciju da proveriš.

## Razlike između platformi

- Pretraga unutar Boss Zhipina ide preko OpenCLI-ja, u deljenom namenskom pregledaču. Ako detalj oglasa pogrešno traži prijavu zbog uzvodnog alata, ne traži od korisnika da se prijavljuje više puta.
- Bilibili predaje postojeću prijavu zvaničnom alatu komandne linije Bilibilija samo pri čitanju titlova; obična pretraga ne priprema pregledač.
- Akcije zajednice na Xueqiu zahtevaju prijavu; sesija ističe posle nekoliko sati, pa se korak prijave ponavlja.

## Odjava i uklanjanje

- `agent-reach logout <kanal>`: briše prijavu za taj sajt iz namenskog pregledača i stanje samog kanala; ostali sajtovi ostaju.
- `agent-reach remove <kanal>`: uklanja kanal, a s njim i prijavu i skladište tog sajta; ostali sajtovi ostaju. Ako čišćenje ne uspe, zapis kanala ostaje i vraća se greška; korisnik može da pokuša ponovo.
- Posle oba se prijava za taj sajt više ne kopira automatski.
