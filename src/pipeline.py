"""Normalization, deduplication, OPSEC filtering, entity tagging, history & scoring pipeline.

Produces:
- data/signals_live.json
- data/signals_live.csv
- data/history.json
- data/stats.json
"""

from __future__ import annotations

import csv
import datetime as dt
import json
import re
import sys
import unicodedata
from collections import Counter
from pathlib import Path
from typing import Any

from collect_tenders import collect_all

ROOT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT_DIR / "data"
DENYLIST_PATH = ROOT_DIR.parent / "00_SHARED_CORE" / "opsec_denylist.txt"

SECTOR_KEYWORDS: dict[str, list[str]] = {
    "Defense & Dual-Use": [
        "defense",
        "defence",
        "defens",
        "securit",
        "security",
        "drone",
        "uav",
        "radar",
        "militaire",
        "military",
        "arme",
        "surveillance",
        "cyberdefense",
        "nato",
        "otan",
        "tactique",
        "blind",
        "munitions",
        "souverainete",
        "base de defense",
        "edip",
        "edf",
        "dual-use",
        "cfsp",
    ],
    "AI & Cyber": [
        "cyber",
        "intelligence artificielle",
        "artificial intelligence",
        " ai ",
        "ia ",
        "donnee",
        "data",
        "cloud",
        "logiciel",
        "software",
        "numerique",
        "digital",
        "algorithm",
        "siem",
        "crypt",
        "network",
        "reseau",
        "platform",
        "eccc",
        "cyber hub",
    ],
    "Semiconductors & Critical Tech": [
        "semi-conduct",
        "semiconduct",
        "electronique",
        "electronic",
        "optique",
        "optic",
        "photon",
        "capteur",
        "sensor",
        "quantique",
        "quantum",
        "telecom",
        "radio",
        "wafer",
        "gallium",
        "germanium",
        "silicon",
        "microelectron",
        "composant",
        "laser",
        "satellite",
        "spatial",
        "space",
        "critical raw",
        "critical minerals",
        "chips",
        "entity list",
        "export administration",
        "eee components",
    ],
    "Energy & Sovereignty": [
        "energie",
        "energy",
        "france 2030",
        "hydrogene",
        "hydrogen",
        "batter",
        "nucleair",
        "nuclear",
        "decarbon",
        "industrie",
        "industrial",
        "souverain",
        "sovereign",
        "electri",
        "renouvel",
        "renewable",
        "photovolt",
        "grid",
        "solaire",
        "solar",
        "eolien",
        "wind",
    ],
}

HIGH_VALUE_TERMS = [
    "france 2030",
    "semi-conduct",
    "semiconduct",
    "intelligence artificielle",
    "artificial intelligence",
    "cyber",
    "defense",
    "defence",
    "drone",
    "radar",
    "souverain",
    "sovereign",
    "quantique",
    "quantum",
    "hydrogene",
    "hydrogen",
    "decarbon",
    "nucleair",
    "nuclear",
    "dual-use",
    "optique",
    "photon",
    "capteur",
    "sensor",
    "electronique",
    "electronic",
    "cloud",
    "batter",
    "satellite",
    "edip",
    "edf",
    "entity list",
    "critical raw",
    "critical minerals",
    "gallium",
    "chips",
    "space",
]

NOISE_EXCLUSION_PATTERNS: tuple[str, ...] = (
    "vetements de travail",
    "vetement de travail",
    "chaussures de securite",
    "amiante",
    "demi-pension",
    "restauration scolaire",
    "cantine",
    "nettoyage",
    "espaces verts",
    "voirie",
    "college",
    "lycee",
    "ecole ",
    "creche",
    "ehpad",
    "plomberie",
    "peinture",
    "menuiserie",
    "rehabilitation du batiment",
    "archivage electronique",
    "parapheur electronique",
    "securite incendie",
    "fire engine",
    "loschgruppenfahrzeug",
    "feuerwehr",
    "gardiennage",
    "blanchisserie",
    "dechet",
    "ordures",
    "camping",
    "piscine",
    "cvc",
    "fetes de",
    "chauffage urbain",
    "prises de vue",
    "enseignement",
    "berceaux",
    "cheques",
    "cartes cadeaux",
    "depoussierage",
    "archives",
    "bennes",
    "touristique",
    "vetements professionnels",
    "sspi",
    "brancard",
    "restauration",
    "toiture",
    "couvertures",
    "assurances",
    "assurance ",
    "dommages aux biens",
    "flotte automobile",
    "montage et demontage du stand",
    "stand du departement",
    "salon international",
    "evenementiel",
)

