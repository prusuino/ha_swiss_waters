# Changelog

## 1.14.1 — 2027-01-01

- **Fixed: the flood trigger could miss a rise across an outage.** With the behaviour *all* or a duration, a danger level that went from 1 to 3 while the station was unavailable in between did not fire.
- **Fixed: bathing sensors unavailable through one lake station.** An unexpected answer of the source for the live temperatures of Lake Zurich took every bathing sensor of the entry with it. Such an answer now only costs that temperature, and the source is asked only by entries that show one of its stations.

## 1.14.0 — 2026-12-27

- **New: warmer than usual?** Two sensors per station compare the water temperature and the discharge with what is usual for the time of the year: the mean of the last 30 complete years, for stations with at least ten years of data. *Water temperature vs. usual* gives the difference in °C, *Discharge vs. usual* the share in percent. They are on for a favorite station and created disabled for the stations of a radius overview.
- For this the monthly means of each station are read once from the FOEN's data service (`data.bafu.admin.ch`), stored, and read again after three months.

## 1.13.0 — 2026-12-25

- **The trend survives a restart.** *Rising*, *steady* or *falling* is there again as soon as Home Assistant is back, instead of reading *unknown* for half an hour. The readings of the last three hours are stored when Home Assistant stops and deleted together with the entry; in between nothing is written to the disk. After a pause of more than about an hour, or a power cut, the trend is built afresh as before.

## 1.12.2 — 2026-12-24

- **Quality scale: Platinum.** The whole code is typed and checked by mypy in strict mode on every push (the last open rule, `strict-typing`). Nothing changes in what the integration does: entities, ids, attributes and settings are as before.

## 1.12.1 — 2026-12-22

- **Fixed: a months-old reading could appear as current**, danger level included, when a station is listed twice in the FOEN data.
- **Fixed: an outage of the FOEN bathing data also took down the lake and pool temperatures**, which come from other services.
- **Far less traffic for bathing sites.** The seasonal quality data is read once a day and shared by all entries instead of every 30 minutes for each one, and not at all for a favourite that does not need it.

## 1.12.0 — 2026-12-19

