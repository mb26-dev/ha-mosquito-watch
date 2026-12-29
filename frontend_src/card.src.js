/* Mosquito Watch card - mosquito-borne diseases per region from national surveillance data.
 * Ships with the Mosquito Watch integration and finds its sensors on its own.
 * Region outlines come from the integration (/api/dengue_watch/geo/<country>): Thailand from
 * thailand.json by Apisit Toompakdee (MIT), Malaysia, United States, Mexico and Brazilian states from
 * Natural Earth (public domain), Brazilian municipalities from IBGE, the world map and Singapore
 * from Natural Earth admin 0, Singapore dengue clusters from NEA (data.gov.sg). */
const MW_VERSION = "0.7.0";
const MW_ICON = "/*__ICON__*/";
const IC = /*__ICONS__*/{}; // small icons of the card (frontend_src/icons)
const SEASON_ICON = { off_season: "season_off", in_season: "season_in", peak_season: "season_peak" };
const ic = (name, cls = "ic") => (IC[name] ? `<img class="${cls}" src="${IC[name]}" alt="">` : "");

const LEVEL_COLOR = { low: "#4fc3f7", normal: "#66bb6a", elevated: "#ffb300", high: "#ef5350", unknown: "#78909c" };
const LEVEL_RANK = { unknown: -1, low: 0, normal: 1, elevated: 2, high: 3 };
// fixed risk scale: cases per 100,000 in 4 weeks (a month for the world source), see population.py
const RISK_COLOR = { low: "#66bb6a", moderate: "#ffb300", high: "#fb8c00", very_high: "#e53935" };
const RISK_RANK = { low: 0, moderate: 1, high: 2, very_high: 3 };
const RISK_LIMITS = { low: "< 1", moderate: "1–8", high: "8–25", very_high: "≥ 25" };
const DIS_ORDER = ["dengue", "west_nile", "malaria", "chikungunya", "zika"];

