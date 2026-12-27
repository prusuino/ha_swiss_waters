"""Sensors per monitoring station: water temperature, water level, discharge,
flood danger level — per bathing site: quality class, last sampling, or
the live lake temperature — and per lake of the lake model: calculated
surface temperature now and tomorrow, ice thickness and thermocline depth.

Sensors are added as soon as their station or site shows up in the
coordinator data, and a measure a station starts reporting later (e.g. a
temperature probe that was silent at setup) gets its sensor on that update —
no reload needed. A measure a station never reports gets no entity.

Sensors are never removed from here on purpose: the network changes rarely,
a station that drops out of the feed is usually back after maintenance, and
its sensors read unavailable meanwhile. Removing a station that is gone for
good is left to the user (delete the device), so nothing the user customised
is thrown away by an automatic clean-up. The geo_location platform follows
the same rule.

Suggested entity ids end in a per-entry discriminator (device.entry_suffix)
so a station that is part of two entries gets distinct ids. Home Assistant
applies a suggested id only when it registers an entity for the first time;
existing entities keep the id they have.
"""
from __future__ import annotations

from datetime import date
from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorStateClass,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import PERCENTAGE, UnitOfLength, UnitOfTemperature
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.typing import StateType
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from homeassistant.util import slugify

from .bathing import QUALITY_CLASSES
from .const import ATTRIBUTION, BATHING_ATTRIBUTION, CONF_STATIONS, DOMAIN, LAKE_ATTRIBUTION, WIEWARM_ATTRIBUTION
from .coordinator import SwissWatersCoordinator
from .device import bathing_device_info, entry_suffix, lake_device_info, station_device_info
from .localization import bathing_quality_text, danger_scale, t
from .trend import MEASURES as TREND_MEASURES
from .trend import TRENDS, station_trend
from .wiewarm import is_wiewarm

# The coordinator fetches the data; entities never call the services themselves.
PARALLEL_UPDATES = 0

# (data_key, translation_key, device_class, state_class, unit, precision)
# The icons are in icons.json, by translation key.
_MEASURES = [
    ("temperature", "temperature", SensorDeviceClass.TEMPERATURE,
     SensorStateClass.MEASUREMENT, UnitOfTemperature.CELSIUS, 1),
    ("water_level", "water_level", None,
     SensorStateClass.MEASUREMENT, "m", 2),
    ("discharge", "discharge", None,
     SensorStateClass.MEASUREMENT, "m³/s", 1),
    ("danger_level", "danger_level", None,
     None, None, 0),
]


def _new_station_entities(
    hass: HomeAssistant,
    coordinator: Any,
    entry: ConfigEntry,
    known: set[tuple[str, str]],
) -> list[SensorEntity]:
    """Sensors for station measures not yet known; marks them as known."""
    entities: list[SensorEntity] = []
    for station in (coordinator.data or {}).get("stations", {}).values():
        for measure in _MEASURES:
            data_key = measure[0]
            key = (station["station_id"], data_key)
            if key in known:
                continue
            if data_key != "danger_level" and station.get(data_key) is None:
                continue
            known.add(key)
            entities.append(SwissWatersSensor(hass, coordinator, entry, station, *measure))
        # One trend sensor per station that reports a level or a discharge.
        key = (station["station_id"], "trend")
        if key not in known and (station.get("water_level") is not None or station.get("discharge") is not None):
            known.add(key)
            entities.append(SwissWatersTrendSensor(hass, coordinator, entry, station))
        # Against the usual of the season, where the station has a long enough series.
        for measure_key in station.get("seasonal") or {}:
            key = (station["station_id"], f"{measure_key}_vs_usual")
            if key not in known and station.get(measure_key) is not None:
                known.add(key)
                entities.append(SwissWatersSeasonalSensor(hass, coordinator, entry, station, measure_key))
    return entities


def _new_bathing_entities(
    hass: HomeAssistant,
    coordinator: Any,
    entry: ConfigEntry,
    known: set[tuple[str, str]],
) -> list[SensorEntity]:
    """Sensors for bathing sites not yet known; marks them as known."""
    entities: list[SensorEntity] = []
    for site in (coordinator.data or {}).get("sites", {}).values():
        wanted: list[tuple[str, type[SwissBathingTemperatureSensor | SwissBathingQualitySensor | SwissBathingSampleDateSensor]]]
        if site.get("water_temperature") is not None:
            wanted = [("water_temperature", SwissBathingTemperatureSensor)]
        else:
            wanted = [
                ("quality", SwissBathingQualitySensor),
                ("last_sample", SwissBathingSampleDateSensor),
            ]
        for suffix, entity_class in wanted:
            key = (site["site_id"], suffix)
            if key in known:
                continue
            known.add(key)
            entities.append(entity_class(hass, coordinator, entry, site))
    return entities


