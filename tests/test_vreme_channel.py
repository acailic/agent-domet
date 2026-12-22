# -*- coding: utf-8 -*-
"""Dedicated tests for the ``vreme`` channel (weather, air quality, warnings).

Fixtures copy the shapes of the live responses from 2026-12-18: Open-Meteo
geocoding, forecast and air quality, and the Meteoalarm Serbia feed (one alert
carries an ``info`` block per language: en-GB, sr, sr-Latn). ``_fetch`` is
stubbed per URL.
"""

import json
from datetime import datetime, timezone
from unittest.mock import patch

import pytest

from agent_reach.channels import vreme
from agent_reach.channels.vreme import VremeChannel
from agent_reach.runtime.dispatch import run_action
from agent_reach.runtime.result import BAD_INPUT, NOT_FOUND, UPSTREAM_BROKEN, ReachError

NOW = datetime(2026, 12, 18, 11, 0, tzinfo=timezone.utc)

GEO_KRAGUJEVAC = json.dumps({"results": [{
    "id": 789128, "name": "Kragujevac", "latitude": 44.01667, "longitude": 20.91667,
    "feature_code": "PPLA2", "country_code": "RS", "country": "Србија", "admin2": "Šumadija",
    "admin3": "Opština Kragujevac", "timezone": "Europe/Belgrade", "population": 147473,
}]})
GEO_EMPTY = json.dumps({"generationtime_ms": 0.2})
GEO_SARAJEVO = json.dumps({"results": [{
    "id": 3191281, "name": "Sarajevo", "latitude": 43.84864, "longitude": 18.35644,
    "country_code": "BA", "country": "Bosna i Hercegovina", "timezone": "Europe/Sarajevo",
}]})

FORECAST = json.dumps({
    "latitude": 44.00152, "longitude": 20.860605, "timezone": "Europe/Belgrade",
    "current": {"time": "2026-12-18T11:15", "temperature_2m": 9.2, "apparent_temperature": 7.0,
                "relative_humidity_2m": 70, "precipitation": 0.0, "weather_code": 0,
                "wind_speed_10m": 5.2, "wind_gusts_10m": 10.4},
    "daily": {"time": ["2026-12-18", "2026-12-19"], "weather_code": [45, 61],
              "temperature_2m_max": [12.2, 14.1], "temperature_2m_min": [0.3, 1.7],
              "precipitation_sum": [0.0, 3.4], "precipitation_probability_max": [0, 70],
              "wind_speed_10m_max": [5.6, 7.9], "wind_gusts_10m_max": [10.8, 15.1],
              "sunrise": ["2026-12-18T07:06", "2026-12-19T07:06"],
              "sunset": ["2026-12-18T16:00", "2026-12-19T16:00"]},
})

AIR = json.dumps({
    "latitude": 44.8, "longitude": 20.5,
    "current": {"time": "2026-12-18T11:00", "european_aqi": 79, "pm2_5": 87.2, "pm10": 91.1,
                "nitrogen_dioxide": 28.9, "ozone": 17.0, "sulphur_dioxide": 58.1},
    "hourly": {"time": ["2026-12-18T11:00", "2026-12-18T12:00", "2026-12-19T10:00",
                        "2026-12-19T11:00", "2026-12-19T12:00"],
               "european_aqi": [79, 74, 95, 61, 40]},
})


def _info(lang, area, code, level, kind, onset, expires, headline, description):
    return {
        "language": lang, "area": [{"areaDesc": area, "geocode": [{"value": code, "valueName": "EMMA_ID"}]}],
        "onset": onset, "expires": expires, "effective": onset, "headline": headline,
        "description": description, "event": headline, "severity": "Moderate",
        "parameter": [{"value": level, "valueName": "awareness_level"},
                      {"value": kind, "valueName": "awareness_type"}],
        "web": "https://www.meteoalarm.rs/latin/meteo_alarm.php",
    }


