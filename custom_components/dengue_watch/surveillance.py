"""Weekly case statistics for Mosquito Watch, and the parser of the Thai DDC export.

Pure Python without Home Assistant imports, so it can be tested on its own.

A series is {year: {week: cases}} with Gregorian (CE) years. Each source counts weeks its own
way, so every function that walks through weeks takes a WeekScheme.

The Thai part:

The CSV export of the DDS dashboard "Disease situation" (line chart sheet) lists the
weekly number of cases per epidemiological week. The five years before carry their
Buddhist Era year in the first column; the rows of the current year have no year
("# ลักษณะจำนวน (copy)"). Each row has its value in one of the value columns:

    Measure Names,สัปดาห์,# ลักษณะจำนวน (copy),Measure Values
    # ลักษณะจำนวน (copy),1,5,
    ปี พ.ศ. 2568,1,,2

A labelled current year ("ปี พ.ศ. 2569") is understood as well.
Years are Buddhist Era (CE + 543).
"""

from __future__ import annotations

import csv
import io
import re
from dataclasses import dataclass, field
from datetime import date, timedelta
from math import sqrt
from statistics import median

BE_OFFSET = 543
WINDOW_WEEKS = 4

LEVEL_LOW = "low"
LEVEL_NORMAL = "normal"
LEVEL_ELEVATED = "elevated"
LEVEL_HIGH = "high"
LEVELS = [LEVEL_LOW, LEVEL_NORMAL, LEVEL_ELEVATED, LEVEL_HIGH]
MIN_OWN_WEEKS = 6  # sources without a published history: weeks of own history before a level

_YEAR_RE = re.compile(r"(25\d\d)")


class SurveillanceParseError(ValueError):
    """The export does not look like the expected weekly table."""


def _num(text: str) -> float | None:
    text = (text or "").replace(",", "").replace('"', "").strip()
    if not text:
        return None
    try:
        return float(text)
    except ValueError:
        return None


def parse_csv(text: str) -> dict[int, dict[int, float]]:
    """Return {buddhist_year: {epi_week: cases}} of the DDC export; weeks without a value are left out."""
    text = text.lstrip("﻿")
    rows = list(csv.reader(io.StringIO(text)))
    if not rows or len(rows[0]) < 3 or "สัปดาห์" not in rows[0][1]:
        raise SurveillanceParseError("unexpected header: " + (",".join(rows[0]) if rows else "empty"))
    series: dict[int, dict[int, float]] = {}
    current: dict[int, float] = {}
    for row in rows[1:]:
        if len(row) < 3:
            continue
        week = _num(row[1])
        if week is None:
            continue
        values = [_num(v) for v in row[2:]]
        value = next((v for v in values if v is not None), None)
        m = _YEAR_RE.search(row[0])
        if m:
            target = series.setdefault(int(m.group(1)), {})
        elif row[0].strip():
            target = current
        else:
            continue
        if value is not None:
            target[int(week)] = value
    if current:
        series[(max(series) + 1) if series else 0] = current
    if not series or 0 in series:
        raise SurveillanceParseError("no weekly values in the export")
    return series


# ---------- epidemiological weeks ----------

class WeekScheme:
    """Tableau weeks (Thai DDC): Sunday to Saturday, restarting on 1 January, so week 1 and
    the last week (53, rarely 54) of a year can be short."""

    name = "calendar"

    @staticmethod
    def _offset(year: int) -> int:
        return (date(year, 1, 1).weekday() + 1) % 7  # days of the Sunday-week before 1 January

    def epi_week(self, day: date) -> tuple[int, int]:
        return day.year, (day.timetuple().tm_yday - 1 + self._offset(day.year)) // 7 + 1

    def weeks_in_year(self, year: int) -> int:
        return self.epi_week(date(year, 12, 31))[1]

    def week_start(self, year: int, week: int) -> date:
        d = date(year, 1, 1) + timedelta(days=7 * (week - 1) - self._offset(year))
        return max(d, date(year, 1, 1))

    def shift(self, year: int, week: int, delta: int) -> tuple[int, int]:
        """Move delta weeks (negative = back), across year ends."""
        for _ in range(abs(delta)):
            if delta < 0:
                year, week = (year, week - 1) if week > 1 else (year - 1, self.weeks_in_year(year - 1))
            else:
                year, week = (year, week + 1) if week < self.weeks_in_year(year) else (year + 1, 1)
        return year, week


