"""The installation report and the setup capability summary. Never logs a user in.

The installation report is shown to the user directly, so each of its strings exists in
Serbian and English (`_pair` holds both editions). The rest of the setup JSON is English.
Which edition is rendered is decided in runtime/i18n.py.
"""
from datetime import datetime
from typing import Dict, List, Optional

from .i18n import ui_lang

Pair = Dict[str, str]


def _pair(en: str, sr: str) -> Pair:
    """Both editions of one string, keyed by language."""
    return {"en": en, "sr": sr}


_NONE = _pair("—", "—")
_EVERYTHING = _pair("✅ everything, no login", "✅ sve, bez prijave")
_EVERYTHING_EXPERIMENTAL = _pair("✅ everything, no login (experimental)",
                                 "✅ sve, bez prijave (eksperimentalno)")

# These describe public routes an agent can try, not authenticated Reach readiness.
# A successful sample depends on the tool, network exit, content and platform response.
_PUBLIC_ACCESS: Dict[str, Pair] = {
    'news': _pair(
        "RSS feeds and article pages are public; the agent's own fetch can read them.",
        "RSS feedovi i stranice članaka su javni; agent ih može da pročita sopstvenim alatima."),
    'factcheck': _pair(
        "Both RSS feeds are public; istinomer.rs sits behind Cloudflare.",
        "Oba RSS feeda su javna; istinomer.rs je iza Cloudflare-a."),
    'infostud': _pair(
        "Listing pages are public server-rendered HTML.",
        "Stranice oglasa su javan HTML renderovan na serveru."),
    'startit': _pair(
        "Listing pages are public server-rendered HTML.",
        "Stranice oglasa su javan HTML renderovan na serveru."),
    'joberty': _pair(
        "The public JSON API at backend.joberty.com answers without a login or keys.",
        "Javni JSON API na backend.joberty.com odgovara bez prijave i bez ključeva."),
    'helloworld': _pair(
        "Job and salary pages are public server-rendered HTML.",
        "Stranice oglasa i plata su javan HTML renderovan na serveru."),
    'startutfunds': _pair(
        "The Innovation Fund program pages are public.",
        "Stranice programa Fonda za inovacionu delatnost su javne."),
    'nekretnine': _pair(
        "The 4zida newest-listings sitemap is public; nekretnine.rs sits behind DataDome.",
        "Sitemap najnovijih oglasa na 4zidi je javan; nekretnine.rs su iza DataDome-a."),
    'struja': _pair(
        "EPS Distribucija publishes the planned outages as public HTML tables.",
        "EPS Distribucija objavljuje planirana isključenja kao javne HTML tabele."),
    'kurs': _pair(
        "The NBS exchange-rate list is public, with a CSV download for every day.",
        "Kursna lista NBS je javna, sa CSV preuzimanjem za svaki dan."),
    'vreme': _pair(
        "Open-Meteo (forecast, air quality) and Meteoalarm (RHMZ warnings) are public JSON "
        "without keys; Open-Meteo's free API is for non-commercial use.",
        "Open-Meteo (prognoza, kvalitet vazduha) i Meteoalarm (upozorenja RHMZ) su javni JSON "
        "bez ključeva; besplatni Open-Meteo API je samo za nekomercijalnu upotrebu."),
    'praznici': _pair(
        "Computed offline from the holiday law; school holidays come from the published "
        "school-calendar rulebooks.",
        "Računa se bez mreže, po Zakonu o državnim i drugim praznicima; školski raspusti su "
        "iz objavljenih pravilnika o školskom kalendaru."),
    'sport': _pair(
        "TheSportsDB's free API (documented free key, 30 requests a minute).",
        "Besplatni API TheSportsDB-a (javni besplatni ključ, 30 zahteva u minutu)."),
    'opendata': _pair(
        "The data.gov.rs uData API is public JSON without a key.",
        "uData API portala data.gov.rs je javni JSON bez ključa."),
    'kupujemprodajem': _pair(
        "Search pages carry public SSR JSON, but the site is behind Cloudflare and its "
        "robots.txt restricts AI crawlers.",
        "Stranice pretrage sadrže javan SSR JSON, ali je sajt iza Cloudflare-a, a robots.txt "
        "ograničava AI crawlere."),
    'polovniautomobili': _pair(
        "Listing pages are public, but the site uses Cloudflare.",
        "Stranice oglasa su javne, ali sajt koristi Cloudflare."),
    'cene': _pair(
        "Kliklak's catalog is public; Gigatron and Tehnomanija forbid site search, so their "
        "prices come from a web search index; eponuda blocks automation.",
        "Katalog Kliklaka je javan; Gigatron i Tehnomanija zabranjuju pretragu sajta, pa "
        "njihove cene dolaze iz indeksa web pretrage; eponuda blokira automatizaciju."),
    'tiktokcharts': _pair(
        "Tokchart's free worldwide top 10 is public.",
        "Besplatna svetska top 10 lista na Tokchartu je javna."),
    'github': _pair(
        "Public repositories, README files, issues, PRs and public comments can be read from "
        "the web or through public APIs first; code search needs a login (gh or a token).",
        "Javni repozitorijumi, README, issue-i, PR-ovi i javni komentari mogu prvo da se "
        "pročitaju sa weba ili preko javnih API-ja; pretraga koda traži prijavu (gh ili token)."),
    'youtube': _pair(
        "Public search and descriptions can be read first; native tools can sometimes fetch "
        "comments, subtitles and timestamps.",
        "Javna pretraga i opisi mogu prvo da se pročitaju; nativni alati ponekad mogu da dohvate "
        "komentare, titlove i vremenske oznake."),
    'reddit': _pair(
        "Public search, bodies and some comments can be read first; some public JSON includes "
        "comments and parent_id.",
        "Javna pretraga, tekst objava i deo komentara mogu prvo da se pročitaju; neki javni "
        "JSON sadrži komentare i parent_id."),
    'twitter': _pair(
        "Public search snippets and some single posts can be tried first; public embeds do not "
        "provide the reply stream.",
        "Izvodi iz javne pretrage i pojedinačni postovi mogu prvo da se probaju; javni "
        "embedovi ne daju niz odgovora."),
    'instagram': _pair(
        "Public search or profile info can be tried first; the HTML may be only an app shell, "
        "so captions and comments are not verified.",
        "Javna pretraga ili podaci profila mogu prvo da se probaju; HTML može biti samo ljuska "
        "aplikacije, pa opisi i komentari nisu provereni."),
    'facebook': _pair(
        "Public search snippets can be tried first; post bodies and comments depend on the "
        "page and the access path.",
        "Izvodi iz javne pretrage mogu prvo da se probaju; tekst objava i komentari zavise od "
        "stranice i puta pristupa."),
    'linkedin': _pair(
        "Public jobs can be searched and read first; a job sample was read without a login on "
        "2026-10-21, which does not guarantee every job is readable.",
        "Javni oglasi za posao mogu prvo da se pretraže i pročitaju; uzorak oglasa je pročitan "
        "bez prijave 2026-10-21, što ne garantuje da je svaki oglas čitljiv."),
    'web': _pair(
        "Use the agent's own web search and fetch first; call Reach only for what is left.",
        "Prvo koristite sopstvenu pretragu i čitanje agenta; Reach zovite samo za ostatak."),
    'hackernews': _pair(
        "The Algolia HN Search API is public JSON without a key.",
        "Algolia HN Search API je javni JSON bez ključa."),
    'packagehealth': _pair(
        "The OSV.dev API is public JSON without a key.",
        "OSV.dev API je javni JSON bez ključa."),
    'infoq': _pair(
        "The RSS feed and the article pages are public; robots.txt asks for a 3 second pause "
        "between requests.",
        "RSS feed i stranice članaka su javni; robots.txt traži pauzu od 3 sekunde između zahteva."),
    'poslodavac': _pair(
        "HelloWorld.rs company pages are public HTML; Joberty's public JSON API answers without a "
        "login or keys.",
        "Stranice kompanija na HelloWorld.rs su javan HTML; javni JSON API Joberty-ja odgovara bez "
        "prijave i bez ključeva."),
}

