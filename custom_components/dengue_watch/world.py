"""Monthly dengue per country from the Global Dengue Observatory (LSHTM).

Pure Python without Home Assistant imports, so it can be tested on its own.

The observatory publishes one CSV with a row per country and month (current and previous
year). Reported months come from WHO, PAHO and WHO SEARO; months that are not reported yet
are estimated by the observatory's nowcast ("Estimates"), later months are empty. Every row
also carries the average of the past seasons for that calendar month, which is the baseline:

    "Region","Country","source","Data_status","Year","Month","season_nMonth","cases",
    "cum_todate_cases_year","Predicted_total_seasonal_cases","Ave_season_monthly_cases",
    "Ave_monthly_proportion","Ave_season_monthly_cum_cases","Ave_cum_monthly_proportion"

Data: Global Dengue Observatory, London School of Hygiene & Tropical Medicine, MIT licence.
"""

from __future__ import annotations

import csv
import io
import re
from dataclasses import dataclass, field
from datetime import date

try:
    from .surveillance import DengueStatus, WeekPoint, classify
except ImportError:  # loaded on its own by the tests
    from surveillance import DengueStatus, WeekPoint, classify  # type: ignore[no-redef]

# GDO country name -> (ISO 3166-1 alpha-3, alpha-2, display name)
GDO_COUNTRIES: dict[str, tuple[str, str, str]] = {
    "Afghanistan": ("AFG", "AF", "Afghanistan"),
    "Antigua And Barbuda": ("ATG", "AG", "Antigua and Barbuda"),
    "Argentina": ("ARG", "AR", "Argentina"),
    "Aruba": ("ABW", "AW", "Aruba"),
    "Australia": ("AUS", "AU", "Australia"),
    "Bahamas": ("BHS", "BS", "Bahamas"),
    "Bangladesh": ("BGD", "BD", "Bangladesh"),
    "Barbados": ("BRB", "BB", "Barbados"),
    "Belize": ("BLZ", "BZ", "Belize"),
    "Bhutan": ("BTN", "BT", "Bhutan"),
    "Bolivia": ("BOL", "BO", "Bolivia"),
    "Brazil": ("BRA", "BR", "Brazil"),
    "Burkina Faso": ("BFA", "BF", "Burkina Faso"),
    "Cambodia": ("KHM", "KH", "Cambodia"),
    "Cayman Islands": ("CYM", "KY", "Cayman Islands"),
    "Chile": ("CHL", "CL", "Chile"),
    "China": ("CHN", "CN", "China"),
    "Colombia": ("COL", "CO", "Colombia"),
    "Cook Islands": ("COK", "CK", "Cook Islands"),
    "Costa Rica": ("CRI", "CR", "Costa Rica"),
    "Cote D'ivoire": ("CIV", "CI", "Côte d'Ivoire"),
    "Cuba": ("CUB", "CU", "Cuba"),
    "Dominican Republic": ("DOM", "DO", "Dominican Republic"),
    "Ecuador": ("ECU", "EC", "Ecuador"),
    "El Salvador": ("SLV", "SV", "El Salvador"),
    "Eritrea": ("ERI", "ER", "Eritrea"),
    "Ethiopia": ("ETH", "ET", "Ethiopia"),
    "Fiji": ("FJI", "FJ", "Fiji"),
    "French Guiana": ("GUF", "GF", "French Guiana"),
    "French Polynesia": ("PYF", "PF", "French Polynesia"),
    "Grenada": ("GRD", "GD", "Grenada"),
    "Guadeloupe": ("GLP", "GP", "Guadeloupe"),
    "Guatemala": ("GTM", "GT", "Guatemala"),
    "Guyana": ("GUY", "GY", "Guyana"),
    "Honduras": ("HND", "HN", "Honduras"),
    "India": ("IND", "IN", "India"),
    "Jamaica": ("JAM", "JM", "Jamaica"),
    "Kenya": ("KEN", "KE", "Kenya"),
    "Kiribati": ("KIR", "KI", "Kiribati"),
    "Lao People's Democratic Republic": ("LAO", "LA", "Laos"),
    "Malaysia": ("MYS", "MY", "Malaysia"),
    "Maldives": ("MDV", "MV", "Maldives"),
    "Marshall Islands": ("MHL", "MH", "Marshall Islands"),
    "Martinique": ("MTQ", "MQ", "Martinique"),
    "Mauritania": ("MRT", "MR", "Mauritania"),
    "Mexico": ("MEX", "MX", "Mexico"),
    "Micronesia (Federated States Of)": ("FSM", "FM", "Micronesia"),
    "Myanmar": ("MMR", "MM", "Myanmar"),
    "Nepal": ("NPL", "NP", "Nepal"),
    "New Caledonia": ("NCL", "NC", "New Caledonia"),
    "Pakistan": ("PAK", "PK", "Pakistan"),
    "Palau": ("PLW", "PW", "Palau"),
    "Panama": ("PAN", "PA", "Panama"),
    "Paraguay": ("PRY", "PY", "Paraguay"),
    "Peru": ("PER", "PE", "Peru"),
    "Puerto Rico": ("PRI", "PR", "Puerto Rico"),
    "Reunion": ("REU", "RE", "Réunion"),
    "Saint Barthelemy": ("BLM", "BL", "Saint Barthélemy"),
    "Saint Kitts And Nevis": ("KNA", "KN", "Saint Kitts and Nevis"),
    "Saint Lucia": ("LCA", "LC", "Saint Lucia"),
    "Saint Martin": ("MAF", "MF", "Saint Martin"),
    "Saint Vincent And The Grenadines": ("VCT", "VC", "Saint Vincent and the Grenadines"),
    "Samoa": ("WSM", "WS", "Samoa"),
    "Senegal": ("SEN", "SN", "Senegal"),
    "Seychelles": ("SYC", "SC", "Seychelles"),
    "Singapore": ("SGP", "SG", "Singapore"),
    "Sint Maarten": ("SXM", "SX", "Sint Maarten"),
    "Solomon Islands": ("SLB", "SB", "Solomon Islands"),
    "Sri Lanka": ("LKA", "LK", "Sri Lanka"),
    "Sudan": ("SDN", "SD", "Sudan"),
    "Suriname": ("SUR", "SR", "Suriname"),
    "Thailand": ("THA", "TH", "Thailand"),
    "Timor-Leste": ("TLS", "TL", "Timor-Leste"),
    "Tonga": ("TON", "TO", "Tonga"),
    "Trinidad And Tobago": ("TTO", "TT", "Trinidad and Tobago"),
    "Turks And Caicos Islands": ("TCA", "TC", "Turks and Caicos Islands"),
    "Tuvalu": ("TUV", "TV", "Tuvalu"),
    "United Republic Of Tanzania": ("TZA", "TZ", "Tanzania"),
    "United States Of America": ("USA", "US", "United States"),
    "Uruguay": ("URY", "UY", "Uruguay"),
    "Vanuatu": ("VUT", "VU", "Vanuatu"),
    "Venezuela": ("VEN", "VE", "Venezuela"),
    "Viet Nam": ("VNM", "VN", "Vietnam"),
    "Virgin Islands (Uk)": ("VGB", "VG", "British Virgin Islands"),
    "Wallis And Futuna": ("WLF", "WF", "Wallis and Futuna"),
}
ISO3 = {iso3: (iso2, name) for iso3, iso2, name in GDO_COUNTRIES.values()}

