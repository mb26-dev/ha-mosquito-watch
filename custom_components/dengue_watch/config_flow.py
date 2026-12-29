"""Config and options flow for Mosquito Watch."""

from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant.config_entries import ConfigEntry, ConfigFlow, ConfigFlowResult, OptionsFlow
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import selector
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.util import dt as dt_util

from . import geo
from .const import (
    CONF_ALERT_LEVEL,
    CONF_AREA,
    CONF_COUNTRY,
    CONF_DISEASES,
    CONF_HUMIDITY_ENTITY,
    CONF_RAIN_ENTITY,
    CONF_REGIONS,
    CONF_TEMPERATURE_ENTITY,
    DEFAULT_ALERT_LEVEL,
    DOMAIN,
    MAX_NEARBY,
    NEARBY_KM_BY_COUNTRY,
)
from .coordinator import entry_area, entry_country, entry_diseases, entry_regions
from .providers import BRAZIL_STATES, PROVIDERS, Provider, ProviderError, Region, RelayProvider, provider_for
from .world import ISO3, WORLD_GROUPS

CONF_GROUPS = "groups"
WORLD_GROUP_KEYS = ["near_home", *WORLD_GROUPS, "all"]

COUNTRY_LABELS = {
    "TH": "Thailand · DDC Report 506 · 77 provinces · dengue, malaria, chikungunya, Zika",
    "BR": "Brazil · InfoDengue · every municipality · dengue, chikungunya, Zika",
    "MY": "Malaysia · iDengue (MOH) · 15 states · dengue",
    "SG": "Singapore · NEA · weekly cases and dengue clusters · dengue",
    "US": "United States & territories · CDC · locally acquired dengue, West Nile virus",
    "MX": "Mexico · Secretaría de Salud open data (via relay) · 32 states · dengue",
    "XW": "World · Global Dengue Observatory · 85 countries, monthly · dengue · travel check",
}
# detailed sources first; Singapore before Malaysia, its neighbour within 40 km
DETAILED = ["SG", "TH", "MY", "BR", "US", "MX"]


def detect_country(hass: HomeAssistant) -> str:
    """The source for the home location: a detailed country within 40 km of one of its regions,
    else the world source when the home is in one of its countries, else the nearest detailed
    country within 300 km, else the world source."""
    home = (hass.config.longitude, hass.config.latitude)
    for country in DETAILED:
        if any(geo.distance(text, home) < 40 for text in geo.load_country(country).values()):
            return country
    # the observatory countries only: "w:" outlines are grey background land without data
    if any(geo.contains(text, home) for key, text in geo.load_country("XW").items() if not key.startswith("w:")):
        return "XW"
    best, best_km = None, 300.0
    for country in DETAILED:
        for text in geo.load_country(country).values():
            c = geo.centroid(text)
            if c and (d := geo.km(home, c)) < best_km:
                best, best_km = country, d
    return best or "XW"


def detect_state(hass: HomeAssistant) -> str:
    home = (hass.config.longitude, hass.config.latitude)
    states = geo.load_country("BR")
    for uf, text in states.items():
        if geo.distance(text, home) < 20:
            return uf
    near = min(states, key=lambda uf: geo.km(home, geo.centroid(states[uf]) or (0, 0)))
    return near if near in BRAZIL_STATES else "SP"


def nearby(hass: HomeAssistant, country: str, regions: dict[str, Region], outlines: dict[str, str] | None = None) -> list[str]:
    """Regions around the home location: the one with the home in it (or the nearest) and its neighbours."""
    home = (hass.config.longitude, hass.config.latitude)
    placed = [(geo.km(home, (r.lon, r.lat)), rid) for rid, r in regions.items() if r.lon is not None]
    if not placed:
        return list(regions)[:1]
    placed.sort()
    first_km, first = placed[0]
    outlines = outlines if outlines is not None else geo.load_country(country)
    dist = sorted((geo.distance(outlines[rid], home), rid) for rid in regions if rid in outlines)
    if dist and dist[0][0] < 40:
        first_km, first = 0.0, dist[0][1]
    if country == "TH" and first_km > 150:
        return ["Bangkok"]
    radius = NEARBY_KM_BY_COUNTRY.get(country, 100)
    center = (regions[first].lon, regions[first].lat)
    near = sorted((geo.km(center, (r.lon, r.lat)), rid) for rid, r in regions.items() if r.lon is not None)
    picked = [rid for d, rid in near if d <= radius][:MAX_NEARBY]
    return picked or [first]


def add_groups(current: list[str], groups: list[str], near_home: list[str]) -> list[str]:
    """The current world countries plus the members of the picked groups, in that order, no duplicates."""
    picked = list(current)
    for group in groups:
        if group == "near_home":
            members = near_home
        elif group == "all":
            members = list(ISO3)
        else:
            members = WORLD_GROUPS.get(group, [])
        picked += [c for c in members if c not in picked]
    return picked


