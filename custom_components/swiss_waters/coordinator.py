"""DataUpdateCoordinator for hydrological data from the Swiss Federal Office
for the Environment (FOEN/BAFU).

Uses the official LINDAS linked-data service (lindas.admin.ch) — the FOEN's
documented machine-readable channel for current hydrological raw data,
updated every 10 minutes. One SPARQL request fetches all stations together
with their latest observation (water temperature, water level, discharge,
flood danger level); the configured radius is then applied locally.

Every record carries a ``fresh`` flag: whether its latest reading lies within
the freshness limit of its source (const.py). The entities turn unavailable
when it is False, so a station that stopped transmitting is not shown with a
days-old value as if it were current.
"""
from __future__ import annotations

import asyncio
import logging
import math
import urllib.parse
from datetime import UTC, datetime, timedelta
from typing import Any

from aiohttp import ClientTimeout

import aiohttp
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.storage import Store
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util

from .issues import IssueReporter
from .normals import compare, get_normals
from .trend import Trends
from .const import (
    BATHING_TEMP_MAX_AGE,
    BATHING_TEMP_STATIONS,
    BATHING_UPDATE_INTERVAL_MINUTES,
    CONF_BATHING_SITES,
    CONF_LATITUDE,
    CONF_LONGITUDE,
    CONF_RADIUS_KM,
    CONF_STATIONS,
    CONF_WIEWARM,
    DOMAIN,
    HYDRO_DIMENSION,
    HYDRO_MAX_AGE,
    LINDAS_QUERY_URL,
    UPDATE_INTERVAL_MINUTES,
    WIEWARM_ACTIVE_AGE,
    WIEWARM_MAX_AGE,
)

_LOGGER = logging.getLogger(__name__)

# Exceptions that mean "the service did not answer" — reported as unreachable.
# Anything else raised while reading the answer (an HTML error page, a
# missing key) is a parsing problem and is reported as such.
_TRANSPORT_ERRORS = (aiohttp.ClientError, TimeoutError)
_PARSE_ERRORS = (KeyError, TypeError, ValueError)


def _failed(key: str, message: str, err: Exception) -> UpdateFailed:
    """A failed refresh: the plain message for the log, the key for the translated one."""
    return UpdateFailed(
        f"{message}: {err}",
        translation_domain=DOMAIN,
        translation_key=key,
        translation_placeholders={"error": str(err)},
    )

_SPARQL = f"""
PREFIX schema: <http://schema.org/>
PREFIX geo: <http://www.opengis.net/ont/geosparql#>
PREFIX dim: <{HYDRO_DIMENSION}>
SELECT ?id ?name ?wkt ?water ?time ?temperature ?level ?discharge ?danger WHERE {{
  ?obs dim:station ?station .
  ?station schema:identifier ?id ; schema:name ?name .
  OPTIONAL {{ ?station geo:hasGeometry/geo:asWKT ?wkt }}
  OPTIONAL {{ ?station schema:containedInPlace ?water }}
  OPTIONAL {{ ?obs dim:measurementTime ?time }}
  OPTIONAL {{ ?obs dim:waterTemperature ?temperature }}
  OPTIONAL {{ ?obs dim:waterLevel ?level }}
  OPTIONAL {{ ?obs dim:discharge ?discharge }}
  OPTIONAL {{ ?obs dim:dangerLevel ?danger }}
}}
"""


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dlambda / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def is_fresh(timestamp: str | None, max_age: timedelta, now: datetime) -> bool:
    """Whether a source timestamp lies within ``max_age`` of ``now``.

    A missing or unparseable timestamp counts as stale: a reading whose age
    is unknown must not be presented as current. Timestamps without a time
    zone are read as UTC.
    """
    if not timestamp:
        return False
    measured = dt_util.parse_datetime(timestamp)
    if measured is None:
        return False
    if measured.tzinfo is None:
        measured = measured.replace(tzinfo=UTC)
    return now - measured <= max_age