def _alert(area, code, level, kind, onset, expires, headline, description, *, sent, msg="Alert"):
    return {"alert": {"msgType": msg, "sent": sent, "status": "Actual", "info": [
        _info("en-GB", area + " (en)", code, level, kind, onset, expires, "EN " + headline, "EN"),
        _info("sr-Latn", area, code, level, kind, onset, expires, headline, description),
    ]}}


WARNINGS = json.dumps({"warnings": [
    _alert("Jugozapadna Srbija", "RS006", "2; yellow; Moderate", "4; fog",
           "2026-12-18T00:00:00+01:00", "2026-12-18T23:59:59+01:00",
           "Magla Jugozapadna Srbija Umeren nivo", "MAGLA - Horizontalna vidljivost manja od 200m",
           sent="2026-12-17T08:00:00+01:00"),
    _alert("Banat", "RS001", "2; yellow; Moderate", "1; wind",
           "2026-12-19T00:00:00+01:00", "2026-12-19T23:59:59+01:00",
           "Vetar Banat Umeren nivo", "Udari vetra ≥ 17 m/s (≥60km/h)",
           sent="2026-12-17T08:00:00+01:00"),
    # An update for the same area, kind and day supersedes the earlier alert.
    _alert("Banat", "RS001", "3; orange; Severe", "1; wind",
           "2026-12-19T00:00:00+01:00", "2026-12-19T23:59:59+01:00",
           "Vetar Banat Visok nivo", "Udari vetra ≥ 25 m/s",
           sent="2026-12-18T08:00:00+01:00", msg="Update"),
    _alert("Bačka", "RS002", "1; green; Minor", "1; wind",
           "2026-12-19T00:00:00+01:00", "2026-12-19T23:59:59+01:00",
           "Vetar Bačka Neznatan nivo", "Nema posebnog upozorenja",
           sent="2026-12-17T08:00:00+01:00"),
    _alert("Šumadija", "RS010", "2; yellow; Moderate", "2; snow-ice",
           "2026-12-16T00:00:00+01:00", "2026-12-16T23:59:59+01:00",
           "Sneg Šumadija Umeren nivo", "Expired", sent="2026-12-15T08:00:00+01:00"),
    _alert("Beograd", "RS003", "2; yellow; Moderate", "4; fog",
           "2026-12-20T00:00:00+01:00", "2026-12-20T23:59:59+01:00",
           "Magla Beograd Umeren nivo", "MAGLA", sent="2026-12-18T08:00:00+01:00"),
]})


def _stub(responses):
    """Stub `_fetch`: the first matching URL fragment answers; record every URL."""
    seen = []

    def fake(url, timeout):
        seen.append(url)
        for fragment, body in responses:
            if fragment in url:
                if isinstance(body, Exception):
                    raise body
                return body
        raise AssertionError(f"unexpected URL {url}")

    return seen, patch.object(vreme, "_fetch", side_effect=fake)


@pytest.fixture(autouse=True)
def fixed_now():
    with patch.object(vreme, "_now", return_value=NOW):
        yield


# --- place lookup ---


def test_place_is_geocoded_in_serbia_first():
    seen, stub = _stub([("geocoding-api", GEO_KRAGUJEVAC)])
    with stub:
        place = vreme._place("Kragujevac", 10)
    assert place["name"] == "Kragujevac"
    assert "countryCode=RS" in seen[0] and "language=sr" in seen[0]


def test_cyrillic_place_is_transliterated_before_lookup():
    seen, stub = _stub([("geocoding-api", GEO_KRAGUJEVAC)])
    with stub:
        vreme._place("Крагујевац", 10)
    assert "name=Kragujevac" in seen[0]


def test_place_outside_serbia_falls_back_to_a_worldwide_lookup():
    seen, stub = _stub([("countryCode=RS", GEO_EMPTY), ("geocoding-api", GEO_SARAJEVO)])
    with stub:
        place = vreme._place("Sarajevo", 10)
    assert place["country_code"] == "BA"
    assert len(seen) == 2 and "countryCode" not in seen[1]