# Lake model: (data_key, unique-id suffix and translation key, device_class,
# unit, shown unit, precision)
_LAKE_MEASURES = [
    ("temperature", "lake_temperature", SensorDeviceClass.TEMPERATURE,
     UnitOfTemperature.CELSIUS, None, 1),
    ("tomorrow_mean", "lake_temperature_tomorrow", SensorDeviceClass.TEMPERATURE,
     UnitOfTemperature.CELSIUS, None, 1),
    ("ice_thickness", "lake_ice", SensorDeviceClass.DISTANCE,
     UnitOfLength.METERS, UnitOfLength.CENTIMETERS, 0),
    ("thermocline", "lake_thermocline", SensorDeviceClass.DISTANCE,
     UnitOfLength.METERS, None, 1),
]


def _new_lake_entities(
    hass: HomeAssistant,
    coordinator: Any,
    entry: ConfigEntry,
    known: set[tuple[str, str]],
) -> list[SensorEntity]:
    """The sensors of a lake not yet known; marks them as known."""
    entities: list[SensorEntity] = []
    for lake in (coordinator.data or {}).get("lakes", {}).values():
        for measure in _LAKE_MEASURES:
            key = (lake["lake_id"], measure[1])
            if key in known:
                continue
            known.add(key)
            entities.append(SwissLakeSensor(hass, coordinator, entry, lake["lake_id"], *measure))
    return entities


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    from . import is_bathing_entry, is_lake_entry

    coordinator = entry.runtime_data
    if is_lake_entry(entry):
        builder = _new_lake_entities
    elif is_bathing_entry(entry):
        builder = _new_bathing_entities
    else:
        builder = _new_station_entities
    known: set[tuple[str, str]] = set()

    @callback
    def _sync_entities() -> None:
        new_entities = builder(hass, coordinator, entry, known)
        if new_entities:
            async_add_entities(new_entities)

    entry.async_on_unload(coordinator.async_add_listener(_sync_entities))
    _sync_entities()


class SwissWatersSensor(CoordinatorEntity[SwissWatersCoordinator], SensorEntity):
    # The entity name holds only the measure ("Water temperature") and comes
    # from the translation files (entity.sensor.<key>.name); Home Assistant
    # prepends the station device name ("Aare – Murgenthal") automatically.
    _attr_has_entity_name = True
    _attr_attribution = ATTRIBUTION

    def __init__(
        self,
        hass: HomeAssistant,
        coordinator: SwissWatersCoordinator,
        entry: ConfigEntry,
        station: dict[str, Any],
        data_key: str,
        translation_key: str,
        device_class: SensorDeviceClass | None,
        state_class: SensorStateClass | None,
        unit: str | None,
        precision: int,
    ) -> None:
        super().__init__(coordinator)
        self._hass_ref = hass
        self._station_id = station["station_id"]
        self._data_key = data_key
        self._attr_translation_key = translation_key
        self._attr_unique_id = f"{entry.entry_id}_{self._station_id}_{data_key}"
        self.entity_id = (
            f"sensor.swiss_waters_{self._station_id}_{data_key}_{entry_suffix(entry)}"
        )
        self._attr_device_info = station_device_info(hass, entry, station)
        self._attr_device_class = device_class
        self._attr_state_class = state_class
        self._attr_native_unit_of_measurement = unit
        self._attr_suggested_display_precision = precision

    def _station(self) -> dict[str, Any]:
        result: dict[str, Any] = (self.coordinator.data or {}).get("stations", {}).get(self._station_id, {})
        return result

    @property
    def available(self) -> bool:
        """Unavailable while the source is unreachable, while the station is
        missing from the feed, and once its latest reading is older than the
        freshness limit (HYDRO_MAX_AGE) — a stale value is not a current one."""
        station = self._station()
        return super().available and bool(station) and station.get("fresh", False)

    @property
    def native_value(self) -> StateType:
        return self._station().get(self._data_key)

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        station = self._station()
        attrs = {
            "station_id": self._station_id,
            "water_body": station.get("water_body"),
            "measurement_time": station.get("measurement_time"),
            "distance_km": station.get("distance_km"),
        }
        if self._data_key == "danger_level":
            attrs["danger_scale"] = danger_scale(self._hass_ref)
        if self._data_key in TREND_MEASURES:
            trend = (station.get("trends") or {}).get(self._data_key) or {}
            attrs["trend"] = trend.get("trend")
            attrs["change_per_hour"] = trend.get("change_per_hour")
        return attrs


