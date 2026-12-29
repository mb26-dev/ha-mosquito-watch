"""Setup smoke test of every source with mocked answers (needs pytest-homeassistant-custom-component).

Run: pytest tests/test_setup.py
"""

from __future__ import annotations

import json
import pathlib
import re
from datetime import timedelta
from unittest.mock import patch

import pytest
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant
from homeassistant.helpers import issue_registry as ir
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.dengue_watch.const import DOMAIN

FIX = pathlib.Path(__file__).parent / "fixtures"

ENTRIES = {
    "TH": {"country": "TH", "regions": ["Krabi", "Phuket"], "diseases": ["dengue", "malaria"]},
    "MY": {"country": "MY", "regions": ["selangor", "kuala_lumpur"], "diseases": ["dengue"]},
    "SG": {"country": "SG", "regions": ["singapore"], "diseases": ["dengue"]},
    "US": {"country": "US", "regions": ["LA", "NY", "FL"], "diseases": ["dengue", "west_nile"]},
    "XW": {"country": "XW", "regions": ["THA", "VNM", "COK"], "diseases": ["dengue"]},
    "MX": {"country": "MX", "regions": ["06", "29", "23"], "diseases": ["dengue"]},
    "BR": {"country": "BR", "area": "RJ", "regions": ["3304557"], "diseases": ["dengue"],
           "names": {"3304557": "Rio de Janeiro"}},
}


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(hass: HomeAssistant, enable_custom_integrations):
    # the dependencies (frontend, http, recorder) are not needed for the entries themselves
    hass.config.components.update({"frontend", "http", "recorder"})
    hass.config.latitude, hass.config.longitude = 8.0, 98.9
    with patch("custom_components.dengue_watch.async_setup", return_value=True):
        yield


def _relay_mx(source_ok) -> str:
    """The relay file built from the real Datos Abiertos sample, read by the relay at source_ok."""
    doc = json.loads((FIX / "relay_mx_from_sample_2026-12-29.json").read_text())
    doc["source_ok"] = source_ok.isoformat()
    return json.dumps(doc)


def _mock_sources(aioclient_mock, relay_age: timedelta = timedelta(hours=2)) -> None:
    aioclient_mock.get(re.compile(r"raw\.githubusercontent\.com/mb26-dev/ha-mosquito-watch/relay-data/mx\.json"),
                       text=_relay_mx(dt_util.utcnow() - relay_age))
    aioclient_mock.get(re.compile(r"Cases_by_Jurisdiction_Current\.csv"),
                       text=(FIX / "cdc_cases_by_jurisdiction_2026-12-12.csv").read_text())
    aioclient_mock.get(re.compile(r"Data_Bites_Current\.csv"), text=(FIX / "cdc_data_bites_2026-12-12.csv").read_text())
    aioclient_mock.get(re.compile(r"data\.cdc\.gov/resource/x9gk-5huc\.csv"),
                       text=(FIX / "nndss_west_nile_2026-12-16.csv").read_text())
    aioclient_mock.get(re.compile(r"globaldengueobservatory\.org"),
                       text=(FIX / "gdo_global_dengue_data_2026-12-15.csv").read_text())
    aioclient_mock.get(re.compile(r"."), status=503)  # every other source is down in this test


async def _setup(hass: HomeAssistant, country: str) -> MockConfigEntry:
    entry = MockConfigEntry(domain=DOMAIN, version=3, title=f"Mosquito Watch {country}", data=ENTRIES[country])
    entry.add_to_hass(hass)
    with patch("custom_components.dengue_watch.providers.asyncio.sleep", return_value=None):
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done(wait_background_tasks=True)
    return entry


