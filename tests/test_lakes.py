"""Lakes of the lake model: reading the series, what the sensors show of it,
how long a series already read carries them, and the setup wizard."""
from __future__ import annotations

from datetime import UTC, datetime, timedelta
from unittest.mock import patch

import aiohttp
import pytest
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers import issue_registry as ir
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.swiss_waters import lakes
from custom_components.swiss_waters.const import CONF_LAKE, CONF_MODE, DOMAIN, MODE_LAKE
from custom_components.swiss_waters.diagnostics import async_get_config_entry_diagnostics
from custom_components.swiss_waters.lake_list import LAKES

from .common import HOME, refresh, sensor_id

NOW = datetime(2026, 7, 14, 10, 20, tzinfo=UTC)


def steps(start: datetime = NOW - timedelta(hours=7, minutes=20), count: int = 38, **changes) -> list[dict]:
    """Model steps every three hours, the way async_fetch_lake returns them."""
    out = []
    for i in range(count):
        step = {
            "time": start + timedelta(hours=3 * i),
            "temperature": 21.0 + i * 0.1,
            "temperature_low": 20.8 + i * 0.1,
            "temperature_high": 21.3 + i * 0.1,
            "ice_thickness": 0.0,
            "thermocline": 8.44,
        }
        step.update(changes)
        out.append(step)
    return out


class Model:
    """The faked lake model: set `steps` or `error`; counts the reads."""

    def __init__(self) -> None:
        self.steps = steps()
        self.error: Exception | None = None
        self.calls: list[str] = []

    async def fetch(self, hass, lake_id, now=None):
        self.calls.append(lake_id)
        if self.error:
            raise self.error
        return [dict(step) for step in self.steps]


@pytest.fixture
def model(enable_custom_integrations, freezer):
    freezer.move_to(NOW)
    fake = Model()
    with (
        patch("custom_components.swiss_waters.lakes.async_fetch_lake", side_effect=fake.fetch),
        patch("custom_components.swiss_waters.config_flow.async_fetch_lake", side_effect=fake.fetch),
    ):
        yield fake