const I18N = {
  en: {
    local: "Breeding outlook here", ol: { low: "low", moderate: "moderate", high: "high" }, rain7: "{r} mm rain in 7 days",
    title: "Mosquito Watch", lvl: { low: "Below normal", normal: "Normal", elevated: "Elevated", high: "High", unknown: "Collecting data" },
    cases4: "cases in 4 weeks", soFar: "cases recorded so far", usual: "usual", year: "this year", sameLast: "same time last year",
    trend: { rising: "rising", falling: "falling", steady: "steady" }, week: "Week", wk: "W",
    weeks12: "Last 12 weeks", median: "5-year median", medianN: "{n}-year median", recent: "weeks before",
    cases: "cases", none: "No sensors found - add the Mosquito Watch integration.",
    loading: "Loading surveillance data…", home: "Home", collecting: "History is still being collected",
    worst: "Highest level in the region", region: "Region", mapLoading: "Loading map…", mapNone: "No map for this source",
    casesM: "cases last month", soFarM: "cases last month", months12: "Last 12 months", avgSeason: "average season", est: "estimate", mo: "",
    reportedTo: "reported up to {m}", season: "Season", seasonLine: "{p}% of a typical season by now", seasonSoFar: "this season {a} · usual {b}",
    seasonState: { off_season: "Off season", in_season: "In season", peak_season: "Peak season" }, peakMonths: "Peak months",
    trip: "Trip check", tripSet: "Trip destination", tripOn: "Trip destination ✓", tripNow: "now", tripMonth: "in {m}",
    clusters: "Dengue clusters", clusterCases: "{n} cases in {c} clusters", nearest: "nearest {km} km · {loc}",
    risk: "Risk", usualMode: "vs. usual", per100k: "per 100,000", rateLine: "{r} per 100,000 in 4 weeks", rateLineM: "{r} per 100,000 last month", riskLvl: { low: "Low", moderate: "Moderate", high: "High", very_high: "Very high"}, noPop: "no population figure",
    country: { TH: "Thailand", BR: "Brazil", MY: "Malaysia", SG: "Singapore", US: "United States", MX: "Mexico", XW: "World" },
  },
  de: {
    local: "Brut-Prognose hier", ol: { low: "niedrig", moderate: "mittel", high: "hoch" }, rain7: "{r} mm Regen in 7 Tagen",
    title: "Mosquito Watch", lvl: { low: "Unter normal", normal: "Normal", elevated: "Erhöht", high: "Hoch", unknown: "Daten werden gesammelt" },
    cases4: "Fälle in 4 Wochen", soFar: "Fälle bisher erfasst", usual: "üblich", year: "dieses Jahr", sameLast: "gleicher Zeitraum Vorjahr",
    trend: { rising: "steigend", falling: "fallend", steady: "gleichbleibend" }, week: "Woche", wk: "KW",
    weeks12: "Letzte 12 Wochen", median: "5-Jahres-Median", medianN: "{n}-Jahres-Median", recent: "Wochen davor",
    cases: "Fälle", none: "Keine Sensoren gefunden - richte die Integration Mosquito Watch ein.",
    loading: "Überwachungsdaten werden geladen…", home: "Zuhause", collecting: "Verlauf wird noch gesammelt",
    worst: "Höchste Stufe in der Region", region: "Region", mapLoading: "Karte wird geladen…", mapNone: "Keine Karte für diese Quelle",
    casesM: "Fälle letzter Monat", soFarM: "Fälle letzter Monat", months12: "Letzte 12 Monate", avgSeason: "durchschnittliche Saison", est: "Schätzung", mo: "",
    reportedTo: "gemeldet bis {m}", season: "Saison", seasonLine: "{p}% einer typischen Saison erreicht", seasonSoFar: "diese Saison {a} · üblich {b}",
    seasonState: { off_season: "Nebensaison", in_season: "Saison", peak_season: "Hochsaison" }, peakMonths: "Hochsaison-Monate",
    trip: "Reise-Check", tripSet: "Als Reiseziel", tripOn: "Reiseziel ✓", tripNow: "jetzt", tripMonth: "im {m}",
    clusters: "Dengue-Cluster", clusterCases: "{n} Fälle in {c} Clustern", nearest: "nächstes {km} km · {loc}",
    risk: "Risiko", usualMode: "vs. üblich", per100k: "pro 100.000", rateLine: "{r} pro 100.000 in 4 Wochen", rateLineM: "{r} pro 100.000 im letzten Monat", riskLvl: { low: "Niedrig", moderate: "Mäßig", high: "Hoch", very_high: "Sehr hoch"}, noPop: "keine Einwohnerzahl",
    country: { TH: "Thailand", BR: "Brasilien", MY: "Malaysia", SG: "Singapur", US: "USA", MX: "Mexiko", XW: "Welt" },
  },
  th: {
    local: "แนวโน้มยุงเพาะพันธุ์ในพื้นที่", ol: { low: "ต่ำ", moderate: "ปานกลาง", high: "สูง" }, rain7: "ฝน {r} มม. ใน 7 วัน",
    title: "เฝ้าระวังโรคจากยุง", lvl: { low: "ต่ำกว่าปกติ", normal: "ปกติ", elevated: "สูงกว่าปกติ", high: "สูง", unknown: "กำลังรวบรวมข้อมูล" },
    cases4: "ราย ใน 4 สัปดาห์", soFar: "รายที่บันทึกได้แล้ว", usual: "ปกติ", year: "ปีนี้", sameLast: "ช่วงเดียวกันปีก่อน",
    trend: { rising: "เพิ่มขึ้น", falling: "ลดลง", steady: "คงที่" }, week: "สัปดาห์", wk: "สัปดาห์",
    weeks12: "12 สัปดาห์ล่าสุด", median: "มัธยฐาน 5 ปี", medianN: "มัธยฐาน {n} ปี", recent: "สัปดาห์ก่อนหน้า",
    cases: "ราย", none: "ไม่พบเซนเซอร์ - ติดตั้ง Mosquito Watch",
    loading: "กำลังโหลดข้อมูลเฝ้าระวัง…", home: "บ้าน", collecting: "กำลังรวบรวมข้อมูลย้อนหลัง",
    worst: "ระดับสูงสุดในภูมิภาค", region: "ภูมิภาค", mapLoading: "กำลังโหลดแผนที่…", mapNone: "ไม่มีแผนที่สำหรับแหล่งข้อมูลนี้",
    casesM: "ราย เดือนล่าสุด", soFarM: "ราย เดือนล่าสุด", months12: "12 เดือนล่าสุด", avgSeason: "ฤดูกาลเฉลี่ย", est: "ค่าประมาณ", mo: "",
    reportedTo: "รายงานถึง {m}", season: "ฤดูระบาด", seasonLine: "ผ่านไป {p}% ของฤดูระบาดปกติ", seasonSoFar: "ฤดูนี้ {a} · ปกติ {b}",
    seasonState: { off_season: "นอกฤดูระบาด", in_season: "ฤดูระบาด", peak_season: "ช่วงระบาดสูงสุด" }, peakMonths: "เดือนที่ระบาดสูงสุด",
    trip: "ตรวจสอบการเดินทาง", tripSet: "ตั้งเป็นจุดหมาย", tripOn: "จุดหมาย ✓", tripNow: "ตอนนี้", tripMonth: "ใน{m}",
    clusters: "กลุ่มผู้ป่วยไข้เลือดออก", clusterCases: "{n} รายใน {c} กลุ่ม", nearest: "ใกล้สุด {km} กม. · {loc}",
    risk: "ความเสี่ยง", usualMode: "เทียบปกติ", per100k: "ต่อแสนคน", rateLine: "{r} ต่อแสนคน ใน 4 สัปดาห์", rateLineM: "{r} ต่อแสนคน เดือนล่าสุด", riskLvl: { low: "ต่ำ", moderate: "ปานกลาง", high: "สูง", very_high: "สูงมาก"}, noPop: "ไม่มีข้อมูลประชากร",
    country: { TH: "ไทย", BR: "บราซิล", MY: "มาเลเซีย", SG: "สิงคโปร์", US: "สหรัฐอเมริกา", MX: "เม็กซิโก", XW: "ทั่วโลก" },
  },
  pt: {
    local: "Previsão de criadouros aqui", ol: { low: "baixa", moderate: "moderada", high: "alta" }, rain7: "{r} mm de chuva em 7 dias",
    title: "Mosquito Watch", lvl: { low: "Abaixo do normal", normal: "Normal", elevated: "Elevado", high: "Alto", unknown: "Coletando dados" },
    cases4: "casos em 4 semanas", soFar: "casos registrados até agora", usual: "usual", year: "este ano", sameLast: "mesmo período do ano passado",
    trend: { rising: "subindo", falling: "caindo", steady: "estável" }, week: "Semana", wk: "SE",
    weeks12: "Últimas 12 semanas", median: "Mediana de 5 anos", medianN: "Mediana de {n} anos", recent: "semanas anteriores",
    cases: "casos", none: "Nenhum sensor encontrado - adicione a integração Mosquito Watch.",
    loading: "Carregando dados de vigilância…", home: "Casa", collecting: "O histórico ainda está sendo coletado",
    worst: "Nível mais alto na região", region: "Região", mapLoading: "Carregando mapa…", mapNone: "Sem mapa para esta fonte",
    casesM: "casos no último mês", soFarM: "casos no último mês", months12: "Últimos 12 meses", avgSeason: "temporada média", est: "estimativa", mo: "",
    reportedTo: "notificado até {m}", season: "Temporada", seasonLine: "{p}% de uma temporada típica até agora", seasonSoFar: "esta temporada {a} · usual {b}",
    seasonState: { off_season: "Fora da temporada", in_season: "Temporada", peak_season: "Pico da temporada" }, peakMonths: "Meses de pico",
    trip: "Verificação de viagem", tripSet: "Destino da viagem", tripOn: "Destino ✓", tripNow: "agora", tripMonth: "em {m}",
    clusters: "Focos de dengue", clusterCases: "{n} casos em {c} focos", nearest: "mais próximo {km} km · {loc}",
    risk: "Risco", usualMode: "vs. usual", per100k: "por 100 mil", rateLine: "{r} por 100 mil em 4 semanas", rateLineM: "{r} por 100 mil no último mês", riskLvl: { low: "Baixo", moderate: "Moderado", high: "Alto", very_high: "Muito alto"}, noPop: "sem dado de população",
    country: { TH: "Tailândia", BR: "Brasil", MY: "Malásia", SG: "Singapura", US: "Estados Unidos", MX: "México", XW: "Mundo" },
  },
  ms: {
    local: "Ramalan pembiakan di sini", ol: { low: "rendah", moderate: "sederhana", high: "tinggi" }, rain7: "{r} mm hujan dalam 7 hari",
    title: "Mosquito Watch", lvl: { low: "Bawah normal", normal: "Normal", elevated: "Meningkat", high: "Tinggi", unknown: "Mengumpul data" },
    cases4: "kes dalam 4 minggu", soFar: "kes direkodkan setakat ini", usual: "biasa", year: "tahun ini", sameLast: "tempoh sama tahun lepas",
    trend: { rising: "meningkat", falling: "menurun", steady: "stabil" }, week: "Minggu", wk: "M",
    weeks12: "12 minggu lalu", median: "Median 5 tahun", medianN: "Median {n} tahun", recent: "minggu sebelumnya",
    cases: "kes", none: "Tiada sensor ditemui - tambah integrasi Mosquito Watch.",
    loading: "Memuatkan data pengawasan…", home: "Rumah", collecting: "Sejarah masih dikumpul",
    worst: "Tahap tertinggi di kawasan", region: "Kawasan", mapLoading: "Memuatkan peta…", mapNone: "Tiada peta untuk sumber ini",
    casesM: "kes bulan lepas", soFarM: "kes bulan lepas", months12: "12 bulan lalu", avgSeason: "musim purata", est: "anggaran", mo: "",
    reportedTo: "dilaporkan hingga {m}", season: "Musim", seasonLine: "{p}% daripada musim biasa setakat ini", seasonSoFar: "musim ini {a} · biasa {b}",
    seasonState: { off_season: "Luar musim", in_season: "Dalam musim", peak_season: "Kemuncak musim" }, peakMonths: "Bulan kemuncak",
    trip: "Semakan perjalanan", tripSet: "Jadikan destinasi", tripOn: "Destinasi ✓", tripNow: "kini", tripMonth: "pada {m}",
    clusters: "Kluster denggi", clusterCases: "{n} kes dalam {c} kluster", nearest: "terdekat {km} km · {loc}",
    risk: "Risiko", usualMode: "vs. biasa", per100k: "setiap 100,000", rateLine: "{r} setiap 100,000 dalam 4 minggu", rateLineM: "{r} setiap 100,000 bulan lepas", riskLvl: { low: "Rendah", moderate: "Sederhana", high: "Tinggi", very_high: "Sangat tinggi"}, noPop: "tiada angka penduduk",
    country: { TH: "Thailand", BR: "Brazil", MY: "Malaysia", SG: "Singapura", US: "Amerika Syarikat", MX: "Mexico", XW: "Dunia" },
  },
  es: {
    local: "Pronóstico de criaderos aquí", ol: { low: "bajo", moderate: "moderado", high: "alto" }, rain7: "{r} mm de lluvia en 7 días",
    title: "Mosquito Watch", lvl: { low: "Por debajo de lo normal", normal: "Normal", elevated: "Elevado", high: "Alto", unknown: "Recopilando datos" },
    cases4: "casos en 4 semanas", soFar: "casos registrados hasta ahora", usual: "habitual", year: "este año", sameLast: "mismo período del año pasado",
    trend: { rising: "en aumento", falling: "en descenso", steady: "estable" }, week: "Semana", wk: "SE",
    weeks12: "Últimas 12 semanas", median: "Mediana de 5 años", medianN: "Mediana de {n} años", recent: "semanas anteriores",
    cases: "casos", none: "No se encontraron sensores - añade la integración Mosquito Watch.",
    loading: "Cargando datos de vigilancia…", home: "Casa", collecting: "El historial aún se está recopilando",
    worst: "Nivel más alto en la región", region: "Región", mapLoading: "Cargando mapa…", mapNone: "Sin mapa para esta fuente",
    casesM: "casos el último mes", soFarM: "casos el último mes", months12: "Últimos 12 meses", avgSeason: "temporada media", est: "estimación", mo: "",
    reportedTo: "notificado hasta {m}", season: "Temporada", seasonLine: "{p}% de una temporada típica hasta ahora", seasonSoFar: "esta temporada {a} · habitual {b}",
    seasonState: { off_season: "Fuera de temporada", in_season: "En temporada", peak_season: "Pico de temporada" }, peakMonths: "Meses pico",
    trip: "Comprobación de viaje", tripSet: "Destino del viaje", tripOn: "Destino ✓", tripNow: "ahora", tripMonth: "en {m}",
    clusters: "Focos de dengue", clusterCases: "{n} casos en {c} focos", nearest: "más cercano {km} km · {loc}",
    risk: "Riesgo", usualMode: "vs. habitual", per100k: "por 100.000", rateLine: "{r} por 100.000 en 4 semanas", rateLineM: "{r} por 100.000 el último mes", riskLvl: { low: "Bajo", moderate: "Moderado", high: "Alto", very_high: "Muy alto"}, noPop: "sin dato de población",
    country: { TH: "Tailandia", BR: "Brasil", MY: "Malasia", SG: "Singapur", US: "Estados Unidos", MX: "México", XW: "Mundo" },
  },
  it: {
    local: "Previsione di riproduzione qui", ol: { low: "bassa", moderate: "moderata", high: "alta" }, rain7: "{r} mm di pioggia in 7 giorni",
    title: "Mosquito Watch", lvl: { low: "Sotto la norma", normal: "Normale", elevated: "Elevato", high: "Alto", unknown: "Raccolta dati" },
    cases4: "casi in 4 settimane", soFar: "casi registrati finora", usual: "di solito", year: "quest'anno", sameLast: "stesso periodo l'anno scorso",
    trend: { rising: "in aumento", falling: "in calo", steady: "stabile" }, week: "Settimana", wk: "Sett.",
    weeks12: "Ultime 12 settimane", median: "Mediana di 5 anni", medianN: "Mediana di {n} anni", recent: "settimane precedenti",
    cases: "casi", none: "Nessun sensore trovato - aggiungi l'integrazione Mosquito Watch.",
    loading: "Caricamento dei dati di sorveglianza…", home: "Casa", collecting: "Lo storico è ancora in raccolta",
    worst: "Livello più alto nella regione", region: "Regione", mapLoading: "Caricamento mappa…", mapNone: "Nessuna mappa per questa fonte",
    casesM: "casi nell'ultimo mese", soFarM: "casi nell'ultimo mese", months12: "Ultimi 12 mesi", avgSeason: "stagione media", est: "stima", mo: "",
    reportedTo: "segnalati fino a {m}", season: "Stagione", seasonLine: "{p}% di una stagione tipica finora", seasonSoFar: "questa stagione {a} · di solito {b}",
    seasonState: { off_season: "Fuori stagione", in_season: "In stagione", peak_season: "Picco stagionale" }, peakMonths: "Mesi di picco",
    trip: "Controllo viaggio", tripSet: "Imposta come meta", tripOn: "Meta ✓", tripNow: "ora", tripMonth: "a {m}",
    clusters: "Focolai di dengue", clusterCases: "{n} casi in {c} focolai", nearest: "più vicino {km} km · {loc}",
    risk: "Rischio", usualMode: "vs. di solito", per100k: "per 100.000", rateLine: "{r} per 100.000 in 4 settimane", rateLineM: "{r} per 100.000 nell'ultimo mese", riskLvl: { low: "Basso", moderate: "Moderato", high: "Alto", very_high: "Molto alto" }, noPop: "nessun dato sulla popolazione",
    country: { TH: "Thailandia", BR: "Brasile", MY: "Malaysia", SG: "Singapore", US: "Stati Uniti", MX: "Messico", XW: "Mondo" },
  },
  fr: {
    local: "Prévision de reproduction ici", ol: { low: "faible", moderate: "modérée", high: "forte" }, rain7: "{r} mm de pluie en 7 jours",
    title: "Mosquito Watch", lvl: { low: "Sous la normale", normal: "Normal", elevated: "Élevé", high: "Haut", unknown: "Collecte des données" },
    cases4: "cas en 4 semaines", soFar: "cas enregistrés jusqu'ici", usual: "habituel", year: "cette année", sameLast: "même période l'an dernier",
    trend: { rising: "en hausse", falling: "en baisse", steady: "stable" }, week: "Semaine", wk: "S",
    weeks12: "12 dernières semaines", median: "Médiane sur 5 ans", medianN: "Médiane sur {n} ans", recent: "semaines précédentes",
    cases: "cas", none: "Aucun capteur trouvé - ajoutez l'intégration Mosquito Watch.",
    loading: "Chargement des données de surveillance…", home: "Domicile", collecting: "L'historique est encore en cours de collecte",
    worst: "Niveau le plus haut de la région", region: "Région", mapLoading: "Chargement de la carte…", mapNone: "Pas de carte pour cette source",
    casesM: "cas le mois dernier", soFarM: "cas le mois dernier", months12: "12 derniers mois", avgSeason: "saison moyenne", est: "estimation", mo: "",
    reportedTo: "déclarés jusqu'à {m}", season: "Saison", seasonLine: "{p} % d'une saison typique atteints", seasonSoFar: "cette saison {a} · habituel {b}",
    seasonState: { off_season: "Hors saison", in_season: "En saison", peak_season: "Pic de saison" }, peakMonths: "Mois de pic",
    trip: "Vérification de voyage", tripSet: "Choisir comme destination", tripOn: "Destination ✓", tripNow: "maintenant", tripMonth: "en {m}",
    clusters: "Foyers de dengue", clusterCases: "{n} cas dans {c} foyers", nearest: "le plus proche {km} km · {loc}",
    risk: "Risque", usualMode: "vs. habituel", per100k: "pour 100 000", rateLine: "{r} pour 100 000 en 4 semaines", rateLineM: "{r} pour 100 000 le mois dernier", riskLvl: { low: "Faible", moderate: "Modéré", high: "Élevé", very_high: "Très élevé" }, noPop: "pas de chiffre de population",
    country: { TH: "Thaïlande", BR: "Brésil", MY: "Malaisie", SG: "Singapour", US: "États-Unis", MX: "Mexique", XW: "Monde" },
  },
};
const DIS_NAME = {
  en: { dengue: "Dengue", west_nile: "West Nile", malaria: "Malaria", chikungunya: "Chikungunya", zika: "Zika" },
  de: { dengue: "Dengue", west_nile: "West-Nil", malaria: "Malaria", chikungunya: "Chikungunya", zika: "Zika" },
  th: { dengue: "ไข้เลือดออก", west_nile: "ไข้เวสต์ไนล์", malaria: "มาลาเรีย", chikungunya: "ชิคุนกุนยา", zika: "ซิกา" },
  pt: { dengue: "Dengue", west_nile: "Febre do Nilo Ocidental", malaria: "Malária", chikungunya: "Chikungunya", zika: "Zika" },
  ms: { dengue: "Denggi", west_nile: "Nil Barat", malaria: "Malaria", chikungunya: "Chikungunya", zika: "Zika" },
  es: { dengue: "Dengue", west_nile: "Nilo Occidental", malaria: "Malaria", chikungunya: "Chikungunya", zika: "Zika" },
  it: { dengue: "Dengue", west_nile: "West Nile", malaria: "Malaria", chikungunya: "Chikungunya", zika: "Zika" },
  fr: { dengue: "Dengue", west_nile: "Nil occidental", malaria: "Paludisme", chikungunya: "Chikungunya", zika: "Zika" },
};

