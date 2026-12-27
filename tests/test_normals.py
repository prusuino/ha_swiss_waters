"""What is usual for the season: the means out of the monthly series, the line
between two months, the sensors, and how sparingly the series are read."""
from __future__ import annotations

from datetime import datetime, timedelta
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from aiohttp import ClientError
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from homeassistant.util import dt as dt_util

from custom_components.swiss_waters import normals as n
from custom_components.swiss_waters.const import DOMAIN, FOEN_DATA_URL

from .common import refresh, sensor_id, setup_stations, station

FLAT = {
    "temperature": {"means": [8.0] * 12, "from": 1996, "to": 2025},
    "discharge": {"means": [100.0] * 12, "from": 1996, "to": 2025},
}
STORE = f"{DOMAIN}.normals"


def _series(parameter: str, first: int, last: int, value=lambda year, month: float(month)) -> list[dict]:
    """Monthly means as the FOEN gives them: stamped with the month's beginning in winter time."""
    return [
        {
            "timestamp": (datetime(year, month, 1) - timedelta(hours=1)).isoformat() + "Z",
            "value": value(year, month),
            "parameterName": parameter,
        }
        for year in range(first, last + 1)
        for month in range(1, 13)
    ]


def test_the_mean_of_each_month_over_the_last_complete_years() -> None:
    rows = [
        *_series("WT", 1970, 2025, lambda year, month: month + (100 if year < 1996 else 0)),  # the old years do not count
        *_series("WT", 2026, 2026, lambda year, month: 99.0),  # nor does the running one
        *_series("Q", 2018, 2025),  # too short a series
        {"timestamp": "2020-01-01T00:00:00Z", "value": None, "parameterName": "WT"},
        {"timestamp": "2020-01-01T00:00:00Z", "value": 1.0, "parameterName": "W"},
    ]
    assert n.monthly_normals(rows, 2026) == {
        "temperature": {"means": [float(month) for month in range(1, 13)], "from": 1996, "to": 2025}
    }
    # a series that never had a February is no yardstick
    assert n.monthly_normals([row for row in rows if not row["timestamp"][5:].startswith("01-31")], 2026) == {}


def test_the_usual_value_moves_on_a_line_between_two_months() -> None:
    means = [float(month) for month in range(1, 13)]
    assert n.usual_value(means, datetime(2026, 6, 15, 12)) == pytest.approx(6, abs=0.05)
    last, first = n.usual_value(means, datetime(2026, 6, 30)), n.usual_value(means, datetime(2026, 7, 1))
    assert last == pytest.approx(6.5, abs=0.05) and first == pytest.approx(6.5, abs=0.05) and last < first
    # over the turn of the year December and January are neighbours
    assert n.usual_value(means, datetime(2026, 12, 31)) == pytest.approx(6.5, abs=0.2)
    assert n.usual_value(means, datetime(2026, 1, 1)) == pytest.approx(6.5, abs=0.2)


def test_the_reading_against_the_usual() -> None:
    now = datetime(2026, 12, 27)
    found = n.compare({"temperature": 10.04, "discharge": 60.0}, FLAT, now)
    assert found["temperature"] == {"value": 2.0, "usual": 8.0, "period": "1996–2025"}
    assert found["discharge"] == {"value": 60.0, "usual": 100, "period": "1996–2025"}
    assert n.compare({"temperature": None}, FLAT, now)["temperature"]["value"] is None
    dry = {"discharge": {**FLAT["discharge"], "means": [0.0] * 12}}
    assert n.compare({"discharge": 1.0}, dry, now)["discharge"]["value"] is None


async def test_a_favorite_gets_both_sensors(hass: HomeAssistant, source, monthly_means, hass_storage) -> None:
    monthly_means["2135"] = FLAT
    entry = await setup_stations(hass, favorites=["2135"])
    await hass.async_block_till_done(wait_background_tasks=True)
    warmer = hass.states.get(sensor_id(hass, entry, "2135", "temperature_vs_usual"))
    assert (warmer.state, warmer.attributes["unit_of_measurement"]) == ("2.1", "°C")
    assert {key: warmer.attributes[key] for key in ("usual", "current", "period")} == {"usual": 8.0, "current": 10.1, "period": "1996–2025"}
    assert "device_class" not in warmer.attributes
    flow = hass.states.get(sensor_id(hass, entry, "2135", "discharge_vs_usual"))
    assert (flow.state, flow.attributes["unit_of_measurement"]) == ("126.0", "%")

    # read once, then kept: not at the next refresh, and not after a reload
    await refresh(hass, entry)
    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done(wait_background_tasks=True)
    assert monthly_means["reads"].call_count == 1
    assert hass.states.get(warmer.entity_id).state == "2.1"
    assert "2135" in hass_storage[STORE]["data"]

    # a stale station has no comparison either
    source.stations = {"2135": station(fresh=False)}
    await refresh(hass, entry)
    assert hass.states.get(warmer.entity_id).state == "unavailable"

    # the last entry takes the means with it
    await hass.config_entries.async_remove(entry.entry_id)
    await hass.async_block_till_done()
    assert STORE not in hass_storage