HORIZON_EXCLUSION_PATTERNS: tuple[str, ...] = (
    "farm2fork",
    "antarctica",
    "southern ocean",
    "clinical decision",
    "virtual human twins",
    "soil",
    "forest",
    "fisheries",
    "biodiversity",
    "nutrition",
    "cancer",
    "agriculture",
    "food",
    "livestock",
    "animal",
)

STRATEGIC_BOAMP_TERMS: tuple[str, ...] = (
    "drone", "radar", "militaire", "balistique", "optronique", "defense",
    "anti-drone", "c-uas", "cyber", "intelligence artificielle", "siem",
    "cloud souverain", "cryptograph", "pentest", "semi-conduct", "photon",
    "laser", "quantique", "satellite", "spatial", "microelectronique",
    "hydrogene", "nucleaire", "decarbon", "batterie", "souverain", "france 2030",
    "smart grid", "photovoltaique", "securite des systemes d'information",
)

SOVEREIGN_BUYER_PATTERNS: tuple[str, ...] = (
    r"direction generale de l'armement", r"\bdga\b", r"ministere des armees",
    r"\bminarm\b", r"\bdirisi\b", r"\bsga\b", r"\bsca\b", r"etat-major",
    r"armee de ", r"marine nationale", r"gendarmerie",
    r"commissariat a l'energie atomique", r"\bcea\b", r"\bcnes\b", r"\bonera\b",
    r"\bcnrs\b", r"ctre nat de la recherche scientifique", r"\binria\b",
    r"\bdgac\b", r"\bdsna\b", r"\banssi\b", r"\bsgdsn\b",
    r"ministere de l'economie", r"ministere de l'interieur", r"ministere de la justice",
    r"ministere de l'europe", r"ministere de l'enseignement", r"administration penitentiaire",
    r"\bdgap\b", r"france 2030",
    r"\bbpifrance\b", r"\bademe\b", r"meteo-france", r"\bshom\b", r"\bign\b",
    r"european commission", r"european union", r"\boccar\b", r"\bnspa\b",
    r"\bnato\b", r"\botan\b", r"european defence", r"european space agency",
    r"u\.s\. bureau of industry and security", r"u\.s\. department of state",
    r"defense acquisition regulations", r"\bdfars\b", r"\bddtc\b",
    r"ministry of defen", r"\bdstl\b", r"uk space agency",
    r"european parliament", r"cert-fr",
    r"armed forces", r"forsvarets", r"forsvarsmateriell", r"bundeswehr",
    r"ministero della difesa", r"ministerio de defensa", r"\bdreal\b", r"\bsgar\b",
    r"ministere de la", r"ministere du ", r"etat francais",
)

MUNICIPAL_LOCAL_EXCLUSIONS: tuple[str, ...] = (
    "police municipale", "asvp", "brigade environnement", "uniformes",
    "ville de ", "commune de ", "mairie de ", "communaute de communes",
    "communaute d'agglomeration", "communaute urbaine", "metropole de ",
    "departement de ", "conseil departemental", "ccas", "oph ",
    "office public de l'habitat", "sdis", "syndicat mixte", "lycee ",
    "centre hospitalier", "chu de ", "universite de ",
)

HIGH_TECH_UNI_KEEP: tuple[str, ...] = (
    "laser", "quantique", "semi-conduct", "microelectron", "photonique",
    "optronique", "satellite", "spatial", "balistique", "radar",
)


def _is_sovereign_buyer(buyer: str) -> bool:
    b_low = _normalize_text(buyer)
    return any(re.search(pat, b_low) for pat in SOVEREIGN_BUYER_PATTERNS)

