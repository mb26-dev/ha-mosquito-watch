"""Country sources for Mosquito Watch.

Every country has one Provider: which regions and diseases it offers, how its weeks are
counted and how to fetch the numbers. Two kinds exist:

- series providers (Thailand, Brazil) publish weekly cases with years of history; the
  coordinator asks for one region and disease at a time.
- snapshot providers (Malaysia, United States) publish only today's numbers; one request
  returns every region, and the integration builds the weekly history itself.
"""

from __future__ import annotations

import asyncio
import json
import logging
from dataclasses import dataclass
from typing import Any
from urllib.parse import quote

import aiohttp

from . import geo
from .api import DengueApi, DengueApiError
from .const import PROVINCES, REQUEST_TIMEOUT, USER_AGENT
from .sources import SourceParseError, parse_cdc, parse_idengue, parse_infodengue
from .surveillance import CALENDAR, MMWR, WeekScheme, from_buddhist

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


async def _get(session: aiohttp.ClientSession, url: str, accept: str = "*/*") -> str:
    try:
        async with session.get(url, headers={"User-Agent": USER_AGENT, "Accept": accept},
                               timeout=aiohttp.ClientTimeout(total=REQUEST_TIMEOUT)) as resp:
            if resp.status != 200:
                raise ProviderError(f"HTTP {resp.status} from {url.split('?')[0]}")
            return await resp.text(encoding="utf-8", errors="replace")
    except (aiohttp.ClientError, asyncio.TimeoutError) as err:
        raise ProviderError(str(err) or type(err).__name__) from err


async def _outlines(country: str) -> dict[str, str]:
    return await asyncio.get_running_loop().run_in_executor(None, geo.load_country, country)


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

    async def async_outlines(self, regions: list[str]) -> dict[str, Any]:
        """Outlines for the card: the chosen regions and everything around them."""
        outlines = await _outlines(self.country)
        return {"regions": {r: outlines[r] for r in regions if r in outlines},
                "context": {r: t for r, t in outlines.items() if r not in regions}}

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
        context = {f"uf:{k}": v for k, v in states.items()}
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


class UnitedStatesProvider(Provider):
    country = "US"
    title = "United States"
    source_name = "CDC ArboNET · locally acquired dengue"
    manufacturer = "Centers for Disease Control and Prevention (CDC)"
    model = "ArboNET dengue, locally acquired"
    attribution = ("Data: CDC ArboNET, locally acquired dengue cases by jurisdiction of residence (provisional). "
                   "Unofficial integration, not affiliated with the CDC.")
    source_url = "https://www.cdc.gov/dengue/data-research/facts-stats/current-data.html"
    diseases = {"dengue": "Dengue"}
    scheme = MMWR
    snapshot = True
    snapshot_kind = "cumulative"
    region_word = "state"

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


PROVIDERS: dict[str, type[Provider]] = {
    "TH": ThailandProvider,
    "BR": BrazilProvider,
    "MY": MalaysiaProvider,
    "US": UnitedStatesProvider,
}
COUNTRY_NAMES = {code: cls.title for code, cls in PROVIDERS.items()}


def provider_for(country: str, session: aiohttp.ClientSession, area: str | None = None) -> Provider:
    return PROVIDERS[country](session, area)
