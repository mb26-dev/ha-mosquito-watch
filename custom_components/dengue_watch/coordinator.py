"""Data coordinator: fetches every region / disease pair of one country and keeps a cache."""

from __future__ import annotations

import asyncio
import logging
from datetime import datetime, timedelta
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.event import async_track_time_interval
from homeassistant.helpers.storage import Store
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator
from homeassistant.util import dt as dt_util

from .const import (
    CACHE_VERSION,
    CONF_AREA,
    CONF_COUNTRY,
    CONF_DISEASES,
    CONF_PROVINCES,
    CONF_REGIONS,
    DOMAIN,
    EVENT_LEVEL_CHANGED,
    PROVINCES,
    UPDATE_INTERVAL,
)
from .population import per_100k, population, risk_level
from .providers import Provider, ProviderError, Region, provider_for
from .sources import cumulative_to_weekly, observations_to_weekly
from .surveillance import LEVELS, DengueStatus, evaluate, from_buddhist, is_dense, newest_week
from .world import CountryMonths, WorldStatus, evaluate_country, parse_gdo

_LOGGER = logging.getLogger(__name__)

type DengueConfigEntry = ConfigEntry["DengueCoordinator"]
Key = tuple[str, str]  # (region, disease)
OBS_DAYS = 6 * 366  # observed history kept for snapshot sources


def entry_country(entry: ConfigEntry) -> str:
    return entry.data.get(CONF_COUNTRY) or "TH"


def entry_area(entry: ConfigEntry) -> str | None:
    return entry.data.get(CONF_AREA)


def entry_regions(entry: ConfigEntry) -> list[str]:
    for source in (entry.options, entry.data):
        regions = source.get(CONF_REGIONS) or source.get(CONF_PROVINCES)
        if regions:
            return list(regions)
    return []


def entry_diseases(entry: ConfigEntry) -> list[str]:
    return list(entry.options.get(CONF_DISEASES) or entry.data.get(CONF_DISEASES) or ["dengue"])


