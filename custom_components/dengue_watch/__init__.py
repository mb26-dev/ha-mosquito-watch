"""Mosquito Watch - mosquito-borne diseases per region from national surveillance data."""

from __future__ import annotations

import gzip
import json
import logging
from pathlib import Path

from aiohttp import web

from homeassistant.components.frontend import add_extra_js_url
from homeassistant.components.http import HomeAssistantView, StaticPathConfig
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.typing import ConfigType
from homeassistant.loader import async_get_integration

from .const import (
    CONF_COUNTRY,
    CONF_DISEASES,
    CONF_PROVINCE,
    CONF_PROVINCES,
    CONF_RAIN_ENTITY,
    CONF_REGIONS,
    DOMAIN,
    GEO_URL,
)
from .coordinator import DengueConfigEntry, DengueCoordinator
from .local import LocalOutlookCoordinator, local_options

_LOGGER = logging.getLogger(__name__)

PLATFORMS = [Platform.BINARY_SENSOR, Platform.DATE, Platform.SELECT, Platform.SENSOR]
CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)
CARD_URL = f"/{DOMAIN}/mosquito-watch-card.js"


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Serve the Mosquito Watch card, load it in every dashboard and serve the region outlines."""
    card = Path(__file__).parent / "frontend" / "mosquito-watch-card.js"
    # cache busting: manifest version plus file time, read in the executor (no file system calls on the event loop)
    mtime = await hass.async_add_executor_job(lambda: card.stat().st_mtime_ns if card.exists() else 0)
    version = f"{(await async_get_integration(hass, DOMAIN)).version or '0'}-{mtime}"
    await hass.http.async_register_static_paths([StaticPathConfig(CARD_URL, str(card), True)])
    add_extra_js_url(hass, f"{CARD_URL}?v={version}")
    hass.http.register_view(OutlinesView())
    return True


class OutlinesView(HomeAssistantView):
    """GET /api/dengue_watch/geo/<country>: outlines of the chosen regions and their surroundings.

    The card draws the map from it. Several entries of one country are merged.
    """

    url = GEO_URL + "/{country}"
    name = "api:dengue_watch:geo"
    requires_auth = True

    async def get(self, request: web.Request, country: str) -> web.Response:
        hass: HomeAssistant = request.app["hass"]
        country = country.upper()
        regions: dict[str, str] = {}
        context: dict[str, str] = {}
        for entry in hass.config_entries.async_entries(DOMAIN):
            coordinator = getattr(entry, "runtime_data", None)
            if not isinstance(coordinator, DengueCoordinator) or coordinator.country != country:
                continue
            outlines = await coordinator.async_outlines()
            regions.update(outlines["regions"])
            context.update(outlines["context"])
        for key in regions:
            context.pop(key, None)
        payload = {"country": country, "regions": regions, "context": context}
        # a few hundred kB for a Brazilian state: serialise and compress off the event loop
        body = await hass.async_add_executor_job(_encode_body, payload)
        return web.Response(body=body, content_type="application/json",
                            headers={"Content-Encoding": "gzip", "Cache-Control": "private, max-age=3600"})


def _encode_body(payload: dict) -> bytes:
    return gzip.compress(json.dumps(payload, separators=(",", ":")).encode(), compresslevel=6)


async def async_setup_entry(hass: HomeAssistant, entry: DengueConfigEntry) -> bool:
    coordinator = DengueCoordinator(hass, entry)
    await coordinator.async_load()
    if local_options(entry)[CONF_RAIN_ENTITY]:
        coordinator.local = LocalOutlookCoordinator(hass, entry)
        # the recorder may still be loading history; a failed first try retries on the hourly schedule
        await coordinator.local.async_refresh()
    entry.runtime_data = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    coordinator.async_start()
    entry.async_on_unload(entry.add_update_listener(_async_options_updated))
    return True


async def _async_options_updated(hass: HomeAssistant, entry: ConfigEntry) -> None:
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: DengueConfigEntry) -> bool:
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)


async def async_migrate_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Version 1: one Thai province, dengue only. Version 2: Thai provinces. Version 3: any country."""
    if entry.version == 1:
        province = entry.data[CONF_PROVINCE]
        slug = province.lower().replace(" ", "_")

        @callback
        def _new_unique_id(reg_entry: er.RegistryEntry) -> dict | None:
            for key in ("level", "cases_4_weeks", "cases_year"):
                if reg_entry.unique_id == f"{entry.entry_id}_{key}":
                    return {"new_unique_id": f"{entry.entry_id}_{slug}_dengue_{key}"}
            return None

        await er.async_migrate_entries(hass, entry.entry_id, _new_unique_id)
        hass.config_entries.async_update_entry(
            entry, data={CONF_PROVINCES: [province], CONF_DISEASES: ["dengue"]}, version=2
        )
        _LOGGER.info("Migrated %s to version 2 (%s)", entry.title, province)
    if entry.version == 2:
        data = dict(entry.data)
        data[CONF_COUNTRY] = "TH"
        data[CONF_REGIONS] = data.pop(CONF_PROVINCES, [])
        options = dict(entry.options)
        if CONF_PROVINCES in options:
            options[CONF_REGIONS] = options.pop(CONF_PROVINCES)
        hass.config_entries.async_update_entry(entry, data=data, options=options, version=3)
        _LOGGER.info("Migrated %s to version 3 (Thailand)", entry.title)
    return True