_CAPABILITY_LIMITS: Dict[str, List[Pair]] = {
    'news': [_pair("search is scoped to the listed domains, so it is not a search of all Serbian "
                   "media.",
                   "`search` je ograničen na navedene domene, pa nije pretraga svih srpskih medija.")],
    'factcheck': [_pair("Articles on istinomer.rs are read through the web route.",
                        "Članci sa `istinomer.rs` čitaju se preko web rute.")],
    'startit': [_pair("Remote listings are rare; with none, `latest --rad remote` returns NOT_FOUND.",
                      "Remote oglasi su retki; kad ih nema, `latest --rad remote` vraća NOT_FOUND.")],
    'helloworld': [_pair("`wage` returns one role's statistics in EUR, as the site publishes them.",
                         "`wage` vraća statistiku jedne pozicije u EUR, onako kako je sajt "
                         "objavljuje.")],
    'startutfunds': [_pair("Private VC funds have no public database; use `search` or `web search`.",
                           "Privatni VC fondovi nemaju javnu bazu; koristite `search` ili "
                           "`web search`.")],
    'nekretnine': [_pair("`latest` and `watch` cover 4zida only; CityExpert and nekretnine.rs are "
                         "`search` and `read` only.",
                         "`latest` i `watch` pokrivaju samo 4zida; CityExpert i nekretnine.rs "
                         "pokrivaju samo `search` i `read`.")],
    'struja': [_pair("Planned outages only, today to +3 days, for the five EPS areas (Belgrade, "
                     "Novi Sad, Kragujevac, Niš, Kraljevo); no unplanned faults.",
                     "Samo planirana isključenja, danas do +3 dana, za pet područja EPS-a "
                     "(Beograd, Novi Sad, Kragujevac, Niš, Kraljevo); bez kvarova.")],
    'kurs': [_pair("Official NBS rates only (middle, foreign-currency and cash); no commercial "
                   "bank or exchange-office rates; no future dates.",
                   "Samo zvanični kurs NBS (srednji, devizni i efektiva); bez kurseva banaka i "
                   "menjačnica; bez budućih datuma.")],
    'vreme': [_pair("Forecast and air quality are model data (Open-Meteo, CC BY 4.0), not RHMZ "
                    "station readings; warnings cover RHMZ's eleven regions, not single towns.",
                    "Prognoza i kvalitet vazduha su podaci modela (Open-Meteo, CC BY 4.0), a ne "
                    "merenja stanica RHMZ; upozorenja pokrivaju jedanaest regiona RHMZ, a ne "
                    "pojedinačna mesta.")],
    'praznici': [_pair("School holidays are known for the 2026/2027 school year and Islamic "
                       "and Jewish holidays for 2026-2027; both need a yearly update.",
                       "Školski raspusti su poznati za školsku 2026/2027, a islamski i "
                       "jevrejski praznici za 2026-2027; oboje traži godišnje ažuriranje.")],
    'sport': [_pair("The free key gives only a team's latest result and next fixture, and "
                    "tables for the SuperLiga and EuroLeague; no live scores and no tennis.",
                    "Besplatni ključ daje samo poslednji rezultat i sledeću utakmicu tima i "
                    "tabele Superlige i Evrolige; bez rezultata uživo i bez tenisa.")],
    'opendata': [_pair("The portal indexes Cyrillic text: a query without diacritics (budzet) "
                       "finds little; `read` lists resource links, it does not open the files.",
                       "Portal indeksira ćirilični tekst: upit bez dijakritika (budzet) nalazi "
                       "malo; `read` daje linkove resursa, ne otvara same fajlove.")],
    'kupujemprodajem': [_pair("Experimental: the site uses Cloudflare and its robots.txt restricts "
                              "AI crawlers; personal low-rate use.",
                              "Eksperimentalno: sajt koristi Cloudflare, a robots.txt ograničava "
                              "AI crawlere; lična upotreba niskog intenziteta.")],
    'polovniautomobili': [_pair("Experimental: pages go through Jina Reader because the site uses "
                                "Cloudflare.",
                                "Eksperimentalno: stranice idu preko Jina Reader-a jer sajt "
                                "koristi Cloudflare.")],
    'cene': [_pair("Experimental and read-only: it compares prices and links to shops, it never "
                   "buys; Gigatron and Tehnomanija prices can be out of date.",
                   "Eksperimentalno i samo za čitanje: poredi cene i daje linkove, nikad ne "
                   "kupuje; cene Gigatrona i Tehnomanije mogu da kasne.")],
    'tiktokcharts': [_pair("Songs only: the free chart covers the worldwide top 10 and refreshes "
                           "daily.",
                           "Samo pesme: besplatna lista pokriva svetski top 10 i osvežava se "
                           "dnevno.")],
    'github': [_pair("Code search needs a login (gh or a token) and allows 10 requests per minute.",
                     "Pretraga koda traži prijavu (gh ili token) i dozvoljava 10 zahteva u minuti.")],
    'youtube': [_pair("read returns metadata and the description; there is no separate comments "
                      "action.",
                      "`read` vraća metapodatke i opis; nema posebne akcije `comments`."),
                _pair("Subtitles depend on the tracks available; transcription also needs a "
                      "configured service and quota, and a login does not guarantee subtitles.",
                      "Titlovi zavise od dostupnih numera; transkripcija traži i podešen servis "
                      "sa kvotom, a prijava ne garantuje titlove.")],
    'reddit': [_pair("read promises only the posts and comments it returns; no complete comment "
                     "tree, no commenting.",
                     "`read` obećava samo objave i komentare koje vraća; bez kompletnog stabla "
                     "komentara, bez komentarisanja.")],
    'twitter': [_pair("thread covers only the replies actually returned; no complete reply stream, "
                      "no posting.",
                      "`thread` pokriva samo odgovore koji su stvarno vraćeni; bez kompletnog niza "
                      "odgovora, bez objavljivanja.")],
    'instagram': [_pair("search finds users; there is no arbitrary post read or separate comments "
                        "action.",
                        "`search` traži korisnike; nema čitanje proizvoljne objave ni posebnu "
                        "akciju `comments`.")],
    'facebook': [_pair("Only search and profile are declared; no separate post read or comment "
                       "export promised.",
                       "Objavljuju se samo `search` i `profile`; ne obećava se posebno čitanje "
                       "objava ni izvoz komentara.")],
    'linkedin': [_pair("Only job search and job-description reads are declared; no contacts or "
                       "feed scraping.",
                       "Objavljuju se samo pretraga poslova i čitanje opisa posla; bez kontakata "
                       "ni čitanja feeda.")],
    'packagehealth': [_pair("An empty result means OSV knows no advisory, or the package name "
                            "or ecosystem is wrong; it is not proof that a package is safe.",
                            "Prazan rezultat znači da OSV ne zna ni za jedno upozorenje ili da je "
                          "naziv paketa ili ekosistem pogrešan; to nije dokaz da je paket "
                          "bezbedan.")],
    'infoq': [_pair("There is no search: `latest` covers the 15 or so items of the feed, and "
                    "`--topic` filters their free-form tags by substring.",
                    "Nema pretrage: `latest` pokriva oko 15 stavki iz feeda, a `--topic` "
                    "`--topic` filtrira njihove slobodne oznake po delu reči.")],
    'poslodavac': [_pair("Reviews are what the two sites publish, each with its own rating scale and "
                         "its own spelling of the company name; without a login Joberty gives only the "
                         "two newest reviews of each type.",
                         "Utisci su ono što ta dva sajta objavljuju, svaki sa svojom skalom ocena i "
                         "svojim nazivom kompanije; Joberty bez prijave daje samo dva najnovija utiska "
                         "svake vrste.")],
}

