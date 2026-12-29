"""Build custom_components/dengue_watch/geo/<country>.json from Natural Earth and the Thai outlines.

Usage: python frontend_src/build_geo.py /path/to/ne_10m_admin_1_states_provinces.geojson \
           /path/to/ne_10m_admin_0_countries.geojson /path/to/ne_50m_admin_0_countries.geojson
       python frontend_src/build_geo.py background /path/to/ne_50m_admin_0_countries.geojson
           (only the grey background countries of XW.json)
       python frontend_src/build_geo.py mexico /path/to/ne_10m_admin_1_states_provinces.geojson
           (only MX.json: the 32 Mexican states under their INEGI codes 01 - 32)

Natural Earth admin 1 and admin 0 (10m) are public domain: https://www.naturalearthdata.com
XW.json holds the countries of the Global Dengue Observatory (ISO 3166-1 alpha-3) and, under
"w:<ADM0_A3>", every other country of Natural Earth admin 0 (50m, strongly simplified) as grey
background land without data. SG.json holds the outline of Singapore.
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
# INEGI state code (as in the Datos Abiertos files) -> Natural Earth iso_3166_2
MEXICO = {
    "01": "MX-AGU", "02": "MX-BCN", "03": "MX-BCS", "04": "MX-CAM", "05": "MX-COA", "06": "MX-COL",
    "07": "MX-CHP", "08": "MX-CHH", "09": "MX-DIF", "10": "MX-DUR", "11": "MX-GUA", "12": "MX-GRO",
    "13": "MX-HID", "14": "MX-JAL", "15": "MX-MEX", "16": "MX-MIC", "17": "MX-MOR", "18": "MX-NAY",
    "19": "MX-NLE", "20": "MX-OAX", "21": "MX-PUE", "22": "MX-QUE", "23": "MX-ROO", "24": "MX-SLP",
    "25": "MX-SIN", "26": "MX-SON", "27": "MX-TAB", "28": "MX-TAM", "29": "MX-TLA", "30": "MX-VER",
    "31": "MX-YUC", "32": "MX-ZAC",
}
US_TERRITORIES = {"PR": "PR", "VI": "VI", "GU": "GU", "AS": "AS", "MP": "MP"}
# French overseas regions are part of the France feature in admin 0: cut them out by box
FRENCH_OVERSEAS = {
    "GUF": (-54.7, 2.0, -51.5, 5.9), "GLP": (-61.9, 15.8, -60.9, 16.6),
    "MTQ": (-61.3, 14.3, -60.7, 14.95), "REU": (55.1, -21.5, 56.0, -20.8),
}


def _bbox(rings):
    xs = [x for r in rings for x, _ in r]
    ys = [y for r in rings for _, y in r]
    return min(xs), min(ys), max(xs), max(ys)


def world(admin0_path: str) -> dict[str, str]:
    """Outlines of the observatory countries, detail scaled to their size."""
    spec_w = importlib.util.spec_from_file_location("surveillance", ROOT / "custom_components/dengue_watch/surveillance.py")
    sv = importlib.util.module_from_spec(spec_w)
    sys.modules["surveillance"] = sv
    spec_w.loader.exec_module(sv)
    spec_x = importlib.util.spec_from_file_location("world", ROOT / "custom_components/dengue_watch/world.py")
    wd = importlib.util.module_from_spec(spec_x)
    sys.modules["world"] = wd
    spec_x.loader.exec_module(wd)
    feats = json.load(open(admin0_path, encoding="utf-8"))["features"]
    by_a3 = {f["properties"]["ADM0_A3"]: f for f in feats}
    out = {}
    for iso3 in sorted(wd.ISO3):
        if iso3 in FRENCH_OVERSEAS:
            x0, y0, x1, y1 = FRENCH_OVERSEAS[iso3]
            rings = [r for r in geo.rings_of(by_a3["FRA"]["geometry"])
                     if all(x0 <= x <= x1 and y0 <= y <= y1 for x, y in r)]
        else:
            rings = geo.rings_of(by_a3[iso3]["geometry"])
        if iso3 == "USA":  # the Aleutians west of 180 degrees would stretch the map round the globe
            rings = [r for r in rings if max(x for x, _ in r) < 0]
        xs = [x for r in rings for x, _ in r]
        if xs and min(xs) < -170 and max(xs) > 170:  # across 180 degrees: keep it in one piece
            rings = [[(x + 360 if x < 0 else x, y) for x, y in r] for r in rings]
        bx0, by0, bx1, by1 = _bbox(rings)
        size = max(bx1 - bx0, by1 - by0)
        tol = min(0.05, max(0.002, size * 0.004))
        min_area = min((size * 0.012) ** 2, 0.08) if size > 3 else 0.0  # keep islands such as Hawaii
        out[iso3] = geo.encode(geo.simplify(rings, tol, min_area))
    return out


def background(admin0_50m_path: str, observatory: set[str]) -> dict[str, str]:
    """Every other country as plain background land ("w:<ADM0_A3>"), strongly simplified.

    Antarctica is left out (it would stretch every world view); the French overseas regions
    of the observatory are cut out of France.
    """
    feats = json.load(open(admin0_50m_path, encoding="utf-8"))["features"]
    out = {}
    for f in feats:
        a3 = f["properties"]["ADM0_A3"]
        if a3 in observatory or a3 == "ATA":
            continue
        rings = geo.rings_of(f["geometry"])
        if a3 == "FRA":
            rings = [r for r in rings if not any(all(x0 <= x <= x1 and y0 <= y <= y1 for x, y in r)
                                                 for x0, y0, x1, y1 in FRENCH_OVERSEAS.values())]
        if not rings:
            continue
        bx0, by0, bx1, by1 = _bbox(rings)
        size = max(bx1 - bx0, by1 - by0)
        tol = min(0.15, max(0.02, size * 0.006))
        min_area = min((size * 0.03) ** 2, 0.5)
        enc = geo.encode(geo.simplify(rings, tol, min_area))
        if enc:
            out[f"w:{a3}"] = enc
    return out


def singapore(admin0_path: str) -> dict[str, str]:
    feats = json.load(open(admin0_path, encoding="utf-8"))["features"]
    sgp = next(f for f in feats if f["properties"]["ADM0_A3"] == "SGP")
    return {"singapore": geo.encode(geo.simplify(geo.rings_of(sgp["geometry"]), 0.0015, 0.00002))}


def build(ne_path: str, admin0_path: str, admin0_50m_path: str) -> None:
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
    out["XW"] = world(admin0_path)
    out["XW"].update(background(admin0_50m_path, set(out["XW"])))
    out["SG"] = singapore(admin0_path)
    out["MX"] = mexico(ne_path)
    OUT.mkdir(exist_ok=True)
    for country, regions in out.items():
        text = json.dumps(regions, ensure_ascii=False, separators=(",", ":"), sort_keys=True)
        (OUT / f"{country}.json").write_text(text, encoding="utf-8")
        print(country, len(regions), "regions", len(text), "bytes")


def mexico(ne_path: str) -> dict[str, str]:
    feats = json.load(open(ne_path, encoding="utf-8"))["features"]
    by_iso = {f["properties"].get("iso_3166_2"): f for f in feats}
    return {code: geo.encode(geo.simplify(geo.rings_of(by_iso[iso]["geometry"]), 0.012, 0.004))
            for code, iso in MEXICO.items()}


def build_mexico(ne_path: str) -> None:
    regions = mexico(ne_path)
    text = json.dumps(regions, ensure_ascii=False, separators=(",", ":"), sort_keys=True)
    (OUT / "MX.json").write_text(text, encoding="utf-8")
    print("MX", len(regions), "regions", len(text), "bytes")


def build_background(admin0_50m_path: str) -> None:
    path = OUT / "XW.json"
    xw = {k: v for k, v in json.loads(path.read_text(encoding="utf-8")).items() if not k.startswith("w:")}
    xw.update(background(admin0_50m_path, set(xw)))
    text = json.dumps(xw, ensure_ascii=False, separators=(",", ":"), sort_keys=True)
    path.write_text(text, encoding="utf-8")
    print("XW", len(xw), "outlines", len(text), "bytes")


if __name__ == "__main__":
    if sys.argv[1] == "background":
        build_background(sys.argv[2])
    elif sys.argv[1] == "mexico":
        build_mexico(sys.argv[2])
    else:
        build(sys.argv[1], sys.argv[2], sys.argv[3])
