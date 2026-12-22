# -*- coding: utf-8 -*-
"""Dinar exchange rates — the official list of the National Bank of Serbia (NBS).

Primary backend: NBS's public exchange-rate web app on webappcenter.nbs.rs.
``/ExchangeRate/IndexByDate?isSearchExecuted=true&Date=dd.mm.yyyy&ExchangeRateListTypeID=N``
(N: 3 = middle rate, 1 = foreign currency "devize", 2 = cash "efektiva") renders the
list and links its CSV download (``/ExchangeRate/Download?ExchangeRateListID=<id>&Format=csv``).
On weekends and holidays NBS shows the last list formed before that day; a future
date is refused. No login, no keys; robots.txt: none (404), checked 2026-12-18.

Fallback backend: kurs.resenje.org, a public JSON API over the same NBS data
(``/api/v1/rates/<YYYY-MM-DD>``); its robots.txt is empty. Retired currencies it
still carries (ATS, DEM...) have no buying/selling rate and are skipped.
"""

import csv
import html as html_lib
import io
import json
import re
import unicodedata
from datetime import date as date_cls
from datetime import datetime, timedelta
from typing import Callable, Dict, List, Optional

import requests

from agent_reach.runtime.result import (
    BAD_INPUT,
    RATE_LIMITED,
    TIMEOUT,
    UPSTREAM_BROKEN,
    ReachError,
    make_item,
)
from agent_reach.utils.text import cyrillic_to_latin

from .base import Action, Channel, Param

_NBS = "https://webappcenter.nbs.rs/ExchangeRateWebApp"
_RESENJE = "https://kurs.resenje.org"
_UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"
_MAX_BYTES = 2 * 1024 * 1024

#: Kind → NBS list type id.
_KINDS = {"srednji": "3", "devize": "1", "efektiva": "2"}
_KIND_ALIASES = {
    "srednji": "srednji", "middle": "srednji", "mid": "srednji",
    "devize": "devize", "devizni": "devize", "exchange": "devize",
    "efektiva": "efektiva", "cash": "efektiva",
}
#: Folded spoken forms → ISO code.
_CURRENCY_ALIASES = {
    **dict.fromkeys(("evro", "evra", "eura", "euro", "eur", "evri"), "EUR"),
    **dict.fromkeys(("dinar", "dinara", "dinari", "din", "rsd"), "RSD"),
    **dict.fromkeys(("dolar", "dolara", "dolari", "usd"), "USD"),
    **dict.fromkeys(("franak", "franka", "franaka", "chf"), "CHF"),
    **dict.fromkeys(("funta", "funti", "funte", "gbp"), "GBP"),
}
_DOWNLOAD_RE = re.compile(r"Download\?ExchangeRateListID=([0-9A-Za-z-]+)(?:&amp;|&)Format=csv")
_FUTURE_MARKER = "из будућности"
_DMY_RE = re.compile(r"^(\d{1,2})\.(\d{1,2})\.(\d{4})\.?$")
_AMOUNT_RE = re.compile(r"^\d[\d.,]*$")


def _today() -> date_cls:
    """Today in Belgrade (NBS's day), falling back to the local date."""
    try:
        from zoneinfo import ZoneInfo

        return datetime.now(ZoneInfo("Europe/Belgrade")).date()
    except Exception:  # noqa: BLE001 - no tz database (e.g. Windows without tzdata)
        return date_cls.today()


def _fold(text: object) -> str:
    text = unicodedata.normalize("NFKD", cyrillic_to_latin(str(text or "")))
    return "".join(c for c in text if not unicodedata.combining(c)).replace("đ", "dj").strip().lower()


def _parse_date(value: Optional[str]) -> date_cls:
    raw = str(value or "").strip()
    folded = _fold(raw)
    today = _today()
    if folded in ("", "danas", "today"):
        return today
    if folded in ("juce", "yesterday"):
        return today - timedelta(days=1)
    try:
        match = _DMY_RE.match(raw)
        if match:
            day, month, year = (int(g) for g in match.groups())
            parsed = date_cls(year, month, day)
        else:
            parsed = date_cls.fromisoformat(raw)
    except ValueError:
        raise ReachError(
            BAD_INPUT, "date must be YYYY-MM-DD, dd.mm.yyyy, danas or juce"
        ) from None
    if parsed > today:
        raise ReachError(BAD_INPUT, f"NBS publishes no exchange rates for a future date ({parsed})")
    return parsed


