"""Lakes of the Alplakes lake model (Eawag): surface water temperature with a
forecast of a few days, ice thickness and thermocline depth.

These are calculated values, not readings. The one-dimensional model
(Simstrat) computes a lake from its shape and the weather — measured up to
now, forecast beyond — and gives one temperature per depth for the whole
lake; the water of a shallow bay can be warmer. The entities say so in
their names and attributes and are kept apart from the measured values of
the FOEN stations.

The model publishes a value every three hours and is run again about once a
day. The series of a lake is therefore read every three hours (two small
requests) and kept: in between, and while the service does not answer, the
entities move along the series already read. Only when no step of it is
close to the present any more do they turn unavailable.
"""
from __future__ import annotations

import logging
import unicodedata
from datetime import datetime, timedelta
from typing import Any

import aiohttp
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator
from homeassistant.util import dt as dt_util

from .const import (
    ALPLAKES_URL,
    CONF_LAKE,
    DOMAIN,
    LAKE_REFRESH_INTERVAL,
    LAKE_STEP_MAX_AGE,
    LAKE_UPDATE_INTERVAL_MINUTES,
    USER_AGENT,
)
from .coordinator import _PARSE_ERRORS, _TRANSPORT_ERRORS, _failed, haversine_km
from .issues import IssueReporter
from .lake_list import LAKES
from .localization import get_language

_LOGGER = logging.getLogger(__name__)

ALPLAKES_HOST = "alplakes-api.eawag.ch"
# What is read of the past (the step nearest to now can lie behind it) and of
# the future (the model ends after four to five days; asking for more costs
# nothing and follows a longer forecast should one be published).
_LOOK_BACK = timedelta(hours=6)
_LOOK_AHEAD = timedelta(days=7)
# The two requests: variables by depth and time, and variables by time only
# (the service refuses to mix the two kinds in one answer).
_BY_DEPTH = ("T", "T_p10", "T_p90")
_BY_TIME = ("TotalIceH", "Thermocline")
# A day's mean needs most of its eight three-hourly steps.
_MIN_DAY_STEPS = 6


def lake_name(lake_id: str, hass: HomeAssistant) -> str:
    """The lake's name in the Home Assistant language (English otherwise)."""
    lake = LAKES.get(lake_id)
    if lake is None:
        return lake_id
    names = lake["names"]
    result: str = names.get(get_language(hass)) or names["en"]
    return result


def sort_key(name: str) -> str:
    """Order for the lake picker: accents and case do not count, so that the
    Ägerisee stands with the A and not after the Z."""
    return unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode().lower()


def nearest_lake(latitude: float, longitude: float) -> str:
    """Key of the lake whose reference point lies closest to a location."""
    return min(
        LAKES,
        key=lambda key: haversine_km(latitude, longitude, LAKES[key]["latitude"], LAKES[key]["longitude"]),
    )


def _stamp(moment: datetime) -> str:
    return dt_util.as_utc(moment).strftime("%Y%m%d%H%M")


def _number(value: Any) -> float | None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    return float(value)


def parse_series(payload: Any, names: tuple[str, ...]) -> dict[datetime, dict[str, float | None]]:
    """One answer of the point endpoint as {time: {variable: value}}.

    Raises a parse error (KeyError, TypeError, ValueError) when the answer is
    not shaped like a series; a single value that is not a number is read as
    missing, and a variable the lake does not have is missing throughout.
    """
    times = payload["time"]
    variables = payload["variables"]
    if not isinstance(times, list) or not isinstance(variables, dict):
        raise ValueError("answer is not a time series")
    series: dict[datetime, dict[str, float | None]] = {}
    for index, raw in enumerate(times):
        moment = dt_util.parse_datetime(raw) if isinstance(raw, str) else None
        if moment is None:
            raise ValueError(f"unreadable time {raw!r}")
        values: dict[str, float | None] = {}
        for name in names:
            data = (variables.get(name) or {}).get("data") or []
            values[name] = _number(data[index]) if index < len(data) else None
        # The model stamps its steps a few seconds past the hour.
        series[dt_util.as_utc(moment).replace(second=0, microsecond=0)] = values
    return series


async def _async_get(session: aiohttp.ClientSession, path: str, variables: tuple[str, ...]) -> Any:
    async with session.get(
        f"{ALPLAKES_URL}{path}",
        params=[("variables", name) for name in variables],
        headers={"User-Agent": USER_AGENT, "Accept": "application/json"},
        timeout=aiohttp.ClientTimeout(total=30),
    ) as resp:
        resp.raise_for_status()
        return await resp.json()


