"""Entity names and error messages from the translation files: the names read
as before in every language, the entity ids and unique ids are the known
ones, no entity is disabled by default, and a failed update carries its
translation key."""
from __future__ import annotations

import json
from datetime import timedelta
from pathlib import Path

import aiohttp
import pytest
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.update_coordinator import UpdateFailed
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.swiss_waters.const import (
    CONF_BATHING_SITES,
    CONF_LATITUDE,
    CONF_LONGITUDE,
    CONF_MODE,
    CONF_RADIUS_KM,
    CONF_STATIONS,
    DOMAIN,
    MODE_BATHING_RADIUS,
)

from .common import HOME, Bathing, Source, lake_station, sensor_id, setup_bathing, setup_stations

COMPONENT = Path(__file__).parent.parent / "custom_components" / DOMAIN
ENTRY_ID = "01JWATERSTESTENTRY0000AB12"

# What the integration's own name table held before the names moved to the
# translation files; the wording must not change.
NAMES = {
    "temperature": ("Wassertemperatur", "Water temperature", "Température de l'eau", "Temperatura dell'acqua"),
    "water_level": ("Pegelstand", "Water level", "Niveau d'eau", "Livello dell'acqua"),
    "discharge": ("Abfluss", "Discharge", "Débit", "Portata"),
    "danger_level": ("Hochwasser-Gefahrenstufe", "Flood danger level", "Niveau de danger de crue", "Livello di pericolo di piena"),
    "trend": ("Tendenz", "Trend", "Tendance", "Tendenza"),
    "temperature_vs_usual": (
        "Wassertemperatur gegenüber üblich",
        "Water temperature vs. usual",
        "Température de l'eau par rapport à l'habituel",
        "Temperatura dell'acqua rispetto al consueto",
    ),
    "discharge_vs_usual": (
        "Abfluss gegenüber üblich", "Discharge vs. usual", "Débit par rapport à l'habituel", "Portata rispetto al consueto",
    ),
    "bathing_quality": (
        "Badewasserqualität (Saisonbeurteilung)",
        "Bathing water quality (seasonal assessment)",
        "Qualité de l'eau de baignade (évaluation saisonnière)",
        "Qualità dell'acqua di balneazione (valutazione stagionale)",
    ),
    "bathing_last_sample": ("Letzte Probenahme", "Last sampling", "Dernier prélèvement", "Ultimo campionamento"),
    "bathing_temperature": (
        "Badewassertemperatur",
        "Bathing water temperature",
        "Température de l'eau de baignade",
        "Temperatura dell'acqua di balneazione",
    ),
    # Lake model: every name says that the value is calculated.
    "lake_temperature": (
        "Wassertemperatur (berechnet)",
        "Water temperature (calculated)",
        "Température de l'eau (calculée)",
        "Temperatura dell'acqua (calcolata)",
    ),
    "lake_temperature_tomorrow": (
        "Wassertemperatur morgen (berechnet)",
        "Water temperature tomorrow (calculated)",
        "Température de l'eau demain (calculée)",
        "Temperatura dell'acqua domani (calcolata)",
    ),
    "lake_ice": (
        "Eisdicke (berechnet)",
        "Ice thickness (calculated)",
        "Épaisseur de la glace (calculée)",
        "Spessore del ghiaccio (calcolato)",
    ),
    "lake_thermocline": (
        "Tiefe der Sprungschicht (berechnet)",
        "Thermocline depth (calculated)",
        "Profondeur de la thermocline (calculée)",
        "Profondità del termoclino (calcolata)",
    ),
}
EXCEPTIONS = (
    "stations_unreachable", "stations_unreadable", "bathing_unreachable", "bathing_unreadable",
    "lake_unreachable", "lake_unreadable",
)


def _strings(name: str) -> dict:
    return json.loads((COMPONENT / name).read_text(encoding="utf-8"))


@pytest.mark.parametrize(
    ("file", "column"),
    [("translations/de.json", 0), ("translations/en.json", 1), ("strings.json", 1), ("translations/fr.json", 2), ("translations/it.json", 3)],
)
def test_the_string_files_hold_the_old_names_and_every_error_message(file: str, column: int) -> None:
    strings = _strings(file)
    assert {key: value["name"] for key, value in strings["entity"]["sensor"].items()} == {
        key: names[column] for key, names in NAMES.items()
    }
    assert set(strings["exceptions"]) == set(EXCEPTIONS)
    for key in EXCEPTIONS:
        assert "{error}" in strings["exceptions"][key]["message"]


