# -*- coding: utf-8 -*-
"""Dedicated tests for the ``kurs`` channel (NBS exchange rates).

Fixtures copy the real NBS responses (2026-12-18): the IndexByDate page links a
CSV download per list; the middle-rate CSV has a "Средњи" column, the devize
and cash CSVs have "Куповни" and "Продајни". The kurs.resenje.org fallback
returns one JSON object for every currency. ``_fetch`` is stubbed per URL.
"""

import json
from datetime import date
from unittest.mock import patch

import pytest

from agent_reach.channels import kurs
from agent_reach.channels.kurs import KursChannel
from agent_reach.runtime.dispatch import run_action
from agent_reach.runtime.result import BAD_INPUT, UPSTREAM_BROKEN, ReachError

TODAY = date(2026, 12, 18)


def _index_page(list_id):
    return (
        "<html><body><h1>&#x41D;&#x430; &#x436;&#x435;&#x459;&#x435;&#x43D;&#x438; &#x434;&#x430;&#x43D;</h1>"
        f'<a class="btn btn-primary" href="/ExchangeRateWebApp/ExchangeRate/Download?ExchangeRateListID={list_id}'
        '&amp;Format=csv" target="_blank">CSV</a></body></html>'
    )


FUTURE_PAGE = (
    "<html><body><p>&#x418;&#x437;&#x430;&#x431;&#x440;&#x430;&#x43B;&#x438; &#x441;&#x442;&#x435; "
    "&#x434;&#x430;&#x442;&#x443;&#x43C; &#x438;&#x437; &#x431;&#x443;&#x434;&#x443;&#x45B;&#x43D;&#x43E;&#x441;&#x442;&#x438;."
    "</p></body></html>"
)

MIDDLE_CSV = (
    "Бр курсне листе, Датум, Валута, Назив земље, Ознака, Важи за, Средњи\n"
    "242,18.12.2026,978,EMU,EUR,1,117.7860\n"
    "242,18.12.2026,756,Switzerland,CHF,1,126.6925\n"
    "242,18.12.2026,348,Hungary,HUF,100,32.1846\n"
    "242,18.12.2026,840,United States,USD,1,100.2345\n"
)

DEVIZE_CSV = (
    "Бр курсне листе, Датум, Валута, Назив земље, Ознака, Важи за, Куповни, Продајни\n"
    "242,18.12.2026,978,EMU,EUR,1,117.4326,118.1394\n"
    "242,18.12.2026,840,United States,USD,1,99.9338,100.5352\n"
)

WEEKEND_CSV = (
    "Бр курсне листе, Датум, Валута, Назив земље, Ознака, Важи за, Средњи\n"
    "237,11.12.2026,978,EMU,EUR,1,117.7042\n"
)

RESENJE_JSON = json.dumps({"rates": [
    {"code": "ATS", "date": "2026-12-18", "date_from": "2026-12-18", "number": 242, "parity": 1,
     "exchange_middle": 8.5598},
    {"code": "EUR", "date": "2026-12-18", "date_from": "2026-12-18", "number": 242, "parity": 1,
     "cash_buy": 116.9615, "cash_sell": 118.6105, "exchange_buy": 117.4326,
     "exchange_middle": 117.786, "exchange_sell": 118.1394},
    {"code": "HUF", "date": "2026-12-18", "date_from": "2026-12-18", "number": 242, "parity": 100,
     "exchange_buy": 32.088, "exchange_middle": 32.1846, "exchange_sell": 32.2812},
]})


def _nbs(pages=None):
    """Stub `_fetch` with NBS pages keyed by (list type, date) plus the CSV downloads."""
    pages = pages or {}
    csv_by_id = {"mid-id": MIDDLE_CSV, "dev-id": DEVIZE_CSV, "wk-id": WEEKEND_CSV}
    seen = []

    def fake(url, timeout):
        seen.append(url)
        if "IndexByDate" in url:
            kind = url.split("ExchangeRateListTypeID=")[1][:1]
            day = url.split("Date=")[1][:10]
            if (kind, day) in pages:
                return pages[(kind, day)]
            return _index_page({"3": "mid-id", "1": "dev-id"}.get(kind, "dev-id"))
        if "Download" in url:
            return csv_by_id[url.split("ExchangeRateListID=")[1].split("&")[0]]
        raise AssertionError(f"unexpected URL {url}")

    return seen, patch.object(kurs, "_fetch", side_effect=fake)


@pytest.fixture(autouse=True)
def fixed_today():
    with patch.object(kurs, "_today", return_value=TODAY):
        yield