// outlines: "x0,y0,dx,dy,...;ring2" in 1/1000 degree, one store per country from the integration
const GEO = {}; // country -> { regions: {id: enc}, context: {id: enc}, _rings: {}, _bbox: {} }
const GEO_PENDING = {};
function decode(src) {
  return String(src || "").split(";").filter(Boolean).map((r) => {
    const v = r.split(",").map(Number);
    let x = v[0], y = v[1];
    const pts = [[x / 1000, y / 1000]];
    for (let i = 2; i < v.length; i += 2) { x += v[i]; y += v[i + 1]; pts.push([x / 1000, y / 1000]); }
    return pts.filter((p) => Number.isFinite(p[0]) && Number.isFinite(p[1]));
  });
}
function rings(g, id) {
  if (!g) return [];
  if (g._rings[id]) return g._rings[id];
  const src = (g.regions && g.regions[id]) || (g.context && g.context[id]);
  return (g._rings[id] = src ? decode(src) : []);
}
function bboxOf(g, ids) {
  let a = [999, 999, -999, -999];
  for (const n of ids) {
    let b = g._bbox[n];
    if (!b) {
      b = [999, 999, -999, -999];
      for (const r of rings(g, n)) for (const [x, y] of r) {
        if (x < b[0]) b[0] = x; if (y < b[1]) b[1] = y; if (x > b[2]) b[2] = x; if (y > b[3]) b[3] = y;
      }
      g._bbox[n] = b;
    }
    a = [Math.min(a[0], b[0]), Math.min(a[1], b[1]), Math.max(a[2], b[2]), Math.max(a[3], b[3])];
  }
  return a;
}
function centroid(g, id) {
  const rs = rings(g, id);
  if (!rs.length) return null;
  const r = rs.reduce((m, x) => (x.length > m.length ? x : m), rs[0]);
  let A = 0, cx = 0, cy = 0;
  for (let i = 0; i < r.length; i++) {
    const [x0, y0] = r[(i + r.length - 1) % r.length], [x1, y1] = r[i];
    const c = x0 * y1 - x1 * y0; A += c; cx += (x0 + x1) * c; cy += (y0 + y1) * c;
  }
  return A ? [cx / (3 * A), cy / (3 * A)] : r[0];
}
function inside(g, pt, id) {
  for (const r of rings(g, id)) {
    let c = false;
    for (let i = 0, j = r.length - 1; i < r.length; j = i++) {
      const [xi, yi] = r[i], [xj, yj] = r[j];
      if ((yi > pt[1]) !== (yj > pt[1]) && pt[0] < ((xj - xi) * (pt[1] - yi)) / (yj - yi) + xi) c = !c;
    }
    if (c) return true;
  }
  return false;
}
const OL_COLOR = { low: "#4caf50", moderate: "#ffc107", high: "#f44336" };
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const word = (v) => String(v ?? "").replace(/[^A-Za-z0-9_:.-]/g, "");
const COUNTRIES = ["TH", "BR", "MY", "SG", "US", "MX", "XW"];
function regionName(lang, iso2, fallback) {
  const code = word(iso2).toUpperCase();
  if (code.length !== 2 || typeof Intl === "undefined" || !Intl.DisplayNames) return fallback;
  try { return new Intl.DisplayNames([lang || "en"], { type: "region" }).of(code) || fallback; } catch (e) { return fallback; }
}
const SEASON_COLOR = { off_season: "#66bb6a", in_season: "#ffb300", peak_season: "#ef5350" };
// 25 044 -> 25k, 1 885 -> 1.9k: the world map has national numbers
// cases per 100,000: 0.06, 6.2, 57
const fmtRate = (v) => (v >= 10 ? v.toFixed(0) : v >= 1 ? v.toFixed(1) : v.toFixed(2));
const fmtN = (v) => { const n = Math.round(Number(v) || 0); return n >= 10000 ? `${Math.round(n / 1000)}k` : n >= 1000 ? `${(n / 1000).toFixed(1)}k` : String(n); };

// the local breeding outlook belongs to the home location: show it with the home country only
function homeCountryOf(hass, countries) {
  const c = hass && hass.config && hass.config.country;
  return countries.includes(c) ? c : countries[0];
}

class MosquitoWatchCard extends HTMLElement {
  static getStubConfig() { return {}; }
  static getConfigForm() {
    return {
      schema: [
        { name: "title", selector: { text: {} } },
        { name: "country", selector: { select: { mode: "dropdown", options: COUNTRIES.map((c) => ({ value: c, label: I18N.en.country[c] })) } } },
        { name: "disease", selector: { select: { mode: "dropdown", options: DIS_ORDER.map((d) => ({ value: d, label: DIS_NAME.en[d] })) } } },
        { name: "color_by", selector: { select: { mode: "dropdown", options: [{ value: "risk", label: "Risk (cases per 100,000)" }, { value: "usual", label: "Against the usual level" }] } } },
        { name: "map_height", selector: { number: { min: 180, max: 600, step: 10, mode: "box", unit_of_measurement: "px" } } },
      ],
      computeLabel: (s) => ({ title: "Title", country: "Country shown first", disease: "Disease shown first", color_by: "Map colour", map_height: "Map height" }[s.name]),
    };
  }

  setConfig(config) {
    const c = { map_height: 320, ...config };
    c.country = c.country ? word(c.country).toUpperCase().slice(0, 2) : null;
    c.disease = c.disease ? word(c.disease).toLowerCase() : null;
    c.region = c.region ? String(c.region).replace(/[^A-Za-z0-9_:-]/g, "") : null;
    this._config = c;
    this._country = c.country;
    this._disease = c.disease;
    this._sel = c.region;
    this._selAuto = false;
    this._colorBy = c.color_by === "usual" ? "usual" : "risk";
    if (!this.shadowRoot) this.attachShadow({ mode: "open" });
    this._key = "";
    if (this._hass) this._render();
  }

  set hass(hass) {
    this._hass = hass;
    const ents = Object.values(hass.states).filter((s) => s.attributes && s.attributes.weekly_cases && (s.attributes.region || s.attributes.province) && s.attributes.disease);
    const ol = hass.states[(this._config || {}).outlook_entity || "sensor.mosquito_breeding_outlook"];
    this._ol = ol && OL_COLOR[ol.state] ? ol : null;
    const clu = hass.states["sensor.dengue_singapore_clusters"];
    this._clu = clu && Array.isArray(clu.attributes.dengue_clusters) ? clu : null;
    const trip = hass.states["sensor.mosquito_trip_check"];
    this._trip = trip && SEASON_COLOR[trip.state] ? trip : null;
    this._tripSel = hass.states["select.mosquito_trip_destination"] || null;
    const extra = [this._ol, this._clu, this._trip, this._tripSel].map((x) => (x ? x.last_updated + x.state : "")).join("|");
    const key = ents.map((s) => s.entity_id + s.last_updated).join("|") + extra + (hass.locale && hass.locale.language);
    if (key === this._key) return;
    this._key = key;
    this._ents = ents;
    this._render();
  }

  getCardSize() { return 8; }
  getGridOptions() { return { columns: 12, min_columns: 6, rows: "auto" }; }

  _t() {
    const l = ((this._hass && this._hass.locale && this._hass.locale.language) || "en").split("-")[0];
    this._lang = I18N[l] ? l : "en";
    return I18N[this._lang];
  }

  _model() {
    // country -> disease -> region -> row
    const m = {};
    const n = (v) => { const x = parseFloat(v); return Number.isFinite(x) ? x : null; };
    const list = (v) => (Array.isArray(v) ? v.map((x) => n(x)) : []);
    for (const s of this._ents || []) {
      const raw = s.attributes;
      const state = LEVEL_COLOR[s.state] ? s.state : "unknown";
      if (!LEVEL_COLOR[s.state] && !Array.isArray(raw.weekly_cases)) continue;
      // attributes can come from any sensor that looks like ours: numbers are forced to numbers, keys to plain words
      const disease = word(raw.disease).toLowerCase();
      const country = word(raw.country || "TH").toUpperCase().slice(0, 2);
      const region = String(raw.region || raw.province);
      if (!disease || !region) continue;
      // world: country names in the language of the user, from the ISO code
      const nameEn = String(raw.region_name || raw.province || region);
      const name = country === "XW" ? regionName(this._lang, raw.country_code, nameEn) : nameEn;
      const a = {
        disease, country, region,
        name, nameEn, local: raw.region_local || raw.province_th || null,
        cases_last_4_weeks: Math.round(n(raw.cases_last_4_weeks) ?? 0), expected_last_4_weeks: n(raw.expected_last_4_weeks),
        ratio: n(raw.ratio), cases_this_year: Math.round(n(raw.cases_this_year) ?? 0), cases_same_period_last_year: n(raw.cases_same_period_last_year),
        weekly_cases: list(raw.weekly_cases), weekly_median: list(raw.weekly_median),
        latest_week: String(raw.latest_week || ""), latest_week_start: String(raw.latest_week_start || "").replace(/[^0-9-]/g, ""),
        trend: word(raw.trend), baseline: word(raw.baseline || "years"),
        baseline_n: Array.isArray(raw.baseline_years) ? raw.baseline_years.length : 5,
        source_name: String(raw.source_name || ""),
        monthly: raw.week_system === "month", estimated: raw.estimated === true,
        season: SEASON_COLOR[raw.season] ? raw.season : null, season_share: n(raw.season_share_typical),
        season_cases: n(raw.season_cases), season_expected: n(raw.season_expected),
        last_reported: String(raw.last_reported_month || "").replace(/[^0-9-]/g, ""),
        rate: n(raw.cases_per_100k), risk: RISK_COLOR[raw.risk_level] ? raw.risk_level : null,
      };
      ((m[country] = m[country] || {})[disease] = m[country][disease] || {})[region] = { state, a, id: s.entity_id };
    }
    return m;
  }