ENTITY_PATTERNS: list[tuple[str, str]] = [
    (r"\bdga\b|direction generale de l'armement", "DGA"),
    (r"\banssi\b", "ANSSI"),
    (r"\bcea\b", "CEA"),
    (r"\bcnes\b", "CNES"),
    (r"\bonera\b", "ONERA"),
    (r"\bnato\b|\botan\b", "NATO / OTAN"),
    (r"france 2030", "France 2030"),
    (r"\bedf\b|\bedip\b|european defence fund", "EDF / EDIP"),
    (r"digital europe|\beccc\b", "Digital Europe"),
    (r"horizon europe|horizon-", "Horizon Europe"),
    (r"chips act|chips joint", "EU Chips Act"),
    (r"ai act|artificial intelligence act", "AI Act"),
    (r"bureau of industry and security|\bbis\b", "US BIS"),
    (r"\bitar\b|\bddtc\b", "ITAR / DDTC"),
    (r"\bdfars\b", "DFARS"),
    (r"cert-fr|\banssi\b", "ANSSI / CERT-FR"),
    (r"european parliament", "European Parliament"),
    (r"ministry of defence|\bdstl\b", "UK MoD"),
    (r"entity list", "Entity List"),
    (r"critical raw|critical minerals", "Critical Raw Materials"),
    (r"\bairbus\b", "Airbus"),
    (r"\bthales\b", "Thales"),
    (r"\bnexter\b|\bknds\b", "KNDS / Nexter"),
    (r"\bheliaq\b", "Heliaq"),
    (r"\bineo\b", "INEO / Equans"),
    (r"\bdsna\b|\bdgac\b", "DSNA / DGAC"),
    (r"\bdgap\b", "DGAP"),
    (r"\bcnrs\b|ctre nat de la recherche", "CNRS"),
    (r"\bugap\b", "UGAP"),
    (r"\bsafran\b", "Safran"),
    (r"\bdassault\b", "Dassault"),
    (r"\bmbda\b", "MBDA"),
    (r"naval group", "Naval Group"),
    (r"\bspace\b|\bspatial\b|\bsatellite\b", "Space / Spatial"),
]

REGULATORY_MILESTONES_2027: list[dict[str, str]] = [
    {
        "date": "2027-01-14",
        "tag": "EU GRANT",
        "title": "Digital Europe Cybersecurity Call Cutoff",
        "detail": "ECCC-2027 legislative cyber capacity strengthening (€20M envelope).",
        "url": "https://ec.europa.eu/info/funding-tenders/opportunities/portal/screen/opportunities/topic-details/digital-eccc-2027-deploy-cyber-11-euleg",
    },
    {
        "date": "2027-02-16",
        "tag": "DEFENCE",
        "title": "EDF / EDIP Platforms & End-Products Deadline",
        "detail": "EU defence industrial procurement & R&D call (€282M+ flagship envelope).",
        "url": "https://ec.europa.eu/info/funding-tenders/opportunities/portal/screen/opportunities/topic-details/edf-edip-p-2027-ls-ira-pe",
    },
    {
        "date": "2027-08-02",
        "tag": "AI ACT",
        "title": "EU AI Act — High-Risk Systems (Annex III)",
        "detail": "Reg. (EU) 2024/1689 obligations take full effect across critical infrastructure & gov AI.",
        "url": "https://eur-lex.europa.eu/eli/reg/2024/1689/oj",
    },
    {
        "date": "2027-Q4",
        "tag": "CRMA",
        "title": "EU Critical Raw Materials Act — Strategic Review",
        "detail": "Reg. (EU) 2024/1252 national exploration, single-point permitting & supply risk audits.",
        "url": "https://eur-lex.europa.eu/eli/reg/2024/1252/oj",
    },
    {
        "date": "2027-12-18",
        "tag": "US DEFENCE",
        "title": "10 U.S.C. § 4872 Gallium / Germanium Bar",
        "detail": "Full DoD procurement prohibition on Chinese-origin critical semiconductor substrates.",
        "url": "https://uscode.house.gov/",
    },
]


def _normalize_text(text: str) -> str:
    nfkd = unicodedata.normalize("NFKD", text or "")
    ascii_text = "".join(c for c in nfkd if not unicodedata.combining(c))
    return re.sub(r"\s+", " ", ascii_text.lower()).strip()


def _fingerprint(title: str) -> str:
    norm = _normalize_text(title)
    norm = re.sub(r"[^a-z0-9 ]+", "", norm)
    return norm[:100].strip()


