"""Parsers of the national surveillance sources (no Home Assistant imports, testable on their own).

Each parser turns one answer of a source into plain numbers:

- InfoDengue (Brazil): weekly cases of one municipality and disease, MMWR weeks.
- iDengue (Malaysia): today's dengue cases per state (one day per answer).
- CDC ArboNET (United States): locally acquired dengue cases per jurisdiction so far this year.
- CDC NNDSS weekly tables (United States, data.cdc.gov): West Nile virus disease per state,
  cumulative cases of the year for every MMWR week.

Sources without a published history are turned into weekly series from what the integration
has observed itself: observations_to_weekly() for daily counts and cumulative_to_weekly() for
running year totals.
"""

from __future__ import annotations

import csv
import html
import io
import re
from datetime import date, datetime, timezone
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .surveillance import WeekScheme


class SourceParseError(ValueError):
    """The answer does not look like the expected data."""


# ---------- InfoDengue ----------

def parse_infodengue(rows: list[dict]) -> tuple[dict[int, dict[int, float]], dict]:
    """Rows of /api/alertcity (format=json) -> ({year: {week: cases}}, newest-week info).

    casos_est is InfoDengue's nowcast, which corrects the reporting delay of the newest weeks;
    older weeks have casos_est == casos. The newest-week info holds InfoDengue's own alert
    colour (nivel 1 green .. 4 red), Rt and the population.
    """
    if not isinstance(rows, list):
        raise SourceParseError("expected a list")
    series: dict[int, dict[int, float]] = {}
    newest: dict = {}
    for row in rows:
        try:
            se = int(row["SE"])
        except (KeyError, TypeError, ValueError) as err:
            raise SourceParseError(f"row without SE: {row!r:.80}") from err
        year, week = divmod(se, 100)
        if not 1 <= week <= 53:
            continue
        value = row.get("casos_est")
        if value is None:
            value = row.get("casos")
        if value is None:
            continue
        series.setdefault(year, {})[week] = float(value)
        if not newest or se > newest["se"]:
            newest = {"se": se, "nivel": row.get("nivel"), "rt": row.get("Rt"), "pop": row.get("pop"),
                      "name": row.get("municipio_nome"), "reported": row.get("casos")}
    return series, newest


# ---------- iDengue ----------

# the iDengue table is hand-written HTML: rows are opened with <tr> but never closed, the header
# cells are not closed either, so rows and cells are split at their opening tags
_ROW_SPLIT = re.compile(r"<tr\b[^>]*>", re.I)
_CELL = re.compile(r"<t[dh]\b[^>]*>(.*?)(?=<t[dh]\b|</t[dh]>|$)", re.S | re.I)
_TAG = re.compile(r"<[^>]+>")
_DATE = re.compile(r"(\d{1,2})\s+([A-Za-z]{3})[a-z]*\s+(\d{4})")
_MONTHS = {m: i for i, m in enumerate(["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"], 1)}
_MONTHS.update({"mei": 5, "ogo": 8, "okt": 10, "dis": 12, "dec": 12})


def _text(cell: str) -> str:
    return " ".join(html.unescape(_TAG.sub(" ", cell)).split())


def _num(text: str) -> float | None:
    text = text.replace(",", "").strip()
    try:
        return float(text)
    except ValueError:
        return None


def parse_idengue(page: str) -> tuple[date, dict[str, tuple[float, float | None]]]:
    """The state table of the iDengue start page -> (day, {STATE NAME: (cases that day, running total)})."""
    for table in re.findall(r"<table[^>]*>(.*?)</table>", page, re.S | re.I):
        if "HARIAN" not in table.upper():
            continue
        rows = [[_text(c) for c in _CELL.findall(r)] for r in _ROW_SPLIT.split(table)]
        rows = [r for r in rows if r]
        if not rows:
            continue
        m = _DATE.search(rows[0][1] if len(rows[0]) > 1 else " ".join(rows[0]))
        if not m:
            raise SourceParseError("no date in the iDengue table header")
        day = date(int(m.group(3)), _MONTHS.get(m.group(2).lower()[:3], 0) or 1, int(m.group(1)))
        values = {}
        for r in rows[1:]:
            if len(r) < 2:
                continue
            daily = _num(r[1])
            if daily is None:
                continue
            values[r[0].upper()] = (daily, _num(r[2]) if len(r) > 2 else None)
        if values:
            return day, values
    raise SourceParseError("no iDengue state table found")


# ---------- CDC ArboNET ----------