  // colour, gradient key and rank of a row in the active view: fixed risk scale or against the usual level
  _view(r) {
    if (this._colorBy === "risk") {
      const k = r.a.risk;
      return k ? { key: `r-${k}`, col: RISK_COLOR[k], rank: RISK_RANK[k] } : { key: "unknown", col: LEVEL_COLOR.unknown, rank: -1 };
    }
    const st = r.state in LEVEL_COLOR ? r.state : "unknown";
    return { key: st, col: LEVEL_COLOR[st], rank: LEVEL_RANK[st] };
  }

  _geo(country) {
    if (GEO[country]) return GEO[country];
    if (!GEO_PENDING[country] && this._hass && this._hass.callApi) {
      GEO_PENDING[country] = this._hass.callApi("GET", `dengue_watch/geo/${country}`)
        .then((g) => { GEO[country] = { regions: (g && g.regions) || {}, context: (g && g.context) || {}, _rings: {}, _bbox: {} }; })
        .catch(() => { GEO[country] = { regions: {}, context: {}, _rings: {}, _bbox: {}, failed: true }; })
        .finally(() => { delete GEO_PENDING[country]; this._render(); });
    }
    return null;
  }

  _localLine(T) {
    const s = this._ol;
    if (!s) return "";
    const score = parseFloat(s.attributes.score);
    const rain = parseFloat(s.attributes.rain_last_7_days);
    const sub = Number.isFinite(rain) ? T.rain7.replace("{r}", String(Math.round(rain))) : "";
    return `<div class="loc"><i style="background:${OL_COLOR[s.state]}"></i><span>${esc(T.local)}</span><b style="color:${OL_COLOR[s.state]}">${esc(T.ol[s.state])}${Number.isFinite(score) ? ` · ${Math.round(score)}` : ""}</b><em>${esc(sub)}</em></div>`;
  }

  _homeRegion(g, ids) {
    const h = this._hass && this._hass.config;
    if (!g || !h || h.longitude == null) return null;
    const pt = [h.longitude, h.latitude];
    return ids.find((n) => inside(g, pt, n)) || null;
  }

  _render() {
    if (!this.shadowRoot || !this._hass) return;
    const T = this._t();
    const all = this._model();
    const countries = Object.keys(all).sort();
    if (!countries.length) {
      const anyEnts = (this._ents || []).length;
      this.shadowRoot.innerHTML = `<style>${CSS}</style><ha-card><div class="mw empty"><img class="logo" src="${MW_ICON}" alt=""><span>${esc(anyEnts ? T.loading : T.none)}</span></div></ha-card>`;
      return;
    }
    if (!this._country || !all[this._country]) this._country = homeCountryOf(this._hass, countries);
    const model = all[this._country];
    const g = this._geo(this._country);
    const diseases = DIS_ORDER.filter((d) => model[d]);
    if (!this._disease || !model[this._disease]) this._disease = diseases[0];
    const dm = model[this._disease];
    const names = Object.keys(dm).sort((a, b) => dm[a].a.name.localeCompare(dm[b].a.name));
    const home = this._homeRegion(g, names);
    // first pick: the home region; the map may still be loading, so an automatic pick waits for it
    if (!this._sel || !dm[this._sel] || (this._selAuto && g && !this._selGeo)) {
      this._sel = home || names.slice().sort((a, b) => this._view(dm[b]).rank - this._view(dm[a]).rank)[0];
      this._selAuto = true;
      this._selGeo = !!g;
    }
    const sample = dm[this._sel].a;
    const wk = (sample.latest_week || "").split("-W")[1];
    const wkStart = sample.latest_week_start ? new Date(sample.latest_week_start + "T00:00:00") : null;
    const fmtD = (d) => d.toLocaleDateString(this._hass.locale.language, { day: "numeric", month: "short" });
    let wkHead = `${T.wk} ${wk || "–"}`;
    let wkRange = wkStart && !isNaN(wkStart) ? `${fmtD(wkStart)} – ${fmtD(new Date(wkStart.getTime() + 6 * 864e5))}` : "";
    if (sample.monthly && wkStart && !isNaN(wkStart)) {
      wkHead = this._monthName(wkStart.getMonth() + 1, wkStart.getFullYear());
      wkRange = sample.estimated ? T.est : (T.reportedTo.replace("{m}", wkHead));
    }
    const dn = (d) => (DIS_NAME[this._lang] || DIS_NAME.en)[d] || d;
    const pn = (id) => { const r = dm[id]; if (!r) return id; return (this._lang === "th" && r.a.local) || r.a.name; };

    // disease tabs: worst level and the region's cases in 4 weeks
    const tabs = diseases.map((d) => {
      const rows = Object.values(model[d]);
      const worst = rows.reduce((m, r) => { const v = this._view(r); return v.rank > m.rank ? v : m; }, { rank: -2, col: LEVEL_COLOR.unknown });
      const sum = rows.reduce((s, r) => s + (r.a.cases_last_4_weeks || 0), 0);
      return `<button class="tab ${d === this._disease ? "on" : ""}" data-d="${esc(d)}"><i style="background:${worst.col}"></i>${esc(dn(d))}<span>${esc(fmtN(sum))}</span></button>`;
    }).join("");
    const ctyRow = countries.length > 1
      ? `<div class="cty">${countries.map((c) => `<button class="${c === this._country ? "on" : ""}" data-c="${esc(c)}">${c === "XW" ? ic("world") : ""}${esc((T.country || {})[c] || c)}</button>`).join("")}</div>` : "";
    const risk = this._colorBy === "risk";
    const legend = risk
      ? Object.keys(RISK_COLOR).map((l) => `<i style="background:${RISK_COLOR[l]}"></i>${esc(T.riskLvl[l])} <small>${esc(RISK_LIMITS[l])}</small>`).join("")
        + `<span class="per">${esc(T.per100k)}</span>`
      : ["low", "normal", "elevated", "high"].concat(Object.values(dm).some((r) => r.state === "unknown") ? ["unknown"] : [])
        .map((l) => `<i style="background:${LEVEL_COLOR[l]}"></i>${esc(T.lvl[l])}`).join("");
    const modes = `<div class="mode">${[["risk", T.risk], ["usual", T.usualMode]].map(([m, l]) => `<button class="${m === this._colorBy ? "on" : ""}" data-m="${m}">${esc(l)}</button>`).join("")}</div>`;

    this.shadowRoot.innerHTML = `<style>${CSS}</style>
<ha-card><div class="mw">
  <div class="hd">
    <img class="logo" src="${MW_ICON}" alt="">
    <div class="ttl"><b>${esc(this._config.title || T.title)}</b><span>${esc(names.map(pn).join(" · "))}</span></div>
    <div class="wk"><b>${esc(wkHead)}</b><span>${esc(wkRange)}</span></div>
  </div>
  ${ctyRow}
  ${this._country === homeCountryOf(this._hass, countries) ? this._localLine(T) : ""}
  <div class="tabs">${tabs}${modes}</div>
  <div class="body">
    <div class="map" style="--mh:${Number(this._config.map_height) || 320}px">${g ? this._mapSvg(g, dm, names, pn, T) : `<div class="nodata">${esc(T.mapLoading)}</div>`}</div>
    <div class="side">${this._detail(dm[this._sel], T, pn, dn)}${this._country === "SG" ? this._clusterLine(T) : ""}${this._country === "XW" ? this._tripPanel(T, dm) : ""}${this._ranking(dm, names, T, pn)}</div>
  </div>
  <div class="ft"><span>${esc(sample.source_name)}</span><span class="lg">${legend}</span></div>
</div></ha-card>`;

    const mapEl = this.shadowRoot.querySelector(".map");
    if (mapEl) {
      if (this._ro) this._ro.disconnect();
      this._ro = new ResizeObserver(() => {
        const r = mapEl.getBoundingClientRect();
        if (!r.width || !r.height) return;
        const a = r.width / r.height;
        if (!this._aspect || Math.abs(a - this._aspect) / this._aspect > 0.04 || Math.abs(r.width - (this._mapW || 0)) > 40) { this._aspect = a; this._mapW = r.width; this._render(); }
      });
      this._ro.observe(mapEl);
    }
    this.shadowRoot.querySelectorAll(".tab").forEach((b) => b.addEventListener("click", () => { this._disease = b.dataset.d; this._render(); }));
    this.shadowRoot.querySelectorAll(".mode button").forEach((b) => b.addEventListener("click", () => { this._colorBy = b.dataset.m === "usual" ? "usual" : "risk"; this._render(); }));
    this.shadowRoot.querySelectorAll(".cty button").forEach((b) => b.addEventListener("click", () => { this._country = b.dataset.c; this._sel = b.dataset.c === this._config.country ? this._config.region : null; this._disease = this._config.disease; this._render(); }));
    this.shadowRoot.querySelectorAll("[data-p]").forEach((el) => el.addEventListener("click", () => { this._sel = el.dataset.p; this._selAuto = false; this._render(); }));
    this.shadowRoot.querySelectorAll("[data-trip]").forEach((el) => el.addEventListener("click", (ev) => {
      ev.stopPropagation();
      if (!this._tripSel) return;
      this._hass.callService("select", "select_option", { entity_id: "select.mosquito_trip_destination", option: el.dataset.trip });
    }));
    this.shadowRoot.querySelectorAll("[data-more]").forEach((el) => el.addEventListener("click", (ev) => {
      ev.stopPropagation();
      this.dispatchEvent(new CustomEvent("hass-more-info", { detail: { entityId: el.dataset.more }, bubbles: true, composed: true }));
    }));
  }

