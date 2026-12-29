<p align="center">
  <img src="https://raw.githubusercontent.com/mb26-dev/ha-mosquito-watch/main/docs/images/banner.jpg" alt="Mosquito Watch" width="100%">
</p>

<p align="center">
  <b>Are mosquito-borne diseases unusually high around you right now?</b><br>
  Weekly cases of dengue, West Nile virus, malaria, chikungunya and Zika from national disease surveillance, per region - as risk per 100,000 inhabitants and against the years before - with a map card for Home Assistant. In detail for Thailand, Brazil, Malaysia, Singapore, Mexico and the United States including Puerto Rico, and monthly for 85 countries worldwide with a travel check.
</p>

<p align="center">
  <a href="https://github.com/hacs/integration"><img src="https://raw.githubusercontent.com/mb26-dev/ha-mosquito-watch/main/.github/badge-hacs.svg" alt="HACS Default"></a>
  <a href="https://github.com/mb26-dev/ha-mosquito-watch/releases"><img src="https://raw.githubusercontent.com/mb26-dev/ha-mosquito-watch/main/.github/badge-release.svg" alt="Release v0.7.0"></a>
  <img src="https://raw.githubusercontent.com/mb26-dev/ha-mosquito-watch/main/.github/badge-ha.svg" alt="Home Assistant 2024.8+">
  <a href="LICENSE"><img src="https://raw.githubusercontent.com/mb26-dev/ha-mosquito-watch/main/.github/badge-license.svg" alt="License MIT"></a>
  <a href="https://ko-fi.com/mb26dev"><img src="https://raw.githubusercontent.com/mb26-dev/ha-mosquito-watch/main/.github/badge-kofi.svg" alt="Ko-fi"></a>
</p>

## 📸 Screenshots

<p align="center"><img src="https://raw.githubusercontent.com/mb26-dev/ha-mosquito-watch/main/docs/images/card-usa.png" alt="Mosquito Watch card, world view: the Americas coloured by cases per 100,000, Canada as grey land next to the United States, ranking with sparklines" width="820"></p>

<p align="center"><img src="https://raw.githubusercontent.com/mb26-dev/ha-mosquito-watch/main/docs/images/card-mexico.png" alt="Mosquito Watch card, Mexico: confirmed dengue cases per state with risk per 100,000 and sparklines, from the Secretaría de Salud's open data via the relay" width="820"></p>

<p align="center"><img src="https://raw.githubusercontent.com/mb26-dev/ha-mosquito-watch/main/docs/images/card-west-nile.png" alt="Mosquito Watch card, United States: West Nile virus per state with risk per 100,000 and sparklines" width="820"></p>

<p align="center"><img src="https://raw.githubusercontent.com/mb26-dev/ha-mosquito-watch/main/docs/images/card-world.png" alt="Mosquito Watch card, world view: dengue per country in South and Southeast Asia with season and travel check" width="820"></p>

<p align="center"><img src="https://raw.githubusercontent.com/mb26-dev/ha-mosquito-watch/main/docs/images/card.png" alt="Mosquito Watch card, Thailand: provinces around Krabi with the neighbouring countries as grey land" width="820"></p>

| Singapore: weekly cases and dengue clusters | Phone: West Nile in the United States |
|---|---|
| <img src="https://raw.githubusercontent.com/mb26-dev/ha-mosquito-watch/main/docs/images/card-singapore.png" alt="Mosquito Watch card, Singapore with active dengue clusters" width="400"> | <img src="https://raw.githubusercontent.com/mb26-dev/ha-mosquito-watch/main/docs/images/card-phone.png" alt="Mosquito Watch card on a phone, 390 px wide" width="300"> |
| **Phone: Mexico, Sonora selected** | |
| <img src="https://raw.githubusercontent.com/mb26-dev/ha-mosquito-watch/main/docs/images/card-mexico-phone.png" alt="Mosquito Watch card on a phone, Mexico with Sonora selected" width="300"> | |

