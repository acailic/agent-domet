# -*- coding: utf-8 -*-
"""Weather for Serbia — forecast, air quality and official weather warnings.

Backends (all public JSON, no keys; checked 2026-12-18):
- Open-Meteo geocoding (``geocoding-api.open-meteo.com/v1/search``), searched in
  Serbia first with ``language=sr``; a Cyrillic place name is transliterated first
  because the Cyrillic lookup ranks badly ("Ниш" finds Niška Banja).
- Open-Meteo forecast (``api.open-meteo.com/v1/forecast``) and air quality
  (``air-quality-api.open-meteo.com/v1/air-quality``, European AQI). The free API is
  for non-commercial use only (under 10,000 calls a day) and its data is CC BY 4.0:
  every item carries ``raw.attribution``. robots.txt allows everything.
- Meteoalarm (``feeds.meteoalarm.org/api/v1/warnings/feeds-serbia``): the warnings of
  RHMZ Srbije for its eleven forecast regions, one ``info`` block per language
  (en-GB, sr, sr-Latn). robots.txt bans nothing.
"""

import json
import re
import unicodedata
from datetime import date as date_cls
from datetime import datetime, timedelta, timezone, tzinfo
from typing import Dict, List, Optional
from urllib.parse import urlencode

import requests

from agent_reach.runtime.result import (
    BAD_INPUT,
    NOT_FOUND,
    RATE_LIMITED,
    TIMEOUT,
    UPSTREAM_BROKEN,
    ReachError,
    make_item,
)
from agent_reach.utils.text import cyrillic_to_latin

from .base import Action, Channel, Param

_GEOCODE = "https://geocoding-api.open-meteo.com/v1/search"
_FORECAST = "https://api.open-meteo.com/v1/forecast"
_AIR = "https://air-quality-api.open-meteo.com/v1/air-quality"
_WARNINGS = "https://feeds.meteoalarm.org/api/v1/warnings/feeds-serbia"
_WARNINGS_PAGE = "https://www.meteoalarm.rs/latin/meteo_alarm.php"
_UA = "Mozilla/5.0 (compatible; agent-reach)"
_MAX_BYTES = 8 * 1024 * 1024
_ATTRIBUTION = "Weather data by Open-Meteo.com (CC BY 4.0)"
_MAX_DAYS = 16

#: WMO weather interpretation codes, as Open-Meteo documents them.
_WEATHER: Dict[object, str] = {
    0: "vedro", 1: "pretežno vedro", 2: "delimično oblačno", 3: "oblačno",
    45: "magla", 48: "magla sa injem",
    51: "slaba rosulja", 53: "umerena rosulja", 55: "jaka rosulja",
    56: "slaba ledena rosulja", 57: "jaka ledena rosulja",
    61: "slaba kiša", 63: "umerena kiša", 65: "jaka kiša",
    66: "slaba ledena kiša", 67: "jaka ledena kiša",
    71: "slab sneg", 73: "umeren sneg", 75: "jak sneg", 77: "snežna zrna",
    80: "slabi pljuskovi", 81: "umereni pljuskovi", 82: "jaki pljuskovi",
    85: "slabi snežni pljuskovi", 86: "jaki snežni pljuskovi",
    95: "grmljavina", 96: "grmljavina sa slabim gradom", 99: "grmljavina sa jakim gradom",
}
#: European AQI bands: upper bound (exclusive) → (key, label).
_EAQI_BANDS = (
    (20, ("dobar", "dobar")), (40, ("prihvatljiv", "prihvatljiv")), (60, ("umeren", "umeren")),
    (80, ("los", "loš")), (100, ("veoma_los", "veoma loš")),
)
#: Meteoalarm regions of Serbia (RHMZ), in feed code order.
_REGIONS = ("Banat", "Bačka", "Beograd", "Istočna Srbija", "Jugoistočna Srbija",
            "Jugozapadna Srbija", "Kosovo i Metohija", "Pomoravlje", "Srem", "Šumadija",
            "Zapadna Srbija")
_LEVELS = {1: ("green", "Zeleno"), 2: ("yellow", "Žuto"), 3: ("orange", "Narandžasto"),
           4: ("red", "Crveno")}