def parse_cdc(jurisdictions_csv: str, bites_csv: str | None = None,
              status: str = "Locally acquired") -> tuple[int, date | None, dict[str, float]]:
    """Cases_by_Jurisdiction_Current.csv -> (year, data cut-off, {jurisdiction: cases this year})."""
    rows = list(csv.DictReader(io.StringIO(jurisdictions_csv.lstrip("﻿"))))
    if not rows or "Jurisdiction" not in rows[0]:
        raise SourceParseError("unexpected CDC jurisdiction table")
    year = max(int(r["Year"]) for r in rows if r.get("Year", "").isdigit())
    counts: dict[str, float] = {}
    for r in rows:
        if r.get("Travel status") != status or str(r.get("Year")) != str(year):
            continue
        value = _num(str(r.get("Count", "")))
        if value is None:  # small counts can be shown as a range ("1 to 4")
            value = 1.0
        counts[r["Jurisdiction"].strip().upper()] = value
    cutoff = None
    if bites_csv:
        for r in csv.DictReader(io.StringIO(bites_csv.lstrip("﻿"))):
            text = (r.get("Cutoff") or "").strip()
            for fmt in ("%B %d %Y", "%B %d, %Y", "%Y-%m-%d"):
                try:
                    cutoff = datetime.strptime(text, fmt).date()
                    break
                except ValueError:
                    continue
            if cutoff:
                break
    return year, cutoff, counts


# ---------- CDC NNDSS weekly tables (data.cdc.gov) ----------

def parse_nndss(text: str, names: dict[str, str]) -> dict[str, dict[int, dict[int, float]]]:
    """NNDSS weekly rows (location1, year, week, m3) -> {jurisdiction code: {year: {week: new cases}}}.

    m3 is the cumulative count of the year up to that MMWR week; the weekly cases are its growth.
    A blank m3 means no case yet. names maps upper-case location names to jurisdiction codes;
    New York City is reported apart from the rest of New York, both map to NY and are added up.
    Older years spell the names in capitals, so the names are compared in upper case.
    """
    reader = csv.DictReader(io.StringIO(text.lstrip("\ufeff")))
    if not reader.fieldnames or not {"location1", "year", "week", "m3"} <= set(reader.fieldnames):
        raise SourceParseError("unexpected NNDSS table")
    totals: dict[str, dict[int, dict[int, float]]] = {}  # code -> year -> week -> cumulative
    for row in reader:
        code = names.get((row.get("location1") or "").strip().upper())
        year, week = (row.get("year") or "").strip(), (row.get("week") or "").strip()
        if not code or not year.isdigit() or not week.isdigit():
            continue
        value = _num(str(row.get("m3") or "")) or 0.0
        weeks = totals.setdefault(code, {}).setdefault(int(year), {})
        weeks[int(week)] = weeks.get(int(week), 0.0) + value
    series: dict[str, dict[int, dict[int, float]]] = {}
    for code, years in totals.items():
        for year, weeks in years.items():
            running = 0.0
            out = series.setdefault(code, {}).setdefault(year, {})
            for week in sorted(weeks):
                total = max(running, weeks[week])  # a late blank or a correction never counts as negative cases
                out[week] = total - running
                running = total
    if not series:
        raise SourceParseError("no state in the NNDSS table")
    return series


# ---------- Singapore (NEA) ----------

# the weekly chart of nea.gov.sg is rendered from data in the page (React server components):
#   {\"label\":\"EW49:<br/>6 to 12 Dec\",\"value\":113,\"isCurrent\":false}
# the quotes are escaped once or twice depending on how the page was saved
_NEA_WEEK = re.compile(
    r'EW(\d{1,2}):(?:\\\\u003c|\\u003c|<)br/?(?:\\\\u003e|\\u003e|>)([^"\\]*)\\*"\s*,\s*\\*"value\\*"\s*:\s*(\d+)'
    r'\s*,\s*\\*"isCurrent\\*"\s*:\s*(true|false)')
_NEA_YEAR = re.compile(r"E-weeks \((\d{4})\)")
# "Total cases so far" box: "Based on the first 49 E-weeks of 2026" ... "3,338"
_NEA_TOTAL = re.compile(r"Total cases so far.{0,600}?first (\d+) .{0,400}? of (\d{4}).{0,400}?children\\*\"\s*:\s*\\*\"([\d,]+)\\*\"", re.S)


