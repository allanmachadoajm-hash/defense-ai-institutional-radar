"""Live public tender and institutional open-data collector.

Pulls verified records directly from three public APIs:
1. BOAMP OpenData API (France public procurement notices)
2. TED Europa v3 API (EU-wide public procurement notices)
3. data.gouv.fr API (French institutional & industrial policy datasets)

Zero fabricated records. Every record retains its canonical primary-source URL.
"""

from __future__ import annotations

import datetime as dt
import time
from typing import Any

import requests

USER_AGENT = "SignalRadar/1.0 (+public-affairs-osint-monitor)"
REQUEST_TIMEOUT = 25

BOAMP_ENDPOINT = (
    "https://boamp-datadila.opendatasoft.com/api/explore/v2.1/catalog/datasets/boamp/records"
)
TED_ENDPOINT = "https://api.ted.europa.eu/v3/notices/search"
DATAGOUV_ENDPOINT = "https://www.data.gouv.fr/api/1/datasets/"

BOAMP_BUCKETS: list[dict[str, Any]] = [
    {
        "sector": "Defense & Dual-Use",
        "where": (
            'search(objet, "drone") OR search(objet, "radar") '
            'OR search(objet, "militaire") OR search(objet, "balistique") '
            'OR search(objet, "optronique") OR search(objet, "defense nationale") '
            'OR search(objet, "anti-drone") OR search(objet, "c-uas")'
        ),
        "limit": 25,
    },
    {
        "sector": "AI & Cyber",
        "where": (
            'search(objet, "cybersecurite") OR search(objet, "intelligence artificielle") '
            'OR search(objet, "siem") OR search(objet, "cloud souverain") '
            'OR search(objet, "cryptographie") OR search(objet, "pentest") '
            'OR search(objet, "cyberdefense") OR search(objet, "analyse de la menace")'
        ),
        "limit": 25,
    },
    {
        "sector": "Semiconductors & Critical Tech",
        "where": (
            'search(objet, "semi-conducteur") OR search(objet, "photonique") '
            'OR search(objet, "laser") OR search(objet, "quantique") '
            'OR search(objet, "satellite") OR search(objet, "spatial") '
            'OR search(objet, "microelectronique") OR search(objet, "optronique")'
        ),
        "limit": 25,
    },
    {
        "sector": "Energy & Sovereignty",
        "where": (
            'search(objet, "hydrogene") OR search(objet, "nucleaire") '
            'OR search(objet, "decarbonation") OR search(objet, "batterie") '
            'OR search(objet, "souverainete") OR search(objet, "france 2030") '
            'OR search(objet, "smart grid") OR search(objet, "photovoltaique")'
        ),
        "limit": 25,
    },
]

TED_BUCKETS: list[dict[str, Any]] = [
    {
        "sector": "Defense & Dual-Use",
        "cpv": ["35200000", "35300000", "35400000", "35600000", "35700000"],
        "limit": 15,
    },
    {
        "sector": "AI & Cyber",
        "cpv": ["72212730", "72222300", "72260000", "72500000", "72800000", "48730000"],
        "limit": 15,
    },
    {
        "sector": "Semiconductors & Critical Tech",
        "cpv": ["31710000", "32200000", "32500000", "38100000", "38600000", "73100000"],
        "limit": 15,
    },
    {
        "sector": "Energy & Sovereignty",
        "cpv": ["09310000", "09330000", "31120000", "31682000", "71314000", "73200000"],
        "limit": 15,
    },
]

DATAGOUV_QUERIES: list[dict[str, str]] = [
    {"query": "france 2030", "sector": "Energy & Sovereignty"},
    {"query": "defense", "sector": "Defense & Dual-Use"},
    {"query": "semi-conducteurs", "sector": "Semiconductors & Critical Tech"},
    {"query": "intelligence artificielle", "sector": "AI & Cyber"},
    {"query": "souverainete industrielle", "sector": "Energy & Sovereignty"},
]


def _pick_multilingual(value: Any, preferred: tuple[str, ...] = ("eng", "fra", "deu", "spa")) -> str:
    """Extract a readable string from TED v3 multilingual dictionary or list fields."""
    if value is None:
        return ""
    if isinstance(value, str):
        return value.strip()
    if isinstance(value, list):
        for item in value:
            picked = _pick_multilingual(item, preferred)
            if picked:
                return picked
        return ""
    if isinstance(value, dict):
        for lang in preferred:
            if lang in value and value[lang]:
                picked = _pick_multilingual(value[lang], preferred)
                if picked:
                    return picked
        for _, v in value.items():
            picked = _pick_multilingual(v, preferred)
            if picked:
                return picked
    return ""


