"""Build custom_components/dengue_watch/geo/<country>.json from Natural Earth and the Thai outlines.

Usage: python frontend_src/build_geo.py /path/to/ne_10m_admin_1_states_provinces.geojson

Natural Earth admin 1 (10m) is public domain: https://www.naturalearthdata.com
Thailand keeps the outlines of thailand.json by Apisit Toompakdee (MIT), as before.
"""
import importlib.util
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("geo", ROOT / "custom_components/dengue_watch/geo.py")
geo = importlib.util.module_from_spec(spec)
spec.loader.exec_module(geo)
OUT = ROOT / "custom_components/dengue_watch/geo"

# region id -> Natural Earth iso_3166_2 codes (several features merge into one region)
MALAYSIA = {
    "johor": ["MY-01"], "kedah": ["MY-02"], "kelantan": ["MY-03"], "melaka": ["MY-04"],
    "negeri_sembilan": ["MY-05"], "pahang": ["MY-06"], "pulau_pinang": ["MY-07"], "perak": ["MY-08"],
    "perlis": ["MY-09"], "selangor": ["MY-10"], "terengganu": ["MY-11"], "sabah": ["MY-12"],
    "sarawak": ["MY-13"], "kuala_lumpur": ["MY-14", "MY-16"], "labuan": ["MY-15"],
}
US_TERRITORIES = {"PR": "PR", "VI": "VI", "GU": "GU", "AS": "AS", "MP": "MP"}


def build(ne_path: str) -> None:
    feats = json.load(open(ne_path, encoding="utf-8"))["features"]
    by_iso: dict[str, list] = {}
    by_a2: dict[str, list] = {}
    for f in feats:
        p = f["properties"]
        by_iso.setdefault(p.get("iso_3166_2"), []).append(f)
        by_a2.setdefault(p.get("iso_a2"), []).append(f)

    def region(features, tol, min_area):
        rings = [r for f in features for r in geo.rings_of(f["geometry"])]
        return geo.encode(geo.simplify(rings, tol, min_area))

    out = {}
    out["MY"] = {rid: region([f for c in codes for f in by_iso[c]], 0.006, 0.0004) for rid, codes in MALAYSIA.items()}
    us = {}
    for f in by_a2["US"]:
        us[f["properties"]["postal"]] = region([f], 0.012, 0.004)
    for code, a2 in US_TERRITORIES.items():
        us[code] = region(by_a2[a2], 0.002, 0.0)
    out["US"] = us
    out["BR"] = {f["properties"]["postal"]: region([f], 0.02, 0.01) for f in by_a2["BR"]}
    thai = json.loads((ROOT / "frontend_src/provinces_geo.json").read_text(encoding="utf-8"))
    out["TH"] = thai
    OUT.mkdir(exist_ok=True)
    for country, regions in out.items():
        text = json.dumps(regions, ensure_ascii=False, separators=(",", ":"), sort_keys=True)
        (OUT / f"{country}.json").write_text(text, encoding="utf-8")
        print(country, len(regions), "regions", len(text), "bytes")


if __name__ == "__main__":
    build(sys.argv[1])
