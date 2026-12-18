"""Text helpers."""

from __future__ import annotations

import re

_URL_CREDENTIALS_RE = re.compile(
    r"([A-Za-z][A-Za-z0-9+.\-]{0,19}://)[^/\s@]+@"
)
_BARE_USERINFO_RE = re.compile(
    r"(?<![A-Za-z0-9._%+\-])[^:/\s@]+:[^/\s@]+@(?=[A-Za-z0-9.\-\[])"
)
_URL_QUERY_SECRET_RE = re.compile(
    r"([?&#](?:"
    r"access[_-]?token|auth[_-]?token|token|bearer|"
    r"api[_-]?key|key|password|passwd|secret|"
    r"signature|sig|session(?:id)?|cookie|credential"
    r")=)[^&#\s]*",
    re.IGNORECASE,
)


def scrub_url_credentials(text: object) -> str:
    """Redact URL userinfo and sensitive query/fragment values from text."""
    scrubbed = _URL_CREDENTIALS_RE.sub(r"\1***@", str(text))
    scrubbed = _BARE_USERINFO_RE.sub("***@", scrubbed)
    return _URL_QUERY_SECRET_RE.sub(r"\1***", scrubbed)


_SR_CYR = "абвгдђежзијклљмнњопрстћуфхцчџшАБВГДЂЕЖЗИЈКЛЉМНЊОПРСТЋУФХЦЧЏШ"
_SR_LAT = (
    "a b v g d đ e ž z i j k l lj m n nj o p r s t ć u f h c č dž š "
    "A B V G D Đ E Ž Z I J K L Lj M N Nj O P R S T Ć U F H C Č Dž Š"
).split()
_SR_CYR_TO_LAT = {ord(c): lat for c, lat in zip(_SR_CYR, _SR_LAT)}


def cyrillic_to_latin(text: str) -> str:
    """Serbian Cyrillic → Serbian Latin (gajica); other characters pass through.

    Serbian sites use either script; site search and slug URLs mostly expect
    Latin, so a query typed in Cyrillic is transliterated first.
    """
    return text.translate(_SR_CYR_TO_LAT)


_SR_LAT_DIGRAPHS = re.compile(r"[Ll][Jj]|[Nn][Jj]|[Dd][Žž]|[Dd][Jj]")
_SR_DIGRAPH_TO_CYR = {"lj": "љ", "nj": "њ", "dž": "џ", "dj": "ђ"}
_SR_LAT_TO_CYR = {
    ord(lat): cyr for cyr, lat in zip(_SR_CYR, _SR_LAT) if len(lat) == 1
}


def latin_to_cyrillic(text: str) -> str:
    """Serbian Latin → Serbian Cyrillic; letters Serbian lacks (q, w, x, y) pass through.

    The digraphs lj, nj and dž become one letter, and dj is read as đ, the way it
    is typed without diacritics. A few words split a digraph ("injekcija"), so
    this is an approximation, good enough for search queries.
    """
    def digraph(match: "re.Match[str]") -> str:
        pair = match.group(0)
        letter = _SR_DIGRAPH_TO_CYR[pair.lower()]
        return letter.upper() if pair[0].isupper() else letter

    return _SR_LAT_DIGRAPHS.sub(digraph, text).translate(_SR_LAT_TO_CYR)