_LEVEL_NAMES = {
    "1": 1, "zeleno": 1, "green": 1,
    "2": 2, "zuto": 2, "yellow": 2,
    "3": 3, "narandzasto": 3, "orange": 3,
    "4": 4, "crveno": 4, "red": 4,
}
_HAZARDS = {
    "wind": "vetar", "snow-ice": "sneg i led", "thunderstorm": "grmljavina", "fog": "magla",
    "high-temperature": "visoka temperatura", "low-temperature": "niska temperatura",
    "coastalevent": "obalni talasi", "forest-fire": "šumski požar", "avalanches": "lavine",
    "rain": "kiša", "flooding": "poplave", "rain-flood": "kiša i poplave",
}
_COORDS_RE = re.compile(r"^\s*(-?\d+(?:\.\d+)?)\s*,\s*(-?\d+(?:\.\d+)?)\s*$")


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _belgrade() -> tzinfo:
    try:
        from zoneinfo import ZoneInfo

        return ZoneInfo("Europe/Belgrade")
    except Exception:  # noqa: BLE001 - no tz database (e.g. Windows without tzdata)
        return timezone(timedelta(hours=1))


def _fold(text: object) -> str:
    text = unicodedata.normalize("NFKD", cyrillic_to_latin(str(text or "")).replace("đ", "dj"))
    text = "".join(c for c in text if not unicodedata.combining(c)).lower()
    return " ".join(re.sub(r"[^a-z0-9]+", " ", text).split())


def _fetch(url: str, timeout: float) -> str:
    budget = max(1.0, min(float(timeout), 30.0))
    try:
        resp = requests.get(url, headers={"User-Agent": _UA}, timeout=budget)
    except requests.Timeout as exc:
        raise ReachError(TIMEOUT, f"{url.split('?')[0]} did not answer in time") from exc
    except requests.RequestException as exc:
        raise ReachError(UPSTREAM_BROKEN, f"network error: {exc}") from exc
    if resp.status_code == 429:
        raise ReachError(RATE_LIMITED, "HTTP 429 from the weather service",
                         hint="Open-Meteo's free API allows 600 calls a minute and 10,000 a day.")
    if resp.status_code >= 400:
        reason = ""
        try:
            reason = str(resp.json().get("reason") or "")
        except ValueError:
            pass
        raise ReachError(UPSTREAM_BROKEN, f"HTTP {resp.status_code}: {reason or url.split('?')[0]}")
    if len(resp.content) > _MAX_BYTES:
        raise ReachError(UPSTREAM_BROKEN, f"response exceeds {_MAX_BYTES} bytes")
    return resp.content.decode("utf-8", errors="replace")


def _json(text: str, what: str):
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        raise ReachError(UPSTREAM_BROKEN, f"{what} answered with invalid JSON") from None


# -- place lookup --


def _place(value: object, timeout: float) -> dict:
    text = str(value or "").strip()
    if not text:
        raise ReachError(BAD_INPUT, "place is required: a city or settlement, or 'lat,lon'")
    coords = _COORDS_RE.match(text)
    if coords:
        lat, lon = float(coords.group(1)), float(coords.group(2))
        if not (-90 <= lat <= 90 and -180 <= lon <= 180):
            raise ReachError(BAD_INPUT, "coordinates must be latitude -90..90, longitude -180..180")
        return {"name": f"{lat}, {lon}", "latitude": lat, "longitude": lon, "timezone": "auto"}
    name = cyrillic_to_latin(text)
    for country in ("RS", None):
        query = {"name": name, "count": 1, "language": "sr", "format": "json"}
        if country:
            query["countryCode"] = country
        data = _json(_fetch(f"{_GEOCODE}?{urlencode(query)}", timeout), "Open-Meteo geocoding")
        results = data.get("results") if isinstance(data, dict) else None
        if results:
            place = dict(results[0])
            place["name"] = cyrillic_to_latin(str(place.get("name") or name))
            return place
    raise ReachError(NOT_FOUND, f"no place called '{text}' was found",
                     hint="Use a city or settlement name, or coordinates as 'lat,lon'.")


