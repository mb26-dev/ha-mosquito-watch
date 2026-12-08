"""Local breeding outlook: reads the last 14 days of the chosen weather sensors from the recorder."""

from __future__ import annotations

import logging
from datetime import datetime, timedelta
from typing import Any

from homeassistant.components.recorder import get_instance
from homeassistant.components.recorder.statistics import get_metadata, statistic_during_period
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator
from homeassistant.util import dt as dt_util

from .breeding import Outlook, outlook
from .const import CONF_HUMIDITY_ENTITY, CONF_RAIN_ENTITY, CONF_TEMPERATURE_ENTITY, DOMAIN

_LOGGER = logging.getLogger(__name__)

OUTLOOK_INTERVAL = timedelta(hours=1)
UNITS = {"distance": "mm", "speed": "mm/h", "temperature": "°C"}


def local_options(entry: ConfigEntry) -> dict[str, str | None]:
    return {k: entry.options.get(k) or None for k in (CONF_RAIN_ENTITY, CONF_TEMPERATURE_ENTITY, CONF_HUMIDITY_ENTITY)}


class LocalOutlookCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    """Recomputes the breeding outlook every hour from long-term statistics."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        super().__init__(hass, _LOGGER, config_entry=entry, name=f"{DOMAIN} local outlook", update_interval=OUTLOOK_INTERVAL)
        opts = local_options(entry)
        self.rain_entity = opts[CONF_RAIN_ENTITY]
        self.temperature_entity = opts[CONF_TEMPERATURE_ENTITY]
        self.humidity_entity = opts[CONF_HUMIDITY_ENTITY]

    async def _stat(self, entity_id: str, start: datetime, end: datetime, kind: str) -> float | None:
        result = await get_instance(self.hass).async_add_executor_job(
            statistic_during_period, self.hass, start, end, entity_id, {kind}, UNITS
        )
        value = (result or {}).get(kind)
        return float(value) if value is not None else None

    def _current(self, entity_id: str | None) -> float | None:
        state = self.hass.states.get(entity_id) if entity_id else None
        try:
            return float(state.state) if state else None
        except ValueError:
            return None

    async def _rain(self, start: datetime, end: datetime) -> float | None:
        # an amount (total / total_increasing) has a sum, so "change" is the rain in the period;
        # a rate in mm/h only has a mean, and the mean times the hours is the amount.
        # Asking the statistics instead of the state also works while the sensor is still loading.
        meta = await get_instance(self.hass).async_add_executor_job(
            lambda: get_metadata(self.hass, statistic_ids={self.rain_entity})
        )
        if not meta:
            return None
        if meta[self.rain_entity][1].get("has_sum"):
            return await self._stat(self.rain_entity, start, end, "change")
        mean = await self._stat(self.rain_entity, start, end, "mean")
        return None if mean is None else mean * (end - start).total_seconds() / 3600

    async def _mean(self, entity_id: str | None, start: datetime, end: datetime) -> float | None:
        if not entity_id:
            return None
        value = await self._stat(entity_id, start, end, "mean")
        # sensors without long-term statistics: fall back to the current value
        return value if value is not None else self._current(entity_id)

    async def _async_update_data(self) -> dict[str, Any]:
        if not self.rain_entity:
            return {}
        now = dt_util.utcnow()
        week = timedelta(days=7)
        rain_recent = await self._rain(now - week, now)
        rain_prior = await self._rain(now - 2 * week, now - week)
        temp = await self._mean(self.temperature_entity, now - week, now)
        hum = await self._mean(self.humidity_entity, now - week, now)
        result: Outlook | None = outlook(rain_recent, rain_prior, temp, hum)
        r = lambda v: None if v is None else round(v, 1)  # noqa: E731
        return {
            "outlook": result,
            "rain_last_7_days": r(rain_recent),
            "rain_8_to_14_days_ago": r(rain_prior),
            "mean_temperature_7_days": r(temp),
            "mean_humidity_7_days": r(hum),
            "rain_entity": self.rain_entity,
            "temperature_entity": self.temperature_entity,
            "humidity_entity": self.humidity_entity,
            "updated": now.isoformat(),
        }
