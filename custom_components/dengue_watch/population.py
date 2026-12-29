"""Population per region, bundled with the integration, for cases per 100,000 inhabitants.

Sources (see the README):
- World countries and the smaller US territories (VI, GU, AS, MP): World Bank, World Development
  Indicators, population total (SP.POP.TOTL), 2024.
- French Guiana, Guadeloupe, Martinique, Reunion, Saint Barthelemy: INSEE, populations legales
  2022 (in force on 1 January 2025). Cook Islands and Wallis and Futuna have no figure here.
- US states, District of Columbia and Puerto Rico: U.S. Census Bureau, Vintage 2025 population
  estimates (NST-EST2025-POP), 1 July 2025.
- Thai provinces: Department of Provincial Administration, registered population 2024
  (NSO Statistical Yearbook Thailand 2025, table 1.5).
- Malaysian states: Department of Statistics Malaysia (OpenDOSM population_state), 2023;
  Kuala Lumpur includes Putrajaya, as on iDengue.
- Singapore: World Bank 2024 (as above).
- Mexican states: INEGI, Censo de Población y Vivienda 2020 (population on 15 March 2020).
- Brazilian municipalities: not bundled; InfoDengue sends the population (IBGE) with every answer.

Risk scale (cases per 100,000 inhabitants in 4 weeks, or in the month for the world source):
below 1 low, 1 to below 8 moderate, 8 to below 25 high, 25 and more very high. 8 and 25 a month
are the yearly dengue incidence thresholds of the Brazilian Ministry of Health (100 and 300 per
100,000, medium and high) spread over twelve months; below 1 a month (about 12 a year) means
sporadic cases. The same scale is used for every disease and source.
"""

from __future__ import annotations

RISK_LEVELS = ["low", "moderate", "high", "very_high"]
RISK_THRESHOLDS = (1.0, 8.0, 25.0)  # per 100,000 in 4 weeks / a month: moderate, high, very high

