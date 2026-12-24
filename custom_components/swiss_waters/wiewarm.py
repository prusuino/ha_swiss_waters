"""Bathing temperatures of wiewarm.ch: pools, lakes and rivers.

wiewarm.ch collects the water temperatures that the baths themselves and
volunteers report, mostly once or a few times a day during the season. It is
a community project, not an authority: a value is as current as the last
person made it, which is why every reading carries its time and a basin
whose reading is older than WIEWARM_MAX_AGE is not shown as current.

The data is licensed CC BY-SA 3.0, "www.wiewarm.ch and participating baths
and individuals". One request returns every bath with its basins; the answer
is shared between the entries and kept for WIEWARM_REFRESH_INTERVAL.
"""
from __future__ import annotations

import logging
from datetime import datetime
from typing import Any
from zoneinfo import ZoneInfo

from aiohttp import ClientTimeout

from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.util import dt as dt_util

from .const import DOMAIN, USER_AGENT, WIEWARM_REFRESH_INTERVAL, WIEWARM_URL

_LOGGER = logging.getLogger(__name__)

PREFIX = "wiewarm_"
_ZURICH = ZoneInfo("Europe/Zurich")
_CACHE = f"{DOMAIN}_wiewarm"

# The kinds of basin as wiewarm.ch names them, and the key they are passed on as.
_KINDS = {
    "Freibad": "outdoor_pool",
    "Hallenbad": "indoor_pool",
    "See": "lake",
    "Fluss": "river",
    "Sole": "brine",
}


def is_wiewarm(site_id: str) -> bool:
    """Whether a site id belongs to a basin of wiewarm.ch."""
    return site_id.startswith(PREFIX)


def _coordinate(raw: Any) -> float | None:
    """A coordinate of the bath list: whole millionths of a degree."""
    try:
        value = float(raw)
    except (TypeError, ValueError):
        return None
    if abs(value) > 1000:
        value /= 1_000_000
    return value if value else None


def _time(raw: Any) -> datetime | None:
    """The time of a reading; the list gives Swiss local time without a zone."""
    if not isinstance(raw, str) or not raw:
        return None
    try:
        return datetime.fromisoformat(raw[:19].replace(" ", "T")).replace(tzinfo=_ZURICH)
    except ValueError:
        return None


def _name(bath: dict[str, Any], basin: str, basins: int) -> str:
    """The bath with its place, and the basin where a bath has several.

    The name of a bath is often only its kind ("Strandbad", "Freibad"), so
    the place always belongs to it.
    """
    bath_name = str(bath.get("badname") or "").strip()
    place = str(bath.get("ort") or "").strip()
    name = bath_name
    if place and place.lower() not in bath_name.lower():
        name = f"{bath_name} {place}".strip()
    if basin and basins > 1 and basin.lower() != bath_name.lower():
        name = f"{name} – {basin}"
    return name or basin


def parse(payload: Any) -> dict[str, dict[str, Any]]:
    """One record per basin with a reading, keyed by its site id."""
    sites: dict[str, dict[str, Any]] = {}
    if not isinstance(payload, list):
        raise ValueError("unexpected answer of wiewarm.ch")
    for bath in payload:
        if not isinstance(bath, dict):
            continue
        basins = bath.get("becken")
        if not isinstance(basins, dict):
            continue
        latitude = _coordinate(bath.get("lat"))
        longitude = _coordinate(bath.get("long"))
        for basin in basins.values():
            if not isinstance(basin, dict) or not basin.get("beckenid"):
                continue
            try:
                temperature = float(basin["temp"])
            except (KeyError, TypeError, ValueError):
                continue
            measured = _time(basin.get("date"))
            if measured is None:
                continue
            site_id = f"{PREFIX}{basin['beckenid']}"
            basin_name = str(basin.get("beckenname") or "").strip()
            sites[site_id] = {
                "site_id": site_id,
                "name": _name(bath, basin_name, len(basins)),
                "bath": str(bath.get("badname") or "").strip(),
                "basin": basin_name,
                "place": str(bath.get("ort") or "").strip(),
                "canton": str(bath.get("kanton") or "").strip(),
                "latitude": latitude,
                "longitude": longitude,
                "water_temperature": temperature,
                "measurement_time": measured.isoformat(),
                "kind": _KINDS.get(str(basin.get("typ") or "")),
                "status": str(basin.get("status") or "").strip() or None,
                "source": "wiewarm.ch",
            }
    return sites


async def async_fetch_wiewarm(hass: HomeAssistant) -> dict[str, dict[str, Any]]:
    """Every basin of wiewarm.ch with a reading.

    The answer is the same for every entry and changes a few times a day, so
    it is read once and shared until it is WIEWARM_REFRESH_INTERVAL old.
    """
    now = dt_util.utcnow()
    cached = hass.data.get(_CACHE)
    if cached is not None and now - cached[0] < WIEWARM_REFRESH_INTERVAL:
        result: dict[str, dict[str, Any]] = cached[1]
        return result
    session = async_get_clientsession(hass)
    async with session.get(
        WIEWARM_URL,
        params={"search": "__all__"},
        headers={"User-Agent": USER_AGENT},
        timeout=ClientTimeout(total=30),
    ) as resp:
        resp.raise_for_status()
        payload = await resp.json(content_type=None)
    sites = parse(payload)
    hass.data[_CACHE] = (now, sites)
    return sites