# Public web options and authenticated Reach actions; detailed limits stay in capability_summary.
_QUICK_ACCESS: Dict[str, tuple] = {
    'news': (_EVERYTHING, _NONE),
    'factcheck': (_EVERYTHING, _NONE),
    'infostud': (_EVERYTHING, _NONE),
    'startit': (_EVERYTHING, _NONE),
    'joberty': (_EVERYTHING, _NONE),
    'helloworld': (_EVERYTHING, _NONE),
    'startutfunds': (_EVERYTHING, _NONE),
    'nekretnine': (_EVERYTHING, _NONE),
    'struja': (_EVERYTHING, _NONE),
    'kurs': (_EVERYTHING, _NONE),
    'vreme': (_EVERYTHING, _NONE),
    'praznici': (_EVERYTHING, _NONE),
    'sport': (_EVERYTHING, _NONE),
    'opendata': (_EVERYTHING, _NONE),
    'kupujemprodajem': (_EVERYTHING_EXPERIMENTAL, _NONE),
    'polovniautomobili': (_EVERYTHING_EXPERIMENTAL, _NONE),
    'cene': (_EVERYTHING_EXPERIMENTAL, _NONE),
    'tiktokcharts': (_EVERYTHING_EXPERIMENTAL, _NONE),
    'github': (_pair("✅ find projects, read docs, see discussions and comments",
                     "✅ nađite projekte, čitajte dokumentaciju, vidite diskusije i komentare"), _NONE),
    'youtube': (_pair("✅ find videos, read descriptions, read subtitles",
                      "✅ nađite videe, čitajte opise, čitajte titlove"), _NONE),
    'web': (_pair("✅ search, read pages", "✅ pretraga, čitanje stranica"), _NONE),
    'hackernews': (_EVERYTHING, _NONE),
    'packagehealth': (_EVERYTHING, _NONE),
    'infoq': (_EVERYTHING, _NONE),
    'poslodavac': (_pair("✅ read employee reviews and interview experiences",
                         "✅ čitajte utiske zaposlenih i iskustva sa intervjua"), _NONE),
    'reddit': (_pair("✅ search posts, read bodies, see comments",
                     "✅ pretražite objave, čitajte tekst, vidite komentare"), _NONE),
    'linkedin': (_pair("✅ find jobs, read public details", "✅ nađite poslove, čitajte javne detalje"),
                 _pair("❌ in-site search", "❌ pretraga na sajtu")),
    'twitter': (_pair("✅ search snippets, try the original",
                      "✅ izvodi iz pretrage, probajte original"),
                _pair("❌ search tweets, see activity, see replies",
                      "❌ pretraga tvitova, aktivnost, odgovori")),
    'facebook': (_pair("✅ search snippets", "✅ izvodi iz pretrage"),
                 _pair("❌ in-site search, see pages", "❌ pretraga na sajtu, stranice")),
    'instagram': (_pair("✅ read bios", "✅ čitajte biografije"),
                  _pair("❌ find users, see profiles, see posts",
                        "❌ tražite korisnike, vidite profile, vidite objave")),
}