- **New: how warm is the pool?** The bathing sites can now include the baths that report their water temperature to [wiewarm.ch](https://www.wiewarm.ch): outdoor and indoor pools, lake and river baths, about 180 baths with some 360 basins. Each basin becomes a device with a *Bathing water temperature* sensor and the attributes `bath`, `basin`, `place`, `kind`, `status` and `measurement_time`.
- **A choice at setup.** A radius overview of bathing sites has a new switch, *Pool, lake and river temperatures of wiewarm.ch*: on for a new overview, off for an existing one until you switch it on under **Reconfigure**. In the list of single favourite bathing sites the baths appear marked *(wiewarm.ch)*.
- **Honest about age.** The values are entered by the baths and by volunteers, usually once a day in the season. A temperature older than two days is not shown as current: the sensor turns unavailable. An overview takes up a basin once it has reported within the last 30 days, so a pool closed for the winter appears by itself when it opens.
- The data of wiewarm.ch is licensed CC BY-SA 3.0 and credited on these sensors. If wiewarm.ch cannot be reached, the official bathing sites go on unchanged.

## 1.11.2 — 2026-12-15

- **README rewritten.** Short highlights at the top, the features as chapters of their own before the installation, then automations and troubleshooting. All links are full links, so they also work where the README is shown outside GitHub.
- Nothing changes in how the integration works.

## 1.11.1 — 2026-12-11

- **Fixed: a false notice "favourite station no longer listed".** A station can be missing from a single answer of the FOEN while its reading is being rewritten; the notice under Repairs appeared at once and stayed until the next refresh. It now appears only when the station has been missing for an hour, and still goes away as soon as the station is listed again.

## 1.11.0 — 2026-12-05

- **New: lakes from the lake model.** A new kind of entry, *Lake from the lake model*, adds one of 86 Swiss lakes with the values of the Alplakes lake model of Eawag: the surface water temperature now and — as an attribute — every three hours for the next four to five days with the range of the forecast ensemble, the mean temperature of tomorrow, the ice thickness and the depth of the thermocline. The lake nearest to your home is suggested; large lakes are listed per basin.
- **Calculated, and marked as such.** The model computes one value for the whole lake from its shape and the weather; it is not a reading, and a shallow bay can be warmer. Every name says *calculated*, the sensors carry `calculated: true`, and the measured values of the FOEN stations stay what they were.
- **Gentle on the service.** A lake is read every three hours with two small requests (about 4.5 kB together); in between, and while the service does not answer, the sensors move along the forecast already read. A notice under Repairs appears when the lake model has not answered three times in a row.
- **Dashboard and automations.** The bundled dashboard strategy gets a *Lakes* view, and the trigger *Water temperature crossed a threshold* works with the calculated temperature.
- Nothing changes for existing entries.

## 1.10.0 — 2026-12-01

- **Quality scale: Gold.** The integration now meets the Gold rules of the Home Assistant integration quality scale (before: Silver). The sensor names moved from the integration's own table to Home Assistant's translation files, the icons of the sensors and the map markers moved to `icons.json`, and the messages of a failed update (the FOEN station data or the bathing water data unreachable or unreadable) are translated into German, English, French and Italian.
- **What you notice: nothing has to be changed.** The names read as before, with the station or bathing site in front — *Aare – Bern, Schönau Water temperature* — and are still shown in your Home Assistant language. Entity ids, values and history stay as they are, and a name you set yourself is kept. The icons look the same too, but Home Assistant now takes them from the integration's icon file, so the sensors and map markers no longer carry an `icon` attribute; a template or card that read `state_attr(…, 'icon')` gets nothing there any more. All other attributes are unchanged. No entity is disabled by default: every sensor is a value people set the integration up for.

## 1.9.2 — 2026-11-30

- **The dashboard updates itself.** The dashboard strategy file is now served so that the browser asks Home Assistant on every page load whether it has changed, and gets a short "not modified" until an update of the integration brings a new one. Before, the browser decided on its own how long to keep its copy, and could show the old dashboard for hours or days after an update. The resource URL needs no `?v=…`; existing resource entries keep working.

## 1.9.1 — 2026-11-24

- **Diagnostics without distances.** The diagnostics download no longer contains distances: the state of the map markers (their distance from the home zone), distance sensors and every distance field are redacted, like the coordinates already were. The points they lead to are public, so a handful of distances was enough to work out where they were measured from. If you posted a diagnostics file publicly, consider removing it.

## 1.9.0 — 2026-11-23

Checked against the live sources of 23 November 2026: all 232 stations read correctly, no data error found.

- **New: trend.** A sensor per station says whether the water is *rising*, *steady* or *falling* — the newest water level against the one of about an hour before, or the discharge at a station without a level. The level, discharge and temperature sensors carry `trend` and `change_per_hour` as attributes. Worked out from the readings the integration has seen; no extra request. After a restart the trend is back once half an hour of readings has come in.
- **Fixed: the trigger "Flood danger level reached" missed a rise during an outage.** When a station or the data service was unavailable while the danger level rose, the trigger did not fire once the level came back, because Home Assistant ignores changes out of "unavailable". The level is now compared with the last one before the gap: a river that rose during the outage fires, one that was already at the level does not fire a second time.
- **Quality scale Silver.** Parallel updates are declared and the test suite grew from 19 to 79 tests covering 98 % of the code (41 % before); the test workflow fails below 95 %.

## 1.8.2 — 2026-11-19

- The Home Assistant Marketplace lists the integration under *Weather & alerts → Public warnings*. The repository is marked as made for Switzerland. Nothing changes in how the integration works.

## 1.8.1 — 2026-11-09

- **Version on the service card.** The integration's version now appears on its service card under Settings → Devices & services, where the entities are listed.

## 1.8.0 — 2026-11-09

- **Quality scale Bronze.** The integration keeps its coordinator in the config entry's runtime data, the README gained removal instructions and a quality-scale section, and the manifest declares the **bronze** tier. A test suite (station record merge, freshness, distance, bathing water classification, config flow with radius, favorite, duplicate, unreachable service and reconfigure) runs on every push. No change to entities or configuration.

## 1.7.0 — 2026-11-08

- **New: repair notices.** A notice under **Settings → Repairs** when the FOEN data service has not answered for three refreshes in a row (it clears itself with the next successful refresh), and when a favorite station or bathing site is no longer in the FOEN list, with a pointer to *Reconfigure*. In all four languages.
- **New: triggers and conditions in the automation editor** (Home Assistant 2026.10 / 2026.11 or newer). Triggers: *Flood danger level reached* (from a minimum level, fires once when the level is reached), *Water temperature crossed a threshold*, *Water level crossed a threshold* and *Discharge crossed a threshold*, each targeting the integration's own sensors of that measure. Conditions: *Flood danger level is at least* and *Flood danger level is below*. In all four languages; on older versions the entries are simply not offered.
- **New: a blueprint, *notify on flood danger*.** One-click import from the README: picks the flood danger level sensors of your stations, a minimum level and your phone, and sends station, level and the level's meaning once when the level is reached; an action field takes your own steps with the text as `{{ message }}`.
- **New: reconfigure an entry in place.** The entry's menu under **Settings → Devices & services** now offers *Reconfigure*, with the form of the entry's own mode: another location or radius for an overview, another station or bathing site for a favorite. The entry keeps its id, so stations and sites that stay selected keep their entities, ids and history; the entities and devices of those that drop out of the selection are removed, and the reload adds the new ones. The form checks the selection against the data service as the setup form does and refuses a change that would duplicate another entry. Suggested entity ids keep the short entry tag they were created with.

## 1.6.1 — 2026-11-06

- **Fixed: the diagnostics download could contain private values.** The entry's unique id went out unredacted: depending on the integration it holds the coordinates of the entry or, for a VKF entry of Swiss Hail Protection, the device serial. The text of the last error could also repeat a request URL. The unique id, the entry title and the entry's name and location fields are now redacted, and only the type of the last error is reported. If you have shared a diagnostics file from the previous version, consider it exposed.

## 1.6.0 — 2026-11-06

- **New: diagnostics download.** The entry menu under **Settings → Devices & services** offers *Download diagnostics*: the entry's configuration, what was last fetched and the current state of its entities, with coordinates, credentials and other personal values redacted and long lists cut. Attach it to an issue report.

## 1.5.2 — 2026-11-05

- **Maintenance release for the Home Assistant Marketplace.** Home Assistant 2026.11 replaces HACS with the built-in Marketplace (Settings → Marketplace); the README now describes installation and updates through it. The release ships the integration as a zip asset, which the Marketplace (and HACS) download in one piece.
- No functional changes. Existing entities, their ids and your configuration are unchanged.

## 1.5.1 — 2026-10-18

- **Fixed: a failed registration of the dashboard strategy file is retried.**
  The static path for `/swiss_waters_files/` was marked as served before the
  registration had gone through, so one failed attempt (for example while the
  HTTP component was not ready yet) left the dashboard strategy unreachable
  until the next restart. The marker is now released again when the
  registration raises, and the next config entry setup registers the path.
  Nothing changes for existing entities or configuration.

## 1.5.0 — 2026-08-29

Review follow-ups. Nothing to do on update: every existing entity keeps its entity id, unique ids are unchanged, and no configuration change is needed.

- **Fixed: sensor entity ids are scoped to the config entry.** A sensor registered from this version on is suggested as `sensor.swiss_waters_<station>_<measure>_<entry>` (`<entry>` = the last four characters of the config entry id, lower case), so a station that is part of a favorite *and* of a radius overview gets two distinct ids instead of a `_2` suffix on the second one. Home Assistant applies a suggested id only when it registers an entity for the first time — the sensors you already have keep the id they have.
- **Changed: map markers are named after their station.** A marker's name is now the station's device name ("Aare – Bern, Schönau") without the localized "Water"/"Gewässer" prefix, and a marker registered from this version on gets a language-neutral id (`geo_location.aare_bern_schonau`). Existing markers keep their id; the README still recommends selecting markers by `source: swiss_waters`.
- **Fixed: stale readings are no longer shown as current.** A FOEN reading or a Zurich lake temperature older than 6 hours makes its sensors unavailable and blanks the measured values on the map marker; the measurement time stays visible as an attribute. The limit for the lake temperatures allows for the community API, which often serves its newest record a few hours behind the station; while it lags beyond the limit, the temperature sensor is unavailable rather than showing an old reading as live. A bathing site without a sample in the four-season assessment period has no assessment — its quality and last-sampling sensors are unavailable instead of unknown.
- Fixed: the published version of the FOEN bathing water dataset is resolved again every 24 hours and whenever a query comes back empty, so a newly published dataset is picked up without a restart; an empty dataset is reported in the log once.
- Fixed: new stations, new bathing sites and measures a station starts reporting later get their sensors with the next update — a reload is no longer needed. Entities of stations that disappear from the source are kept and turn unavailable.
- Fixed: setting up a bathing radius now checks that at least one bathing site (or Zurich lake station) lies inside the radius and says so otherwise; the favourite bathing site picker reports an unreachable LINDAS instead of silently offering only the two Zurich stations.
- Changed: a LINDAS outage during setup is logged as a warning without a traceback, an unreadable answer from a data service is reported as such instead of as "unreachable", and the setup wizard fetches the station and site lists once per run instead of twice.
- Changed: the setup wizard's step titles use the same product name in every language.
- Docs: SECURITY.md and the README name the three hosts the integration talks to — including the community-run `tecdottir.metaodi.ch` API for the Zurich lake data — and state that your location never leaves your instance; the README's setup section lists all four modes.
- Updated the bundled dashboard-strategy core to 1.1.1: `map: false` now also removes a map section inside a view, `max_columns` is honoured in the view-strategy flavour, and a view's header is kept when the strategy fills a single view. No change to the integration itself.

## 1.4.0 — 2026-08-29

The dashboard that 1.3.0 removed has a replacement: a **dashboard strategy**. A strategy is a recipe Home Assistant renders in the browser at display time — it stores nothing, overwrites nothing, and reflects your current setup on every page load. Add a station or a bathing site and its section appears; delete an entry and it is gone, with no stale card left behind. It is entirely optional, and existing dashboards are not touched.

- **New: dashboard strategy `custom:swiss-waters`.** It renders a full-screen **Map** of the monitoring stations (markers labeled with the water temperature; the view is left out when no station markers exist, so a bathing-only setup gets no empty map), a **Stations** view with one section per station (water temperature, water level, discharge and flood danger level as tiles — only the measures the station reports), and a **Bathing sites** view with one section per site (quality class and last sampling, or the live water temperature of the Lake Zurich stations). It also appears under **Settings → Dashboards → + Add dashboard**, can fill a single view of a dashboard you already have, and honours `title`, `max_columns` and `map: false` as options. Setup is in the README; in short, a new dashboard with:

  ```yaml
  strategy:
    type: custom:swiss-waters
  views: []
  ```

- **One-time step: register the resource.** The integration serves the file at `/swiss_waters_files/swiss-waters-dashboard.js` but does not add it to your Lovelace resources — the resource list is part of your dashboard configuration, and the integration stays out of it. Add it once under **Settings → Dashboards → ⋮ → Resources** with type *JavaScript module*, then reload the page.
- Changed: the minimum Home Assistant version is now **2025.4.0** (previously 2024.1.0). Serving the file uses the static-path API from 2024.7, and the generated dashboard relies on the sections view with heading cards and `grid_options` (2024.10/2024.11) and on the map card's attribute labels for geo-location sources (2025.4) — the same feature the README's manual map card has always used.
- Added: `http` is declared as a dependency in the manifest, so the static path is registered when the integration loads.
- Fixed: the map markers now become **unavailable** while the FOEN data source is unreachable — exactly like the station sensors — instead of keeping their last water temperature on the map label indefinitely. They come back by themselves with the next successful update.
- Nothing to do on update: no entity id, name or hidden/visible setting changes. The map markers have carried the config entry in their unique id since 1.0.0, so a favorite station that also lies inside a radius overview keeps its own marker in each entry.
- README: the installation section now describes the HACS listing (search for "Swiss Waters" in HACS, or use the *Open in HACS* button) instead of the custom-repository route, and a new section explains how to address the map markers — their entity ids follow the localized entity name, so cards and templates should select them by `source: swiss_waters` instead.

## 1.3.0 — 2026-08-29

**Breaking:** the integration no longer creates a "Swiss Waters" dashboard for you, and no longer adds a "Bathing sites" view to it. It wrote directly into Home Assistant's internal Lovelace storage, which could silently discard the entry again, recreated the dashboard even after a user had deliberately deleted it, and appended the bathing view to a dashboard the user may have customised. Dashboards are now left entirely to the user. An existing dashboard from an earlier version is kept and kept working — nothing is deleted on update. The README explains how to add the built-in Map card and a tile per bathing site; the map card configuration is unchanged, so an existing dashboard needs no adjustment.

- Entities that a user made visible by hand are no longer hidden again on every restart. New station entities are still hidden by default so they don't flood the auto-generated overview map; existing ones are no longer rewritten.
- A failure while fetching the live lake temperatures is now reported like any other data problem (entities unavailable) instead of surfacing as an unexpected error with a traceback.

## 1.2.0 — 2026-07-26

Bathing sites: bathing water quality and live lake bathing temperatures.

- **Two new setup modes**: *bathing sites within a radius* and *a single favourite bathing site*, alongside the existing monitoring-station modes
- One device per official bathing site with its **bathing water quality** class (excellent / good / sufficient / poor) per the EU Bathing Water Directive, computed from the cantonal E. coli and intestinal enterococci samples of the four-season assessment period published by the FOEN
- The assessment is explicitly **not a live reading**: the entity is named "Bathing water quality (seasonal assessment)", carries a plain-text note and `live: false`, and every site gets a dedicated **"Last sampling"** date sensor
- **Live bathing water temperature** of the two Zurich lake stations Tiefenbrunnen and Mythenquai (water police Zurich, city of Zurich open data), updated every 30 minutes
- New "Bathing sites" view on the automatically created dashboard
- Localised quality labels and setup texts in German, English, French and Italian

## 1.1.0 — 2026-07-25

- **Setup wizard with two modes**: choose between a *radius overview* (all stations around a location, as before) and *favoriting a single station* picked by name from a searchable dropdown (e.g. "Aare – Bern, Schönau"). Each favorite is its own entry — add the integration again for further favorites, independent of any radius. Radius overviews and favorites combine freely. Existing radius-based entries keep working unchanged.

## 1.0.0 — 2026-07-24

Initial public release.

- One device per official FOEN/BAFU hydrological monitoring station within the configured radius, with sensors for **water temperature**, **water level**, **discharge**, and the official **flood danger level (1–5)** — each station only gets the sensors it actually reports
- `geo_location` entity per station: shown on the integration's map card, labeled with the current water temperature
- Automatic dashboard setup with a native Map card
- Data from the FOEN's official LINDAS linked-data service (no API key required), refreshed every 10 minutes — matching the source's own update cadence
- Multi-language support (German, English, French, Italian) for entity names, device info, the dashboard, and the danger-level scale, based on the Home Assistant language setting
- Config flow: location (defaults to Home Assistant's home location) and radius; supports multiple locations/radii via multiple config entries
- All entities carry the FOEN source attribution