class SwissWatersTrendSensor(CoordinatorEntity[SwissWatersCoordinator], SensorEntity):
    """Whether the water at a station is rising, steady or falling.

    Taken from the water level, or from the discharge at a station without a
    level: the newest reading against the one of about an hour before (see
    trend.py). Unknown until half an hour of readings has come in for a new
    station or after a long pause, unavailable like the other sensors while the station is stale.
    """

    _attr_has_entity_name = True
    _attr_attribution = ATTRIBUTION
    _attr_device_class = SensorDeviceClass.ENUM
    _attr_options = TRENDS
    _attr_translation_key = "trend"

    def __init__(self, hass: HomeAssistant, coordinator: SwissWatersCoordinator, entry: ConfigEntry, station: dict[str, Any]) -> None:
        super().__init__(coordinator)
        self._hass_ref = hass
        self._station_id = station["station_id"]
        self._attr_unique_id = f"{entry.entry_id}_{self._station_id}_trend"
        self.entity_id = f"sensor.swiss_waters_{self._station_id}_trend_{entry_suffix(entry)}"
        self._attr_device_info = station_device_info(hass, entry, station)

    def _station(self) -> dict[str, Any]:
        result: dict[str, Any] = (self.coordinator.data or {}).get("stations", {}).get(self._station_id, {})
        return result

    @property
    def available(self) -> bool:
        station = self._station()
        return super().available and bool(station) and station.get("fresh", False)

    @property
    def native_value(self) -> StateType:
        return station_trend(self._station())[0]

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        station = self._station()
        trend, basis = station_trend(station)
        trends = station.get("trends") or {}
        return {
            "station_id": self._station_id,
            "trend_text": t(f"trend_{trend}", self._hass_ref) if trend else None,
            "based_on": basis,
            "change_per_hour": (trends.get(basis) or {}).get("change_per_hour") if basis else None,
            "water_level": (trends.get("water_level") or {}).get("trend"),
            "discharge": (trends.get("discharge") or {}).get("trend"),
            "temperature": (trends.get("temperature") or {}).get("trend"),
            "measurement_time": station.get("measurement_time"),
        }


class SwissWatersSeasonalSensor(CoordinatorEntity[SwissWatersCoordinator], SensorEntity):
    """The reading against what is usual for the season: how many degrees
    warmer or colder, or the discharge in percent of the usual one (see
    normals.py). On for a favorite station, off at first for those of a radius."""

    _attr_has_entity_name = True
    _attr_attribution = ATTRIBUTION
    _attr_state_class = SensorStateClass.MEASUREMENT

    def __init__(
        self, hass: HomeAssistant, coordinator: SwissWatersCoordinator, entry: ConfigEntry, station: dict[str, Any], measure: str
    ) -> None:
        super().__init__(coordinator)
        self._station_id = station["station_id"]
        self._measure = measure
        self._attr_translation_key = f"{measure}_vs_usual"
        self._attr_unique_id = f"{entry.entry_id}_{self._station_id}_{measure}_vs_usual"
        self.entity_id = f"sensor.swiss_waters_{self._station_id}_{measure}_vs_usual_{entry_suffix(entry)}"
        self._attr_device_info = station_device_info(hass, entry, station)
        # A difference: without a device class, so that nobody converts it like a temperature.
        self._attr_native_unit_of_measurement = UnitOfTemperature.CELSIUS if measure == "temperature" else PERCENTAGE
        self._attr_suggested_display_precision = 1 if measure == "temperature" else 0
        self._attr_entity_registry_enabled_default = self._station_id in (entry.data.get(CONF_STATIONS) or [])

    def _station(self) -> dict[str, Any]:
        result: dict[str, Any] = (self.coordinator.data or {}).get("stations", {}).get(self._station_id, {})
        return result

    def _seasonal(self) -> dict[str, Any]:
        result: dict[str, Any] = (self._station().get("seasonal") or {}).get(self._measure) or {}
        return result

    @property
    def available(self) -> bool:
        return super().available and bool(self._station().get("fresh", False)) and bool(self._seasonal())

    @property
    def native_value(self) -> StateType:
        result: StateType = self._seasonal().get("value")
        return result

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        seasonal = self._seasonal()
        return {
            "station_id": self._station_id,
            "usual": seasonal.get("usual"),
            "current": self._station().get(self._measure),
            "period": seasonal.get("period"),
        }