_DISPLAY_NAMES: Dict[str, Pair] = {
    'news': _pair("News", "Vesti"),
    'factcheck': _pair("Fact-checking", "Provera činjenica"),
    'infostud': _pair("Infostud", "Infostud"),
    'startit': _pair("Startit", "Startit"),
    'joberty': _pair("Joberty", "Joberty"),
    'helloworld': _pair("HelloWorld.rs", "HelloWorld.rs"),
    'startutfunds': _pair("Startup funding", "Finansiranje startapa"),
    'nekretnine': _pair("Real estate", "Nekretnine"),
    'struja': _pair("Power outages (EPS)", "Isključenja struje (EPS)"),
    'kurs': _pair("Exchange rates (NBS)", "Kursna lista (NBS)"),
    'vreme': _pair("Weather and warnings", "Vreme i upozorenja"),
    'praznici': _pair("Holidays and days off", "Praznici i neradni dani"),
    'sport': _pair("Sport results and tables", "Sportski rezultati i tabele"),
    'opendata': _pair("Open data (data.gov.rs)", "Otvoreni podaci (data.gov.rs)"),
    'kupujemprodajem': _pair("KupujemProdajem", "KupujemProdajem"),
    'polovniautomobili': _pair("PolovniAutomobili", "PolovniAutomobili"),
    'cene': _pair("Price comparison", "Poređenje cena"),
    'tiktokcharts': _pair("TikTok trending songs", "TikTok trend pesme"),
    'github': _pair("GitHub", "GitHub"),
    'youtube': _pair("YouTube", "YouTube"),
    'web': _pair("Web", "Web"),
    'hackernews': _pair("Hacker News", "Hacker News"),
    'packagehealth': _pair("Package vulnerabilities (OSV)", "Ranjivosti paketa (OSV)"),
    'infoq': _pair("InfoQ", "InfoQ"),
    'poslodavac': _pair("Employer reviews", "Utisci o poslodavcima"),
    'reddit': _pair("Reddit", "Reddit"),
    'linkedin': _pair("LinkedIn", "LinkedIn"),
    'twitter': _pair("X / Twitter", "X / Twitter"),
    'facebook': _pair("Facebook", "Facebook"),
    'instagram': _pair("Instagram", "Instagram"),
}