def _parse_amount(value: object) -> float:
    text = str(value or "").strip().replace(" ", "")
    if not _AMOUNT_RE.match(text):
        raise ReachError(BAD_INPUT, "amount must be a positive number, e.g. 100 or 1.000,50")
    if "," in text and "." in text:
        decimal = "," if text.rfind(",") > text.rfind(".") else "."
        thousands = "." if decimal == "," else ","
        text = text.replace(thousands, "").replace(decimal, ".")
    else:
        text = text.replace(",", ".")
    try:
        amount = float(text)
    except ValueError:
        raise ReachError(BAD_INPUT, "amount must be a positive number, e.g. 100 or 1.000,50") from None
    if amount <= 0:
        raise ReachError(BAD_INPUT, "amount must be greater than zero")
    return amount


def _currency(value: object) -> str:
    folded = _fold(value)
    if folded in _CURRENCY_ALIASES:
        return _CURRENCY_ALIASES[folded]
    if re.fullmatch(r"[a-z]{3}", folded):
        return folded.upper()
    raise ReachError(BAD_INPUT, f"unknown currency: {value} (use a code such as EUR, USD, CHF)")


def _currencies(value: Optional[str]) -> Optional[List[str]]:
    if value is None or _fold(value) in ("", "all", "sve"):
        return None
    codes: List[str] = []
    for part in str(value).split(","):
        if part.strip():
            code = _currency(part)
            if code not in codes:
                codes.append(code)
    return codes or None


def _kind(value: Optional[str]) -> str:
    folded = _fold(value or "srednji")
    if folded not in _KIND_ALIASES:
        raise ReachError(BAD_INPUT, "kind must be srednji (middle), devize or efektiva (cash)")
    return _KIND_ALIASES[folded]


def _fetch(url: str, timeout: float) -> str:
    budget = max(1.0, min(float(timeout), 30.0))
    try:
        resp = requests.get(url, headers={"User-Agent": _UA}, timeout=budget)
    except requests.Timeout as exc:
        raise ReachError(TIMEOUT, f"{url} did not answer in time") from exc
    except requests.RequestException as exc:
        raise ReachError(UPSTREAM_BROKEN, f"network error: {exc}") from exc
    if resp.status_code == 429:
        raise ReachError(RATE_LIMITED, "HTTP 429 from the exchange-rate service")
    if resp.status_code >= 400:
        raise ReachError(UPSTREAM_BROKEN, f"HTTP {resp.status_code}: {url}")
    if len(resp.content) > _MAX_BYTES:
        raise ReachError(UPSTREAM_BROKEN, f"response from {url} exceeds {_MAX_BYTES} bytes")
    return resp.content.decode("utf-8-sig", errors="replace")


def _number(value: str) -> Optional[float]:
    value = (value or "").strip()
    return float(value) if value else None


def _parse_nbs_csv(text: str) -> List[dict]:
    """NBS list CSV → rows; the header names the columns (middle, or buying/selling)."""
    reader = csv.reader(io.StringIO(text.lstrip("\ufeff")))
    header = [cell.strip() for cell in next(reader, [])]
    if "Ознака" not in header or not ({"Средњи", "Куповни"} & set(header)):
        raise ReachError(UPSTREAM_BROKEN, "NBS list is not in the expected CSV layout")
    col = {name: i for i, name in enumerate(header)}
    rows = []
    for cells in reader:
        if len(cells) < len(header):
            continue
        cells = [cell.strip() for cell in cells]
        try:
            listed = datetime.strptime(cells[col["Датум"]], "%d.%m.%Y").date().isoformat()
            rows.append({
                "list_number": int(cells[col["Бр курсне листе"]]),
                "date": listed,
                "numeric": cells[col["Валута"]],
                "country": cells[col["Назив земље"]],
                "code": cells[col["Ознака"]],
                "unit": int(cells[col["Важи за"]]),
                "middle": _number(cells[col["Средњи"]]) if "Средњи" in col else None,
                "buy": _number(cells[col["Куповни"]]) if "Куповни" in col else None,
                "sell": _number(cells[col["Продајни"]]) if "Продајни" in col else None,
            })
        except (KeyError, ValueError):
            raise ReachError(UPSTREAM_BROKEN, "NBS list has an unreadable row") from None
    if not rows:
        raise ReachError(UPSTREAM_BROKEN, "NBS list CSV has no rows")
    return rows