# quick selections for the setup of the world source (ISO 3166-1 alpha-3)
WORLD_GROUPS: dict[str, list[str]] = {
    "united_states": ["USA", "PRI"],
    "north_central_america": ["BLZ", "CRI", "GTM", "HND", "MEX", "PAN", "SLV", "USA"],
    "caribbean": ["ABW", "ATG", "BHS", "BLM", "BRB", "CUB", "CYM", "DOM", "GLP", "GRD", "JAM", "KNA", "LCA",
                  "MAF", "MTQ", "PRI", "SXM", "TCA", "TTO", "VCT", "VGB"],
    "south_america": ["ARG", "BOL", "BRA", "CHL", "COL", "ECU", "GUF", "GUY", "PER", "PRY", "SUR", "URY", "VEN"],
    "east_southeast_asia": ["CHN", "KHM", "LAO", "MMR", "MYS", "SGP", "THA", "TLS", "VNM"],
    "south_asia": ["AFG", "BGD", "BTN", "IND", "LKA", "MDV", "NPL", "PAK"],
    "pacific": ["AUS", "COK", "FJI", "FSM", "KIR", "MHL", "NCL", "PLW", "PYF", "SLB", "TON", "TUV", "VUT", "WLF", "WSM"],
    "africa": ["BFA", "CIV", "ERI", "ETH", "KEN", "MRT", "REU", "SDN", "SEN", "SYC", "TZA"],
}
ISO2_TO_ISO3 = {iso2: iso3 for iso3, (iso2, _) in ISO3.items()}