_STATUS_LABELS: Dict[str, Pair] = {
    'not_added': _pair("not added; add it when needed", "nije dodato; dodajte po potrebi"),
    'needs_setup': _pair("needs setup", "čeka podešavanje"),
    'unverified': _pair("added, not live-tested yet", "dodato, još nije testirano uživo"),
    'ready': _pair("live test passed", "proba uživo je prošla"),
    'search_ready': _pair("only search passed a live test", "samo pretraga je prošla probu uživo"),
    'needs_login': _pair("the tested action needs a login", "testirana akcija zahteva prijavu"),
    'cooldown': _pair("paused for now", "pauzirano"),
    'needs_user_action': _pair("waiting for the user to verify", "čeka da korisnik verifikuje"),
    'broken': _pair("not working right now", "trenutno ne radi"),
}

#: Strings of the report itself, by id.
_TEXT: Dict[str, Pair] = {
    'complete': _pair("installation complete", "instalacija je završena"),
    'incomplete': _pair("one step left", "još jedan korak do kraja"),
    'ready': _pair("Default features: {installed}/{total} ready.",
                   "Podrazumevane funkcije: {installed}/{total} spremno."),
    'install_failed': _pair("install failed", "instalacija nije uspela"),
    'kept_removed': _pair("kept removed by the user", "ostalo uklonjeno po izboru korisnika"),
    'legend': _pair("✅ no login needed; ❌ try after logging in; — no extra login.",
                    "✅ bez prijave; ❌ probajte posle prijave; — bez dodatne prijave."),
    'tested': _pair("Tested and passing: {names}. The rest has not been live-tested one by one.",
                    "Testirano i prolazi: {names}. Ostalo nije pojedinačno testirano uživo."),
    'not_tested': _pair("Nothing has been live-tested one by one yet.",
                        "Još ništa nije pojedinačno testirano uživo."),
    'notes': _pair("Snippets, titles and links come from a search engine first; comments are only "
                   "what was actually read, and subtitles need the video to have them.",
                   "Izvodi, naslovi i linkovi prvo dolaze sa pretraživača; komentari su samo ono "
                   "što je stvarno pročitano, a za titlove video mora da ih ima."),
    'prompt': _pair("**Tell us what you want to look up.** An existing login is reused first; a "
                    "window opens only when you really must log in.",
                    "**Recite šta želite da potražite.** Prvo se pokušava sa postojećom prijavom; "
                    "prozor se otvara tek kad zaista morate da se prijavite."),
}

_HEADER = (_pair("Platform", "Platforma"),
           _pair("What works without a login", "Šta radi bez prijave"),
           _pair("What to try after logging in", "Šta probati posle prijave"))

_GREETINGS = (
    (5, 11, _pair("Good morning. What shall we look up? ☀️",
                  "Dobro jutro. Šta da potražimo? ☀️")),
    (11, 14, _pair("Good day. What shall we look up?", "Dobar dan. Šta da potražimo?")),
    (14, 18, _pair("Good afternoon. What shall we look up?", "Dobro popodne. Šta da potražimo?")),
    (18, 22, _pair("Good evening. What shall we look up?", "Dobro veče. Šta da potražimo?")),
)
_NIGHT_GREETING = _pair("It is late. What shall we look up? 🌙", "Kasno je. Šta da potražimo? 🌙")

