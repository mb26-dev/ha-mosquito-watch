# Mosquito Watch relay data

Written once a day by the workflow `.github/workflows/relay.yml` on `main`
(script: `relay/mosquito_relay.py`). The Mosquito Watch integration reads these files from
`https://raw.githubusercontent.com/mb26-dev/ha-mosquito-watch/relay-data/<file>`.

| File | Content |
|---|---|
| `mx.json` | Mexico: confirmed dengue cases per state and MMWR week of symptom onset, from the Secretaría de Salud's Datos Abiertos Dengue |
| `mx-cache.json` | weekly counts of every source file read so far (archived years are read only once) |

`source_ok` is the last time the source itself was read; `data_as_of` is the date of the
source's own update. Do not edit this branch by hand.
