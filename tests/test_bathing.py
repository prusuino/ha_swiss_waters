"""Bathing water classification after the Bathing Water Directive, Annex II."""
from __future__ import annotations

from custom_components.swiss_waters.bathing import _percentile_lognormal, classify


def test_percentile_of_identical_values_is_the_value():
    assert round(_percentile_lognormal([100.0, 100.0, 100.0], 95), 3) == 100.0


def test_single_sample_has_no_spread():
    assert round(_percentile_lognormal([250.0], 90), 3) == 250.0


def test_low_counts_are_excellent():
    samples = {"E.coli": [10.0, 15.0, 20.0, 12.0], "Enterokokken": [5.0, 8.0, 6.0, 4.0]}
    assert classify(samples) == "excellent"


def test_high_counts_are_poor():
    samples = {"E.coli": [2000.0, 3500.0, 1800.0, 4000.0], "Enterokokken": [900.0, 1200.0, 700.0, 1500.0]}
    assert classify(samples) == "poor"


def test_one_parameter_is_enough_and_an_empty_season_has_no_class():
    assert classify({"E.coli": [50.0, 60.0, 40.0]}) == "excellent"
    assert classify({"E.coli": [], "Enterokokken": []}) is None
    assert classify({}) is None


def test_the_worse_parameter_decides():
    samples = {"E.coli": [10.0, 15.0, 20.0], "Enterokokken": [900.0, 1200.0, 700.0]}
    assert classify(samples) == "poor"


# --- the Zurich lake stations: an optional source that may only yield nothing ---

import pytest  # noqa: E402

from custom_components.swiss_waters.bathing import async_fetch_temperatures  # noqa: E402
from custom_components.swiss_waters.const import BATHING_TEMP_URL  # noqa: E402

GOOD = {"result": [{"values": {
    "water_temperature": {"value": 10.4}, "air_temperature": {"value": 6.2},
    "timestamp_cet": {"value": "2026-11-03T10:20:00+01:00"}}}]}


@pytest.mark.parametrize("answer", [
    [], None, "down for maintenance", 7, {"result": "none"}, {"result": [None]}, {"result": ["text"]},
    {"result": [{"values": []}]}, {"result": [{"values": "text"}]}, {"result": {"values": {}}},
    {"result": [{"values": {"water_temperature": 10.4}}]},
    {"result": [{"values": {"water_temperature": {"value": "warm"}}}]},
])
async def test_an_unexpected_answer_of_a_lake_station_yields_no_temperature(hass, aioclient_mock, answer) -> None:
    aioclient_mock.get(BATHING_TEMP_URL.format(station="tiefenbrunnen"), json=answer)
    aioclient_mock.get(BATHING_TEMP_URL.format(station="mythenquai"), json=GOOD)
    result = await async_fetch_temperatures(hass)
    assert set(result) == {"mythenquai"}  # the other station is still read
    assert result["mythenquai"]["water_temperature"] == 10.4 and result["mythenquai"]["air_temperature"] == 6.2
    assert result["mythenquai"]["site_id"] == "wapo_mythenquai"
    assert result["mythenquai"]["measurement_time"] == "2026-11-03T10:20:00+01:00"


async def test_odd_side_values_of_a_lake_station_do_not_cost_the_temperature(hass, aioclient_mock) -> None:
    answer = {"result": [{"values": {"water_temperature": {"value": 9}, "air_temperature": "cold", "timestamp_cet": 5}}]}
    aioclient_mock.get(BATHING_TEMP_URL.format(station="tiefenbrunnen"), json=answer)
    aioclient_mock.get(BATHING_TEMP_URL.format(station="mythenquai"), status=503)
    result = await async_fetch_temperatures(hass)
    assert set(result) == {"tiefenbrunnen"}
    assert result["tiefenbrunnen"]["water_temperature"] == 9.0
    assert result["tiefenbrunnen"]["air_temperature"] is None and result["tiefenbrunnen"]["measurement_time"] is None


async def test_only_the_wanted_lake_stations_are_read(hass, aioclient_mock) -> None:
    aioclient_mock.get(BATHING_TEMP_URL.format(station="mythenquai"), json=GOOD)
    assert set(await async_fetch_temperatures(hass, {"mythenquai"})) == {"mythenquai"}
    assert aioclient_mock.call_count == 1
    assert await async_fetch_temperatures(hass, set()) == {}
    assert aioclient_mock.call_count == 1