def parse_nea_weekly(page: str) -> tuple[dict[int, dict[int, float]], dict]:
    """Weekly chart of the NEA dengue page -> ({year: {week: cases}} of complete weeks, info).

    The chart shows the last seven E-weeks (Sunday to Saturday, the same weeks as MMWR); the
    newest one is still running and is left out of the series. The year in the chart title is
    the year of the newest week; going back across week 1 moves to the year before.
    """
    found = _NEA_WEEK.findall(page)
    year_m = _NEA_YEAR.search(page)
    if not found or not year_m:
        raise SourceParseError("no weekly chart on the NEA page")
    year = int(year_m.group(1))
    items = []
    prev_week = None
    for week, _days, value, current in reversed(found):
        w = int(week)
        if prev_week is not None and w > prev_week:
            year -= 1
        prev_week = w
        items.append((year, w, float(value), current == "true"))
    items.reverse()
    series: dict[int, dict[int, float]] = {}
    running = None
    for y, w, v, current in items:
        if current:
            running = {"year": y, "week": w, "cases": v}
            continue
        series.setdefault(y, {})[w] = v
    if not series:
        raise SourceParseError("only the running week on the NEA page")
    info: dict = {"running_week": running}
    total = _NEA_TOTAL.search(page)
    if total:
        info["year_total"] = {"weeks": int(total.group(1)), "year": int(total.group(2)),
                              "cases": float(total.group(3).replace(",", ""))}
    return series, info


def parse_sg_clusters(text: str) -> list[dict]:
    """NEA dengue cluster GeoJSON (data.gov.sg) -> [{id, locality, cases, updated, rings}]."""
    import json  # noqa: PLC0415

    data = json.loads(text)
    if not isinstance(data, dict) or "features" not in data:
        raise SourceParseError("not a GeoJSON feature collection")
    clusters = []
    for f in data["features"]:
        p = f.get("properties") or {}
        geom = f.get("geometry") or {}
        coords = geom.get("coordinates") or []
        polys = [coords] if geom.get("type") == "Polygon" else coords if geom.get("type") == "MultiPolygon" else []
        rings = [[(float(x), float(y)) for x, y, *_ in poly[0]] for poly in polys if poly and poly[0]]
        if not rings:
            continue
        upd = str(p.get("FMEL_UPD_D") or "")
        updated = f"{upd[:4]}-{upd[4:6]}-{upd[6:8]}" if len(upd) >= 8 and upd[:8].isdigit() else None
        clusters.append({
            "id": str(p.get("OBJECTID") or p.get("INC_CRC") or len(clusters)),
            "locality": " ".join(str(p.get("LOCALITY") or "").split()),
            "cases": int(_num(str(p.get("CASE_SIZE") or 0)) or 0),
            "updated": updated,
            "rings": rings,
        })
    return clusters


# ---------- observed history ----------

def observations_to_weekly(days: dict[str, float], scheme: WeekScheme) -> dict[int, dict[int, float]]:
    """{iso day: cases that day} -> {year: {week: cases}}; only observed days count."""
    series: dict[int, dict[int, float]] = {}
    for iso, cases in days.items():
        y, w = scheme.epi_week(date.fromisoformat(iso))
        weeks = series.setdefault(y, {})
        weeks[w] = weeks.get(w, 0.0) + float(cases)
    return series


def cumulative_to_weekly(totals: dict[str, float], scheme: WeekScheme) -> dict[int, dict[int, float]]:
    """{iso cut-off day: cases so far that year} -> {year: {week: new cases}}.

    The growth between two reports goes to the week of the later report; weeks between two
    reports are 0. The first report of a year counts from 1 January; the very first report
    seen has no week of its own (nothing to compare it with).
    """
    series: dict[int, dict[int, float]] = {}
    points = sorted((date.fromisoformat(k), float(v)) for k, v in totals.items())
    for (d0, v0), (d1, v1) in zip(points, points[1:]):
        growth = v1 - v0 if d1.year == d0.year else v1
        y0, w0 = scheme.epi_week(d0)
        y, w = scheme.epi_week(d1)
        cur = scheme.shift(y0, w0, 1)
        while cur < (y, w):  # weeks without a new report
            series.setdefault(cur[0], {}).setdefault(cur[1], 0.0)
            cur = scheme.shift(cur[0], cur[1], 1)
        weeks = series.setdefault(y, {})
        weeks[w] = weeks.get(w, 0.0) + max(growth, 0.0)
    return series


def utc_ms_to_date(ms: int) -> date:
    return datetime.fromtimestamp(ms / 1000, tz=timezone.utc).date()