def test_unknown_place_is_not_found():
    _, stub = _stub([("geocoding-api", GEO_EMPTY)])
    with stub:
        with pytest.raises(ReachError) as exc:
            vreme._place("Xyzzyville", 10)
    assert exc.value.code == NOT_FOUND


def test_coordinates_skip_geocoding():
    seen, stub = _stub([])
    with stub:
        place = vreme._place("44.8, 20.46", 10)
    assert (place["latitude"], place["longitude"]) == (44.8, 20.46)
    assert seen == []


@pytest.mark.parametrize("value", ["", "   ", "95.0, 20.0", "44.8, 200"])
def test_bad_place_is_bad_input(value):
    with pytest.raises(ReachError) as exc:
        vreme._place(value, 10)
    assert exc.value.code == BAD_INPUT


# --- forecast ---


def test_forecast_current_then_one_item_per_day():
    seen, stub = _stub([("geocoding-api", GEO_KRAGUJEVAC), ("api.open-meteo.com/v1/forecast", FORECAST)])
    with stub:
        items = VremeChannel()._forecast(place="Kragujevac", days=2, timeout=10)
    assert [i["raw"]["kind"] for i in items] == ["current", "day", "day"]
    assert items[0]["title"] == "Kragujevac, sada: 9.2 °C (oseća se kao 7.0 °C), vedro, vetar 5 km/h"
    assert items[2]["title"] == ("Kragujevac, 2026-12-19: slaba kiša, 1.7 do 14.1 °C, "
                                 "padavine 3.4 mm (70%)")
    assert items[1]["raw"]["weather"] == "magla"
    assert items[1]["raw"]["sunrise"] == "2026-12-18T07:06"
    assert items[0]["raw"]["attribution"].startswith("Weather data by Open-Meteo.com")
    assert "forecast_days=2" in seen[1] and "timezone=Europe%2FBelgrade" in seen[1]


@pytest.mark.parametrize("days", [0, 17])
def test_forecast_days_out_of_range(days):
    with pytest.raises(ReachError) as exc:
        VremeChannel()._forecast(place="Kragujevac", days=days, timeout=10)
    assert exc.value.code == BAD_INPUT


def test_forecast_upstream_error_reason_is_reported():
    error = ReachError(UPSTREAM_BROKEN, "HTTP 400: Latitude must be in range")
    _, stub = _stub([("geocoding-api", GEO_KRAGUJEVAC), ("api.open-meteo.com", error)])
    with stub:
        with pytest.raises(ReachError) as exc:
            VremeChannel()._forecast(place="Kragujevac", timeout=10)
    assert exc.value.code == UPSTREAM_BROKEN


def test_forecast_without_daily_data_is_upstream_broken():
    _, stub = _stub([("geocoding-api", GEO_KRAGUJEVAC), ("api.open-meteo.com", json.dumps({"x": 1}))])
    with stub:
        with pytest.raises(ReachError) as exc:
            VremeChannel()._forecast(place="Kragujevac", timeout=10)
    assert exc.value.code == UPSTREAM_BROKEN


# --- air quality ---


def test_air_quality_current_with_band_and_24h_peak():
    _, stub = _stub([("geocoding-api", GEO_KRAGUJEVAC), ("air-quality-api", AIR)])
    with stub:
        items = VremeChannel()._air(place="Kragujevac", timeout=10)
    assert len(items) == 1
    item = items[0]
    assert item["title"] == "Kragujevac, kvalitet vazduha: loš (EAQI 79), PM2.5 87.2 µg/m³, PM10 91.1 µg/m³"
    assert item["raw"]["band"] == "los"
    assert item["raw"]["next_24h_max_aqi"] == 95  # 2026-12-19T10:00 is inside the 24 hours
    assert item["raw"]["pm2_5"] == 87.2


@pytest.mark.parametrize(("aqi", "band"), [
    (0, "dobar"), (19, "dobar"), (20, "prihvatljiv"), (45, "umeren"), (60, "los"),
    (85, "veoma_los"), (100, "izuzetno_los"), (140, "izuzetno_los"),
])
def test_eaqi_bands(aqi, band):
    assert vreme._eaqi_band(aqi)[0] == band