  _mapSvg(g, dm, names, pn, T) {
    const drawn = names.filter((n) => rings(g, n).length);
    if (!drawn.length) return `<div class="nodata">${esc(T.mapNone)}</div>`;
    let focus = drawn;
    if (this._country === "XW" && drawn.length > 1) {
      const [a0, , a1] = bboxOf(g, drawn);
      const c0 = centroid(g, this._sel) || centroid(g, drawn[0]);
      if (a1 - a0 > 120 && c0) {
        const near = drawn.filter((n) => {
          const c = centroid(g, n);
          return c && Math.abs(c[0] - c0[0]) < 55 && Math.abs(c[1] - c0[1]) < 45;
        });
        if (near.length) focus = near;
      }
    }
    let [x0, y0, x1, y1] = bboxOf(g, focus);
    const minPad = drawn.length === 1 ? Math.max(0.15, Math.max(x1 - x0, y1 - y0) * 0.35) : 0.06;
    const padX = Math.max((x1 - x0) * 0.12, minPad), padY = Math.max((y1 - y0) * 0.12, minPad);
    x0 -= padX; x1 += padX; y0 -= padY; y1 += padY;
    const lat0 = (y0 + y1) / 2, k = Math.cos((lat0 * Math.PI) / 180);
    const aspect = this._aspect || 1.5;
    const ratio = ((x1 - x0) * k) / (y1 - y0);
    if (ratio < aspect) {
      const add = ((y1 - y0) * aspect / k - (x1 - x0)) / 2;
      x0 -= add; x1 += add;
    } else {
      const add = (((x1 - x0) * k) / aspect - (y1 - y0)) / 2;
      y0 -= add; y1 += add;
    }
    const W = Math.round(this._mapW || 700), sx = W / ((x1 - x0) * k), H = Math.round((y1 - y0) * sx);
    const P = ([x, y]) => [((x - x0) * k * sx).toFixed(1), ((y1 - y) * sx).toFixed(1)];
    const pathCache = Object.create(null);
    const path = (n) => pathCache[n] || (pathCache[n] = rings(g, n).map((r) => "M" + r.map(P).map((p) => p.join(",")).join("L") + "Z").join(""));
    const visible = (n) => {
      const [a, b, c, d] = bboxOf(g, [n]);
      return c >= x0 && a <= x1 && d >= y0 && b <= y1;
    };
    const pxSize = (n) => {
      const [a, b, c, d] = bboxOf(g, [n]);
      return Math.max((c - a) * k * sx, (d - b) * sx);
    };
    const world = this._country === "XW";

    // Context / neighbour regions
    const ctxIds = Object.keys(g.context || {}).filter((n) => !dm[n] && visible(n));
    // grey world land first, then the Brazilian states, then the neighbour regions of the source
    const ctxOrdered = ctxIds.filter((n) => n.startsWith("w:"))
      .concat(ctxIds.filter((n) => n.startsWith("uf:")), ctxIds.filter((n) => !n.startsWith("w:") && !n.startsWith("uf:")));
    const ctx = ctxOrdered.map((n) => {
      const d = path(n), uf = n.startsWith("uf:");
      return uf
        ? `<path class="ctx uf" d="${d}"/>`
        : `<path class="ctx" d="${d}"/><path class="ctx-tex" d="${d}"/>`;
    }).join("");

    // Draw non-selected active regions first, selected last so its gold border & glow sit on top
    const drawOrder = drawn.filter((n) => n !== this._sel).concat(drawn.includes(this._sel) ? [this._sel] : []);

    // Pure-vector bathymetry / shallow-water coastal shelf shimmer (fast even with 85+ regions)
    const shelfPaths = ctxOrdered.concat(drawOrder).map((n) => path(n));
    const shelf = shelfPaths.map((d) => `<path class="shelf-outer" d="${d}"/>`).join("")
      + shelfPaths.map((d) => `<path class="shelf-inner" d="${d}"/>`).join("");

    // Subtle elevation shadow under data regions
    const regShadow = drawOrder.map((n) => `<path class="pv-sh" transform="translate(0,3)" d="${path(n)}"/>`).join("");

    const sel = drawOrder.map((n) => {
      const v = this._view(dm[n]), st = v.key, col = v.col;
      const isSel = n === this._sel;
      const cls = `pv ${isSel ? "sel" : ""}`;
      const d = path(n);
      let out = `<path class="${cls}" data-p="${esc(n)}" d="${d}" style="--c:url(#lg-${st});--cs:${col}"/>`;
      if (!isSel) out += `<path class="pv-rim" d="${d}"/>`;
      if (pxSize(n) < 8) {
        const c = centroid(g, n);
        if (c) {
          const [cx, cy] = P(c);
          out += `<circle class="${cls} isl" data-p="${esc(n)}" cx="${cx}" cy="${cy}" r="${isSel ? 6.5 : 5.5}" style="--c:url(#lg-${st});--cs:${col}"/>`;
        }
      }
      return out;
    }).join("");

    // Pill / badge labels with collision avoidance for ALL countries
    const placed = [];
    const collides = (box) => placed.some((q) => box[0] < q[2] && box[2] > q[0] && box[1] < q[3] && box[3] > q[1]);
    const boxFor = (cx, cy, pw, ph) => {
      const hw = pw / 2 + 2.5, hh = ph / 2 + 2.5;
      return [+cx - hw, +cy - hh, +cx + hw, +cy + hh];
    };
    const lblOrder = drawn.slice().sort((a, b) =>
      (b === this._sel) - (a === this._sel)
      || (this._view(dm[b]).rank - this._view(dm[a]).rank)
      || (pxSize(b) - pxSize(a))
    );
    const lblParts = this._country === "SG" ? [] : lblOrder.map((n) => {
      const c = centroid(g, n);
      if (!c) return "";
      const [cx, cy] = P(c), r = dm[n];
      const col = this._view(r).col;
      const big = n === this._sel;
      if (world && !big && pxSize(n) < 26) return "";

      const valTxt = String(world ? fmtN(r.a.cases_last_4_weeks) : r.a.cases_last_4_weeks);
      const canNm = big || W >= 520;
      const nmRaw = canNm ? String(pn(n) || "") : "";
      const valW = valTxt.length * (big ? 10.6 : 8.6);
      const nmW = canNm ? nmRaw.length * (big ? 6.5 : 5.8) : 0;

      const pwFull = Math.round((Math.max(valW, nmW) + (big ? 28 : 24)) * 10) / 10;
      const phFull = big ? (canNm ? 36 : 24) : (canNm ? 30 : 21);
      const pwCompact = Math.round((valW + (big ? 24 : 20)) * 10) / 10;
      const phCompact = big ? 24 : 21;

      let showNm = canNm, pw = pwFull, ph = phFull;
      if (big) {
        placed.push(boxFor(cx, cy, pw, ph));
      } else if (canNm && !collides(boxFor(cx, cy, pwFull, phFull))) {
        placed.push(boxFor(cx, cy, pwFull, phFull));
      } else if (!collides(boxFor(cx, cy, pwCompact, phCompact))) {
        showNm = false;
        pw = pwCompact;
        ph = phCompact;
        placed.push(boxFor(cx, cy, pw, ph));
      } else {
        return "";
      }

      const rx = big ? 7 : 6;
      const pxL = (-pw / 2).toFixed(1), pyT = (-ph / 2).toFixed(1);
      const barH = (ph - 8).toFixed(1);
      const valY = big ? (showNm ? -2 : 5.5) : (showNm ? -1.5 : 4.5);
      const nmY = big ? 11.5 : 9.5;
      const nmEl = showNm ? `<text class="nm" x="2.5" y="${nmY}">${esc(nmRaw)}</text>` : "";
      return `<g class="lb ${big ? "sel" : ""}" data-p="${esc(n)}" transform="translate(${cx},${cy})" style="--c:${col}"><rect class="pill" x="${pxL}" y="${pyT}" width="${pw}" height="${ph}" rx="${rx}"/><rect class="pill-bar" x="${(+pxL + 4).toFixed(1)}" y="${(+pyT + 4).toFixed(1)}" width="2.5" height="${barH}" rx="1.25"/><text class="cn" x="2.5" y="${valY}">${esc(valTxt)}</text>${nmEl}</g>`;
    });
    const lbl = lblParts.join("");

    // Singapore dengue clusters
    let clu = "";
    if (this._country === "SG" && this._clu) {
      clu = this._clu.attributes.dengue_clusters.map((cl) => {
        const rs = decode(cl.outline);
        if (!rs.length) return "";
        const d = rs.map((r) => "M" + r.map(P).map((q) => q.join(",")).join("L") + "Z").join("");
        const big = rs[0].reduce((m, q) => [m[0] + q[0] / rs[0].length, m[1] + q[1] / rs[0].length], [0, 0]);
        const [cx, cy] = P(big);
        const cases = Math.round(Number(cl.cases) || 0);
        const rad = Math.min(14, 4.5 + Math.sqrt(cases) * 1.6);
        return `<g class="clu"><path d="${d}"/><circle class="clu-halo" cx="${cx}" cy="${cy}" r="${(rad + 3.5).toFixed(1)}"/><circle class="clu-dot" cx="${cx}" cy="${cy}" r="${rad.toFixed(1)}"/><text x="${cx}" y="${(+cy + 3.2).toFixed(1)}">${cases}</text><title>${esc(cl.locality)} · ${cases}</title></g>`;
      }).join("");
    }

    // Luxury gold home beacon pin
    let pin = "";
    const h = this._hass.config;
    if (h && h.longitude != null && h.longitude > x0 && h.longitude < x1 && h.latitude > y0 && h.latitude < y1) {
      const [px, py] = P([h.longitude, h.latitude]);
      pin = `<g class="pin" transform="translate(${px},${py})"><circle class="pulse" r="6"/><circle class="pulse p2" r="6"/><circle class="halo" r="10.2"/><circle class="body" r="5.6"/><circle class="dot" r="2"/><circle class="spec" cx="-1.7" cy="-1.7" r="1"/></g>`;
    }

    // Subtle nautical graticule lines & gold frame ticks
    let ticks = "";
    const stepX = Math.max(40, Math.round(W / 6));
    for (let x = stepX; x < W - 12; x += stepX) {
      ticks += `<line class="grat" x1="${x}" y1="0" x2="${x}" y2="${H}"/><line class="tick" x1="${x}" y1="0" x2="${x}" y2="6"/><line class="tick" x1="${x}" y1="${H - 6}" x2="${x}" y2="${H}"/>`;
    }
    const stepY = Math.max(40, Math.round(H / 4));
    for (let y = stepY; y < H - 12; y += stepY) {
      ticks += `<line class="grat" x1="0" y1="${y}" x2="${W}" y2="${y}"/><line class="tick" x1="0" y1="${y}" x2="6" y2="${y}"/><line class="tick" x1="${W - 6}" y1="${y}" x2="${W}" y2="${y}"/>`;
    }

    return `<svg viewBox="0 0 ${W} ${H}" preserveAspectRatio="xMidYMid meet">
      <defs>
        <radialGradient id="sea" cx="44%" cy="50%" r="76%"><stop offset="0%" stop-color="#112e45"/><stop offset="52%" stop-color="#0a1e30"/><stop offset="100%" stop-color="#040b14"/></radialGradient>
        <radialGradient id="vignette" cx="50%" cy="50%" r="74%"><stop offset="56%" stop-color="#02060c" stop-opacity="0"/><stop offset="100%" stop-color="#010408" stop-opacity=".64"/></radialGradient>
        <linearGradient id="ctxLand" x1="0" y1="0" x2="1" y2="1"><stop offset="0%" stop-color="#28323d"/><stop offset="100%" stop-color="#181f27"/></linearGradient>
        <pattern id="landTex" width="7" height="7" patternUnits="userSpaceOnUse" patternTransform="rotate(32)"><line x1="0" y1="0" x2="0" y2="7" stroke="rgba(255,255,255,.045)" stroke-width="1"/></pattern>
        <linearGradient id="lg-low" x1="0" y1="0" x2=".3" y2="1"><stop offset="0%" stop-color="#5ecbf8" stop-opacity=".56"/><stop offset="100%" stop-color="#1d6d96" stop-opacity=".44"/></linearGradient>
        <linearGradient id="lg-normal" x1="0" y1="0" x2=".3" y2="1"><stop offset="0%" stop-color="#6fd073" stop-opacity=".56"/><stop offset="100%" stop-color="#236a35" stop-opacity=".44"/></linearGradient>
        <linearGradient id="lg-elevated" x1="0" y1="0" x2=".3" y2="1"><stop offset="0%" stop-color="#ffc933" stop-opacity=".60"/><stop offset="100%" stop-color="#9e6400" stop-opacity=".46"/></linearGradient>
        <linearGradient id="lg-high" x1="0" y1="0" x2=".3" y2="1"><stop offset="0%" stop-color="#f46562" stop-opacity=".60"/><stop offset="100%" stop-color="#8b2022" stop-opacity=".46"/></linearGradient>
        <linearGradient id="lg-r-low" x1="0" y1="0" x2=".3" y2="1"><stop offset="0%" stop-color="#6fd073" stop-opacity=".56"/><stop offset="100%" stop-color="#236a35" stop-opacity=".44"/></linearGradient>
        <linearGradient id="lg-r-moderate" x1="0" y1="0" x2=".3" y2="1"><stop offset="0%" stop-color="#ffc933" stop-opacity=".60"/><stop offset="100%" stop-color="#9e6400" stop-opacity=".46"/></linearGradient>
        <linearGradient id="lg-r-high" x1="0" y1="0" x2=".3" y2="1"><stop offset="0%" stop-color="#ffa040" stop-opacity=".62"/><stop offset="100%" stop-color="#a34a00" stop-opacity=".48"/></linearGradient>
        <linearGradient id="lg-r-very_high" x1="0" y1="0" x2=".3" y2="1"><stop offset="0%" stop-color="#f4514e" stop-opacity=".64"/><stop offset="100%" stop-color="#7f1416" stop-opacity=".50"/></linearGradient>
        <linearGradient id="lg-unknown" x1="0" y1="0" x2=".3" y2="1"><stop offset="0%" stop-color="#8aa3b0" stop-opacity=".46"/><stop offset="100%" stop-color="#3e515c" stop-opacity=".38"/></linearGradient>
        <radialGradient id="goldPin" cx="35%" cy="30%" r="70%"><stop offset="0%" stop-color="#f5df8b"/><stop offset="55%" stop-color="#d4af37"/><stop offset="100%" stop-color="#9a7716"/></radialGradient>
        <linearGradient id="cluGrad" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stop-color="#ff6b66" stop-opacity=".55"/><stop offset="100%" stop-color="#b71c1c" stop-opacity=".42"/></linearGradient>
        <filter id="selGlow" x="-22%" y="-22%" width="144%" height="144%"><feGaussianBlur stdDeviation="3.4" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>
        <filter id="pillShadow" x="-20%" y="-30%" width="140%" height="160%"><feDropShadow dx="0" dy="2" stdDeviation="2.5" flood-color="#000" flood-opacity=".55"/></filter>
      </defs>
      <rect width="${W}" height="${H}" fill="url(#sea)"/>
      <g>${ticks}</g>
      <g>${shelf}</g>
      <g>${ctx}</g>
      <g>${regShadow}${sel}</g>
      <g>${clu}</g>
      <g>${lbl}</g>
      ${pin}
      <rect width="${W}" height="${H}" fill="url(#vignette)" pointer-events="none"/>
      <rect class="map-frame" x=".5" y=".5" width="${W - 1}" height="${H - 1}" rx="12"/>
    </svg>`;
  }
  _detail(r, T, pn, dn) {
    const a = r.a, col = this._view(r).col;
    const exp = a.expected_last_4_weeks;
    const arrow = { rising: "↗", falling: "↘", steady: "→" }[a.trend] || "";
    const wc = a.weekly_cases || [], md = a.weekly_median || [];
    const max = Math.max(1, ...wc.map((v) => v || 0), ...md.map((v) => v || 0));
    const bw = 100 / Math.max(1, wc.length);
    const bars = wc.map((v, i) => {
      const h = ((v || 0) / max) * 46;
      const last4 = i >= wc.length - 4;
      return `<rect x="${(i * bw + bw * 0.18).toFixed(2)}" y="${(50 - h).toFixed(2)}" width="${(bw * 0.64).toFixed(2)}" height="${h.toFixed(2)}" rx="0.8" fill="${last4 ? col : "rgba(255,255,255,.22)"}"/>`;
    }).join("");
    const hasMedian = md.some((v) => v != null);
    const line = hasMedian ? md.map((v, i) => `${i ? "L" : "M"}${(i * bw + bw / 2).toFixed(2)},${(50 - ((v || 0) / max) * 46).toFixed(2)}`).join("") : "";
    const yl = a.cases_same_period_last_year;
    const medLabel = a.monthly ? T.avgSeason : a.baseline === "recent" ? "" : (a.baseline_n >= 5 ? T.median : T.medianN.replace("{n}", String(a.baseline_n)));
    const usual = exp == null ? `<span class="pend">${esc(T.collecting)}</span>`
      : `${esc(a.baseline === "recent" ? T.recent : T.usual)} ≈ ${esc(a.monthly ? fmtN(exp) : exp)}${a.ratio != null ? ` · ×${esc(a.ratio)}` : ""}${this._colorBy === "risk" ? ` · ${esc(T.lvl[r.state])}` : ""}`;
    const sub = this._lang === "th" ? a.name : a.local;
    return `<div class="det" style="--c:${col}">
      <div class="dh"><div><b>${esc(pn(a.region))}</b><span>${esc(sub && sub !== pn(a.region) ? sub : "")}</span></div>
        <span class="badge" data-more="${esc(r.id)}">${esc(this._colorBy === "risk" ? (a.risk ? T.riskLvl[a.risk] : T.lvl.unknown) : T.lvl[r.state])}</span></div>
      <div class="big"><b>${esc(a.monthly ? fmtN(a.cases_last_4_weeks) : a.cases_last_4_weeks)}</b><span>${esc(a.monthly ? T.casesM : exp == null && a.baseline === "recent" ? T.soFar : T.cases4)}${a.monthly && a.estimated ? ` <i class="est">${ic("estimate")}${esc(T.est)}</i>` : ""}<br><em>${usual} · ${a.trend === "rising" ? ic("trend_up") : a.trend === "falling" ? ic("trend_down") : arrow} ${esc(T.trend[a.trend] || "")}</em></span></div>
      ${this._rateLine(a, T)}
      <div class="chart"><svg viewBox="0 0 100 52" preserveAspectRatio="none">${bars}${line ? `<path d="${line}" class="med"/>` : ""}</svg>
        <div class="cl"><span>${esc(a.monthly ? T.months12 : T.weeks12)}</span>${medLabel && hasMedian ? `<span><i class="mdl"></i>${esc(medLabel)}</span>` : ""}</div></div>
      ${a.monthly ? this._seasonLine(a, T) : ""}
      <div class="yr"><span><b>${a.cases_this_year}</b> ${esc(T.year)}</span>${yl != null ? `<span>${Math.round(yl)} ${esc(T.sameLast)}</span>` : ""}</div>
      ${a.monthly && this._tripSel ? this._tripButton(a, T) : ""}
    </div>`;
  }