def _place_raw(place: dict) -> dict:
    return {"place": place["name"], "latitude": place.get("latitude"),
            "longitude": place.get("longitude"), "country_code": place.get("country_code"),
            "attribution": _ATTRIBUTION}


# -- air quality --


def _eaqi_band(aqi: float) -> tuple:
    for bound, band in _EAQI_BANDS:
        if aqi < bound:
            return band
    return ("izuzetno_los", "izuzetno loš")


# -- warnings --


def _parse_level(value: object) -> int:
    folded = _fold(value or "2")
    if folded not in _LEVEL_NAMES:
        raise ReachError(BAD_INPUT, "level must be 1-4 or zeleno, zuto, narandzasto, crveno")
    return _LEVEL_NAMES[folded]


def _parse_region(value: object) -> Optional[str]:
    folded = _fold(value)
    if folded in ("", "all", "sve", "srbija"):
        return None
    for region in _REGIONS:
        full = _fold(region)
        if folded in (full, full.replace(" srbija", "")):
            return region
    raise ReachError(BAD_INPUT, "region must be one of: " + ", ".join(_REGIONS))


def _parse_day(value: object, today: date_cls) -> Optional[date_cls]:
    folded = _fold(value)
    if folded in ("", "all", "sve"):
        return None
    offsets = {"danas": 0, "today": 0, "sutra": 1, "tomorrow": 1, "prekosutra": 2}
    if folded in offsets:
        return today + timedelta(days=offsets[folded])
    try:
        return date_cls.fromisoformat(str(value).strip())
    except ValueError:
        raise ReachError(BAD_INPUT, "day must be danas, sutra, prekosutra or YYYY-MM-DD") from None


def _parameter(info: dict, name: str) -> str:
    for param in info.get("parameter") or []:
        if isinstance(param, dict) and param.get("valueName") == name:
            return str(param.get("value") or "")
    return ""


def _warning(alert: object) -> Optional[dict]:
    if not isinstance(alert, dict) or alert.get("msgType") == "Cancel":
        return None
    infos = [info for info in alert.get("info") or [] if isinstance(info, dict)]
    by_lang = {info.get("language"): info for info in infos}
    info = by_lang.get("sr-Latn") or by_lang.get("sr") or (infos[0] if infos else None)
    if not info:
        return None
    try:
        level = int(_parameter(info, "awareness_level").split(";")[0])
        hazard = _parameter(info, "awareness_type").split(";")[1].strip()
        area = (info.get("area") or [{}])[0]
        geocode = (area.get("geocode") or [{}])[0]
        onset = datetime.fromisoformat(str(info.get("onset") or info.get("effective")))
        expires = datetime.fromisoformat(str(info["expires"]))
    except (KeyError, IndexError, ValueError, AttributeError):
        return None
    return {
        "area": cyrillic_to_latin(str(area.get("areaDesc") or "")),
        "area_code": geocode.get("value"),
        "level": level,
        "hazard": hazard,
        "onset": onset,
        "expires": expires,
        "sent": str(alert.get("sent") or ""),
        "headline": cyrillic_to_latin(str(info.get("headline") or "")),
        "description": cyrillic_to_latin(str(info.get("description") or "")),
        "severity": info.get("severity"),
        "url": info.get("web") or _WARNINGS_PAGE,
    }


