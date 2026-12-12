<p align="center">
  <img src="https://raw.githubusercontent.com/mb26-dev/ha-mosquito-watch/main/docs/images/banner.jpg" alt="Mosquito Watch" width="100%">
</p>

<p align="center">
  <b>Are mosquito-borne diseases unusually high around you right now?</b><br>
  Weekly cases of dengue, malaria, chikungunya and Zika from national disease surveillance, per region, against the years before - with a map card for Home Assistant. Thailand, Brazil, Malaysia and the United States including Puerto Rico.
</p>

<p align="center">
  <a href="https://github.com/hacs/integration"><img src="https://raw.githubusercontent.com/mb26-dev/ha-mosquito-watch/main/.github/badge-hacs.svg" alt="HACS Custom"></a>
  <a href="https://github.com/mb26-dev/ha-mosquito-watch/releases"><img src="https://raw.githubusercontent.com/mb26-dev/ha-mosquito-watch/main/.github/badge-release.svg" alt="Release v0.4.0"></a>
  <img src="https://raw.githubusercontent.com/mb26-dev/ha-mosquito-watch/main/.github/badge-ha.svg" alt="Home Assistant 2024.8+">
  <a href="LICENSE"><img src="https://raw.githubusercontent.com/mb26-dev/ha-mosquito-watch/main/.github/badge-license.svg" alt="License MIT"></a>
  <a href="https://ko-fi.com/mb26dev"><img src="https://raw.githubusercontent.com/mb26-dev/ha-mosquito-watch/main/.github/badge-kofi.svg" alt="Ko-fi"></a>
</p>

## 📸 Screenshots

<p align="center"><img src="https://raw.githubusercontent.com/mb26-dev/ha-mosquito-watch/main/docs/images/card.png" alt="Mosquito Watch card, Thailand: provinces around Krabi" width="820"></p>

<p align="center"><img src="https://raw.githubusercontent.com/mb26-dev/ha-mosquito-watch/main/docs/images/card-brazil.png" alt="Mosquito Watch card, Brazil: municipalities of Rio de Janeiro" width="820"></p>

---

Mosquito apps and weather cards can tell you when conditions favour mosquitoes. They cannot tell you whether a virus is actually going around. National health authorities count every reported case, and several of them publish the numbers per region. This integration reads them for the regions you pick and answers one question per disease: **are there more cases than usual for this time of year?**

*Formerly "Mosquito Watch Thailand" and "Dengue Watch Thailand". Existing installations keep working: the integration still uses the internal domain `dengue_watch`, Thai entries are migrated and keep their entity ids.*

> [!NOTE]
> Unofficial integration, not affiliated with or endorsed by any of the health authorities or projects below. It reads their public data; if a source changes its format, the integration may need an update. The numbers are reported cases and can be revised for several weeks; they are not medical advice.

## 🌍 Countries and sources

