"""Language of the text a user reads directly: the installation report and the skill.

Serbian is the primary edition and English the second. Messages inside the JSON
output are English; this module only decides which edition to render.
"""

from __future__ import annotations

import os
import re
from typing import Dict, Optional

#: Supported editions, primary first.
LANGS = ("sr", "en")

#: The explicit override, then the locale variables in order of precedence.
_VARIABLES = ("AIVIDI_LANG", "AGENT_REACH_LANG", "LC_ALL", "LC_MESSAGES", "LANG")

#: A language code at the start of a locale value, not followed by another letter.
_LANGUAGE = re.compile(r"(sr|en)(?![a-z])")


def _named(value: Optional[str]) -> Optional[str]:
    """The supported language a locale value names, or None when it names none."""
    lowered = (value or "").strip().lower()
    match = _LANGUAGE.match(lowered)
    return match.group(1) if match else None


def ui_lang() -> str:
    """'sr' or 'en': AIVIDI_LANG wins, then the locale; anything else is English."""
    for name in _VARIABLES:
        lang = _named(os.environ.get(name))
        if lang:
            return lang
    return "en"


#: Short UI strings outside the installation report, by message id and edition.
MESSAGES: Dict[str, Dict[str, str]] = {
    "setup_incomplete": {
        "sr": "Instalacija nije završena",
        "en": "Setup did not complete",
    },
    "report_saved": {"sr": "Puni izveštaj je sačuvan", "en": "Full report saved"},
    "report_write_error": {
        "sr": "Izveštaj o instalaciji nije mogao da se sačuva; cela tabela je i dalje u "
              "installation_report.markdown.",
        "en": "The installation report could not be saved; the full table is still in "
              "installation_report.markdown.",
    },
    "login_browser_path": {
        "sr": "Samo preko pregledača, ako je potrebno",
        "en": "Browser path only, if required",
    },
    # `--text` output of actions and `read` (runtime/presentation.py).
    "no_results": {"sr": "Nema rezultata.", "en": "No results."},
    "results": {"sr": "rezultati", "en": "results"},
    "no_new_results": {"sr": "Nema novih rezultata od prošlog puta.",
                       "en": "Nothing new since the previous run."},
    "new_first_run": {
        "sr": "Prvo pokretanje sa --new: prikazano je sve, a sledeći put samo novo.",
        "en": "First run with --new: everything is shown; next time, only what is new.",
    },
    "briefing": {"sr": "Dnevni pregled", "en": "Daily briefing"},
    "section_news_latest": {"sr": "Vesti", "en": "News"},
    "section_kurs_rates": {"sr": "Kursna lista NBS", "en": "NBS exchange rates"},
    "section_vreme_forecast": {"sr": "Prognoza", "en": "Forecast"},
    "section_vreme_air": {"sr": "Kvalitet vazduha", "en": "Air quality"},
    "section_struja_search": {"sr": "Planirana isključenja struje", "en": "Planned power outages"},
    "section_struja_search_empty": {
        "sr": "Nema planiranih isključenja za tu ulicu, danas do +3 dana.",
        "en": "No planned outages for that street, today to +3 days.",
    },
    "untitled": {"sr": "(bez naslova)", "en": "(untitled)"},
    "error": {"sr": "Greška", "en": "Error"},
    "next_step": {"sr": "Sledeći korak", "en": "Next step"},
    "note": {"sr": "Napomena", "en": "Note"},
    "update_available": {
        "sr": "Dostupna je nova verzija {latest} (sada imate {current}); pokrenite "
              "`aividi update`.",
        "en": "A new version {latest} is available (you have {current}); run "
              "`aividi update`.",
    },
    "details_needs_text": {
        "sr": "--details radi samo uz --text",
        "en": "--details works only with --text",
    },
    # `doctor --text` and `check --text`.
    "check_pass": {"sr": "RADI", "en": "PASS"},
    "check_fail": {"sr": "NE RADI", "en": "FAIL"},
    "check_total": {"sr": "{working}/{total} akcija radi", "en": "{working}/{total} actions working"},
    "regressed": {
        "sr": "POGORŠANO (radilo je na prethodnoj proveri)",
        "en": "REGRESSED (worked at the previous check)",
    },
    "tools": {"sr": "Alati", "en": "Tools"},
    # Status and level columns of `doctor --text`; English keeps the plain ids.
    "status_not_added": {"sr": "nije dodat", "en": "not_added"},
    "status_needs_setup": {"sr": "podešavanje", "en": "needs_setup"},
    "status_unverified": {"sr": "neprovereno", "en": "unverified"},
    "status_ready": {"sr": "radi", "en": "ready"},
    "status_search_ready": {"sr": "pretraga ok", "en": "search_ready"},
    "status_needs_login": {"sr": "prijava", "en": "needs_login"},
    "status_cooldown": {"sr": "pauza", "en": "cooldown"},
    "status_needs_user_action": {"sr": "verifikacija", "en": "needs_user_action"},
    "status_broken": {"sr": "ne radi", "en": "broken"},
    "level_default": {"sr": "podrazumevani", "en": "default"},
    "level_optional": {"sr": "opcioni", "en": "optional"},
    "level_experimental": {"sr": "eksperimentalni", "en": "experimental"},
}


def message(message_id: str, lang: Optional[str] = None) -> str:
    """One UI string in `lang` (default: the user's language)."""
    return MESSAGES[message_id][lang or ui_lang()]
