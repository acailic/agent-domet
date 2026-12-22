# AIvidi — istorija izdanja

[Arhiva originalnog projekta Agent Reach do 1.6.2](docs/changelog-agent-reach.md)

## [2.0.0] - 2026-12-22

Prvo izdanje [AIvidi](https://acailic.github.io/aividi/) za srpske izvore.

- 15 podrazumevanih srpskih kanala pokriva vesti, proveru činjenica, poslove, plate, finansiranje startapa, nekretnine, struju, kurs NBS, vreme, praznike, sport i otvorene podatke.
- Dnevni pregled i praćenje novih rezultata dopunjuju JSON izlaz. Opcija `--text` daje čitljiv ispis u terminalu.
- Paket se zove `aividi`. Nove instalacije koriste `~/.aividi/`. Postojeća podešavanja u `~/.agent-reach/` ostaju dostupna ako novi direktorijum ne postoji.
- Jezik birate preko `AIVIDI_LANG=sr` ili `AIVIDI_LANG=en`. I dalje rade `AGENT_REACH_LANG`, komanda `agent-reach` i stari naziv kanala `startutfunds` za `startupfunds`.
- `aividi update` prati izdanja repozitorijuma `acailic/aividi`. Pri prelasku sa originalnog projekta proverite [uputstvo za nadogradnju](https://github.com/acailic/aividi/blob/main/docs/install.md). Kanali za kineske platforme više nisu uključeni.
- Iz originalnog projekta preuzete su provere GitHub putanja i dozvola za privatne datoteke.