async def setup_lake(hass: HomeAssistant, lake_id: str = "hallwil") -> MockConfigEntry:
    hass.config.latitude, hass.config.longitude = HOME
    await hass.config.async_set_time_zone("UTC")
    entry = MockConfigEntry(
        domain=DOMAIN, unique_id=f"lake_{lake_id}", title="Lake",
        data={CONF_MODE: MODE_LAKE, CONF_LAKE: lake_id},
    )
    entry.add_to_hass(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


def state_of(hass: HomeAssistant, entry: MockConfigEntry, key: str, lake_id: str = "hallwil"):
    entity_id = sensor_id(hass, entry, lake_id, key)
    assert entity_id, key
    return hass.states.get(entity_id)


# ------------------------------------------------------------------ the list


def test_lake_list_is_usable() -> None:
    assert len(LAKES) > 80
    for key, lake in LAKES.items():
        assert key.isalnum() and key.islower()
        assert set(lake["names"]) == {"de", "en", "fr", "it"} and all(lake["names"].values())
        assert 45.7 < lake["latitude"] < 47.9 and 5.9 < lake["longitude"] < 10.6
        assert 0 < lake["depth"] <= 1


def test_nearest_lake_and_names(hass: HomeAssistant) -> None:
    assert lakes.nearest_lake(47.28, 8.21) == "hallwil"
    assert lakes.nearest_lake(46.5, 6.6) == "geneva"
    hass.config.language = "de"
    assert lakes.lake_name("lowerzurich", hass) == "Zürichsee (Untersee)"
    hass.config.language = "fr-CH"
    assert lakes.lake_name("murten", hass) == "Lac de Morat"
    hass.config.language = "pt"
    assert lakes.lake_name("geneva", hass) == "Lake Geneva"
    assert lakes.lake_name("gone", hass) == "gone"


# --------------------------------------------------------------- the reading


def payload(times: list[str], **variables) -> dict:
    return {"time": times, "variables": {k: {"data": v, "unit": "x"} for k, v in variables.items()}}


def test_parse_series() -> None:
    series = lakes.parse_series(
        payload(["2026-07-14T09:00:02.880000+00:00", "2026-07-14T12:00:02.880000+00:00"], T=[21.4, "n/a"], T_p10=[21.1]),
        ("T", "T_p10", "T_p90"),
    )
    first, second = datetime(2026, 7, 14, 9, tzinfo=UTC), datetime(2026, 7, 14, 12, tzinfo=UTC)
    assert series[first] == {"T": 21.4, "T_p10": 21.1, "T_p90": None}
    # Not a number, a list that is too short, a variable the lake lacks.
    assert series[second] == {"T": None, "T_p10": None, "T_p90": None}
    assert lakes.parse_series(payload(["2026-07-14T09:00:00+00:00"], T=[True]), ("T",))[first] == {"T": None}


@pytest.mark.parametrize(
    "bad",
    [{"detail": "Variables do not have consistent dimensions"}, {"time": "x", "variables": {}},
     {"time": [], "variables": []}, payload(["yesterday"], T=[1.0]), payload([7], T=[1.0]), None],
)
def test_parse_series_refuses_other_shapes(bad) -> None:
    with pytest.raises((KeyError, TypeError, ValueError)):
        lakes.parse_series(bad, ("T",))


async def test_fetch_merges_the_two_answers(hass: HomeAssistant, enable_custom_integrations) -> None:
    times = ["2026-07-14T09:00:02+00:00", "2026-07-14T12:00:02+00:00", "2026-07-14T15:00:02+00:00"]
    asked: list[tuple[str, tuple[str, ...]]] = []

    async def get(session, path, variables):
        asked.append((path, variables))
        if "T" in variables:
            return payload(times, T=[21.4, None, 21.9], T_p10=[21.2, 21.3, 21.6], T_p90=[21.5, 21.8, 22.4])
        return payload(times[:1], TotalIceH=[0.0], Thermocline=[None])

    with patch("custom_components.swiss_waters.lakes._async_get", side_effect=get):
        result = await lakes.async_fetch_lake(hass, "mauensee", NOW)

    # One request per kind of variable, for the top layer of this lake.
    assert [variables for _, variables in asked] == [("T", "T_p10", "T_p90"), ("TotalIceH", "Thermocline")]
    assert asked[0][0] == "/simulations/1d/point/simstrat/mauensee/202607140420/202607211020/0.25"
    # The step without a temperature is dropped; a step the second answer
    # does not cover has no ice value.
    assert [step["time"].hour for step in result] == [9, 15]
    assert result[0] == {"time": datetime(2026, 7, 14, 9, tzinfo=UTC), "temperature": 21.4, "temperature_low": 21.2,
                         "temperature_high": 21.5, "ice_thickness": 0.0, "thermocline": None}
    assert result[1]["ice_thickness"] is None


async def test_fetch_without_steps_is_an_error(hass: HomeAssistant, enable_custom_integrations) -> None:
    async def get(session, path, variables):
        return payload([], T=[])

    with patch("custom_components.swiss_waters.lakes._async_get", side_effect=get), pytest.raises(ValueError):
        await lakes.async_fetch_lake(hass, "hallwil", NOW)


async def test_request_names_the_client(hass: HomeAssistant, enable_custom_integrations, aioclient_mock) -> None:
    url = "https://alplakes-api.eawag.ch/simulations/1d/point/simstrat/hallwil/202607140420/202607211020/1"
    aioclient_mock.get(url, json=payload(["2026-07-14T09:00:02+00:00"], T=[21.4], TotalIceH=[0.0]))
    result = await lakes.async_fetch_lake(hass, "hallwil", NOW)
    assert result[0]["temperature"] == 21.4
    assert len(aioclient_mock.mock_calls) == 2
    for _, _, _, headers in aioclient_mock.mock_calls:
        assert headers["User-Agent"].startswith("SwissWatersHomeAssistant/")
        assert "github.com/prusuino/ha_swiss_waters" in headers["User-Agent"]


# ------------------------------------------------------------ what is shown


def test_record_takes_the_nearest_step(hass: HomeAssistant) -> None:
    record = lakes.lake_record("hallwil", steps(), NOW)
    # Steps at 03:00, 06:00, 09:00, 12:00 …; 09:00 is nearest to 10:20.
    assert record["model_time"] == "2026-07-14T09:00:00+00:00"
    assert record["temperature"] == 21.2 and record["fresh"] is True
    assert record["temperature_low"] == 21.0 and record["temperature_high"] == 21.5
    assert record["ice_thickness"] == 0.0 and record["thermocline"] == 8.4
    assert record["forecast"][0] == {"datetime": "2026-07-14T12:00:00+00:00", "temperature": 21.3,
                                     "temperature_low": 21.1, "temperature_high": 21.6}
    assert len(record["forecast"]) == 35
    assert record["forecast_until"] == record["forecast"][-1]["datetime"]
    assert record["depth"] == 1.0 and record["elevation"] == 449


async def test_record_of_tomorrow(hass: HomeAssistant) -> None:
    # Tomorrow is a local day; in UTC it is the eight steps of 15 July.
    await hass.config.async_set_time_zone("UTC")
    record = lakes.lake_record("hallwil", steps(), NOW)
    values = [21.0 + i * 0.1 for i in range(7, 15)]
    assert record["tomorrow_mean"] == pytest.approx(sum(values) / 8, abs=0.01)
    assert record["tomorrow_min"] == pytest.approx(21.7) and record["tomorrow_max"] == pytest.approx(22.4)
    # In Zurich the day starts two hours earlier: 14 July 22:00 UTC.
    await hass.config.async_set_time_zone("Europe/Zurich")
    zurich = lakes.lake_record("hallwil", steps(), NOW)
    assert zurich["tomorrow_min"] == pytest.approx(21.7) and zurich["tomorrow_max"] == pytest.approx(22.4)
    await hass.config.async_set_time_zone("US/Pacific")
    assert lakes.lake_record("hallwil", steps(), NOW)["tomorrow_min"] == pytest.approx(22.0)
    # A model that ends in the middle of tomorrow gives no mean of it.
    short = lakes.lake_record("hallwil", steps(count=10), NOW)
    assert short["tomorrow_mean"] is None and short["tomorrow_min"] is None


def test_record_is_stale_without_a_step_nearby(hass: HomeAssistant) -> None:
    old = steps(start=NOW - timedelta(days=3), count=8)
    record = lakes.lake_record("hallwil", old, NOW)
    assert record["fresh"] is False and record["forecast"] == []


async def test_sensors(hass: HomeAssistant, model: Model) -> None:
    hass.config.language = "de"
    entry = await setup_lake(hass)

    temperature = state_of(hass, entry, "lake_temperature")
    assert temperature.state == "21.2" and temperature.attributes["unit_of_measurement"] == "°C"
    assert temperature.entity_id == f"sensor.swiss_waters_hallwil_lake_temperature_{entry.entry_id[-4:].lower()}"
    assert temperature.attributes["friendly_name"] == "Hallwilersee Wassertemperatur (berechnet)"
    assert temperature.attributes["calculated"] is True and "keine Messung" in temperature.attributes["note"]
    assert temperature.attributes["attribution"] == "Data: Alplakes, Eawag (CC BY 4.0)"
    assert temperature.attributes["temperature_high"] == 21.5 and len(temperature.attributes["forecast"]) == 35
    assert temperature.attributes["depth"] == 1.0

    tomorrow = state_of(hass, entry, "lake_temperature_tomorrow")
    assert float(tomorrow.state) == pytest.approx(22.05, abs=0.01)
    assert tomorrow.attributes["lowest"] == pytest.approx(21.7) and "forecast" not in tomorrow.attributes

    # Ice is read in metres and shown in centimetres.
    ice = state_of(hass, entry, "lake_ice")
    assert float(ice.state) == 0 and ice.attributes["unit_of_measurement"] == "cm"
    thermocline = state_of(hass, entry, "lake_thermocline")
    assert thermocline.state == "8.4" and thermocline.attributes["unit_of_measurement"] == "m"

    (device,) = dr.async_entries_for_config_entry(dr.async_get(hass), entry.entry_id)
    assert device.identifiers == {(DOMAIN, f"{entry.entry_id}_hallwil")}
    assert device.name == "Hallwilersee" and device.manufacturer == "Eawag"
    assert "berechnete Werte" in device.model
    # A lake has no map marker.
    registry = er.async_get(hass)
    assert not [e for e in er.async_entries_for_config_entry(registry, entry.entry_id) if e.domain == "geo_location"]


async def test_ice_and_a_mixed_lake(hass: HomeAssistant, model: Model) -> None:
    model.steps = steps(ice_thickness=0.184, thermocline=None, temperature=0.4)
    entry = await setup_lake(hass, "stmoritz")
    assert float(state_of(hass, entry, "lake_ice", "stmoritz").state) == pytest.approx(18.4)
    assert state_of(hass, entry, "lake_thermocline", "stmoritz").state == "unknown"
    assert state_of(hass, entry, "lake_temperature", "stmoritz").state == "0.4"


async def test_diagnostics(hass: HomeAssistant, model: Model) -> None:
    entry = await setup_lake(hass)
    result = await async_get_config_entry_diagnostics(hass, entry)
    lake = result["coordinators"]["coordinator"]["data"]["lakes"]["hallwil"]
    assert lake["temperature"] == 21.2 and result["entry"]["data"]["lake"] == "hallwil"
    assert len(result["entities"]) == 4


# ------------------------------------------------- reading it again, or not


async def test_series_is_read_every_three_hours_only(hass: HomeAssistant, model: Model, freezer) -> None:
    entry = await setup_lake(hass)
    assert model.calls == ["hallwil"]

    # Between two reads the sensors move along the series.
    freezer.move_to(NOW + timedelta(hours=1, minutes=30))
    await refresh(hass, entry)
    assert model.calls == ["hallwil"]
    assert state_of(hass, entry, "lake_temperature").state == "21.3"
    assert state_of(hass, entry, "lake_temperature").attributes["model_time"] == "2026-07-14T12:00:00+00:00"

    freezer.move_to(NOW + timedelta(hours=3, minutes=1))
    model.steps = steps(temperature=19.0)
    await refresh(hass, entry)
    assert model.calls == ["hallwil", "hallwil"]
    assert state_of(hass, entry, "lake_temperature").state == "19.0"


@pytest.mark.parametrize("error", [aiohttp.ClientError("429"), TimeoutError(), ValueError("no steps")])
async def test_outage_is_bridged_by_the_series_read(hass: HomeAssistant, model: Model, freezer, error) -> None:
    entry = await setup_lake(hass)
    model.error = error
    issue_id = f"lake_unreachable_{entry.entry_id}"

    for hours in (4, 5):
        freezer.move_to(NOW + timedelta(hours=hours))
        await refresh(hass, entry)
        assert entry.runtime_data.last_update_success is True
        assert state_of(hass, entry, "lake_temperature").state not in ("unavailable", "unknown")
        assert ir.async_get(hass).async_get_issue(DOMAIN, issue_id) is None
    # Every refresh asks again while the read is overdue; the third failure
    # in a row raises the notice.
    freezer.move_to(NOW + timedelta(hours=6))
    await refresh(hass, entry)
    assert len(model.calls) == 4
    assert ir.async_get(hass).async_get_issue(DOMAIN, issue_id) is not None

    # Past the end of the series nothing is left to show.
    freezer.move_to(NOW + timedelta(days=6))
    await refresh(hass, entry)
    assert entry.runtime_data.last_update_success is False
    assert state_of(hass, entry, "lake_temperature").state == "unavailable"

    model.error = None
    model.steps = steps(start=NOW + timedelta(days=6) - timedelta(hours=6))
    await refresh(hass, entry)
    assert state_of(hass, entry, "lake_temperature").state != "unavailable"
    assert ir.async_get(hass).async_get_issue(DOMAIN, issue_id) is None


@pytest.mark.parametrize("error", [aiohttp.ClientError("down"), KeyError("time")])
async def test_setup_waits_when_nothing_was_read_yet(hass: HomeAssistant, model: Model, error) -> None:
    model.error = error
    entry = await setup_lake(hass)
    assert entry.state is ConfigEntryState.SETUP_RETRY


async def test_model_that_stopped_makes_the_sensors_unavailable(hass: HomeAssistant, model: Model) -> None:
    model.steps = steps(start=NOW - timedelta(days=5), count=8)
    entry = await setup_lake(hass)
    assert entry.state is ConfigEntryState.LOADED
    for key in ("lake_temperature", "lake_temperature_tomorrow", "lake_ice", "lake_thermocline"):
        assert state_of(hass, entry, key).state == "unavailable"


async def test_lake_that_is_gone(hass: HomeAssistant, model: Model) -> None:
    entry = await setup_lake(hass, "atlantis")
    assert entry.state is ConfigEntryState.SETUP_RETRY and model.calls == []
    assert ir.async_get(hass).async_get_issue(DOMAIN, f"lake_missing_{entry.entry_id}") is not None


# ---------------------------------------------------------------- the wizard


async def start_lake_flow(hass: HomeAssistant):
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": "user"})
    return await hass.config_entries.flow.async_configure(result["flow_id"], {CONF_MODE: MODE_LAKE})


async def test_flow_adds_a_lake(hass: HomeAssistant, model: Model) -> None:
    hass.config.latitude, hass.config.longitude = HOME
    hass.config.language = "de"
    result = await start_lake_flow(hass)
    assert result["type"] is FlowResultType.FORM and result["step_id"] == "lake"
    # The lake nearest to home (Bern) is suggested; the list is in German.
    field = next(iter(result["data_schema"].schema))
    assert field.default() == "moossee"
    labels = [option["label"] for option in result["data_schema"].schema[field].config["options"]]
    assert "Vierwaldstättersee (Urnersee)" in labels and labels == sorted(labels, key=lakes.sort_key)
    # Accents do not push a lake to the end of the list.
    assert labels[0] == "Ägerisee" and labels.index("Türlersee") < labels.index("Uebeschisee")

    result = await hass.config_entries.flow.async_configure(result["flow_id"], {CONF_LAKE: "murten"})
    await hass.async_block_till_done()
    assert result["type"] is FlowResultType.CREATE_ENTRY and result["title"] == "Murtensee"
    assert result["data"] == {CONF_MODE: MODE_LAKE, CONF_LAKE: "murten"}
    assert result["result"].unique_id == "lake_murten"
    assert state_of(hass, result["result"], "lake_temperature", "murten").state == "21.2"


async def test_flow_reports_an_unreachable_model_and_recovers(hass: HomeAssistant, model: Model) -> None:
    hass.config.latitude, hass.config.longitude = HOME
    model.error = aiohttp.ClientError("down")
    result = await start_lake_flow(hass)
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {CONF_LAKE: "thun"})
    assert result["type"] is FlowResultType.FORM and result["errors"] == {"base": "cannot_connect_lake"}
    model.error = None
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {CONF_LAKE: "thun"})
    await hass.async_block_till_done()
    assert result["type"] is FlowResultType.CREATE_ENTRY