def _nbs_page_url(day: date_cls, kind: str) -> str:
    return (f"{_NBS}/ExchangeRate/IndexByDate?isSearchExecuted=true"
            f"&Date={day:%d.%m.%Y}&ExchangeRateListTypeID={_KINDS[kind]}")


def _nbs_rows(day: date_cls, kind: str, timeout: float):
    url = _nbs_page_url(day, kind)
    page = _fetch(url, timeout)
    if _FUTURE_MARKER in html_lib.unescape(page):
        raise ReachError(BAD_INPUT, f"NBS publishes no exchange rates for a future date ({day})")
    match = _DOWNLOAD_RE.search(page)
    if not match:
        raise ReachError(UPSTREAM_BROKEN, "NBS page has no list download; the page format may have changed")
    csv_url = f"{_NBS}/ExchangeRate/Download?ExchangeRateListID={match.group(1)}&Format=csv"
    return _parse_nbs_csv(_fetch(csv_url, timeout)), url


def _resenje_rows(day: date_cls, kind: str, timeout: float):
    url = f"{_RESENJE}/api/v1/rates/{day.isoformat()}"
    try:
        data = json.loads(_fetch(url, timeout))
    except json.JSONDecodeError:
        raise ReachError(UPSTREAM_BROKEN, "kurs.resenje.org answered with invalid JSON") from None
    fields = {"srednji": ("exchange_middle", "exchange_buy"),
              "devize": ("exchange_buy", "exchange_sell"),
              "efektiva": ("cash_buy", "cash_sell")}[kind]
    rows = []
    for rate in (data.get("rates") or []) if isinstance(data, dict) else []:
        if not isinstance(rate, dict) or any(rate.get(field) is None for field in fields):
            continue  # retired currency, or no rate of this kind
        cash = kind == "efektiva"
        rows.append({
            "list_number": rate.get("number"),
            "date": rate.get("date_from") or rate.get("date"),
            "numeric": None,
            "country": None,
            "code": str(rate.get("code") or "").upper(),
            "unit": int(rate.get("parity") or 1),
            "middle": rate.get("exchange_middle") if kind == "srednji" else None,
            "buy": None if kind == "srednji" else rate.get("cash_buy" if cash else "exchange_buy"),
            "sell": None if kind == "srednji" else rate.get("cash_sell" if cash else "exchange_sell"),
        })
    if not rows:
        raise ReachError(UPSTREAM_BROKEN, "kurs.resenje.org returned no rates")
    return rows, url


def _pick(rows: List[dict], codes: Optional[List[str]]) -> List[dict]:
    if codes is None:
        return rows
    by_code = {row["code"]: row for row in rows}
    missing = [code for code in codes if code not in by_code]
    if missing:
        raise ReachError(
            BAD_INPUT,
            f"not on this NBS list: {', '.join(missing)}; available: {', '.join(by_code)}",
        )
    return [by_code[code] for code in codes]


def _rate_item(row: dict, *, kind: str, requested: date_cls, url: str, source: str) -> dict:
    unit, code = row["unit"], row["code"]
    if kind == "srednji":
        title = f"{unit} {code} = {row['middle']:.4f} RSD (srednji kurs, {row['date']})"
    else:
        title = (f"{unit} {code}: kupovni {row['buy']:.4f}, prodajni {row['sell']:.4f} RSD "
                 f"({kind}, {row['date']})")
    return make_item(
        title=title,
        url=url,
        raw={"source": source, "kind": kind, "requested_date": requested.isoformat(), **row},
    )


Loader = Callable[[date_cls, str, float], tuple]


