"""Country sources for Mosquito Watch.

Every country has one Provider: which regions and diseases it offers, how its weeks are
counted and how to fetch the numbers. Three kinds exist:

- series providers (Thailand, Brazil, Singapore) publish weekly cases; the coordinator asks
  for one region and disease at a time. Singapore shows only its last weeks, so the
  integration keeps adding them to its own history (merge_series, observed).
- snapshot providers (Malaysia, United States) publish only today's numbers; one request
  returns every region, and the integration builds the weekly history itself. A snapshot
  provider can still offer some diseases as series (series_diseases: West Nile in the US).
- relay providers (Mexico) are series providers whose numbers come from one small JSON file per
  country, written once a day by the relay (relay/mosquito_relay.py, GitHub Actions) from sources
  that are too big or too awkward to read in Home Assistant.
- the world provider (Global Dengue Observatory) publishes monthly cases of every country
  with the average season as baseline; one file covers all countries (monthly).
"""

from __future__ import annotations

import asyncio
import json
import logging
from dataclasses import dataclass
from datetime import timedelta
from typing import Any
from urllib.parse import quote

import aiohttp

from . import geo
from .api import DengueApi, DengueApiError
from .const import PROVINCES, REQUEST_TIMEOUT, USER_AGENT
from .sources import (
    SourceParseError,
    parse_cdc,
    parse_idengue,
    parse_infodengue,
    parse_nea_weekly,
    parse_nndss,
    parse_sg_clusters,
)
from .surveillance import CALENDAR, MMWR, WeekScheme, from_buddhist
from .world import ISO3, CountryMonths, WorldParseError, parse_gdo

_LOGGER = logging.getLogger(__name__)

Series = dict[int, dict[int, float]]


class ProviderError(Exception):
    """A source could not be reached or sent something unexpected."""


@dataclass
class Region:
    id: str
    name: str
    local: str | None = None  # name in the local script, e.g. Thai
    lon: float | None = None
    lat: float | None = None


@dataclass
class Snapshot:
    day: str  # ISO date the numbers belong to
    values: dict[tuple[str, str], float]  # (region, disease) -> count
    kind: str  # "daily" (cases that day) or "cumulative" (cases so far this year)


async def _get(session: aiohttp.ClientSession, url: str, accept: str = "*/*", ok: tuple[int, ...] = (200,)) -> str:
    try:
        async with session.get(url, headers={"User-Agent": USER_AGENT, "Accept": accept},
                               timeout=aiohttp.ClientTimeout(total=REQUEST_TIMEOUT)) as resp:
            if resp.status not in ok:
                raise ProviderError(f"HTTP {resp.status} from {url.split('?')[0]}")
            return await resp.text(encoding="utf-8", errors="replace")
    except (aiohttp.ClientError, asyncio.TimeoutError) as err:
        raise ProviderError(str(err) or type(err).__name__) from err


async def _outlines(country: str) -> dict[str, str]:
    return await asyncio.get_running_loop().run_in_executor(None, geo.load_country, country)


async def _world_land(exclude: set[str]) -> dict[str, str]:
    """Every country of the world map as grey background land ("w:<ISO3>"), without the given ones."""
    world = await _outlines("XW")
    out = {}
    for key, text in world.items():
        a3 = key[2:] if key.startswith("w:") else key
        if a3 not in exclude:
            out[f"w:{a3}"] = text
    return out


async def _bundled_regions(country: str, names: dict[str, tuple[str, str | None]]) -> dict[str, Region]:
    outlines = await _outlines(country)
    regions = {}
    for rid, (name, local) in names.items():
        c = geo.centroid(outlines.get(rid, ""))
        regions[rid] = Region(rid, name, local, c[0] if c else None, c[1] if c else None)
    return regions