HEADER = ("Region", "Country", "source", "Data_status", "Year", "Month", "cases", "Ave_season_monthly_cases")
SEASON_PEAK = 1.5  # a month with 1.5x the mean month of the season is a peak month
OFF_SEASON = 0.6


class WorldParseError(ValueError):
    """The observatory file does not look like the expected table."""


@dataclass
class MonthRow:
    year: int
    month: int
    source: str  # WHO, PAHO, SEARO, Estimates or "" for months without data
    observed: bool
    cases: float | None
    cum_year: float | None
    season_month: int | None  # 1 = first month of the dengue season
    predicted_season: float | None
    avg: float | None  # average cases of this calendar month in past seasons
    avg_share: float | None  # average share of the season that falls into this month
    avg_cum: float | None  # average cases of the season up to this month
    avg_cum_share: float | None


@dataclass
class CountryMonths:
    iso3: str
    iso2: str
    name: str
    region: str
    rows: list[MonthRow] = field(default_factory=list)  # oldest first


def _num(text: str | None) -> float | None:
    text = (text or "").strip()
    if not text or text.upper() == "NA":
        return None
    try:
        return float(text)
    except ValueError:
        return None


def _norm(name: str) -> str:
    return re.sub(r"[^a-z]", "", name.lower().replace("&", "and"))


_BY_NORM = {_norm(k): v for k, v in GDO_COUNTRIES.items()}


def parse_gdo(text: str) -> dict[str, CountryMonths]:
    """CSV of the observatory -> {iso3: CountryMonths}; countries without a known code are skipped."""
    reader = csv.DictReader(io.StringIO(text.lstrip("﻿")))
    if not reader.fieldnames or any(h not in reader.fieldnames for h in HEADER):
        raise WorldParseError("unexpected header: " + ",".join(reader.fieldnames or []))
    out: dict[str, CountryMonths] = {}
    for row in reader:
        name = (row.get("Country") or "").strip()
        known = GDO_COUNTRIES.get(name) or _BY_NORM.get(_norm(name))
        if not known:
            continue
        iso3, iso2, display = known
        year, month = _num(row.get("Year")), _num(row.get("Month"))
        if year is None or month is None or not 1 <= month <= 12:
            continue
        source = (row.get("source") or "").strip()
        country = out.setdefault(iso3, CountryMonths(iso3, iso2, display, (row.get("Region") or "").strip()))
        season_n = _num(row.get("season_nMonth"))
        country.rows.append(MonthRow(
            year=int(year), month=int(month), source="" if source.upper() == "NA" else source,
            observed=(row.get("Data_status") or "").strip().lower() == "observed",
            cases=_num(row.get("cases")), cum_year=_num(row.get("cum_todate_cases_year")),
            season_month=int(season_n) if season_n is not None else None,
            predicted_season=_num(row.get("Predicted_total_seasonal_cases")),
            avg=_num(row.get("Ave_season_monthly_cases")), avg_share=_num(row.get("Ave_monthly_proportion")),
            avg_cum=_num(row.get("Ave_season_monthly_cum_cases")), avg_cum_share=_num(row.get("Ave_cum_monthly_proportion")),
        ))
    if not out:
        raise WorldParseError("no known country in the observatory file")
    for country in out.values():
        country.rows.sort(key=lambda r: (r.year, r.month))
    return out


def profile(country: CountryMonths) -> dict[int, dict[str, float | None]]:
    """Typical season per calendar month: {month: {"avg": cases, "share": share of the season}}."""
    prof: dict[int, dict[str, float | None]] = {}
    for r in country.rows:  # newer rows overwrite older ones: the averages are refreshed every run
        if r.avg is not None:
            prof[r.month] = {"avg": r.avg, "share": r.avg_share}
    return prof