_DEFAULT_PUBLIC_ACCESS = "Try the agent's own public search and fetch first."
_AUTHENTICATION_NOTE = ("When the selected path for the remaining task actually requires "
                        "authentication, reuse the authorized session first, then ask the user "
                        "to log in; actions still need verification after the login.")
_SUMMARY_MESSAGE = ("Use the agent's own public search and fetch first; Reach adds what is "
                    "missing, and installation does not require logging in to each platform.")
_EVIDENCE_NOTE = ("Public-path notes come from samples and access conditions; they do not "
                  "replace a live Reach acceptance on this machine. A network error, 403, timeout "
                  "or captcha alone does not prove that a login is required.")


def _local_greeting(lang: Optional[str] = None) -> str:
    """Use the installing computer's clock and timezone, without a network lookup."""
    hour = datetime.now().hour
    for start, end, text in _GREETINGS:
        if start <= hour < end:
            return text[lang or ui_lang()]
    return _NIGHT_GREETING[lang or ui_lang()]


def _upgrade_lines(result, lang: Optional[str] = None) -> List[str]:
    """Only for users coming from 1.5: what was kept, what changed, what is left to do."""
    migration = result.get('migration')
    if not migration:
        return []
    lang = lang or ui_lang()
    lines = [_UPGRADE_TEXT['title'][lang], '',
             _UPGRADE_TEXT['kept'][lang],
             _UPGRADE_TEXT['rss'][lang],
             _UPGRADE_TEXT['browser'][lang],
             _UPGRADE_TEXT['own_tools'][lang]]
    suggested = [_DISPLAY_NAMES.get(n, _pair(n, n))[lang] for n in migration.get('suggested_channels') or []]
    if suggested:
        lines.append(_UPGRADE_TEXT['suggested'][lang].format(names=', '.join(suggested)))
    old = result.get('old_copies') or {}
    if old.get('removed'):
        lines.append(_UPGRADE_TEXT['old_removed'][lang])
    for item in old.get('failed') or []:
        from .legacy import manual_command
        lines.append(_UPGRADE_TEXT['old_failed'][lang].format(command=manual_command(item)))
    return lines + ['']


_UPGRADE_TEXT: Dict[str, Pair] = {
    'title': _pair("**This upgrade came from the old version (1.5):**",
                   "**Ova nadogradnja je došla sa stare verzije (1.5):**"),
    'kept': _pair("- Your keys and settings were kept.",
                  "- Vaši ključevi i podešavanja su sačuvani."),
    'rss': _pair("- RSS subscriptions and Exa web-wide search are no longer offered separately; "
                 "use \"Web\" to search and read pages.",
                 "- RSS pretplate i Exa pretraga celog weba više se ne nude posebno; za pretragu i "
                 "čitanje stranica koristite „Web“."),
    'browser': _pair("- Platforms that need a login, such as Twitter and Reddit, now use Agent "
                     "Reach's own dedicated browser; the first time, it tries to reuse the login "
                     "from your Chrome.",
                     "- Platforme koje zahtevaju prijavu, kao Twitter i Reddit, sada koriste "
                     "sopstveni namenski pregledač AIvidi-a; pri prvom korišćenju pokušava da "
                     "iskoristi prijavu iz vašeg Chrome-a."),
    'own_tools': _pair("- Command-line tools you installed yourself earlier (such as twitter-cli) "
                       "were left as they are; nothing was deleted.",
                       "- Komandni alati koje ste ranije sami instalirali (npr. twitter-cli) "
                       "nisu dirani; ništa nije obrisano."),
    'suggested': _pair("- You used to use {names}; to keep using them, just say \"add XX\".",
                       "- Ranije ste koristili {names}; ako želite da ih i dalje koristite, recite "
                       "„dodaj XX“."),
    'old_removed': _pair("- The old program copies were deleted and will no longer conflict with "
                         "the new version.",
                         "- Stare kopije programa su obrisane i više neće smetati novoj verziji."),
    'old_failed': _pair("- An old copy could not be removed; run: `{command}`",
                        "- Stara kopija nije mogla da se obriše; pokrenite: `{command}`"),
}