class Provider:
    country = ""
    title = ""
    source_name = ""  # short source line for the card footer
    manufacturer = ""
    model = ""
    attribution = ""
    source_url = ""
    diseases: dict[str, str] = {}
    scheme: WeekScheme = CALENDAR
    snapshot = False  # True: one request returns all regions for today
    snapshot_kind = "daily"
    monthly = False  # True: monthly numbers of every country in one file (world)
    series_diseases: frozenset[str] = frozenset()  # snapshot provider: diseases fetched as weekly series
    world_exclude: set[str] = set()  # world countries left out of the grey land around the map
    merge_series = False  # True: each answer holds only the last weeks; add them to the history
    observed = False  # True: the history is what the integration has seen (missing week = unknown)
    request_gap = 2.0
    region_word = "region"

    def __init__(self, session: aiohttp.ClientSession, area: str | None = None) -> None:
        self.session = session
        self.area = area

    async def async_regions(self) -> dict[str, Region]:
        raise NotImplementedError

    async def async_series(self, region: str, disease: str, since: tuple[int, int] | None = None) -> tuple[Series, dict]:
        raise NotImplementedError

    async def async_snapshot(self) -> Snapshot:
        raise NotImplementedError

    def is_series(self, disease: str) -> bool:
        """True when this disease comes as a weekly series (not as today's snapshot)."""
        return not self.snapshot or disease in self.series_diseases

    async def async_outlines(self, regions: list[str]) -> dict[str, Any]:
        """Outlines for the card: the chosen regions, everything around them and the grey world land."""
        outlines = await _outlines(self.country)
        context = await _world_land(self.world_exclude) if self.world_exclude else {}
        context.update({r: t for r, t in outlines.items() if r not in regions})
        return {"regions": {r: outlines[r] for r in regions if r in outlines}, "context": context}

    def slug(self, region: str, name: str) -> str:
        from homeassistant.util import slugify  # noqa: PLC0415 - keeps this module importable without HA
        return slugify(name)


# ---------- Thailand ----------

class ThailandProvider(Provider):
    country = "TH"
    title = "Thailand"
    source_name = "DDC · Digital Disease Surveillance (Report 506)"
    manufacturer = "Department of Disease Control (DDC), Thailand"
    model = "Report 506"
    attribution = ("Data: Digital Disease Surveillance (Report 506), Department of Disease Control, "
                   "Ministry of Public Health Thailand. Unofficial integration, not affiliated with the DDC.")
    source_url = "https://ddsdoe.ddc.moph.go.th/dds-portal/"
    diseases = {"dengue": "Dengue", "malaria": "Malaria", "chikungunya": "Chikungunya", "zika": "Zika"}
    scheme = CALENDAR
    region_word = "province"
    world_exclude = {"THA"}

    def __init__(self, session: aiohttp.ClientSession, area: str | None = None) -> None:
        super().__init__(session, area)
        self._api = DengueApi(session)

    async def async_regions(self) -> dict[str, Region]:
        return await _bundled_regions("TH", {en: (en, th) for en, th in PROVINCES.items()})

    async def async_series(self, region: str, disease: str, since: tuple[int, int] | None = None) -> tuple[Series, dict]:
        try:
            return from_buddhist(await self._api.weekly(PROVINCES[region], disease)), {}
        except DengueApiError as err:
            raise ProviderError(str(err)) from err

    def slug(self, region: str, name: str) -> str:
        return region.lower().replace(" ", "_")  # as in 0.1 - 0.3, keeps the entity ids


# ---------- Brazil ----------

BRAZIL_STATES: dict[str, str] = {
    "AC": "Acre", "AL": "Alagoas", "AP": "Amapá", "AM": "Amazonas", "BA": "Bahia", "CE": "Ceará",
    "DF": "Distrito Federal", "ES": "Espírito Santo", "GO": "Goiás", "MA": "Maranhão", "MT": "Mato Grosso",
    "MS": "Mato Grosso do Sul", "MG": "Minas Gerais", "PA": "Pará", "PB": "Paraíba", "PR": "Paraná",
    "PE": "Pernambuco", "PI": "Piauí", "RJ": "Rio de Janeiro", "RN": "Rio Grande do Norte",
    "RS": "Rio Grande do Sul", "RO": "Rondônia", "RR": "Roraima", "SC": "Santa Catarina", "SP": "São Paulo",
    "SE": "Sergipe", "TO": "Tocantins",
}
INFODENGUE = "https://info.dengue.mat.br/api/alertcity"
IBGE = "https://servicodados.ibge.gov.br/api"


def _parse_infodengue_text(text: str) -> tuple[Series, dict]:
    return parse_infodengue(json.loads(text))