class SwissBathingQualitySensor(CoordinatorEntity, SensorEntity):
    """Bathing water quality class of one official bathing site.

    The state is the EU Bathing Water Directive class of the most recently
    reported season (excellent / good / sufficient / poor) — a seasonal
    assessment by the cantons, not a live reading. Unavailable while the
    site has no sample within the assessment period: no samples, no
    assessment.
    """

    _attr_has_entity_name = True
    _attr_attribution = BATHING_ATTRIBUTION
    _attr_device_class = SensorDeviceClass.ENUM
    _attr_translation_key = "bathing_quality"

    def __init__(self, hass: HomeAssistant, coordinator: Any, entry: ConfigEntry, site: dict[str, Any]) -> None:
        super().__init__(coordinator)
        self._hass_ref = hass
        self._site_id = site["site_id"]
        self._attr_unique_id = f"{entry.entry_id}_{self._site_id}_quality"
        self.entity_id = (
            f"sensor.swiss_waters_bathing_{slugify(self._site_id)}_quality_{entry_suffix(entry)}"
        )
        self._attr_device_info = bathing_device_info(hass, entry, site)
        self._attr_options = list(QUALITY_CLASSES)

    def _site(self) -> dict[str, Any]:
        result: dict[str, Any] = (self.coordinator.data or {}).get("sites", {}).get(self._site_id, {})
        return result

    @property
    def available(self) -> bool:
        site = self._site()
        return super().available and bool(site) and site.get("fresh", False)

    @property
    def native_value(self) -> StateType:
        return self._site().get("quality")

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        site = self._site()
        values = site.get("last_values") or {}
        sampled = site.get("last_sample_date")
        return {
            "site_id": self._site_id,
            "quality_text": bathing_quality_text(site.get("quality"), self._hass_ref),
            "note": t("bathing_not_live", self._hass_ref, date=sampled or "?"),
            "live": False,
            "season": site.get("season"),
            "last_sample_date": site.get("last_sample_date"),
            "e_coli": values.get("E.coli"),
            "enterococci": values.get("Enterokokken"),
            "sample_count": site.get("sample_count"),
            "canton": site.get("canton"),
            "distance_km": site.get("distance_km"),
        }


class SwissBathingTemperatureSensor(CoordinatorEntity, SensorEntity):
    """Bathing water temperature of a lake station or of a basin of wiewarm.ch.

    Unavailable once the latest reading is older than the limit of its
    source (BATHING_TEMP_MAX_AGE, WIEWARM_MAX_AGE), so a station that went
    silent, or a bath that stopped reporting, is not shown with a stale
    temperature as if it were current.
    """

    _attr_has_entity_name = True
    _attr_device_class = SensorDeviceClass.TEMPERATURE
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_native_unit_of_measurement = UnitOfTemperature.CELSIUS
    _attr_suggested_display_precision = 1
    _attr_translation_key = "bathing_temperature"

    def __init__(self, hass: HomeAssistant, coordinator: Any, entry: ConfigEntry, site: dict[str, Any]) -> None:
        super().__init__(coordinator)
        self._site_id = site["site_id"]
        self._attr_unique_id = f"{entry.entry_id}_{self._site_id}_water_temperature"
        self._wiewarm = is_wiewarm(self._site_id)
        self._attr_attribution = WIEWARM_ATTRIBUTION if self._wiewarm else BATHING_ATTRIBUTION
        self.entity_id = (
            f"sensor.swiss_waters_bathing_{slugify(self._site_id)}_temperature_{entry_suffix(entry)}"
        )
        self._attr_device_info = bathing_device_info(hass, entry, site)

    def _site(self) -> dict[str, Any]:
        result: dict[str, Any] = (self.coordinator.data or {}).get("sites", {}).get(self._site_id, {})
        return result

    @property
    def available(self) -> bool:
        site = self._site()
        return super().available and bool(site) and site.get("fresh", False)

    @property
    def native_value(self) -> StateType:
        return self._site().get("water_temperature")

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        site = self._site()
        if self._wiewarm:
            return {
                "site_id": self._site_id,
                "measurement_time": site.get("measurement_time"),
                "distance_km": site.get("distance_km"),
                "bath": site.get("bath"),
                "basin": site.get("basin"),
                "place": site.get("place"),
                "kind": site.get("kind"),
                "status": site.get("status"),
                "source": "wiewarm.ch",
            }
        return {
            "site_id": self._site_id,
            "air_temperature": site.get("air_temperature"),
            "measurement_time": site.get("measurement_time"),
            "distance_km": site.get("distance_km"),
        }