def _load_denylist() -> list[str]:
    if not DENYLIST_PATH.exists():
        return []
    terms = []
    for line in DENYLIST_PATH.read_text(encoding="utf-8").splitlines():
        t = line.strip()
        if t:
            terms.append(_normalize_text(t))
    return terms


def _is_opsec_clean(rec: dict[str, Any], denylist: list[str]) -> bool:
    if not denylist:
        return True
    blob = _normalize_text(
        " ".join(
            [
                str(rec.get("title", "")),
                str(rec.get("buyer", "")),
                str(rec.get("summary", "")),
                str(rec.get("winner", "")),
                str(rec.get("url", "")),
            ]
        )
    )
    return all(term not in blob for term in denylist)


def _format_value(amount: float | None, currency: str) -> str:
    if amount is None or amount <= 0:
        return ""
    cur = (currency or "EUR").upper()
    sym = "€" if cur == "EUR" else "$" if cur == "USD" else f"{cur} "
    if amount >= 1_000_000_000:
        return f"{sym}{amount / 1_000_000_000:.2f}B"
    if amount >= 1_000_000:
        return f"{sym}{amount / 1_000_000:.1f}M"
    if amount >= 1_000:
        return f"{sym}{amount / 1_000:.0f}k"
    return f"{sym}{amount:.0f}"


def _classify_sector(title: str, summary: str, hint: str) -> str:
    clean_summary = re.sub(
        r"(primary record via dila boamp opendata\.?|official eu public procurement notice via ted v3 api\.?|official ec funding & tenders portal \(sedia api\)\.?)",
        "",
        summary,
        flags=re.IGNORECASE,
    )
    blob = _normalize_text(f"{title} {clean_summary}")
    scores: dict[str, int] = {}
    for sector, keywords in SECTOR_KEYWORDS.items():
        hits = 0
        for kw in keywords:
            token = kw.strip()
            if not token:
                continue
            pattern = r"\b" + re.escape(token)
            if len(token) <= 3:
                pattern += r"\b"
            if re.search(pattern, blob):
                hits += 1
        scores[sector] = hits

    best_sector = max(scores, key=lambda s: scores[s])
    if scores[best_sector] > 0:
        return best_sector
    return hint or "Energy & Sovereignty"


def _extract_entities(rec: dict[str, Any]) -> list[str]:
    blob = _normalize_text(
        f"{rec.get('title', '')} {rec.get('buyer', '')} {rec.get('summary', '')} {rec.get('winner', '')}"
    )
    found: list[str] = []
    for pattern, label in ENTITY_PATTERNS:
        if re.search(pattern, blob) and label not in found:
            found.append(label)
        if len(found) >= 5:
            break
    return found


def _extract_tags(rec: dict[str, Any], sector: str) -> list[str]:
    tags: list[str] = [sector]
    blob = f" {_normalize_text(rec.get('title', ''))} {_normalize_text(rec.get('summary', ''))} "
    tag_map = [
        ("france 2030", "France 2030"),
        ("cyber", "Cybersecurity"),
        ("intelligence artificielle", "AI"),
        ("artificial intelligence", "AI"),
        ("drone", "Drones/UAV"),
        ("radar", "Radar"),
        ("defense", "Defense"),
        ("defence", "Defense"),
        ("semi-conduct", "Semiconductors"),
        ("semiconduct", "Semiconductors"),
        ("optique", "Optics"),
        ("electronique", "Electronics"),
        ("hydrogene", "Hydrogen"),
        ("nucleair", "Nuclear"),
        ("decarbon", "Decarbonization"),
        ("cloud", "Cloud"),
        ("souverain", "Sovereignty"),
        ("capteur", "Sensors"),
        ("batter", "Batteries"),
        ("critical raw", "Critical Minerals"),
        ("critical minerals", "Critical Minerals"),
        ("entity list", "Export Control"),
        ("space", "Space"),
        ("spatial", "Space"),
        ("quantum", "Quantum"),
        ("quantique", "Quantum"),
    ]
    for needle, label in tag_map:
        if needle in blob and label not in tags:
            tags.append(label)
        if len(tags) >= 5:
            break
    cpv_code = str(rec.get("cpv_code") or "")
    if cpv_code and len(tags) < 5:
        tags.append(f"CPV {cpv_code[:4]}*")
    return tags