async def test_flow_refuses_a_lake_twice(hass: HomeAssistant, model: Model) -> None:
    await setup_lake(hass)
    result = await start_lake_flow(hass)
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {CONF_LAKE: "hallwil"})
    assert result["type"] is FlowResultType.ABORT and result["reason"] == "already_configured"


async def test_reconfigure_to_another_lake(hass: HomeAssistant, model: Model) -> None:
    entry = await setup_lake(hass)
    old_id = sensor_id(hass, entry, "hallwil", "lake_temperature")
    result = await entry.start_reconfigure_flow(hass)
    assert result["step_id"] == "reconfigure_lake"
    assert next(iter(result["data_schema"].schema)).default() == "hallwil"

    result = await hass.config_entries.flow.async_configure(result["flow_id"], {CONF_LAKE: "sempach"})
    await hass.async_block_till_done()
    assert result["type"] is FlowResultType.ABORT and result["reason"] == "reconfigure_successful"
    assert entry.data[CONF_LAKE] == "sempach" and entry.unique_id == "lake_sempach" and entry.title == "Lake Sempach"
    # The previous lake is gone with its device, the new one is there.
    assert hass.states.get(old_id) is None
    assert sensor_id(hass, entry, "hallwil", "lake_temperature") is None
    assert state_of(hass, entry, "lake_temperature", "sempach").state == "21.2"
    devices = dr.async_entries_for_config_entry(dr.async_get(hass), entry.entry_id)
    assert [device.name for device in devices] == ["Lake Sempach"]


async def test_reconfigure_same_lake_keeps_everything(hass: HomeAssistant, model: Model) -> None:
    entry = await setup_lake(hass)
    before = sensor_id(hass, entry, "hallwil", "lake_temperature")
    result = await entry.start_reconfigure_flow(hass)
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {CONF_LAKE: "hallwil"})
    await hass.async_block_till_done()
    assert result["reason"] == "reconfigure_successful"
    assert sensor_id(hass, entry, "hallwil", "lake_temperature") == before