def _encode_mesh(text: str) -> dict[str, str]:
    """IBGE GeoJSON of a state's municipalities -> {geocode: encoded outline} (runs in an executor)."""
    mesh = {}
    for f in json.loads(text)["features"]:
        code = str(f.get("properties", {}).get("codarea", ""))
        enc = geo.encode(geo.simplify(geo.rings_of(f.get("geometry")), 0.004, 0.00002))
        if code and enc:
            mesh[code] = enc
    return mesh


class BrazilProvider(Provider):
    """InfoDengue (FioCruz / FGV) per municipality; one state per entry, municipalities from IBGE."""

    country = "BR"
    title = "Brazil"
    source_name = "InfoDengue · Fiocruz / FGV (SINAN)"
    manufacturer = "InfoDengue (Fiocruz / FGV), Brazil"
    model = "InfoDengue alertcity"
    attribution = ("Data: InfoDengue (Fiocruz / FGV) from SINAN notifications of the Brazilian Ministry of Health; "
                   "outlines: IBGE. Unofficial integration, not affiliated with InfoDengue or IBGE.")
    source_url = "https://info.dengue.mat.br"
    diseases = {"dengue": "Dengue", "chikungunya": "Chikungunya", "zika": "Zika"}
    scheme = MMWR
    region_word = "municipality"
    world_exclude = {"BRA"}

    def __init__(self, session: aiohttp.ClientSession, area: str | None = None) -> None:
        super().__init__(session, area)
        self._mesh: dict[str, str] | None = None

    async def async_mesh(self) -> dict[str, str]:
        """Municipality outlines of the state from IBGE, simplified and encoded {geocode: encoded}."""
        if self._mesh is not None:
            return self._mesh
        text = await _get(self.session, f"{IBGE}/v3/malhas/estados/{self.area}?formato=application/vnd.geo%2Bjson"
                                        "&qualidade=minima&intrarregiao=municipio", "application/vnd.geo+json")
        try:
            mesh = await asyncio.get_running_loop().run_in_executor(None, _encode_mesh, text)
        except (ValueError, KeyError, TypeError) as err:
            raise ProviderError(f"unexpected IBGE mesh: {err}") from err
        self._mesh = mesh
        return mesh

    def set_mesh(self, mesh: dict[str, str]) -> None:
        self._mesh = mesh

    async def async_regions(self) -> dict[str, Region]:
        text = await _get(self.session, f"{IBGE}/v1/localidades/estados/{self.area}/municipios?orderBy=nome", "application/json")
        try:
            items = await asyncio.get_running_loop().run_in_executor(None, json.loads, text)
        except ValueError as err:
            raise ProviderError(f"unexpected IBGE answer: {err}") from err
        try:
            mesh = await self.async_mesh()
        except ProviderError as err:  # names are enough to set it up; the map waits for IBGE
            _LOGGER.warning("IBGE outlines for %s not available: %s", self.area, err)
            mesh = {}
        regions = {}
        for item in items:
            code = str(item["id"])
            c = geo.centroid(mesh.get(code, ""))
            regions[code] = Region(code, item["nome"], None, c[0] if c else None, c[1] if c else None)
        return regions

    async def async_series(self, region: str, disease: str, since: tuple[int, int] | None = None) -> tuple[Series, dict]:
        from homeassistant.util import dt as dt_util  # noqa: PLC0415

        year = dt_util.now().year
        ey_start, ew_start = since if since else (year - 5, 1)
        url = (f"{INFODENGUE}?geocode={quote(region)}&disease={quote(disease)}&format=json"
               f"&ew_start={ew_start}&ew_end=53&ey_start={ey_start}&ey_end={year + 1}")
        text = await _get(self.session, url, "application/json")
        try:  # a full history is a few hundred kB of JSON: parse it off the event loop
            return await asyncio.get_running_loop().run_in_executor(None, _parse_infodengue_text, text)
        except (ValueError, SourceParseError) as err:
            raise ProviderError(f"unexpected InfoDengue answer: {err}") from err

    async def async_outlines(self, regions: list[str]) -> dict[str, Any]:
        try:
            mesh = await self.async_mesh()
        except ProviderError:
            mesh = {}
        states = await _outlines("BR")
        context = await _world_land(self.world_exclude)
        context.update({f"uf:{k}": v for k, v in states.items()})
        context.update({k: v for k, v in mesh.items() if k not in regions})
        return {"regions": {r: mesh[r] for r in regions if r in mesh}, "context": context}