class VremeChannel(Channel):
    name = "vreme"
    description = (
        "Weather for Serbia: forecast by place (Open-Meteo), air quality (European AQI) and "
        "official RHMZ weather warnings by region (Meteoalarm)"
    )

    level = "default"
    actions = (
        Action(
            "forecast",
            "Current weather plus a daily forecast for a place (Latin or Cyrillic, or lat,lon)",
            (
                Param("place", "city or settlement, e.g. Kragujevac or Златибор; or 'lat,lon'"),
                Param("days", f"forecast days, 1-{_MAX_DAYS} (default 3)", required=False,
                      type=int, default=3),
            ),
            (("open-meteo", "_forecast"),),
            live_test={"place": "Beograd", "days": 1},
        ),
        Action(
            "air",
            "Current air quality for a place: European AQI, PM2.5, PM10, NO2, O3, SO2",
            (Param("place", "city or settlement, e.g. Beograd; or 'lat,lon'"),),
            (("open-meteo", "_air"),),
            live_test={"place": "Beograd"},
        ),
        Action(
            "warnings",
            "Active official weather warnings for Serbia (RHMZ via Meteoalarm), yellow and up",
            (
                Param("region", "all (default) or one of: " + ", ".join(_REGIONS),
                      required=False),
                Param("level", "lowest level: 1 zeleno | 2 zuto (default) | 3 narandzasto | "
                      "4 crveno", required=False),
                Param("day", "danas | sutra | prekosutra | YYYY-MM-DD (default: all upcoming)",
                      required=False),
            ),
            (("meteoalarm", "_warnings"),),
        ),
    )

    def can_handle(self, url: str) -> bool:
        return False

    # -- forecast --

    def _forecast(self, *, place: str, timeout: float, days: int = 3) -> list:
        if not isinstance(days, int) or not 1 <= days <= _MAX_DAYS:
            raise ReachError(BAD_INPUT, f"days must be between 1 and {_MAX_DAYS}")
        where = _place(place, timeout)
        query = {
            "latitude": where["latitude"], "longitude": where["longitude"],
            "current": "temperature_2m,apparent_temperature,relative_humidity_2m,precipitation,"
                       "weather_code,wind_speed_10m,wind_gusts_10m",
            "daily": "weather_code,temperature_2m_max,temperature_2m_min,precipitation_sum,"
                     "precipitation_probability_max,wind_speed_10m_max,wind_gusts_10m_max,"
                     "sunrise,sunset",
            "timezone": where.get("timezone") or "auto",
            "forecast_days": days,
        }
        url = f"{_FORECAST}?{urlencode(query)}"
        data = _json(_fetch(url, timeout), "Open-Meteo")
        daily = data.get("daily") if isinstance(data, dict) else None
        if not isinstance(daily, dict) or not daily.get("time"):
            raise ReachError(UPSTREAM_BROKEN, "Open-Meteo returned no daily forecast")
        name, base = where["name"], _place_raw(where)
        items = []
        current = data.get("current")
        if isinstance(current, dict) and current.get("temperature_2m") is not None:
            weather = _WEATHER.get(current.get("weather_code"), "nepoznato")
            items.append(make_item(
                title=(f"{name}, sada: {current['temperature_2m']:.1f} °C (oseća se kao "
                       f"{current.get('apparent_temperature') or 0:.1f} °C), {weather}, "
                       f"vetar {current.get('wind_speed_10m') or 0:.0f} km/h"),
                url=url,
                published_at=current.get("time"),
                raw={**base, "kind": "current", "time": current.get("time"), "weather": weather,
                     **{k: v for k, v in current.items() if k not in ("time", "interval")}},
            ))
        for i, day in enumerate(daily["time"]):
            def pick(key, i=i):
                values = daily.get(key) or []
                return values[i] if i < len(values) else None

            weather = _WEATHER.get(pick("weather_code"), "nepoznato")
            tmin, tmax = pick("temperature_2m_min"), pick("temperature_2m_max")
            rain, chance = pick("precipitation_sum"), pick("precipitation_probability_max")
            title = f"{name}, {day}: {weather}"
            if tmin is not None and tmax is not None:
                title += f", {tmin:.1f} do {tmax:.1f} °C"
            if rain is not None:
                title += f", padavine {rain:.1f} mm" + (f" ({chance}%)" if chance is not None else "")
            items.append(make_item(
                title=title, url=url, published_at=day,
                raw={**base, "kind": "day", "date": day, "weather": weather,
                     **{key: pick(key) for key in daily if key != "time"}},
            ))
        return items

    # -- air quality --

    def _air(self, *, place: str, timeout: float) -> list:
        where = _place(place, timeout)
        query = {
            "latitude": where["latitude"], "longitude": where["longitude"],
            "current": "european_aqi,pm2_5,pm10,nitrogen_dioxide,ozone,sulphur_dioxide",
            "hourly": "european_aqi",
            "timezone": where.get("timezone") or "auto",
            "forecast_days": 2,
        }
        url = f"{_AIR}?{urlencode(query)}"
        data = _json(_fetch(url, timeout), "Open-Meteo air quality")
        current = data.get("current") if isinstance(data, dict) else None
        if not isinstance(current, dict) or current.get("european_aqi") is None:
            raise ReachError(UPSTREAM_BROKEN, "Open-Meteo returned no current air quality")
        aqi = current["european_aqi"]
        band, label = _eaqi_band(aqi)
        peak = None
        try:
            start = datetime.fromisoformat(str(current.get("time")))
            hourly = data.get("hourly") or {}
            window = [value for stamp, value in zip(hourly.get("time") or [],
                                                    hourly.get("european_aqi") or [])
                      if value is not None
                      and start <= datetime.fromisoformat(stamp) < start + timedelta(hours=24)]
            peak = max(window) if window else None
        except (TypeError, ValueError):
            peak = None
        pm25, pm10 = current.get("pm2_5"), current.get("pm10")
        title = f"{where['name']}, kvalitet vazduha: {label} (EAQI {aqi})"
        if pm25 is not None:
            title += f", PM2.5 {pm25:.1f} µg/m³"
        if pm10 is not None:
            title += f", PM10 {pm10:.1f} µg/m³"
        return [make_item(
            title=title, url=url, published_at=current.get("time"),
            raw={**_place_raw(where), "time": current.get("time"), "european_aqi": aqi,
                 "band": band, "band_label": label, "next_24h_max_aqi": peak,
                 **{k: v for k, v in current.items()
                    if k not in ("time", "interval", "european_aqi")}},
        )]

    # -- warnings --

    def _warnings(self, *, timeout: float, region: Optional[str] = None,
                  level: Optional[str] = None, day: Optional[str] = None) -> list:
        lowest = _parse_level(level)
        area = _parse_region(region)
        now = _now()
        local = _belgrade()
        wanted = _parse_day(day, now.astimezone(local).date())
        data = _json(_fetch(_WARNINGS, timeout), "Meteoalarm")
        alerts = data.get("warnings") if isinstance(data, dict) else None
        if not isinstance(alerts, list):
            raise ReachError(UPSTREAM_BROKEN, "Meteoalarm feed has no warnings list")
        latest: Dict[tuple, dict] = {}
        for entry in alerts:
            warning = _warning(entry.get("alert") if isinstance(entry, dict) else None)
            if warning is None or warning["expires"] <= now:
                continue
            key = (warning["area_code"], warning["hazard"], warning["onset"])
            if key not in latest or warning["sent"] > latest[key]["sent"]:
                latest[key] = warning
        chosen: List[dict] = []
        for warning in latest.values():
            if warning["level"] < lowest:
                continue
            if area and warning["area"] != area:
                continue
            if wanted and not (warning["onset"].astimezone(local).date() <= wanted
                               <= warning["expires"].astimezone(local).date()):
                continue
            chosen.append(warning)
        if not chosen:
            scope = area or "Serbia"
            raise ReachError(NOT_FOUND, f"no active weather warnings of level {lowest} or higher "
                                        f"for {scope}" + (f" on {wanted}" if wanted else ""))
        chosen.sort(key=lambda w: (w["onset"], -w["level"], w["area"]))
        items = []
        for warning in chosen:
            color, word = _LEVELS.get(warning["level"], ("unknown", "Nepoznato"))
            hazard = _HAZARDS.get(warning["hazard"], warning["hazard"])
            onset_day = warning["onset"].astimezone(local).date().isoformat()
            items.append(make_item(
                title=f"{word} upozorenje: {hazard}, {warning['area']}, {onset_day}",
                url=warning["url"],
                published_at=warning["sent"] or None,
                text=warning["description"],
                raw={"id": "|".join(str(part) for part in (
                         warning["area_code"], warning["hazard"], warning["level"],
                         warning["onset"].isoformat())),
                     "source": "meteoalarm", "area": warning["area"],
                     "area_code": warning["area_code"], "level": warning["level"],
                     "color": color, "hazard": warning["hazard"], "hazard_label": hazard,
                     "onset": warning["onset"].isoformat(),
                     "expires": warning["expires"].isoformat(),
                     "headline": warning["headline"], "severity": warning["severity"]},
            ))
        return items