def _parse_wkt_point(wkt: str) -> tuple[float, float] | None:
    """Parse 'POINT(lon lat)' → (lat, lon)."""
    try:
        inner = wkt[wkt.index("(") + 1 : wkt.index(")")]
        lon_s, lat_s = inner.split()
        return float(lat_s), float(lon_s)
    except (ValueError, IndexError):
        return None


def _value(binding: dict[str, Any], key: str) -> str | None:
    result: str | None = binding.get(key, {}).get("value")
    return result


def _float(binding: dict[str, Any], key: str) -> float | None:
    raw = _value(binding, key)
    if raw is None:
        return None
    try:
        return float(raw)
    except ValueError:
        return None


def _parse_bindings(
    bindings: list[dict[str, Any]],
    lat: float,
    lon: float,
    radius_km: float,
    favorite_ids: set[str] | None = None,
    now: datetime | None = None,
) -> dict[str, dict[str, Any]]:
    """Merge SPARQL result rows into one record per station.

    A station is kept when it lies within the radius (radius 0 disables the
    radius search) OR when its ID is in the favorites set — the two selection
    modes combine. A station can appear in more than one row (e.g. separate
    river/lake observation graphs); rows are merged by taking the first
    non-null value per measure, preferring the row with the most recent
    measurement time; an older row only fills gaps while it lies within
    HYDRO_MAX_AGE itself, or its values would pass as current. The merged
    record is then flagged ``fresh`` when that measurement time lies within
    HYDRO_MAX_AGE of ``now``.
    """
    favorites = favorite_ids or set()
    now = now or dt_util.utcnow()
    stations: dict[str, dict[str, Any]] = {}
    for b in bindings:
        station_id = _value(b, "id")
        if not station_id:
            continue

        coords = _parse_wkt_point(_value(b, "wkt") or "")
        if coords is None:
            continue
        s_lat, s_lon = coords
        distance = haversine_km(lat, lon, s_lat, s_lon)
        in_radius = radius_km > 0 and distance <= radius_km
        if not in_radius and station_id not in favorites:
            continue

        water_iri = _value(b, "water") or ""
        water = urllib.parse.unquote(water_iri.rsplit("/", 1)[-1]) if water_iri else None

        danger_raw = _value(b, "danger")
        row: dict[str, Any] = {
            "station_id": station_id,
            "name": _value(b, "name"),
            "water_body": water,
            "latitude": s_lat,
            "longitude": s_lon,
            "distance_km": round(distance, 1),
            "measurement_time": _value(b, "time"),
            "temperature": _float(b, "temperature"),
            "water_level": _float(b, "level"),
            "discharge": _float(b, "discharge"),
            "danger_level": int(danger_raw) if danger_raw and danger_raw.isdigit() else None,
        }

        existing = stations.get(station_id)
        if existing is None:
            stations[station_id] = row
            continue
        newer = (row["measurement_time"] or "") > (existing["measurement_time"] or "")
        base, other = (row, existing) if newer else (existing, row)
        if is_fresh(other["measurement_time"], HYDRO_MAX_AGE, now):
            for key in ("temperature", "water_level", "discharge", "danger_level"):
                if base[key] is None:
                    base[key] = other[key]
        stations[station_id] = base

    for station in stations.values():
        station["fresh"] = is_fresh(station["measurement_time"], HYDRO_MAX_AGE, now)
    return stations


async def async_fetch_stations(
    hass: HomeAssistant,
    lat: float,
    lon: float,
    radius_km: float,
    favorite_ids: set[str] | None = None,
) -> dict[str, dict[str, Any]]:
    session = async_get_clientsession(hass)
    async with session.post(
        LINDAS_QUERY_URL,
        data={"query": _SPARQL},
        headers={"Accept": "application/sparql-results+json"},
        timeout=ClientTimeout(total=30),
    ) as resp:
        resp.raise_for_status()
        payload = await resp.json()
    bindings = payload.get("results", {}).get("bindings", [])
    return _parse_bindings(bindings, lat, lon, radius_km, favorite_ids)


