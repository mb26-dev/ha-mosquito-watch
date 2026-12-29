# Changelog

## 0.7.0 - 2026-12-29

- **Mexico:** confirmed dengue cases for all 32 states from the Secretaría de Salud's open data (*Datos Abiertos Dengue*, Dirección General de Epidemiología), weekly by MMWR week of symptom onset since 2021, with the median of the years before and risk per 100,000 (INEGI census 2020). Setup preselects the states around your home.
- **Relay:** a GitHub Actions workflow in this repository reads sources that are too big for every Home Assistant once a day and writes one small JSON file per country into the branch `relay-data`; the integration only downloads that file. If the relay has not read its source for more than 30 hours, the entry keeps its last numbers, and the existing repair issue appears after three more days.
- Card: Mexico as a country tab with the state map.
- Taiwan, Bangladesh and Sri Lanka were checked again and are not added yet: Taiwan CDC's open data server did not answer in our tests from outside Taiwan, the Bangladesh DGHS dashboard refuses requests from abroad, and Sri Lanka publishes its district figures only as images.
- Tests: relay parser with real rows of the Mexican file, a setup of the Mexican entry and the repair issue after a relay outage.

## 0.6.0 - 2026-12-23

- **Risk per 100,000 inhabitants:** the map is now coloured by cases per 100,000 inhabitants in 4 weeks (a month in the world view) on one fixed scale - low below 1, moderate 1 to 8, high 8 to 25, very high from 25 (derived from the Brazilian Ministry of Health's yearly incidence thresholds). Big and small regions now compare fairly. The previous view stays one click away: **Risk / vs. usual** in the card, or the card option `color_by: usual`.
- New attributes `population`, `cases_per_100k` and `risk_level` on every level sensor and in the `dengue_watch_level_changed` event. The level sensors themselves are unchanged, so automations keep working.
- Population figures bundled with sources (World Bank 2024, INSEE 2022, U.S. Census Bureau Vintage 2025, DOPA Thailand 2024, DOSM Malaysia 2023); Brazil uses the IBGE population sent by InfoDengue.
- **Sparklines:** every row of the ranking shows the last 12 weeks (months) as a small chart, coloured by the trend.
- **The rest of the world as grey land:** every other country of Natural Earth is drawn as plain background - Canada is back next to the United States, Alaska is no longer an island. Also around the maps of Thailand, Malaysia, Singapore, Brazil and the US states.
- **West Nile virus in the United States:** weekly cases per state from the CDC NNDSS weekly tables (data.cdc.gov), with a median of the years since 2022. Existing US entries: *Configure* → tick West Nile virus.
- Italian and French translations for the setup, the entities and the card.
- Tests: NNDSS parser, risk scale, population coverage and a setup of every source with mocked answers.

## 0.5.2 - 2026-12-18

Mosquito Watch is now in the HACS default store: search for it in HACS, no custom repository needed.

- **Country groups in *Configure*:** world entries offer the same groups as the setup (near my home, United States & Puerto Rico, regions of the world, all 85 countries). Your current countries stay selected and the countries of the picked groups are added.
- **New map look:** deeper ocean with coastline glow, land relief for neighbours without data, level fills with depth, the selected region lifted with a gold rim, label pills with the level colour, a new home pin and cluster markers. Animations respect reduced motion.
- The card URL version (manifest version plus file time) is read in the executor, so the event loop does no file system calls (thanks to frenck for the review).
- Tests for the config and options flow with country groups, and a check that manifest, card, badge, README and CHANGELOG carry the same version.

## 0.5.1 - 2026-12-15

- **World setup with country groups:** the first step offers *Near my home*, *United States & Puerto Rico*, North & Central America, Caribbean, South America, East & Southeast Asia, South Asia, Pacific, Africa and all 85 countries. *Near my home* and the United States are preselected, so the US is part of every new world entry; single countries can still be added or removed in the next step.
- Card option `region` to open the card on one region, e.g. `country: XW` and `region: USA`.
- Hawaii and other small islands are part of the country outlines again.
- Card: in the world view the map shows the part of the world around the selected country instead of zooming out to every continent at once.

## 0.5.0 - 2026-12-15

- **World source:** monthly dengue for 85 countries and territories from the Global Dengue Observatory (LSHTM), based on WHO, PAHO and WHO SEARO reports, with the average past season as baseline and the observatory's nowcast for months not reported yet (marked as estimate).
- **Travel check:** `select.mosquito_trip_destination`, `date.mosquito_trip_date` and `sensor.mosquito_trip_check` (off season, season, peak season), plus a destination button and a travel panel in the card.
- **Singapore:** NEA weekly cases and NEA's year total, active dengue clusters from data.gov.sg on the map, `sensor.dengue_singapore_clusters` with the nearest cluster.
- Card: world map with small islands as dots and labels that do not overlap, months instead of weeks, season progress, country names in the user's language, new icon set.
- Notification blueprint for all regions and diseases; the level event carries `period`.
- Diagnostics download and a repair notice when a source has not answered for three days.
- HACS no longer limits the integration to the countries of its detailed sources.

## 0.4.0 - 2026-12-12

Mosquito Watch Thailand is now **Mosquito Watch** and covers four countries.

- **Brazil** via InfoDengue (Fiocruz / FGV): every municipality, dengue, chikungunya and Zika, 5-year baseline, nowcast of the newest weeks. Setup asks for the state and preselects the municipalities around home; outlines from IBGE.
- **Malaysia** via iDengue (Ministry of Health): daily dengue cases of the 15 states and federal territories, weekly history built by the integration.
- **United States** via CDC ArboNET: locally acquired dengue per state and territory, including Puerto Rico, U.S. Virgin Islands, Guam and American Samoa.
- Setup starts with the country, detected from the home location.
- The card loads the region outlines from the integration and switches between countries; regions without enough history show *collecting data*.
- New attributes: `country`, `region`, `region_name`, `region_local`, `baseline`, `week_system`, `source_name`; Brazil adds `source_alert` and `rt`.
- The event `dengue_watch_level_changed` carries `country`, `region` and `region_name`.
- New languages for the new countries: Portuguese (Brazil), Malay and Spanish, in setup, entities and card.
- Thai entries are migrated: same entity ids, unique ids and cache. `province` and `province_th` attributes stay.

## 0.3.0 - 2026-12-08

- **Local breeding outlook:** pick a rain sensor (mm or mm/h) and optionally outdoor temperature and humidity under *Configure*. `sensor.mosquito_breeding_outlook` (low / moderate / high) and `sensor.mosquito_breeding_score` (0-100) estimate from the last 14 days whether more mosquitoes are on the way, before it shows in the case numbers.
- **Province alerts:** `binary_sensor.mosquito_alert_<province>` is on while any disease is elevated (or high, selectable).
- **Event `dengue_watch_level_changed`** whenever a new export moves a level, with province, disease, old and new level and the case numbers; one automation covers every province.
- Card: the local outlook appears above the map when it is set up.

## 0.2.2 - 2026-12-08

- Repository renamed to `ha-mosquito-watch`; documentation, issue and card links point to the new address. Old links redirect.
- The integration keeps its internal domain `dengue_watch`, so existing entities, settings and automations are unchanged.
- README: all header badges are local images.

## 0.2.1 - 2026-11-27

- Card: attribute values from the sensors are forced to numbers or plain words before they go into the markup.

## 0.2.0 - 2026-11-26

Dengue Watch Thailand is now **Mosquito Watch Thailand**.

- Four mosquito-borne diseases: dengue, malaria, chikungunya and Zika.
- Several provinces in one entry, picked in the UI. Setup preselects your province and its neighbours; change them any time under *Configure*.
- New **Mosquito Watch card**, registered automatically: map of your provinces coloured by level, disease tabs, 12-week chart against the median, ranking. No YAML needed.
- Exports run one after another in the background with a pause, every 6 hours, cached on disk so values are there right after a restart.
- Existing entries are migrated; `sensor.dengue_<province>_level` keeps its entity ID.
- Levels account for the random scatter of case counts: elevated needs more than the median plus twice its square root (at least 3 cases more).
- In diseases with few cases, weeks without cases count as 0 instead of making the newest week lag behind.
- New banner.

## 0.1.1 - 2026-11-26

- New icon and logo: the illustrated mosquito on a blood drop, the same as in the Tropical Weather Card.
- Level sensor icon `mdi:virus-outline`.

## 0.1.0 - 2026-11-26

- First release: dengue level, cases in the last 4 weeks and cases this year for any Thai province, from the DDC Digital Disease Surveillance (Report 506), compared with the 5-year median.
