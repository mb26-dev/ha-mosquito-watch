"""Local breeding outlook for Aedes mosquitoes (no Home Assistant imports, testable on its own).

The DDC case counts arrive once a week and describe infections from two to three weeks ago.
The local weather tells earlier how many mosquitoes are coming: rain fills containers and
puddles, warmth speeds up the cycle from egg to biting adult (about 7 - 10 days at 28 deg C),
and humid air keeps the adults alive longer.

The outlook looks at the last 14 days and scores three factors from 0 to 1:

* rain: the last 7 days (larvae now, adults next week) and the 7 days before (adults now)
  count equally; 40 mm a week on that weighted sum is full breeding pressure
* temperature: mean of the last 7 days, best between 25 and 31 deg C, nothing below
  18 or above 36 deg C
* humidity: mean of the last 7 days, from 40 % (nothing) to 75 % (full)

score = 100 x (0.5 rain + 0.3 temperature + 0.2 humidity). Missing temperature or humidity
leave the remaining weights to share the score; without rain there is no outlook.
"""

from __future__ import annotations

from dataclasses import dataclass

OUTLOOK_LOW = "low"
OUTLOOK_MODERATE = "moderate"
OUTLOOK_HIGH = "high"
OUTLOOK_LEVELS = [OUTLOOK_LOW, OUTLOOK_MODERATE, OUTLOOK_HIGH]

WEIGHTS = {"rain": 0.5, "temperature": 0.3, "humidity": 0.2}
RAIN_FULL_MM = 40.0
MODERATE_FROM = 30
HIGH_FROM = 60


def _ramp(x: float, lo: float, hi: float) -> float:
    if x <= lo:
        return 0.0
    if x >= hi:
        return 1.0
    return (x - lo) / (hi - lo)


def rain_factor(rain_recent: float, rain_prior: float) -> float:
    weighted = 0.5 * max(rain_recent, 0.0) + 0.5 * max(rain_prior, 0.0)
    return _ramp(weighted, 0.0, RAIN_FULL_MM)


def temperature_factor(temp_c: float) -> float:
    if temp_c <= 25:
        return _ramp(temp_c, 18.0, 25.0)
    return 1.0 - _ramp(temp_c, 31.0, 36.0)


def humidity_factor(rh: float) -> float:
    return _ramp(rh, 40.0, 75.0)


@dataclass(frozen=True)
class Outlook:
    score: int
    level: str
    factors: dict[str, float]


def outlook(
    rain_recent: float | None,
    rain_prior: float | None,
    temp_c: float | None,
    humidity: float | None,
) -> Outlook | None:
    if rain_recent is None or rain_prior is None:
        return None
    factors = {"rain": rain_factor(rain_recent, rain_prior)}
    if temp_c is not None:
        factors["temperature"] = temperature_factor(temp_c)
    if humidity is not None:
        factors["humidity"] = humidity_factor(humidity)
    total = sum(WEIGHTS[k] for k in factors)
    score = round(100 * sum(WEIGHTS[k] * v for k, v in factors.items()) / total)
    level = OUTLOOK_HIGH if score >= HIGH_FROM else OUTLOOK_MODERATE if score >= MODERATE_FROM else OUTLOOK_LOW
    return Outlook(score, level, {k: round(v, 2) for k, v in factors.items()})