# ---------- Malaysia ----------

MALAYSIA_STATES: dict[str, tuple[str, str]] = {  # id: (name, row label on iDengue)
    "johor": ("Johor", "JOHOR"), "kedah": ("Kedah", "KEDAH"), "kelantan": ("Kelantan", "KELANTAN"),
    "melaka": ("Melaka", "MELAKA"), "negeri_sembilan": ("Negeri Sembilan", "NEGERI SEMBILAN"),
    "pahang": ("Pahang", "PAHANG"), "pulau_pinang": ("Penang", "PULAU PINANG"), "perak": ("Perak", "PERAK"),
    "perlis": ("Perlis", "PERLIS"), "selangor": ("Selangor", "SELANGOR"), "terengganu": ("Terengganu", "TERENGGANU"),
    "sabah": ("Sabah", "SABAH"), "sarawak": ("Sarawak", "SARAWAK"),
    "kuala_lumpur": ("Kuala Lumpur & Putrajaya", "WILAYAH PERSEKUTUAN"),
    "labuan": ("Labuan", "WILAYAH PERSEKUTUAN LABUAN"),
}
IDENGUE = "https://idengue.mysa.gov.my/ide_v3/index.php"


class MalaysiaProvider(Provider):
    country = "MY"
    title = "Malaysia"
    source_name = "iDengue · MOH Malaysia (CPRC)"
    manufacturer = "Ministry of Health Malaysia (CPRC) / iDengue"
    model = "iDengue daily cases"
    attribution = ("Data: iDengue (MYSA / MOSTI and Disease Control Division, Ministry of Health Malaysia), "
                   "daily cases from CPRC. Unofficial integration, not affiliated with the MOH or MYSA.")
    source_url = "https://idengue.mysa.gov.my"
    diseases = {"dengue": "Dengue"}
    scheme = MMWR
    snapshot = True
    snapshot_kind = "daily"
    region_word = "state"
    world_exclude = {"MYS"}

    async def async_regions(self) -> dict[str, Region]:
        return await _bundled_regions("MY", {rid: (name, None) for rid, (name, _) in MALAYSIA_STATES.items()})

    async def async_snapshot(self) -> Snapshot:
        page = await _get(self.session, IDENGUE, "text/html")
        try:
            day, rows = await asyncio.get_running_loop().run_in_executor(None, parse_idengue, page)
        except SourceParseError as err:
            raise ProviderError(str(err)) from err
        values = {}
        for rid, (_, label) in MALAYSIA_STATES.items():
            if label in rows:
                values[(rid, "dengue")] = rows[label][0]
        if not values:
            raise ProviderError("no Malaysian state in the iDengue table")
        return Snapshot(day.isoformat(), values, "daily")

    def slug(self, region: str, name: str) -> str:
        return region


# ---------- United States ----------