def _parse_date(date_str: str) -> dt.date | None:
    if not date_str or len(date_str) < 10:
        return None
    try:
        return dt.date.fromisoformat(date_str[:10])
    except ValueError:
        return None


def _compute_score(rec: dict[str, Any], today: dt.date) -> tuple[int, dict[str, int]]:
    clean_summary = re.sub(
        r"(primary record via dila boamp opendata\.?|official eu public procurement notice via ted v3 api\.?)",
        "",
        str(rec.get("summary", "")),
        flags=re.IGNORECASE,
    )
    blob = _normalize_text(f"{rec.get('title', '')} {rec.get('buyer', '')} {clean_summary}")

    # 1. Keyword strategic fit (0-40)
    kw_hits = sum(1 for kw in HIGH_VALUE_TERMS if kw in blob)
    keyword_fit = min(40, 14 + kw_hits * 7)

    # 2. Recency (0-25)
    pub = _parse_date(rec.get("published_date", ""))
    if pub is None:
        recency = 12
    else:
        age = (today - pub).days
        if age <= 7:
            recency = 25
        elif age <= 14:
            recency = 22
        elif age <= 30:
            recency = 18
        elif age <= 90:
            recency = 14
        elif age <= 365:
            recency = 9
        else:
            recency = 5

    # 3. Open window / actionability (0-20)
    dl = _parse_date(rec.get("deadline", ""))
    source = rec.get("source")
    if dl is not None:
        days_left = (dl - today).days
        if days_left >= 14:
            open_window = 20
        elif days_left >= 3:
            open_window = 17
        elif days_left >= 0:
            open_window = 14
        else:
            open_window = 6
    elif source in ("US_BIS", "EURLEX"):
        open_window = 16
    elif source in ("BOAMP_AWARD", "TED_AWARD"):
        open_window = 13
    elif source == "INSTITUTIONAL":
        open_window = 14
    else:
        open_window = 11

    # 4. Strategic source authority (0-15)
    source_scores = {
        "EU_FUNDING": 15,
        "TED": 15,
        "US_BIS": 15,
        "EURLEX": 14,
        "BOAMP": 14,
        "TED_AWARD": 13,
        "BOAMP_AWARD": 13,
        "INSTITUTIONAL": 12,
    }
    strategic_source = source_scores.get(str(source), 12)

    total = max(0, min(100, keyword_fit + recency + open_window + strategic_source))
    return total, {
        "keyword_fit": keyword_fit,
        "recency": recency,
        "open_window": open_window,
        "source_priority": strategic_source,
    }


def _clean_title(title: str, source: str = "") -> str:
    t = " ".join((title or "").split())
    if not t:
        return t
    # Clean mid-word truncated BOAMP titles (~110+ chars ending without punctuation)
    if source in ("BOAMP", "BOAMP_AWARD") and len(t) >= 105 and t[-1] not in ".!?)":
        last_word = t.rsplit(" ", 1)[-1]
        if len(last_word) <= 6 and " " in t:
            t = t.rsplit(" ", 1)[0].rstrip(" ,;:-") + "…"
    # Normalize ALL-CAPS shouting titles while preserving known acronyms
    alpha = [c for c in t if c.isalpha()]
    if len(alpha) > 22 and sum(1 for c in alpha if c.isupper()) / len(alpha) > 0.78:
        keep_upper = {
            "EDF", "EDIP", "C-UAS", "UAS", "C2", "AI", "IA", "BIS", "DGA", "DGAP",
            "DSNA", "CNRS", "CEA", "CNES", "NATO", "OTAN", "EU", "UE", "US", "USA",
            "SAR", "GNSS", "RF", "SOI", "SIC", "GAN", "IT", "ICT", "CPV", "PQQ",
            "EOD", "PBF-LB", "3D", "PLF", "LPM", "CRMA", "DPAS", "CSR", "EUR", "FR",
            "MCO", "CRNA", "CADI", "INP", "CPER", "RACAM", "SIEM", "SOC", "R&D",
        }
        words = t.lower().split()
        out = []
        for idx, w in enumerate(words):
            bare = w.strip(".,;:()\"'")
            if bare.upper() in keep_upper:
                out.append(w.replace(bare, bare.upper()))
            elif idx == 0:
                out.append(w[:1].upper() + w[1:])
            else:
                out.append(w)
        t = " ".join(out)
    return t


