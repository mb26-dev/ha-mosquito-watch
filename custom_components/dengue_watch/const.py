"""Constants for Mosquito Watch (formerly Mosquito Watch Thailand / Dengue Watch Thailand)."""

from datetime import timedelta

DOMAIN = "dengue_watch"
NAME = "Mosquito Watch"

CONF_PROVINCE = "province"  # version 1 entries (one province, dengue only)
CONF_PROVINCES = "provinces"  # version 2 entries (Thailand only)
CONF_COUNTRY = "country"
CONF_AREA = "area"  # Brazil: the state (UF) of the municipalities
CONF_REGIONS = "regions"
CONF_DISEASES = "diseases"
CONF_ALERT_LEVEL = "alert_level"
CONF_RAIN_ENTITY = "rain_entity"
CONF_TEMPERATURE_ENTITY = "temperature_entity"
CONF_HUMIDITY_ENTITY = "humidity_entity"
DEFAULT_ALERT_LEVEL = "elevated"
EVENT_LEVEL_CHANGED = "dengue_watch_level_changed"

GEO_URL = "/api/dengue_watch/geo"
NEARBY_KM_BY_COUNTRY = {"TH": 110, "MY": 160, "US": 0, "BR": 30}
MAX_NEARBY = 8

# The DDS dashboard "Disease situation" (รายงานสถานการณ์โรค) on the DDC Tableau server.
# View 2 is the weekly line chart with the five years before; the URL filters pick the
# diseases and the province. The dashboard is refreshed about every 6 hours.
BASE_URL = "https://dvis3.ddc.moph.go.th/t/DDC_CENTER_DOE/views/_17806397830560/2.csv"
DASHBOARD_URL = "https://ddsdoe.ddc.moph.go.th/dds-portal/"
# mosquito-borne diseases of Report 506 and the values of the dashboard's disease filter
# (note the trailing space DDC uses in "Dengue fever ")
DISEASES: dict[str, dict[str, str]] = {
    "dengue": {"name": "Dengue", "filter": "Dengue fever ,Dengue haemorrhagic fever (DHF),Dengue shock syndrome (DSS)"},
    "malaria": {"name": "Malaria", "filter": "Malaria"},
    "chikungunya": {"name": "Chikungunya", "filter": "Chikungunya fever"},
    "zika": {"name": "Zika", "filter": "Zika virus disease"},
}
DISEASE_NAMES = {k: v["name"] for k, v in DISEASES.items()}

REQUEST_GAP = 2.0  # seconds between two exports, to go easy on the DDC server
CACHE_VERSION = 1  # series keys are CE years since 0.4; older Buddhist Era keys are converted on load

UPDATE_INTERVAL = timedelta(hours=6)
REQUEST_TIMEOUT = 120  # the dashboard needs 5 - 30 s for an export
USER_AGENT = "HomeAssistant-dengue_watch (+https://github.com/mb26-dev/ha-mosquito-watch)"

# English name -> name used by the DDC (Thai)
PROVINCES: dict[str, str] = {
    "Amnat Charoen": "อำนาจเจริญ",
    "Ang Thong": "อ่างทอง",
    "Bangkok": "กรุงเทพมหานคร",
    "Bueng Kan": "บึงกาฬ",
    "Buriram": "บุรีรัมย์",
    "Chachoengsao": "ฉะเชิงเทรา",
    "Chai Nat": "ชัยนาท",
    "Chaiyaphum": "ชัยภูมิ",
    "Chanthaburi": "จันทบุรี",
    "Chiang Mai": "เชียงใหม่",
    "Chiang Rai": "เชียงราย",
    "Chonburi": "ชลบุรี",
    "Chumphon": "ชุมพร",
    "Kalasin": "กาฬสินธุ์",
    "Kamphaeng Phet": "กำแพงเพชร",
    "Kanchanaburi": "กาญจนบุรี",
    "Khon Kaen": "ขอนแก่น",
    "Krabi": "กระบี่",
    "Lampang": "ลำปาง",
    "Lamphun": "ลำพูน",
    "Loei": "เลย",
    "Lopburi": "ลพบุรี",
    "Mae Hong Son": "แม่ฮ่องสอน",
    "Maha Sarakham": "มหาสารคาม",
    "Mukdahan": "มุกดาหาร",
    "Nakhon Nayok": "นครนายก",
    "Nakhon Pathom": "นครปฐม",
    "Nakhon Phanom": "นครพนม",
    "Nakhon Ratchasima": "นครราชสีมา",
    "Nakhon Sawan": "นครสวรรค์",
    "Nakhon Si Thammarat": "นครศรีธรรมราช",
    "Nan": "น่าน",
    "Narathiwat": "นราธิวาส",
    "Nong Bua Lamphu": "หนองบัวลำภู",
    "Nong Khai": "หนองคาย",
    "Nonthaburi": "นนทบุรี",
    "Pathum Thani": "ปทุมธานี",
    "Pattani": "ปัตตานี",
    "Phang Nga": "พังงา",
    "Phatthalung": "พัทลุง",
    "Phayao": "พะเยา",
    "Phetchabun": "เพชรบูรณ์",
    "Phetchaburi": "เพชรบุรี",
    "Phichit": "พิจิตร",
    "Phitsanulok": "พิษณุโลก",
    "Phra Nakhon Si Ayutthaya": "พระนครศรีอยุธยา",
    "Phrae": "แพร่",
    "Phuket": "ภูเก็ต",
    "Prachinburi": "ปราจีนบุรี",
    "Prachuap Khiri Khan": "ประจวบคีรีขันธ์",
    "Ranong": "ระนอง",
    "Ratchaburi": "ราชบุรี",
    "Rayong": "ระยอง",
    "Roi Et": "ร้อยเอ็ด",
    "Sa Kaeo": "สระแก้ว",
    "Sakon Nakhon": "สกลนคร",
    "Samut Prakan": "สมุทรปราการ",
    "Samut Sakhon": "สมุทรสาคร",
    "Samut Songkhram": "สมุทรสงคราม",
    "Saraburi": "สระบุรี",
    "Satun": "สตูล",
    "Sing Buri": "สิงห์บุรี",
    "Sisaket": "ศรีสะเกษ",
    "Songkhla": "สงขลา",
    "Sukhothai": "สุโขทัย",
    "Suphan Buri": "สุพรรณบุรี",
    "Surat Thani": "สุราษฎร์ธานี",
    "Surin": "สุรินทร์",
    "Tak": "ตาก",
    "Trang": "ตรัง",
    "Trat": "ตราด",
    "Ubon Ratchathani": "อุบลราชธานี",
    "Udon Thani": "อุดรธานี",
    "Uthai Thani": "อุทัยธานี",
    "Uttaradit": "อุตรดิตถ์",
    "Yala": "ยะลา",
    "Yasothon": "ยโสธร",
}
