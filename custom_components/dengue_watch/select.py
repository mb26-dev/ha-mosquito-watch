"""Travel check: the destination country (world source only)."""

from __future__ import annotations

from homeassistant.components.select import SelectEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.restore_state import RestoreEntity

from .coordinator import DengueConfigEntry, DengueCoordinator
from .sensor import trip_device
from .world import ISO3

NO_TRIP = "-"


async def async_setup_entry(hass: HomeAssistant, entry: DengueConfigEntry, async_add_entities: AddEntitiesCallback) -> None:
    coordinator = entry.runtime_data
    if coordinator.provider.monthly:
        async_add_entities([TripDestination(coordinator, entry)])


class TripDestination(SelectEntity, RestoreEntity):
    _attr_has_entity_name = True
    _attr_translation_key = "trip_destination"
    _attr_icon = "mdi:earth"

    def __init__(self, coordinator: DengueCoordinator, entry: DengueConfigEntry) -> None:
        self.coordinator = coordinator
        self._by_name = {name: iso3 for iso3, (_, name) in ISO3.items()}
        self._attr_options = [NO_TRIP, *sorted(self._by_name)]
        self._attr_unique_id = f"{entry.entry_id}_trip_destination"
        self.entity_id = "select.mosquito_trip_destination"
        self._attr_device_info = trip_device(entry)
        self._attr_current_option = NO_TRIP

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        last = await self.async_get_last_state()
        if last and last.state in self._attr_options:
            self._set(last.state)

    def _set(self, option: str, notify: bool = True) -> None:
        self._attr_current_option = option
        self.coordinator.trip["country"] = self._by_name.get(option)
        if notify:
            self.coordinator.async_update_listeners()

    async def async_select_option(self, option: str) -> None:
        self._set(option)
        self.async_write_ha_state()
