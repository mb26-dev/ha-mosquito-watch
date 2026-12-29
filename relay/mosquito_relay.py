"""Mosquito Watch relay: turns official open data that Home Assistant cannot read well on its own
into small JSON files, one per country, with weekly cases per region and disease.

Runs once a day as a GitHub Actions workflow (.github/workflows/relay.yml) and writes into the
branch "relay-data" of this repository; Home Assistant reads only those files from
raw.githubusercontent.com. Standard library only.

    python relay/mosquito_relay.py OUTPUT_DIR

Mexico: Secretaría de Salud, Dirección General de Epidemiología, "Datos Abiertos Dengue"
(datosabiertos.salud.gob.mx). One ZIP with one CSV row per notified case of the current year
(about 1 MB zipped, 8 MB of CSV); earlier years are archived as one ZIP per week of
publication. Counted here: confirmed cases (ESTATUS_CASO = 2) by state of residence
(ENTIDAD_RES 01 - 32) and MMWR week of symptom onset (FECHA_SIGN_SINTOMAS).

The aggregated counts of every source file are kept in mx-cache.json next to the output, so the
archived years are downloaded only once. When the current year's file moves on to a new year,
the last counts of the old year stay in the cache.
"""

from __future__ import annotations

import csv
import importlib.util
import io
import json
import pathlib
import sys
import time
import urllib.request
import zipfile
from datetime import date, datetime, timezone

ROOT = pathlib.Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("surveillance", ROOT / "custom_components/dengue_watch/surveillance.py")
surveillance = importlib.util.module_from_spec(_spec)
sys.modules["surveillance"] = surveillance  # dataclasses look their module up here
_spec.loader.exec_module(surveillance)
MMWR = surveillance.MMWR

SCHEMA = 1
USER_AGENT = "MosquitoWatchRelay/1.0 (+https://github.com/mb26-dev/ha-mosquito-watch)"
TIMEOUT = 300

MX_BASE = "https://datosabiertos.salud.gob.mx/gobmx/salud/datos_abiertos/etv/"
MX_LIVE = MX_BASE + "datos_abiertos_dengue.zip"
# the last weekly file of each archived year, as listed in the Secretaría de Salud's
# "Datos Abiertos Bases Históricas de Enfermedades Transmitidas por Vector" (gob.mx)
MX_ARCHIVE = {
    2021: MX_BASE + "historicos/2021/datos_abiertos_dengue_301221.zip",
    2022: MX_BASE + "historicos/2022/datos_abiertos_dengue_291222.zip",
    2023: MX_BASE + "historicos/2023/datos_abiertos_dengue_271223.zip",
    2024: MX_BASE + "historicos/2024/datos_abiertos_dengue_191224.zip",
    2025: MX_BASE + "historicos/2025/datos_abiertos_dengue_261225.zip",
}
MX_STATES = [f"{n:02d}" for n in range(1, 33)]  # INEGI state codes; 33 - 35 abroad, 97 - 99 unknown
MX_CONFIRMED = "2"  # catalogue ESTATUS_CASO: 1 probable, 2 confirmed, 3 discarded


class SourceError(Exception):
    """A source could not be read or sent something unexpected."""


def fetch(url: str, tries: int = 3) -> bytes:
    last = None
    for attempt in range(tries):
        if attempt:
            time.sleep(20 * attempt)
        try:
            req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
            with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
                return resp.read()
        except OSError as err:  # URLError, HTTPError, timeouts
            last = err
    raise SourceError(f"{url.split('/')[-1]}: {last}")


def _day(text: str) -> date | None:
    """2026-12-06 (current files) or 06/12/2024 (some archived years)."""
    text = (text or "").strip()
    try:
        if len(text) == 10 and text[4] == "-":
            return date(int(text[:4]), int(text[5:7]), int(text[8:]))
        if len(text) == 10 and text[2] == "/":
            return date(int(text[6:]), int(text[3:5]), int(text[:2]))
    except ValueError:
        return None
    return None


def mx_counts(csv_text: str) -> dict:
    """Confirmed cases of one Datos Abiertos file: {"as_of": iso, "counts": {state: {"year-week": n}}}."""
    reader = csv.reader(io.StringIO(csv_text.lstrip("\ufeff")))
    try:
        header = next(reader)
    except StopIteration as err:
        raise SourceError("empty CSV") from err
    try:
        i_state = header.index("ENTIDAD_RES")
        i_onset = header.index("FECHA_SIGN_SINTOMAS")
        i_status = header.index("ESTATUS_CASO")
        i_update = header.index("FECHA_ACTUALIZACION")
    except ValueError as err:
        raise SourceError(f"unexpected header: {','.join(header)[:200]}") from err
    counts: dict[str, dict[str, int]] = {}
    as_of = None
    last_onset = None
    rows = 0
    for row in reader:
        if len(row) <= max(i_state, i_onset, i_status, i_update):
            continue
        rows += 1
        upd = _day(row[i_update])
        if upd and (as_of is None or upd > as_of):
            as_of = upd
        onset = _day(row[i_onset])
        if onset and (last_onset is None or onset > last_onset):
            last_onset = onset
        if row[i_status].strip() != MX_CONFIRMED:
            continue
        try:
            state = f"{int(row[i_state]):02d}"  # some archived years drop the leading zero
        except ValueError:
            continue
        if state not in MX_STATES or onset is None:
            continue
        year, week = MMWR.epi_week(onset)
        key = f"{year}-{week}"
        per_state = counts.setdefault(state, {})
        per_state[key] = per_state.get(key, 0) + 1
    if not rows:
        raise SourceError("no case rows in the CSV")
    last_week = list(MMWR.epi_week(last_onset)) if last_onset else None
    return {"as_of": as_of.isoformat() if as_of else None, "rows": rows, "last_week": last_week, "counts": counts}


