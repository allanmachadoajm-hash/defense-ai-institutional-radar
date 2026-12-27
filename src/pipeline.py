"""Normalization, deduplication, OPSEC filtering, and scoring pipeline.

Produces:
- data/signals_live.json
- data/signals_live.csv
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
        "soc ",
        "siem",
        "crypt",
        "network",
        "reseau",
        "platform",
        "it ",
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
        "silicon",
        "microelectron",
        "composant",
        "laser",
        "satellite",
        "spatial",
        "rf ",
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
                str(rec.get("url", "")),
            ]
        )
    )
    return all(term not in blob for term in denylist)


def _classify_sector(title: str, summary: str, hint: str) -> str:
    # Classify using title + buyer-facing context (strip API boilerplate like "OpenData")
    clean_summary = re.sub(
        r"(primary record via dila boamp opendata\.?|official eu public procurement notice via ted v3 api\.?)",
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
    ]
    for needle, label in tag_map:
        if needle in blob and label not in tags:
            tags.append(label)
        if len(tags) >= 5:
            break
    extra = rec.get("extra") or {}
    if extra.get("cpv"):
        first_cpv = extra["cpv"][0]
        if len(tags) < 5:
            tags.append(f"CPV {first_cpv[:4]}*")
    return tags


def _parse_date(date_str: str) -> dt.date | None:
    if not date_str or len(date_str) < 10:
        return None
    try:
        return dt.date.fromisoformat(date_str[:10])
    except ValueError:
        return None


def _compute_score(rec: dict[str, Any], sector: str, today: dt.date) -> tuple[int, dict[str, int]]:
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
        recency = 10
    else:
        age = (today - pub).days
        if age <= 7:
            recency = 25
        elif age <= 14:
            recency = 22
        elif age <= 30:
            recency = 18
        elif age <= 90:
            recency = 13
        elif age <= 365:
            recency = 8
        else:
            recency = 4

    # 3. Open window / actionability (0-20)
    dl = _parse_date(rec.get("deadline", ""))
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
    elif rec.get("source") == "INSTITUTIONAL":
        open_window = 15
    else:
        open_window = 11

    # 4. Strategic source / cross-border bonus (0-15)
    source = rec.get("source")
    if source == "TED":
        strategic_source = 15
    elif source == "BOAMP":
        strategic_source = 14
    else:
        strategic_source = 12

    total = max(0, min(100, keyword_fit + recency + open_window + strategic_source))
    return total, {
        "keyword_fit": keyword_fit,
        "recency": recency,
        "open_window": open_window,
        "source_priority": strategic_source,
    }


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
    "gardiennage",
    "toiture",
    "couvertures",
)

STRATEGIC_BOAMP_TERMS: tuple[str, ...] = (
    "drone", "radar", "militaire", "balistique", "optronique", "defense",
    "anti-drone", "c-uas", "cyber", "intelligence artificielle", "siem",
    "cloud souverain", "cryptograph", "pentest", "semi-conduct", "photon",
    "laser", "quantique", "satellite", "spatial", "microelectronique",
    "hydrogene", "nucleaire", "decarbon", "batterie", "souverain", "france 2030",
    "smart grid", "photovoltaique", "securite des systemes d'information",
)


def _strip_accents(text: str) -> str:
    return "".join(
        ch for ch in unicodedata.normalize("NFKD", text) if not unicodedata.combining(ch)
    ).lower()


def _is_noise(title: str, buyer: str = "", source: str = "") -> bool:
    hay = _strip_accents(f"{title} {buyer}")
    if any(pat in hay for pat in NOISE_EXCLUSION_PATTERNS):
        return True
    if source == "BOAMP":
        t_low = _strip_accents(title)
        if not any(term in t_low for term in STRATEGIC_BOAMP_TERMS):
            return True
    return False


def _select_balanced(records: list[dict[str, Any]], max_per_source: dict[str, int]) -> list[dict[str, Any]]:
    by_source: dict[str, list[dict[str, Any]]] = {}
    for r in records:
        by_source.setdefault(r["source"], []).append(r)
    selected: list[dict[str, Any]] = []
    for src, items in by_source.items():
        items_sorted = sorted(items, key=lambda x: (-x["score"], x["published_date"]), reverse=False)
        cap = max_per_source.get(src, 30)
        selected.extend(items_sorted[:cap])
    selected.sort(key=lambda x: (-x["score"], x["published_date"]))
    return selected


def run_pipeline() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    today = dt.date.today()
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
        title = " ".join(str(raw.get("title") or "").split())
        if not url or not rid or not title:
            continue

        if not _is_opsec_clean(raw, denylist):
            dropped_opsec += 1
            continue

        if _is_noise(title, str(raw.get("buyer") or ""), str(raw.get("source") or "")):
            dropped_dupes += 1
            continue

        fp = _fingerprint(title)
        if url in seen_urls or rid in seen_ids or (len(fp) >= 18 and fp in seen_fps):
            dropped_dupes += 1
            continue
        seen_urls.add(url)
        seen_ids.add(rid)
        if len(fp) >= 18:
            seen_fps.add(fp)

        sector = _classify_sector(title, raw.get("summary", ""), raw.get("sector_hint", ""))
        score, breakdown = _compute_score(raw, sector, today)
        tags = _extract_tags(raw, sector)

        normalized.append(
            {
                "id": rid,
                "source": raw["source"],
                "source_label": raw["source_label"],
                "title": title,
                "buyer": " ".join(str(raw.get("buyer") or "").split()),
                "country": str(raw.get("country") or "EUR").upper(),
                "sector": sector,
                "published_date": raw.get("published_date") or "",
                "deadline": raw.get("deadline") or "",
                "score": score,
                "score_breakdown": breakdown,
                "tags": tags,
                "summary": " ".join(str(raw.get("summary") or "").split()),
                "url": url,
            }
        )

    final_signals = _select_balanced(
        normalized,
        max_per_source={"BOAMP": 30, "TED": 30, "INSTITUTIONAL": 20},
    )

    # Save JSON
    json_path = DATA_DIR / "signals_live.json"
    json_path.write_text(json.dumps(final_signals, ensure_ascii=False, indent=2), encoding="utf-8")

    # Save CSV
    csv_path = DATA_DIR / "signals_live.csv"
    fieldnames = [
        "id",
        "source",
        "source_label",
        "title",
        "buyer",
        "country",
        "sector",
        "published_date",
        "deadline",
        "score",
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
            writer.writerow(row)

    # Compute Stats
    today_iso = today.isoformat()
    open_count = sum(
        1
        for x in final_signals
        if (x["deadline"] and x["deadline"] >= today_iso) or x["source"] == "INSTITUTIONAL"
    )
    high_priority = sum(1 for x in final_signals if x["score"] >= 70)
    by_source = Counter(x["source_label"] for x in final_signals)
    by_sector = Counter(x["sector"] for x in final_signals)
    by_country = Counter(x["country"] for x in final_signals)

    stats = {
        "generated_at_utc": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "reference_date": today_iso,
        "total_signals": len(final_signals),
        "raw_collected": len(raw_records),
        "deduplicated_out": dropped_dupes,
        "opsec_filtered_out": dropped_opsec,
        "open_or_active": open_count,
        "high_priority_70plus": high_priority,
        "countries_count": len(by_country),
        "sources_count": len(by_source),
        "avg_score": round(sum(x["score"] for x in final_signals) / max(1, len(final_signals)), 1),
        "by_source": dict(by_source.most_common()),
        "by_sector": dict(by_sector.most_common()),
        "by_country": dict(by_country.most_common(12)),
        "source_health": source_health,
    }
    stats_path = DATA_DIR / "stats.json"
    stats_path.write_text(json.dumps(stats, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"Pipeline complete -> {len(final_signals)} verified live signals.")
    print(f"  Raw: {len(raw_records)} | Dupes removed: {dropped_dupes} | OPSEC filtered: {dropped_opsec}")
    print(f"  By source: {dict(by_source)}")
    print(f"  By sector: {dict(by_sector)}")
    print(f"  High priority (>=70): {high_priority} | Open/active: {open_count} | Countries: {len(by_country)}")
    if len(final_signals) < 45:
        print("WARNING: Fewer than 45 signals collected.", file=sys.stderr)


if __name__ == "__main__":
    run_pipeline()
