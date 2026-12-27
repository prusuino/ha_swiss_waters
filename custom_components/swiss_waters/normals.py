"""What is usual for the season: today's temperature and discharge against the
long-term mean of the station.

The FOEN's data interface has the monthly means of every station, most of
them from 1970 on. One request per station brings them; the mean of each
calendar month over the last 30 complete years is kept on the disk, shared by
all entries, and read again after three months. Between the middles of two
months the usual value is drawn as a line, so it does not jump on the first
of a month.

A comparison is an extra: whatever goes wrong here is logged at most and
never touches the live readings.
"""
from __future__ import annotations

import asyncio
import logging
from calendar import monthrange
from collections import defaultdict
from datetime import UTC, datetime, timedelta
from typing import Any

from aiohttp import ClientError, ClientTimeout

from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from .const import DOMAIN, FOEN_DATA_URL

_LOGGER = logging.getLogger(__name__)

# The FOEN's code of a measure, and the key of the station record.
MEASURES = {"WT": "temperature", "Q": "discharge"}
YEARS = 30
# With fewer years than this a mean says little about what is usual.
MIN_YEARS = 10
KEEP = timedelta(days=90)
# After a failed read the station is left alone this long.
RETRY = timedelta(hours=12)
# Between two stations, so that a wide radius does not ask for all at once.
PAUSE_SECONDS = 2.0

_KEY = f"{DOMAIN}_normals"
_QUERY = (
    'query($no: String) { water { observations { data_1month_mean('
    'where: {station: {no: {_eq: $no}}, parameterName: {_in: ["WT", "Q"]}}, limit: 4000) '
    "{ timestamp value parameterName } } } }"
)


def monthly_normals(rows: list[dict[str, Any]], this_year: int) -> dict[str, dict[str, Any]]:
    """The mean of each calendar month over the last complete years, by
    measure: {"means": [12 values], "from": year, "to": year}. A measure
    without enough years for every month is left out."""
    values: dict[str, dict[int, dict[int, float]]] = defaultdict(lambda: defaultdict(dict))
    for row in rows:
        key = MEASURES.get(row.get("parameterName") or "")
        value = row.get("value")
        if key is None or not isinstance(value, (int, float)):
            continue
        # A month begins at midnight of Swiss winter time, 23:00 UTC of the day before.
        begins = datetime.fromisoformat(str(row["timestamp"]).replace("Z", "+00:00")) + timedelta(hours=1)
        if this_year - YEARS <= begins.year < this_year:
            values[key][begins.month][begins.year] = float(value)
    normals: dict[str, dict[str, Any]] = {}
    for key, months in values.items():
        if len(months) < 12 or any(len(years) < MIN_YEARS for years in months.values()):
            continue
        known = [year for years in months.values() for year in years]
        normals[key] = {
            "means": [round(sum(months[month].values()) / len(months[month]), 3) for month in range(1, 13)],
            "from": min(known),
            "to": max(known),
        }
    return normals


def usual_value(means: list[float], day: datetime) -> float:
    """The usual value of a day, on the line between the middles of two months."""
    length = monthrange(day.year, day.month)[1]
    position = (day.day - 0.5) / length - 0.5  # -0.5 at the beginning of a month, 0 in its middle
    here = means[day.month - 1]
    # December's neighbour is January: index 12 wraps around, -1 does by itself
    there = means[day.month % 12] if position >= 0 else means[day.month - 2]
    return here + (there - here) * abs(position)


def compare(station: dict[str, Any], normals: dict[str, dict[str, Any]], now: datetime) -> dict[str, dict[str, Any]]:
    """The station's readings against what is usual: the difference in °C for
    the temperature, the share in percent for the discharge."""
    out: dict[str, dict[str, Any]] = {}
    for key, normal in normals.items():
        usual = usual_value(normal["means"], now)
        value = station.get(key)
        result: float | None = None
        if value is not None:
            if key == "temperature":
                result = round(value - usual, 1)
            elif usual > 0:
                result = float(round(value / usual * 100))
        out[key] = {
            "value": result,
            "usual": round(usual, 1 if usual < 100 else None),
            "period": f"{normal['from']}–{normal['to']}",
        }
    return out