class MmwrWeeks(WeekScheme):
    """Epidemiological weeks of the Americas (MMWR / SE in Brazil): Sunday to Saturday, week 1 is
    the first week with at least four days in the new year, so every week has seven days."""

    name = "mmwr"

    @staticmethod
    def _week1(year: int) -> date:
        jan1 = date(year, 1, 1)
        sunday = jan1 - timedelta(days=(jan1.weekday() + 1) % 7)
        return sunday if (jan1 - sunday).days < 4 else sunday + timedelta(days=7)

    def epi_week(self, day: date) -> tuple[int, int]:
        year = day.year
        if day >= self._week1(year + 1):
            year += 1
        elif day < self._week1(year):
            year -= 1
        return year, (day - self._week1(year)).days // 7 + 1

    def weeks_in_year(self, year: int) -> int:
        return (self._week1(year + 1) - self._week1(year)).days // 7

    def week_start(self, year: int, week: int) -> date:
        return self._week1(year) + timedelta(days=7 * (week - 1))


CALENDAR = WeekScheme()
MMWR = MmwrWeeks()
SCHEMES = {CALENDAR.name: CALENDAR, MMWR.name: MMWR}

# module level helpers for the Thai calendar weeks (kept for the tests and older callers)
epi_week = CALENDAR.epi_week
weeks_in_year = CALENDAR.weeks_in_year
week_start = CALENDAR.week_start
_shift = CALENDAR.shift


def from_buddhist(series: dict[int, dict[int, float]]) -> dict[int, dict[int, float]]:
    """Buddhist Era years (as in the DDC export and older caches) to CE."""
    return {(y - BE_OFFSET if y > 2400 else y): weeks for y, weeks in series.items()}


# ---------- statistics ----------

@dataclass
class WeekPoint:
    year: int  # CE
    week: int
    cases: float | None
    median: float | None


@dataclass
class DengueStatus:
    level: str | None  # None while a source without history is still collecting weeks
    cases_window: float  # last WINDOW_WEEKS complete weeks
    expected_window: float | None  # sum of the weekly medians over the same weeks
    ratio: float | None
    cases_year: float  # current year so far
    cases_year_last: float | None  # same weeks of the previous year
    last_week: tuple[int, int]  # (year CE, week) of the newest complete week
    trend: str  # rising / falling / steady
    weeks: list[WeekPoint] = field(default_factory=list)  # last 12 weeks, oldest first
    baseline_years: list[int] = field(default_factory=list)  # CE years used for the median
    baseline: str = "years"  # "years": median of the years before, "recent": own recent weeks
    scheme: str = "calendar"


def classify(cases: float, expected: float) -> tuple[str, float | None]:
    """Level of the recent cases against the 5-year median of the same weeks.

    Case counts scatter by about the square root of their size, so a level needs more than
    that noise: elevated means more than the median plus twice its square root (at least
    3 cases more), high more than twice the median, at least 10 cases and clearly outside
    the noise as well.
    """
    ratio = cases / expected if expected > 0 else None
    noise = max(3.0, 2 * sqrt(expected))
    if cases >= 10 and cases > 2 * expected and cases > expected + 1.5 * noise:
        return LEVEL_HIGH, ratio
    if cases > expected + noise:
        return LEVEL_ELEVATED, ratio
    if expected >= 4 and cases < 0.5 * expected:
        return LEVEL_LOW, ratio
    return LEVEL_NORMAL, ratio


def is_dense(series: dict[int, dict[int, float]], today: date, scheme: WeekScheme = CALENDAR) -> bool:
    """True when the current year reports a value in most weeks (dengue in most provinces).

    Sparse series (malaria, Zika, small provinces) leave out the weeks without cases, so
    a missing week there means zero, not "not reported yet".
    """
    cur_year, cur_week = scheme.epi_week(today)
    values = series.get(cur_year, {})
    return cur_week > 3 and len(values) >= 0.7 * (cur_week - 2)


def newest_week(series: dict[int, dict[int, float]], today: date, scheme: WeekScheme = CALENDAR) -> tuple[int, int]:
    """Newest complete week with a value; the export may lag up to 2 weeks.

    A run of weeks with exactly 0 cases right after steady activity (at least 3 a week on
    average in the 8 weeks before) is a municipality that has not reported yet, not an end
    of the outbreak: the newest week is then the last one with cases (at most 6 weeks back).
    """
    cur_year, cur_week = scheme.epi_week(today)
    last = scheme.shift(cur_year, cur_week, -1)
    for _ in range(2):
        if series.get(last[0], {}).get(last[1]) is not None:
            break
        last = scheme.shift(last[0], last[1], -1)
    value = lambda yw: series.get(yw[0], {}).get(yw[1])  # noqa: E731
    probe, zeros = last, 0
    while zeros < 6 and value(probe) == 0:
        probe, zeros = scheme.shift(probe[0], probe[1], -1), zeros + 1
    if zeros >= 2 and value(probe):
        before, cur = [], probe
        for _ in range(8):
            v = value(cur)
            before.append(v or 0.0)
            cur = scheme.shift(cur[0], cur[1], -1)
        if sum(before) / 8 >= 3:
            return probe
    return last