<p align="center"><img src="https://raw.githubusercontent.com/mb26-dev/ha-mosquito-watch/main/docs/images/card-brazil.png" alt="Mosquito Watch card, Brazil: municipalities of Rio de Janeiro (version 0.5)" width="600"><br><sub>Brazil: municipalities of Rio de Janeiro (screenshot of version 0.5)</sub></p>

---

Mosquito apps and weather cards can tell you when conditions favour mosquitoes. They cannot tell you whether a virus is actually going around. National health authorities count every reported case, and several of them publish the numbers per region. This integration reads them for the regions you pick and answers two questions per disease: **how many cases are there for the number of people living there**, and **are there more cases than usual for this time of year?**

> [!NOTE]
> Unofficial integration, not affiliated with or endorsed by any of the health authorities or projects below. It reads their public data; if a source changes its format, the integration may need an update. The numbers are reported cases and can be revised for several weeks; they are not medical advice.

## 🌍 Countries and sources

| Country | Source | Regions | Diseases | History |
|---|---|---|---|---|
| 🇹🇭 Thailand | Department of Disease Control, Digital Disease Surveillance (Report 506) | 77 provinces | dengue, malaria, chikungunya, Zika | 5 years, weekly |
| 🇧🇷 Brazil | [InfoDengue](https://info.dengue.mat.br) (Fiocruz / FGV, from the Ministry of Health's SINAN notifications) | every municipality (5,570), picked per state | dengue, chikungunya, Zika | 5 years, weekly, with InfoDengue's nowcast of the newest weeks |
| 🇲🇾 Malaysia | [iDengue](https://idengue.mysa.gov.my) (Ministry of Health, CPRC) | 15 states and federal territories | dengue | daily cases; the integration builds the weekly history itself |
| 🇸🇬 Singapore | [NEA](https://www.nea.gov.sg) weekly cases and the active dengue clusters ([data.gov.sg](https://data.gov.sg)) | the whole island, clusters as map areas | dengue | the last 7 weeks; the integration keeps adding them to its own history |
| 🇺🇸 United States | CDC ArboNET, locally acquired dengue; CDC [NNDSS weekly tables](https://data.cdc.gov/NNDSS/NNDSS-Weekly-Data/x9gk-5huc) for West Nile virus disease | 50 states, DC, Puerto Rico, U.S. Virgin Islands, Guam, American Samoa, Northern Mariana Islands | dengue, West Nile virus | dengue: year total, the integration builds the weekly history itself; West Nile: weekly since 2022 (MMWR weeks) |
| 🇲🇽 Mexico | Secretaría de Salud, Dirección General de Epidemiología: [Datos Abiertos Dengue](https://www.gob.mx/salud/documentos/datos-abiertos-bases-historicas-de-enfermedades-transmitidas-por-vector), read daily by the [relay](#-relay) | 32 states | dengue (confirmed cases) | weekly since 2021 (MMWR weeks of symptom onset) |
| 🌍 World | [Global Dengue Observatory](https://globaldengueobservatory.org) (London School of Hygiene & Tropical Medicine) from WHO, PAHO and WHO SEARO reports | 85 countries and territories: Southeast and South Asia, the Americas and the Caribbean, the Pacific, parts of Africa | dengue | monthly, with the average of past seasons and the observatory's nowcast for months not reported yet |

Malaysia, Singapore and the United States publish only their latest numbers, not a history. For them the level starts as *collecting data* (Singapore has enough at once) and compares the last 4 weeks with the weeks before them once 6 weeks are recorded; from the third year on it uses the median of the years before, like the other countries.

**World:** one country is one region. The level compares the newest month with the average of that calendar month in past seasons. National reports reach WHO with a delay of one to four months; for the months in between the observatory publishes a nowcast, which the integration uses and marks as an estimate (`estimated: true`). Setup starts with country groups (near my home, United States & Puerto Rico, North & Central America, Caribbean, South America, East & Southeast Asia, South Asia, Pacific, Africa, all); near my home and the United States are preselected, and the next step lets you add or remove single countries. *Configure* on a world entry offers the same groups to add to the countries you already watch. Use the world source wherever there is no detailed source, and as a travel check. The Philippines and Indonesia are not in the observatory's file yet.

Checked and not usable yet (no machine-readable regional data, or not reachable from everywhere): PAHO PLISA, Taiwan CDC open data (not reachable from outside Taiwan in our tests), Bangladesh DGHS (dashboard blocked from abroad), Sri Lanka (weekly figures only as images), Peru, Colombia, Argentina, the Philippines (PDF reports). Pull requests or hints for more sources are welcome.

### 📡 Relay

Some sources are too big or too awkward to read on every Home Assistant: Mexico publishes one file with a row per notified case (8 MB of CSV a year, more in epidemic years). A small relay does that work once a day for everyone. It runs as a GitHub Actions workflow in this repository ([`.github/workflows/relay.yml`](https://github.com/mb26-dev/ha-mosquito-watch/blob/main/.github/workflows/relay.yml), script [`relay/mosquito_relay.py`](https://github.com/mb26-dev/ha-mosquito-watch/blob/main/relay/mosquito_relay.py)), reads only official open data and writes one small JSON file per country into the branch [`relay-data`](https://github.com/mb26-dev/ha-mosquito-watch/tree/relay-data). Home Assistant downloads only that file (`raw.githubusercontent.com`), no key, no account. If the relay has not read its source for more than 30 hours, the entry keeps its last numbers and logs a warning; after three more days Home Assistant shows a repair issue.

## ✨ Features

- **Mosquito-borne diseases per region:** dengue (all forms together), West Nile virus (United States), malaria, chikungunya and Zika, depending on what the country publishes.
- **Two ways to colour the map:** *Risk* (the default) compares regions with each other - cases per 100,000 inhabitants in 4 weeks against one fixed scale; *vs. usual* compares each region with its own past years. Switch in the card, or set `color_by`.
- **Any set of regions**, picked in the UI. Setup detects your country and preselects your region and its neighbours; change them any time under *Configure*. One entry per country (per state in Brazil); add the integration again for more.
- **Level per region and disease:** *below normal*, *normal*, *elevated* or *high* - the last 4 complete weeks against the median of the same weeks in the years before.
- **Local breeding outlook:** the case counts are one to three weeks old when they arrive. Your own rain, temperature and humidity sensors show earlier whether more mosquitoes are on the way: `low`, `moderate` or `high`, with a score from 0 to 100.
- **Region alerts and an event for automations:** a binary sensor per region that is on while any disease is elevated (or high, your choice), and the event `dengue_watch_level_changed` whenever a level moves.
- **World view:** dengue per country for 85 countries, monthly, against the average season, with the share of a typical season reached so far and whether the month is off season, in season or peak season.
- **Travel check:** pick a destination and a travel date (`select.mosquito_trip_destination`, `date.mosquito_trip_date`, or the ✈ button in the card). `sensor.mosquito_trip_check` tells you whether you travel in the off season, the season or the peak, shows the typical cases per month and the situation there now.
- **Singapore dengue clusters** on the map, with the cases per cluster and the nearest cluster to your home.
- **Mosquito Watch card** included - no extra install, no YAML: a map of your regions coloured by risk or by level, with the countries around them as grey land, disease tabs, a detail panel with the last 12 weeks (months in the world view) against the median, a ranking with a 12-week sparkline per region, the travel check and a country switch when you follow more than one country.
- **Notification blueprint:** one automation for all regions and diseases (see below).
- **Diagnostics and repairs:** a diagnostics download per entry, and a repair notice when a source has not answered for three days.
- Gentle on the sources: one request after another with a pause, refreshed every 6 hours, cached on disk so a restart shows the last values at once. Brazil downloads the full history once and then only the last weeks.
- English, German, Thai, Portuguese (Brazil), Malay, Spanish (Puerto Rico), Italian and French, in the setup, the entities and the card.

Pairs with the [Tropical Weather Card](https://github.com/mb26-dev/ha-tropical-weather): set `dengue: sensor.dengue_<region>_level` and its mosquito tile shows the dengue situation next to the weather-based mosquito activity.

## 📦 Installation

### HACS (recommended)

[![Open your Home Assistant instance and open this repository in HACS.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=mb26-dev&repository=ha-mosquito-watch&category=integration)

Mosquito Watch is in the HACS default store, no custom repository needed.

1. Open **HACS** in Home Assistant, search for **Mosquito Watch** and install it.
2. Restart Home Assistant.
3. **Settings → Devices & services → Add integration → Mosquito Watch**, pick the country (Brazil: then the state), check the regions and diseases.

<details>
<summary>Not showing up in HACS? Refresh HACS, or add it as a custom repository</summary>

1. HACS → ⋮ → **Custom repositories** → add `https://github.com/mb26-dev/ha-mosquito-watch`, type **Integration**.
2. Install **Mosquito Watch** and restart Home Assistant.

</details>

### Manual

Copy `custom_components/dengue_watch` into your `config/custom_components/` folder and restart Home Assistant.

## 🗺️ The card

After installing, open a dashboard → **Add card** → **Mosquito Watch**. It finds the sensors of the integration by itself and loads the region outlines from it. Optional settings in the card editor: title, the country and disease shown first, the map colour, map height.

```yaml
type: custom:mosquito-watch-card
country: TH       # optional: TH, BR, MY, SG, US or XW (world)
disease: dengue   # optional: dengue, west_nile, malaria, chikungunya, zika
region: USA       # optional: region shown first, the code from the region's `region` attribute
color_by: risk    # optional: risk (cases per 100,000, default) or usual (against the years before)
```

### Risk or vs. usual

**Risk** colours every region by its cases per 100,000 inhabitants in the last 4 weeks (the last month in the world view), on one fixed scale for every region, disease and source:

| Risk | Cases per 100,000 in 4 weeks |
|---|---|
| 🟢 Low | below 1 |
| 🟡 Moderate | 1 to below 8 |
| 🟠 High | 8 to below 25 |
| 🔴 Very high | 25 and more |

8 and 25 a month are the yearly dengue incidence thresholds of the Brazilian Ministry of Health (100 and 300 per 100,000, medium and high incidence) spread over twelve months; below 1 a month means sporadic cases. A big country with many cases and a small one with few now compare fairly: 25,000 cases in Vietnam are *high*, 214 in the United States are *low*.

**vs. usual** keeps the view of earlier versions: each region against the median of the same weeks in the years before (*below normal*, *normal*, *elevated*, *high*). It tells you whether a region is having an unusual season, not how many people are ill. The level sensors still follow this view, so automations do not change.

**Population figures** are bundled with the integration: World Bank (World Development Indicators, SP.POP.TOTL) 2024 for the countries of the world view, Singapore and the smaller US territories; INSEE legal populations 2022 for French Guiana, Guadeloupe, Martinique, Réunion and Saint Barthélemy; U.S. Census Bureau Vintage 2025 estimates (1 July 2025) for the states, DC and Puerto Rico; the Thai Department of Provincial Administration's registered population 2024 (NSO Statistical Yearbook Thailand 2025) for the provinces; the Department of Statistics Malaysia (OpenDOSM) 2023 for the Malaysian states. Brazilian municipalities use the IBGE population that InfoDengue sends with every answer. Cook Islands and Wallis and Futuna have no figure; they show no risk.

The first full download after setup takes a few minutes in Thailand (about 10 s per province and disease) and a few seconds elsewhere; the card fills in as the data arrives.

## ⚙️ Entities

One device per region (*Mosquito Watch Krabi*, *Mosquito Watch Rio de Janeiro*), and per disease:

| Entity | Content |
|---|---|
| `sensor.<disease>_<region>_level` | `low`, `normal`, `elevated` or `high` against the years before (unknown while Malaysia or the US collect their first weeks), e.g. `sensor.dengue_krabi_level`, `sensor.chikungunya_rio_de_janeiro_level`, `sensor.dengue_selangor_level`, `sensor.west_nile_texas_level` |
| `sensor.<disease>_<region>_cases_last_4_weeks` | Reported cases in the last 4 complete weeks |
| `sensor.<disease>_<region>_cases_this_year` | Reported cases since the start of the year (disabled by default) |

World entries name their sensors with `world_`, e.g. `sensor.dengue_world_vietnam_level`, and have `sensor.dengue_world_<country>_cases_last_month` instead of the 4 weeks. Extra entities:

| Entity | Content |
|---|---|
| `sensor.mosquito_trip_check` | World: `off_season`, `in_season` or `peak_season` for the travel month at the destination; attributes `destination`, `travel_month`, `typical_cases_by_month`, `peak_months`, `current_level`, `current_ratio` |
| `select.mosquito_trip_destination`, `date.mosquito_trip_date` | World: destination and travel date (without a date the current month counts) |
| `sensor.dengue_singapore_clusters` | Singapore: number of active dengue clusters; attributes `cases_in_clusters`, `nearest_cluster`, `nearest_cluster_km`, `dengue_clusters` |

Attributes of the level sensors:

| Attribute | Meaning |
|---|---|
| `cases_last_4_weeks`, `expected_last_4_weeks` | Cases and the sum of the weekly medians of the years before over the same 4 weeks |
| `ratio` | Cases divided by expected |
| `population`, `cases_per_100k`, `risk_level` | Inhabitants, cases per 100,000 in the 4 weeks (the month in the world view) and the fixed risk class `low`, `moderate`, `high` or `very_high` (see [Risk or vs. usual](#risk-or-vs-usual)) |
| `trend` | `rising`, `falling` or `steady` (last 2 weeks against the 2 before) |
| `cases_this_year`, `cases_same_period_last_year` | Year to date, and the same weeks one year earlier |
| `latest_week`, `latest_week_start`, `week_system` | Newest complete week, e.g. `2026-W47`; `calendar` (Thailand) or `mmwr` (epidemiological weeks of the Americas) |
| `baseline`, `baseline_years` | `years` (median of those years) or `recent` (the weeks before, Malaysia and US at first) |
| `weeks`, `weekly_cases`, `weekly_median` | The last 12 weeks for charts |
| `country`, `region`, `region_name`, `region_local`, `disease` | What the sensor is about (`province`, `province_th` as before in Thailand) |
| `source_alert`, `rt` | Brazil: InfoDengue's own alert colour (1 green to 4 red) and reproduction number |
| `report_day`, `reported_today` / `reported_this_year` | Malaysia / US: the newest report of the source |
| `running_week`, `running_week_cases` | Singapore: the week that is still running |
| `latest_month`, `estimated`, `report_source`, `last_reported_month` | World: newest month, whether it is the observatory's nowcast, its source and the newest month reported by WHO / PAHO / SEARO |
| `season`, `season_share_typical`, `season_cases`, `season_expected`, `predicted_season_total` | World: off / in / peak season, share of a typical season reached by now, cases this season and usually by now, the observatory's forecast for the whole season |

### Example: notification when dengue rises

```yaml
triggers:
  - trigger: state
    entity_id: sensor.dengue_krabi_level
    to: [elevated, high]
actions:
  - action: notify.notify
    data:
      title: Dengue in Krabi
      message: >-
        {{ state_attr('sensor.dengue_krabi_level', 'cases_last_4_weeks') }} cases in 4 weeks,
        usually {{ state_attr('sensor.dengue_krabi_level', 'expected_last_4_weeks') }}.
        Empty standing water and use repellent.
```

### Blueprint: notification for every region and disease

[![Open your Home Assistant instance and show the blueprint import dialog with a specific blueprint pre-filled.](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2Fmb26-dev%2Fha-mosquito-watch%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fdengue_watch%2Flevel_alert.yaml)

Pick your phone, the levels and the diseases; optionally an all-clear when a level falls.

### Example: one automation for every region and disease

The event `dengue_watch_level_changed` fires when new data moves a level. Its data: `country`, `region`, `region_name`, `disease`, `disease_name`, `from_level`, `to_level`, `rising` (`true`/`false`), `cases_last_4_weeks`, `expected_last_4_weeks`, `ratio`, `period` (`4_weeks` or `month`), `entity_id`; in Thailand also `province` and `province_th`.

```yaml
triggers:
  - trigger: event
    event_type: dengue_watch_level_changed
    event_data:
      rising: true
conditions:
  - condition: template
    value_template: "{{ trigger.event.data.to_level in ['elevated', 'high'] }}"
actions:
  - action: notify.notify
    data:
      title: "{{ trigger.event.data.disease_name }} in {{ trigger.event.data.region_name }}"
      message: >-
        Now {{ trigger.event.data.to_level }}:
        {{ trigger.event.data.cases_last_4_weeks }} cases in 4 weeks,
        usually {{ trigger.event.data.expected_last_4_weeks }}.
```

## 🦟 Local breeding outlook

The surveillance numbers tell you that a virus is going around, but they describe infections from one to three weeks ago. The weather at your home tells you earlier how many mosquitoes are coming: rain fills containers and puddles, warmth shortens the cycle from egg to biting adult to about 7-10 days, and humid air keeps the adults alive longer.

Open **Configure** on the integration and pick:

| Option | What to choose |
|---|---|
| Rain sensor | A rain amount in mm (a rain gauge's total or daily sensor) or a rate in mm/h (e.g. from a weather integration) |
| Outdoor temperature | Optional, an outdoor temperature sensor |
| Outdoor humidity | Optional, an outdoor humidity sensor |
| Alert from level | When the region alert switches on: *elevated* (default) or *high* |

The integration reads the last 14 days of these sensors from the recorder's long-term statistics every hour, so they need a `state_class` (almost all weather sensors have one). A new *Mosquito Watch Local* device gets:

| Entity | Content |
|---|---|
| `sensor.mosquito_breeding_outlook` | `low`, `moderate` or `high` |
| `sensor.mosquito_breeding_score` | 0-100 % |

Three factors from 0 to 1, weighted 50 / 30 / 20:

- **Rain:** the last 7 days (larvae now, adults next week) and the 7 days before (adults now) count equally; 60 mm a week on that weighted sum is full breeding pressure.
- **Temperature:** mean of the last 7 days, best from 25 to 31 °C, nothing below 18 or above 36 °C.
- **Humidity:** mean of the last 7 days, from 40 % (nothing) to 75 % (full).

From 30 the outlook is *moderate*, from 60 *high*. Without temperature or humidity the other factors share the score. The attributes show the rain totals, the means and each factor. The card shows the outlook above the map.

One binary sensor per region, `binary_sensor.mosquito_alert_<region>`, is on while any of its diseases is at or above the alert level; the attribute `raised` lists which.

## 🔬 How it works

- **Thailand:** the DDS dashboard *Disease situation* (รายงานสถานการณ์โรค) of the DDC Division of Epidemiology, one disease of Report 506 and one province per export (dengue = dengue fever, DHF and DSS). Weeks run Sunday to Saturday and restart on 1 January, as on the dashboard.
- **Brazil:** InfoDengue's `alertcity` API per municipality and disease. Weeks are the epidemiological weeks (SE) of the Ministry of Health. For the newest weeks the integration uses InfoDengue's nowcast, which corrects the reporting delay. Municipality outlines come from the IBGE API once per state and are cached.
- **Malaysia:** the state table on the iDengue start page (cases reported that day), read every 6 hours and summed per week.
- **Singapore:** the weekly chart on NEA's dengue page (the last seven E-weeks, Sunday to Saturday like MMWR weeks) and NEA's year total; the cluster outlines from data.gov.sg.
- **Mexico:** the Secretaría de Salud's *Datos Abiertos Dengue* has one row per notified case of the current year (updated weekly) and an archive file per year. The relay counts confirmed cases (`ESTATUS_CASO` 2) by state of residence and MMWR week of symptom onset, for the current year and every year since 2021. Recent weeks grow as cases are confirmed, so the newest week is usually low at first. Population: INEGI census 2020.
- **World:** the observatory's CSV (one file, about 180 kB, for every country), read every 6 hours; the GitHub copy of the observatory is the fallback.
- **United States:** CDC's current dengue data by jurisdiction of residence, locally acquired cases only (travel-associated cases do not mean local transmission). The growth between two CDC updates counts for the week of the later one. West Nile virus disease comes from the NNDSS weekly tables on data.cdc.gov (dataset `x9gk-5huc`): one download of every state per round, the cumulative count of the year per MMWR week, of which the weekly growth is the weekly number (New York City is added to the rest of New York). The data start in 2022, so the median uses up to four years at first. To add West Nile to an existing US entry, open *Configure* and tick the disease.
- **Weeks:** the running week is not complete and is left out; if the newest week has no data yet, the integration steps back.
- **Baseline:** for every week the median of the same week in up to five years before.
- **Level:** *high* - more than twice the median and at least 10 cases; *elevated* - clearly more than the median (more than twice its square root, at least 3 cases); *below normal* - less than half the median (when at least 4 are expected); otherwise *normal*. The margins keep single cases from switching the level in small regions.

## 🧪 Development

```bash
python tests/test_surveillance.py   # Thai parser, epidemiological weeks, levels (no Home Assistant needed)
python tests/test_sources.py        # Brazil, Malaysia, US and NNDSS parsers, MMWR weeks, own history, outlines, risk scale
python tests/test_relay.py          # relay: Mexico's open data to weekly series per state
python relay/mosquito_relay.py out  # run the relay locally, writes out/mx.json
pytest tests/test_config_flow.py tests/test_setup.py   # flows and a setup of every source (pytest-homeassistant-custom-component)
python frontend_src/build_geo.py ne_10m_admin_1_states_provinces.geojson ne_10m_admin_0_countries.geojson ne_50m_admin_0_countries.geojson   # rebuild the bundled outlines
python frontend_src/build_geo.py background ne_50m_admin_0_countries.geojson   # only the grey background countries
python frontend_src/build_geo.py mexico ne_10m_admin_1_states_provinces.geojson   # only the Mexican states
(cd frontend_src && python build_icons.py)   # rebuild the card icons (frontend_src/icons)
python frontend_src/build.py        # rebuild the card
```

## 📄 License

MIT - see [LICENSE](LICENSE). Surveillance data © Department of Disease Control, Ministry of Public Health Thailand; InfoDengue (Fiocruz / FGV); Ministry of Health Malaysia / iDengue (MYSA); National Environment Agency Singapore (dengue clusters under the Singapore Open Data Licence); CDC ArboNET and NNDSS; Secretaría de Salud, Dirección General de Epidemiología (Mexico); Global Dengue Observatory, London School of Hygiene & Tropical Medicine (MIT licence), from WHO, PAHO and WHO SEARO reports. Country outlines, including the grey background countries, from Natural Earth (public domain). Population figures: World Bank (CC BY 4.0), INSEE, U.S. Census Bureau, INEGI (Mexico, census 2020), Department of Provincial Administration Thailand, Department of Statistics Malaysia. Province outlines of Thailand from [thailand.json](https://github.com/apisit/thailand.json) by Apisit Toompakdee (MIT), outlines of Malaysia, the United States, Mexico and the Brazilian states from [Natural Earth](https://www.naturalearthdata.com) (public domain), Brazilian municipalities from [IBGE](https://servicodados.ibge.gov.br), all simplified.