def _clean_date(raw: Any) -> str:
    """Normalize ISO-ish date strings to YYYY-MM-DD."""
    if not raw:
        return ""
    if isinstance(raw, list):
        raw = raw[0] if raw else ""
    text = str(raw).strip()
    if len(text) >= 10 and text[4] == "-" and text[7] == "-":
        return text[:10]
    if len(text) >= 8 and text[:8].isdigit():
        return f"{text[:4]}-{text[4:6]}-{text[6:8]}"
    return ""


def _make_session() -> requests.Session:
    session = requests.Session()
    session.headers.update({"User-Agent": USER_AGENT, "Accept": "application/json"})
    return session


def collect_boamp(session: requests.Session) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    t0 = time.perf_counter()
    records: list[dict[str, Any]] = []
    errors: list[str] = []

    for bucket in BOAMP_BUCKETS:
        params = {
            "where": bucket["where"],
            "limit": bucket["limit"],
            "order_by": "dateparution desc",
        }
        try:
            resp = session.get(BOAMP_ENDPOINT, params=params, timeout=REQUEST_TIMEOUT)
            resp.raise_for_status()
            payload = resp.json()
            for item in payload.get("results", []):
                idweb = str(item.get("idweb") or "").strip()
                if not idweb:
                    continue
                objet = str(item.get("objet") or "").strip()
                if not objet:
                    continue
                buyer = str(item.get("nomacheteur") or "French Contracting Authority").strip()
                pub_date = _clean_date(item.get("dateparution"))
                deadline = _clean_date(item.get("datelimitereponse"))
                type_marche = item.get("type_marche")
                if isinstance(type_marche, list):
                    type_label = ", ".join(str(x) for x in type_marche if x)
                else:
                    type_label = str(type_marche or "").strip()
                depts = item.get("code_departement")
                if isinstance(depts, list):
                    dept_label = ", ".join(str(x) for x in depts if x)
                else:
                    dept_label = str(depts or "").strip()
                canonical_url = f'https://www.boamp.fr/pages/avis/?q=idweb:"{idweb}"'

                summary_parts = []
                if type_label:
                    summary_parts.append(f"Contract type: {type_label}")
                if dept_label:
                    summary_parts.append(f"Dept: {dept_label}")
                if deadline:
                    summary_parts.append(f"Response deadline: {deadline}")
                else:
                    summary_parts.append("Open / phase notice published on BOAMP")
                summary_parts.append("Primary record via DILA BOAMP OpenData.")

                records.append(
                    {
                        "id": f"BOAMP-{idweb}",
                        "source": "BOAMP",
                        "source_label": "BOAMP FR",
                        "title": objet,
                        "buyer": buyer,
                        "country": "FRA",
                        "sector_hint": bucket["sector"],
                        "published_date": pub_date,
                        "deadline": deadline,
                        "summary": " · ".join(summary_parts),
                        "url": canonical_url,
                        "extra": {
                            "type_marche": type_label,
                            "department": dept_label,
                        },
                    }
                )
        except Exception as exc:
            errors.append(f"{bucket['sector']}: {exc}")

    latency_ms = int((time.perf_counter() - t0) * 1000)
    health = {
        "source": "BOAMP",
        "label": "BOAMP FR",
        "status": "OK" if records and not errors else ("DEGRADED" if records else "ERROR"),
        "raw_count": len(records),
        "latency_ms": latency_ms,
        "errors": errors,
        "checked_at_utc": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
    }
    return records, health