US_JURISDICTIONS: dict[str, str] = {
    "AL": "Alabama", "AK": "Alaska", "AZ": "Arizona", "AR": "Arkansas", "CA": "California", "CO": "Colorado",
    "CT": "Connecticut", "DE": "Delaware", "DC": "District of Columbia", "FL": "Florida", "GA": "Georgia",
    "HI": "Hawaii", "ID": "Idaho", "IL": "Illinois", "IN": "Indiana", "IA": "Iowa", "KS": "Kansas",
    "KY": "Kentucky", "LA": "Louisiana", "ME": "Maine", "MD": "Maryland", "MA": "Massachusetts",
    "MI": "Michigan", "MN": "Minnesota", "MS": "Mississippi", "MO": "Missouri", "MT": "Montana",
    "NE": "Nebraska", "NV": "Nevada", "NH": "New Hampshire", "NJ": "New Jersey", "NM": "New Mexico",
    "NY": "New York", "NC": "North Carolina", "ND": "North Dakota", "OH": "Ohio", "OK": "Oklahoma",
    "OR": "Oregon", "PA": "Pennsylvania", "RI": "Rhode Island", "SC": "South Carolina", "SD": "South Dakota",
    "TN": "Tennessee", "TX": "Texas", "UT": "Utah", "VT": "Vermont", "VA": "Virginia", "WA": "Washington",
    "WV": "West Virginia", "WI": "Wisconsin", "WY": "Wyoming",
    "PR": "Puerto Rico", "VI": "U.S. Virgin Islands", "GU": "Guam", "AS": "American Samoa",
    "MP": "Northern Mariana Islands",
}
CDC = "https://www.cdc.gov/wcms/vizdata/live/ncezid_dvbd/DEN/"
# NNDSS weekly tables on data.cdc.gov (Socrata dataset "NNDSS Weekly Data"): one row per
# jurisdiction, disease and MMWR week; m3 is the cumulative count of the year
NNDSS = "https://data.cdc.gov/resource/x9gk-5huc.csv"
NNDSS_LABEL = "Arboviral diseases, West Nile virus disease"
NNDSS_TTL = 3600  # one download serves every state of a round
# the NNDSS rows by name: New York City is reported apart from the rest of the state
NNDSS_NAMES = {name.upper(): code for code, name in US_JURISDICTIONS.items()} | {
    "NEW YORK CITY": "NY", "COMMONWEALTH OF NORTHERN MARIANA ISLANDS": "MP", "VIRGIN ISLANDS": "VI",
    "U.S. VIRGIN ISLANDS": "VI",
}


def nndss_url(first_year: int) -> str:
    where = f"label='{NNDSS_LABEL}' AND location1 IS NOT NULL AND year>='{first_year}'"
    return (f"{NNDSS}?$select={quote('location1,year,week,m3')}&$where={quote(where)}"
            f"&$order={quote('location1,year,week')}&$limit=50000")


class UnitedStatesProvider(Provider):
    country = "US"
    title = "United States"
    source_name = "CDC ArboNET · locally acquired dengue · NNDSS West Nile"
    manufacturer = "Centers for Disease Control and Prevention (CDC)"
    model = "ArboNET dengue, locally acquired; NNDSS West Nile virus disease"
    attribution = ("Data: CDC ArboNET, locally acquired dengue cases by jurisdiction of residence (provisional); "
                   "CDC NNDSS weekly tables, West Nile virus disease (data.cdc.gov, provisional). "
                   "Unofficial integration, not affiliated with the CDC.")
    source_url = "https://www.cdc.gov/dengue/data-research/facts-stats/current-data.html"
    diseases = {"dengue": "Dengue", "west_nile": "West Nile virus"}
    series_diseases = frozenset({"west_nile"})
    scheme = MMWR
    snapshot = True
    snapshot_kind = "cumulative"
    region_word = "state"
    world_exclude = {"USA", "PRI", "VIR", "GUM", "ASM", "MNP"}

    def __init__(self, session: aiohttp.ClientSession, area: str | None = None) -> None:
        super().__init__(session, area)
        self._nndss: dict[str, Series] | None = None
        self._nndss_at = 0.0

    async def async_series(self, region: str, disease: str, since: tuple[int, int] | None = None) -> tuple[Series, dict]:
        """West Nile virus disease of one state; one download of every state serves the whole round."""
        loop = asyncio.get_running_loop()
        if self._nndss is None or loop.time() - self._nndss_at > NNDSS_TTL:
            from homeassistant.util import dt as dt_util  # noqa: PLC0415

            text = await _get(self.session, nndss_url(dt_util.now().year - 5), "text/csv")
            try:  # a few hundred kB of CSV: parse it off the event loop
                self._nndss = await loop.run_in_executor(None, parse_nndss, text, NNDSS_NAMES)
            except SourceParseError as err:
                raise ProviderError(f"unexpected NNDSS table: {err}") from err
            self._nndss_at = loop.time()
        series = self._nndss.get(region)
        if series is None:
            raise ProviderError(f"{region} not in the NNDSS table")
        return series, {}

    async def async_regions(self) -> dict[str, Region]:
        return await _bundled_regions("US", {code: (name, None) for code, name in US_JURISDICTIONS.items()})

    async def async_snapshot(self) -> Snapshot:
        table = await _get(self.session, CDC + "Cases_by_Jurisdiction_Current.csv", "text/csv")
        bites = await _get(self.session, CDC + "Data_Bites_Current.csv", "text/csv")
        try:
            year, cutoff, counts = await asyncio.get_running_loop().run_in_executor(None, parse_cdc, table, bites)
        except (SourceParseError, ValueError) as err:
            raise ProviderError(str(err)) from err
        if cutoff is None:
            from homeassistant.util import dt as dt_util  # noqa: PLC0415

            cutoff = dt_util.now().date()
        # every jurisdiction without a row has had no locally acquired case this year
        values = {(code, "dengue"): counts.get(code, 0.0) for code in US_JURISDICTIONS}
        return Snapshot(cutoff.isoformat(), values, "cumulative")

    def slug(self, region: str, name: str) -> str:
        from homeassistant.util import slugify  # noqa: PLC0415

        return slugify(name)