class SwissBathingSampleDateSensor(CoordinatorEntity, SensorEntity):
    """Date of the most recent sample behind the quality assessment.

    Exists so the age of the assessment is visible at a glance instead of
    being buried in the attributes of the quality sensor. Unavailable, like
    the quality sensor, while the site has no sample within the assessment
    period.
    """

    _attr_has_entity_name = True
    _attr_attribution = BATHING_ATTRIBUTION
    _attr_device_class = SensorDeviceClass.DATE
    _attr_translation_key = "bathing_last_sample"

    def __init__(self, hass: HomeAssistant, coordinator: Any, entry: ConfigEntry, site: dict[str, Any]) -> None:
        super().__init__(coordinator)
        self._hass_ref = hass
        self._site_id = site["site_id"]
        self._attr_unique_id = f"{entry.entry_id}_{self._site_id}_last_sample"
        self.entity_id = (
            f"sensor.swiss_waters_bathing_{slugify(self._site_id)}_last_sample_{entry_suffix(entry)}"
        )
        self._attr_device_info = bathing_device_info(hass, entry, site)

    def _site(self) -> dict[str, Any]:
        result: dict[str, Any] = (self.coordinator.data or {}).get("sites", {}).get(self._site_id, {})
        return result

    @property
    def available(self) -> bool:
        site = self._site()
        return super().available and bool(site) and site.get("fresh", False)

    @property
    def native_value(self) -> date | None:
        raw = self._site().get("last_sample_date")
        if not raw:
            return None
        try:
            return date.fromisoformat(raw)
        except ValueError:
            return None

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        site = self._site()
        return {
            "site_id": self._site_id,
            "season": site.get("season"),
            "sample_count": site.get("sample_count"),
            "live": False,
        }


class SwissLakeSensor(CoordinatorEntity, SensorEntity):
    """A value of the lake model (Eawag Alplakes) for one lake.

    Calculated, not measured: the model gives one value for the whole lake.
    Unavailable once the model has no step close to the present any more.
    The thermocline is unknown while the lake is mixed from top to bottom.
    """

    _attr_has_entity_name = True
    _attr_attribution = LAKE_ATTRIBUTION
    _attr_state_class = SensorStateClass.MEASUREMENT
    # The forecast changes with every model run and is of no use in the past.
    _unrecorded_attributes = frozenset({"forecast"})

    def __init__(
        self,
        hass: HomeAssistant,
        coordinator: Any,
        entry: ConfigEntry,
        lake_id: str,
        data_key: str,
        suffix: str,
        device_class: SensorDeviceClass | None,
        unit: str | None,
        shown_unit: str | None,
        precision: int,
    ) -> None:
        super().__init__(coordinator)
        self._hass_ref = hass
        self._lake_id = lake_id
        self._data_key = data_key
        self._attr_translation_key = suffix
        self._attr_unique_id = f"{entry.entry_id}_{lake_id}_{suffix}"
        self.entity_id = f"sensor.swiss_waters_{lake_id}_{suffix}_{entry_suffix(entry)}"
        self._attr_device_info = lake_device_info(hass, entry, lake_id)
        self._attr_device_class = device_class
        self._attr_native_unit_of_measurement = unit
        if shown_unit is not None:
            self._attr_suggested_unit_of_measurement = shown_unit
        self._attr_suggested_display_precision = precision

    def _lake(self) -> dict[str, Any]:
        result: dict[str, Any] = (self.coordinator.data or {}).get("lakes", {}).get(self._lake_id, {})
        return result

    @property
    def available(self) -> bool:
        lake = self._lake()
        return super().available and bool(lake) and lake.get("fresh", False)

    @property
    def native_value(self) -> StateType:
        return self._lake().get(self._data_key)

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        lake = self._lake()
        attrs = {
            "lake_id": self._lake_id,
            "calculated": True,
            "note": t("lake_calculated", self._hass_ref),
            "model_time": lake.get("model_time"),
        }
        if self._data_key == "temperature":
            attrs["depth"] = lake.get("depth")
            attrs["temperature_low"] = lake.get("temperature_low")
            attrs["temperature_high"] = lake.get("temperature_high")
            attrs["forecast_until"] = lake.get("forecast_until")
            attrs["forecast"] = lake.get("forecast")
        elif self._data_key == "tomorrow_mean":
            attrs["depth"] = lake.get("depth")
            attrs["lowest"] = lake.get("tomorrow_min")
            attrs["highest"] = lake.get("tomorrow_max")
        return attrs
