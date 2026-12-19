"""The bathing temperatures of wiewarm.ch: reading the list, and the basins
of an entry on a faked list."""
from __future__ import annotations

from datetime import timedelta
from unittest.mock import patch

import aiohttp
import pytest
from homeassistant import config_entries
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.swiss_waters.const import (
    CONF_BATHING_SITE,
    CONF_BATHING_SITES,
    CONF_LATITUDE,
    CONF_LONGITUDE,
    CONF_MODE,
    CONF_RADIUS_KM,
    CONF_WIEWARM,
    DOMAIN,
    MODE_BATHING_FAVORITE,
    MODE_BATHING_RADIUS,
    WIEWARM_ATTRIBUTION,
    WIEWARM_REFRESH_INTERVAL,
    WIEWARM_URL,
)
from custom_components.swiss_waters.wiewarm import async_fetch_wiewarm as REAL_FETCH  # before the fixture replaces it
from custom_components.swiss_waters.wiewarm import is_wiewarm, parse

from .common import HOME, SITES, Bathing, refresh, sensor_id, stamp

FLOW = "custom_components.swiss_waters.config_flow."

# Shaped like the answer of /api/v1/bad.json
ANSWER = [
    {
        "badid": "17", "badname": "Marzili", "kanton": "BE", "plz": "3005", "ort": "Bern",
        "long": "7447000", "lat": "46942000",
        "becken": {
            "Aare": {"beckenid": "40", "beckenname": "Aare", "temp": "17.4", "date": "2026-07-01 08:15:00",
                     "typ": "Fluss", "status": "geöffnet"},
            "Schwimmbecken": {"beckenid": "41", "beckenname": "Schwimmbecken", "temp": "22.0",
                              "date": "2026-07-01 08:15:00.123456", "typ": "Freibad", "status": "geöffnet"},
            "Leer": {"beckenid": "42", "beckenname": "Leer", "temp": "", "date": "2026-07-01 08:15:00", "typ": "Freibad"},
            "Ohne Zeit": {"beckenid": "43", "beckenname": "Ohne Zeit", "temp": "20", "date": "", "typ": "Freibad"},
        },
    },
    {
        "badid": "115", "badname": "Lido", "kanton": "TI", "plz": "", "ort": "", "long": None, "lat": None,
        "becken": {"Lago": {"beckenid": "267", "beckenname": "Lago", "temp": "22.0", "date": "2008-09-01 07:36:58",
                            "typ": "See", "status": "geöffnet"}},
    },
    {"badid": "9", "badname": "Strandbad", "ort": "Thun", "long": "7630000", "lat": "46750000",
     "becken": {"Strandbad": {"beckenid": "5", "beckenname": "Strandbad", "temp": "19.5", "date": "2026-07-01 07:00:00", "typ": "See"}}},
    {"badid": "1", "badname": "Kaputt", "becken": []},
    "nonsense",
]


def basin(site_id: str = "wiewarm_41", minutes_ago: float = 60, **changes) -> dict:
    """A basin as the reader returns it."""
    base = {
        "site_id": site_id, "name": "Marzili Bern – Schwimmbecken", "bath": "Marzili", "basin": "Schwimmbecken",
        "place": "Bern", "canton": "BE", "latitude": 46.942, "longitude": 7.447, "water_temperature": 22.0,
        "measurement_time": stamp(minutes_ago), "kind": "outdoor_pool", "status": "geöffnet", "source": "wiewarm.ch",
    }
    base.update(changes)
    return base


