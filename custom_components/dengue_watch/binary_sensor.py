"""Binary sensors: one alert per province, on while any of its diseases is at or above the alert level."""

from __future__ import annotations

from typing import Any

from homeassistant.components.binary_sensor import BinarySensorEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import ATTRIBUTION, CONF_ALERT_LEVEL, DEFAULT_ALERT_LEVEL, DISEASES
from .coordinator import DengueConfigEntry, DengueCoordinator
from .sensor import province_device
from .surveillance import LEVELS


async def async_setup_entry(hass: HomeAssistant, entry: DengueConfigEntry, async_add_entities: AddEntitiesCallback) -> None:
    coordinator = entry.runtime_data
    threshold = entry.options.get(CONF_ALERT_LEVEL) or DEFAULT_ALERT_LEVEL
    async_add_entities(ProvinceAlert(coordinator, entry, p, threshold) for p in coordinator.provinces)


class ProvinceAlert(CoordinatorEntity[DengueCoordinator], BinarySensorEntity):
    _attr_has_entity_name = True
    _attr_attribution = ATTRIBUTION
    _attr_translation_key = "alert"

    def __init__(self, coordinator: DengueCoordinator, entry: DengueConfigEntry, province: str, threshold: str) -> None:
        super().__init__(coordinator)
        self._province = province
        self._threshold = threshold
        slug = province.lower().replace(" ", "_")
        self._attr_unique_id = f"{entry.entry_id}_{slug}_alert"
        self.entity_id = f"binary_sensor.mosquito_alert_{slug}"
        self._attr_device_info = province_device(entry, province)

    def _levels(self) -> dict[str, str]:
        data = self.coordinator.data or {}
        return {d: st.level for (p, d), st in data.items() if p == self._province}

    def _raised(self) -> list[str]:
        limit = LEVELS.index(self._threshold)
        return [d for d, lvl in self._levels().items() if LEVELS.index(lvl) >= limit]

    @property
    def available(self) -> bool:
        return bool(self._levels())

    @property
    def is_on(self) -> bool | None:
        return bool(self._raised()) if self._levels() else None

    @property
    def icon(self) -> str:
        return "mdi:alert-circle" if self.is_on else "mdi:shield-check-outline"

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        raised = self._raised()
        return {
            "province": self._province,
            "alert_level": self._threshold,
            "levels": self._levels(),
            "raised": raised,
            "raised_names": [DISEASES[d]["name"] for d in raised],
        }