  _rateLine(a, T) {
    if (a.rate == null) return `<div class="rate"><i style="background:${LEVEL_COLOR.unknown}"></i><span>${esc(T.risk)}: ${esc(T.noPop)}</span></div>`;
    const r = fmtRate(a.rate);
    const k = a.risk;
    return `<div class="rate"><i style="background:${k ? RISK_COLOR[k] : LEVEL_COLOR.unknown}"></i><span>${esc((a.monthly ? T.rateLineM : T.rateLine).replace("{r}", r))}</span>${k ? `<b style="color:${RISK_COLOR[k]}">${esc(T.risk)}: ${esc(T.riskLvl[k])}</b>` : ""}</div>`;
  }

  _spark(a) {
    const v = (a.weekly_cases || []).slice(-12).map((x) => (x == null ? null : Math.max(0, x)));
    if (v.filter((x) => x != null).length < 2) return `<span class="spk"></span>`;
    const max = Math.max(1, ...v.map((x) => x || 0));
    const step = 60 / Math.max(1, v.length - 1);
    const pts = v.map((x, i) => [(i * step).toFixed(1), (17 - ((x || 0) / max) * 15).toFixed(1)]);
    const col = { rising: "#ef5350", falling: "#66bb6a" }[a.trend] || "#9aa7b4";
    const line = pts.map((q, i) => `${i ? "L" : "M"}${q[0]},${q[1]}`).join("");
    return `<span class="spk"><svg viewBox="0 0 60 18" preserveAspectRatio="none"><path d="${line}L60,18L0,18Z" fill="${col}" fill-opacity=".16"/><path d="${line}" fill="none" stroke="${col}" stroke-width="1.4" vector-effect="non-scaling-stroke" stroke-linejoin="round"/><circle cx="${pts[pts.length - 1][0]}" cy="${pts[pts.length - 1][1]}" r="1.6" fill="${col}"/></svg></span>`;
  }

  _monthName(m, y) {
    const d = new Date(Date.UTC(y || 2026, (m || 1) - 1, 15));
    return d.toLocaleDateString(this._hass.locale.language, y ? { month: "short", year: "numeric" } : { month: "long" });
  }