def mx_read_zip(blob: bytes) -> str:
    try:
        with zipfile.ZipFile(io.BytesIO(blob)) as z:
            names = [n for n in z.namelist() if n.lower().endswith(".csv")]
            if len(names) != 1:
                raise SourceError(f"expected one CSV in the ZIP, found {names}")
            return z.read(names[0]).decode("latin-1")
    except zipfile.BadZipFile as err:
        raise SourceError(f"not a ZIP file: {err}") from err


def mx_series(cache: dict, today: date) -> tuple[dict[str, dict[str, list[int]]], int | None]:
    """{state: {year: [cases of week 1, 2, ...]}} from every cached file, and the first year.

    A file year counts once: the archived file beats the counts kept from the current file.
    Every week up to the last week with data is filled in (no case = 0).
    """
    files = cache.get("files", {})
    chosen: dict[int, dict] = {}
    for key, entry in files.items():
        year = entry.get("year")
        if year is None:
            continue
        if year not in chosen or key.startswith("archive-"):
            chosen[year] = entry
    totals: dict[str, dict[tuple[int, int], int]] = {s: {} for s in MX_STATES}
    newest: tuple[int, int] | None = None
    for entry in chosen.values():
        if entry.get("last_week"):  # the newest onset of any notified case, confirmed or not
            lw = tuple(entry["last_week"])
            newest = lw if newest is None or lw > newest else newest
        for state, weeks in entry["counts"].items():
            if state not in totals:
                continue
            for yw, n in weeks.items():
                y, w = (int(x) for x in yw.split("-"))
                totals[state][(y, w)] = totals[state].get((y, w), 0) + n
                if newest is None or (y, w) > newest:
                    newest = (y, w)
    if not chosen or newest is None:
        return {}, None
    first = min(chosen)
    current = MMWR.epi_week(today)
    end = min(newest, current)
    out: dict[str, dict[str, list[int]]] = {}
    for state in MX_STATES:
        years: dict[str, list[int]] = {}
        for y in range(first, end[0] + 1):
            last = end[1] if y == end[0] else MMWR.weeks_in_year(y)
            years[str(y)] = [totals[state].get((y, w), 0) for w in range(1, last + 1)]
        out[state] = years
    return out, first


def run_mexico(out_dir: pathlib.Path, now: datetime) -> dict:
    cache_path = out_dir / "mx-cache.json"
    try:
        cache = json.loads(cache_path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        cache = {}
    cache.setdefault("files", {})
    errors = []
    for year, url in MX_ARCHIVE.items():
        key = f"archive-{year}"
        if key in cache["files"]:
            continue
        try:
            got = mx_counts(mx_read_zip(fetch(url)))
        except SourceError as err:
            errors.append(str(err))
            continue
        cache["files"][key] = {"year": year, "url": url, **got}
        print(f"MX archive {year}: {got['rows']} rows, as of {got['as_of']}")
    live_ok = False
    try:
        got = mx_counts(mx_read_zip(fetch(MX_LIVE)))
        years = [int(k.split("-")[0]) for weeks in got["counts"].values() for k in weeks]
        year = max(set(years), key=years.count) if years else now.year
        cache["files"][f"live-{year}"] = {"year": year, "url": MX_LIVE, **got}
        cache["live_ok"] = now.isoformat(timespec="seconds")
        cache["live_as_of"] = got["as_of"]
        live_ok = True
        print(f"MX current file: {got['rows']} rows, year {year}, as of {got['as_of']}")
    except SourceError as err:
        errors.append(str(err))
    cache_path.write_text(json.dumps(cache, separators=(",", ":"), sort_keys=True), encoding="utf-8")

    series, first = mx_series(cache, now.date())
    if not series:
        raise SourceError("; ".join(errors) or "no Mexican data")
    doc = {
        "schema": SCHEMA,
        "country": "MX",
        "generated": now.isoformat(timespec="seconds"),
        "source_ok": cache.get("live_ok"),  # last time the current file was read
        "data_as_of": cache.get("live_as_of"),  # FECHA_ACTUALIZACION of the current file
        "error": "; ".join(errors) or None,
        "weeks": "mmwr",
        "first_year": first,
        "source": {
            "name": "Secretaría de Salud, Dirección General de Epidemiología: Datos Abiertos Dengue",
            "url": "https://www.gob.mx/salud/documentos/datos-abiertos-bases-historicas-de-enfermedades-transmitidas-por-vector",
            "counted": "confirmed cases (ESTATUS_CASO 2) by state of residence and week of symptom onset",
        },
        "diseases": {"dengue": series},
    }
    (out_dir / "mx.json").write_text(json.dumps(doc, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    if not live_ok:
        print("MX current file failed: " + "; ".join(errors), file=sys.stderr)
    return doc


def main() -> int:
    out_dir = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "relay-out")
    out_dir.mkdir(parents=True, exist_ok=True)
    now = datetime.now(timezone.utc)
    status = 0
    try:
        doc = run_mexico(out_dir, now)
        if doc["error"]:
            print("MX: " + doc["error"], file=sys.stderr)
    except SourceError as err:
        print(f"MX failed: {err}", file=sys.stderr)
        status = 1
    return status


if __name__ == "__main__":
    sys.exit(main())
