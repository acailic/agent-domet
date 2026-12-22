# -*- coding: utf-8 -*-
"""cene: price comparison across Serbian shops, every source stubbed."""


import pytest

from agent_reach.channels import cene
from agent_reach.channels.cene import CeneChannel
from agent_reach.runtime.dispatch import run_action
from agent_reach.runtime.result import BAD_INPUT, NOT_FOUND, ReachError, make_item


def _kliklak_page(*products):
    items = ",".join(
        '{"item_id":%s,"item_name":"%s","item_category":"%s","item_brand":"N\\/A",'
        '"item_list_name":"q","price":%s,"quantity":1,"position":%d}' % (pid, name, cat, price, n)
        for n, (pid, name, cat, price) in enumerate(products, 1))
    links = "".join(
        f'<a class="product__add-to-cart btn" href="https://www.kliklak.rs/x/{pid}-slug" '
        f'data-cart-add="[{{&quot;product_id&quot;:{pid},&quot;qty&quot;:1}}]">+</a>'
        for pid, *_ in products)
    return ("<html>" + links + "<script>\twindow.dataLayer = window.dataLayer || [];\n"
            '\twindow.dataLayer.push({"event":"view_item_list","ecommerce":{"item_list_id":'
            '"search","items":[' + items + ']}});\n</script>'
            '<script>window.MPEvent.push({"event":"search","search_count":3});</script></html>')


KLIKLAK = _kliklak_page(
    (11, "Apple iPhone 15 128GB - Black ( MTP03 )", "Mobilni Telefoni", 94599),
    (12, "Apple iphone 15 128gb blue mobilni telefon", "Mobilni Telefoni", 89699),
    (13, "Futrola silikon za iphone 15 128gb crna ( F1 )", "Maske, futrole i torbice", 679),
    (14, "Samsung Galaxy S24", "Mobilni Telefoni", 99999),
)

EXA_GIGATRON = """Title: APPLE iPhone 15 6/128GB Black MTP03SX/A
URL: https://gigatron.rs/proizvod/apple-iphone-15-6-128gb-black-mtp03sx-a-195949036033
Text: # APPLE iPhone 15 6/128GB Black
## Pricing & Reviews Price: 94999 RSD. Availability: In stock. Rated 5 from 40 reviews.

Title: Mobilni telefoni | Gigatron
URL: https://gigatron.rs/mobilni-telefoni-tableti-i-oprema/mobilni-telefoni
Text: APPLE iPhone 15 128GB 99.999,00 RSD

Title: iPhone 15 128GB on another site
URL: https://example.com/proizvod/iphone-15-128gb
Text: Price: 1 RSD.

Title: iPhone 15 128GB spoofed host
URL: https://gigatron.rs@evil.test/proizvod/iphone-15-128gb
Text: Price: 2 RSD.

Title: iPhone 15 128GB lookalike
URL: https://gigatron.rs.evil.test/proizvod/iphone-15-128gb
Text: Price: 3 RSD.

Title: iPhone 15 128GB broken port
URL: https://gigatron.rs:99999/proizvod/iphone-15-128gb
Text: Price: 4 RSD.
"""

EXA_TEHNOMANIJA = """Title: Apple iPhone 15 128GB Blue | Tehnomanija
URL: https://www.tehnomanija.rs/telefoni/mobilni-telefoni/apple-iphone-15-128gb-blue-1198790
Text: # Apple iPhone 15 128GB Blue  -15%  Cena za online poručivanje 135.999,00 RSD  Redovna MP cena 159.999,00 RSD

Title: iPhone 15 - Tehnomanija
URL: https://www.tehnomanija.rs/pages/iphone-15-1234567
Text: landing page
"""

KP_ADS = [
    make_item(title="iPhone 15 128gb", url="https://www.kupujemprodajem.com/oglas/1",
              text="415 EUR | Nekorišćeno (polovno)", raw={"id": 1, "price": "415 EUR",
                                                           "condition": "Nekorišćeno (polovno)"}),
    make_item(title="iPhone 15 128GB crni", url="https://www.kupujemprodajem.com/oglas/2",
              text="39900 RSD", raw={"id": 2, "price": "39900 RSD",
                                     "condition": "Korišćeno (polovno)"}),
]


@pytest.fixture
def shops(monkeypatch):
    from agent_reach.channels import web
    from agent_reach.channels.kupujemprodajem import KupujemProdajemChannel

    calls = {"get": [], "exa": [], "kp": 0}

    def get(url, timeout, site):
        calls["get"].append(url)
        return KLIKLAK

    def exa(tool, arguments, timeout):
        calls["exa"].append(arguments["query"])
        return EXA_GIGATRON if "gigatron" in arguments["query"] else EXA_TEHNOMANIJA

    def kp(self, *, query, limit, page, timeout):
        calls["kp"] += 1
        return [dict(ad, raw=dict(ad["raw"])) for ad in KP_ADS]

    monkeypatch.setattr(cene, "_get", get)
    monkeypatch.setattr(cene, "_kliklak_turn", lambda: None)
    monkeypatch.setattr(cene, "_eur_rate", lambda timeout: 117.79)
    monkeypatch.setattr(web, "_exa_call", exa)
    monkeypatch.setattr(KupujemProdajemChannel, "_search", kp)
    return calls


def _run(**params):
    return run_action(CeneChannel(), "search", params)