  _seasonLine(a, T) {
    if (a.season_share == null && !a.season) return "";
    const pct = a.season_share != null ? Math.round(a.season_share * 100) : null;
    const sc = a.season ? SEASON_COLOR[a.season] : "rgba(255,255,255,.4)";
    const so = a.season_cases != null && a.season_expected != null
      ? T.seasonSoFar.replace("{a}", fmtN(a.season_cases)).replace("{b}", fmtN(a.season_expected)) : "";
    return `<div class="sea"><div class="sh"><span>${ic("season")}${esc(T.season)}</span>${a.season ? `<b style="color:${sc}">${ic(SEASON_ICON[a.season])}${esc(T.seasonState[a.season])}</b>` : ""}</div>
      ${pct != null ? `<div class="sbar"><i style="width:${Math.min(100, pct)}%;background:${sc}"></i></div><div class="sl"><span>${esc(T.seasonLine.replace("{p}", String(pct)))}</span><span>${esc(so)}</span></div>` : ""}</div>`;
  }

  _tripButton(a, T) {
    const on = this._tripSel && this._tripSel.state === a.nameEn;
    return `<button class="tripbtn ${on ? "on" : ""}" data-trip="${esc(a.nameEn)}">${ic("trip")}${esc(on ? T.tripOn : T.tripSet)}</button>`;
  }

  _tripPanel(T, dm) {
    const s = this._trip;
    if (!s) return "";
    const a = s.attributes;
    const month = Math.min(12, Math.max(1, parseInt(a.travel_month, 10) || 1));
    const col = SEASON_COLOR[s.state];
    const by = a.typical_cases_by_month || {};
    const vals = Array.from({ length: 12 }, (_, i) => Number(by[i + 1] ?? by[String(i + 1)]) || 0);
    const max = Math.max(1, ...vals);
    const bars = vals.map((v, i) => {
      const h = (v / max) * 30;
      return `<rect x="${(i * 100 / 12 + 1).toFixed(2)}" y="${(32 - h).toFixed(2)}" width="${(100 / 12 - 2).toFixed(2)}" height="${h.toFixed(2)}" rx="0.8" fill="${i + 1 === month ? col : "rgba(255,255,255,.2)"}"/>`;
    }).join("");
    const lvl = LEVEL_COLOR[a.current_level] ? a.current_level : null;
    const iso = word(a.destination_code);
    const mName = this._monthName(month);
    return `<div class="trip" style="--c:${col}">
      <div class="th"><span>${ic("trip", "ic ic-l")}${esc(T.trip)}</span><b ${dm[iso] ? `data-p="${esc(iso)}"` : ""}>${esc(regionName(this._lang, a.destination_iso2, a.destination || ""))}</b></div>
      <div class="tr"><span class="badge">${ic(SEASON_ICON[s.state])}${esc(T.seasonState[s.state])}</span><em>${esc(T.tripMonth.replace("{m}", mName))}</em>
        ${lvl ? `<span class="now"><i style="background:${LEVEL_COLOR[lvl]}"></i>${esc(T.tripNow)}: ${esc(T.lvl[lvl])}${a.current_ratio != null ? ` ×${Number(a.current_ratio)}` : ""}</span>` : ""}</div>
      <svg viewBox="0 0 100 34" preserveAspectRatio="none">${bars}</svg>
      <div class="cl"><span>${esc(T.avgSeason)}</span><span>${Array.isArray(a.peak_months) && a.peak_months.length ? `${esc(T.peakMonths)}: ${a.peak_months.map((m) => esc(this._monthName(Number(m)).slice(0, 3))).join(", ")}` : ""}</span></div>
    </div>`;
  }

  _clusterLine(T) {
    const s = this._clu;
    if (!s) return "";
    const a = s.attributes;
    const n = Math.round(Number(a.cases_in_clusters) || 0), c = Math.round(Number(s.state) || 0);
    const km = Number(a.nearest_cluster_km);
    return `<div class="clus"><b>${ic("cluster")}${esc(T.clusters)}</b><span>${esc(T.clusterCases.replace("{n}", String(n)).replace("{c}", String(c)))}</span>
      ${Number.isFinite(km) && km < 60 && a.nearest_cluster ? `<em>${esc(T.nearest.replace("{km}", km.toFixed(1)).replace("{loc}", String(a.nearest_cluster)))}</em>` : ""}</div>`;
  }

  _ranking(dm, names, T, pn) {
    const risk = this._colorBy === "risk";
    let rows = names.slice().sort((a, b) => (this._view(dm[b]).rank - this._view(dm[a]).rank)
      || (risk ? (dm[b].a.rate || 0) - (dm[a].a.rate || 0) : (dm[b].a.ratio || 0) - (dm[a].a.ratio || 0)));
    // long lists (the world source): the 12 highest and the selected one
    if (rows.length > 14) rows = rows.slice(0, 12).concat(rows.slice(12).filter((n) => n === this._sel));
    return `<div class="rk">${rows.map((n) => {
      const r = dm[n], a = r.a, col = this._view(r).col;
      const exp = a.expected_last_4_weeks;
      const cases = esc(a.monthly ? fmtN(a.cases_last_4_weeks) : a.cases_last_4_weeks);
      const value = risk
        ? `${cases}${a.rate != null ? `<small> · ${esc(fmtRate(a.rate))}</small>` : ""}`
        : `${cases}${exp != null ? `<small>/${esc(a.monthly ? fmtN(exp) : Math.round(exp))}</small>` : ""}`;
      return `<div class="row ${n === this._sel ? "on" : ""}" data-p="${esc(n)}"><span class="rn"><i style="background:${col}"></i>${esc(pn(n))}</span>
        ${this._spark(a)}
        <span class="rv" style="color:${col}">${value}</span></div>`;
    }).join("")}</div>`;
  }
}