| Country | Source | Regions | Diseases | History |
|---|---|---|---|---|
| 🇹🇭 Thailand | Department of Disease Control, Digital Disease Surveillance (Report 506) | 77 provinces | dengue, malaria, chikungunya, Zika | 5 years, weekly |
| 🇧🇷 Brazil | [InfoDengue](https://info.dengue.mat.br) (Fiocruz / FGV, from the Ministry of Health's SINAN notifications) | every municipality (5,570), picked per state | dengue, chikungunya, Zika | 5 years, weekly, with InfoDengue's nowcast of the newest weeks |
| 🇲🇾 Malaysia | [iDengue](https://idengue.mysa.gov.my) (Ministry of Health, CPRC) | 15 states and federal territories | dengue | daily cases; the integration builds the weekly history itself |
| 🇺🇸 United States | CDC ArboNET, locally acquired dengue | 50 states, DC, Puerto Rico, U.S. Virgin Islands, Guam, American Samoa, Northern Mariana Islands | dengue | year total; the integration builds the weekly history itself |

Malaysia and the United States publish only today's numbers, not a history. For them the level starts as *collecting data* and compares the last 4 weeks with the weeks before them once 6 weeks are recorded; from the third year on it uses the median of the years before, like the other countries.

Checked and not usable yet (no machine-readable regional data): PAHO PLISA for the Americas, Sri Lanka, Singapore's weekly bulletin, Taiwan, Colombia, Argentina, Mexico. Pull requests or hints for more sources are welcome.

## ✨ Features

- **Mosquito-borne diseases per region:** dengue (all forms together), malaria, chikungunya and Zika, depending on what the country publishes.
- **Any set of regions**, picked in the UI. Setup detects your country and preselects your region and its neighbours; change them any time under *Configure*. One entry per country (per state in Brazil); add the integration again for more.
- **Level per region and disease:** *below normal*, *normal*, *elevated* or *high* - the last 4 complete weeks against the median of the same weeks in the years before.
- **Local breeding outlook:** the case counts are one to three weeks old when they arrive. Your own rain, temperature and humidity sensors show earlier whether more mosquitoes are on the way: `low`, `moderate` or `high`, with a score from 0 to 100.
- **Region alerts and an event for automations:** a binary sensor per region that is on while any disease is elevated (or high, your choice), and the event `dengue_watch_level_changed` whenever a level moves.
- **Mosquito Watch card** included - no extra install, no YAML: a map of your regions coloured by level, disease tabs, a detail panel with the last 12 weeks against the median, a ranking, and a country switch when you follow more than one country.
- Gentle on the sources: one request after another with a pause, refreshed every 6 hours, cached on disk so a restart shows the last values at once. Brazil downloads the full history once and then only the last weeks.
- English, German, Thai, Portuguese (Brazil), Malay and Spanish (Puerto Rico), in the setup, the entities and the card.

Pairs with the [Tropical Weather Card](https://github.com/mb26-dev/ha-tropical-weather): set `dengue: sensor.dengue_<region>_level` and its mosquito tile shows the dengue situation next to the weather-based mosquito activity.

## 📦 Installation

### HACS (recommended)

[![Open your Home Assistant instance and open this repository in HACS.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=mb26-dev&repository=ha-mosquito-watch&category=integration)

1. Open **HACS** in Home Assistant, search for **Mosquito Watch** and install it.
2. Restart Home Assistant.
3. **Settings → Devices & services → Add integration → Mosquito Watch**, pick the country (Brazil: then the state), check the regions and diseases.

<details>
<summary>Not showing up in HACS yet? Add it as a custom repository</summary>

1. HACS → ⋮ → **Custom repositories** → add `https://github.com/mb26-dev/ha-mosquito-watch`, type **Integration**.
2. Install **Mosquito Watch** and restart Home Assistant.

</details>

### Manual

Copy `custom_components/dengue_watch` into your `config/custom_components/` folder and restart Home Assistant.

## 🗺️ The card

After installing, open a dashboard → **Add card** → **Mosquito Watch**. It finds the sensors of the integration by itself and loads the region outlines from it. Optional settings in the card editor: title, the country and disease shown first, map height.

```yaml
type: custom:mosquito-watch-card
country: TH       # optional: TH, BR, MY or US
disease: dengue   # optional
```

The first full download after setup takes a few minutes in Thailand (about 10 s per province and disease) and a few seconds elsewhere; the card fills in as the data arrives.

## ⚙️ Entities

One device per region (*Mosquito Watch Krabi*, *Mosquito Watch Rio de Janeiro*), and per disease:

| Entity | Content |
|---|---|
| `sensor.<disease>_<region>_level` | `low`, `normal`, `elevated` or `high` (unknown while Malaysia or the US collect their first weeks), e.g. `sensor.dengue_krabi_level`, `sensor.chikungunya_rio_de_janeiro_level`, `sensor.dengue_selangor_level`, `sensor.dengue_puerto_rico_level` |
| `sensor.<disease>_<region>_cases_last_4_weeks` | Reported cases in the last 4 complete weeks |
| `sensor.<disease>_<region>_cases_this_year` | Reported cases since the start of the year (disabled by default) |

Attributes of the level sensors:

| Attribute | Meaning |
|---|---|
| `cases_last_4_weeks`, `expected_last_4_weeks` | Cases and the sum of the weekly medians of the years before over the same 4 weeks |
| `ratio` | Cases divided by expected |
| `trend` | `rising`, `falling` or `steady` (last 2 weeks against the 2 before) |
| `cases_this_year`, `cases_same_period_last_year` | Year to date, and the same weeks one year earlier |
| `latest_week`, `latest_week_start`, `week_system` | Newest complete week, e.g. `2026-W47`; `calendar` (Thailand) or `mmwr` (epidemiological weeks of the Americas) |
| `baseline`, `baseline_years` | `years` (median of those years) or `recent` (the weeks before, Malaysia and US at first) |
| `weeks`, `weekly_cases`, `weekly_median` | The last 12 weeks for charts |
| `country`, `region`, `region_name`, `region_local`, `disease` | What the sensor is about (`province`, `province_th` as before in Thailand) |
| `source_alert`, `rt` | Brazil: InfoDengue's own alert colour (1 green to 4 red) and reproduction number |
| `report_day`, `reported_today` / `reported_this_year` | Malaysia / US: the newest report of the source |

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

### Example: one automation for every region and disease

The event `dengue_watch_level_changed` fires when new data moves a level. Its data: `country`, `region`, `region_name`, `disease`, `disease_name`, `from_level`, `to_level`, `rising` (`true`/`false`), `cases_last_4_weeks`, `expected_last_4_weeks`, `ratio`, `entity_id`; in Thailand also `province` and `province_th`.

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
- **United States:** CDC's current dengue data by jurisdiction of residence, locally acquired cases only (travel-associated cases do not mean local transmission). The growth between two CDC updates counts for the week of the later one.
- **Weeks:** the running week is not complete and is left out; if the newest week has no data yet, the integration steps back.
- **Baseline:** for every week the median of the same week in up to five years before.
- **Level:** *high* - more than twice the median and at least 10 cases; *elevated* - clearly more than the median (more than twice its square root, at least 3 cases); *below normal* - less than half the median (when at least 4 are expected); otherwise *normal*. The margins keep single cases from switching the level in small regions.

## 🧪 Development

```bash
python tests/test_surveillance.py   # Thai parser, epidemiological weeks, levels (no Home Assistant needed)
python tests/test_sources.py        # Brazil, Malaysia and US parsers, MMWR weeks, own history, outlines
python frontend_src/build_geo.py ne_10m_admin_1_states_provinces.geojson   # rebuild the bundled outlines
python frontend_src/build.py        # rebuild the card
```

## 📄 License

MIT - see [LICENSE](LICENSE). Surveillance data © Department of Disease Control, Ministry of Public Health Thailand; InfoDengue (Fiocruz / FGV); Ministry of Health Malaysia / iDengue (MYSA); CDC ArboNET. Province outlines of Thailand from [thailand.json](https://github.com/apisit/thailand.json) by Apisit Toompakdee (MIT), outlines of Malaysia, the United States and the Brazilian states from [Natural Earth](https://www.naturalearthdata.com) (public domain), Brazilian municipalities from [IBGE](https://servicodados.ibge.gov.br), all simplified.