def installation_report(result: dict, lang: Optional[str] = None) -> str:
    """Render one short receipt; keep detailed evidence in the structured summary."""
    lang = lang or ui_lang()

    def cell(value) -> str:
        return str(value).replace('|', r'\|').replace('\n', ' ')

    entries = result['capability_summary']['channels']
    installs = {row['channel']: row for row in result['default_channels']}
    installed = sum(bool(row['ok']) for row in installs.values())
    completed = all(row['ok'] for row in installs.values())
    lines = [
        _local_greeting(lang), '',
        f"**AIvidi {result['version']}: {_TEXT['complete' if completed else 'incomplete'][lang]}.** "
        f"{_TEXT['ready'][lang].format(installed=installed, total=len(installs))}", '',
        *_upgrade_lines(result, lang),
        _TEXT['legend'][lang], '',
        '| ' + ' | '.join(cell(pair[lang]) for pair in _HEADER) + ' |', '|---|---|---|',
    ]
    for entry in sorted(entries, key=lambda item: item['level'] != 'default'):
        name = entry['channel']
        label = _DISPLAY_NAMES.get(name, _pair(name, name))[lang]
        item = installs.get(name)
        if entry['level'] == 'default':
            if item and not item['ok']:
                label += (f" ({_TEXT['install_failed'][lang]}: "
                          f"{item.get('error', {}).get('code', 'UNKNOWN')})")
            elif not item:
                label += f" ({_TEXT['kept_removed'][lang]})"
        elif entry['reach_status'] in {'needs_setup', 'needs_login', 'cooldown', 'needs_user_action',
                                       'broken'}:
            label += f" ({_STATUS_LABELS[entry['reach_status']][lang]})"
        public, login = _QUICK_ACCESS.get(
            name, (_pair(entry['public_access'], entry['public_access']), _NONE))
        lines.append('| ' + ' | '.join(cell(value) for value in (label, public[lang], login[lang]))
                     + ' |')
    verified = [entry for entry in entries if entry['verified_actions']]
    if verified:
        names = '; '.join(
            _DISPLAY_NAMES.get(entry['channel'], _pair(entry['channel'], entry['channel']))[lang]
            + ':' + '/'.join(entry['verified_actions']) for entry in verified)
        lines += ['', _TEXT['tested'][lang].format(names=names)]
    else:
        lines += ['', _TEXT['not_tested'][lang]]
    lines += [_TEXT['notes'][lang], '', _TEXT['prompt'][lang]]
    return '\n'.join(lines) + '\n'


#: Strings of the short installation summary, by id.
_SUMMARY_TEXT: Dict[str, Pair] = {
    # Counts follow a colon so the Serbian text needs no numeral agreement.
    'installed': _pair("AIvidi {version} — default channels installed: {n}.",
                       "AIvidi {version} — instalirani podrazumevani kanali: {n}."),
    'partial': _pair("AIvidi {version} — default channels installed: {n} of {total}; "
                     "not installed: {failed}.",
                     "AIvidi {version} — instalirani podrazumevani kanali: {n} od {total}; "
                     "nije instalirano: {failed}."),
    'nothing': _pair("AIvidi {version}: no default channel is installed yet.",
                     "AIvidi {version}: još nijedan podrazumevani kanal nije instaliran."),
    'failed': _pair("Not installed:", "Nije instalirano:"),
    'todo': _pair("Still to do:", "Još treba da uradite:"),
    'try': _pair("Try asking your agent:", "Probajte da kažete agentu:"),
    'tested': _pair("Live test passed for: {names}.", "Proba uživo je prošla za: {names}."),
    'untested': _pair("Installed is not the same as live-tested; nothing has been live-tested "
                      "yet.",
                      "Instalirano ne znači i provereno uživo; još ništa nije testirano uživo."),
    'status': _pair("More status: `aividi doctor --text`",
                    "Detaljniji status: `aividi doctor --text`"),
}

#: Example requests for the summary, in preference order; only installed channels are used.
_EXAMPLE_PROMPTS: Dict[str, Pair] = {
    'news': _pair("\"What are today's top news stories in Serbia?\"",
                  "„Koje su danas glavne vesti?“"),
    'joberty': _pair("\"Find remote Python jobs in Serbia.\"",
                     "„Nađi remote Python poslove u Srbiji.“"),
    'kurs': _pair("\"What is today's euro exchange rate?\"", "„Koliki je danas kurs evra?“"),
    'web': _pair("\"Read this link and summarize it: <link>\"",
                 "„Pročitaj ovaj link i sažmi ga: <link>“"),
    'infostud': _pair("\"Find driver jobs in Belgrade.\"", "„Nađi oglase za vozača u Beogradu.“"),
    'vreme': _pair("\"What will the weather be like in Niš tomorrow?\"",
                   "„Kakvo će vreme biti sutra u Nišu?“"),
    'struja': _pair("\"Is a power outage planned on my street tomorrow?\"",
                    "„Da li je sutra planirano isključenje struje u mojoj ulici?“"),
    'youtube': _pair("\"Give me the subtitles of this YouTube video: <link>\"",
                     "„Prepiši titl sa ovog YouTube videa: <link>“"),
    'github': _pair("\"Find popular Python PDF libraries on GitHub.\"",
                    "„Nađi popularne Python biblioteke za PDF na GitHub-u.“"),
}
_MAX_EXAMPLES = 3