POPULATION: dict[str, dict[str, int]] = {
    "TH": {
        "Bangkok": 5455020, "Samut Prakan": 1380826, "Nonthaburi": 1317919, "Pathum Thani": 1236471,
        "Nakhon Pathom": 925758, "Samut Sakhon": 590867, "Phra Nakhon Si Ayutthaya": 822720, "Ang Thong": 268875,
        "Lopburi": 725266, "Sing Buri": 199803, "Chai Nat": 313759, "Saraburi": 639165, "Chonburi": 1635525,
        "Rayong": 782171, "Chanthaburi": 536388, "Trat": 226517, "Chachoengsao": 733131, "Prachinburi": 500607,
        "Nakhon Nayok": 259770, "Sa Kaeo": 562242, "Ratchaburi": 864037, "Kanchanaburi": 896351,
        "Suphan Buri": 822211, "Samut Songkhram": 186784, "Phetchaburi": 484145, "Prachuap Khiri Khan": 551769,
        "Chiang Mai": 1799019, "Lamphun": 396753, "Lampang": 704126, "Uttaradit": 436283, "Phrae": 421745,
        "Nan": 470507, "Phayao": 454764, "Chiang Rai": 1297657, "Mae Hong Son": 288082, "Nakhon Sawan": 1014401,
        "Uthai Thani": 320445, "Kamphaeng Phet": 700862, "Tak": 698597, "Sukhothai": 573388,
        "Phitsanulok": 839116, "Phichit": 517308, "Phetchabun": 960718, "Nakhon Ratchasima": 2620172,
        "Buriram": 1566308, "Surin": 1360245, "Sisaket": 1442013, "Ubon Ratchathani": 1867942,
        "Yasothon": 525325, "Chaiyaphum": 1106404, "Amnat Charoen": 372183, "Bueng Kan": 418733,
        "Nong Bua Lamphu": 504379, "Khon Kaen": 1772381, "Udon Thani": 1552135, "Loei": 632187,
        "Nong Khai": 511706, "Maha Sarakham": 929952, "Roi Et": 1275519, "Kalasin": 962444,
        "Sakon Nakhon": 1137772, "Nakhon Phanom": 710740, "Mukdahan": 350510, "Nakhon Si Thammarat": 1534653,
        "Krabi": 483855, "Phang Nga": 266296, "Phuket": 429583, "Surat Thani": 1076666, "Ranong": 192927,
        "Chumphon": 508053, "Songkhla": 1431107, "Satun": 324879, "Trang": 634959, "Phatthalung": 519440,
        "Pattani": 740904, "Yala": 552974, "Narathiwat": 823996,
    },
    "US": {
        "AL": 5193088, "AK": 737270, "AZ": 7623818, "AR": 3114791, "CA": 39355309, "CO": 6012561, "CT": 3688496,
        "DE": 1059952, "DC": 693645, "FL": 23462518, "GA": 11302748, "HI": 1432820, "ID": 2029733,
        "IL": 12719141, "IN": 6973333, "IA": 3238387, "KS": 2977220, "KY": 4606864, "LA": 4618189, "ME": 1414874,
        "MD": 6265347, "MA": 7154084, "MI": 10127884, "MN": 5830405, "MS": 2954160, "MO": 6270541, "MT": 1144694,
        "NE": 2018006, "NV": 3282188, "NH": 1415342, "NJ": 9548215, "NM": 2125498, "NY": 20002427,
        "NC": 11197968, "ND": 799358, "OH": 11900510, "OK": 4123288, "OR": 4273586, "PA": 13059432,
        "RI": 1114521, "SC": 5570274, "SD": 935094, "TN": 7315076, "TX": 31709821, "UT": 3538904, "VT": 644663,
        "VA": 8880107, "WA": 8001020, "WV": 1766147, "WI": 5972787, "WY": 588753, "PR": 3184835, "VI": 104377,
        "GU": 167777, "AS": 46765, "MP": 44278,
    },
    "MY": {
        "johor": 4100900, "kedah": 2187500, "kelantan": 1857600, "melaka": 1027500, "negeri_sembilan": 1224300,
        "pahang": 1642700, "perak": 2540400, "perlis": 292700, "pulau_pinang": 1771600, "sabah": 3592800,
        "sarawak": 2509500, "selangor": 7205300, "terengganu": 1209400, "kuala_lumpur": 2117800, "labuan": 99500,
    },
    "SG": {"singapore": 6036860},
    "MX": {
        "01": 1425607, "02": 3769020, "03": 798447, "04": 928363, "05": 3146771, "06": 731391, "07": 5543828,
        "08": 3741869, "09": 9209944, "10": 1832650, "11": 6166934, "12": 3540685, "13": 3082841, "14": 8348151,
        "15": 16992418, "16": 4748846, "17": 1971520, "18": 1235456, "19": 5784442, "20": 4132148, "21": 6583278,
        "22": 2368467, "23": 1857985, "24": 2822255, "25": 3026943, "26": 2944840, "27": 2402598, "28": 3527735,
        "29": 1342977, "30": 8062579, "31": 2320898, "32": 1622138,
    },
    "XW": {
        "ABW": 107995, "AFG": 42647492, "ARG": 45696159, "ATG": 93772, "AUS": 27194286, "BFA": 23548781,
        "BGD": 173562364, "BHS": 401283, "BLZ": 417072, "BOL": 12413315, "BRA": 211998573, "BRB": 282467,
        "BTN": 791524, "CHL": 19764771, "CHN": 1408975000, "CIV": 31934230, "COL": 52886363, "CRI": 5129910,
        "CUB": 10979783, "CYM": 74457, "DOM": 11427557, "ECU": 18135478, "ERI": 3535603, "ETH": 132059767,
        "FJI": 928784, "FSM": 113160, "GRD": 117207, "GTM": 18406359, "GUY": 831087, "HND": 10825703,
        "IND": 1450935791, "JAM": 2839175, "KEN": 56432944, "KHM": 17638801, "KIR": 134518, "KNA": 46843,
        "LAO": 7769819, "LCA": 179744, "LKA": 21916000, "MAF": 26129, "MDV": 527799, "MEX": 130861007,
        "MHL": 37548, "MMR": 54500091, "MRT": 5169395, "MYS": 35557673, "NCL": 292639, "NPL": 29651054,
        "PAK": 251269164, "PAN": 4515577, "PER": 34217848, "PLW": 17695, "PRI": 3202521, "PRY": 6929153,
        "PYF": 281807, "SDN": 50448963, "SEN": 18501984, "SGP": 6036860, "SLB": 819198, "SLV": 6338193,
        "SUR": 634431, "SXM": 43350, "SYC": 121354, "TCA": 46535, "THA": 71668011, "TLS": 1400638, "TON": 104175,
        "TTO": 1368333, "TUV": 9646, "TZA": 68560157, "URY": 3386588, "USA": 340003797, "VCT": 100616,
        "VEN": 28405543, "VGB": 39471, "VNM": 100987686, "VUT": 327777, "WSM": 218019, "GLP": 383569,
        "MTQ": 361019, "GUF": 288382, "REU": 881348, "BLM": 10562,
    },
}


def per_100k(cases: float | None, population: int | float | None) -> float | None:
    """Cases per 100,000 inhabitants, rounded to 2 decimals (None without a population)."""
    if cases is None or not population or population <= 0:
        return None
    return round(cases * 100000 / population, 2)


def risk_level(rate: float | None) -> str | None:
    """Fixed risk class of a rate per 100,000 (see the module docstring)."""
    if rate is None:
        return None
    for level, limit in zip(RISK_LEVELS, RISK_THRESHOLDS):
        if rate < limit:
            return level
    return RISK_LEVELS[-1]


def population(country: str, region: str) -> int | None:
    return POPULATION.get(country, {}).get(region)