# --- parsing ---


def test_parse_middle_csv():
    rows = kurs._parse_nbs_csv(MIDDLE_CSV)
    assert rows[0] == {"list_number": 242, "date": "2026-12-18", "numeric": "978", "country": "EMU",
                       "code": "EUR", "unit": 1, "middle": 117.786, "buy": None, "sell": None}
    assert rows[2]["unit"] == 100


def test_parse_devize_csv_has_buy_and_sell():
    eur = kurs._parse_nbs_csv(DEVIZE_CSV)[0]
    assert (eur["buy"], eur["sell"], eur["middle"]) == (117.4326, 118.1394, None)


def test_parse_csv_rejects_an_unknown_layout():
    with pytest.raises(ReachError) as exc:
        kurs._parse_nbs_csv("<html>error</html>")
    assert exc.value.code == UPSTREAM_BROKEN


@pytest.mark.parametrize(("value", "expected"), [
    (None, TODAY),
    ("danas", TODAY),
    ("today", TODAY),
    ("juče", date(2026, 12, 17)),
    ("juce", date(2026, 12, 17)),
    ("2026-12-13", date(2026, 12, 13)),
    ("13.12.2026", date(2026, 12, 13)),
    ("13.12.2026.", date(2026, 12, 13)),
])
def test_parse_date(value, expected):
    assert kurs._parse_date(value) == expected


@pytest.mark.parametrize("value", ["2026-12-19", "sutra", "32.12.2026", "12/13/2026"])
def test_parse_date_rejects_future_and_unknown(value):
    with pytest.raises(ReachError) as exc:
        kurs._parse_date(value)
    assert exc.value.code == BAD_INPUT


@pytest.mark.parametrize(("value", "expected"), [
    ("100", 100.0), ("100,5", 100.5), ("1.000,50", 1000.5), ("1,000.50", 1000.5), ("2500.75", 2500.75),
])
def test_parse_amount(value, expected):
    assert kurs._parse_amount(value) == expected


@pytest.mark.parametrize("value", ["", "abc", "-5", "0"])
def test_parse_amount_rejects_bad_values(value):
    with pytest.raises(ReachError) as exc:
        kurs._parse_amount(value)
    assert exc.value.code == BAD_INPUT


@pytest.mark.parametrize(("value", "expected"), [
    ("eur", "EUR"), ("EUR", "EUR"), ("evra", "EUR"), ("evro", "EUR"), ("евра", "EUR"),
    ("dinara", "RSD"), ("rsd", "RSD"), ("dolara", "USD"), ("franaka", "CHF"),
])
def test_currency_aliases(value, expected):
    assert kurs._currency(value) == expected


# --- rates (NBS) ---


def test_rates_middle_for_requested_currencies_in_requested_order():
    seen, stub = _nbs()
    with stub:
        items = KursChannel()._rates(currency="usd, eur", timeout=10)
    assert [i["raw"]["code"] for i in items] == ["USD", "EUR"]
    eur = items[1]
    assert eur["title"] == "1 EUR = 117.7860 RSD (srednji kurs, 2026-12-18)"
    assert eur["raw"]["source"] == "nbs"
    assert eur["raw"]["kind"] == "srednji"
    assert eur["raw"]["requested_date"] == "2026-12-18"
    assert "IndexByDate" in eur["url"] and "Date=18.12.2026" in eur["url"]
    assert len(seen) == 2  # the page, then its CSV


def test_rates_all_currencies_and_units():
    _, stub = _nbs()
    with stub:
        items = KursChannel()._rates(timeout=10)
    assert [i["raw"]["code"] for i in items] == ["EUR", "CHF", "HUF", "USD"]
    assert items[2]["title"] == "100 HUF = 32.1846 RSD (srednji kurs, 2026-12-18)"


def test_rates_devize_has_buying_and_selling():
    seen, stub = _nbs()
    with stub:
        items = KursChannel()._rates(currency="EUR", kind="devize", timeout=10)
    assert items[0]["title"] == "1 EUR: kupovni 117.4326, prodajni 118.1394 RSD (devize, 2026-12-18)"
    assert "ExchangeRateListTypeID=1" in seen[0]


def test_rates_on_a_weekend_report_the_list_date():
    _, stub = _nbs({("3", "13.12.2026"): _index_page("wk-id")})
    with stub:
        items = KursChannel()._rates(currency="EUR", date="2026-12-13", timeout=10)
    assert items[0]["raw"]["date"] == "2026-12-11"
    assert items[0]["raw"]["requested_date"] == "2026-12-13"
    assert items[0]["raw"]["list_number"] == 237