def test_the_icons_are_the_ones_the_code_set_before() -> None:
    icons = _strings("icons.json")["entity"]
    assert {key: value["default"] for key, value in icons["sensor"].items()} == {
        "temperature": "mdi:coolant-temperature",
        "water_level": "mdi:waves-arrow-up",
        "discharge": "mdi:water-pump",
        "danger_level": "mdi:home-flood",
        "trend": "mdi:trending-neutral",
        "temperature_vs_usual": "mdi:thermometer-lines",
        "discharge_vs_usual": "mdi:water-percent",
        "bathing_quality": "mdi:swim",
        "bathing_last_sample": "mdi:calendar-clock",
        "bathing_temperature": "mdi:pool-thermometer",
        "lake_temperature": "mdi:thermometer-water",
        "lake_temperature_tomorrow": "mdi:thermometer-water",
        "lake_ice": "mdi:snowflake",
        "lake_thermocline": "mdi:arrow-collapse-down",
    }
    assert set(icons["sensor"]) == set(NAMES)  # every sensor translation key has its icon
    assert icons["sensor"]["trend"]["state"] == {
        "rising": "mdi:trending-up",
        "steady": "mdi:trending-neutral",
        "falling": "mdi:trending-down",
    }
    assert icons["geo_location"] == {"station": {"default": "mdi:waves"}}


def test_strings_json_equals_the_english_file() -> None:
    assert _strings("strings.json") == _strings("translations/en.json")