def _groups_schema(default: list[str]) -> vol.Schema:
    return vol.Schema({vol.Optional(CONF_GROUPS, default=default): selector.SelectSelector(
        selector.SelectSelectorConfig(options=WORLD_GROUP_KEYS, multiple=True, translation_key=CONF_GROUPS,
                                      mode=selector.SelectSelectorMode.LIST))})


def _region_label(country: str, r: Region) -> str:
    return f"{r.name} · {r.local}" if r.local else r.name


def _regions_schema(provider: Provider, regions: dict[str, Region], chosen: list[str], diseases: list[str]) -> dict:
    reg_opts = [selector.SelectOptionDict(value=rid, label=_region_label(provider.country, r))
                for rid, r in sorted(regions.items(), key=lambda kv: kv[1].name)]
    dis_opts = [selector.SelectOptionDict(value=k, label=v) for k, v in provider.diseases.items()]
    return {
        vol.Required(CONF_REGIONS, default=[c for c in chosen if c in regions]): selector.SelectSelector(
            selector.SelectSelectorConfig(options=reg_opts, multiple=True, mode=selector.SelectSelectorMode.DROPDOWN)),
        vol.Required(CONF_DISEASES, default=[d for d in diseases if d in provider.diseases] or list(provider.diseases)):
            selector.SelectSelector(selector.SelectSelectorConfig(options=dis_opts, multiple=True,
                                                                  mode=selector.SelectSelectorMode.LIST)),
    }


async def _probe(provider: Provider, region: str) -> bool:
    """One small request to know that the source answers."""
    try:
        if provider.monthly:
            return bool((await provider.async_world())[1])
        if isinstance(provider, RelayProvider):
            # an old relay file still sets the entry up; the repair issue tells when it stays old
            return bool(await provider.async_relay("dengue", check_fresh=False))
        if provider.snapshot:
            try:
                return bool((await provider.async_snapshot()).values)
            except ProviderError:
                if not provider.series_diseases:
                    raise
                # the other source of the country (NNDSS West Nile in the US) is enough to set it up
                disease = sorted(provider.series_diseases)[0]
                return bool((await provider.async_series(region, disease))[0])
        since = None
        if provider.country == "BR":
            year, week = provider.scheme.epi_week(dt_util.now().date())
            since = provider.scheme.shift(year, week, -4)
        series, _ = await provider.async_series(region, "dengue", since)
        return bool(series) or provider.country == "TH"
    except ProviderError:
        return False


def _check(user_input: dict[str, Any]) -> dict[str, str]:
    if not user_input.get(CONF_REGIONS):
        return {CONF_REGIONS: "no_region"}
    if not user_input.get(CONF_DISEASES):
        return {CONF_DISEASES: "no_disease"}
    return {}