# ---------- Singapore ----------

NEA_URL = "https://www.nea.gov.sg/service-and-information/dengue-zika/dengue-cases-and-trends"
SG_CLUSTERS = "https://api-open.data.gov.sg/v1/public/api/datasets/d_dbfabf16158d1b0e1c420627c0819168/poll-download"


def _encode_clusters(text: str) -> list[dict]:
    clusters = parse_sg_clusters(text)
    for c in clusters:
        c["outline"] = geo.encode(geo.simplify(c.pop("rings"), 0.00008))
    return [c for c in clusters if c["outline"]]


class SingaporeProvider(Provider):
    """NEA weekly dengue cases (last seven E-weeks) and the active dengue clusters."""

    country = "SG"
    title = "Singapore"
    source_name = "NEA Singapore · weekly cases and dengue clusters"
    manufacturer = "National Environment Agency (NEA), Singapore"
    model = "Weekly dengue cases and clusters"
    attribution = ("Data: National Environment Agency (NEA), Singapore; dengue clusters from data.gov.sg "
                   "(Singapore Open Data Licence). Unofficial integration, not affiliated with the NEA.")
    source_url = NEA_URL
    diseases = {"dengue": "Dengue"}
    scheme = MMWR  # NEA E-weeks run Sunday to Saturday, week 1 as in MMWR
    region_word = "country"
    merge_series = True
    observed = True

    def __init__(self, session: aiohttp.ClientSession, area: str | None = None) -> None:
        super().__init__(session, area)
        self.clusters: list[dict] | None = None
        self.clusters_fetched: str | None = None

    async def async_regions(self) -> dict[str, Region]:
        return await _bundled_regions("SG", {"singapore": ("Singapore", None)})

    async def async_series(self, region: str, disease: str, since: tuple[int, int] | None = None) -> tuple[Series, dict]:
        page = await _get(self.session, NEA_URL, "text/html")
        try:
            series, info = await asyncio.get_running_loop().run_in_executor(None, parse_nea_weekly, page)
        except SourceParseError as err:
            raise ProviderError(str(err)) from err
        await self.async_update_clusters()
        return series, info

    async def async_update_clusters(self) -> None:
        """Active clusters with their outlines; kept from the last answer when the portal fails."""
        from homeassistant.util import dt as dt_util  # noqa: PLC0415

        try:
            url = None
            for attempt in range(4):  # the portal answers 201 while it prepares the file
                if attempt:
                    await asyncio.sleep(3)
                meta = json.loads(await _get(self.session, SG_CLUSTERS, "application/json", ok=(200, 201)))
                url = (meta.get("data") or {}).get("url")
                if url:
                    break
            if not url:
                raise ProviderError("data.gov.sg did not prepare the cluster file")
            text = await _get(self.session, url, "application/geo+json")
            self.clusters = await asyncio.get_running_loop().run_in_executor(None, _encode_clusters, text)
            self.clusters_fetched = dt_util.utcnow().isoformat()
        except (ProviderError, ValueError, KeyError, TypeError, SourceParseError) as err:
            _LOGGER.warning("Singapore dengue clusters not available: %s", err)

    async def async_outlines(self, regions: list[str]) -> dict[str, Any]:
        outlines = await _outlines("SG")
        malaysia = await _outlines("MY")  # Johor across the strait, in state detail
        context = await _world_land({"SGP", "MYS"})
        context.update({f"my:{k}": malaysia[k] for k in ("johor",) if k in malaysia})
        return {"regions": {r: outlines[r] for r in regions if r in outlines}, "context": context}

    def slug(self, region: str, name: str) -> str:
        return "singapore"


