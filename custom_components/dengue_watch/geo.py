"""Region outlines for the card: simplification and the compact ring encoding.

Pure Python without Home Assistant imports. A region is a string of rings separated by ";",
each ring "x0,y0,dx1,dy1,dx2,dy2,..." in thousandths of a degree (lon, lat), the first point
absolute and the others relative to the one before. The card decodes the same format.
"""

from __future__ import annotations

import json
from functools import lru_cache
from math import cos, hypot, radians
from pathlib import Path
from typing import Any, Iterable

GEO_DIR = Path(__file__).parent / "geo"

Ring = list[tuple[float, float]]


def _dp(points: Ring, tol: float) -> Ring:
    """Douglas-Peucker without recursion."""
    if len(points) < 3:
        return points
    keep = [False] * len(points)
    keep[0] = keep[-1] = True
    stack = [(0, len(points) - 1)]
    while stack:
        a, b = stack.pop()
        (x1, y1), (x2, y2) = points[a], points[b]
        dx, dy = x2 - x1, y2 - y1
        norm = hypot(dx, dy)
        best, idx = 0.0, -1
        for i in range(a + 1, b):
            x0, y0 = points[i]
            d = abs(dy * x0 - dx * y0 + x2 * y1 - y2 * x1) / norm if norm else hypot(x0 - x1, y0 - y1)
            if d > best:
                best, idx = d, i
        if idx >= 0 and best > tol:
            keep[idx] = True
            stack += [(a, idx), (idx, b)]
    return [p for p, k in zip(points, keep) if k]


def _area(ring: Ring) -> float:
    return abs(sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(ring, ring[1:] + ring[:1]))) / 2


def rings_of(geometry: dict[str, Any]) -> list[Ring]:
    """Outer rings of a GeoJSON Polygon / MultiPolygon (holes are not drawn)."""
    if not geometry:
        return []
    if geometry["type"] == "Polygon":
        polys = [geometry["coordinates"]]
    elif geometry["type"] == "MultiPolygon":
        polys = geometry["coordinates"]
    else:
        return []
    return [[(float(x), float(y)) for x, y, *_ in poly[0]] for poly in polys if poly]


def simplify(rings: Iterable[Ring], tol: float, min_area: float = 0.0) -> list[Ring]:
    """Simplify rings and drop the small ones (but always keep the largest)."""
    rings = [r for r in rings if len(r) >= 4]
    if not rings:
        return []
    biggest = max(rings, key=_area)
    out = []
    for r in rings:
        if r is not biggest and _area(r) < min_area:
            continue
        s = _dp(r[:-1] if r[0] == r[-1] else r, tol)
        if len(s) >= 3:
            out.append(s)
    return out


def encode(rings: Iterable[Ring]) -> str:
    parts = []
    for ring in rings:
        pts = [(round(x * 1000), round(y * 1000)) for x, y in ring]
        dedup = [pts[0]] + [p for i, p in enumerate(pts[1:], 1) if p != pts[i - 1]]
        if len(dedup) < 3:
            continue
        vals = [dedup[0][0], dedup[0][1]]
        for (x0, y0), (x1, y1) in zip(dedup, dedup[1:]):
            vals += [x1 - x0, y1 - y0]
        parts.append(",".join(map(str, vals)))
    return ";".join(parts)


def decode(text: str) -> list[Ring]:
    rings = []
    for part in filter(None, (text or "").split(";")):
        v = [int(n) for n in part.split(",")]
        x, y = v[0], v[1]
        pts = [(x / 1000, y / 1000)]
        for i in range(2, len(v), 2):
            x += v[i]
            y += v[i + 1]
            pts.append((x / 1000, y / 1000))
        rings.append(pts)
    return rings


def centroid(text: str) -> tuple[float, float] | None:
    """Centroid (lon, lat) of the largest ring."""
    rings = decode(text)
    if not rings:
        return None
    r = max(rings, key=_area)
    a = cx = cy = 0.0
    for (x0, y0), (x1, y1) in zip(r, r[1:] + r[:1]):
        c = x0 * y1 - x1 * y0
        a += c
        cx += (x0 + x1) * c
        cy += (y0 + y1) * c
    if not a:
        return r[0]
    return cx / (3 * a), cy / (3 * a)


def km(a: tuple[float, float], b: tuple[float, float]) -> float:
    """Distance in km between two (lon, lat) points, good enough for 'nearby'."""
    return hypot((a[0] - b[0]) * 111.3 * cos(radians((a[1] + b[1]) / 2)), (a[1] - b[1]) * 111.3)


@lru_cache(maxsize=8)
def load_country(country: str) -> dict[str, str]:
    """Bundled outlines {region id: encoded} of a country (empty when none is shipped).

    Reads a file: call it from an executor job inside Home Assistant. Do not change the result.
    """
    path = GEO_DIR / f"{country}.json"
    if not path.exists():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


def contains(text: str, point: tuple[float, float]) -> bool:
    """True when (lon, lat) lies inside one of the rings."""
    x, y = point
    for ring in decode(text):
        inside = False
        j = len(ring) - 1
        for i, (xi, yi) in enumerate(ring):
            xj, yj = ring[j]
            if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi) + xi:
                inside = not inside
            j = i
        if inside:
            return True
    return False


def distance(text: str, point: tuple[float, float]) -> float:
    """0 inside the region, else km to its nearest outline point (homes on the coast)."""
    if contains(text, point):
        return 0.0
    return min((km(point, p) for ring in decode(text) for p in ring), default=float("inf"))
