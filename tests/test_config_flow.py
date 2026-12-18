"""Config and options flow tests with country groups (needs pytest-homeassistant-custom-component).

Run: pytest tests/test_config_flow.py
"""

from __future__ import annotations

from unittest.mock import patch

import pytest
from homeassistant import config_entries
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.dengue_watch.config_flow import add_groups
from custom_components.dengue_watch.const import DOMAIN
from custom_components.dengue_watch.providers import Region
from custom_components.dengue_watch.world import ISO3, WORLD_GROUPS

FLOW = "custom_components.dengue_watch.config_flow"

# a few world countries with centroids; Bangkok is the home location in these tests
COORDS = {
    "THA": (100.9, 15.1), "KHM": (104.9, 12.6), "LAO": (102.5, 19.9), "MMR": (96.0, 21.9),
    "MYS": (102.0, 4.2), "VNM": (106.3, 16.1), "USA": (-98.6, 39.8), "PRI": (-66.5, 18.2),
    "BRA": (-51.9, -14.2), "IND": (78.9, 20.6),
}


class FakeWorld:
    country = "XW"
    title = "World"
    source_name = "Global Dengue Observatory"
    region_word = "country"
    diseases = {"dengue": "Dengue"}
    monthly = True
    snapshot = False

    async def async_regions(self) -> dict[str, Region]:
        regions = {}
        for iso3, (_iso2, name) in ISO3.items():
            lon, lat = COORDS.get(iso3, (None, None))
            regions[iso3] = Region(iso3, name, None, lon, lat)
        return regions


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(hass: HomeAssistant, enable_custom_integrations):
    # the flow only needs the integration itself; mark its heavy dependencies as loaded
    hass.config.components.update({"frontend", "http", "recorder"})
    yield


@pytest.fixture
def world(hass: HomeAssistant):
    hass.config.latitude, hass.config.longitude = 13.75, 100.5
    with (
        patch(f"{FLOW}.provider_for", return_value=FakeWorld()),
        patch(f"{FLOW}._probe", return_value=True),
        patch(f"{FLOW}.detect_country", return_value="XW"),
        patch(f"{FLOW}.nearby", return_value=["THA", "KHM", "LAO"]),
        patch("custom_components.dengue_watch.async_setup_entry", return_value=True),
    ):
        yield


def default_of(result, key):
    for marker in result["data_schema"].schema:
        if marker == key:
            return marker.default()
    raise KeyError(key)


def test_add_groups_keeps_current_order_and_skips_duplicates():
    assert add_groups(["DEU", "THA"], ["near_home", "united_states"], ["THA", "KHM"]) == ["DEU", "THA", "KHM", "USA", "PRI"]
    assert add_groups(["THA"], [], ["KHM"]) == ["THA"]
    assert sorted(add_groups([], ["all"], [])) == sorted(ISO3)
    assert add_groups([], ["caribbean", "united_states"], []) == WORLD_GROUPS["caribbean"] + ["USA"]


async def test_config_flow_world_groups(hass: HomeAssistant, world) -> None:
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
    assert result["type"] is FlowResultType.FORM and result["step_id"] == "user"
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {"country": "XW"})
    assert result["step_id"] == "groups"
    assert default_of(result, "groups") == ["near_home", "united_states"]

    result = await hass.config_entries.flow.async_configure(result["flow_id"], {"groups": ["near_home", "south_asia"]})
    assert result["step_id"] == "regions"
    expected = ["THA", "KHM", "LAO", *[c for c in WORLD_GROUPS["south_asia"] if c in ISO3]]
    assert default_of(result, "regions") == expected

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"regions": ["THA", "USA"], "diseases": ["dengue"]})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["data"] == {"country": "XW", "regions": ["THA", "USA"], "diseases": ["dengue"]}


async def test_config_flow_world_without_groups_keeps_near_home(hass: HomeAssistant, world) -> None:
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {"country": "XW"})
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {"groups": []})
    assert result["step_id"] == "regions"
    assert default_of(result, "regions") == ["THA", "KHM", "LAO"]


async def test_options_flow_world_groups_extend_selection(hass: HomeAssistant, world) -> None:
    entry = MockConfigEntry(domain=DOMAIN, version=3, unique_id="xw__BRA_THA",
                            data={"country": "XW", "regions": ["BRA", "THA"], "diseases": ["dengue"]})
    entry.add_to_hass(hass)
    result = await hass.config_entries.options.async_init(entry.entry_id)
    assert result["type"] is FlowResultType.FORM and result["step_id"] == "groups"
    assert default_of(result, "groups") == []

    result = await hass.config_entries.options.async_configure(result["flow_id"], {"groups": ["near_home", "united_states"]})
    assert result["step_id"] == "init"
    assert default_of(result, "regions") == ["BRA", "THA", "KHM", "LAO", "USA", "PRI"]

    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {"regions": ["BRA", "THA", "USA"], "diseases": ["dengue"], "alert_level": "high"})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert entry.options["regions"] == ["BRA", "THA", "USA"]
    assert entry.options["alert_level"] == "high"


async def test_options_flow_world_no_groups_keeps_selection(hass: HomeAssistant, world) -> None:
    entry = MockConfigEntry(domain=DOMAIN, version=3, unique_id="xw__IND",
                            data={"country": "XW", "regions": ["IND"], "diseases": ["dengue"]},
                            options={"regions": ["IND", "BRA"], "diseases": ["dengue"]})
    entry.add_to_hass(hass)
    result = await hass.config_entries.options.async_init(entry.entry_id)
    result = await hass.config_entries.options.async_configure(result["flow_id"], {})
    assert result["step_id"] == "init"
    assert default_of(result, "regions") == ["IND", "BRA"]


async def test_options_flow_detail_country_has_no_group_step(hass: HomeAssistant) -> None:
    class FakeThailand(FakeWorld):
        country = "TH"
        monthly = False

        async def async_regions(self):
            return {"Bangkok": Region("Bangkok", "Bangkok", None, 100.5, 13.75)}

    entry = MockConfigEntry(domain=DOMAIN, version=3, unique_id="bangkok",
                            data={"country": "TH", "regions": ["Bangkok"], "diseases": ["dengue"]})
    entry.add_to_hass(hass)
    with (
        patch(f"{FLOW}.provider_for", return_value=FakeThailand()),
        patch("custom_components.dengue_watch.async_setup_entry", return_value=True),
    ):
        result = await hass.config_entries.options.async_init(entry.entry_id)
    assert result["step_id"] == "init"
    assert default_of(result, "regions") == ["Bangkok"]