# ---------- Relay (sources Home Assistant cannot read well on its own) ----------

# written once a day by the workflow .github/workflows/relay.yml into the branch "relay-data"
RELAY = "https://raw.githubusercontent.com/mb26-dev/ha-mosquito-watch/relay-data/"
RELAY_TTL = 3600  # one download serves every region of a round
RELAY_STALE = timedelta(hours=30)  # the relay reads its sources once a day


def parse_relay(text: str, disease: str) -> tuple[dict, dict[str, Series]]:
    """Relay JSON -> (meta, {region: {year: {week: cases}}}); runs in an executor."""
    try:
        doc = json.loads(text)
    except ValueError as err:
        raise SourceParseError(f"relay file is not JSON: {err}") from err
    if not isinstance(doc, dict) or doc.get("schema") != 1 or not isinstance(doc.get("diseases"), dict):
        raise SourceParseError("unexpected relay file")
    out: dict[str, Series] = {}
    for region, years in (doc["diseases"].get(disease) or {}).items():
        series: Series = {}
        for year, weeks in years.items():
            series[int(year)] = {w + 1: float(n) for w, n in enumerate(weeks) if isinstance(n, (int, float))}
        out[str(region)] = series
    meta = {k: doc.get(k) for k in ("generated", "source_ok", "data_as_of", "error")}
    return meta, out


class RelayProvider(Provider):
    """A series provider whose weekly numbers come from one relay file for all regions."""

    relay_file = ""
    request_gap = 0.1  # every region comes from the one cached file, no request per region

    def __init__(self, session: aiohttp.ClientSession, area: str | None = None) -> None:
        super().__init__(session, area)
        self._relay: dict[str, dict[str, Series]] = {}
        self._relay_meta: dict = {}
        self._relay_at = 0.0

    async def async_relay(self, disease: str, check_fresh: bool = True) -> dict[str, Series]:
        loop = asyncio.get_running_loop()
        if disease not in self._relay or loop.time() - self._relay_at > RELAY_TTL:
            text = await _get(self.session, RELAY + self.relay_file, "application/json")
            try:
                meta, series = await loop.run_in_executor(None, parse_relay, text, disease)
            except SourceParseError as err:
                raise ProviderError(str(err)) from err
            self._relay[disease], self._relay_meta, self._relay_at = series, meta, loop.time()
        if check_fresh:
            from homeassistant.util import dt as dt_util  # noqa: PLC0415

            ok = dt_util.parse_datetime(self._relay_meta.get("source_ok") or "")
            if ok is None or dt_util.utcnow() - ok > RELAY_STALE:
                why = self._relay_meta.get("error") or "relay not updated"
                raise ProviderError(f"relay has not read the source since {ok.isoformat() if ok else 'ever'}: {why}")
        return self._relay[disease]

    async def async_series(self, region: str, disease: str, since: tuple[int, int] | None = None) -> tuple[Series, dict]:
        series = (await self.async_relay(disease)).get(region)
        if not series:
            raise ProviderError(f"{region} not in the relay file")
        return series, {"data_as_of": self._relay_meta.get("data_as_of")}


# ---------- Mexico ----------

MEXICO_STATES: dict[str, str] = {  # INEGI state codes
    "01": "Aguascalientes", "02": "Baja California", "03": "Baja California Sur", "04": "Campeche",
    "05": "Coahuila", "06": "Colima", "07": "Chiapas", "08": "Chihuahua", "09": "Ciudad de México",
    "10": "Durango", "11": "Guanajuato", "12": "Guerrero", "13": "Hidalgo", "14": "Jalisco",
    "15": "Estado de México", "16": "Michoacán", "17": "Morelos", "18": "Nayarit", "19": "Nuevo León",
    "20": "Oaxaca", "21": "Puebla", "22": "Querétaro", "23": "Quintana Roo", "24": "San Luis Potosí",
    "25": "Sinaloa", "26": "Sonora", "27": "Tabasco", "28": "Tamaulipas", "29": "Tlaxcala", "30": "Veracruz",
    "31": "Yucatán", "32": "Zacatecas",
}