# --- warnings ---


def test_warnings_active_yellow_or_higher_latest_update_wins():
    seen, stub = _stub([("meteoalarm", WARNINGS)])
    with stub:
        items = VremeChannel()._warnings(timeout=10)
    assert seen == ["https://feeds.meteoalarm.org/api/v1/warnings/feeds-serbia"]
    titles = [i["title"] for i in items]
    assert titles == [
        "Žuto upozorenje: magla, Jugozapadna Srbija, 2026-12-18",
        "Narandžasto upozorenje: vetar, Banat, 2026-12-19",
        "Žuto upozorenje: magla, Beograd, 2026-12-20",
    ]
    banat = items[1]
    assert banat["text"] == "Udari vetra ≥ 25 m/s"
    assert banat["raw"]["level"] == 3 and banat["raw"]["color"] == "orange"
    assert banat["raw"]["area_code"] == "RS001"
    assert banat["url"] == "https://www.meteoalarm.rs/latin/meteo_alarm.php"


def test_warnings_region_filter_folds_diacritics():
    _, stub = _stub([("meteoalarm", WARNINGS)])
    with stub:
        items = VremeChannel()._warnings(region="jugozapadna srbija", timeout=10)
        items_all = VremeChannel()._warnings(region="backa", level="1", timeout=10)
    assert [i["raw"]["area"] for i in items] == ["Jugozapadna Srbija"]
    assert [i["raw"]["area"] for i in items_all] == ["Bačka"]


def test_warnings_day_filter_and_level_names():
    _, stub = _stub([("meteoalarm", WARNINGS)])
    with stub:
        tomorrow = VremeChannel()._warnings(day="sutra", timeout=10)
        orange = VremeChannel()._warnings(level="narandzasto", timeout=10)
    assert [i["raw"]["area"] for i in tomorrow] == ["Banat"]
    assert [i["raw"]["area"] for i in orange] == ["Banat"]


def test_warnings_none_active_is_not_found():
    _, stub = _stub([("meteoalarm", WARNINGS)])
    with stub:
        with pytest.raises(ReachError) as exc:
            VremeChannel()._warnings(level="crveno", timeout=10)
    assert exc.value.code == NOT_FOUND


@pytest.mark.parametrize(("params", "word"), [
    ({"region": "Vojvodina"}, "Banat"),
    ({"level": "ljubicasto"}, "level"),
    ({"day": "2026-13-01"}, "day"),
])
def test_warnings_bad_filters_are_rejected_before_the_network(params, word):
    seen, stub = _stub([("meteoalarm", WARNINGS)])
    with stub:
        with pytest.raises(ReachError) as exc:
            VremeChannel()._warnings(timeout=10, **params)
    assert exc.value.code == BAD_INPUT
    assert word in exc.value.message
    assert seen == []


def test_warnings_unexpected_payload_is_upstream_broken():
    _, stub = _stub([("meteoalarm", "<html>maintenance</html>")])
    with stub:
        with pytest.raises(ReachError) as exc:
            VremeChannel()._warnings(timeout=10)
    assert exc.value.code == UPSTREAM_BROKEN


# --- dispatcher ---


def test_forecast_via_dispatcher():
    _, stub = _stub([("geocoding-api", GEO_KRAGUJEVAC), ("api.open-meteo.com/v1/forecast", FORECAST)])
    with stub:
        out = run_action(VremeChannel(), "forecast", {"place": "Kragujevac", "days": "2"})
    assert out["ok"] is True
    assert out["backend"] == "open-meteo"
    assert len(out["items"]) == 3


def test_forecast_missing_place_via_dispatcher():
    out = run_action(VremeChannel(), "forecast", {})
    assert out["ok"] is False
    assert out["error"]["code"] == BAD_INPUT


def test_can_handle_is_false():
    assert VremeChannel().can_handle("https://www.meteoalarm.rs/latin/meteo_alarm.php") is False
