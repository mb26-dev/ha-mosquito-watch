"""Travel check: the travel date (world source only)."""

from __future__ import annotations

from datetime import date

from homeassistant.components.date import DateEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.restore_state import RestoreEntity

from .coordinator import DengueConfigEntry, DengueCoordinator
from .sensor import trip_device


async def async_setup_entry(hass: HomeAssistant, entry: DengueConfigEntry, async_add_entities: AddEntitiesCallback) -> None:
    coordinator = entry.runtime_data
    if coordinator.provider.monthly:
        async_add_entities([TripDate(coordinator, entry)])


class TripDate(DateEntity, RestoreEntity):
    _attr_has_entity_name = True
    _attr_translation_key = "trip_date"
    _attr_icon = "mdi:calendar-start"

    def __init__(self, coordinator: DengueCoordinator, entry: DengueConfigEntry) -> None:
        self.coordinator = coordinator
        self._attr_unique_id = f"{entry.entry_id}_trip_date"
        self.entity_id = "date.mosquito_trip_date"
        self._attr_device_info = trip_device(entry)
        self._attr_native_value = None

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        last = await self.async_get_last_state()
        if last and last.state not in (None, "unknown", "unavailable"):
            try:
                self._set(date.fromisoformat(last.state))
            except ValueError:
                pass

    def _set(self, value: date | None, notify: bool = True) -> None:
        self._attr_native_value = value
        self.coordinator.trip["date"] = value
        if notify:
            self.coordinator.async_update_listeners()

    async def async_set_value(self, value: date) -> None:
        self._set(value)
        self.async_write_ha_state()