class MosquitoWatchConfigFlow(ConfigFlow, domain=DOMAIN):
    VERSION = 3

    def __init__(self) -> None:
        self._country = "TH"
        self._area: str | None = None
        self._provider: Provider | None = None
        self._regions: dict[str, Region] = {}
        self._groups: list[str] | None = None

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        if user_input is not None:
            self._country = user_input[CONF_COUNTRY]
            if self._country == "BR":
                return await self.async_step_state()
            if self._country == "XW":
                return await self.async_step_groups()
            return await self.async_step_regions()
        options = [selector.SelectOptionDict(value=c, label=COUNTRY_LABELS[c]) for c in ["TH", "BR", "MY", "SG", "US", "MX", "XW"]]
        default = await self.hass.async_add_executor_job(detect_country, self.hass)
        schema = vol.Schema({vol.Required(CONF_COUNTRY, default=default): selector.SelectSelector(
            selector.SelectSelectorConfig(options=options, mode=selector.SelectSelectorMode.LIST))})
        return self.async_show_form(step_id="user", data_schema=schema)

    async def async_step_state(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        if user_input is not None:
            self._area = user_input[CONF_AREA]
            return await self.async_step_regions()
        options = [selector.SelectOptionDict(value=uf, label=f"{name} ({uf})") for uf, name in BRAZIL_STATES.items()]
        default = await self.hass.async_add_executor_job(detect_state, self.hass)
        schema = vol.Schema({vol.Required(CONF_AREA, default=default): selector.SelectSelector(
            selector.SelectSelectorConfig(options=options, mode=selector.SelectSelectorMode.DROPDOWN))})
        return self.async_show_form(step_id="state", data_schema=schema)

    async def async_step_groups(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """World source: quick selection of countries before the full list."""
        if user_input is not None:
            self._groups = list(user_input.get(CONF_GROUPS) or [])
            return await self.async_step_regions()
        schema = vol.Schema({vol.Required(CONF_GROUPS, default=["near_home", "united_states"]): selector.SelectSelector(
            selector.SelectSelectorConfig(options=WORLD_GROUP_KEYS, multiple=True, translation_key=CONF_GROUPS,
                                          mode=selector.SelectSelectorMode.LIST))})
        return self.async_show_form(step_id="groups", data_schema=schema)

    async def async_step_regions(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        if self._provider is None:
            self._provider = provider_for(self._country, async_get_clientsession(self.hass), self._area)
            try:
                self._regions = await self._provider.async_regions()
            except ProviderError:
                return self.async_abort(reason="cannot_connect")
        provider = self._provider
        if user_input is not None:
            errors = _check(user_input)
            if not errors and not await _probe(provider, user_input[CONF_REGIONS][0]):
                errors = {"base": "cannot_connect"}
            if not errors:
                regions, diseases = user_input[CONF_REGIONS], user_input[CONF_DISEASES]
                if self._country == "TH":
                    uid = "_".join(sorted(p.lower().replace(" ", "_") for p in regions))
                else:
                    uid = f"{self._country.lower()}_{self._area or ''}_" + "_".join(sorted(regions))
                await self.async_set_unique_id(uid)
                self._abort_if_unique_id_configured()
                names = [self._regions[r].name for r in regions]
                title = names[0] if len(names) == 1 else f"{names[0]} + {len(names) - 1}"
                data: dict[str, Any] = {CONF_COUNTRY: self._country, CONF_REGIONS: regions, CONF_DISEASES: diseases}
                if self._area:
                    data[CONF_AREA] = self._area
                    data["names"] = {r: self._regions[r].name for r in regions}
                return self.async_create_entry(title=f"Mosquito Watch {title}", data=data)
            chosen, diseases = user_input.get(CONF_REGIONS, []), user_input.get(CONF_DISEASES, [])
        else:
            outlines = getattr(provider, "_mesh", None) if self._country == "BR" else None
            chosen = await self.hass.async_add_executor_job(nearby, self.hass, self._country, self._regions, outlines)
            if self._country == "XW":
                groups = self._groups if self._groups is not None else ["near_home", "united_states"]
                chosen = add_groups([], groups, chosen) or chosen
            diseases = list(provider.diseases)
        return self.async_show_form(
            step_id="regions",
            data_schema=vol.Schema(_regions_schema(provider, self._regions, chosen, diseases)),
            errors=errors,
            description_placeholders={"country": provider.title, "source": provider.source_name,
                                      "regions": provider.region_word + "s"},
        )

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        return MosquitoWatchOptionsFlow()


class MosquitoWatchOptionsFlow(OptionsFlow):
    def __init__(self) -> None:
        self._regions: dict[str, Region] | None = None
        self._groups: list[str] | None = None

    async def async_step_groups(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """World entries: add groups of countries to the current selection before the full list."""
        if user_input is not None:
            self._groups = list(user_input.get(CONF_GROUPS) or [])
            return await self.async_step_init()
        return self.async_show_form(step_id="groups", data_schema=_groups_schema([]))

    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        entry = self.config_entry
        country = entry_country(entry)
        if country == "XW" and self._groups is None and user_input is None:
            return await self.async_step_groups()
        provider = provider_for(country, async_get_clientsession(self.hass), entry_area(entry))
        if self._regions is None:
            try:
                self._regions = await provider.async_regions()
            except ProviderError:
                names = {**(entry.data.get("names") or {}), **(entry.options.get("names") or {})}
                self._regions = {r: Region(r, names.get(r, r)) for r in entry_regions(entry)}
        errors: dict[str, str] = {}
        if user_input is not None:
            errors = _check(user_input)
            if not errors:
                data = dict(user_input)
                if entry_area(entry):
                    data["names"] = {r: self._regions[r].name for r in user_input[CONF_REGIONS] if r in self._regions}
                return self.async_create_entry(data=data)
        opts = entry.options
        chosen = entry_regions(entry)
        if country == "XW" and self._groups:
            near = []
            if "near_home" in self._groups:
                near = await self.hass.async_add_executor_job(nearby, self.hass, country, self._regions)
            chosen = add_groups(chosen, self._groups, near)
        schema = _regions_schema(provider, self._regions, chosen, entry_diseases(entry))

        def ent(key: str, device_classes: list[str]) -> tuple[vol.Optional, selector.EntitySelector]:
            current = opts.get(key)
            marker = vol.Optional(key, description={"suggested_value": current} if current else None)
            return marker, selector.EntitySelector(selector.EntitySelectorConfig(domain="sensor", device_class=device_classes))

        schema[vol.Required(CONF_ALERT_LEVEL, default=opts.get(CONF_ALERT_LEVEL, DEFAULT_ALERT_LEVEL))] = selector.SelectSelector(
            selector.SelectSelectorConfig(options=["elevated", "high"], translation_key=CONF_ALERT_LEVEL,
                                          mode=selector.SelectSelectorMode.LIST))
        for key, classes in (
            (CONF_RAIN_ENTITY, ["precipitation", "precipitation_intensity"]),
            (CONF_TEMPERATURE_ENTITY, ["temperature"]),
            (CONF_HUMIDITY_ENTITY, ["humidity"]),
        ):
            marker, sel = ent(key, classes)
            schema[marker] = sel
        return self.async_show_form(step_id="init", data_schema=vol.Schema(schema), errors=errors,
                                    description_placeholders={"source": provider.source_name,
                                                              "regions": provider.region_word + "s"})