def collect_ted(session: requests.Session) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    t0 = time.perf_counter()
    records: list[dict[str, Any]] = []
    errors: list[str] = []

    # Use rolling ~45 day window to capture fresh EU notices with active deadlines
    since_date = (dt.date.today() - dt.timedelta(days=45)).strftime("%Y%m%d")

    for bucket in TED_BUCKETS:
        cpv_expr = " ".join(bucket["cpv"])
        payload = {
            "query": f"classification-cpv IN ({cpv_expr}) AND publication-date >= {since_date}",
            "fields": [
                "publication-number",
                "notice-title",
                "buyer-name",
                "buyer-country",
                "publication-date",
                "deadline-receipt-request",
                "classification-cpv",
            ],
            "limit": bucket["limit"],
            "page": 1,
        }
        try:
            resp = session.post(
                TED_ENDPOINT,
                json=payload,
                headers={"Content-Type": "application/json", "Accept": "application/json"},
                timeout=REQUEST_TIMEOUT,
            )
            resp.raise_for_status()
            data = resp.json()
            for item in data.get("notices", []):
                pub_num = str(item.get("publication-number") or "").strip()
                if not pub_num:
                    continue
                title = _pick_multilingual(item.get("notice-title")) or f"TED Notice {pub_num}"
                buyer = _pick_multilingual(item.get("buyer-name")) or "EU Contracting Authority"
                country_raw = item.get("buyer-country")
                if isinstance(country_raw, list) and country_raw:
                    country = str(country_raw[0]).upper()
                elif country_raw:
                    country = str(country_raw).upper()
                else:
                    country = "EUR"
                pub_date = _clean_date(item.get("publication-date"))
                deadline = _clean_date(item.get("deadline-receipt-request"))
                cpvs = item.get("classification-cpv") or []
                if isinstance(cpvs, list):
                    cpv_codes = sorted({str(c) for c in cpvs if c})[:4]
                else:
                    cpv_codes = [str(cpvs)]

                canonical_url = f"https://ted.europa.eu/en/notice/-/detail/{pub_num}"
                summary_parts = []
                if cpv_codes:
                    summary_parts.append(f"CPV: {', '.join(cpv_codes)}")
                if country:
                    summary_parts.append(f"Buyer country: {country}")
                if deadline:
                    summary_parts.append(f"Deadline: {deadline}")
                summary_parts.append("Official EU public procurement notice via TED v3 API.")

                records.append(
                    {
                        "id": f"TED-{pub_num}",
                        "source": "TED",
                        "source_label": "TED EU",
                        "title": title,
                        "buyer": buyer,
                        "country": country,
                        "sector_hint": bucket["sector"],
                        "published_date": pub_date,
                        "deadline": deadline,
                        "summary": " · ".join(summary_parts),
                        "url": canonical_url,
                        "extra": {"cpv": cpv_codes},
                    }
                )
        except Exception as exc:
            errors.append(f"{bucket['sector']}: {exc}")

    latency_ms = int((time.perf_counter() - t0) * 1000)
    health = {
        "source": "TED",
        "label": "TED EU",
        "status": "OK" if records and not errors else ("DEGRADED" if records else "ERROR"),
        "raw_count": len(records),
        "latency_ms": latency_ms,
        "errors": errors,
        "checked_at_utc": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
    }
    return records, health


def collect_datagouv(session: requests.Session) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    t0 = time.perf_counter()
    records: list[dict[str, Any]] = []
    errors: list[str] = []

    for q in DATAGOUV_QUERIES:
        params = {"q": q["query"], "page_size": 7}
        try:
            resp = session.get(DATAGOUV_ENDPOINT, params=params, timeout=REQUEST_TIMEOUT)
            resp.raise_for_status()
            data = resp.json()
            for item in data.get("data", []):
                ds_id = str(item.get("id") or "").strip()
                page_url = str(item.get("page") or "").strip()
                title = str(item.get("title") or "").strip()
                if not ds_id or not page_url or not title:
                    continue
                org = item.get("organization") or {}
                buyer = str(org.get("name") or "French Public Open Data").strip()
                last_mod = _clean_date(item.get("last_modified") or item.get("created_at"))
                desc_raw = str(item.get("description") or "").replace("\r", " ").replace("\n", " ")
                desc_clean = " ".join(desc_raw.split())
                if len(desc_clean) > 220:
                    desc_clean = desc_clean[:217].rstrip() + "..."
                if not desc_clean:
                    desc_clean = f"Verified institutional dataset matching '{q['query']}' on data.gouv.fr."
                metrics = item.get("metrics") or {}
                views = metrics.get("views")
                summary = desc_clean
                if views is not None:
                    summary = f"{desc_clean} · Views: {views}"

                records.append(
                    {
                        "id": f"DGOV-{ds_id[:10]}",
                        "source": "INSTITUTIONAL",
                        "source_label": "INSTITUTIONAL",
                        "title": title,
                        "buyer": buyer,
                        "country": "FRA",
                        "sector_hint": q["sector"],
                        "published_date": last_mod,
                        "deadline": "",
                        "summary": summary,
                        "url": page_url,
                        "extra": {"query": q["query"], "tags": item.get("tags") or []},
                    }
                )
        except Exception as exc:
            errors.append(f"{q['query']}: {exc}")

    latency_ms = int((time.perf_counter() - t0) * 1000)
    health = {
        "source": "INSTITUTIONAL",
        "label": "INSTITUTIONAL",
        "status": "OK" if records and not errors else ("DEGRADED" if records else "ERROR"),
        "raw_count": len(records),
        "latency_ms": latency_ms,
        "errors": errors,
        "checked_at_utc": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
    }
    return records, health


def collect_all() -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Run all three live collectors and return (raw_records, source_health)."""
    session = _make_session()
    boamp_recs, boamp_health = collect_boamp(session)
    ted_recs, ted_health = collect_ted(session)
    dgov_recs, dgov_health = collect_datagouv(session)
    return boamp_recs + ted_recs + dgov_recs, [boamp_health, ted_health, dgov_health]


if __name__ == "__main__":
    raw, health = collect_all()
    print(f"Collected {len(raw)} raw records.")
    for h in health:
        print(f"  - {h['label']}: status={h['status']} raw={h['raw_count']} latency={h['latency_ms']}ms errors={len(h['errors'])}")