def test_rates_unknown_currency_is_bad_input():
    _, stub = _nbs()
    with stub:
        with pytest.raises(ReachError) as exc:
            KursChannel()._rates(currency="XYZ", timeout=10)
    assert exc.value.code == BAD_INPUT
    assert "EUR" in exc.value.message


def test_rates_bad_kind_is_rejected_before_the_network():
    seen, stub = _nbs()
    with stub:
        with pytest.raises(ReachError) as exc:
            KursChannel()._rates(kind="crni", timeout=10)
    assert exc.value.code == BAD_INPUT
    assert seen == []


def test_nbs_future_page_is_bad_input_and_missing_link_is_upstream_broken():
    _, stub = _nbs({("3", "18.12.2026"): FUTURE_PAGE})
    with stub:
        with pytest.raises(ReachError) as exc:
            KursChannel()._rates(timeout=10)
    assert exc.value.code == BAD_INPUT
    _, stub = _nbs({("3", "18.12.2026"): "<html>maintenance</html>"})
    with stub:
        with pytest.raises(ReachError) as exc:
            KursChannel()._rates(timeout=10)
    assert exc.value.code == UPSTREAM_BROKEN


# --- rates (kurs.resenje.org fallback) ---


def test_resenje_rates_skip_retired_currencies():
    with patch.object(kurs, "_fetch", return_value=RESENJE_JSON) as fetch:
        items = KursChannel()._rates_resenje(timeout=10)
    assert fetch.call_args.args[0] == "https://kurs.resenje.org/api/v1/rates/2026-12-18"
    assert [i["raw"]["code"] for i in items] == ["EUR", "HUF"]
    assert items[0]["raw"]["source"] == "kurs-resenje"
    assert items[0]["raw"]["middle"] == 117.786


def test_resenje_rates_cash():
    with patch.object(kurs, "_fetch", return_value=RESENJE_JSON):
        items = KursChannel()._rates_resenje(currency="EUR", kind="efektiva", timeout=10)
    assert items[0]["title"] == "1 EUR: kupovni 116.9615, prodajni 118.6105 RSD (efektiva, 2026-12-18)"


def test_dispatcher_falls_back_to_resenje_when_nbs_is_down():
    def fake(url, timeout):
        if "nbs.rs" in url:
            raise ReachError(UPSTREAM_BROKEN, "HTTP 503")
        return RESENJE_JSON

    with patch.object(kurs, "_fetch", side_effect=fake):
        out = run_action(KursChannel(), "rates", {"currency": "EUR"})
    assert out["ok"] is True
    assert out["backend"] == "kurs-resenje"


# --- convert ---


def test_convert_to_dinars_by_default():
    _, stub = _nbs()
    with stub:
        item = KursChannel()._convert(amount="100", currency="evra", timeout=10)[0]
    assert item["title"] == "100 EUR = 11778.60 RSD (srednji kurs NBS, 2026-12-18)"
    assert item["raw"]["result"] == 11778.6
    assert item["raw"]["rate"] == 117.786


def test_convert_from_dinars_and_between_currencies():
    _, stub = _nbs()
    with stub:
        back = KursChannel()._convert(amount="11.778,60", currency="RSD", to="EUR", timeout=10)[0]
        cross = KursChannel()._convert(amount="100", currency="EUR", to="USD", timeout=10)[0]
        huf = KursChannel()._convert(amount="1000", currency="HUF", timeout=10)[0]
    assert back["raw"]["result"] == 100.0
    assert cross["raw"]["result"] == round(100 * 117.786 / 100.2345, 4)
    assert huf["raw"]["result"] == 321.846


def test_convert_same_currency_is_bad_input():
    _, stub = _nbs()
    with stub:
        with pytest.raises(ReachError) as exc:
            KursChannel()._convert(amount="5", currency="EUR", to="evra", timeout=10)
    assert exc.value.code == BAD_INPUT


def test_convert_via_dispatcher():
    _, stub = _nbs()
    with stub:
        out = run_action(KursChannel(), "convert", {"amount": "250", "currency": "EUR"})
    assert out["ok"] is True
    assert out["backend"] == "nbs"
    assert out["items"][0]["raw"]["result"] == 29446.5


def test_can_handle_is_false():
    assert KursChannel().can_handle("https://webappcenter.nbs.rs/ExchangeRateWebApp/") is False
