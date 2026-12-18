# Održavanje

Čitaj ovo kad ažuriranje ne uspe, kad se pregledač ne pokreće, kad kanal prijavi grešku ili kad korisnik želi da ukloni program.

- Ažuriranje: `agent-reach update` nadograđuje Agent Reach, alate dodatih kanala i skill; `agent-reach update --check` samo proverava da li postoji nova verzija. Pokreće se tek kad korisnik pristane.
- Status: `agent-reach doctor --text` čita lokalno stanje, bez mreže; `agent-reach check <kanal> --text` jednom testira uživo (`--search` testira samo pretragu i poslove). Uspešna instalacija nije isto što i prošla proba.
- Pregledač: `agent-reach browser status` prikazuje stanje, `browser setup` priprema jezgro i ekstenziju, `browser stop` zatvara; posle neuspelog preuzimanja CloakBrowser-a, kad se mreža popravi, `browser setup --retry-cloak`.
- Razlikuj gde je došlo do greške: preuzimanje zavisnosti, veza sa pregledačem, prijava, učitavanje stranice i ograničenje broja zahteva su odvojeni; mrežni istek vremena nije istekla prijava.
- Greška u uzvodnom alatu: zapiši grešku i verziju, pa pokreni `agent-reach update` jednom, kad korisnik pristane; ne menja se instalaciona datoteka uzvodnog alata i ne ponavlja se u petlji.
- `PLATFORM_BLOCKED`, `RATE_LIMITED`, `NEED_LOGIN` i `BUSY` zaustavljaju ovaj pokušaj; nastavi se tek kad korisnik to reši, bez ponovnog otvaranja prozora.
- Ključevi i proxy: `agent-reach configure groq-key | openai-key | proxy | github-token`; vrednosti unosi sam korisnik.
- Sukob portova (`Port <n> belongs to an unmanaged browser`): drugi program zauzima port namenskog pregledača (podrazumevano 9222). Ne zatvaraj taj korisnikov program; kad korisnik pristane, `agent-reach configure browser-port <slobodan port>`.
- Uklanjanje: prvo prikaži korisniku obim sa `agent-reach uninstall --dry-run`, pa tek posle potvrde pokreni `agent-reach uninstall`. Briše se samo ono što je Reach sam instalirao; ostali korisnikovi fajlovi i pregledači ostaju.
