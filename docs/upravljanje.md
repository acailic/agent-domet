# AIvidi za korisnike

## Instalacija i jezik

Pratite [brzi početak](../README.md#brzi-početak). Ista poruka pokriva i instalaciju i nadogradnju. Agent sve radi sam; tokom procesa može da vas pita:

- **Dozvola za izvršavanje komandi** — ako agent kaže da ne može da pokreće komande, uključite to u njegovim podešavanjima.
- **uv** — mali alat za instalaciju CLI programa, bez administratorske lozinke. Ako ga nemate, agent ga prvo instalira i javi vam.
- **Dodatni kanali** — posle instalacije agent prikazuje kratku potvrdu: koliko je podrazumevanih kanala instalirano, nekoliko primera šta da ga pitate i kako da proverite status. Šta još može da se doda i punu tabelu mogućnosti dobijate kad zatražite.

Zahtevi: Python 3.10 ili noviji; macOS, Linux ili Windows.

Izveštaj posle instalacije i uputstvo koje vaš agent dobija (skill) postoje na srpskom i engleskom. Podrazumevano prate jezik sistema: srpski za srpske sisteme, engleski za sve ostale. Jezik možete da odredite i promenljivom okruženja `AIVIDI_LANG=sr` ili `AIVIDI_LANG=en`. Skill je datoteka koju upisuju `aividi setup`, `update` i `skill link`, pa jezik izmenjen kasnije važi od sledećeg pokretanja neke od tih komandi.

> ⚠️ Paket `agent-reach` na PyPI-ju nije ovaj projekat. Instalirajte isključivo preko `install.md` sa GitHub-a.

Komanda `agent-reach` i promenljiva `AGENT_REACH_LANG` ostaju podržane. `AIVIDI_LANG` ima prednost. Kanal `startupfunds` prihvata i stari naziv `startutfunds`.

Nove instalacije koriste `~/.aividi/`. Ako postoji samo `~/.agent-reach/`, AIvidi nastavlja da koristi taj direktorijum za podešavanja, prijave i alate. Ako postoje oba, koristi `~/.aividi/`.

Posle prelaska sa 1.6.x, `uv tool list` može da prikazuje oba paketa. Ako uklonite stari paket preko uv, možete da izgubite obe komande. U tom slučaju ponovite [prvi korak nadogradnje](install.md#update) da ih vratite.

## Upravljanje

| Komanda | Šta radi |
|---|---|
| `aividi doctor --text` | status svih kanala i verzije alata (bez mreže) |
| `aividi check --text` | uživo testira kanale; `--search` testira samo pretragu |
| `aividi add <kanal>` | uključuje kanal i instalira njegove zavisnosti |
| `aividi remove <kanal>` | isključuje kanal i briše alate i prijave koje koristi samo on |
| `aividi login <kanal>` | otvara prozor za prijavu, koju obavljate sami |
| `aividi logout <kanal>` | briše sačuvanu prijavu za taj kanal |
| `aividi configure groq-key` | unos Groq ključa (za transkripciju) |
| `aividi update` | nadograđuje program, alate kanala i skill |
| `aividi uninstall --dry-run` | prikazuje šta bi bilo obrisano, pre brisanja |

Agentu možete reći i običnim jezikom: „dodaj reddit", „pogledaj status AIvidi", „obriši prijavu za linkedin", „nadogradi AIvidi" — agent će to prevesti u odgovarajuću komandu.

## Brisanje

Pokrenite `aividi uninstall --dry-run` da pregledate listu. Ako želite da uklonite navedene podatke, pokrenite `aividi uninstall`. Za uklanjanje samog programa instaliranog preko uv koristite `uv tool uninstall aividi`.