class MexicoProvider(RelayProvider):
    """Confirmed dengue cases per state from the Secretaría de Salud's open data, via the relay."""

    country = "MX"
    title = "Mexico"
    source_name = "Secretaría de Salud (DGE) · Datos Abiertos Dengue · via relay"
    manufacturer = "Secretaría de Salud, Dirección General de Epidemiología (Mexico)"
    model = "Datos Abiertos Dengue, confirmed cases"
    attribution = ("Data: Secretaría de Salud, Dirección General de Epidemiología, Datos Abiertos Dengue "
                   "(confirmed cases by state of residence and week of symptom onset), aggregated daily by the "
                   "Mosquito Watch relay. Unofficial integration, not affiliated with the Secretaría de Salud.")
    source_url = "https://www.gob.mx/salud/documentos/datos-abiertos-bases-historicas-de-enfermedades-transmitidas-por-vector"
    diseases = {"dengue": "Dengue"}
    scheme = MMWR  # SINAVE epidemiological weeks run Sunday to Saturday, week 1 as in MMWR
    region_word = "state"
    world_exclude = {"MEX"}
    relay_file = "mx.json"

    async def async_regions(self) -> dict[str, Region]:
        return await _bundled_regions("MX", {code: (name, None) for code, name in MEXICO_STATES.items()})


# ---------- World (Global Dengue Observatory) ----------

GDO_URL = "https://globaldengueobservatory.org/pages/www/global_dengue_data.csv"
GDO_MIRROR = ("https://raw.githubusercontent.com/DengueGlobalObservatory/DENV_global_observatory/"
              "main/docs/pages/www/global_dengue_data.csv")


class WorldProvider(Provider):
    """Monthly dengue cases per country (WHO, PAHO, WHO SEARO and the observatory's nowcast)."""

    country = "XW"  # user-assigned ISO code: not a real country
    title = "World"
    source_name = "Global Dengue Observatory (LSHTM) · WHO / PAHO / SEARO"
    manufacturer = "Global Dengue Observatory, London School of Hygiene & Tropical Medicine"
    model = "Monthly dengue cases per country"
    attribution = ("Data: Global Dengue Observatory (LSHTM, MIT licence) from WHO, PAHO and WHO SEARO reports "
                   "with nowcasts for months not reported yet. Unofficial integration, not affiliated with the "
                   "observatory or WHO.")
    source_url = "https://globaldengueobservatory.org"
    diseases = {"dengue": "Dengue"}
    scheme = MMWR  # not used: the numbers are monthly
    monthly = True
    region_word = "country"

    async def async_regions(self) -> dict[str, Region]:
        return await _bundled_regions("XW", {iso3: (name, None) for iso3, (_, name) in ISO3.items()})

    async def async_text(self) -> str:
        try:
            return await _get(self.session, GDO_URL, "text/csv")
        except ProviderError as err:
            _LOGGER.debug("Observatory site failed (%s), trying the GitHub copy", err)
            return await _get(self.session, GDO_MIRROR, "text/csv")

    async def async_world(self) -> tuple[str, dict[str, CountryMonths]]:
        text = await self.async_text()
        try:
            return text, await asyncio.get_running_loop().run_in_executor(None, parse_gdo, text)
        except WorldParseError as err:
            raise ProviderError(str(err)) from err

    def slug(self, region: str, name: str) -> str:
        from homeassistant.util import slugify  # noqa: PLC0415

        # "world_" keeps the countries apart from the detailed sources (Singapore, Puerto Rico)
        return f"world_{slugify(name)}"


PROVIDERS: dict[str, type[Provider]] = {
    "TH": ThailandProvider,
    "BR": BrazilProvider,
    "MY": MalaysiaProvider,
    "SG": SingaporeProvider,
    "US": UnitedStatesProvider,
    "MX": MexicoProvider,
    "XW": WorldProvider,
}
COUNTRY_NAMES = {code: cls.title for code, cls in PROVIDERS.items()}


def provider_for(country: str, session: aiohttp.ClientSession, area: str | None = None) -> Provider:
    return PROVIDERS[country](session, area)