def season_class(country: CountryMonths, month: int) -> str | None:
    """off_season / in_season / peak_season for a calendar month, from the average season."""
    prof = profile(country)
    vals = [p["avg"] for p in prof.values() if p["avg"] is not None]
    if month not in prof or prof[month]["avg"] is None or not vals:
        return None
    mean = sum(vals) / len(vals)
    if mean <= 0:
        return "off_season"
    rel = prof[month]["avg"] / mean
    if rel >= SEASON_PEAK:
        return "peak_season"
    if rel < OFF_SEASON:
        return "off_season"
    return "in_season"


@dataclass
class WorldStatus(DengueStatus):
    estimated: bool = False  # the newest month is a nowcast of the observatory, not a report
    source: str = ""  # WHO / PAHO / SEARO / Estimates
    season_month: int | None = None
    season_cases: float | None = None  # cases since the start of the current season
    season_expected: float | None = None  # average cases of past seasons up to this month
    season_share_typical: float | None = None  # share of a typical season reached by this month
    predicted_season: float | None = None
    season: str | None = None  # off_season / in_season / peak_season of the newest month
    last_reported: tuple[int, int] | None = None  # newest month reported by WHO / PAHO / SEARO


def evaluate_country(country: CountryMonths, today: date) -> WorldStatus:
    """Level of the newest month with numbers against the average of past seasons for that month."""
    rows = [r for r in country.rows if (r.year, r.month) <= (today.year, today.month)]
    with_cases = [r for r in rows if r.cases is not None]
    if not with_cases:
        last = (today.year, today.month)
        return WorldStatus(level=None, cases_window=0, expected_window=None, ratio=None, cases_year=0,
                           cases_year_last=None, last_week=last, trend="steady", baseline="seasons", scheme="month")
    newest = with_cases[-1]
    reported = [r for r in with_cases if r.observed]
    by_ym = {(r.year, r.month): r for r in rows}

    # the 12 months up to the newest one, oldest first (week = month here)
    points = []
    y, m = newest.year, newest.month
    for _ in range(12):
        r = by_ym.get((y, m))
        points.append(WeekPoint(y, m, r.cases if r else None, r.avg if r else None))
        y, m = (y, m - 1) if m > 1 else (y - 1, 12)
    points.reverse()

    expected = newest.avg
    if expected is None:
        level, ratio = None, None
    else:
        level, ratio = classify(newest.cases or 0.0, expected)

    cases_year = newest.cum_year if newest.cum_year is not None else sum(
        r.cases or 0 for r in rows if r.year == newest.year and r.month <= newest.month)
    last_year = [r for r in rows if r.year == newest.year - 1 and r.month <= newest.month]
    cases_year_last = sum(r.cases or 0 for r in last_year) if last_year and all(
        r.cases is not None for r in last_year) else None

    # season so far: from the latest month that starts a season up to the newest month
    season_cases = None
    idx = with_cases.index(newest)
    start = next((i for i in range(idx, -1, -1) if with_cases[i].season_month == 1), None)
    if start is not None:
        season_cases = sum(r.cases or 0 for r in with_cases[start:idx + 1])

    prev = with_cases[-2].cases if len(with_cases) > 1 else None
    cur = newest.cases or 0.0
    if prev is None:
        trend = "steady"
    elif cur > prev * 1.3 + 2:
        trend = "rising"
    elif cur < prev * 0.7 - 2:
        trend = "falling"
    else:
        trend = "steady"

    return WorldStatus(
        level=level,
        cases_window=cur,
        expected_window=round(expected, 1) if expected is not None else None,
        ratio=round(ratio, 2) if ratio is not None else None,
        cases_year=cases_year,
        cases_year_last=cases_year_last,
        last_week=(newest.year, newest.month),
        trend=trend,
        weeks=points,
        baseline_years=[],
        baseline="seasons",
        scheme="month",
        estimated=not newest.observed,
        source=newest.source,
        season_month=newest.season_month,
        season_cases=season_cases,
        season_expected=newest.avg_cum,
        season_share_typical=newest.avg_cum_share,
        predicted_season=newest.predicted_season,
        season=season_class(country, newest.month),
        last_reported=(reported[-1].year, reported[-1].month) if reported else None,
    )