def _is_noise(title: str, buyer: str = "", source: str = "", raw_id: str = "") -> bool:
    hay = _normalize_text(f"{title} {buyer}")
    if source in ("BOAMP", "BOAMP_AWARD", "DECP_FR"):
        if any(pat in hay for pat in NOISE_EXCLUSION_PATTERNS):
            return True
        if "defense incendie" in hay or "contre l'incendie" in hay:
            return True
        t_low = _normalize_text(title)
        if not any(term in t_low for term in STRATEGIC_BOAMP_TERMS):
            return True
        if not _is_sovereign_buyer(buyer):
            b_low = _normalize_text(buyer)
            extra_local = ("syndicat intercommunal", "reseau 31", "moselle fibre", "eau potable", "assainissement")
            if any(pat in b_low or pat in t_low for pat in MUNICIPAL_LOCAL_EXCLUSIONS + extra_local):
                is_uni_ht = ("universite" in b_low) and any(k in t_low for k in HIGH_TECH_UNI_KEEP)
                if not is_uni_ht:
                    return True
    elif source in ("TED", "TED_AWARD"):
        if any(pat in hay for pat in ("fire engine", "loschgruppenfahrzeug", "feuerwehr", "cantine", "nettoyage", "municipal police", "lesy ceske", "brokovych", "television aerials", "hunting")):
            return True
    elif source in ("US_BIS", "US_ITAR_DOD"):
        if any(pat in hay for pat in ("agency information collection activities", "paperwork reduction act", "proposed information collection", "information collection requirement")):
            return True
    elif source == "INSTITUTIONAL":
        if any(pat in hay for pat in ("classes defense", "effectifs de la defense", "abonnement a une base de donnees")):
            return True
    elif source == "EU_FUNDING":
        hay_id = _normalize_text(f"{title} {raw_id}")
        if any(pat in hay_id for pat in HORIZON_EXCLUSION_PATTERNS):
            return True
    return False


def _priority_tier(rec: dict[str, Any], today: dt.date) -> str:
    dl = _parse_date(rec.get("deadline", ""))
    du = (dl - today).days if dl is not None else None
    if du is not None and du >= 0 and (du <= 15 or rec["score"] >= 73):
        return "P1"
    if (du is not None and du >= 0) or rec["score"] >= 68:
        return "P2"
    return "P3"


def _select_balanced(records: list[dict[str, Any]], max_per_source: dict[str, int]) -> list[dict[str, Any]]:
    by_source: dict[str, list[dict[str, Any]]] = {}
    for r in records:
        by_source.setdefault(r["source"], []).append(r)
    selected: list[dict[str, Any]] = []
    for src, items in by_source.items():
        items_sorted = sorted(items, key=lambda x: (not x.get("is_sovereign_buyer", False), -x["score"], x["published_date"]))
        cap = max_per_source.get(src, 20)
        selected.extend(items_sorted[:cap])
    selected.sort(key=lambda x: (not x.get("is_sovereign_buyer", False), -x["score"], x["published_date"]))
    return selected


def _update_history(today_iso: str, snapshot: dict[str, Any]) -> tuple[list[dict[str, Any]], dict[str, Any] | None]:
    history_path = DATA_DIR / "history.json"
    history: list[dict[str, Any]] = []
    if history_path.exists():
        try:
            loaded = json.loads(history_path.read_text(encoding="utf-8"))
            if isinstance(loaded, list):
                history = [x for x in loaded if isinstance(x, dict) and x.get("date") != today_iso]
        except Exception:
            history = []
    history.append(snapshot)
    history.sort(key=lambda x: str(x.get("date", "")))
    history = history[-52:]
    history_path.write_text(json.dumps(history, ensure_ascii=False, indent=2), encoding="utf-8")

    if len(history) >= 2:
        prev = history[-2]
        wow_delta = {
            "prev_date": prev.get("date"),
            "total": snapshot["total"] - int(prev.get("total", 0)),
            "open_tenders": snapshot["open_tenders"] - int(prev.get("open_tenders", 0)),
            "p1_count": snapshot["p1_count"] - int(prev.get("p1_count", 0)),
            "awards": snapshot["awards"] - int(prev.get("awards", 0)),
            "funding": snapshot["funding"] - int(prev.get("funding", 0)),
        }
    else:
        wow_delta = None
    return history, wow_delta