class KursChannel(Channel):
    name = "kurs"
    description = (
        "Official dinar exchange rates from the National Bank of Serbia (NBS): middle, "
        "buying/selling and cash rates, and currency conversion"
    )

    level = "default"
    actions = (
        Action(
            "rates",
            "NBS exchange rate list for a day (default today): middle, devize or cash rates",
            (
                Param("currency", "all (default) or codes, e.g. EUR or eur,usd,chf",
                      required=False),
                Param("date", "YYYY-MM-DD | dd.mm.yyyy | danas | juce (default today)",
                      required=False),
                Param("kind", "srednji (middle, default) | devize | efektiva (cash)",
                      required=False, default="srednji"),
            ),
            (("nbs", "_rates"), ("kurs-resenje", "_rates_resenje")),
            live_test={"currency": "EUR"},
        ),
        Action(
            "convert",
            "Convert an amount between dinars and foreign currencies at the NBS middle rate",
            (
                Param("amount", "amount, e.g. 100 or 1.000,50"),
                Param("currency", "currency of the amount, e.g. EUR, USD, RSD (also evra, dinara)"),
                Param("to", "target currency (default RSD)", required=False, default="RSD"),
                Param("date", "YYYY-MM-DD | dd.mm.yyyy | danas | juce (default today)",
                      required=False),
            ),
            (("nbs", "_convert"), ("kurs-resenje", "_convert_resenje")),
            live_test={"amount": "100", "currency": "EUR"},
        ),
    )

    def can_handle(self, url: str) -> bool:
        return False

    # -- rates --

    @staticmethod
    def _list(loader: Loader, source: str, *, currency: Optional[str], date: Optional[str],
              kind: Optional[str], timeout: float) -> list:
        chosen = _kind(kind)
        codes = _currencies(currency)
        day = _parse_date(date)
        rows, url = loader(day, chosen, timeout)
        return [_rate_item(row, kind=chosen, requested=day, url=url, source=source)
                for row in _pick(rows, codes)]

    def _rates(self, *, timeout: float, currency: Optional[str] = None,
               date: Optional[str] = None, kind: Optional[str] = "srednji") -> list:
        return self._list(_nbs_rows, "nbs", currency=currency, date=date, kind=kind,
                          timeout=timeout)

    def _rates_resenje(self, *, timeout: float, currency: Optional[str] = None,
                       date: Optional[str] = None, kind: Optional[str] = "srednji") -> list:
        return self._list(_resenje_rows, "kurs-resenje", currency=currency, date=date, kind=kind,
                          timeout=timeout)

    # -- convert --

    @staticmethod
    def _conversion(loader: Loader, source: str, *, amount: str, currency: str, to: Optional[str],
                    date: Optional[str], timeout: float) -> list:
        value = _parse_amount(amount)
        source_code, target_code = _currency(currency), _currency(to or "RSD")
        if source_code == target_code:
            raise ReachError(BAD_INPUT, "currency and to must differ")
        day = _parse_date(date)
        rows, url = loader(day, "srednji", timeout)
        per_unit: Dict[str, float] = {"RSD": 1.0}
        per_unit.update({row["code"]: row["middle"] / row["unit"] for row in rows})
        _pick([{"code": code} for code in per_unit],
              [code for code in (source_code, target_code)])
        rate = per_unit[source_code] / per_unit[target_code]
        result = value * rate
        listed = rows[0]["date"]
        shown = str(int(value)) if value.is_integer() else f"{value:.2f}"
        return [make_item(
            title=f"{shown} {source_code} = {result:.2f} {target_code} (srednji kurs NBS, {listed})",
            url=url,
            raw={"source": source, "amount": value, "from": source_code, "to": target_code,
                 "rate": round(rate, 6), "result": round(result, 4), "date": listed,
                 "requested_date": day.isoformat(), "list_number": rows[0]["list_number"]},
        )]

    def _convert(self, *, amount: str, currency: str, timeout: float, to: Optional[str] = "RSD",
                 date: Optional[str] = None) -> list:
        return self._conversion(_nbs_rows, "nbs", amount=amount, currency=currency, to=to,
                                date=date, timeout=timeout)

    def _convert_resenje(self, *, amount: str, currency: str, timeout: float,
                         to: Optional[str] = "RSD", date: Optional[str] = None) -> list:
        return self._conversion(_resenje_rows, "kurs-resenje", amount=amount, currency=currency,
                                to=to, date=date, timeout=timeout)
