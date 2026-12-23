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
from .world import ISO3, WorldStatus, profile, season_class

SEASONS = ["off_season", "in_season", "peak_season"]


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


def _month_label(year: int, month: int) -> str:
    return f"{year}-{month:02d}"


def _world_attrs(d: WorldStatus) -> dict[str, Any]:
    """Monthly numbers of the observatory: the 'weeks' of the other sources are months here."""
    y, m = d.last_week
    return {
        "cases_last_month": int(d.cases_window),
        "expected_last_month": d.expected_window,
        "latest_month": _month_label(y, m),
        "latest_week": _month_label(y, m),
        "latest_week_start": f"{y}-{m:02d}-01",
        "week_system": "month",
        "weeks": [_month_label(pt.year, pt.week) for pt in d.weeks],
        "estimated": d.estimated,
        "report_source": d.source,
        "last_reported_month": _month_label(*d.last_reported) if d.last_reported else None,
        "season": d.season,
        "season_month": d.season_month,
        "season_cases": int(d.season_cases) if d.season_cases is not None else None,
        "season_expected": round(d.season_expected) if d.season_expected is not None else None,
        "season_share_typical": d.season_share_typical,
        "predicted_season_total": round(d.predicted_season) if d.predicted_season is not None else None,
    }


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
    rate, risk = c.risk(key)  # cases per 100,000 in the window against a fixed scale
    attrs.update({
        "disease": disease,
        "disease_name": p.diseases[disease],
        "cases_last_4_weeks": int(d.cases_window),
        "expected_last_4_weeks": d.expected_window,
        "ratio": d.ratio,
        "population": c.population(region),
        "cases_per_100k": rate,
        "risk_level": risk,
        "trend": d.trend,
        "cases_this_year": int(d.cases_year),
        "cases_same_period_last_year": int(d.cases_year_last) if d.cases_year_last is not None else None,
        "latest_week": _week_label(y, w),
        "latest_week_start": SCHEMES[d.scheme].week_start(y, w).isoformat() if d.scheme in SCHEMES else None,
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
    if info.get("running_week"):  # Singapore: the week that is still running
        attrs["running_week"] = _week_label(info["running_week"]["year"], info["running_week"]["week"])
        attrs["running_week_cases"] = info["running_week"]["cases"]
    if isinstance(d, WorldStatus):
        attrs.update(_world_attrs(d))
        attrs["country_code"] = ISO3.get(region, ("", ""))[0]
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


MONTHLY_SENSORS: tuple[DengueSensorDescription, ...] = (
    SENSORS[0],
    DengueSensorDescription(
        key="cases_month",
        suffix="cases_last_month",
        translation_key="cases_month",
        native_unit_of_measurement="cases",
        state_class=SensorStateClass.MEASUREMENT,
        icon="mdi:account-alert-outline",
        value=lambda d: round(d.cases_window),
    ),
    SENSORS[2],
)


async def async_setup_entry(hass: HomeAssistant, entry: DengueConfigEntry, async_add_entities: AddEntitiesCallback) -> None:
    coordinator = entry.runtime_data
    descs = MONTHLY_SENSORS if coordinator.provider.monthly else SENSORS
    entities: list[SensorEntity] = [DengueSensor(coordinator, entry, key, desc) for key in coordinator.pairs for desc in descs]
    if coordinator.country == "SG":
        entities.append(ClusterSensor(coordinator, entry))
    if coordinator.provider.monthly:
        entities.append(TripSensor(coordinator, entry))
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


class ClusterSensor(CoordinatorEntity[DengueCoordinator], SensorEntity):
    """Singapore: active dengue clusters, the cases in them and the nearest one to home."""

    _attr_has_entity_name = True
    _attr_translation_key = "clusters"
    _attr_icon = "mdi:map-marker-radius-outline"
    _attr_native_unit_of_measurement = "clusters"
    _attr_state_class = SensorStateClass.MEASUREMENT

    def __init__(self, coordinator: DengueCoordinator, entry: DengueConfigEntry) -> None:
        super().__init__(coordinator)
        self._attr_unique_id = f"{entry.entry_id}_sg_clusters"
        self._attr_attribution = coordinator.provider.attribution
        self.entity_id = "sensor.dengue_singapore_clusters"
        self._attr_device_info = region_device(coordinator, entry, "singapore")

    @property
    def _clusters(self) -> list[dict] | None:
        return getattr(self.coordinator.provider, "clusters", None)

    @property
    def available(self) -> bool:
        return self._clusters is not None

    @property
    def native_value(self) -> int | None:
        return len(self._clusters) if self._clusters is not None else None

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        clusters = self._clusters
        if clusters is None:
            return None
        from . import geo  # noqa: PLC0415

        home = (self.hass.config.longitude, self.hass.config.latitude)
        nearest, nearest_km = None, None
        for c in clusters:
            d = geo.distance(c["outline"], home)
            if nearest_km is None or d < nearest_km:
                nearest, nearest_km = c, d
        return {
            "country": "SG",
            "cases_in_clusters": sum(c["cases"] for c in clusters),
            "nearest_cluster": nearest["locality"] if nearest else None,
            "nearest_cluster_cases": nearest["cases"] if nearest else None,
            "nearest_cluster_km": round(nearest_km, 1) if nearest_km is not None and nearest_km < 1e6 else None,
            "dengue_clusters": [{k: c[k] for k in ("locality", "cases", "updated", "outline")} for c in
                                sorted(clusters, key=lambda c: -c["cases"])],
            "fetched": getattr(self.coordinator.provider, "clusters_fetched", None),
        }


class TripSensor(CoordinatorEntity[DengueCoordinator], SensorEntity):
    """Travel check: the season of the trip month at the destination and the situation there now."""

    _attr_has_entity_name = True
    _attr_translation_key = "trip"
    _attr_device_class = SensorDeviceClass.ENUM
    _attr_options = SEASONS
    _attr_icon = "mdi:airplane-marker"

    def __init__(self, coordinator: DengueCoordinator, entry: DengueConfigEntry) -> None:
        super().__init__(coordinator)
        self._attr_unique_id = f"{entry.entry_id}_trip"
        self._attr_attribution = coordinator.provider.attribution
        self.entity_id = "sensor.mosquito_trip_check"
        self._attr_device_info = trip_device(entry)

    def _trip(self) -> tuple[str | None, Any]:
        trip = self.coordinator.trip
        return trip.get("country"), trip.get("date")

    def _month(self) -> int:
        from homeassistant.util import dt as dt_util  # noqa: PLC0415

        _, when = self._trip()
        return (when or dt_util.now().date()).month

    @property
    def available(self) -> bool:
        iso3, _ = self._trip()
        return bool(iso3) and iso3 in self.coordinator.world

    @property
    def native_value(self) -> str | None:
        iso3, _ = self._trip()
        country = self.coordinator.world.get(iso3 or "")
        return season_class(country, self._month()) if country else None

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        iso3, when = self._trip()
        country = self.coordinator.world.get(iso3 or "")
        if not country:
            return None
        month = self._month()
        prof = profile(country)
        now = self.coordinator.world_status(country.iso3)
        peak = [m for m in range(1, 13) if season_class(country, m) == "peak_season"]
        typical = prof.get(month, {})
        attrs: dict[str, Any] = {
            "destination": country.name,
            "destination_code": country.iso3,
            "destination_iso2": country.iso2,
            "travel_date": when.isoformat() if when else None,
            "travel_month": month,
            "typical_cases_travel_month": round(typical["avg"]) if typical.get("avg") is not None else None,
            "typical_share_travel_month": typical.get("share"),
            "typical_cases_by_month": {m: round(v["avg"]) for m, v in sorted(prof.items()) if v.get("avg") is not None},
            "peak_months": peak,
            "source": self.coordinator.provider.source_url,
        }
        if now:
            attrs.update({
                "current_level": now.level,
                "current_ratio": now.ratio,
                "current_month": _month_label(*now.last_week),
                "current_cases": int(now.cases_window),
                "current_expected": now.expected_window,
                "current_estimated": now.estimated,
                "current_trend": now.trend,
            })
        return attrs


def trip_device(entry: DengueConfigEntry) -> DeviceInfo:
    return DeviceInfo(
        identifiers={(DOMAIN, f"{entry.entry_id}_trip")},
        name="Mosquito Watch Trip",
        manufacturer="Global Dengue Observatory (LSHTM)",
        model=f"{NAME} · travel check",
        entry_type=DeviceEntryType.SERVICE,
        configuration_url="https://globaldengueobservatory.org",
    )
