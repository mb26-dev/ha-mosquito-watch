"""Diagnostics download: settings, source state and the current numbers (no personal data)."""

from __future__ import annotations

from typing import Any

from homeassistant.core import HomeAssistant

from .coordinator import DengueConfigEntry


async def async_get_config_entry_diagnostics(hass: HomeAssistant, entry: DengueConfigEntry) -> dict[str, Any]:
    c = entry.runtime_data
    p = c.provider
    return {
        "entry": {"title": entry.title, "version": entry.version, "data": dict(entry.data), "options": dict(entry.options)},
        "source": {
            "country": c.country,
            "area": c.area,
            "source": p.source_name,
            "kind": "monthly" if p.monthly else "snapshot" if p.snapshot else "series",
            "scheme": p.scheme.name,
            "failing_since": c.failing_since,
            "last_errors": {f"{r}/{d}": err for (r, d), err in c.last_errors.items()},
        },
        "pairs": {
            f"{r}/{d}": {
                "level": st.level,
                "cases_window": st.cases_window,
                "expected_window": st.expected_window,
                "ratio": st.ratio,
                "latest": list(st.last_week),
                "baseline": st.baseline,
                "baseline_years": st.baseline_years,
                "fetched": c.fetched_at((r, d)),
            }
            for (r, d), st in (c.data or {}).items()
        },
        "world_countries": len(c.world),
        "clusters": len(getattr(p, "clusters", None) or []),
        "local_outlook": bool(c.local),
    }
