"""Tests for the relay (relay/mosquito_relay.py): Mexico's Datos Abiertos Dengue to weekly series."""

import importlib.util
import io
import json
import pathlib
import sys
import zipfile
from datetime import date, datetime, timezone

ROOT = pathlib.Path(__file__).resolve().parents[1]
FIX = ROOT / "tests/fixtures"
spec = importlib.util.spec_from_file_location("mosquito_relay", ROOT / "relay/mosquito_relay.py")
relay = importlib.util.module_from_spec(spec)
sys.modules["mosquito_relay"] = relay
spec.loader.exec_module(relay)

SAMPLE = (FIX / "mx_dengue_abierto_2026-12-14_sample.csv").read_text(encoding="latin-1")


def test_counts_confirmed_by_state_and_onset_week():
    got = relay.mx_counts(SAMPLE)
    assert got["as_of"] == "2026-12-14" and got["rows"] == 39
    assert got["last_week"] == [2026, 49]  # newest onset of any case (probable ones in Quintana Roo)
    # Colima: 9 confirmed rows; Tlaxcala: 2; Quintana Roo rows are probable; 33 - 35 are abroad
    assert sum(got["counts"]["06"].values()) == 9
    assert got["counts"]["06"]["2026-45"] == 2 and got["counts"]["06"]["2026-27"] == 1
    assert got["counts"]["29"] == {"2026-31": 1, "2026-36": 1}
    assert set(got["counts"]) == {"06", "29"}


def test_archived_date_format_and_codes_without_zero():
    # rows as in the 2024 archive: day/month/year and state codes without the leading zero
    header = SAMPLE.splitlines()[0]
    rows = ["16/12/2024,1299658,1,7,4,3,2,2,4,3,4,01/01/2024,2,2,2,2,2,2,2,2,2,2,5,1,5,2,4,3",
            "16/12/2024,1901642,2,36,25,18,2,2,25,18,20,07/12/2024,2,2,2,2,2,2,2,2,2,2,5,1,5,2,25,18",
            "16/12/2024,849113,2,35,12,29,2,2,12,29,12,27/02/2024,1,2,2,2,2,2,2,2,2,2,5,1,5,3,12,29"]
    got = relay.mx_counts("\n".join([header, *rows]) + "\n")
    assert got["as_of"] == "2024-12-16"
    assert got["counts"] == {"04": {"2024-1": 1}, "25": {"2024-49": 1}}  # MMWR 2024 week 1 starts 31 Dec 2023


def test_series_fills_weeks_and_prefers_archive():
    live = {"year": 2026, **relay.mx_counts(SAMPLE)}
    old_live = {"year": 2025, "last_week": [2025, 52], "counts": {"06": {"2025-10": 5}}}
    archive = {"year": 2025, "last_week": [2025, 52], "counts": {"06": {"2025-10": 7}}}
    cache = {"files": {"live-2026": live, "live-2025": old_live, "archive-2025": archive}}
    series, first = relay.mx_series(cache, date(2026, 12, 29))
    assert first == 2025 and len(series) == 32
    assert len(series["06"]["2025"]) == relay.MMWR.weeks_in_year(2025)
    assert series["06"]["2025"][9] == 7  # the archived file wins over the counts kept from the live file
    assert len(series["23"]["2026"]) == 49 and sum(series["23"]["2026"]) == 0
    assert series["06"]["2026"][44] == 2


def test_run_writes_files(tmp=None):
    import tempfile

    blob = io.BytesIO()
    with zipfile.ZipFile(blob, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("dengue_abierto.csv", SAMPLE.encode("latin-1"))
    calls = []

    def fake_fetch(url, tries=3):
        calls.append(url)
        if url == relay.MX_LIVE:
            return blob.getvalue()
        raise relay.SourceError("offline in the test")

    real = relay.fetch
    relay.fetch = fake_fetch
    try:
        with tempfile.TemporaryDirectory() as d:
            out = pathlib.Path(d)
            now = datetime(2026, 12, 29, 7, 17, tzinfo=timezone.utc)
            doc = relay.run_mexico(out, now)
            assert doc["source_ok"] == "2026-12-29T07:17:00+00:00" and doc["data_as_of"] == "2026-12-14"
            assert doc["error"]  # the archived years failed and are named
            assert json.loads((out / "mx.json").read_text())["diseases"]["dengue"]["06"]["2026"][44] == 2
            cache = json.loads((out / "mx-cache.json").read_text())
            assert set(cache["files"]) == {"live-2026"}
            # next day the source is down: last counts stay, source_ok stays old
            calls.clear()
            relay.fetch = lambda url, tries=3: (_ for _ in ()).throw(relay.SourceError("down"))
            doc2 = relay.run_mexico(out, datetime(2026, 12, 30, 7, 17, tzinfo=timezone.utc))
            assert doc2["source_ok"] == "2026-12-29T07:17:00+00:00" and "down" in doc2["error"]
            assert doc2["generated"] == "2026-12-30T07:17:00+00:00"
    finally:
        relay.fetch = real


if __name__ == "__main__":
    fails = 0
    for name, fn in list(globals().items()):
        if name.startswith("test_") and callable(fn):
            try:
                fn()
                print("ok  ", name)
            except AssertionError as err:
                fails += 1
                print("FAIL", name, err)
    sys.exit(1 if fails else 0)