class Normals:
    """The long-term means of the stations, shared by all entries."""

    def __init__(self, hass: HomeAssistant) -> None:
        self._hass = hass
        self._store: Store[dict[str, Any]] = Store(hass, 1, f"{DOMAIN}.normals")
        self._stations: dict[str, dict[str, Any]] | None = None
        self._failed: dict[str, datetime] = {}
        self._lock = asyncio.Lock()

    def of(self, station_id: str) -> dict[str, dict[str, Any]]:
        """What is known of a station; empty before it was read, and for one
        without a series that is long enough."""
        normals: dict[str, dict[str, Any]] = ((self._stations or {}).get(station_id) or {}).get("normals") or {}
        return normals

    async def _async_load(self) -> dict[str, dict[str, Any]]:
        if self._stations is None:
            try:
                stored = await self._store.async_load() or {}
                self._stations = {
                    station_id: kept
                    for station_id, kept in stored.items()
                    if dt_util.parse_datetime(kept["read"]) is not None
                    and all(len(normal["means"]) == 12 for normal in kept["normals"].values())
                }
            except Exception as err:  # noqa: BLE001 - whatever is wrong with the file, read the means again
                _LOGGER.warning("Stored long-term means not usable, reading them again: %s", err)
                self._stations = {}
        return self._stations

    def _due(self, station_id: str, now: datetime) -> bool:
        failed = self._failed.get(station_id)
        if failed is not None and now - failed < RETRY:
            return False
        kept = (self._stations or {}).get(station_id)
        if kept is None:
            return True
        read = dt_util.parse_datetime(kept["read"])
        return read is None or now - read > KEEP

    async def _async_read(self, station_id: str) -> dict[str, dict[str, Any]]:
        session = async_get_clientsession(self._hass)
        async with session.post(
            FOEN_DATA_URL,
            json={"query": _QUERY, "variables": {"no": station_id}},
            timeout=ClientTimeout(total=30),
        ) as resp:
            resp.raise_for_status()
            payload = await resp.json(content_type=None)
        rows = payload["data"]["water"]["observations"]["data_1month_mean"]
        return monthly_normals(rows, dt_util.now().year)

    async def async_ensure(self, station_ids: list[str]) -> bool:
        """Read what is missing or old, one station after the other. Returns
        whether anything new is there. Never raises."""
        changed = False
        async with self._lock:
            known = await self._async_load()
            due = [station_id for station_id in station_ids if self._due(station_id, dt_util.utcnow())]
            for position, station_id in enumerate(due):
                if position:
                    await asyncio.sleep(PAUSE_SECONDS)
                try:
                    normals = await self._async_read(station_id)
                except (ClientError, TimeoutError, OSError, ValueError, KeyError, TypeError) as err:
                    self._failed[station_id] = dt_util.utcnow()
                    _LOGGER.debug("Long-term means of station %s not read: %s", station_id, err)
                    if not isinstance(err, (ValueError, KeyError, TypeError)):
                        break  # the service is down: the other stations would fail as well
                    continue
                self._failed.pop(station_id, None)
                known[station_id] = {"read": datetime.now(UTC).isoformat(), "normals": normals}
                changed = True
            if changed:
                await self._store.async_save(known)
        return changed


def get_normals(hass: HomeAssistant) -> Normals:
    """The one instance of this Home Assistant."""
    if _KEY not in hass.data:
        hass.data[_KEY] = Normals(hass)
    normals: Normals = hass.data[_KEY]
    return normals


async def async_remove_normals(hass: HomeAssistant) -> None:
    """Delete the stored means (the last entry was removed)."""
    hass.data.pop(_KEY, None)
    await Store[dict[str, Any]](hass, 1, f"{DOMAIN}.normals").async_remove()