const CSS = `
:host { --gold: #d4af37; }
ha-card { overflow: hidden; background: linear-gradient(160deg, #15161a 0%, #101114 100%); border: 1px solid rgba(212,175,55,.18); }
.mw { padding: 14px; color: #e8e8ea; font-family: var(--primary-font-family, Roboto, sans-serif); container-type: inline-size; }
.mw.empty { display: flex; align-items: center; gap: 12px; opacity: .8; }
.hd { display: flex; align-items: center; gap: 12px; }
.logo { width: 46px; height: 46px; filter: drop-shadow(0 2px 6px rgba(239,83,80,.35)); }
.ttl { flex: 1; min-width: 0; display: flex; flex-direction: column; }
.ttl b { font-size: 17px; letter-spacing: .02em; color: var(--gold); }
.ttl span { font-size: 12px; opacity: .65; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.loc { display: flex; align-items: center; gap: 8px; margin: 2px 0 10px; font-size: 12.5px; }
.loc i { width: 9px; height: 9px; border-radius: 50%; flex: none; }
.loc span { opacity: .8; }
.loc em { margin-left: auto; font-style: normal; opacity: .6; font-size: 11.5px; }
.wk { display: flex; flex-direction: column; align-items: flex-end; font-size: 11.5px; opacity: .8; }
.wk b { font-size: 13px; color: #fff; }
.tabs { display: flex; gap: 6px; margin: 12px 0 10px; flex-wrap: wrap; }
.tab { display: flex; align-items: center; gap: 6px; padding: 6px 11px; border-radius: 999px; border: 1px solid rgba(255,255,255,.1); background: rgba(255,255,255,.03); color: #ddd; font: inherit; font-size: 12.5px; cursor: pointer; transition: all .2s; }
.tab i { width: 8px; height: 8px; border-radius: 50%; box-shadow: 0 0 6px currentColor; }
.tab span { opacity: .55; font-size: 11px; }
.tab.on { border-color: var(--gold); background: rgba(212,175,55,.12); color: #fff; }
.body { display: grid; grid-template-columns: 1fr; gap: 12px; }
@container (min-width: 620px) {
  .body { grid-template-columns: 1.35fr 1fr; }
  .body .map { height: auto; min-height: clamp(var(--mh), 34cqw, 640px); }
}

.map {
  position: relative;
  height: var(--mh);
  border-radius: 14px;
  overflow: hidden;
  border: 1px solid rgba(212, 175, 55, .20);
  background: #040b14;
  box-shadow:
    inset 0 1px 0 rgba(255, 255, 255, .05),
    inset 0 0 36px rgba(0, 0, 0, .55),
    0 12px 32px rgba(0, 0, 0, .38);
}

.map svg {
  position: absolute;
  inset: 0;
  width: 100%;
  height: 100%;
  display: block;
}

.nodata {
  position: absolute;
  inset: 0;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 12px;
  letter-spacing: .04em;
  color: rgba(255, 255, 255, .52);
}

.grat {
  stroke: #7db9e1;
  stroke-opacity: .05;
  stroke-width: .7;
  stroke-dasharray: 2 5;
  pointer-events: none;
}

.tick {
  stroke: var(--gold, #d4af37);
  stroke-opacity: .28;
  stroke-width: 1;
  pointer-events: none;
}

.map-frame {
  fill: none;
  stroke: var(--gold, #d4af37);
  stroke-opacity: .18;
  stroke-width: 1;
  pointer-events: none;
}

.shelf-outer {
  fill: none;
  stroke: #246f99;
  stroke-opacity: .13;
  stroke-width: 14;
  stroke-linejoin: round;
  stroke-linecap: round;
  pointer-events: none;
}

.shelf-inner {
  fill: none;
  stroke: #3ea3d4;
  stroke-opacity: .16;
  stroke-width: 5.5;
  stroke-linejoin: round;
  stroke-linecap: round;
  pointer-events: none;
}

.ctx {
  fill: url(#ctxLand);
  stroke: #3b4856;
  stroke-width: .9;
  stroke-linejoin: round;
}

.ctx-tex {
  fill: url(#landTex);
  stroke: none;
  pointer-events: none;
}

.ctx.uf {
  fill: #151b22;
  stroke: #2c3642;
  stroke-width: 1.1;
}

.pv-sh {
  fill: #010408;
  fill-opacity: .5;
  pointer-events: none;
}

.pv {
  fill: var(--c);
  fill-opacity: .9;
  stroke: var(--cs, var(--c));
  stroke-width: 1.35;
  stroke-linejoin: round;
  cursor: pointer;
  transition: fill-opacity .2s ease, stroke .2s ease, stroke-width .2s ease, filter .2s ease;
}

.pv-rim {
  fill: none;
  stroke: rgba(255, 255, 255, .14);
  stroke-width: .6;
  stroke-linejoin: round;
  pointer-events: none;
}

.pv:hover {
  fill-opacity: 1;
  stroke: rgba(255, 255, 255, .72);
  stroke-width: 1.7;
}

.pv.sel {
  fill-opacity: 1;
  stroke: var(--gold, #d4af37);
  stroke-width: 2.3;
  filter: url(#selGlow);
}

.pv.isl {
  stroke-width: 1.9;
  fill-opacity: 1;
}

.pv.isl.sel {
  stroke: var(--gold, #d4af37);
  stroke-width: 2.4;
}

.lb {
  cursor: pointer;
  text-anchor: middle;
  transition: transform .18s ease, opacity .18s ease;
}

.lb .pill {
  fill: rgba(7, 13, 21, .86);
  stroke: var(--c);
  stroke-opacity: .62;
  stroke-width: 1;
  transition: fill .18s ease, stroke-opacity .18s ease;
}

.lb .pill-bar {
  fill: var(--c);
}

.lb .cn {
  font-size: 13.5px;
  font-weight: 700;
  fill: #f4f7fa;
  font-variant-numeric: tabular-nums;
  letter-spacing: .01em;
}

.lb .nm {
  font-size: 8.8px;
  font-weight: 600;
  fill: rgba(213, 224, 234, .88);
  letter-spacing: .05em;
  text-transform: uppercase;
}

.lb:hover .pill {
  fill: rgba(11, 19, 30, .95);
  stroke-opacity: .95;
}

.lb.sel .pill {
  fill: rgba(12, 16, 22, .94);
  stroke: var(--gold, #d4af37);
  stroke-opacity: .94;
  stroke-width: 1.4;
  filter: url(#pillShadow);
}

.lb.sel .pill-bar {
  fill: var(--gold, #d4af37);
}

.lb.sel .cn {
  font-size: 17px;
  fill: var(--gold, #d4af37);
}

.lb.sel .nm {
  font-size: 9.8px;
  font-weight: 600;
  fill: #ffffff;
  letter-spacing: .06em;
}

.pin {
  pointer-events: none;
}

.pin .halo {
  fill: rgba(212, 175, 55, .16);
  stroke: rgba(212, 175, 55, .48);
  stroke-width: .9;
}

.pin .body {
  fill: url(#goldPin);
  stroke: #090d12;
  stroke-width: 1.8;
}

.pin .dot {
  fill: #090d12;
  stroke: none;
}

.pin .spec {
  fill: rgba(255, 250, 224, .8);
  stroke: none;
}

.pin .pulse {
  fill: none;
  stroke: var(--gold, #d4af37);
  stroke-width: 1.4;
  animation: mwPulse 2.6s cubic-bezier(.16, 1, .3, 1) infinite;
  transform-box: fill-box;
  transform-origin: center;
}

.pin .pulse.p2 {
  animation-delay: 1.3s;
}

@keyframes mwPulse {
  0% { transform: scale(.9); opacity: .82; }
  100% { transform: scale(3.4); opacity: 0; }
}

.clu path {
  fill: url(#cluGrad);
  stroke: #ff6f6a;
  stroke-width: 1.15;
  stroke-linejoin: round;
}

.clu .clu-halo {
  fill: rgba(239, 83, 80, .18);
  stroke: rgba(255, 111, 106, .45);
  stroke-width: .8;
}

.clu .clu-dot {
  fill: #d93f3b;
  stroke: #0b0f14;
  stroke-width: 1.3;
}

.clu text {
  font-size: 9px;
  font-weight: 700;
  fill: #fff;
  text-anchor: middle;
  font-variant-numeric: tabular-nums;
  pointer-events: none;
}

.clus {
  display: flex;
  flex-direction: column;
  gap: 2px;
  padding: 8px 12px;
  border-radius: 10px;
  background: rgba(239, 83, 80, .08);
  border: 1px solid rgba(239, 83, 80, .3);
  font-size: 12px;
}

.clus b { color: #ef5350; }
.clus em { font-style: normal; opacity: .7; font-size: 11.5px; }

@media (prefers-reduced-motion: reduce) {
  .pv, .lb, .lb .pill { transition: none !important; }
  .pin .pulse { animation: none !important; opacity: 0 !important; }
}
.cty { display: flex; gap: 6px; margin: 10px 0 0; flex-wrap: wrap; }
.cty button { padding: 4px 10px; border-radius: 8px; border: 1px solid rgba(255,255,255,.1); background: transparent; color: #ccc; font: inherit; font-size: 12px; cursor: pointer; }
.cty button.on { border-color: var(--gold); color: #fff; background: rgba(212,175,55,.1); }
.pend { font-size: 11px; opacity: .6; font-style: italic; }
.side { display: flex; flex-direction: column; gap: 10px; }
.det { border-radius: 12px; padding: 12px; background: linear-gradient(135deg, color-mix(in srgb, var(--c) 16%, #17181c), #141518 70%); border: 1px solid color-mix(in srgb, var(--c) 45%, transparent); }
.dh { display: flex; justify-content: space-between; align-items: flex-start; gap: 8px; }
.dh div { display: flex; flex-direction: column; }
.dh b { font-size: 16px; }
.dh span { font-size: 12px; opacity: .6; }
.badge { padding: 4px 10px; border-radius: 999px; background: var(--c); color: #111; font-weight: 700; font-size: 12px; cursor: pointer; white-space: nowrap; }
.big { display: flex; align-items: center; gap: 10px; margin: 8px 0 6px; }
.big b { font-size: 40px; line-height: 1; color: var(--c); font-weight: 700; }
.big span { font-size: 12.5px; opacity: .9; line-height: 1.35; }
.big em { font-style: normal; opacity: .65; font-size: 11.5px; }
.chart svg { width: 100%; height: 64px; display: block; }
.chart .med { fill: none; stroke: var(--gold); stroke-width: .8; stroke-dasharray: 2 1.2; vector-effect: non-scaling-stroke; }
.cl { display: flex; justify-content: space-between; font-size: 10.5px; opacity: .55; margin-top: 2px; }
.mdl { display: inline-block; width: 12px; border-top: 2px dashed var(--gold); vertical-align: middle; margin-right: 4px; }
.yr { display: flex; justify-content: space-between; gap: 8px; margin-top: 8px; font-size: 11.5px; opacity: .8; flex-wrap: wrap; }
.yr b { color: #fff; font-size: 13px; }
.rk { display: flex; flex-direction: column; gap: 2px; }
.row { display: grid; grid-template-columns: minmax(80px, 1.1fr) minmax(48px, 1fr) auto; align-items: center; gap: 8px; padding: 5px 8px; border-radius: 8px; cursor: pointer; font-size: 12.5px; }
.rn { display: flex; align-items: center; gap: 6px; min-width: 0; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.rn i { width: 7px; height: 7px; border-radius: 50%; flex: none; }
.spk { display: block; height: 18px; min-width: 40px; }
.spk svg { width: 100%; height: 18px; display: block; overflow: visible; }
.mode { display: flex; margin-left: auto; border: 1px solid rgba(255,255,255,.12); border-radius: 999px; overflow: hidden; }
.mode button { padding: 5px 10px; border: none; background: transparent; color: #bbb; font: inherit; font-size: 11.5px; cursor: pointer; }
.mode button.on { background: rgba(212,175,55,.16); color: #fff; box-shadow: inset 0 0 0 1px var(--gold); border-radius: 999px; }
.rate { display: flex; align-items: center; gap: 7px; flex-wrap: wrap; font-size: 11.5px; margin: 2px 0 6px; }
.rate i { width: 8px; height: 8px; border-radius: 50%; flex: none; }
.rate span { opacity: .75; }
.rate b { margin-left: auto; font-size: 12px; }
.lg small { opacity: .7; margin-left: 2px; }
.lg .per { opacity: .8; }
.row:hover, .row.on { background: rgba(255,255,255,.05); }
.row.on .rn { color: var(--gold); }
.bar { position: relative; height: 6px; border-radius: 3px; background: rgba(255,255,255,.07); overflow: hidden; }
.bar i { position: absolute; left: 0; top: 0; bottom: 0; border-radius: 3px; }
.bar u { position: absolute; left: 40%; top: -2px; bottom: -2px; border-left: 1px dashed rgba(212,175,55,.7); }
.rv { font-weight: 700; font-variant-numeric: tabular-nums; }
.rv small { opacity: .5; font-weight: 400; }
.ic { width: 18px; height: 18px; vertical-align: -4px; margin-right: 5px; flex: none; }
.ic.ic-l { width: 22px; height: 22px; vertical-align: -6px; }
.badge .ic { width: 16px; height: 16px; vertical-align: -3px; margin-right: 4px; }
.big em .ic { width: 15px; height: 15px; vertical-align: -3px; margin-right: 2px; }
.est .ic { width: 12px; height: 12px; vertical-align: -2px; margin-right: 3px; }
.cty .ic { width: 15px; height: 15px; vertical-align: -3px; }
.est { font-style: normal; font-size: 10px; padding: 1px 6px; border-radius: 6px; border: 1px dashed rgba(255,255,255,.4); opacity: .8; }
.sea { margin-top: 8px; }
.sh, .th { display: flex; justify-content: space-between; align-items: baseline; font-size: 12px; }
.sh span, .th span { opacity: .7; }
.sbar { height: 6px; border-radius: 3px; background: rgba(255,255,255,.08); overflow: hidden; margin: 5px 0 3px; }
.sbar i { display: block; height: 100%; border-radius: 3px; }
.sl { display: flex; justify-content: space-between; gap: 8px; font-size: 10.5px; opacity: .6; flex-wrap: wrap; }
.tripbtn { margin-top: 10px; width: 100%; padding: 7px; border-radius: 9px; border: 1px solid rgba(212,175,55,.4); background: rgba(212,175,55,.08); color: #eee; font: inherit; font-size: 12.5px; cursor: pointer; }
.tripbtn.on { border-color: var(--gold); background: rgba(212,175,55,.2); color: #fff; }
.trip { border-radius: 12px; padding: 10px 12px; border: 1px solid color-mix(in srgb, var(--c) 45%, transparent); background: linear-gradient(135deg, color-mix(in srgb, var(--c) 12%, #17181c), #141518 70%); }
.trip .th b { font-size: 14px; cursor: pointer; }
.trip .tr { display: flex; align-items: center; gap: 8px; margin: 6px 0; flex-wrap: wrap; font-size: 12px; }
.trip .tr em { font-style: normal; opacity: .7; }
.trip .now { margin-left: auto; display: flex; align-items: center; gap: 5px; opacity: .85; }
.trip .now i { width: 8px; height: 8px; border-radius: 50%; }
.trip svg { width: 100%; height: 40px; display: block; }
.ft { display: flex; justify-content: space-between; gap: 10px; margin-top: 10px; font-size: 10.5px; opacity: .55; flex-wrap: wrap; }
.lg { display: flex; gap: 10px; flex-wrap: wrap; }
.lg i { display: inline-block; width: 8px; height: 8px; border-radius: 2px; margin-right: 4px; }
`;

customElements.define("mosquito-watch-card", MosquitoWatchCard);
window.customCards = window.customCards || [];
window.customCards.push({
  type: "mosquito-watch-card",
  name: "Mosquito Watch",
  description: "Map of dengue, West Nile, malaria, chikungunya and Zika per region: risk per 100,000 inhabitants or against the years before - Thailand, Brazil, Malaysia, Singapore, United States and 85 countries worldwide (Mosquito Watch).",
  preview: true,
  documentationURL: "https://github.com/mb26-dev/ha-mosquito-watch",
});
console.info(`%c MOSQUITO-WATCH-CARD %c ${MW_VERSION} `, "background:#ef5350;color:#fff;font-weight:700", "background:#222;color:#d4af37");