class DengueCoordinator(DataUpdateCoordinator[dict[Key, DengueStatus]]):
    """Holds one DengueStatus per (region, disease).

    Series sources (Thailand, Brazil) need one request per pair, a few seconds each, so a
    round runs in the background with a pause between requests and publishes every result as
    it arrives. Snapshot sources (Malaysia, United States) answer for all regions at once.
    Everything is cached on disk, so a restart shows the last values at once.
    """

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        super().__init__(hass, _LOGGER, config_entry=entry, name=DOMAIN)
        self.country = entry_country(entry)
        self.area = entry_area(entry)
        self.provider: Provider = provider_for(self.country, async_get_clientsession(hass), self.area)
        self.regions = entry_regions(entry)
        self.diseases = [d for d in entry_diseases(entry) if d in self.provider.diseases]
        self.region_info: dict[str, Region] = {}
        self._store: Store[dict[str, Any]] = Store(hass, CACHE_VERSION, f"{DOMAIN}.{entry.entry_id}")
        self._series: dict[Key, dict[int, dict[int, float]]] = {}
        self._obs: dict[Key, dict[str, float]] = {}
        self._info: dict[Key, dict] = {}
        self._fetched: dict[Key, str] = {}
        self._mesh: dict[str, str] | None = None
        self._task: asyncio.Task | None = None
        self.last_errors: dict[Key, str] = {}
        self.local = None  # LocalOutlookCoordinator when a rain sensor is chosen
        self._levels: dict[Key, str | None] = {}  # last level seen per pair, kept across restarts
        self.world: dict[str, CountryMonths] = {}  # world source: every country, also for the trip check
        self._world_text: str | None = None
        self._world_fetched: str | None = None
        self.failing_since: str | None = None  # first failed round after the last good one
        self.trip: dict[str, Any] = {"country": None, "date": None}  # travel check (world source)
        self.data = {}

    @property
    def pairs(self) -> list[Key]:
        return [(r, d) for r in self.regions for d in self.diseases]

    @property
    def snapshot_pairs(self) -> list[Key]:
        return [k for k in self.pairs if not self.provider.is_series(k[1])]

    @property
    def series_pairs(self) -> list[Key]:
        return [k for k in self.pairs if self.provider.is_series(k[1])]

    def population(self, region: str) -> int | None:
        """Inhabitants of a region: bundled, or sent by the source (InfoDengue, Brazil)."""
        for disease in self.diseases:
            pop = (self._info.get((region, disease)) or {}).get("pop")
            try:
                if pop is not None and float(pop) > 0:
                    return int(float(pop))
            except (TypeError, ValueError):
                pass
        return population(self.country, region)

    def risk(self, key: Key) -> tuple[float | None, str | None]:
        """(cases per 100,000 in the window, fixed risk level) of a pair."""
        status = self.data.get(key)
        if status is None or status.level is None and not status.cases_window:
            return None, None
        rate = per_100k(status.cases_window, self.population(key[0]))
        return rate, risk_level(rate)

    def region_name(self, region: str) -> str:
        info = self.region_info.get(region)
        return info.name if info else region

    def region_local(self, region: str) -> str | None:
        info = self.region_info.get(region)
        return info.local if info else None

    def slug(self, region: str) -> str:
        return self.provider.slug(region, self.region_name(region))

    async def async_load(self) -> None:
        """Region names and the cache; no network for the bundled countries."""
        stored_names = {**(self.config_entry.data.get("names") or {}), **(self.config_entry.options.get("names") or {})}
        if self.country == "BR":
            self.region_info = {r: Region(r, stored_names.get(r, r)) for r in self.regions}
        else:
            all_regions = await self.provider.async_regions()
            self.region_info = {r: all_regions.get(r, Region(r, r)) for r in self.regions}

        cached = await self._store.async_load() or {}
        self.failing_since = cached.get("failing_since")
        if self.provider.monthly and cached.get("world_text"):
            self._world_text = cached["world_text"]
            self._world_fetched = cached.get("world_fetched")
            try:
                self.world = await self.hass.async_add_executor_job(parse_gdo, self._world_text)
            except ValueError:
                self.world = {}
        if cached.get("clusters") is not None and hasattr(self.provider, "clusters"):
            self.provider.clusters = cached["clusters"]
            self.provider.clusters_fetched = cached.get("clusters_fetched")
        if cached.get("mesh") and hasattr(self.provider, "set_mesh"):
            self._mesh = cached["mesh"]
            self.provider.set_mesh(self._mesh)
        for item in cached.get("items", []):
            region = item.get("region") or item.get("province")
            key = (region, item["disease"])
            if key not in self.pairs:
                continue
            if item.get("series"):
                series = {int(y): {int(w): v for w, v in weeks.items()} for y, weeks in item["series"].items()}
                self._series[key] = from_buddhist(series)  # caches before 0.4 kept Buddhist Era years
            if item.get("obs"):
                self._obs[key] = dict(item["obs"])
            if item.get("info"):
                self._info[key] = item["info"]
            if item.get("fetched"):
                self._fetched[key] = item["fetched"]
            if item.get("level"):
                self._levels[key] = item["level"]
        self._rebuild_observed()
        self._evaluate_all()
        # pairs without a stored level (first start, older cache): take the current one silently
        for key, status in self.data.items():
            self._levels.setdefault(key, status.level)

    def _rebuild_observed(self) -> None:
        if not self.provider.snapshot:
            return
        to_weekly = cumulative_to_weekly if self.provider.snapshot_kind == "cumulative" else observations_to_weekly
        for key, obs in self._obs.items():
            if not self.provider.is_series(key[1]):
                self._series[key] = to_weekly(obs, self.provider.scheme)

    def world_status(self, iso3: str) -> WorldStatus | None:
        country = self.world.get(iso3)
        return evaluate_country(country, dt_util.now().date()) if country else None

    def _evaluate_all(self) -> None:
        today = dt_util.now().date()
        scheme = self.provider.scheme
        if self.provider.monthly:
            self.data = {(r, d): evaluate_country(self.world[r], today) for r, d in self.pairs if r in self.world}
            return
        if self.provider.observed:
            self.data = {key: evaluate(s, today, scheme=scheme, observed=True) for key, s in self._series.items()}
            for key, status in self.data.items():
                # the source's own running total of the year beats the few weeks seen so far
                total = (self._info.get(key) or {}).get("year_total")
                if total and total.get("year") == today.year:
                    status.cases_year = max(status.cases_year, total["cases"])
            return
        if self.provider.snapshot:
            # diseases offered as series (West Nile in the US) have a published history
            self.data = {key: evaluate(s, today, scheme=scheme, observed=not self.provider.is_series(key[1]))
                         for key, s in self._series.items()}
            if self.provider.snapshot_kind == "cumulative":
                # the source reports the running year total: that is the year so far, even before
                # the integration has seen two reports
                for key, status in self.data.items():
                    obs = self._obs.get(key) or {}
                    latest = max(obs) if obs else None
                    if latest and latest[:4] == str(today.year):
                        status.cases_year = obs[latest]
            return
        # the newest reported week of the dense series (usually dengue) is the export date;
        # sparse series use it too, so a week without cases counts as 0 instead of lagging
        dense = [newest_week(s, today, scheme) for s in self._series.values() if is_dense(s, today, scheme)]
        ref = max(dense) if dense else None
        self.data = {
            key: evaluate(series, today, None if is_dense(series, today, scheme) else ref, scheme)
            for key, series in self._series.items()
        }

    def fetched_at(self, key: Key) -> str | None:
        if self.provider.monthly:
            return self._world_fetched
        return self._fetched.get(key)

    def info(self, key: Key) -> dict:
        return self._info.get(key) or {}

    def _stale(self, key: Key) -> bool:
        ts = self.fetched_at(key)
        if not ts:
            return True
        when = dt_util.parse_datetime(ts)
        return when is None or dt_util.utcnow() - when > UPDATE_INTERVAL - timedelta(minutes=10)

    @callback
    def async_start(self) -> None:
        entry = self.config_entry
        entry.async_on_unload(async_track_time_interval(self.hass, self._tick, UPDATE_INTERVAL))
        self._schedule(only_stale=True)

    @callback
    def _tick(self, _now: datetime) -> None:
        self._schedule(only_stale=False)

    @callback
    def _schedule(self, only_stale: bool) -> None:
        if self._task and not self._task.done():
            return
        self._task = self.config_entry.async_create_background_task(
            self.hass, self._refresh_round(only_stale), f"{DOMAIN} refresh"
        )

    async def async_refresh_now(self) -> None:
        self._schedule(only_stale=False)

    async def _refresh_round(self, only_stale: bool) -> None:
        if self.provider.monthly:
            await self._refresh_world(only_stale)
        elif self.provider.snapshot:
            if self.snapshot_pairs:
                await self._refresh_snapshot(only_stale)
            if self.series_pairs:
                await self._refresh_series(only_stale)
        else:
            await self._refresh_series(only_stale)
        self._check_health()
        await self._save()

    @callback
    def _check_health(self) -> None:
        """A repair issue when the source has failed for every pair for more than 3 days."""
        from homeassistant.helpers import issue_registry as ir  # noqa: PLC0415

        issue_id = f"source_down_{self.config_entry.entry_id}"
        all_failed = bool(self.pairs) and all(k in self.last_errors for k in self.pairs)
        if not all_failed:
            if self.failing_since:
                self.failing_since = None
                ir.async_delete_issue(self.hass, DOMAIN, issue_id)
            return
        now = dt_util.utcnow()
        if not self.failing_since:
            self.failing_since = now.isoformat()
        since = dt_util.parse_datetime(self.failing_since) or now
        if now - since > timedelta(days=3):
            ir.async_create_issue(
                self.hass, DOMAIN, issue_id, is_fixable=False, severity=ir.IssueSeverity.WARNING,
                translation_key="source_down", learn_more_url=self.provider.source_url,
                translation_placeholders={"source": self.provider.source_name, "entry": self.config_entry.title,
                                          "since": since.date().isoformat(),
                                          "error": next(iter(self.last_errors.values()), "")},
            )

    async def _refresh_world(self, only_stale: bool) -> None:
        if only_stale and self.world and not any(self._stale(k) for k in self.pairs):
            return
        try:
            text, world = await self.provider.async_world()
        except ProviderError as err:
            for key in self.pairs:
                self.last_errors[key] = str(err)
            _LOGGER.warning("Global Dengue Observatory failed: %s", err)
            return
        self.world, self._world_text = world, text
        self._world_fetched = dt_util.utcnow().isoformat()
        for key in self.pairs:
            self.last_errors.pop(key, None)
            if key[0] not in world:
                self.last_errors[key] = "country not in the observatory file"
        self._publish()

    def _since(self, key: Key) -> tuple[int, int] | None:
        """Incremental download for sources that allow it: the last 10 weeks when a full history is cached."""
        if self.country != "BR":
            return None
        series = self._series.get(key)
        if not series or len(series) < 6:
            return None
        year = max(series)
        week = max(series[year]) if series[year] else 1
        return self.provider.scheme.shift(year, week, -10)

    async def _refresh_series(self, only_stale: bool) -> None:
        todo = [k for k in self.series_pairs if not only_stale or self._stale(k)]
        for i, (region, disease) in enumerate(todo):
            if i:
                await asyncio.sleep(self.provider.request_gap)
            key = (region, disease)
            since = self._since(key)
            try:
                series, info = await self.provider.async_series(region, disease, since)
            except ProviderError as err:
                self.last_errors[key] = str(err)
                _LOGGER.warning("%s %s / %s failed: %s", self.country, self.region_name(region), disease, err)
                continue
            self.last_errors.pop(key, None)
            if (since or self.provider.merge_series) and key in self._series:
                merged = {y: dict(w) for y, w in self._series[key].items()}
                for y, weeks in series.items():
                    merged.setdefault(y, {}).update(weeks)
                series = merged
            self._series[key] = series
            if info:
                self._info[key] = info
            self._fetched[key] = dt_util.utcnow().isoformat()
            self._publish()

    async def _refresh_snapshot(self, only_stale: bool) -> None:
        if only_stale and not any(self._stale(k) for k in self.snapshot_pairs):
            return
        try:
            snap = await self.provider.async_snapshot()
        except ProviderError as err:
            for key in self.snapshot_pairs:
                self.last_errors[key] = str(err)
            _LOGGER.warning("%s snapshot failed: %s", self.country, err)
            return
        now = dt_util.utcnow().isoformat()
        oldest = (dt_util.now().date() - timedelta(days=OBS_DAYS)).isoformat()
        for key in self.snapshot_pairs:
            if key not in snap.values:
                continue
            obs = self._obs.setdefault(key, {})
            obs[snap.day] = snap.values[key]
            for day in [d for d in obs if d < oldest]:
                del obs[day]
            self._info[key] = {"report_day": snap.day, "reported": snap.values[key], "kind": snap.kind}
            self._fetched[key] = now
            self.last_errors.pop(key, None)
        self._rebuild_observed()
        self._publish()

    @callback
    def _publish(self) -> None:
        self._evaluate_all()
        self._announce_changes()
        self.async_set_updated_data(self.data)
        # keep every finished request, so a restart in the middle of a round loses nothing
        self._store.async_delay_save(self._cache_data, 5)

    async def async_outlines(self) -> dict[str, Any]:
        outlines = await self.provider.async_outlines(self.regions)
        mesh = getattr(self.provider, "_mesh", None)
        if mesh and mesh is not self._mesh:
            self._mesh = mesh
            self._store.async_delay_save(self._cache_data, 5)
        return outlines

    @callback
    def _announce_changes(self) -> None:
        """Fire dengue_watch_level_changed for every pair whose level moved since the last request."""
        for key, status in self.data.items():
            old = self._levels.get(key)
            self._levels[key] = status.level
            if old is None or status.level is None or old == status.level:
                continue
            region, disease = key
            rising = LEVELS.index(status.level) > LEVELS.index(old)
            rate, risk = self.risk(key)
            payload = {
                "country": self.country,
                "region": region,
                "region_name": self.region_name(region),
                "disease": disease,
                "disease_name": self.provider.diseases[disease],
                "from_level": old,
                "to_level": status.level,
                "rising": rising,
                "cases_last_4_weeks": int(status.cases_window),
                "expected_last_4_weeks": status.expected_window,
                "ratio": status.ratio,
                "cases_per_100k": rate,
                "risk_level": risk,
                "period": "month" if self.provider.monthly else "4_weeks",
                "entity_id": f"sensor.{disease}_{self.slug(region)}_level",
            }
            if self.country == "TH":
                payload["province"] = region
                payload["province_th"] = PROVINCES.get(region)
            self.hass.bus.async_fire(EVENT_LEVEL_CHANGED, payload)
            _LOGGER.info("%s %s: level %s -> %s", self.region_name(region), disease, old, status.level)

    @callback
    def _cache_data(self) -> dict:
        items = []
        for key in set(self._series) | set(self._obs):
            region, disease = key
            item: dict[str, Any] = {"region": region, "disease": disease, "fetched": self._fetched.get(key),
                                    "level": self._levels.get(key), "info": self._info.get(key)}
            if not self.provider.is_series(disease):
                item["obs"] = self._obs.get(key, {})
            else:
                item["series"] = {str(y): {str(w): v for w, v in weeks.items()} for y, weeks in self._series[key].items()}
            items.append(item)
        data: dict[str, Any] = {"items": items, "failing_since": self.failing_since}
        if self._mesh:
            data["mesh"] = self._mesh
        if self._world_text:
            data["world_text"] = self._world_text
            data["world_fetched"] = self._world_fetched
        clusters = getattr(self.provider, "clusters", None)
        if clusters is not None:
            data["clusters"] = clusters
            data["clusters_fetched"] = getattr(self.provider, "clusters_fetched", None)
        return data

    async def _save(self) -> None:
        await self._store.async_save(self._cache_data())

    async def _async_update_data(self) -> dict[Key, DengueStatus]:
        # manual "update entity" requests: start a round, return what we have
        self._schedule(only_stale=False)
        return self.data
