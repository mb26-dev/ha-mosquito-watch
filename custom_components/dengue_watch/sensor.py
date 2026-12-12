"""Sensors: one device per region, a level and case counts per disease."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import PERCENTAGE
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .breeding import OUTLOOK_LEVELS
from .const import DOMAIN, NAME
from .coordinator import DengueConfigEntry, DengueCoordinator, Key
from .local import LocalOutlookCoordinator
from .surveillance import LEVELS, SCHEMES, WINDOW_WEEKS, DengueStatus


def region_device(coordinator: DengueCoordinator, entry: DengueConfigEntry, region: str) -> DeviceInfo:
    p = coordinator.provider
    return DeviceInfo(
        identifiers={(DOMAIN, f"{entry.entry_id}_{coordinator.slug(region)}")},
        name=f"Mosquito Watch {coordinator.region_name(region)}",
        manufacturer=p.manufacturer,
        model=f"{NAME} · {p.model}",
        entry_type=DeviceEntryType.SERVICE,
        configuration_url=p.source_url,
    )


def _week_label(year: int, week: int) -> str:
    return f"{year}-W{week:02d}"


def _level_attrs(d: DengueStatus, c: DengueCoordinator, key: Key) -> dict[str, Any]:
    region, disease = key
    y, w = d.last_week
    p = c.provider
    attrs: dict[str, Any] = {
        "country": c.country,
        "region": region,
        "region_name": c.region_name(region),
        "region_local": c.region_local(region),
    }
    if c.country == "TH":  # the names of 0.1 - 0.3, used by the Tropical Weather Card and automations
        attrs["province"] = region
        attrs["province_th"] = c.region_local(region)
    if c.area:
        attrs["area"] = c.area
    info = c.info(key)
    attrs.update({
        "disease": disease,
        "disease_name": p.diseases[disease],
        "cases_last_4_weeks": int(d.cases_window),
        "expected_last_4_weeks": d.expected_window,
        "ratio": d.ratio,
        "trend": d.trend,
        "cases_this_year": int(d.cases_year),
        "cases_same_period_last_year": int(d.cases_year_last) if d.cases_year_last is not None else None,
        "latest_week": _week_label(y, w),
        "latest_week_start": SCHEMES[d.scheme].week_start(y, w).isoformat(),
        "week_system": d.scheme,
        "baseline": d.baseline,
        "baseline_years": d.baseline_years,
        "weeks": [_week_label(pt.year, pt.week) for pt in d.weeks],
        "weekly_cases": [None if pt.cases is None else round(pt.cases) for pt in d.weeks],
        "weekly_median": [pt.median for pt in d.weeks],
        "window_weeks": WINDOW_WEEKS,
        "fetched": c.fetched_at(key),
        "source": p.source_url,
        "source_name": p.source_name,
    })
    if info.get("nivel") is not None:  # InfoDengue's own alert colour, 1 green .. 4 red
        attrs["source_alert"] = info["nivel"]
    if info.get("rt") is not None:
        attrs["rt"] = round(float(info["rt"]), 2)
    if info.get("report_day"):
        attrs["report_day"] = info["report_day"]
        attrs["reported_" + ("today" if info.get("kind") == "daily" else "this_year")] = info.get("reported")
    return attrs


@dataclass(frozen=True, kw_only=True)
class DengueSensorDescription(SensorEntityDescription):
    value: Callable[[DengueStatus], Any]
    suffix: str
    attrs: Callable[[DengueStatus, DengueCoordinator, Key], dict[str, Any]] | None = None


SENSORS: tuple[DengueSensorDescription, ...] = (
    DengueSensorDescription(
        key="level",
        suffix="level",
        translation_key="level",
        device_class=SensorDeviceClass.ENUM,
        options=LEVELS,
        icon="mdi:virus-outline",
        value=lambda d: d.level,
        attrs=_level_attrs,
    ),
    DengueSensorDescription(
        key="cases_4_weeks",
        suffix="cases_last_4_weeks",
        translation_key="cases_4_weeks",
        native_unit_of_measurement="cases",
        state_class=SensorStateClass.MEASUREMENT,
        icon="mdi:account-alert-outline",
        value=lambda d: round(d.cases_window),
    ),
    DengueSensorDescription(
        key="cases_year",
        suffix="cases_this_year",
        translation_key="cases_year",
        native_unit_of_measurement="cases",
        state_class=SensorStateClass.MEASUREMENT,
        icon="mdi:calendar-text-outline",
        entity_registry_enabled_default=False,
        value=lambda d: round(d.cases_year),
    ),
)


async def async_setup_entry(hass: HomeAssistant, entry: DengueConfigEntry, async_add_entities: AddEntitiesCallback) -> None:
    coordinator = entry.runtime_data
    entities: list[SensorEntity] = [DengueSensor(coordinator, entry, key, desc) for key in coordinator.pairs for desc in SENSORS]
    if coordinator.local is not None:
        entities += [BreedingOutlookSensor(coordinator.local, entry), BreedingScoreSensor(coordinator.local, entry)]
    async_add_entities(entities)


class DengueSensor(CoordinatorEntity[DengueCoordinator], SensorEntity):
    _attr_has_entity_name = True
    entity_description: DengueSensorDescription

    def __init__(self, coordinator: DengueCoordinator, entry: DengueConfigEntry, key: Key, desc: DengueSensorDescription) -> None:
        super().__init__(coordinator)
        region, disease = key
        self._key = key
        self.entity_description = desc
        slug = coordinator.slug(region)
        # Thailand keeps the unique ids of 0.1 - 0.3 (built from the province name); other
        # countries use the region id, which never changes (e.g. the IBGE code in Brazil)
        uid_part = slug if coordinator.country == "TH" else f"{coordinator.country.lower()}_{region.lower()}"
        self._attr_unique_id = f"{entry.entry_id}_{uid_part}_{disease}_{desc.key}"
        self._attr_attribution = coordinator.provider.attribution
        self._attr_translation_placeholders = {"disease": coordinator.provider.diseases[disease]}
        # predictable ids such as sensor.dengue_krabi_level or sensor.malaria_phuket_cases_last_4_weeks
        self.entity_id = f"sensor.{disease}_{slug}_{desc.suffix}"
        self._attr_device_info = region_device(coordinator, entry, region)

    @property
    def _status(self) -> DengueStatus | None:
        return (self.coordinator.data or {}).get(self._key)

    @property
    def available(self) -> bool:
        return self._status is not None

    @property
    def native_value(self) -> Any:
        st = self._status
        # level is None while a source without published history collects its first weeks
        return self.entity_description.value(st) if st else None

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        st = self._status
        if not st or not self.entity_description.attrs:
            return None
        return self.entity_description.attrs(st, self.coordinator, self._key)


class _LocalSensor(CoordinatorEntity[LocalOutlookCoordinator], SensorEntity):
    """Breeding outlook from the home's own weather sensors."""

    _attr_has_entity_name = True

    def __init__(self, coordinator: LocalOutlookCoordinator, entry: DengueConfigEntry, key: str) -> None:
        super().__init__(coordinator)
        self._attr_unique_id = f"{entry.entry_id}_local_{key}"
        self._attr_translation_key = key
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, f"{entry.entry_id}_local")},
            name="Mosquito Watch Local",
            manufacturer="Mosquito Watch",
            model="Breeding outlook from local weather",
            entry_type=DeviceEntryType.SERVICE,
        )

    @property
    def _outlook(self):
        return (self.coordinator.data or {}).get("outlook")

    @property
    def available(self) -> bool:
        return super().available and self._outlook is not None


class BreedingOutlookSensor(_LocalSensor):
    _attr_device_class = SensorDeviceClass.ENUM
    _attr_options = OUTLOOK_LEVELS
    _attr_icon = "mdi:mosquito"

    def __init__(self, coordinator: LocalOutlookCoordinator, entry: DengueConfigEntry) -> None:
        super().__init__(coordinator, entry, "breeding_outlook")
        self.entity_id = "sensor.mosquito_breeding_outlook"

    @property
    def native_value(self) -> str | None:
        return self._outlook.level if self._outlook else None

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        data = self.coordinator.data or {}
        if not self._outlook:
            return None
        return {
            "score": self._outlook.score,
            "factors": self._outlook.factors,
            **{k: v for k, v in data.items() if k != "outlook"},
        }


class BreedingScoreSensor(_LocalSensor):
    _attr_native_unit_of_measurement = PERCENTAGE
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_icon = "mdi:mosquito"

    def __init__(self, coordinator: LocalOutlookCoordinator, entry: DengueConfigEntry) -> None:
        super().__init__(coordinator, entry, "breeding_score")
        self.entity_id = "sensor.mosquito_breeding_score"

    @property
    def native_value(self) -> int | None:
        return self._outlook.score if self._outlook else None
