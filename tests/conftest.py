"""Shared notes for the Swiss Waters tests.

Tests that need a Home Assistant instance request `hass` and
`enable_custom_integrations`; the `source` fixture fakes the FOEN station
feed and the `bathing` fixture the bathing sources for a whole test.
"""
from __future__ import annotations

import pytest

from .common import Bathing, Source


@pytest.fixture
def source(enable_custom_integrations):
    fake = Source()
    with fake.patch():
        yield fake


@pytest.fixture
def bathing(enable_custom_integrations):
    fake = Bathing()
    a, b, c, d = fake.patches()
    with a, b, c, d:
        yield fake


@pytest.fixture(autouse=True)
def monthly_means():
    """The monthly means of the FOEN: none unless a test puts some in, by station."""
    from unittest.mock import patch

    listed: dict[str, object] = {}

    async def _read(self, station_id):
        found = listed.get(station_id, {})
        if isinstance(found, Exception):
            raise found
        return found

    with (
        patch("custom_components.swiss_waters.normals.Normals._async_read", autospec=True, side_effect=_read) as reads,
        patch("custom_components.swiss_waters.normals.PAUSE_SECONDS", 0),
    ):
        listed["reads"] = reads
        yield listed


@pytest.fixture(autouse=True)
def basins():
    """The basins of wiewarm.ch: none unless a test puts some in."""
    from unittest.mock import patch

    listed: dict[str, dict] = {}

    async def _fetch(hass):
        if "error" in listed:
            raise listed["error"]
        return {k: dict(v) for k, v in listed.items()}

    with patch("custom_components.swiss_waters.wiewarm.async_fetch_wiewarm", side_effect=_fetch):
        yield listed