def run_pipeline() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    today = dt.date.today()
    today_iso = today.isoformat()
    denylist = _load_denylist()

    raw_records, source_health = collect_all()

    seen_urls: set[str] = set()
    seen_ids: set[str] = set()
    seen_fps: set[str] = set()
    normalized: list[dict[str, Any]] = []
    dropped_opsec = 0
    dropped_dupes = 0

    for raw in raw_records:
        url = str(raw.get("url") or "").strip()
        rid = str(raw.get("id") or "").strip()
        source = str(raw.get("source") or "")
        title = _clean_title(str(raw.get("title") or ""), source)
        if not url or not rid or not title:
            continue

        if not _is_opsec_clean(raw, denylist):
            dropped_opsec += 1
            continue

        if _is_noise(title, str(raw.get("buyer") or ""), source, rid):
            dropped_dupes += 1
            continue

        fp = _fingerprint(title)
        dedupe_url = f"{raw.get('notice_kind', 'TENDER')}|{url}"
        if dedupe_url in seen_urls or rid in seen_ids or (len(fp) >= 18 and f"{source}|{fp}" in seen_fps):
            dropped_dupes += 1
            continue
        seen_urls.add(dedupe_url)
        seen_ids.add(rid)
        if len(fp) >= 18:
            seen_fps.add(f"{source}|{fp}")

        sector = _classify_sector(title, raw.get("summary", ""), raw.get("sector_hint", ""))
        score, breakdown = _compute_score(raw, today)
        tags = _extract_tags(raw, sector)
        entities = _extract_entities(raw)

        val_amount = raw.get("value_amount")
        val_cur = str(raw.get("value_currency") or "").upper()
        val_eur = float(val_amount) if (val_amount is not None and val_cur == "EUR") else None
        notice_kind = str(raw.get("notice_kind") or "TENDER")
        if notice_kind in ("TENDER", "AWARD") and val_eur is not None and val_eur < 100_000:
            dropped_dupes += 1
            continue
        val_display = _format_value(val_amount, val_cur)
        buyer_clean = " ".join(str(raw.get("buyer") or "").split())
        is_sovereign = _is_sovereign_buyer(buyer_clean)

        normalized.append(
            {
                "id": rid,
                "source": source,
                "source_label": raw["source_label"],
                "notice_kind": notice_kind,
                "title": title,
                "buyer": buyer_clean,
                "is_sovereign_buyer": is_sovereign,
                "country": str(raw.get("country") or "EUR").upper(),
                "sector": sector,
                "published_date": raw.get("published_date") or "",
                "deadline": raw.get("deadline") or "",
                "score": score,
                "score_breakdown": breakdown,
                "tags": tags,
                "entities": entities,
                "value_amount": val_amount,
                "value_currency": val_cur,
                "value_eur": val_eur,
                "value_display": val_display,
                "procedure_type": str(raw.get("procedure_type") or ""),
                "contract_type": str(raw.get("contract_type") or ""),
                "duration_display": str(raw.get("duration_display") or ""),
                "lots_count": raw.get("lots_count"),
                "cpv_code": str(raw.get("cpv_code") or ""),
                "winner": " ".join(str(raw.get("winner") or "").split()),
                "summary": " ".join(str(raw.get("summary") or "").split()),
                "url": url,
            }
        )

    final_signals = _select_balanced(
        normalized,
        max_per_source={
            "BOAMP": 24,
            "BOAMP_AWARD": 10,
            "DECP_FR": 12,
            "TED": 24,
            "TED_AWARD": 10,
            "UK_FTS": 10,
            "EU_FUNDING": 20,
            "US_BIS": 10,
            "US_ITAR_DOD": 10,
            "EURLEX": 8,
            "EC_PRESS": 8,
            "EUROPARL": 10,
            "CERT_FR": 8,
            "INSTITUTIONAL": 10,
        },
    )

    # Save JSON
    (DATA_DIR / "signals_live.json").write_text(
        json.dumps(final_signals, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    # Save CSV
    csv_path = DATA_DIR / "signals_live.csv"
    fieldnames = [
        "id",
        "source",
        "source_label",
        "notice_kind",
        "is_sovereign_buyer",
        "title",
        "buyer",
        "country",
        "sector",
        "published_date",
        "deadline",
        "score",
        "value_display",
        "procedure_type",
        "winner",
        "entities",
        "tags",
        "summary",
        "url",
    ]
    with csv_path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for item in final_signals:
            row = {k: item.get(k, "") for k in fieldnames}
            row["tags"] = " | ".join(item.get("tags", []))
            row["entities"] = " | ".join(item.get("entities", []))
            writer.writerow(row)

    # Compute rich Stats
    open_count = sum(
        1
        for x in final_signals
        if x["deadline"] and x["deadline"] >= today_iso and x["notice_kind"] in ("TENDER", "FUNDING")
    )
    high_priority = sum(1 for x in final_signals if x["score"] >= 70)
    p1_count = sum(1 for x in final_signals if _priority_tier(x, today) == "P1")
    awards_count = sum(1 for x in final_signals if x["notice_kind"] == "AWARD")
    funding_count = sum(1 for x in final_signals if x["notice_kind"] == "FUNDING")
    regulatory_count = sum(1 for x in final_signals if x["notice_kind"] in ("EXPORT_CONTROL", "REGULATORY"))
    eur_values = [x["value_eur"] for x in final_signals if x["value_eur"] is not None]
    disclosed_eur_total = round(sum(eur_values), 2)

    by_source = Counter(x["source_label"] for x in final_signals)
    by_kind = Counter(x["notice_kind"] for x in final_signals)
    by_sector = Counter(x["sector"] for x in final_signals)
    by_country = Counter(x["country"] for x in final_signals)
    by_entity = Counter(ent for x in final_signals for ent in x.get("entities", []))

    snapshot = {
        "date": today_iso,
        "total": len(final_signals),
        "open_tenders": open_count,
        "p1_count": p1_count,
        "awards": awards_count,
        "funding": funding_count,
        "regulatory": regulatory_count,
        "disclosed_value_eur": round(disclosed_eur_total),
        "by_source": dict(by_source),
        "by_sector": dict(by_sector),
    }
    history, wow_delta = _update_history(today_iso, snapshot)

    sovereign_count = sum(1 for x in final_signals if x.get("is_sovereign_buyer"))
    stats = {
        "generated_at_utc": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "reference_date": today_iso,
        "total_signals": len(final_signals),
        "sovereign_count": sovereign_count,
        "raw_collected": len(raw_records),
        "deduplicated_out": dropped_dupes,
        "opsec_filtered_out": dropped_opsec,
        "open_or_active": open_count,
        "p1_count": p1_count,
        "high_priority_70plus": high_priority,
        "awards_count": awards_count,
        "funding_count": funding_count,
        "regulatory_count": regulatory_count,
        "disclosed_value_eur_total": disclosed_eur_total,
        "disclosed_value_count": len(eur_values),
        "countries_count": len(by_country),
        "sources_count": len(by_source),
        "avg_score": round(sum(x["score"] for x in final_signals) / max(1, len(final_signals)), 1),
        "by_source": dict(by_source.most_common()),
        "by_kind": dict(by_kind.most_common()),
        "by_sector": dict(by_sector.most_common()),
        "by_country": dict(by_country.most_common(18)),
        "by_entity": dict(by_entity.most_common(16)),
        "source_health": source_health,
        "history": history,
        "wow_delta": wow_delta,
        "regulatory_milestones_2027": REGULATORY_MILESTONES_2027,
    }
    (DATA_DIR / "stats.json").write_text(json.dumps(stats, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"Pipeline complete -> {len(final_signals)} verified live signals.")
    print(f"  Raw: {len(raw_records)} | Filtered/Dupes: {dropped_dupes} | OPSEC filtered: {dropped_opsec}")
    print(f"  By source: {dict(by_source)}")
    print(f"  By kind: {dict(by_kind)}")
    print(f"  By sector: {dict(by_sector)}")
    print(f"  Disclosed EUR total: €{disclosed_eur_total:,.0f} across {len(eur_values)} records")
    print(f"  Open: {open_count} | P1: {p1_count} | Awards: {awards_count} | Funding: {funding_count} | Reg/BIS: {regulatory_count}")
    if len(final_signals) < 60:
        print("WARNING: Fewer than 60 signals collected.", file=sys.stderr)


if __name__ == "__main__":
    run_pipeline()
