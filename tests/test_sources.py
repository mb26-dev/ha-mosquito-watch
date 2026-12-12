"""Tests for the Brazil, Malaysia and US source parsers and the multi-country week logic."""

import importlib.util
import json
import pathlib
import sys
from datetime import date

ROOT = pathlib.Path(__file__).resolve().parents[1]
PKG = ROOT / "custom_components/dengue_watch"


def load(name):
    spec = importlib.util.spec_from_file_location(name, PKG / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


sv = load("surveillance")
src = load("sources")
geo = load("geo")
FIX = ROOT / "tests/fixtures"


def rio_series():
    rows = []
    for line in (FIX / "infodengue_rio_dengue_2026-12-12.txt").read_text().splitlines():
        if line and not line.startswith("#"):
            se, casos = line.split(",")
            rows.append({"SE": int(se), "casos": int(casos), "casos_est": None})
    return src.parse_infodengue(rows)[0]


def test_mmwr_weeks():
    m = sv.MMWR
    # InfoDengue: SE 202601 starts 2026-01-04, SE 202648 starts 2026-11-29, 2025 has 53 weeks
    assert m.week_start(2026, 1) == date(2026, 1, 4)
    assert m.week_start(2026, 48) == date(2026, 11, 29)
    assert m.weeks_in_year(2025) == 53 and m.weeks_in_year(2026) == 52
    assert m.epi_week(date(2026, 1, 3)) == (2025, 53)
    assert m.epi_week(date(2026, 12, 12)) == (2026, 49)
    assert m.epi_week(date(2027, 1, 2)) == (2026, 52)
    assert m.shift(2026, 1, -1) == (2025, 53)
    assert src.utc_ms_to_date(1795910400000) == m.week_start(2026, 48)
    assert src.utc_ms_to_date(1767484800000) == m.week_start(2026, 1)


def test_infodengue_sample_uses_nowcast():
    rows = json.loads((FIX / "infodengue_sample.json").read_text())
    series, newest = src.parse_infodengue(rows)
    assert series[2026][48] == 463.0 and series[2026][47] == 515.0
    assert newest["se"] == 202648 and newest["nivel"] == 2 and newest["reported"] == 156


def test_rio_dengue_level():
    series = rio_series()
    assert sorted(series) == [2021, 2022, 2023, 2024, 2025, 2026]
    assert len(series[2025]) == 53
    st = sv.evaluate(series, date(2026, 12, 12), scheme=sv.MMWR)
    assert st.last_week == (2026, 48)
    assert [p.week for p in st.weeks[-4:]] == [45, 46, 47, 48]
    assert st.cases_window == 453 + 381 + 428 + 156
    assert st.baseline_years == [2021, 2022, 2023, 2024, 2025]
    # week 45 over 2021-2025: 5, 171, 704, 376, 244 -> median 244
    assert st.weeks[-4].median == 244.0
    assert st.level in (sv.LEVEL_NORMAL, sv.LEVEL_ELEVATED, sv.LEVEL_LOW, sv.LEVEL_HIGH)
    assert st.scheme == "mmwr"


def test_reporting_gap_is_not_zero_cases():
    # Sao Goncalo (RJ), Dec 2026: 5-9 cases a week, then four weeks of 0 - not reported yet
    series = {2025: {w: 6.0 for w in range(1, 54)}, 2026: {w: 8.0 for w in range(1, 45)}}
    series[2026].update({45: 0.0, 46: 0.0, 47: 0.0, 48: 0.0})
    for y in range(2021, 2025):
        series[y] = {w: 6.0 for w in range(1, 53)}
    st = sv.evaluate(series, date(2026, 12, 12), scheme=sv.MMWR)
    assert st.last_week == (2026, 44)
    assert st.level == sv.LEVEL_NORMAL
    # a small place with only the odd case keeps its zeros
    quiet = {y: {10: 1.0} for y in range(2021, 2026)}
    quiet[2026] = {w: 0.0 for w in range(1, 49)}
    quiet[2026][40] = 1.0
    assert sv.evaluate(quiet, date(2026, 12, 12), scheme=sv.MMWR).last_week == (2026, 48)


def test_idengue():
    day, values = src.parse_idengue((FIX / "idengue_2026-12-11.html").read_text())
    assert day == date(2026, 12, 11)
    assert values["SELANGOR"] == (165.0, 38150.0)
    assert values["WILAYAH PERSEKUTUAN"][0] == 63
    assert values["MALAYSIA"][0] == 398
    assert len(values) == 16


def test_cdc():
    year, cutoff, counts = src.parse_cdc((FIX / "cdc_cases_by_jurisdiction_2026-12-12.csv").read_text(),
                                         (FIX / "cdc_data_bites_2026-12-12.csv").read_text())
    assert year == 2026 and cutoff == date(2026, 12, 8)
    assert counts == {"VA": 1.0, "VI": 1.0, "AS": 452.0, "FL": 678.0, "PR": 985.0}


def test_daily_observations():
    days = {"2026-12-06": 10, "2026-12-07": 5, "2026-12-11": 7, "2026-11-30": 3}
    s = src.observations_to_weekly(days, sv.MMWR)
    assert s == {2026: {49: 22.0, 48: 3.0}}


def test_cumulative_reports():
    totals = {"2026-11-10": 900, "2026-11-24": 950, "2026-12-08": 985, "2027-01-12": 4}
    s = src.cumulative_to_weekly(totals, sv.MMWR)
    assert s[2026][47] == 50 and s[2026][49] == 35
    assert s[2026][48] == 0  # no report in that week
    assert s[2027][2] == 4  # a new year starts from zero
    assert 45 not in s[2026]  # nothing to compare the first report with


def test_observed_series_without_years_uses_recent_weeks():
    series = {2026: {w: 10.0 for w in range(38, 46)}}
    series[2026].update({46: 30.0, 47: 35.0, 48: 40.0, 49: 32.0})
    st = sv.evaluate(series, date(2026, 12, 12), scheme=sv.MMWR, observed=True)
    assert st.baseline == "recent" and st.last_week == (2026, 49)
    assert st.expected_window == 40.0 and st.cases_window == 137
    assert st.level == sv.LEVEL_HIGH
    # too few weeks seen: no level yet
    st = sv.evaluate({2026: {48: 4.0, 49: 2.0}}, date(2026, 12, 12), scheme=sv.MMWR, observed=True)
    assert st.level is None and st.expected_window is None


def test_geo_roundtrip():
    rings = [[(98.9, 8.1), (99.2, 8.1), (99.2, 8.4), (98.9, 8.4)]]
    text = geo.encode(rings)
    assert text == "98900,8100,300,0,0,300,-300,0"
    assert geo.decode(text)[0][2] == (99.2, 8.4)
    c = geo.centroid(text)
    assert abs(c[0] - 99.05) < 1e-6 and abs(c[1] - 8.25) < 1e-6


def test_bundled_outlines():
    for country, count in (("TH", 77), ("MY", 15), ("US", 56), ("BR", 27)):
        regions = geo.load_country(country)
        assert len(regions) == count, (country, len(regions))
        assert all(geo.centroid(t) for t in regions.values())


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