async def test_station_entities_keep_their_ids_and_names(hass: HomeAssistant, source: Source) -> None:
    hass.config.latitude, hass.config.longitude = HOME
    entry = MockConfigEntry(
        domain=DOMAIN, unique_id="radius", title="Waters", entry_id=ENTRY_ID,
        data={CONF_LATITUDE: HOME[0], CONF_LONGITUDE: HOME[1], CONF_RADIUS_KM: 30, CONF_STATIONS: []},
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    registry = er.async_get(hass)
    for key in ("temperature", "water_level", "discharge", "danger_level", "trend"):
        entity_id = f"sensor.swiss_waters_2135_{key}_ab12"
        registered = registry.async_get(entity_id)
        assert registered is not None, entity_id
        assert registered.unique_id == f"{ENTRY_ID}_2135_{key}"
        assert registered.translation_key == key
        assert registered.disabled_by is None
        assert registered.has_entity_name is True
        assert hass.states.get(entity_id).name == f"Aare – Bern, Schönau {NAMES[key][1]}"

    marker = registry.async_get("geo_location.aare_bern_schonau")
    assert marker is not None and marker.unique_id == f"{DOMAIN}_{ENTRY_ID}_2135"
    assert marker.disabled_by is None
    assert hass.states.get("geo_location.aare_bern_schonau").name == "Aare – Bern, Schönau"

    # values, units and the attributes Home Assistant does not add itself
    temperature = hass.states.get("sensor.swiss_waters_2135_temperature_ab12")
    assert temperature.state == "10.1" and temperature.attributes["unit_of_measurement"] == "°C"
    assert "icon" not in temperature.attributes  # icons.json, by translation key
    assert marker.translation_key == "station" and "icon" not in hass.states.get("geo_location.aare_bern_schonau").attributes
    assert hass.states.get("sensor.swiss_waters_2135_trend_ab12").attributes["options"] == ["rising", "steady", "falling"]


async def test_bathing_entities_keep_their_ids_and_names(hass: HomeAssistant, bathing: Bathing) -> None:
    bathing.temperatures = {"tiefenbrunnen": lake_station()}
    hass.config.latitude, hass.config.longitude = HOME
    entry = MockConfigEntry(
        domain=DOMAIN, unique_id="bathing", title="Bathing", entry_id=ENTRY_ID,
        data={CONF_MODE: MODE_BATHING_RADIUS, CONF_LATITUDE: HOME[0], CONF_LONGITUDE: HOME[1],
              CONF_RADIUS_KM: 150, CONF_BATHING_SITES: []},
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    registry = er.async_get(hass)
    expected = {
        "sensor.swiss_waters_bathing_ch1_quality_ab12": (f"{ENTRY_ID}_CH1_quality", "Marzili", "bathing_quality"),
        "sensor.swiss_waters_bathing_ch1_last_sample_ab12": (f"{ENTRY_ID}_CH1_last_sample", "Marzili", "bathing_last_sample"),
        "sensor.swiss_waters_bathing_wapo_tiefenbrunnen_temperature_ab12": (
            f"{ENTRY_ID}_wapo_tiefenbrunnen_water_temperature", "Zürichsee Tiefenbrunnen", "bathing_temperature",
        ),
    }
    for entity_id, (unique_id, device, key) in expected.items():
        registered = registry.async_get(entity_id)
        assert registered is not None, entity_id
        assert registered.unique_id == unique_id
        assert registered.translation_key == key
        assert registered.disabled_by is None
        assert hass.states.get(entity_id).name == f"{device} {NAMES[key][1]}"
    assert hass.states.get("sensor.swiss_waters_bathing_ch1_quality_ab12").state == "excellent"
    assert hass.states.get("sensor.swiss_waters_bathing_ch1_last_sample_ab12").state == "2025-09-02"


@pytest.mark.parametrize(("language", "column"), [("de", 0), ("fr", 2), ("it", 3), ("nl", 1)])
async def test_names_follow_the_language_of_home_assistant(hass: HomeAssistant, source: Source, language: str, column: int) -> None:
    hass.config.language = language
    entry = await setup_stations(hass)
    for key in ("temperature", "water_level", "discharge", "danger_level", "trend"):
        state = hass.states.get(sensor_id(hass, entry, "2135", key))
        assert state.name == f"Aare – Bern, Schönau {NAMES[key][column]}"  # "nl": English, as before


@pytest.mark.parametrize(("language", "column"), [("de", 0), ("fr", 2), ("it", 3)])
async def test_bathing_names_follow_the_language_of_home_assistant(hass: HomeAssistant, bathing: Bathing, language: str, column: int) -> None:
    hass.config.language = language
    bathing.temperatures = {"tiefenbrunnen": lake_station()}
    entry = await setup_bathing(hass, radius=150)
    assert hass.states.get(sensor_id(hass, entry, "CH1", "quality")).name == f"Marzili {NAMES['bathing_quality'][column]}"
    assert hass.states.get(sensor_id(hass, entry, "CH1", "last_sample")).name == f"Marzili {NAMES['bathing_last_sample'][column]}"
    lake = hass.states.get(sensor_id(hass, entry, "wapo_tiefenbrunnen", "water_temperature"))
    assert lake.name == f"Zürichsee Tiefenbrunnen {NAMES['bathing_temperature'][column]}"


@pytest.mark.parametrize(
    ("error", "key", "message"),
    [
        (aiohttp.ClientError("down"), "stations_unreachable", "FOEN hydrological data unreachable: down"),
        (ValueError("html"), "stations_unreadable", "FOEN hydrological data unreadable: html"),
    ],
)
async def test_a_failed_station_update_is_translated(hass: HomeAssistant, source: Source, error, key: str, message: str) -> None:
    entry = await setup_stations(hass)
    source.error = error
    with pytest.raises(UpdateFailed) as raised:
        await entry.runtime_data._async_update_data()
    assert raised.value.translation_domain == DOMAIN
    assert raised.value.translation_key == key
    assert raised.value.translation_placeholders == {"error": str(error)}
    assert raised.value.args[0] == message  # the plain text the log had before


@pytest.mark.parametrize(
    ("error", "key", "message"),
    [
        (TimeoutError("slow"), "bathing_unreachable", "FOEN bathing water data unreachable: slow"),
        (TypeError("no list"), "bathing_unreadable", "FOEN bathing water data unreadable: no list"),
    ],
)
async def test_a_failed_bathing_update_is_translated(hass: HomeAssistant, bathing: Bathing, error, key: str, message: str, freezer) -> None:
    entry = await setup_bathing(hass)
    bathing.error = error
    freezer.tick(timedelta(hours=25))  # the assessment is read once a day
    with pytest.raises(UpdateFailed) as raised:
        await entry.runtime_data._async_update_data()
    assert raised.value.translation_domain == DOMAIN
    assert raised.value.translation_key == key
    assert raised.value.translation_placeholders == {"error": str(error)}
    assert raised.value.args[0] == message