# Refreshes in a row a favorite has to be missing before Repairs says so
# (six refreshes of ten minutes: one hour).
STATION_MISSING_AFTER = 6

# The readings behind the trends are written when Home Assistant stops or the
# entry is unloaded. Every refresh (ten minutes) moves the delayed write on,
# so nothing is written to the disk in between.
TRENDS_SAVE_DELAY = 3600


def trends_store(hass: HomeAssistant, entry_id: str) -> Store[dict[str, Any]]:
    """Where an entry keeps the readings of the last hours over a restart."""
    return Store(hass, 1, f"{DOMAIN}.trends_{entry_id}")


class SwissWatersCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    """Fetches current FOEN hydrological data for stations within the radius."""

    config_entry: ConfigEntry

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=DOMAIN,
            update_interval=timedelta(minutes=UPDATE_INTERVAL_MINUTES),
        )
        self.issues = IssueReporter(hass, entry.entry_id)
        # The readings of the last hours, for rising / steady / falling.
        self.trends = Trends()
        self._trends_store = trends_store(hass, entry.entry_id)
        self._normals_task: asyncio.Task[None] | None = None

    async def _async_setup(self) -> None:
        """Take back the readings of before the restart. Without them the
        trends start afresh, which must never keep the entry from loading."""
        try:
            stored = await self._trends_store.async_load()
            if stored:
                self.trends.restore(stored)
        except Exception as err:  # noqa: BLE001 - whatever is wrong with the file, go on without it
            _LOGGER.warning("Stored readings for the trends not usable, starting afresh: %s", err)

    async def async_save_trends(self) -> None:
        """Write the readings now (the entry is being unloaded)."""
        await self._trends_store.async_save(self.trends.as_dict())

    async def _async_update_data(self) -> dict[str, Any]:
        data = self.config_entry.data
        favorites = list(data.get(CONF_STATIONS, []))
        try:
            stations = await async_fetch_stations(
                self.hass,
                data[CONF_LATITUDE],
                data[CONF_LONGITUDE],
                data[CONF_RADIUS_KM],
                set(favorites),
            )
        except _TRANSPORT_ERRORS as err:
            self.issues.failure("unreachable", {"host": "lindas.admin.ch"})
            raise _failed("stations_unreachable", "FOEN hydrological data unreachable", err) from err
        except _PARSE_ERRORS as err:
            self.issues.failure("unreachable", {"host": "lindas.admin.ch"})
            raise _failed("stations_unreadable", "FOEN hydrological data unreadable", err) from err
        self.issues.clear("unreachable")
        # A favorite that the FOEN no longer lists (decommissioned or
        # renumbered) cannot recover on its own: say so under Repairs. A
        # station also drops out of one answer now and then while the FOEN
        # rewrites its reading, so it has to stay away for an hour first.
        missing = [station_id for station_id in favorites if station_id not in stations]
        if missing:
            self.issues.failure("station_missing", {"station": ", ".join(missing)}, after=STATION_MISSING_AFTER)
        else:
            self.issues.clear("station_missing")
        self.trends.update(stations)
        self._compare(stations)
        self._start_normals(stations)
        self._trends_store.async_delay_save(self.trends.as_dict, TRENDS_SAVE_DELAY)
        return {"stations": stations, "count": len(stations)}


    def _compare(self, stations: dict[str, dict[str, Any]]) -> None:
        """Put what is usual for the season next to the readings."""
        normals, now = get_normals(self.hass), dt_util.now()
        for station_id, station in stations.items():
            station["seasonal"] = compare(station, normals.of(station_id), now)

    def _start_normals(self, stations: dict[str, dict[str, Any]]) -> None:
        """Read the long-term means beside the live data, which never wait for them."""
        if self._normals_task is None or self._normals_task.done():
            self._normals_task = self.config_entry.async_create_background_task(
                self.hass, self._async_read_normals(stations), f"{DOMAIN} long-term means"
            )

    async def _async_read_normals(self, stations: dict[str, dict[str, Any]]) -> None:
        # Also without anything new: at a start the stored means are only known from here on.
        fresh = await get_normals(self.hass).async_ensure(list(stations))
        if not fresh and all(station.get("seasonal") for station in stations.values()):
            return
        # The stations of this refresh may not be the coordinator's data yet,
        # or, with many to read, no longer.
        self._compare(stations)
        self._compare((self.data or {}).get("stations") or {})
        self.async_update_listeners()


class SwissBathingCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    """Fetches bathing water quality and lake bathing temperatures.

    Data: {"sites": {site_id: {...}}, "count": n}. Quality is a seasonal
    assessment (see bathing.py); the Zurich lake temperatures are live. Each
    site record is flagged ``fresh``: a quality site when it has a sample
    within the assessment period, a lake station when its reading lies
    within BATHING_TEMP_MAX_AGE, a basin of wiewarm.ch when its reading lies
    within WIEWARM_MAX_AGE.
    """

    config_entry: ConfigEntry

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=f"{DOMAIN}_bathing",
            update_interval=timedelta(minutes=BATHING_UPDATE_INTERVAL_MINUTES),
        )
        self._empty_quality_logged = False
        self._quality_failed = False
        self.issues = IssueReporter(hass, entry.entry_id)
        # Basins of wiewarm.ch this entry has taken up: once shown, a basin
        # stays (and turns unavailable) instead of vanishing when it pauses.
        self._basins: set[str] = set()

    async def _async_basins(self, favorites: set[str]) -> dict[str, dict[str, Any]]:
        """The basins of wiewarm.ch, when this entry asks for them.

        An outage of wiewarm.ch must not take the official data with it:
        the basins are then simply missing, and their sensors unavailable.
        """
        from .wiewarm import async_fetch_wiewarm, is_wiewarm

        wanted = self.config_entry.data.get(CONF_WIEWARM) or any(is_wiewarm(f) for f in favorites)
        if not wanted:
            return {}
        try:
            return await async_fetch_wiewarm(self.hass)
        except (*_TRANSPORT_ERRORS, *_PARSE_ERRORS) as err:
            _LOGGER.debug("wiewarm.ch unavailable: %s", err)
            return {}

    async def _async_update_data(self) -> dict[str, Any]:
        from .bathing import async_fetch_assessment, async_fetch_temperatures

        data = self.config_entry.data
        lat = data[CONF_LATITUDE]
        lon = data[CONF_LONGITUDE]
        radius = data.get(CONF_RADIUS_KM) or 0
        favorites = set(data.get(CONF_BATHING_SITES) or [])
        now = dt_util.utcnow()

        # The FOEN data is only needed for a radius or an official site, not
        # for a favourite lake station or bath of wiewarm.ch.
        official = radius > 0 or any(
            not site_id.startswith(("wapo_", "wiewarm_")) for site_id in favorites
        )
        all_sites: dict[str, dict[str, Any]] = {}
        quality: dict[str, dict[str, Any]] = {}
        failure: tuple[str, str, Exception] | None = None
        if official:
            try:
                all_sites, quality, cube = await async_fetch_assessment(self.hass)
            except _TRANSPORT_ERRORS as err:
                failure = ("bathing_unreachable", "FOEN bathing water data unreachable", err)
            except _PARSE_ERRORS as err:
                failure = ("bathing_unreadable", "FOEN bathing water data unreadable", err)
        if failure:
            self.issues.failure("unreachable", {"host": "environment.ld.admin.ch"})
        else:
            self.issues.clear("unreachable")
        # Live lake temperatures are added when they fall inside the radius
        # or were picked as favourites; the stations sit at fixed places, so
        # only the ones this entry shows are asked at all.
        lake_stations = {
            code
            for code, station in BATHING_TEMP_STATIONS.items()
            if f"wapo_{code}" in favorites
            or (radius > 0 and haversine_km(lat, lon, station["latitude"], station["longitude"]) <= radius)
        }
        temperatures = await async_fetch_temperatures(self.hass, lake_stations) if lake_stations else {}
        # A favorite site that is no longer in the FOEN list (the lake
        # stations are fixed and never missing from the list itself).
        basins = await self._async_basins(favorites)
        missing_sites = [
            site_id
            for site_id in favorites
            if not failure
            and not site_id.startswith(("wapo_", "wiewarm_"))
            and site_id not in all_sites
        ]
        # A favourite basin that wiewarm.ch no longer lists (only judged
        # when its list arrived at all).
        if basins:
            missing_sites += [f for f in favorites if f.startswith("wiewarm_") and f not in basins]
        if missing_sites:
            self.issues.raise_now("site_missing", {"site": ", ".join(missing_sites)})
        elif not failure:
            self.issues.clear("site_missing")

        if failure or not official:
            pass  # nothing to say about the samples
        elif not quality:
            if not self._empty_quality_logged:
                _LOGGER.warning(
                    "The bathing water cube %s returned no samples; the quality "
                    "entities stay unavailable until the FOEN publishes data",
                    cube,
                )
                self._empty_quality_logged = True
        else:
            self._empty_quality_logged = False

        # Records without usable coordinates never get here: async_fetch_sites
        # drops them while parsing, and the temperature stations carry fixed
        # coordinates from const.py.
        sites: dict[str, dict[str, Any]] = {}
        for site_id, site in all_sites.items():
            distance = haversine_km(lat, lon, site["latitude"], site["longitude"])
            in_radius = radius > 0 and distance <= radius
            if not in_radius and site_id not in favorites:
                continue
            assessment = quality.get(site_id) or {}
            sites[site_id] = {
                **site,
                **assessment,
                "distance_km": round(distance, 1),
                # No sample within the assessment period means no assessment.
                "fresh": bool(assessment.get("last_sample_date")),
            }

        for station in temperatures.values():
            site_id = station["site_id"]
            distance = haversine_km(lat, lon, station["latitude"], station["longitude"])
            in_radius = radius > 0 and distance <= radius
            if not in_radius and site_id not in favorites:
                continue
            sites[site_id] = {
                **station,
                "distance_km": round(distance, 1),
                "fresh": is_fresh(station.get("measurement_time"), BATHING_TEMP_MAX_AGE, now),
            }

        in_radius_basins = bool(data.get(CONF_WIEWARM)) and radius > 0
        for site_id, basin in basins.items():
            favorite = site_id in favorites
            away: float | None = None
            if basin["latitude"] is not None and basin["longitude"] is not None:
                away = haversine_km(lat, lon, basin["latitude"], basin["longitude"])
            if not favorite:
                if not in_radius_basins or away is None or away > radius:
                    continue
                if site_id not in self._basins and not is_fresh(
                    basin["measurement_time"], WIEWARM_ACTIVE_AGE, now
                ):
                    continue
            self._basins.add(site_id)
            sites[site_id] = {
                **basin,
                "distance_km": round(away, 1) if away is not None else None,
                "fresh": is_fresh(basin["measurement_time"], WIEWARM_MAX_AGE, now),
            }

        # An outage of the FOEN must not take the lake stations and the baths of
        # wiewarm.ch with it; the refresh only fails when it leaves nothing.
        if failure and not sites:
            raise _failed(*failure) from failure[2]
        if failure and not self._quality_failed:
            _LOGGER.warning("%s: %s; the other bathing temperatures go on", failure[1], failure[2])
        self._quality_failed = failure is not None
        return {"sites": sites, "count": len(sites)}
