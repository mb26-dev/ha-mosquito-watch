"""Tests for the local breeding outlook (no Home Assistant needed)."""

import importlib.util
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("breeding", ROOT / "custom_components/dengue_watch/breeding.py")
br = importlib.util.module_from_spec(spec)
sys.modules["breeding"] = br
spec.loader.exec_module(br)


def test_factors():
    assert br.temperature_factor(28) == 1.0
    assert br.temperature_factor(17) == 0.0
    assert br.temperature_factor(37) == 0.0
    assert round(br.temperature_factor(21.5), 2) == 0.5
    assert round(br.temperature_factor(33.5), 2) == 0.5
    assert br.humidity_factor(30) == 0.0
    assert br.humidity_factor(85) == 1.0
    assert br.rain_factor(0, 0) == 0.0
    assert br.rain_factor(60, 60) == 1.0
    assert br.rain_factor(120, 0) == 1.0
    assert round(br.rain_factor(-3, 30), 2) == 0.25


def test_outlook_levels():
    wet = br.outlook(90, 60, 28, 85)
    assert wet.score == 100 and wet.level == "high"
    dry = br.outlook(0, 0, 28, 85)
    assert dry.score == 50 and dry.level == "moderate"
    cold_dry = br.outlook(0, 0, 18, 40)
    assert cold_dry.score == 0 and cold_dry.level == "low"


def test_outlook_missing_values():
    assert br.outlook(None, 10, 28, 80) is None
    only_rain = br.outlook(30, 30, None, None)
    assert only_rain.score == 50 and set(only_rain.factors) == {"rain"}
    no_hum = br.outlook(60, 60, 28, None)
    assert no_hum.score == 100 and "humidity" not in no_hum.factors


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok", name)