async def _setup(hass: HomeAssistant, radius: float = 10, favorites: list[str] | None = None, wiewarm: bool = True) -> MockConfigEntry:
    hass.config.latitude, hass.config.longitude = HOME
    entry = MockConfigEntry(
        domain=DOMAIN, unique_id="bathing", title="Bathing",
        data={CONF_MODE: MODE_BATHING_FAVORITE if favorites else MODE_BATHING_RADIUS, CONF_LATITUDE: HOME[0],
              CONF_LONGITUDE: HOME[1], CONF_RADIUS_KM: radius, CONF_BATHING_SITES: favorites or [], CONF_WIEWARM: wiewarm},
    )
    entry.add_to_hass(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


def test_reading_the_list() -> None:
    sites = parse(ANSWER)
    assert set(sites) == {"wiewarm_40", "wiewarm_41", "wiewarm_267", "wiewarm_5"}  # no value or no time: left out
    pool = sites["wiewarm_41"]
    assert pool["name"] == "Marzili Bern – Schwimmbecken" and pool["kind"] == "outdoor_pool"
    assert pool["latitude"] == pytest.approx(46.942) and pool["longitude"] == pytest.approx(7.447)
    assert pool["water_temperature"] == 22.0 and pool["status"] == "geöffnet"
    # Swiss local time without a zone: in summer two hours ahead of UTC
    assert dt_util.parse_datetime(pool["measurement_time"]).astimezone(dt_util.UTC).hour == 6
    assert sites["wiewarm_40"]["kind"] == "river" and sites["wiewarm_40"]["name"] == "Marzili Bern – Aare"
    lido = sites["wiewarm_267"]
    assert lido["latitude"] is None and lido["name"] == "Lido"  # one basin: the bath's name is enough
    assert sites["wiewarm_5"]["name"] == "Strandbad Thun" and sites["wiewarm_5"]["status"] is None
    assert is_wiewarm("wiewarm_5") and not is_wiewarm("wapo_tiefenbrunnen")
    with pytest.raises(ValueError):
        parse({"code": 404})


async def test_basins_inside_the_radius(hass: HomeAssistant, bathing: Bathing, basins: dict) -> None:
    basins.update({
        "wiewarm_41": basin(),
        "wiewarm_5": basin("wiewarm_5", name="Strandbad Thun", latitude=46.75, longitude=7.63),  # 25 km away
        "wiewarm_267": basin("wiewarm_267", name="Lido", latitude=None, longitude=None),  # no place: never in a radius
        "wiewarm_77": basin("wiewarm_77", name="Winterschlaf", minutes_ago=60 * 24 * 90),  # closed for the winter
    })
    entry = await _setup(hass, radius=10)
    pool = hass.states.get(sensor_id(hass, entry, "wiewarm_41", "water_temperature"))
    assert pool.state == "22.0" and pool.attributes["attribution"] == WIEWARM_ATTRIBUTION
    assert pool.attributes["kind"] == "outdoor_pool" and pool.attributes["status"] == "geöffnet"
    assert pool.attributes["source"] == "wiewarm.ch" and pool.attributes["distance_km"] < 1
    for other in ("wiewarm_5", "wiewarm_267", "wiewarm_77"):
        assert sensor_id(hass, entry, other, "water_temperature") is None
    # the official sites are still there
    assert hass.states.get(sensor_id(hass, entry, "CH1", "quality")).state == "excellent"

    # the bath stops reporting: after two days no longer shown as current, but it stays
    basins["wiewarm_41"] = basin(minutes_ago=60 * 49)
    await refresh(hass, entry)
    assert hass.states.get(sensor_id(hass, entry, "wiewarm_41", "water_temperature")).state == "unavailable"
    basins["wiewarm_41"] = basin(minutes_ago=60 * 24 * 40)
    await refresh(hass, entry)
    assert hass.states.get(sensor_id(hass, entry, "wiewarm_41", "water_temperature")).state == "unavailable"
    basins["wiewarm_41"] = basin(water_temperature=23.5)
    await refresh(hass, entry)
    assert hass.states.get(sensor_id(hass, entry, "wiewarm_41", "water_temperature")).state == "23.5"

    # wiewarm.ch down: the official data goes on
    basins["error"] = aiohttp.ClientError("down")
    await refresh(hass, entry)
    assert entry.runtime_data.last_update_success
    assert hass.states.get(sensor_id(hass, entry, "wiewarm_41", "water_temperature")).state == "unavailable"
    assert hass.states.get(sensor_id(hass, entry, "CH1", "quality")).state == "excellent"


async def test_an_overview_without_the_switch_has_no_basins(hass: HomeAssistant, bathing: Bathing, basins: dict) -> None:
    basins["wiewarm_41"] = basin()
    entry = await _setup(hass, radius=10, wiewarm=False)
    assert sensor_id(hass, entry, "wiewarm_41", "water_temperature") is None


async def test_a_basin_as_a_favourite(hass: HomeAssistant, bathing: Bathing, basins: dict) -> None:
    basins["wiewarm_267"] = basin("wiewarm_267", name="Lido", latitude=None, longitude=None, minutes_ago=60 * 24 * 90)
    entry = await _setup(hass, radius=0, favorites=["wiewarm_267"], wiewarm=False)
    lido = hass.states.get(sensor_id(hass, entry, "wiewarm_267", "water_temperature"))
    assert lido.state == "unavailable"  # taken up although old, and not shown as current
    basins["wiewarm_267"] = basin("wiewarm_267", name="Lido", latitude=None, longitude=None, water_temperature=21.0)
    await refresh(hass, entry)
    lido = hass.states.get(sensor_id(hass, entry, "wiewarm_267", "water_temperature"))
    assert lido.state == "21.0" and lido.attributes["distance_km"] is None


async def _sites(hass):
    return {k: dict(v) for k, v in SITES.items()}


async def test_setup_with_and_without_the_basins(hass: HomeAssistant, enable_custom_integrations, basins: dict) -> None:
    basins["wiewarm_41"] = basin()
    with patch(FLOW + "async_fetch_sites", side_effect=_sites):
        result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
        result = await hass.config_entries.flow.async_configure(result["flow_id"], {CONF_MODE: MODE_BATHING_RADIUS})
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {CONF_LATITUDE: 46.948, CONF_LONGITUDE: 7.447, CONF_RADIUS_KM: 10, CONF_WIEWARM: False}
        )
        assert result["type"] is FlowResultType.CREATE_ENTRY and result["data"][CONF_WIEWARM] is False

        # a bath of wiewarm.ch as a favourite, marked as such in the picker
        result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
        result = await hass.config_entries.flow.async_configure(result["flow_id"], {CONF_MODE: MODE_BATHING_FAVORITE})
        options = result["data_schema"].schema[CONF_BATHING_SITE].config["options"]
        assert {"value": "wiewarm_41", "label": "Marzili Bern – Schwimmbecken (wiewarm.ch)"} in options
        result = await hass.config_entries.flow.async_configure(result["flow_id"], {CONF_BATHING_SITE: "wiewarm_41"})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["data"][CONF_BATHING_SITES] == ["wiewarm_41"] and result["result"].unique_id == "bathing_wiewarm_41"


