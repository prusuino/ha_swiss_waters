import json
from pathlib import Path
"""Constants for the Swiss Waters (BAFU) integration."""
from datetime import timedelta
from typing import Any

DOMAIN = "swiss_waters"

# The FOEN's data interface: the monthly means behind "what is usual".
FOEN_DATA_URL = "https://data.bafu.admin.ch/api"

LINDAS_QUERY_URL = "https://lindas.admin.ch/query"
HYDRO_DIMENSION = "https://environment.ld.admin.ch/foen/hydro/dimension/"
HYDRO_STATION_SET = "https://environment.ld.admin.ch/foen/hydro/measuring-stations"

ENVIRONMENT_QUERY_URL = "https://environment.ld.admin.ch/query"
BATHING_CUBE_BASE = "https://environment.ld.admin.ch/foen/ubd01041prod"
BATHING_SITE_TERM_SET = "https://ld.admin.ch/dimension/bgdi/inlandwaters/bathingwater"

# Lake stations of the Zurich water police (city of Zurich open data, CC0),
# read through the community-run API listed with the dataset — a third-party
# host, not a federal service.
BATHING_TEMP_URL = "https://tecdottir.metaodi.ch/measurements/{station}"
BATHING_TEMP_STATIONS: dict[str, dict[str, Any]] = {
    "tiefenbrunnen": {
        "name": "Zürichsee Tiefenbrunnen",
        "latitude": 47.3479,
        "longitude": 8.5610,
    },
    "mythenquai": {
        "name": "Zürichsee Mythenquai",
        "latitude": 47.3567,
        "longitude": 8.5361,
    },
}

UPDATE_INTERVAL_MINUTES = 10
BATHING_UPDATE_INTERVAL_MINUTES = 30

# Freshness limits. A live reading older than the limit of its source is not
# presented as current: the sensors go unavailable and the map marker drops
# its measured values (the measurement time stays visible as an attribute).
# FOEN stations transmit every 10 minutes, a few only hourly, and the LINDAS
# pipeline may lag behind — six hours separate an outage from a slow station.
HYDRO_MAX_AGE = timedelta(hours=6)
# The Zurich lake stations measure every 10 minutes, but the community API
# the integration reads them from often serves its newest record hours
# late (a few hours is common, gaps of more than half a day have been
# seen). Six hours — the FOEN limit — keeps the temperature available
# through the usual lag; while the API lags beyond it, the sensor is
# unavailable rather than showing an old reading as live.
BATHING_TEMP_MAX_AGE = timedelta(hours=6)
# The bathing water quality is not a live reading. It is classified from the
# samples of the assessment period, which starts on 1 January of the year
# this many years back; a site without a sample in that period has no
# assessment, and its quality entities are unavailable.
BATHING_ASSESSMENT_YEARS = 4
# The bathing sites and their samples (completed seasons) are read again after
# this long and shared between the entries; the published version of the cube
# is resolved each time, so a newly published dataset is picked up without a
# restart.
BATHING_QUALITY_REFRESH_INTERVAL = timedelta(hours=24)

# Bathing temperatures of wiewarm.ch (CC BY-SA 3.0): what the baths and
# volunteers report, for pools, lakes and rivers. A community project, not
# an authority. One request returns everything; it is shared between the
# entries and read again once it is this old.
WIEWARM_URL = "https://www.wiewarm.ch/api/v1/bad.json"
WIEWARM_REFRESH_INTERVAL = timedelta(minutes=60)
# Most baths report once a day, in the morning. Two days cover a missed day;
# beyond that the temperature is not shown as current any more.
WIEWARM_MAX_AGE = timedelta(hours=48)
# A radius overview only takes up basins that reported within this time, so
# that a bath closed for the winter, or one that stopped reporting years
# ago, does not appear as a dead device. A favourite is always taken up.
WIEWARM_ACTIVE_AGE = timedelta(days=30)

# Lake model of Eawag (Alplakes, CC BY 4.0): calculated values, not readings.
# The model publishes one value every three hours and is run again about
# once a day, so the series is read every three hours and the entities are
# moved along it in between without another request.
ALPLAKES_URL = "https://alplakes-api.eawag.ch"
LAKE_REFRESH_INTERVAL = timedelta(hours=3)
LAKE_UPDATE_INTERVAL_MINUTES = 30
# The current value is the model step nearest to now. Without a step this
# close the model has stopped for the lake, and the sensors go unavailable.
LAKE_STEP_MAX_AGE = timedelta(hours=4)

CONF_LATITUDE = "latitude"
CONF_LONGITUDE = "longitude"
CONF_RADIUS_KM = "radius_km"
CONF_STATIONS = "stations"
CONF_MODE = "mode"
CONF_STATION = "station"
CONF_BATHING_SITES = "bathing_sites"
CONF_BATHING_SITE = "bathing_site"
CONF_LAKE = "lake"
CONF_WIEWARM = "wiewarm"

MODE_RADIUS = "radius"
MODE_FAVORITE = "favorite"
MODE_BATHING_RADIUS = "bathing_radius"
MODE_BATHING_FAVORITE = "bathing_favorite"
MODE_LAKE = "lake"

DEFAULT_RADIUS_KM = 50

ATTRIBUTION = "Data: Swiss Federal Office for the Environment FOEN (BAFU)"
BATHING_ATTRIBUTION = (
    "Data: Swiss Federal Office for the Environment FOEN (BAFU) · "
    "Water police Zurich (City of Zurich, Open Data)"
)
LAKE_ATTRIBUTION = "Data: Alplakes, Eawag (CC BY 4.0)"
WIEWARM_ATTRIBUTION = "Data: www.wiewarm.ch and participating baths and individuals (CC BY-SA 3.0)"

# The integration's own version, shown on the service card. Read from the
# manifest so that a release never needs to touch two places.
VERSION: str = json.loads((Path(__file__).parent / "manifest.json").read_text(encoding="utf-8"))["version"]

# Sent with every request to the lake model: its operators ask clients to
# name themselves so that a misbehaving one can be told apart and reached.
USER_AGENT = f"SwissWatersHomeAssistant/{VERSION} (+https://github.com/prusuino/ha_swiss_waters)"
