![Swiss Waters](readme_header.png)

# Swiss Waters (BAFU)

[![marketplace_badge](https://img.shields.io/badge/Marketplace-Default-41BDF5.svg)](https://hacs.xyz/docs/marketplace/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://github.com/prusuino/ha_swiss_waters/blob/main/LICENSE)
[![Release](https://img.shields.io/github/v/release/prusuino/ha_swiss_waters)](https://github.com/prusuino/ha_swiss_waters/releases)
[![Validate](https://github.com/prusuino/ha_swiss_waters/actions/workflows/validate.yml/badge.svg)](https://github.com/prusuino/ha_swiss_waters/actions/workflows/validate.yml)
[![Tests](https://github.com/prusuino/ha_swiss_waters/actions/workflows/tests.yml/badge.svg)](https://github.com/prusuino/ha_swiss_waters/actions/workflows/tests.yml)
[![Home Assistant](https://img.shields.io/badge/dynamic/json?url=https%3A%2F%2Fraw.githubusercontent.com%2Fprusuino%2Fha_swiss_waters%2Fmain%2Fhacs.json&query=%24.homeassistant&label=Home%20Assistant&suffix=%2B&color=41BDF5)](https://www.home-assistant.io/)
[![Quality scale](https://img.shields.io/badge/Quality%20Scale-Platinum-e5e4e2.svg)](https://developers.home-assistant.io/docs/core/integration-quality-scale/)
[![Downloads](https://img.shields.io/github/downloads/prusuino/ha_swiss_waters/total?label=Downloads&color=brightgreen)](https://github.com/prusuino/ha_swiss_waters/releases)
<a href="https://www.buymeacoffee.com/prusuino"><img src="https://cdn.buymeacoffee.com/buttons/v2/default-yellow.png" alt="Buy Me a Coffee" height="20"></a>

A Home Assistant custom integration for the official Swiss hydrological monitoring network: live **water temperature**, **water level**, **discharge**, and **flood danger levels** of Swiss rivers and lakes, sourced from the **Federal Office for the Environment (FOEN/BAFU)**.

It also covers the official **bathing sites**: their **bathing water quality** per the EU Bathing Water Directive, the **live bathing water temperature** of the Zurich lake stations and, if you want them, the **pool, lake and river temperatures that baths report to wiewarm.ch** — and **86 Swiss lakes from the lake model of Eawag**, with a calculated water temperature and its forecast for the next days.

Want to know whether the Aare is warm enough for a swim, or keep an eye on the flood danger level of the river next to your house — right on your Home Assistant dashboard? That's what this integration does.

## Highlights

- **About 230 federal measuring stations**: water level and discharge, water temperature at about 84 of them, every 10 minutes
- **Flood danger at a glance**: the official danger level 1 to 5 per station
- **Rising or falling**: a trend per station from the readings of the last hour
- **Warmer than usual?** Water temperature and discharge against the mean of the last 30 years for the time of the year
- **Bathing sites**: about 215 official sites with their water-quality class, plus the live temperature of two Lake Zurich stations
- **How warm is the pool?** Outdoor and indoor pools, lake and river baths with the water temperature they report to wiewarm.ch, as a choice at setup
- **86 lakes with a forecast**: calculated water temperature for the next four to five days, ice thickness and thermocline depth
- **Overview or favorite**: all stations within a radius of a location, or a single station picked by name
- **On the map**: one marker per station, labelled with the current water temperature
- **For automations**: four triggers, two conditions and a flood notification blueprint, no templates needed

![Stations view of the dashboard, one section per station with water temperature, water level, discharge, flood danger level and trend](docs/dashboard-stations.png)

[![Open in Marketplace](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=prusuino&repository=ha_swiss_waters&category=integration)

A reading older than the freshness limit is no longer shown as current, and the values of the lake model are marked as calculated. The bundled dashboard strategy brings Map, Stations, Bathing sites and Lakes views. Setup starts from your Home Assistant location or a station name, and names are in German, English, French and Italian.

## Background

The FOEN operates around 230 automatic monitoring stations on Swiss rivers and lakes and publishes their raw data — updated **every 10 minutes** — through the Swiss federal [LINDAS linked-data service](https://lindas.admin.ch), its official machine-readable channel. No API key, no registration.

This integration queries LINDAS for all stations within a configurable radius around a location and creates one device per station.

## What it provides

| Entity | Description |
|---|---|
| `sensor.swiss_waters_<station>_temperature_<entry>` | Water temperature (°C). Only created for stations with a temperature probe (~84 stations). |
| `sensor.swiss_waters_<station>_water_level_<entry>` | Water level (m a.s.l.). |
| `sensor.swiss_waters_<station>_discharge_<entry>` | Discharge (m³/s). Rivers only — lakes don't report discharge. |
| `sensor.swiss_waters_<station>_danger_level_<entry>` | Official flood danger level (1–5), with the localized FOEN danger scale as an attribute. |
| `sensor.swiss_waters_<station>_trend_<entry>` | Whether the water is `rising`, `steady` or `falling`: the newest water level against the one of about an hour before (the discharge at a station without a level). Attributes: `trend_text` in your language, `based_on`, `change_per_hour`, and the trend of each measure (`water_level`, `discharge`, `temperature`). The level, discharge and temperature sensors carry `trend` and `change_per_hour` as well. See [Trend](https://github.com/prusuino/ha_swiss_waters#trend). |
| `sensor.swiss_waters_<station>_temperature_vs_usual_<entry>` | How many °C the water is warmer (or colder, negative) than usual for the time of the year. Attributes: `usual`, `current`, `period`. See [Against the usual](https://github.com/prusuino/ha_swiss_waters#against-the-usual). |
| `sensor.swiss_waters_<station>_discharge_vs_usual_<entry>` | The discharge in percent of the usual one: 100 % is as usual, 50 % half of it. Same attributes. |
| `geo_location.<station name>` — see [Addressing the map markers](https://github.com/prusuino/ha_swiss_waters#addressing-the-map-markers) | One map marker per station. State = distance from the entry's location (km; the home location for a favorite). The map label shows the current water temperature, refreshed on every update; the marker goes unavailable while the data source is unreachable, and its measured values are blank once the station's latest reading is older than the freshness limit (see [Notes](https://github.com/prusuino/ha_swiss_waters#notes)). Attributes: temperature, water level, discharge, danger level, water body, station ID, measurement time. |

`<station>` is the FOEN station number, `<entry>` the last four characters of the config entry's id in lower case — it keeps the sensors of two entries apart when the same station is part of a favorite and of a radius overview. Home Assistant applies these ids when it registers an entity for the first time; sensors created by a version before 1.5.0 keep the id they already have. Each sensor carries the station ID, water body, measurement time, and distance from your configured location as attributes. Data is refreshed every 10 minutes — the same cadence as the source.

### Addressing the map markers

A marker's entity id is derived from its station's device name — `geo_location.aare_bern_schonau` for "Aare – Bern, Schönau" — the same in every language. Two things still make that id an unreliable handle: Home Assistant appends a number when the same station is part of two entries (a favorite that also lies inside a radius overview), and markers registered by a version before 1.5.0 keep the localized id they were created with (`geo_location.gewasser_…`, `geo_location.water_…`). So do not address markers by entity id — use their `source` attribute, which is always `swiss_waters`:

- **Map card** — `geo_location_sources` draws every marker of this integration (also the ones hidden from the auto-generated overview), and it can put the live water temperature on the marker label:

  ```yaml
  type: map
  geo_location_sources:
    - source: swiss_waters
      label_mode: attribute
      attribute: temperature
  ```

- **Templates** — filter the `geo_location` domain on the `source` attribute instead of naming entities:

  ```jinja
  {{ states.geo_location
     | selectattr('attributes.source', 'eq', 'swiss_waters')
     | rejectattr('attributes.temperature', 'none')
     | selectattr('attributes.temperature', 'gt', 20)
     | map(attribute='name') | list }}
  ```

  This lists the stations in range whose water is currently warmer than 20 °C, in any language.

The sensors are not affected: their ids are built from the station ID and the entry (`sensor.swiss_waters_<station>_..._<entry>`), not from a name.

### Flood danger levels

| Level | Meaning |
|---|---|
| 1 | No or minor danger |
| 2 | Moderate danger |
| 3 | Considerable danger |
| 4 | High danger |
| 5 | Very high danger |

## Bathing sites

Two additional setup modes cover the ~215 official Swiss bathing sites — again either as a radius overview or as a single favourite:

| Entity | Description |
|---|---|
| `sensor` **Bathing water quality (seasonal assessment)** | Quality class `excellent` / `good` / `sufficient` / `poor` per the EU Bathing Water Directive, computed from the cantonal E. coli and intestinal enterococci samples of the four-season assessment period. Attributes: localised class label, the values of the most recent sample, sample count, canton, distance |
| `sensor` **Last sampling** | Date of the most recent sample behind that assessment |
| `sensor` **Bathing water temperature** | Live water temperature of the Zurich lake stations Tiefenbrunnen and Mythenquai, updated every 30 minutes; unavailable once the newest reading served by the community API is older than 6 hours (the API often lags the station by a few hours). For a bath of wiewarm.ch: the temperature the bath or a volunteer reported last, with the attributes `bath`, `basin`, `place`, `kind` (`outdoor_pool`, `indoor_pool`, `lake`, `river`, `brine`), `status` as the bath wrote it and `measurement_time`; unavailable once that report is older than two days |

### Pools, lakes and rivers of wiewarm.ch

[wiewarm.ch](https://www.wiewarm.ch) has collected bathing temperatures since 2001: the baths themselves and volunteers enter them, in the season usually once a day in the morning. About 180 baths with some 360 basins are listed. It is a community project, not an authority, so a value is as current as the last person made it; every sensor carries the time of its report and turns unavailable after two days without a new one.

- **In a radius overview** a switch at setup, *Pool, lake and river temperatures of wiewarm.ch*, adds the baths inside the radius. It is on for a new overview; an overview set up before version 1.12.0 keeps what it had and gets them once you switch it on under **Reconfigure**. A basin appears once it has reported within the last 30 days, so an outdoor pool closed for the winter shows up by itself when the season starts, and one that stopped reporting years ago never does.
- **As a favourite** every basin that reported this year or last is in the list of bathing sites, marked *(wiewarm.ch)*.

The list of all baths of wiewarm.ch is one request of about 0.25 MB. It is read once an hour and shared by all entries, about 6 MB a day, and only while at least one entry uses these baths.

**The quality class is not a live reading.** It is read once a day and shared by all entries. The cantons sample during the season and report to the FOEN afterwards, so the published assessment always lags the running season. The integration makes that explicit: the entity name says "seasonal assessment", the attributes carry a plain-text note and `live: false`, and the separate "Last sampling" sensor shows exactly how old the assessment is. Only the lake temperatures are live. A site without a sample in the four-season assessment period has no assessment: its quality and last-sampling sensors are unavailable until the FOEN publishes one.

The [dashboard strategy](https://github.com/prusuino/ha_swiss_waters#dashboard) gives every site a section of its own; a tile card per site works just as well if you build your own dashboard — see [Building it yourself](https://github.com/prusuino/ha_swiss_waters#building-it-yourself) for an example.

## Lakes from the lake model

For 86 Swiss lakes — from Lake Geneva and Lake Constance to small ones such as the Moossee or the Türlersee — the integration reads the **Alplakes lake model** of [Eawag](https://www.alplakes.eawag.ch), the Swiss Federal Institute of Aquatic Science and Technology. Add the integration, choose **Lake from the lake model** and pick the lake; each lake is an entry of its own with one device.

| Entity | Meaning |
|---|---|
| `sensor` **Water temperature (calculated)** | Surface water temperature now (°C). Attributes: the model step the value belongs to, the range of the forecast ensemble (`temperature_low`, `temperature_high`), and `forecast` — every three hours for the next four to five days, each with its range. |
| `sensor` **Water temperature tomorrow (calculated)** | Mean surface temperature of tomorrow, with the lowest and highest value of the day as attributes. Unknown while the model does not reach the end of tomorrow. |
| `sensor` **Ice thickness (calculated)** | Thickness of the ice cover (cm), 0 without ice. |
| `sensor` **Thermocline depth (calculated)** | Depth (m) of the layer where the warm surface water meets the cold deep water. Unknown while the lake is mixed from top to bottom, as in winter. |

**These are calculated values, not readings.** The model computes a lake from its shape and the weather — measured up to now, forecast beyond — and gives one temperature per depth for the whole lake. The water of a shallow bay or next to an inflow can differ by a few degrees. That is why every name says *calculated*, the sensors carry `calculated: true`, and they are kept apart from the measured values of the FOEN stations: where a federal station measures the temperature of your lake, that reading is the one to trust for the spot it stands at.

Large lakes are computed in basins and listed once per basin: Lake Zurich (lower lake, upper lake), Lake Lugano (northern and southern basin), Lake Constance (upper and lower lake) and Lake Lucerne (Kreuztrichter and Vitznau basin, Gersau and Treib basin, Lake Uri; the Alpnachersee is a lake of its own).

The trigger *Water temperature crossed a threshold* works with the calculated temperature as with a measured one. The model publishes a value every three hours and is run again about once a day, so the integration asks for a lake every three hours (two small requests) and moves the sensors along the series in between. If the service does not answer, the sensors keep following the forecast already read and turn unavailable only when it runs out.

## Trend

The FOEN feed carries only the latest reading of a station, so the integration keeps the readings it has seen for the last three hours and compares the newest one with the reading of about an hour before. Nothing is fetched for it. The readings are stored when Home Assistant stops, so the trend is there again right after a short restart. For a new station, after a pause of more than about an hour or after a power cut it reads *unknown* until half an hour of readings has come in.

| Measure | Steady while the change per hour stays below |
|---|---|
| Water level | 2 cm |
| Discharge | 5 % of the current flow (at least 0.05 m³/s) |
| Water temperature | 0.3 °C |

The trend sensor of a station follows its water level, or its discharge when the station reports no level. Use the state in a normal state trigger, for example to be told when a river next to the house starts to rise.

## Against the usual

"The Aare is two degrees warmer than usual": for every station with a series of at least ten years, the current water temperature and discharge are compared with the long-term mean of the FOEN for the time of the year.

- **What is usual.** The mean of each calendar month over the last 30 complete years (the attribute `period` names them), with a line drawn between the middles of two months, so the value does not jump on the first of a month.
- **On for favorites, off for a radius.** For a favorite station both sensors are there right away. For the stations of a radius overview they are created disabled; enable the ones you want in their entity settings.
- **What to make of it.** The usual value is a mean over whole months, day and night; a sunny afternoon is warmer than that also in a normal year. The discharge of a river is below its mean on most days, because a few floods lift the mean.
- **Sparing.** The monthly means come with one request per station from the FOEN's data service (`data.bafu.admin.ch`), are stored, and read again after three months. If that service does not answer, everything else goes on.

## Automations

### Blueprint: notify on flood danger

The repository ships a blueprint that sends a notification to your phone when the official flood danger level of one of your stations rises to a level you choose or above: station, level and the level's meaning, once when the level is reached. Import it once, then create an automation from it:

[![Import blueprint](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2Fprusuino%2Fha_swiss_waters%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fflood_notification.yaml)

An action field takes your own steps; the text is available there as `{{ message }}`.

### Triggers and conditions in the automation editor

On Home Assistant 2026.10 or newer the integration adds its own entries to the automation editor's trigger list, on 2026.11 or newer also to the condition list. They target the integration's own sensors (pick an entity, a station's device or an area); the usual *for* duration and behaviour options apply.

| Trigger | Fires when |
|---|---|
| **Flood danger level reached** | the official flood danger level of a station rises to the **minimum level** (2–5, default 3) or above — once, not on every change above it. A level that returns after a gap (the station or the service was unavailable) is compared with the last level before the gap: a river that rose during the outage still fires, one that was already at the level does not fire again |
| **Water temperature crossed a threshold** | the water temperature crosses the threshold you set (a number or another entity) |
| **Water level crossed a threshold** | the water level crosses the threshold you set |
| **Discharge crossed a threshold** | the discharge crosses the threshold you set |

| Condition | Passes while |
|---|---|
| **Flood danger level is at least** | the danger level of a station is at the **level** or above |
| **Flood danger level is below** | the danger level of a station is below the **level** |

```yaml
triggers:
  - trigger: swiss_waters.flood_danger_level_reached
    target:
      entity_id: sensor.swiss_waters_2135_danger_level_xrxp
    options:
      minimum_level: 3
  - trigger: swiss_waters.water_temperature_crossed_threshold
    target:
      entity_id: sensor.swiss_waters_2135_temperature_xrxp
    options:
      threshold:
        type: above
        value:
          number: 18
conditions:
  - condition: swiss_waters.is_flood_danger_below
    target:
      entity_id: sensor.swiss_waters_2135_danger_level_xrxp
    options:
      level: 3
```

**Tell me when the river starts to rise** (state trigger on the [trend](https://github.com/prusuino/ha_swiss_waters#trend) sensor of a station):

```yaml
triggers:
  - trigger: state
    entity_id: sensor.swiss_waters_2135_trend_xrxp
    to: rising
```

## Dashboard

The integration ships a **dashboard strategy**: a recipe Home Assistant renders in the browser, rather than a dashboard written into your configuration. Nothing is stored, nothing is overwritten, and the result follows your setup — add a station or a bathing site and it appears on the next page load; delete an entry and it is gone, with no leftover card.

### Adding the strategy as a resource

The integration serves the strategy file, but registering it as a Lovelace resource is left to you — the resource list is part of your dashboard configuration, and an integration has no business writing into it. It is a one-time step:

**Settings → Dashboards → ⋮ (top right) → Resources → + Add resource**

| Field | Value |
|---|---|
| URL | `/swiss_waters_files/swiss-waters-dashboard.js` |
| Resource type | JavaScript module |

Then reload the page (Ctrl/Cmd+Shift+R). The *Resources* entry is only shown when **Advanced mode** is enabled in your user profile (click your name at the bottom of the sidebar).

### Creating the dashboard

1. **Settings → Dashboards → + Add dashboard → New dashboard from scratch**, give it a name.
2. Open it, then **✏️ (edit) → ⋮ → Raw configuration editor**.
3. Replace the entire content with:

```yaml
strategy:
  type: custom:swiss-waters
views: []
```

4. Save.

You get:

- a **Map** view — every monitoring station on a full-screen map, each marker labeled with its current water temperature (only shown when station markers exist; a setup with bathing sites alone has none);
- a **Stations** view — one section per monitoring station with its water temperature, water level, discharge and flood danger level as tiles (only the measures the station reports);
- a **Bathing sites** view — one section per bathing site with its quality class and the date of the last sampling, or the live water temperature for the Lake Zurich stations;
- a **Lakes** view — one section per lake of the lake model with its calculated water temperature now and tomorrow, ice thickness and thermocline depth.

View titles follow your Home Assistant language (German, English, French, Italian).

The strategy also appears under **+ Add dashboard** as *Swiss Waters*, which does the same thing without the raw editor.

Everything the strategy produces is a normal Home Assistant dashboard. If you would rather arrange things yourself, build your own dashboard with the entities above — see [Building it yourself](https://github.com/prusuino/ha_swiss_waters#building-it-yourself). The strategy is an offer, not a requirement.

### Adjusting the strategy

A strategy dashboard has no card editor — the layout is generated fresh on every load. You still have two ways to shape it without giving that up:

**Options.** Anything you add under `strategy:` is passed to the recipe:

```yaml
strategy:
  type: custom:swiss-waters
  title: My title
  max_columns: 3
views: []
```

| Option | Effect |
|---|---|
| `title` | dashboard title |
| `max_columns` | column count of the generated section views |
| `map: false` | leave out the full-screen map view |

**One view inside your own dashboard.** Instead of a separate dashboard, let the strategy fill a single view of one you already have. Open your dashboard's raw configuration editor and add a view:

```yaml
views:
  - title: Home
    # ... your own cards ...
  - title: Swiss Waters
    strategy:
      type: custom:swiss-waters
```

That view is regenerated like the full dashboard is, so new config entries still appear by themselves, while every other view stays yours to edit. The same options work here too.

> **Take control** (⋮ menu) turns a strategy dashboard into a static one you can edit card by card — but it is one-way: the dashboard stops following your config entries from then on. Prefer the two approaches above.

### Building it yourself

Every monitoring station becomes a `geo_location` entity, so Home Assistant's **built-in Map card** can display them — no custom card and no extra Marketplace download required. The card can label each marker with the station's current water temperature out of the box, via its `label_mode: attribute` option.

To set this up:

1. Open the dashboard you want to use (or create a new one under **Settings → Dashboards → Add dashboard**).
2. Choose **Edit dashboard → Add card → Manual**.
3. Paste the following configuration:

```yaml
type: map
geo_location_sources:
  - source: swiss_waters
    label_mode: attribute
    attribute: temperature
default_zoom: 9
```

Bathing sites have no map marker; two **Tile cards** per site show the quality class and the sampling date at a glance. The entity IDs follow the pattern `sensor.swiss_waters_bathing_<site>_quality_<entry>` / `_last_sample_<entry>` / `_temperature_<entry>` (`<entry>` = the last four characters of the config entry's id; sites set up before 1.5.0 keep their ids without it) — copy the exact IDs from the entity list of the site's device (Settings → Devices & services → Swiss Waters):

```yaml
type: tile
entity: sensor.swiss_waters_bathing_<site>_quality_<entry>
name: <Site name> – quality
```

```yaml
type: tile
entity: sensor.swiss_waters_bathing_<site>_last_sample_<entry>
name: <Site name> – last sample
```

The Lake Zurich temperature stations and the baths of wiewarm.ch provide only `sensor.swiss_waters_bathing_<site>_temperature_<entry>` (no quality class or sampling date).

The integration never creates or modifies a dashboard on your behalf — the strategy above is rendered by your browser and stores nothing, and your dashboards stay entirely under your own control.

> **Note:** the station entities are hidden by default so they don't flood Home Assistant's auto-generated overview map. This only affects entities the first time they are registered; the Map card — in the strategy as well as in the snippet above — finds them regardless, because it selects them by source.

## Language

Entity names, device info, and the config flow adapt automatically to your Home Assistant language setting — German, English, French, and Italian are supported, with English as the fallback.

## Installation

### Home Assistant Marketplace (recommended)

1. Open **Settings → Marketplace** (Home Assistant 2026.11 or newer; on older versions open **HACS**), search for **"Swiss Waters"** and download it — or use the button, which opens the integration directly in your Marketplace:

   [![Open in Marketplace](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=prusuino&repository=ha_swiss_waters&category=integration)

2. Restart Home Assistant.

The integration is listed in the Marketplace default catalog (formerly the HACS default store), so no custom repository is needed.

### Manual

1. Copy the `custom_components/swiss_waters` folder into your Home Assistant `config/custom_components/` directory.
2. Restart Home Assistant.

## Setup

1. Go to **Settings → Devices & Services → Add Integration**.
2. Search for **"Swiss Waters (BAFU)"** and choose a mode:
   - **Radius overview:** all stations within a radius around a location (latitude/longitude default to your Home Assistant home location).
   - **Favorite a single station:** pick one station by name from the searchable dropdown (e.g. "Aare – Bern, Schönau") — independent of any location, useful for your favorite swimming river.
   - **Bathing sites within a radius:** every official bathing site around a location, plus the Zurich lake stations when they lie inside the radius and, with the switch on, the baths that report to wiewarm.ch. The wizard checks that the radius contains at least one site.
   - **Single favourite bathing site:** one bathing site picked by name — the Zurich lake stations Tiefenbrunnen and Mythenquai and the baths of wiewarm.ch are in that list as well.
   - **Lake from the lake model:** one lake picked by name, with its calculated water temperature and forecast — see [Lakes from the lake model](https://github.com/prusuino/ha_swiss_waters#lakes-from-the-lake-model). The lake nearest to your home is suggested.
3. Done. Add the integration again for further favorites or another radius — every entry is independent, and all modes combine freely.

**Changing an entry later.** Open the entry's menu (⋮) under **Settings → Devices & services → Swiss Waters (BAFU)** and choose **Reconfigure**: an overview takes a new location or radius, a favorite takes another station or bathing site, a lake entry another lake. Stations and sites that stay selected keep their entities and history; those that drop out are removed with their devices, new ones are added after the reload.

## Removal

1. **Settings → Devices & services → Swiss Waters (BAFU)**, open the entry's menu (⋮) and choose **Delete**; repeat for every radius and favorite. The entities, their history and the devices go with the entry.
2. If you use the bundled dashboard strategy, delete that dashboard under **Settings → Dashboards**.
3. Remove the integration itself in the **Marketplace** (or HACS), then restart Home Assistant. With a manual installation, delete `custom_components/swiss_waters` instead.

## Troubleshooting

- **Sensors or map markers are "unavailable".** The data service could not be reached, or the station's latest reading is older than 6 hours and is no longer shown as current. They return on their own with the next current reading (see [Notes](https://github.com/prusuino/ha_swiss_waters#notes)).
- **The trend reads "unknown".** The trend is built from the readings the integration has seen. For a new station, and after a longer pause or a power cut, it needs half an hour of readings (see [Trend](https://github.com/prusuino/ha_swiss_waters#trend)).
- **My station has no temperature or no discharge sensor.** Sensors are only created for the measures a station reports: only about a third of the network has temperature probes, and lake stations have no discharge (see [Notes](https://github.com/prusuino/ha_swiss_waters#notes)).
- **The bathing water temperature is unavailable.** The source of the two Lake Zurich stations often serves its newest record a few hours behind; beyond 6 hours the sensor is unavailable rather than showing an old reading as live (see [Bathing sites](https://github.com/prusuino/ha_swiss_waters#bathing-sites)). A bath of wiewarm.ch is unavailable when nobody has reported its temperature for two days, which is the normal state of an outdoor pool in winter.
- **Quality class and last sampling of a bathing site are unavailable.** The site has no sample in the four-season assessment period, so it has no assessment until the FOEN publishes one (see [Bathing sites](https://github.com/prusuino/ha_swiss_waters#bathing-sites)).
- **Thermocline depth or tomorrow's water temperature of a lake is "unknown".** The thermocline is unknown while the lake is mixed from top to bottom, as in winter; tomorrow's temperature while the model does not reach the end of tomorrow (see [Lakes from the lake model](https://github.com/prusuino/ha_swiss_waters#lakes-from-the-lake-model)).
- **The stations are not on my map.** The markers are hidden from Home Assistant's auto-generated overview map. A map card that selects them by source shows them (see [Addressing the map markers](https://github.com/prusuino/ha_swiss_waters#addressing-the-map-markers)).
- **The dashboard strategy is not offered under + Add dashboard.** Its file is not registered as a dashboard resource yet; that one-time step is left to you (see [Adding the strategy as a resource](https://github.com/prusuino/ha_swiss_waters#adding-the-strategy-as-a-resource)).
- **A repair notice names a favorite station or bathing site.** It is no longer in the FOEN list. The notice disappears on its own once it is listed again; if it is gone for good, delete its device under **Settings → Devices & services** (see [Notes](https://github.com/prusuino/ha_swiss_waters#notes)).
- **Something else.** Switch on debug logging on the integration's page (**Enable debug logging**), reproduce the problem, switch it off again and attach the log together with the entry's **Download diagnostics** file to an [issue](https://github.com/prusuino/ha_swiss_waters/issues). Coordinates and distances are redacted; entity ids and names can contain a place name.

## Quality scale

The integration declares **Platinum** on the [Home Assistant integration quality scale](https://developers.home-assistant.io/docs/core/integration-quality-scale/). Bronze: a config flow with tests, unique ids for every entity, brand images, installation and removal instructions, a connection check before an entry is created, no duplicate entries, runtime data on the config entry. Silver on top of it: the entities and the map markers turn unavailable when the data cannot be read or a reading is too old, and that is logged once, the entry unloads cleanly, every setup parameter is documented, parallel updates are declared, and the tests cover more than 95 % of the code (the test workflow fails below that). Gold on top of that: a device per station and per bathing site, stations that enter a radius added on the next refresh, devices of stations and sites that left a reconfigured entry deleted, a diagnostics download, repair notices, a Reconfigure flow, entity names, icons and error messages from the translation files in German, English, French and Italian, and documentation of the data updates, use cases, examples, known limitations and troubleshooting. Every entity is a primary value, so none is disabled by default. Platinum on top of that: no Python dependencies and Home Assistant's own web session for every request, and the whole code is typed and checked by mypy in strict mode on every push. The tier is self-assessed, as it is for every custom integration; the per-rule status is in `custom_components/swiss_waters/quality_scale.yaml`.

## Notes

- **Repairs.** When the FOEN data service or the lake model has not answered for several refreshes in a row, or when a favorite station or bathing site is no longer in the FOEN list, a notice appears under **Settings → Repairs** that says what happened and what to do; it disappears on its own once the service answers again or the item is listed again.
- Stations that newly fall within your radius (the network changes rarely) get their sensors and their map marker with the next update — no reload needed. A measure a station starts reporting later is picked up the same way.
- Not every station reports every measure: lake stations have no discharge, and only about a third of the network has temperature probes. Sensors are only created for measures a station actually reports.
- Stations and bathing sites that disappear from the source keep their entities, which turn unavailable; if a station is gone for good, delete its device under **Settings → Devices & services**.
- If LINDAS is unreachable, entities become unavailable rather than showing stale data; the seasonal quality class stays until its daily refresh fails, and the lake and pool temperatures come from other services and go on. The same applies to a reading that is no longer current: a FOEN reading or a Zurich lake temperature older than **6 hours** makes its sensors unavailable and blanks the measured values on the map marker — the measurement time stays visible as an attribute. The Zurich temperatures come from a community-run API that often serves its newest record a few hours behind the station; while it lags beyond the limit, the temperature sensor is unavailable rather than showing an old reading as live. A bathing site without a sample in the four-season assessment period has no assessment, and its quality and last-sampling sensors are unavailable.
- This integration is unofficial and not affiliated with, endorsed by, or supported by the FOEN. It only reads their published data via the official LINDAS service.
- **Download diagnostics** (entry menu under **Settings → Devices & services**) gives the entry's configuration, what the integration last fetched and the current state of its entities, with coordinates, distances, credentials and the entry's title and unique id redacted. Entity ids and names stay readable and can contain a place or stop name, so look through the file before attaching it to a public issue.

## Data source & license

This integration reads live data from the FOEN's hydrological monitoring network via the Swiss federal LINDAS linked-data service. The FOEN requires that the data source is always credited — every entity sets Home Assistant's `attribution` attribute accordingly ("Data: Swiss Federal Office for the Environment FOEN (BAFU)").

Bathing water quality comes from the FOEN's "Qualität der Badegewässer" cube on the same LINDAS service. The bathing water temperatures of the stations Tiefenbrunnen and Mythenquai are published by the **City of Zurich** (water police) as open data under **CC0**, retrieved through the API listed in that dataset; those entities credit both sources. The temperatures of pools, lake and river baths come from **[www.wiewarm.ch](https://www.wiewarm.ch) and participating baths and individuals**, licensed **CC BY-SA 3.0**; their entities credit wiewarm.ch.

The lake values come from the **Alplakes** lake model of **Eawag** (Simstrat), licensed [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/); the lake sensors credit it as "Data: Alplakes, Eawag (CC BY 4.0)". The service is rate limited and asks clients to name themselves, so the integration sends its name, version and repository address with these requests — nothing about you or your installation.

Six hosts are contacted, all over HTTPS: `lindas.admin.ch` (hydrological data) and `environment.ld.admin.ch` (bathing water quality, only when an entry uses the official sites), both run by the Swiss federal administration, and `tecdottir.metaodi.ch`, a community-run API — not a federal service — that republishes the City of Zurich lake data. The fourth, `alplakes-api.eawag.ch`, is run by Eawag and contacted only when a lake is set up. The fifth, `www.wiewarm.ch`, is a community project and contacted only when an entry uses its baths. The sixth, `data.bafu.admin.ch`, is the data service of the FOEN and gives the long-term monthly means of a station, once every three months. Every request consists of a fixed query, a station code or the key of a lake; the location and radius you configure are applied locally and never leave your Home Assistant instance.

## Disclaimer

This integration is provided **as-is, without any warranty**. Data is retrieved from a third-party published source and may be inaccurate, delayed, incomplete, or unavailable. Do not rely on this integration for safety-critical decisions — for official flood warnings, always consult the authorities (e.g. [www.naturgefahren.ch](https://www.naturgefahren.ch)). The author(s) accept **no responsibility or liability** for any damage, loss, incorrect readings, or other issues arising from using this integration, whether it stops working, behaves unexpectedly, or never worked correctly for your setup in the first place.

## License

Source code: MIT — see [LICENSE](https://github.com/prusuino/ha_swiss_waters/blob/main/LICENSE).

## Related integrations

More Home Assistant integrations from the same author:

- [Swiss Public Alerts](https://github.com/prusuino/ha_swiss_public_alerts) — official Alertswiss warnings for your location
- [Swiss Earthquakes](https://github.com/prusuino/ha_swiss_earthquakes) — recent earthquakes from the Swiss Seismological Service on a map
- [Swiss Avalanche Bulletin](https://github.com/prusuino/ha_swiss_avalanche_bulletin) — SLF avalanche danger for your region
- [Swiss Electricity Price](https://github.com/prusuino/ha_swiss_electricity_price) — official ElCom electricity tariffs for your municipality
- [Swiss Solar Reference Price](https://github.com/prusuino/ha_swiss_solar_reference_price) — Swiss solar feed-in reference market price
- [Swiss Charging Stations](https://github.com/prusuino/ha_swiss_charging_stations) — real-time availability and prices of public EV charging stations in Switzerland
- [Swiss Public Transport](https://github.com/prusuino/ha_swiss_transport) — departure boards and connections for Swiss public transport
- [Swiss Parking](https://github.com/prusuino/ha_swiss_parking) — real-time parking availability in Swiss cities
- [Austrian Charging Stations](https://github.com/prusuino/ha_austrian_charging_stations) — real-time availability of public EV charging stations in Austria
- [Innoxel Master 3](https://github.com/prusuino/ha_innoxel_master3) — local control for INNOXEL building automation
- [Swiss Hail Protection](https://github.com/prusuino/ha_swiss_hail_protection) — Swiss hail warnings for your blinds: the official VKF hail-protection signal or the MeteoSwiss hail radar around your location
- [Swiss Lottery](https://github.com/prusuino/ha_swiss_lottery) — the latest Swiss Lotto, EuroMillions and EuroDreams draws from Swisslos, your tickets checked against every draw, with a dashboard card
- [Swiss Meteo](https://github.com/prusuino/ha_swiss_meteo) — MeteoSwiss open data: local forecast, live station values, official warnings, pollen, radar, station history and dashboard cards
- [Swiss Solar Forecast](https://github.com/prusuino/ha_swiss_solar_forecast) — PV production forecast from the MeteoSwiss local forecast and the Sonnendach solar cadastre
- [Marstek Venus Surplus Control](https://github.com/prusuino/ha_venus_surplus_control) — runs a Marstek Venus battery from PV surplus, also next to an inverter battery
- [Swiss Shared Mobility](https://github.com/prusuino/ha_swiss_shared_mobility) — shared bikes, e-scooters and cars available near you in Switzerland
- [RD30 Digital Interface](https://github.com/prusuino/ha_rd30) — 30 contact inputs of an AK MODUL-BUS RD30 over a serial device server
- [Swiss Webcams](https://github.com/prusuino/ha_swiss_webcams) — the weather cameras of MeteoSwiss and any webcam of your own, with a card for panoramas

## Support

If you find this integration useful, you can support its development:

<a href="https://www.buymeacoffee.com/prusuino"><img src="https://cdn.buymeacoffee.com/buttons/v2/default-yellow.png" alt="Buy Me a Coffee" height="41"></a>