def installation_summary(result: dict, lang: Optional[str] = None) -> str:
    """A short receipt for the user: what installed, what failed, what to try, what is left.

    The full capability table stays in `installation_report`; this text never claims more
    than the install rows show (installed is not live-tested).
    """
    from .presentation import clean

    lang = lang or ui_lang()

    def name(channel: str) -> str:
        return clean(_DISPLAY_NAMES.get(channel, _pair(channel, channel))[lang])

    rows = [row for row in result.get('default_channels') or [] if isinstance(row, dict)]
    installed = [row['channel'] for row in rows if row.get('ok')]
    failed = [row for row in rows if not row.get('ok')]
    version = result.get('version', '')
    if not installed:
        title = _SUMMARY_TEXT['nothing'][lang].format(version=version)
    elif failed:
        title = _SUMMARY_TEXT['partial'][lang].format(version=version, n=len(installed),
                                                      total=len(rows), failed=len(failed))
    else:
        title = _SUMMARY_TEXT['installed'][lang].format(version=version, n=len(installed))
    lines = [title]

    migration = result.get('migration')
    if migration:
        lines += ['', _UPGRADE_TEXT['title'][lang], _UPGRADE_TEXT['kept'][lang]]
        suggested = [name(n) for n in (migration.get('suggested_channels') or [])]
        if suggested:
            lines.append(_UPGRADE_TEXT['suggested'][lang].format(names=', '.join(suggested)))
        if (result.get('old_copies') or {}).get('removed'):
            lines.append(_UPGRADE_TEXT['old_removed'][lang])

    if failed:
        lines += ['', _SUMMARY_TEXT['failed'][lang]]
        for row in failed:
            error = row.get('error') or {}
            # Install errors can carry output of external tools: no terminal escapes.
            line = f"- {name(row.get('channel', '?'))}: {clean(error.get('code', 'UNKNOWN'))}"
            if error.get('message'):
                line += f" — {clean(error['message'])}"
            lines.append(line)
            if error.get('hint'):
                lines.append(f"  {clean(error['hint'])}")

    actions = [clean(action) for action in result.get('user_actions') or [] if action]
    if actions:
        lines += ['', _SUMMARY_TEXT['todo'][lang], *(f"- {action}" for action in actions)]

    if installed:
        examples = [prompt[lang] for channel, prompt in _EXAMPLE_PROMPTS.items()
                    if channel in installed][:_MAX_EXAMPLES]
        if examples:
            lines += ['', _SUMMARY_TEXT['try'][lang], *(f"- {example}" for example in examples)]
        entries = (result.get('capability_summary') or {}).get('channels') or []
        verified = [name(entry['channel']) for entry in entries
                    if isinstance(entry, dict) and entry.get('verified_actions')]
        lines.append('')
        lines.append(_SUMMARY_TEXT['tested'][lang].format(names=', '.join(verified)) if verified
                     else _SUMMARY_TEXT['untested'][lang])
    lines.append(_SUMMARY_TEXT['status'][lang])
    return '\n'.join(lines) + '\n'


def capability_summary(channels, statuses) -> dict:
    """Describe public options, declared actions and local evidence without any I/O.

    Management supplies status records so this summary cannot initiate discovery,
    installation, login or a live request. Actions always come from the registry.
    The result is part of the setup JSON, so its text is English whatever the UI language.
    """
    by_name = {entry['channel']: entry for entry in statuses}
    entries = []
    for ch in channels:
        current = by_name.get(ch.name, {})
        names = [action.name for action in ch.actions]
        can_login = bool(ch.login_url or ch.login_argv)
        auth_actions = names if can_login else []
        entries.append({
            'channel': ch.name,
            'level': ch.level,
            'reach_status': current.get('status', 'unverified'),
            'verified_actions': current.get('verified_actions', []),
            'actions': [{'action': action.name, 'detail': action.help} for action in ch.actions],
            'public_access': _PUBLIC_ACCESS.get(ch.name, _pair(_DEFAULT_PUBLIC_ACCESS,
                                                               _DEFAULT_PUBLIC_ACCESS))['en'],
            'authentication': {
                'when': 'only_if_required',
                'may_enable_actions': list(auth_actions),
                'note': _AUTHENTICATION_NOTE,
            },
            'limits': [pair['en'] for pair in _CAPABILITY_LIMITS.get(ch.name, [])],
        })
    message = [_SUMMARY_MESSAGE]
    for entry in entries:
        actions = '/'.join(action['action'] for action in entry['actions'])
        status = _STATUS_LABELS.get(entry['reach_status'])
        status_label = status['en'] if status else entry['reach_status']
        limits = ' '.join(entry['limits'])
        message.append(f"{entry['channel']}: {entry['public_access']} Reach {actions} "
                       f"({status_label}). {limits}")
    return {
        'policy': 'public_first; login_only_for_remaining_task_when_required',
        'evidence_note': _EVIDENCE_NOTE,
        'channels': entries,
        'message': '\n'.join(message),
    }