def evaluate(series: dict[int, dict[int, float]], today: date,
             last: tuple[int, int] | None = None, scheme: WeekScheme = CALENDAR,
             observed: bool = False) -> DengueStatus:
    """Compare the newest complete weeks with the median of the five years before.

    last: newest reported week to use (from a dense series of the same export date);
    by default it is found in this series, or taken as last week for sparse series.
    observed: the series holds only the weeks the integration has seen itself (sources
    without a published history); a missing week is unknown, not zero, and while fewer than
    five years exist the 4 weeks are compared with the weeks before them.
    """
    cur_year, cur_week = scheme.epi_week(today)
    if last is None:
        if observed:
            seen = [(y, w) for y, weeks in series.items() for w in weeks]
            last = max(seen) if seen else scheme.shift(cur_year, cur_week, -1)
        else:
            last = newest_week(series, today, scheme) if is_dense(series, today, scheme) else scheme.shift(cur_year, cur_week, -1)

    baseline_years = sorted(y for y in series if y < cur_year)[-5:]

    def cases_at(y: int, w: int) -> float | None:
        if observed:
            return series.get(y, {}).get(w)
        # weeks without cases are left out of the export: a week of a listed year is 0
        if y not in series and not (y == cur_year and series):
            return None
        return series.get(y, {}).get(w, 0.0)

    def median_at(y: int, w: int) -> float | None:
        # the same week number in each of the five years before year y
        vals = []
        for i in range(1, 6):
            yb = y - i
            if yb in series:
                weeks_then = scheme.weeks_in_year(yb)
                v = series[yb].get(min(w, weeks_then))
                if v is None and not observed:
                    v = 0.0
                if v is not None:
                    vals.append(v)
        return float(median(vals)) if vals else None

    weeks: list[WeekPoint] = []
    for back in range(11, -1, -1):
        y, w = scheme.shift(last[0], last[1], -back)
        weeks.append(WeekPoint(y, w, cases_at(y, w), median_at(y, w)))

    window = weeks[-WINDOW_WEEKS:]
    cases_window = sum(p.cases or 0 for p in window)
    baseline = "years"
    level: str | None
    if observed and len(baseline_years) < 3:
        # no years to compare with yet: the 4 weeks against the (up to) 8 weeks before them
        baseline = "recent"
        before = []
        y, w = window[0].year, window[0].week
        for _ in range(8):
            y, w = scheme.shift(y, w, -1)
            v = series.get(y, {}).get(w)
            if v is not None:
                before.append(v)
        seen_window = sum(1 for p in window if p.cases is not None)
        for p in weeks:
            p.median = None
        if len(before) + seen_window < MIN_OWN_WEEKS or not seen_window:
            expected_window, level, ratio = None, None, None
        else:
            expected_window = sum(before) / len(before) * WINDOW_WEEKS if before else 0.0
            level, ratio = classify(cases_window * WINDOW_WEEKS / seen_window, expected_window)
        baseline_years = []
    else:
        expected_window = sum(p.median or 0 for p in window)
        level, ratio = classify(cases_window, expected_window)

    year_vals = series.get(cur_year, {})
    cases_year = sum(year_vals.values())
    prev = series.get(cur_year - 1)
    cases_year_last = None
    if prev is not None and last[0] == cur_year and not observed:
        cases_year_last = sum(v for w, v in prev.items() if w <= last[1])

    recent2 = sum(p.cases or 0 for p in weeks[-2:])
    before2 = sum(p.cases or 0 for p in weeks[-4:-2])
    if recent2 > before2 * 1.3 + 2:
        trend = "rising"
    elif recent2 < before2 * 0.7 - 2:
        trend = "falling"
    else:
        trend = "steady"

    return DengueStatus(
        level=level,
        cases_window=cases_window,
        expected_window=round(expected_window, 1) if expected_window is not None else None,
        ratio=round(ratio, 2) if ratio is not None else None,
        cases_year=cases_year,
        cases_year_last=cases_year_last,
        last_week=last,
        trend=trend,
        weeks=weeks,
        baseline_years=baseline_years,
        baseline=baseline,
        scheme=scheme.name,
    )