async def async_fetch_lake(hass: HomeAssistant, lake_id: str, now: datetime | None = None) -> list[dict[str, Any]]:
    """The model steps of a lake around now, oldest first.

    Each step: time, temperature with the 10th and 90th percentile of the
    forecast ensemble, ice thickness (m) and thermocline depth (m, missing
    while the lake is mixed). Steps without a temperature are left out.
    """
    now = now or dt_util.utcnow()
    depth = LAKES[lake_id]["depth"]
    path = f"/simulations/1d/point/simstrat/{lake_id}/{_stamp(now - _LOOK_BACK)}/{_stamp(now + _LOOK_AHEAD)}/{depth:g}"
    session = async_get_clientsession(hass)
    by_depth = parse_series(await _async_get(session, path, _BY_DEPTH), _BY_DEPTH)
    by_time = parse_series(await _async_get(session, path, _BY_TIME), _BY_TIME)
    steps = []
    for moment in sorted(by_depth):
        values = by_depth[moment]
        if values["T"] is None:
            continue
        other = by_time.get(moment, {})
        steps.append(
            {
                "time": moment,
                "temperature": values["T"],
                "temperature_low": values["T_p10"],
                "temperature_high": values["T_p90"],
                "ice_thickness": other.get("TotalIceH"),
                "thermocline": other.get("Thermocline"),
            }
        )
    if not steps:
        raise ValueError("the model returned no steps")
    return steps


def _rounded(value: float | None, digits: int) -> float | None:
    return None if value is None else round(value, digits)


def _tomorrow(steps: list[dict[str, Any]], now: datetime) -> dict[str, float | None]:
    """Mean, lowest and highest surface temperature of tomorrow (local day)."""
    day = (dt_util.as_local(now) + timedelta(days=1)).date()
    values = [step["temperature"] for step in steps if dt_util.as_local(step["time"]).date() == day]
    if len(values) < _MIN_DAY_STEPS:
        return {"tomorrow_mean": None, "tomorrow_min": None, "tomorrow_max": None}
    return {
        "tomorrow_mean": round(sum(values) / len(values), 2),
        "tomorrow_min": round(min(values), 2),
        "tomorrow_max": round(max(values), 2),
    }


def lake_record(lake_id: str, steps: list[dict[str, Any]], now: datetime) -> dict[str, Any]:
    """What the entities show of a lake at ``now``, from the steps read.

    The current values are those of the step nearest to now; ``fresh`` says
    whether that step lies within LAKE_STEP_MAX_AGE. The forecast lists the
    steps after it.
    """
    lake = LAKES[lake_id]
    current = min(steps, key=lambda step: abs(step["time"] - now))
    fresh = abs(current["time"] - now) <= LAKE_STEP_MAX_AGE
    forecast = [
        {
            "datetime": step["time"].isoformat(),
            "temperature": _rounded(step["temperature"], 2),
            "temperature_low": _rounded(step["temperature_low"], 2),
            "temperature_high": _rounded(step["temperature_high"], 2),
        }
        for step in steps
        if step["time"] > current["time"]
    ]
    return {
        "lake_id": lake_id,
        "depth": lake["depth"],
        "elevation": lake["elevation"],
        "model_time": current["time"].isoformat(),
        "temperature": _rounded(current["temperature"], 2),
        "temperature_low": _rounded(current["temperature_low"], 2),
        "temperature_high": _rounded(current["temperature_high"], 2),
        "ice_thickness": _rounded(current["ice_thickness"], 3),
        "thermocline": _rounded(current["thermocline"], 1),
        **_tomorrow(steps, now),
        "forecast": forecast,
        "forecast_until": steps[-1]["time"].isoformat(),
        "fresh": fresh,
    }


class SwissLakeCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    """Follows one lake of the lake model.

    Data: {"lakes": {lake_id: {...}}, "count": 1}, see lake_record().
    """

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=f"{DOMAIN}_lake",
            update_interval=timedelta(minutes=LAKE_UPDATE_INTERVAL_MINUTES),
        )
        self.lake_id: str = entry.data[CONF_LAKE]
        self.issues = IssueReporter(hass, entry.entry_id)
        self._steps: list[dict[str, Any]] | None = None
        self._read_at: datetime | None = None

    def _usable(self, now: datetime) -> bool:
        """Whether the steps already read still reach the present."""
        return bool(self._steps) and any(abs(step["time"] - now) <= LAKE_STEP_MAX_AGE for step in self._steps or [])

    async def _async_update_data(self) -> dict[str, Any]:
        now = dt_util.utcnow()
        if self.lake_id not in LAKES:
            # A lake the model no longer offers under this key cannot recover
            # on its own: say so under Repairs.
            self.issues.raise_now("lake_missing", {"lake": self.lake_id})
            raise _failed("lake_unreadable", "Lake model data unreadable", KeyError(self.lake_id))

        due = self._read_at is None or now - self._read_at >= LAKE_REFRESH_INTERVAL
        if due:
            try:
                self._steps = await async_fetch_lake(self.hass, self.lake_id, now)
            except _TRANSPORT_ERRORS as err:
                self.issues.failure("lake_unreachable", {"host": ALPLAKES_HOST})
                if not self._usable(now):
                    raise _failed("lake_unreachable", "Lake model unreachable", err) from err
                _LOGGER.debug("Lake model unreachable, continuing on the series already read: %s", err)
            except _PARSE_ERRORS as err:
                self.issues.failure("lake_unreachable", {"host": ALPLAKES_HOST})
                if not self._usable(now):
                    raise _failed("lake_unreadable", "Lake model data unreadable", err) from err
                _LOGGER.debug("Lake model answer unreadable, continuing on the series already read: %s", err)
            else:
                self._read_at = now
                self.issues.clear("lake_unreachable")

        steps = self._steps or []
        return {"lakes": {self.lake_id: lake_record(self.lake_id, steps, now)}, "count": 1}