def test_all_shops_merged_cheapest_first(shops):
    out = _run(query="iphone 15 128gb", limit=10)
    assert out["ok"] is True and "warnings" not in out["meta"]
    assert [(i["raw"]["source"], i["raw"]["price_rsd"]) for i in out["items"]] == [
        ("kupujemprodajem", 39900.0), ("kupujemprodajem", 48883),
        ("kliklak", 89699.0), ("kliklak", 94599.0), ("gigatron", 94999.0),
        ("tehnomanija", 135999.0)]
    eur = out["items"][1]
    assert eur["raw"]["currency"] == "EUR" and eur["raw"]["eur_rate"] == 117.79
    assert eur["text"].startswith("≈ 48.883 RSD (po srednjem kursu NBS)")
    kliklak = out["items"][2]
    assert kliklak["url"] == "https://www.kliklak.rs/x/12-slug"
    assert kliklak["text"] == "89.699 RSD · Kliklak · Mobilni Telefoni"
    assert out["items"][3]["title"] == "Apple iPhone 15 128GB - Black"
    assert out["items"][3]["raw"]["sku"] == "MTP03"
    gigatron = out["items"][4]
    assert gigatron["raw"]["price_from"] == "search-index"
    assert gigatron["raw"]["availability"] == "In stock"
    assert "proverite na sajtu" in gigatron["text"]
    assert out["items"][5]["title"] == "Apple iPhone 15 128GB Blue"
    assert shops["get"] == ["https://www.kliklak.rs/catalog?q=iphone%2015%20128gb"
                            "&sort_by=price_desc"]
    assert shops["exa"] == ["iphone 15 128gb site:gigatron.rs",
                            "iphone 15 128gb site:tehnomanija.rs"]


def test_accessories_only_when_asked(shops):
    phones = _run(query="iphone 15 128gb", source="kliklak")["items"]
    assert all("Futrola" not in i["title"] for i in phones)
    cases = _run(query="futrola iphone 15", source="kliklak")["items"]
    assert [i["raw"]["price_rsd"] for i in cases] == [679.0]


def test_source_filter_and_relevance_order(shops):
    out = _run(query="iphone 15 128gb", source="Gigatron, kliklak", sort="relevantnost")
    assert [i["raw"]["source"] for i in out["items"]] == ["gigatron", "kliklak", "kliklak"]
    assert shops["kp"] == 0 and len(shops["exa"]) == 1
    assert _run(query="iphone", source="eponuda")["error"]["code"] == BAD_INPUT
    assert _run(query="iphone", sort="ocena")["error"]["code"] == BAD_INPUT
    assert _run(query="   ")["error"]["code"] == BAD_INPUT


def test_a_failed_shop_becomes_a_warning(shops, monkeypatch):
    def blocked(url, timeout, site):
        raise ReachError("PLATFORM_BLOCKED", "Kliklak refused the request (HTTP 403)")

    monkeypatch.setattr(cene, "_get", blocked)
    out = _run(query="iphone 15 128gb")
    assert out["ok"] is True
    assert out["meta"]["warnings"] == [
        "Kliklak did not answer: PLATFORM_BLOCKED Kliklak refused the request (HTTP 403)"]
    assert "kliklak" not in {i["raw"]["source"] for i in out["items"]}


def test_every_shop_failing_fails_the_search(shops, monkeypatch):
    def down(*args, **kwargs):
        raise ReachError("TIMEOUT", "no answer")

    monkeypatch.setattr(cene, "_get", down)
    out = _run(query="iphone 15", source="kliklak")
    assert out["ok"] is False and out["error"]["code"] == "TIMEOUT"


def test_nothing_matching_is_not_found(shops):
    out = _run(query="playstation 5", source="kliklak,gigatron")
    assert out["ok"] is False and out["error"]["code"] == NOT_FOUND


def test_kliklak_layout_change_is_reported():
    with pytest.raises(ReachError) as broken:
        cene.parse_kliklak("<html>no products</html>")
    assert broken.value.code == "UPSTREAM_BROKEN"


def test_prices_parse_serbian_and_plain_formats():
    assert [cene._rsd(v) for v in ("135.999,00", "94999", "1.299", "1 299")] == [
        135999.0, 94999.0, 1299.0, 1299.0]
    assert cene._money(89699.0) == "89.699 RSD" and cene._money(None) == "cena nije poznata"


def test_kliklak_crawl_delay_is_kept_between_processes(monkeypatch):
    slept = []
    monkeypatch.setattr(cene.time, "sleep", slept.append)
    clock = iter([1000.0, 1000.0, 1002.0, 1002.0])
    monkeypatch.setattr(cene.time, "time", lambda: next(clock))
    cene._kliklak_turn()
    cene._kliklak_turn()
    assert slept == [pytest.approx(3.0)]


def test_condition_filter(shops):
    new = _run(query="iphone 15 128gb", stanje="novo")["items"]
    assert [i["raw"]["price_rsd"] for i in new][:2] == [48883, 89699.0]
    used = _run(query="iphone 15 128gb", stanje="polovno")
    assert [i["raw"]["price_rsd"] for i in used["items"]] == [39900.0]
    assert shops["get"].count("https://www.kliklak.rs/catalog?q=iphone%2015%20128gb"
                              "&sort_by=price_desc") == 1
    assert _run(query="iphone", stanje="ok")["error"]["code"] == BAD_INPUT


def test_only_real_shop_hosts_are_kept(shops):
    out = _run(query="iphone 15 128gb", source="gigatron")
    assert [i["url"] for i in out["items"]] == [
        "https://gigatron.rs/proizvod/apple-iphone-15-6-128gb-black-mtp03sx-a-195949036033"]


def test_kliklak_links_off_the_site_are_dropped():
    page = _kliklak_page((21, "Apple iPhone 15", "Mobilni Telefoni", 1)).replace(
        "https://www.kliklak.rs/x/21-slug", "https://www.kliklak.rs.evil.test/x")
    assert cene.parse_kliklak(page)[0]["url"] is None