async def test_the_picker_works_without_wiewarm(hass: HomeAssistant, enable_custom_integrations, basins: dict) -> None:
    basins["error"] = aiohttp.ClientError("down")
    with patch(FLOW + "async_fetch_sites", side_effect=_sites):
        result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
        result = await hass.config_entries.flow.async_configure(result["flow_id"], {CONF_MODE: MODE_BATHING_FAVORITE})
        options = result["data_schema"].schema[CONF_BATHING_SITE].config["options"]
    assert any(o["value"] == "CH1" for o in options) and not any(o["value"].startswith("wiewarm_") for o in options)


async def test_the_list_is_read_once_and_shared(hass: HomeAssistant, aioclient_mock, freezer) -> None:
    aioclient_mock.get(WIEWARM_URL, json=ANSWER)
    first = await REAL_FETCH(hass)
    assert set(first) == {"wiewarm_40", "wiewarm_41", "wiewarm_267", "wiewarm_5"}
    assert await REAL_FETCH(hass) is first and aioclient_mock.call_count == 1  # shared, not read again
    assert aioclient_mock.mock_calls[0][3]["User-Agent"].startswith("SwissWatersHomeAssistant/")
    freezer.tick(WIEWARM_REFRESH_INTERVAL + timedelta(minutes=1))
    await REAL_FETCH(hass)
    assert aioclient_mock.call_count == 2