@pytest.mark.parametrize("country", list(ENTRIES))
async def test_every_source_loads(hass: HomeAssistant, aioclient_mock, country: str) -> None:
    _mock_sources(aioclient_mock)
    entry = await _setup(hass, country)
    assert entry.state is ConfigEntryState.LOADED
    outlines = await entry.runtime_data.async_outlines()
    if country != "BR":  # Brazil waits for the IBGE municipalities (down in this test)
        assert outlines["regions"]
    # grey world land around every map, never the own country
    assert any(k.startswith("w:") for k in outlines["context"])
    own = {"TH": "w:THA", "MY": "w:MYS", "SG": "w:SGP", "US": "w:USA", "BR": "w:BRA", "MX": "w:MEX"}.get(country)
    assert own not in outlines["context"]
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_united_states_west_nile_and_risk(hass: HomeAssistant, aioclient_mock) -> None:
    _mock_sources(aioclient_mock)
    await _setup(hass, "US")
    wnv = hass.states.get("sensor.west_nile_virus_louisiana_level") or hass.states.get("sensor.west_nile_louisiana_level")
    assert wnv is not None, [s.entity_id for s in hass.states.async_all("sensor")]
    a = wnv.attributes
    assert a["disease"] == "west_nile" and a["week_system"] == "mmwr"
    assert a["population"] == 4618189 and a["cases_per_100k"] is not None
    assert a["risk_level"] in ("low", "moderate", "high", "very_high")
    assert len(a["weekly_cases"]) == 12
    ny = hass.states.get(wnv.entity_id.replace("louisiana", "new_york"))
    assert ny is not None
    dengue = hass.states.get("sensor.dengue_florida_level")
    assert dengue is not None and dengue.attributes["population"] == 23462518
    assert "cases_per_100k" in dengue.attributes


async def test_world_risk_without_population(hass: HomeAssistant, aioclient_mock) -> None:
    _mock_sources(aioclient_mock)
    await _setup(hass, "XW")
    vnm = hass.states.get("sensor.dengue_world_viet_nam_level") or hass.states.get("sensor.dengue_world_vietnam_level")
    assert vnm is not None, [s.entity_id for s in hass.states.async_all("sensor")]
    assert vnm.attributes["population"] > 90_000_000 and vnm.attributes["risk_level"] is not None
    cook = [s for s in hass.states.async_all("sensor") if s.attributes.get("region") == "COK" and s.entity_id.endswith("_level")]
    if cook:  # no population figure: no rate, no risk level, the level stays
        assert cook[0].attributes["cases_per_100k"] is None and cook[0].attributes["risk_level"] is None


async def test_mexico_from_the_relay(hass: HomeAssistant, aioclient_mock) -> None:
    _mock_sources(aioclient_mock)
    entry = await _setup(hass, "MX")
    assert not entry.runtime_data.last_errors
    colima = hass.states.get("sensor.dengue_colima_cases_last_4_weeks")
    assert colima is not None, [s.entity_id for s in hass.states.async_all("sensor")]
    level = hass.states.get("sensor.dengue_colima_level")
    assert level.attributes["population"] == 731391 and level.attributes["week_system"] == "mmwr"
    assert len(level.attributes["weekly_cases"]) == 12
    assert hass.states.get("sensor.dengue_tlaxcala_level") is not None


async def test_relay_outage_raises_repair_after_three_days(hass: HomeAssistant, aioclient_mock) -> None:
    """A relay that has not read its source for days fails every pair; the repair issue follows."""
    _mock_sources(aioclient_mock, relay_age=timedelta(days=2))
    entry = await _setup(hass, "MX")
    coordinator = entry.runtime_data
    assert set(coordinator.last_errors) == set(coordinator.pairs)
    assert "relay has not read the source" in next(iter(coordinator.last_errors.values()))
    issue_id = f"source_down_{entry.entry_id}"
    assert ir.async_get(hass).async_get_issue(DOMAIN, issue_id) is None  # not yet: failing for minutes
    coordinator.failing_since = (dt_util.utcnow() - timedelta(days=3, hours=1)).isoformat()
    await coordinator._refresh_round(only_stale=False)
    issue = ir.async_get(hass).async_get_issue(DOMAIN, issue_id)
    assert issue is not None and issue.translation_key == "source_down"
    # the relay is back: the issue goes away
    aioclient_mock.clear_requests()
    _mock_sources(aioclient_mock)
    coordinator.provider._relay_at = -1e9  # forget the cached relay file
    await coordinator._refresh_round(only_stale=False)
    assert ir.async_get(hass).async_get_issue(DOMAIN, issue_id) is None