async def test_in_a_radius_they_are_there_but_off(hass: HomeAssistant, source, monthly_means) -> None:
    monthly_means["2135"] = {"temperature": FLAT["temperature"]}
    entry = await setup_stations(hass)
    await hass.async_block_till_done(wait_background_tasks=True)
    registry = er.async_get(hass)
    known = registry.async_get(sensor_id(hass, entry, "2135", "temperature_vs_usual"))
    assert known.disabled_by is er.RegistryEntryDisabler.INTEGRATION
    assert sensor_id(hass, entry, "2135", "discharge_vs_usual") is None  # no series long enough


async def test_a_station_without_a_long_series_is_not_asked_for_again(hass: HomeAssistant, source, monthly_means) -> None:
    entry = await setup_stations(hass, favorites=["2135"])
    await hass.async_block_till_done(wait_background_tasks=True)
    await refresh(hass, entry)
    await hass.async_block_till_done(wait_background_tasks=True)
    assert monthly_means["reads"].call_count == 1
    assert sensor_id(hass, entry, "2135", "temperature_vs_usual") is None


async def test_failures_never_touch_the_readings(hass: HomeAssistant, source, monthly_means, freezer) -> None:
    source.stations = {number: station(number) for number in ("2135", "2029", "2091")}
    monthly_means["2135"] = ClientError("down")
    entry = await setup_stations(hass, favorites=["2135", "2029", "2091"])
    await hass.async_block_till_done(wait_background_tasks=True)
    assert monthly_means["reads"].call_count == 1  # the service is down: the others are not tried
    assert hass.states.get(sensor_id(hass, entry, "2135", "temperature")).state == "10.1"

    # an answer that cannot be read only concerns its own station
    monthly_means |= {"2029": ValueError("odd"), "2091": FLAT}
    normals = n.get_normals(hass)
    assert await normals.async_ensure(["2135", "2029", "2091"]) is True
    assert monthly_means["reads"].call_count == 3  # 2135 rests
    assert normals.of("2091") == FLAT and normals.of("2029") == {}
    freezer.tick(n.RETRY + timedelta(minutes=1))
    monthly_means |= {"2135": FLAT, "2029": FLAT}
    assert await normals.async_ensure(["2135", "2029", "2091"]) is True
    assert monthly_means["reads"].call_count == 5
    freezer.tick(n.KEEP)
    assert await normals.async_ensure(["2091"]) is True  # after three months they are read again


async def test_a_damaged_store_is_read_again(hass: HomeAssistant, source, monthly_means, hass_storage, caplog) -> None:
    hass_storage[STORE] = {"version": 1, "key": STORE, "data": {"2135": {"normals": {}}}}
    monthly_means["2135"] = FLAT
    entry = await setup_stations(hass, favorites=["2135"])
    await hass.async_block_till_done(wait_background_tasks=True)
    assert "not usable" in caplog.text
    assert hass.states.get(sensor_id(hass, entry, "2135", "temperature_vs_usual")).state == "2.1"


async def test_the_request(hass: HomeAssistant) -> None:
    """One question with the number of the station and nothing else."""
    answer = MagicMock()
    answer.json = AsyncMock(return_value={"data": {"water": {"observations": {"data_1month_mean": _series("WT", 1990, 2030)}}}})
    session = MagicMock()
    session.post.return_value.__aenter__ = AsyncMock(return_value=answer)
    session.post.return_value.__aexit__ = AsyncMock(return_value=False)
    read = ORIGINAL_READ
    with patch.object(n, "async_get_clientsession", return_value=session):
        found = await read(n.Normals(hass), "2135")
    assert found["temperature"]["to"] == dt_util.now().year - 1
    (url,), sent = session.post.call_args
    assert url == FOEN_DATA_URL and sent["json"]["variables"] == {"no": "2135"}


# Taken before the fixture of conftest.py replaces it.
ORIGINAL_READ = n.Normals._async_read
