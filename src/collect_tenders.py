"""Live public tender, award, funding, and regulatory intelligence collector.

Pulls verified records directly from official free public APIs:
1. BOAMP OpenData API (France active public procurement notices)
2. BOAMP OpenData API (France Contract Award Notices / attributions)
3. TED Europa v3 API (EU-wide active public procurement notices)
4. TED Europa v3 API (EU-wide Contract Award Notices / can-standard)
5. EU Funding & Tenders Portal SEDIA API (EDF, Digital Europe, Horizon Europe)
6. U.S. Federal Register API (BIS export-control rules & Entity List updates)
7. EUR-Lex SPARQL Endpoint (Official Journal EU legal acts)
8. data.gouv.fr API (French institutional & industrial policy datasets)

Zero fabricated records. Every record retains its canonical primary-source URL.
"""

from __future__ import annotations

import datetime as dt
import html
import json
import re
import time
import xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime
from pathlib import Path
from typing import Any

import requests

USER_AGENT = "SignalRadar/2.0 (+public-affairs-osint-monitor)"
REQUEST_TIMEOUT = 25

BOAMP_ENDPOINT = (
    "https://boamp-datadila.opendatasoft.com/api/explore/v2.1/catalog/datasets/boamp/records"
)
TED_ENDPOINT = "https://api.ted.europa.eu/v3/notices/search"
SEDIA_ENDPOINT = "https://api.tech.ec.europa.eu/search-api/prod/rest/search"
FEDREG_BIS_ENDPOINT = "https://www.federalregister.gov/api/v1/documents.json"
EURLEX_SPARQL_ENDPOINT = "https://publications.europa.eu/webapi/rdf/sparql"
DATAGOUV_ENDPOINT = "https://www.data.gouv.fr/api/1/datasets/"
UK_FTS_ENDPOINT = "https://www.find-tender.service.gov.uk/api/1.0/ocdsReleasePackages"
DECP_ENDPOINT = "https://data.economie.gouv.fr/api/explore/v2.1/catalog/datasets/decp_augmente/records"
EUROPARL_ENDPOINT = "https://data.europarl.europa.eu/api/v2/adopted-texts"
CERT_FR_ENDPOINT = "https://www.cert.ssi.gouv.fr/alerte/feed/"
EC_PRESS_ENDPOINT = "https://ec.europa.eu/commission/presscorner/api/search"
CISA_KEV_ENDPOINT = "https://www.cisa.gov/sites/default/files/feeds/known_exploited_vulnerabilities.json"
GOV_UK_SEARCH_ENDPOINT = "https://www.gov.uk/api/search.json"
SWISS_FED_RSS_ENDPOINT = "https://www.newsd.admin.ch/newsd/feeds/rss?lang=en&org-nr=1"
SENAT_ATOM_ENDPOINT = "https://www.senat.fr/rss/textes.xml"
VIE_PUBLIQUE_RSS_ENDPOINT = "https://www.vie-publique.fr/actualites-feeds.xml"
CNIL_RSS_ENDPOINT = "https://www.cnil.fr/fr/rss.xml"
EMA_RSS_ENDPOINT = "https://www.ema.europa.eu/en/news.xml"
IAEA_RSS_ENDPOINT = "https://www.iaea.org/feeds/topnews"
WTO_RSS_ENDPOINT = "https://www.wto.org/library/rss/latest_news_e.xml"
ECB_RSS_ENDPOINT = "https://www.ecb.europa.eu/rss/press.html"
EURLEX_CACHE_PATH = Path(__file__).resolve().parent.parent / "data" / "eurlex_cache.json"

BOAMP_BUCKETS: list[dict[str, Any]] = [
    {
        "sector": "Defense & Space",
        "objet_where": (
            '(search(objet, "drone") OR search(objet, "radar") '
            'OR search(objet, "militaire") OR search(objet, "balistique") '
            'OR search(objet, "optronique") OR search(objet, "defense nationale") '
            'OR search(objet, "anti-drone") OR search(objet, "spatial") OR search(objet, "satellite"))'
        ),
        "limit": 35,
    },
    {
        "sector": "AI, Cyber & Digital Policy",
        "objet_where": (
            '(search(objet, "cybersecurite") OR search(objet, "intelligence artificielle") '
            'OR search(objet, "siem") OR search(objet, "cloud souverain") '
            'OR search(objet, "cryptographie") OR search(objet, "pentest") '
            'OR search(objet, "cyberdefense") OR search(objet, "analyse de la menace"))'
        ),
        "limit": 35,
    },
    {
        "sector": "Semiconductors & Critical Tech",
        "objet_where": (
            '(search(objet, "semi-conducteur") OR search(objet, "photonique") '
            'OR search(objet, "laser") OR search(objet, "quantique") '
            'OR search(objet, "microelectronique") OR search(objet, "capteur optique") '
            'OR search(objet, "supraconducteur") OR search(objet, "instrumentation scientifique"))'
        ),
        "limit": 35,
    },
    {
        "sector": "Energy, Nuclear & Industry",
        "objet_where": (
            '(search(objet, "hydrogene") OR search(objet, "nucleaire") '
            'OR search(objet, "decarbonation") OR search(objet, "batterie") '
            'OR search(objet, "datacenter") OR search(objet, "centre de donnees") '
            'OR search(objet, "reseau electrique") OR search(objet, "photovoltaique"))'
        ),
        "limit": 35,
    },
    {
        "sector": "Health, Agri & Public Affairs",
        "objet_where": (
            '(search(objet, "sante numerique") OR search(objet, "hopital numerique") '
            'OR search(objet, "transition agricole") OR search(objet, "souverainete alimentaire") '
            'OR search(objet, "biotechnologie") OR search(objet, "e-sante") '
            'OR search(objet, "donnees de sante") OR search(objet, "france 2030") '
            'OR search(objet, "etude d\'impact") OR search(objet, "transition ecologique"))'
        ),
        "limit": 30,
    },
]

TED_BUCKETS: list[dict[str, Any]] = [
    {
        "sector": "Defense & Space",
        "cpv": ["35200000", "35300000", "35400000", "35600000", "35700000"],
        "limit": 20,
    },
    {
        "sector": "AI, Cyber & Digital Policy",
        "cpv": ["72212730", "72222300", "72260000", "72500000", "72800000", "48730000"],
        "limit": 20,
    },
    {
        "sector": "Semiconductors & Critical Tech",
        "cpv": ["31710000", "32200000", "32500000", "38100000", "38600000", "73100000"],
        "limit": 20,
    },
    {
        "sector": "Energy, Nuclear & Industry",
        "cpv": ["09310000", "09330000", "31120000", "31682000", "71314000", "31150000"],
        "limit": 20,
    },
    {
        "sector": "Health, Agri & Public Affairs",
        "cpv": ["33600000", "73110000", "85100000", "77100000"],
        "limit": 20,
    },
    {
        "sector": "Energy, Nuclear & Industry",
        "cpv": ["45232000", "65100000", "90500000"],
        "limit": 15,
    },
]

TED_FIELDS = [
    "publication-number",
    "publication-date",
    "notice-type",
    "notice-title",
    "buyer-name",
    "buyer-country",
    "classification-cpv",
    "procedure-type",
    "contract-nature",
    "estimated-value-glo",
    "estimated-value-cur-glo",
    "total-value",
    "total-value-cur",
    "result-value-notice",
    "result-value-cur-notice",
    "winner-name",
    "winner-country",
    "deadline-receipt-request",
    "deadline-receipt-tender-date-lot",
    "duration-period-value-lot",
    "duration-period-unit-lot",
]

TED_PROC_MAP = {
    "open": "Open Procedure",
    "restricted": "Restricted Procedure",
    "neg-w-call": "Negotiated w/ Call",
    "neg-wo-call": "Negotiated w/o Call",
    "comp-dial": "Competitive Dialogue",
    "innovation": "Innovation Partnership",
    "oth-single": "Other Single-Stage",
    "oth-mult": "Other Multi-Stage",
}

SEDIA_BUCKETS: list[dict[str, Any]] = [
    {
        "label": "EDF / EDIP",
        "programme_ids": ["44181033"],
        "text": "*",
        "buyer": "European Commission — EDF / EDIP",
        "sector": "Defense & Space",
        "page_size": 20,
    },
    {
        "label": "Digital Europe",
        "programme_ids": ["43152860"],
        "text": "cybersecurity OR AI OR semiconductor OR chips OR cloud",
        "buyer": "European Commission — Digital Europe",
        "sector": "AI, Cyber & Digital Policy",
        "page_size": 20,
    },
    {
        "label": "Horizon Europe",
        "programme_ids": ["43108390"],
        "text": 'semiconductor OR photonics OR quantum OR cybersecurity OR drone OR space OR "critical raw materials" OR health OR energy',
        "buyer": "European Commission — Horizon Europe",
        "sector": "Semiconductors & Critical Tech",
        "page_size": 20,
    },
]

DATAGOUV_QUERIES: list[dict[str, str]] = [
    {"query": "france 2030", "sector": "Energy, Nuclear & Industry"},
    {"query": "defense", "sector": "Defense & Space"},
    {"query": "semi-conducteurs", "sector": "Semiconductors & Critical Tech"},
    {"query": "intelligence artificielle", "sector": "AI, Cyber & Digital Policy"},
    {"query": "energie nucleaire", "sector": "Energy, Nuclear & Industry"},
    {"query": "sante", "sector": "Health, Agri & Public Affairs"},
    {"query": "agriculture", "sector": "Health, Agri & Public Affairs"},
    {"query": "commerce exterieur", "sector": "Trade, Sanctions & Geopolitics"},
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


def _pick_all_winners(value: Any) -> str:
    """Extract up to 3 unique winner names from TED v3 winner-name structure."""
    names: list[str] = []

    def _walk(obj: Any) -> None:
        if obj is None:
            return
        if isinstance(obj, str):
            s = " ".join(obj.split())
            if s and s not in names:
                names.append(s)
        elif isinstance(obj, list):
            for x in obj:
                _walk(x)
        elif isinstance(obj, dict):
            for k in ("eng", "fra", "deu", "spa"):
                if k in obj:
                    _walk(obj[k])
            for k, v in obj.items():
                if k not in ("eng", "fra", "deu", "spa"):
                    _walk(v)

    _walk(value)
    if not names:
        return ""
    if len(names) <= 2:
        return " / ".join(names)
    return f"{names[0]} / {names[1]} (+{len(names) - 2})"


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


def _parse_float(raw: Any) -> float | None:
    if raw is None:
        return None
    if isinstance(raw, list):
        raw = raw[0] if raw else None
    if raw is None:
        return None
    try:
        val = float(str(raw).replace(" ", "").replace(",", "."))
        return val if val > 100 else None  # Ignore placeholder values like 1
    except (ValueError, TypeError):
        return None


def _pick_first_str(raw: Any) -> str:
    if isinstance(raw, list):
        return str(raw[0]).strip() if raw else ""
    return str(raw or "").strip()


def _format_duration(val: Any, unit: Any) -> str:
    v = _pick_first_str(val)
    u = _pick_first_str(unit).upper()
    if not v:
        return ""
    if u in ("MONTH", "MONTHS", "MON"):
        return f"{v} mo"
    if u in ("YEAR", "YEARS", "ANN"):
        return f"{v} yr"
    if u in ("DAY", "DAYS"):
        return f"{v} d"
    return f"{v} {u.lower()}".strip()


def _extract_boamp_donnees_meta(donnees_raw: Any, is_award: bool = False) -> dict[str, Any]:
    """Safely extract value, currency, duration, and lots count from BOAMP donnees JSON/text."""
    meta: dict[str, Any] = {
        "value_amount": None,
        "value_currency": "",
        "duration_display": "",
        "lots_count": None,
    }
    if not donnees_raw:
        return meta
    text = donnees_raw if isinstance(donnees_raw, str) else json.dumps(donnees_raw, ensure_ascii=False)

    # Order of value tags depends on notice kind
    if is_award:
        val_tags = (
            "cbc:TotalAmount",
            "efbc:OverallMaximumFrameworkContractsAmount",
            "VALEUR_TOTALE",
            "MONTANT_HT",
            "cbc:EstimatedOverallContractAmount",
        )
    else:
        val_tags = (
            "cbc:EstimatedOverallContractAmount",
            "efbc:OverallMaximumFrameworkContractsAmount",
            "cbc:TotalAmount",
            "VALEUR_ESTIMEE",
            "MONTANT_HT",
        )

    for tag in val_tags:
        m = re.search(rf'"{re.escape(tag)}"\s*:\s*(\{{[^}}]+\}}|"[^"]+"|\d+(?:\.\d+)?)', text)
        if not m:
            continue
        blob = m.group(1)
        cur = "EUR"
        cur_m = re.search(r'"@currencyID"\s*:\s*"([A-Z]{3})"', blob)
        if cur_m:
            cur = cur_m.group(1)
        num_m = re.search(r'"#text"\s*:\s*"?([\d.]+)"?', blob)
        num_str = num_m.group(1) if num_m else blob.strip('"')
        val = _parse_float(num_str)
        if val is not None:
            meta["value_amount"] = val
            meta["value_currency"] = cur
            break

    dur_m = re.search(r'"cbc:DurationMeasure"\s*:\s*\{[^}]*"@unitCode"\s*:\s*"([^"]+)"[^}]*"#text"\s*:\s*"?(\d+)"?', text)
    if not dur_m:
        dur_m = re.search(r'"cbc:DurationMeasure"\s*:\s*\{[^}]*"#text"\s*:\s*"?(\d+)"?[^}]*"@unitCode"\s*:\s*"([^"]+)"', text)
        if dur_m:
            meta["duration_display"] = _format_duration(dur_m.group(1), dur_m.group(2))
    else:
        meta["duration_display"] = _format_duration(dur_m.group(2), dur_m.group(1))

    lot_ids = set(re.findall(r'"LOT-\d+"', text))
    if lot_ids:
        meta["lots_count"] = len(lot_ids)

    return meta


def _make_session() -> requests.Session:
    session = requests.Session()
    session.headers.update({"User-Agent": USER_AGENT, "Accept": "application/json"})
    return session


def _health(source: str, label: str, records: list[dict[str, Any]], errors: list[str], t0: float) -> dict[str, Any]:
    latency_ms = int((time.perf_counter() - t0) * 1000)
    status = "OK" if records and not errors else ("DEGRADED" if records else "ERROR")
    return {
        "source": source,
        "label": label,
        "status": status,
        "raw_count": len(records),
        "latency_ms": latency_ms,
        "errors": errors,
        "checked_at_utc": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
    }


def _clean_boamp_winner(raw_titulaire: Any) -> str:
    if not raw_titulaire:
        return ""
    if isinstance(raw_titulaire, list):
        items = [" ".join(str(x).split()) for x in raw_titulaire if x]
        if not items:
            return ""
        uniq = list(dict.fromkeys(items))
        return " / ".join(uniq[:2]) + (f" (+{len(uniq) - 2})" if len(uniq) > 2 else "")
    return " ".join(str(raw_titulaire).split())


def collect_boamp(session: requests.Session) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    t0 = time.perf_counter()
    records: list[dict[str, Any]] = []
    errors: list[str] = []

    for bucket in BOAMP_BUCKETS:
        params = {
            "where": f"nature!='ATTRIBUTION' AND {bucket['objet_where']}",
            "limit": bucket["limit"],
            "order_by": "dateparution desc",
        }
        try:
            resp = session.get(BOAMP_ENDPOINT, params=params, timeout=REQUEST_TIMEOUT)
            resp.raise_for_status()
            payload = resp.json()
            for item in payload.get("results", []):
                idweb = str(item.get("idweb") or "").strip()
                objet = str(item.get("objet") or "").strip()
                if not idweb or not objet:
                    continue
                buyer = str(item.get("nomacheteur") or "French Contracting Authority").strip()
                pub_date = _clean_date(item.get("dateparution"))
                deadline = _clean_date(item.get("datelimitereponse"))
                type_marche = item.get("type_marche")
                type_label = ", ".join(str(x) for x in type_marche if x) if isinstance(type_marche, list) else str(type_marche or "").strip()
                depts = item.get("code_departement")
                dept_label = ", ".join(str(x) for x in depts if x) if isinstance(depts, list) else str(depts or "").strip()
                proc_label = str(item.get("procedure_libelle") or "").strip()
                d_meta = _extract_boamp_donnees_meta(item.get("donnees"), is_award=False)
                canonical_url = f'https://www.boamp.fr/pages/avis/?q=idweb:"{idweb}"'

                summary_parts = []
                if type_label:
                    summary_parts.append(f"Contract type: {type_label}")
                if proc_label:
                    summary_parts.append(f"Procedure: {proc_label}")
                if dept_label:
                    summary_parts.append(f"Dept: {dept_label}")
                if d_meta["lots_count"]:
                    summary_parts.append(f"Lots: {d_meta['lots_count']}")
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
                        "notice_kind": "TENDER",
                        "title": objet,
                        "buyer": buyer,
                        "country": "FRA",
                        "sector_hint": bucket["sector"],
                        "published_date": pub_date,
                        "deadline": deadline,
                        "summary": " · ".join(summary_parts),
                        "url": canonical_url,
                        "value_amount": d_meta["value_amount"],
                        "value_currency": d_meta["value_currency"],
                        "procedure_type": proc_label,
                        "contract_type": type_label.split(",")[0].strip() if type_label else "",
                        "duration_display": d_meta["duration_display"],
                        "lots_count": d_meta["lots_count"],
                        "cpv_code": "",
                        "winner": "",
                        "extra": {"type_marche": type_label, "department": dept_label},
                    }
                )
        except Exception as exc:
            errors.append(f"{bucket['sector']}: {exc}")

    return records, _health("BOAMP", "BOAMP FR", records, errors, t0)


def collect_boamp_awards(session: requests.Session) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    t0 = time.perf_counter()
    records: list[dict[str, Any]] = []
    errors: list[str] = []

    for bucket in BOAMP_BUCKETS:
        params = {
            "where": f"nature='ATTRIBUTION' AND {bucket['objet_where']}",
            "limit": 30,
            "order_by": "dateparution desc",
        }
        try:
            resp = session.get(BOAMP_ENDPOINT, params=params, timeout=REQUEST_TIMEOUT)
            resp.raise_for_status()
            payload = resp.json()
            for item in payload.get("results", []):
                idweb = str(item.get("idweb") or "").strip()
                objet = str(item.get("objet") or "").strip()
                if not idweb or not objet:
                    continue
                buyer = str(item.get("nomacheteur") or "French Contracting Authority").strip()
                pub_date = _clean_date(item.get("dateparution"))
                type_marche = item.get("type_marche")
                type_label = ", ".join(str(x) for x in type_marche if x) if isinstance(type_marche, list) else str(type_marche or "").strip()
                depts = item.get("code_departement")
                dept_label = ", ".join(str(x) for x in depts if x) if isinstance(depts, list) else str(depts or "").strip()
                proc_label = str(item.get("procedure_libelle") or "").strip()
                winner = _clean_boamp_winner(item.get("titulaire"))
                d_meta = _extract_boamp_donnees_meta(item.get("donnees"), is_award=True)
                canonical_url = f'https://www.boamp.fr/pages/avis/?q=idweb:"{idweb}"'

                summary_parts = ["Contract Award Notice (attribution)"]
                if winner:
                    summary_parts.append(f"Awarded to: {winner}")
                if type_label:
                    summary_parts.append(f"Contract type: {type_label}")
                if proc_label:
                    summary_parts.append(f"Procedure: {proc_label}")
                if dept_label:
                    summary_parts.append(f"Dept: {dept_label}")
                summary_parts.append("Primary record via DILA BOAMP OpenData.")

                records.append(
                    {
                        "id": f"BOAMP-AWD-{idweb}",
                        "source": "BOAMP_AWARD",
                        "source_label": "BOAMP AWARD",
                        "notice_kind": "AWARD",
                        "title": objet,
                        "buyer": buyer,
                        "country": "FRA",
                        "sector_hint": bucket["sector"],
                        "published_date": pub_date,
                        "deadline": "",
                        "summary": " · ".join(summary_parts),
                        "url": canonical_url,
                        "value_amount": d_meta["value_amount"],
                        "value_currency": d_meta["value_currency"],
                        "procedure_type": proc_label,
                        "contract_type": type_label.split(",")[0].strip() if type_label else "",
                        "duration_display": d_meta["duration_display"],
                        "lots_count": d_meta["lots_count"],
                        "cpv_code": "",
                        "winner": winner,
                        "extra": {"type_marche": type_label, "department": dept_label},
                    }
                )
        except Exception as exc:
            errors.append(f"{bucket['sector']}: {exc}")

    return records, _health("BOAMP_AWARD", "BOAMP Awards (FR)", records, errors, t0)


def collect_ted(session: requests.Session) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    t0 = time.perf_counter()
    records: list[dict[str, Any]] = []
    errors: list[str] = []
    since_date = (dt.date.today() - dt.timedelta(days=45)).strftime("%Y%m%d")

    for bucket in TED_BUCKETS:
        cpv_expr = " ".join(bucket["cpv"])
        payload = {
            "query": (
                f"notice-type IN (cn-standard cn-social pin-cfc-standard) "
                f"AND classification-cpv IN ({cpv_expr}) AND publication-date >= {since_date}"
            ),
            "fields": TED_FIELDS,
            "limit": bucket["limit"],
            "page": 1,
        }
        try:
            time.sleep(0.35)
            resp = session.post(
                TED_ENDPOINT,
                json=payload,
                headers={"Content-Type": "application/json", "Accept": "application/json"},
                timeout=REQUEST_TIMEOUT,
            )
            if resp.status_code == 429:
                time.sleep(1.5)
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
                country = _pick_first_str(item.get("buyer-country")).upper() or "EUR"
                pub_date = _clean_date(item.get("publication-date"))
                deadline = _clean_date(item.get("deadline-receipt-request")) or _clean_date(
                    item.get("deadline-receipt-tender-date-lot")
                )
                cpvs = item.get("classification-cpv") or []
                cpv_codes = sorted({str(c) for c in cpvs if c})[:4] if isinstance(cpvs, list) else [str(cpvs)]
                proc_raw = _pick_first_str(item.get("procedure-type")).lower()
                proc_label = TED_PROC_MAP.get(proc_raw, proc_raw.upper() if proc_raw else "")
                nat_raw = _pick_first_str(item.get("contract-nature")).lower()
                contract_type = nat_raw.capitalize() if nat_raw else ""
                val_amount = _parse_float(item.get("estimated-value-glo")) or _parse_float(item.get("total-value"))
                val_cur = (
                    _pick_first_str(item.get("estimated-value-cur-glo")).upper()
                    or _pick_first_str(item.get("total-value-cur")).upper()
                )
                if val_amount is not None and not val_cur:
                    val_cur = "EUR"
                dur = _format_duration(item.get("duration-period-value-lot"), item.get("duration-period-unit-lot"))
                canonical_url = f"https://ted.europa.eu/en/notice/-/detail/{pub_num}"

                summary_parts = []
                if cpv_codes:
                    summary_parts.append(f"CPV: {', '.join(cpv_codes)}")
                if contract_type:
                    summary_parts.append(f"Contract type: {contract_type}")
                if proc_label:
                    summary_parts.append(f"Procedure: {proc_label}")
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
                        "notice_kind": "TENDER",
                        "title": title,
                        "buyer": buyer,
                        "country": country,
                        "sector_hint": bucket["sector"],
                        "published_date": pub_date,
                        "deadline": deadline,
                        "summary": " · ".join(summary_parts),
                        "url": canonical_url,
                        "value_amount": val_amount,
                        "value_currency": val_cur,
                        "procedure_type": proc_label,
                        "contract_type": contract_type,
                        "duration_display": dur,
                        "lots_count": None,
                        "cpv_code": cpv_codes[0] if cpv_codes else "",
                        "winner": "",
                        "extra": {"cpv": cpv_codes},
                    }
                )
        except Exception as exc:
            errors.append(f"{bucket['sector']}: {exc}")

    return records, _health("TED", "TED EU", records, errors, t0)


def collect_ted_awards(session: requests.Session) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    t0 = time.perf_counter()
    records: list[dict[str, Any]] = []
    errors: list[str] = []
    since_date = (dt.date.today() - dt.timedelta(days=60)).strftime("%Y%m%d")

    for bucket in TED_BUCKETS:
        cpv_expr = " ".join(bucket["cpv"])
        payload = {
            "query": (
                f"notice-type IN (can-standard can-social) "
                f"AND classification-cpv IN ({cpv_expr}) AND publication-date >= {since_date}"
            ),
            "fields": TED_FIELDS,
            "limit": 18,
            "page": 1,
        }
        try:
            time.sleep(0.35)
            resp = session.post(
                TED_ENDPOINT,
                json=payload,
                headers={"Content-Type": "application/json", "Accept": "application/json"},
                timeout=REQUEST_TIMEOUT,
            )
            if resp.status_code == 429:
                time.sleep(1.5)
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
                winner = _pick_all_winners(item.get("winner-name"))
                title = _pick_multilingual(item.get("notice-title")) or f"TED Award {pub_num}"
                buyer = _pick_multilingual(item.get("buyer-name")) or "EU Contracting Authority"
                country = _pick_first_str(item.get("buyer-country")).upper() or "EUR"
                pub_date = _clean_date(item.get("publication-date"))
                cpvs = item.get("classification-cpv") or []
                cpv_codes = sorted({str(c) for c in cpvs if c})[:4] if isinstance(cpvs, list) else [str(cpvs)]
                proc_raw = _pick_first_str(item.get("procedure-type")).lower()
                proc_label = TED_PROC_MAP.get(proc_raw, proc_raw.upper() if proc_raw else "")
                nat_raw = _pick_first_str(item.get("contract-nature")).lower()
                contract_type = nat_raw.capitalize() if nat_raw else ""
                val_amount = _parse_float(item.get("total-value")) or _parse_float(item.get("result-value-notice"))
                val_cur = (
                    _pick_first_str(item.get("total-value-cur")).upper()
                    or _pick_first_str(item.get("result-value-cur-notice")).upper()
                )
                if val_amount is not None and not val_cur:
                    val_cur = "EUR"
                dur = _format_duration(item.get("duration-period-value-lot"), item.get("duration-period-unit-lot"))
                canonical_url = f"https://ted.europa.eu/en/notice/-/detail/{pub_num}"

                summary_parts = ["EU Contract Award Notice (CAN)"]
                if winner:
                    summary_parts.append(f"Awarded to: {winner}")
                if cpv_codes:
                    summary_parts.append(f"CPV: {', '.join(cpv_codes)}")
                if proc_label:
                    summary_parts.append(f"Procedure: {proc_label}")
                summary_parts.append("Official EU award record via TED v3 API.")

                records.append(
                    {
                        "id": f"TED-AWD-{pub_num}",
                        "source": "TED_AWARD",
                        "source_label": "TED AWARD",
                        "notice_kind": "AWARD",
                        "title": title,
                        "buyer": buyer,
                        "country": country,
                        "sector_hint": bucket["sector"],
                        "published_date": pub_date,
                        "deadline": "",
                        "summary": " · ".join(summary_parts),
                        "url": canonical_url,
                        "value_amount": val_amount,
                        "value_currency": val_cur,
                        "procedure_type": proc_label,
                        "contract_type": contract_type,
                        "duration_display": dur,
                        "lots_count": None,
                        "cpv_code": cpv_codes[0] if cpv_codes else "",
                        "winner": winner,
                        "extra": {"cpv": cpv_codes},
                    }
                )
        except Exception as exc:
            errors.append(f"{bucket['sector']}: {exc}")

    return records, _health("TED_AWARD", "TED Awards (EU)", records, errors, t0)


def _parse_sedia_budget(md: dict[str, Any], identifier: str) -> float | None:
    bo_raw = (md.get("budgetOverview") or [None])[0]
    if not bo_raw:
        return None
    try:
        bo = json.loads(bo_raw)
        for acts in (bo.get("budgetTopicActionMap") or {}).values():
            for act in acts:
                if identifier and identifier in str(act.get("action", "")):
                    bym = act.get("budgetYearMap") or {}
                    total = sum(float(v) for v in bym.values() if str(v).replace(".", "", 1).isdigit())
                    return total if total > 0 else None
    except Exception:
        return None
    return None


def collect_eu_funding(session: requests.Session) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    t0 = time.perf_counter()
    records: list[dict[str, Any]] = []
    errors: list[str] = []

    for bucket in SEDIA_BUCKETS:
        query_obj = {
            "bool": {
                "must": [
                    {"terms": {"type": ["1", "2"]}},
                    {"terms": {"status": ["31094501", "31094502"]}},
                    {"terms": {"frameworkProgramme": bucket["programme_ids"]}},
                ]
            }
        }
        files = {
            "query": (None, json.dumps(query_obj), "application/json"),
            "languages": (None, json.dumps(["en"]), "application/json"),
            "sort": (None, json.dumps({"field": "startDate", "order": "DESC"}), "application/json"),
        }
        params = {
            "apiKey": "SEDIA",
            "text": bucket["text"],
            "pageSize": str(bucket["page_size"]),
            "pageNumber": "1",
        }
        try:
            resp = session.post(SEDIA_ENDPOINT, params=params, files=files, timeout=REQUEST_TIMEOUT)
            resp.raise_for_status()
            data = resp.json()
            for item in data.get("results", []):
                md = item.get("metadata") or {}
                ident = _pick_first_str(md.get("identifier"))
                if not ident:
                    continue
                title = _pick_first_str(md.get("title")) or str(item.get("summary") or ident).strip()
                pub_date = _clean_date(md.get("startDate"))
                deadline = _clean_date(md.get("deadlineDate"))
                budget_eur = _parse_sedia_budget(md, ident)
                canonical_url = (
                    "https://ec.europa.eu/info/funding-tenders/opportunities/portal/screen/"
                    f"opportunities/topic-details/{ident.lower()}"
                )
                status_code = _pick_first_str(md.get("status"))
                status_label = "Open for submission" if status_code == "31094501" else "Forthcoming call"

                summary_parts = [f"Programme: {bucket['label']}", f"Call ID: {ident}", status_label]
                if deadline:
                    summary_parts.append(f"Deadline: {deadline}")
                summary_parts.append("Official EC Funding & Tenders Portal (SEDIA API).")

                records.append(
                    {
                        "id": f"EUF-{ident[:28]}",
                        "source": "EU_FUNDING",
                        "source_label": "EU FUNDING",
                        "notice_kind": "FUNDING",
                        "title": title,
                        "buyer": bucket["buyer"],
                        "country": "EUR",
                        "sector_hint": bucket["sector"],
                        "published_date": pub_date,
                        "deadline": deadline,
                        "summary": " · ".join(summary_parts),
                        "url": canonical_url,
                        "value_amount": budget_eur,
                        "value_currency": "EUR" if budget_eur else "",
                        "procedure_type": f"EU Grant · {bucket['label']}",
                        "contract_type": "Grant",
                        "duration_display": "",
                        "lots_count": None,
                        "cpv_code": "",
                        "winner": "",
                        "extra": {"programme": bucket["label"], "call_id": ident},
                    }
                )
        except Exception as exc:
            errors.append(f"{bucket['label']}: {exc}")

    return records, _health("EU_FUNDING", "EU Funding (EDF/Digital/Horizon)", records, errors, t0)


def collect_us_bis(session: requests.Session) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    t0 = time.perf_counter()
    records: list[dict[str, Any]] = []
    errors: list[str] = []

    try:
        resp = session.get(
            FEDREG_BIS_ENDPOINT,
            params={
                "conditions[agencies][]": "industry-and-security-bureau",
                "per_page": 25,
                "order": "newest",
            },
            timeout=REQUEST_TIMEOUT,
        )
        resp.raise_for_status()
        data = resp.json()
        for doc in data.get("results", []):
            doc_num = str(doc.get("document_number") or "").strip()
            title = str(doc.get("title") or "").strip()
            url = str(doc.get("html_url") or "").strip()
            if not doc_num or not title or not url:
                continue
            pub_date = _clean_date(doc.get("publication_date"))
            doc_type = str(doc.get("type") or "Export Rule").strip()
            abstract = " ".join(str(doc.get("abstract") or "").split())
            if len(abstract) > 240:
                abstract = abstract[:237].rstrip() + "..."
            summary = f"{doc_type} · {abstract} · U.S. Federal Register (BIS)." if abstract else f"{doc_type} · U.S. Department of Commerce BIS Export Control notice via Federal Register API."

            records.append(
                {
                    "id": f"BIS-{doc_num}",
                    "source": "US_BIS",
                    "source_label": "US BIS",
                    "notice_kind": "EXPORT_CONTROL",
                    "title": title,
                    "buyer": "U.S. Bureau of Industry and Security (BIS)",
                    "country": "USA",
                    "sector_hint": "Semiconductors & Critical Tech",
                    "published_date": pub_date,
                    "deadline": "",
                    "summary": summary,
                    "url": url,
                    "value_amount": None,
                    "value_currency": "",
                    "procedure_type": doc_type,
                    "contract_type": "Export Control",
                    "duration_display": "",
                    "lots_count": None,
                    "cpv_code": "",
                    "winner": "",
                    "extra": {"document_number": doc_num, "doc_type": doc_type},
                }
            )
    except Exception as exc:
        errors.append(str(exc))

    return records, _health("US_BIS", "US BIS Export Controls", records, errors, t0)


def collect_eurlex(session: requests.Session) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """EUR-Lex Official Journal SPARQL with 120d window, retry & verified local cache fallback."""
    t0 = time.perf_counter()
    records: list[dict[str, Any]] = []
    errors: list[str] = []

    since_iso = (dt.date.today() - dt.timedelta(days=120)).isoformat()
    today_iso = dt.date.today().isoformat()
    sparql = f"""PREFIX cdm: <http://publications.europa.eu/ontology/cdm#>
SELECT DISTINCT ?celex ?date ?title WHERE {{
  ?work cdm:resource_legal_id_celex ?celex .
  ?work cdm:work_date_document ?date .
  ?exp cdm:expression_belongs_to_work ?work .
  ?exp cdm:expression_uses_language <http://publications.europa.eu/resource/authority/language/ENG> .
  ?exp cdm:expression_title ?title .
  FILTER(?date >= "{since_iso}"^^<http://www.w3.org/2001/XMLSchema#date>)
  FILTER(REGEX(STR(?title), "artificial intelligence|dual-use|semiconductor|defence|cybersecurity|critical raw|chips|space|energy|nuclear|trade|tariff|sanction|health|medicine|agriculture|sustainability|cloud|financial|competition", "i"))
}}
ORDER BY DESC(?date)
LIMIT 60"""

    for attempt in range(2):
        try:
            resp = session.get(
                EURLEX_SPARQL_ENDPOINT,
                params={"query": sparql, "format": "application/sparql-results+json"},
                headers={"Accept": "application/sparql-results+json, application/json, */*"},
                timeout=30,
            )
            resp.raise_for_status()
            rows = resp.json().get("results", {}).get("bindings", [])
            for row in rows:
                celex = str(row.get("celex", {}).get("value") or "").strip()
                pub_date = _clean_date(row.get("date", {}).get("value"))
                title = " ".join(str(row.get("title", {}).get("value") or "").split())
                if not celex or not title:
                    continue
                # Filter consolidated future-dated texts, future dates, and noisy agency budgets in Python
                if celex.startswith("0") or (pub_date and pub_date > today_iso):
                    continue
                if re.search(r"statement of revenue and expenditure|order of the general court", title, re.IGNORECASE):
                    continue
                if len(records) >= 20:
                    break
                canonical_url = f"https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX:{celex}"
                records.append(
                    {
                        "id": f"EURLX-{celex}",
                        "source": "EURLEX",
                        "source_label": "EUR-LEX",
                        "notice_kind": "REGULATORY",
                        "title": title,
                        "buyer": "European Union — Official Journal",
                        "country": "EUR",
                        "sector_hint": "Defense & Space",
                        "published_date": pub_date,
                        "deadline": "",
                        "summary": f"CELEX: {celex} · Official EU legislative or implementing act via EUR-Lex SPARQL.",
                        "url": canonical_url,
                        "value_amount": None,
                        "value_currency": "",
                        "procedure_type": "EU Legal Act",
                        "contract_type": "Regulation",
                        "duration_display": "",
                        "lots_count": None,
                        "cpv_code": "",
                        "winner": "",
                        "extra": {"celex": celex},
                    }
                )
            if records:
                EURLEX_CACHE_PATH.parent.mkdir(parents=True, exist_ok=True)
                EURLEX_CACHE_PATH.write_text(json.dumps(records, ensure_ascii=False, indent=2), encoding="utf-8")
                break
            if attempt == 0:
                time.sleep(0.5)
        except Exception as exc:
            if attempt == 1:
                errors.append(str(exc))

    if not records and EURLEX_CACHE_PATH.exists():
        try:
            cached = json.loads(EURLEX_CACHE_PATH.read_text(encoding="utf-8"))
            if isinstance(cached, list) and cached:
                records = cached
                errors = []
        except Exception:
            pass

    return records, _health("EURLEX", "EUR-Lex Official Journal", records, errors, t0)


def collect_ec_press(session: requests.Session) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """European Commission Presscorner API — defence, semiconductors & cybersecurity statements."""
    t0 = time.perf_counter()
    records: list[dict[str, Any]] = []
    errors: list[str] = []
    seen_refs: set[str] = set()

    for kw, sector_hint in (
        ("defence", "Defense & Space"),
        ("semiconductors", "Semiconductors & Critical Tech"),
        ("cybersecurity", "AI, Cyber & Digital Policy"),
        ("energy", "Energy, Nuclear & Industry"),
        ("trade", "Trade, Sanctions & Geopolitics"),
        ("health", "Health, Agri & Public Affairs"),
        ("agriculture", "Health, Agri & Public Affairs"),
        ("competition", "Trade, Sanctions & Geopolitics"),
    ):
        try:
            resp = session.get(
                EC_PRESS_ENDPOINT,
                params={"language": "en", "text": kw, "pagesize": 4},
                timeout=REQUEST_TIMEOUT,
            )
            resp.raise_for_status()
            for item in resp.json().get("docuLanguageListResources", []):
                ref = str(item.get("refCode") or "").strip()
                title = " ".join(re.sub(r"<[^>]+>", " ", str(item.get("title") or "")).split())
                if not ref or not title or ref in seen_refs:
                    continue
                if ref.upper().startswith("MEX/") or "daily news" in title.lower():
                    continue
                seen_refs.add(ref)
                pub_date = _clean_date(item.get("eventDate"))
                lead = " ".join(re.sub(r"<[^>]+>", " ", str(item.get("leadText") or "")).split())
                if len(lead) > 220:
                    lead = lead[:217].rstrip() + "..."
                detail_slug = ref.lower().replace("/", "_")
                canonical_url = f"https://ec.europa.eu/commission/presscorner/detail/en/{detail_slug}"
                records.append(
                    {
                        "id": f"ECPR-{ref.replace('/', '-')}",
                        "source": "EC_PRESS",
                        "source_label": "EC PRESS",
                        "notice_kind": "REGULATORY",
                        "title": title,
                        "buyer": "European Commission — Presscorner",
                        "country": "EUR",
                        "sector_hint": sector_hint,
                        "published_date": pub_date,
                        "deadline": "",
                        "summary": f"{ref}{' · ' + lead if lead else ''} · Official European Commission Presscorner API.",
                        "url": canonical_url,
                        "value_amount": None,
                        "value_currency": "",
                        "procedure_type": "EC Official Statement",
                        "contract_type": "Statement / Release",
                        "duration_display": "",
                        "lots_count": None,
                        "cpv_code": "",
                        "winner": "",
                        "extra": {"ref_code": ref},
                    }
                )
        except Exception as exc:
            errors.append(f"{kw}: {exc}")

    records.sort(key=lambda x: x["published_date"], reverse=True)
    return records[:24], _health("EC_PRESS", "EC Presscorner (DG DEFIS/EU)", records[:24], errors, t0)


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
                if last_mod and last_mod < "2023-01-01":
                    continue
                desc_raw = str(item.get("description") or "").replace("\r", " ").replace("\n", " ")
                desc_clean = " ".join(desc_raw.split())
                if len(desc_clean) > 220:
                    desc_clean = desc_clean[:217].rstrip() + "..."
                if not desc_clean:
                    desc_clean = f"Verified institutional dataset matching '{q['query']}' on data.gouv.fr."
                metrics = item.get("metrics") or {}
                views = metrics.get("views")
                summary = f"{desc_clean} · Views: {views}" if views is not None else desc_clean

                records.append(
                    {
                        "id": f"DGOV-{ds_id[:10]}",
                        "source": "INSTITUTIONAL",
                        "source_label": "INSTITUTIONAL",
                        "notice_kind": "INSTITUTIONAL",
                        "title": title,
                        "buyer": buyer,
                        "country": "FRA",
                        "sector_hint": q["sector"],
                        "published_date": last_mod,
                        "deadline": "",
                        "summary": summary,
                        "url": page_url,
                        "value_amount": None,
                        "value_currency": "",
                        "procedure_type": "Open Dataset",
                        "contract_type": "Dataset",
                        "duration_display": "",
                        "lots_count": None,
                        "cpv_code": "",
                        "winner": "",
                        "extra": {"query": q["query"], "tags": item.get("tags") or []},
                    }
                )
        except Exception as exc:
            errors.append(f"{q['query']}: {exc}")

    return records, _health("INSTITUTIONAL", "data.gouv.fr (FR)", records, errors, t0)


def collect_uk_fts(session: requests.Session) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """UK Find a Tender (OCDS) — post-Brexit defense, cyber, space & critical tech."""
    t0 = time.perf_counter()
    records: list[dict[str, Any]] = []
    errors: list[str] = []
    strat_kws = (
        "ministry of defence", "dstl", "defence", "defense", "military", "cyber",
        "radar", "drone", "uav", "satellite", "space", "semiconductor", "quantum",
        "artificial intelligence", "nuclear", "c-uas", "electronic warfare", "sovereign",
        "digital health", "nhs digital", "genomic", "pharma", "cloud", "data platform",
        "energy security", "smart grid", "gambling",
    )
    excl_kws = (
        "furniture", "tent", "boiler", "plant room", "catering", "cleaning", "asbestos",
        "roofing", "plumbing", "painting", "food to go", "weight management",
        "patient transport", "neighborhood service", "dispensing service",
        "teledermatology", "decontamination", "mental health", "wellbeing",
    )
    url: str | None = f"{UK_FTS_ENDPOINT}?limit=100&stages=tender"

    try:
        for _ in range(4):
            if not url:
                break
            resp = session.get(url, timeout=REQUEST_TIMEOUT)
            resp.raise_for_status()
            data = resp.json()
            for rel in data.get("releases", []):
                tnd = rel.get("tender") or {}
                byr = rel.get("buyer") or {}
                title = " ".join(str(tnd.get("title") or "").split())
                buyer = " ".join(str(byr.get("name") or "UK Contracting Authority").split())
                if not title:
                    continue
                blob = f"{title} {buyer}".lower()
                if not any(k in blob for k in strat_kws) or any(e in blob for e in excl_kws):
                    continue
                rel_id = str(rel.get("id") or rel.get("ocid") or "").strip()
                pub_date = _clean_date(rel.get("date"))
                deadline = _clean_date((tnd.get("tenderPeriod") or {}).get("endDate"))
                val_obj = tnd.get("value") or {}
                val_amount = _parse_float(val_obj.get("amount"))
                val_cur = str(val_obj.get("currency") or "GBP").upper() if val_amount is not None else ""
                proc = str(tnd.get("procurementMethodDetails") or "").strip()
                cpv = str((tnd.get("classification") or {}).get("id") or "").strip()
                notice_url = f"https://www.find-tender.service.gov.uk/Notice/{rel_id}" if rel_id else "https://www.find-tender.service.gov.uk/"

                sector = "Energy, Nuclear & Industry"
                if any(k in blob for k in ("defence", "defense", "military", "mod", "dstl", "radar", "drone", "uav", "satellite", "space", "c-uas")):
                    sector = "Defense & Space"
                elif any(k in blob for k in ("cyber", "artificial intelligence", "cloud", "data platform", "digital", "gambling")):
                    sector = "AI, Cyber & Digital Policy"
                elif any(k in blob for k in ("semiconductor", "quantum")):
                    sector = "Semiconductors & Critical Tech"
                elif any(k in blob for k in ("digital health", "nhs digital", "genomic", "pharma")):
                    sector = "Health, Agri & Public Affairs"

                records.append(
                    {
                        "id": f"UKFTS-{rel_id[:20]}",
                        "source": "UK_FTS",
                        "source_label": "UK GOV",
                        "notice_kind": "TENDER",
                        "title": title,
                        "buyer": buyer,
                        "country": "GBR",
                        "sector_hint": sector,
                        "published_date": pub_date,
                        "deadline": deadline,
                        "summary": f"UK Find a Tender (OCDS){' · CPV: ' + cpv if cpv else ''}{' · Procedure: ' + proc if proc else ''}{' · Deadline: ' + deadline if deadline else ''}.",
                        "url": notice_url,
                        "value_amount": val_amount,
                        "value_currency": val_cur,
                        "procedure_type": proc,
                        "contract_type": str(tnd.get("mainProcurementCategory") or "").capitalize(),
                        "duration_display": "",
                        "lots_count": None,
                        "cpv_code": cpv,
                        "winner": "",
                        "extra": {"ocid": rel.get("ocid") or ""},
                    }
                )
            url = (data.get("links") or {}).get("next")
    except Exception as exc:
        errors.append(str(exc))

    return records, _health("UK_FTS", "UK Find a Tender (OCDS)", records, errors, t0)


def collect_decp_fr(session: requests.Session) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """DECP Bercy (decp_augmente) — notified French contracts with exact amount & winner."""
    t0 = time.perf_counter()
    records: list[dict[str, Any]] = []
    errors: list[str] = []

    params = {
        "where": (
            'montant >= 100000 AND ('
            'search(objetmarche, "cybersecurite") OR search(objetmarche, "drone") '
            'OR search(objetmarche, "radar") OR search(objetmarche, "intelligence artificielle") '
            'OR search(objetmarche, "satellite") OR search(objetmarche, "quantique") '
            'OR search(objetmarche, "optronique") OR search(objetmarche, "semi-conducteur") '
            'OR search(objetmarche, "militaire") OR search(objetmarche, "nucleaire") '
            'OR search(objetmarche, "hydrogene") OR search(objetmarche, "datacenter") '
            'OR search(objetmarche, "cloud") OR search(objetmarche, "spatial") '
            'OR search(objetmarche, "sante") OR search(objetmarche, "telecom") '
            'OR search(objetmarche, "eau"))'
        ),
        "order_by": "datenotification desc",
        "limit": 80,
    }
    try:
        resp = session.get(DECP_ENDPOINT, params=params, timeout=REQUEST_TIMEOUT)
        resp.raise_for_status()
        for item in resp.json().get("results", []):
            rid = str(item.get("id") or "").strip()
            title = " ".join(str(item.get("objetmarche") or "").split())
            if not rid or not title:
                continue
            buyer = " ".join(str(item.get("nomacheteur") or "French Contracting Authority").split())
            winner = " ".join(str(item.get("denominationunitelegale") or item.get("denominationsocialeetablissement") or "").split())
            val_amount = _parse_float(item.get("montant"))
            pub_date = _clean_date(item.get("datenotification") or item.get("datepublicationdonnees"))
            duree = item.get("dureemois")
            dur_disp = f"{int(duree)} mo" if isinstance(duree, (int, float)) and duree > 0 else ""
            proc = str(item.get("procedure") or "").strip()
            cpv = str(item.get("codecpv") or "").strip()
            canonical_url = f"https://data.economie.gouv.fr/explore/dataset/decp_augmente/table/?q={rid}"

            summary_parts = ["DECP Notified Contract (Bercy)"]
            if winner:
                summary_parts.append(f"Awarded to: {winner}")
            if proc:
                summary_parts.append(f"Procedure: {proc}")
            if dur_disp:
                summary_parts.append(f"Duration: {dur_disp}")
            if cpv:
                summary_parts.append(f"CPV: {cpv}")

            winner_siret = str(item.get("siretetablissement") or "").strip()
            records.append(
                {
                    "id": f"DECP-{rid[:18]}",
                    "source": "DECP_FR",
                    "source_label": "DECP FR",
                    "notice_kind": "AWARD",
                    "title": title,
                    "buyer": buyer,
                    "country": "FRA",
                    "sector_hint": "Defense & Space",
                    "published_date": pub_date,
                    "deadline": "",
                    "summary": " · ".join(summary_parts) + ".",
                    "url": canonical_url,
                    "value_amount": val_amount,
                    "value_currency": "EUR" if val_amount is not None else "",
                    "procedure_type": proc,
                    "contract_type": str(item.get("natureobjetmarche") or "").strip(),
                    "duration_display": dur_disp,
                    "lots_count": None,
                    "cpv_code": cpv,
                    "winner": winner,
                    "winner_siret": winner_siret,
                    "extra": {"siret": winner_siret},
                }
            )
    except Exception as exc:
        errors.append(str(exc))

    return records, _health("DECP_FR", "DECP Bercy (FR Contracts)", records, errors, t0)


def collect_us_itar_dfars(session: requests.Session) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """U.S. State Dept (DDTC / ITAR) & DoD (DFARS Rules) via Federal Register API."""
    t0 = time.perf_counter()
    records: list[dict[str, Any]] = []
    errors: list[str] = []

    queries = [
        (
            "ITAR",
            {
                "conditions[agencies][]": "state-department",
                "conditions[term]": 'ITAR OR "defense articles" OR munitions',
                "per_page": 12,
                "order": "newest",
            },
            "U.S. Department of State (DDTC / ITAR)",
            "ITAR / DDTC",
        ),
        (
            "DFARS",
            {
                "conditions[agencies][]": "defense-acquisition-regulations-system",
                "conditions[type][]": ["RULE", "PRORULE"],
                "per_page": 12,
                "order": "newest",
            },
            "U.S. DoD — Defense Acquisition Regulations (DFARS)",
            "DoD DFARS",
        ),
    ]
    for prefix, params, buyer, label_type in queries:
        try:
            resp = session.get(FEDREG_BIS_ENDPOINT, params=params, timeout=REQUEST_TIMEOUT)
            resp.raise_for_status()
            for doc in resp.json().get("results", []):
                doc_num = str(doc.get("document_number") or "").strip()
                title = " ".join(str(doc.get("title") or "").split())
                url = str(doc.get("html_url") or "").strip()
                if not doc_num or not title or not url:
                    continue
                pub_date = _clean_date(doc.get("publication_date"))
                doc_type = str(doc.get("type") or label_type).strip()
                abstract = " ".join(str(doc.get("abstract") or "").split())
                if len(abstract) > 220:
                    abstract = abstract[:217].rstrip() + "..."
                summary = f"{label_type} · {doc_type}{' · ' + abstract if abstract else ''} · U.S. Federal Register."

                records.append(
                    {
                        "id": f"{prefix}-{doc_num}",
                        "source": "US_ITAR_DOD",
                        "source_label": "US ITAR/DoD",
                        "notice_kind": "EXPORT_CONTROL",
                        "title": title,
                        "buyer": buyer,
                        "country": "USA",
                        "sector_hint": "Defense & Space",
                        "published_date": pub_date,
                        "deadline": "",
                        "summary": summary,
                        "url": url,
                        "value_amount": None,
                        "value_currency": "",
                        "procedure_type": f"{label_type} · {doc_type}",
                        "contract_type": "Export / Defense Rule",
                        "duration_display": "",
                        "lots_count": None,
                        "cpv_code": "",
                        "winner": "",
                        "extra": {"document_number": doc_num},
                    }
                )
        except Exception as exc:
            errors.append(f"{prefix}: {exc}")

    return records, _health("US_ITAR_DOD", "US ITAR / DDTC & DoD DFARS", records, errors, t0)


def collect_europarl(session: requests.Session) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """European Parliament Open Data API v2 — adopted plenary texts."""
    t0 = time.perf_counter()
    records: list[dict[str, Any]] = []
    errors: list[str] = []
    strat_kws = (
        "defence", "defense", "security", "ukraine", "artificial intelligence",
        "cyber", "semiconductor", "chips", "raw materials", "space", "dual-use",
        "export", "sanctions", "strategic", "industrial", "energy", "nuclear",
        "china", "trade", "tariff", "quantum", "health", "medicine",
        "agriculture", "sustainability", "cloud", "data", "financial", "competition",
    )

    try:
        cur_year = dt.date.today().year
        resp = session.get(
            EUROPARL_ENDPOINT,
            params={"format": "application/ld+json", "limit": 100, "year": cur_year},
            headers={"Accept": "application/ld+json, application/json"},
            timeout=REQUEST_TIMEOUT,
        )
        resp.raise_for_status()
        items = resp.json().get("data", [])
        if len(items) < 5:
            resp2 = session.get(
                EUROPARL_ENDPOINT,
                params={"format": "application/ld+json", "limit": 100},
                headers={"Accept": "application/ld+json, application/json"},
                timeout=REQUEST_TIMEOUT,
            )
            resp2.raise_for_status()
            items = resp2.json().get("data", [])

        for doc in items:
            ident = str(doc.get("identifier") or "").strip()
            td = doc.get("title_dcterms") or {}
            title = ""
            if isinstance(td, dict):
                title = str(td.get("en") or td.get("fr") or next(iter(td.values()), "")).strip()
            if not ident or not title:
                continue
            if not any(k in title.lower() for k in strat_kws):
                continue
            pub_date = _clean_date(doc.get("document_date"))
            url = f"https://www.europarl.europa.eu/doceo/document/{ident}_EN.html"
            records.append(
                {
                    "id": f"EP-{ident}",
                    "source": "EUROPARL",
                    "source_label": "EUROPARL",
                    "notice_kind": "REGULATORY",
                    "title": title,
                    "buyer": "European Parliament — Plenary",
                    "country": "EUR",
                    "sector_hint": "Defense & Space",
                    "published_date": pub_date,
                    "deadline": "",
                    "summary": f"Adopted text {ident} · European Parliament Open Data API v2.",
                    "url": url,
                    "value_amount": None,
                    "value_currency": "",
                    "procedure_type": "EP Adopted Text",
                    "contract_type": "Resolution / Act",
                    "duration_display": "",
                    "lots_count": None,
                    "cpv_code": "",
                    "winner": "",
                    "extra": {"identifier": ident},
                }
            )
    except Exception as exc:
        errors.append(str(exc))

    records.sort(key=lambda x: x["published_date"], reverse=True)
    return records[:25], _health("EUROPARL", "European Parliament API v2", records[:25], errors, t0)


def collect_cert_fr(session: requests.Session) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """ANSSI / CERT-FR official critical cyber alerts RSS (sorted newest-first)."""
    t0 = time.perf_counter()
    records: list[dict[str, Any]] = []
    errors: list[str] = []

    try:
        resp = session.get(
            CERT_FR_ENDPOINT,
            headers={"Accept": "application/rss+xml, application/xml, text/xml, */*"},
            timeout=REQUEST_TIMEOUT,
        )
        resp.raise_for_status()
        root = ET.fromstring(resp.content)
        parsed = []
        for it in root.findall(".//item"):
            pub_raw = it.findtext("pubDate") or ""
            title = " ".join(html.unescape(it.findtext("title") or "").split())
            link = (it.findtext("link") or "").strip()
            desc = " ".join(html.unescape(re.sub(r"<[^>]+>", " ", it.findtext("description") or "")).split())
            if not title or not link:
                continue
            try:
                dt_obj = parsedate_to_datetime(pub_raw)
                pub_iso = dt_obj.strftime("%Y-%m-%d")
            except Exception:
                pub_iso = ""
            parsed.append((pub_iso, title, link, desc))
        parsed.sort(key=lambda x: x[0], reverse=True)

        for idx, (pub_iso, title, link, desc) in enumerate(parsed[:15], start=1):
            code_m = re.search(r"(CERTFR-\d{4}-ALE-\d+)", link)
            rid = code_m.group(1) if code_m else f"CERTFR-{idx}"
            if len(desc) > 220:
                desc = desc[:217].rstrip() + "..."
            records.append(
                {
                    "id": rid,
                    "source": "CERT_FR",
                    "source_label": "CERT-FR",
                    "notice_kind": "REGULATORY",
                    "title": title,
                    "buyer": "ANSSI — CERT-FR",
                    "country": "FRA",
                    "sector_hint": "AI, Cyber & Digital Policy",
                    "published_date": pub_iso,
                    "deadline": "",
                    "summary": f"Critical cyber alert ({rid}){' · ' + desc if desc else ''} · Official ANSSI CERT-FR feed.",
                    "url": link,
                    "value_amount": None,
                    "value_currency": "",
                    "procedure_type": "Critical Cyber Alert",
                    "contract_type": "Security Alert",
                    "duration_display": "",
                    "lots_count": None,
                    "cpv_code": "",
                    "winner": "",
                    "extra": {"alert_id": rid},
                }
            )
    except Exception as exc:
        errors.append(str(exc))

    return records, _health("CERT_FR", "ANSSI / CERT-FR Alerts", records, errors, t0)


def _parse_rss_feed(
    session: requests.Session,
    url: str,
    source: str,
    source_label: str,
    health_label: str,
    buyer: str,
    country: str,
    sector_hint: str,
    limit: int = 15,
    id_prefix: str = "RSS",
    keywords: tuple[str, ...] | None = None,
    upgrade_https: bool = False,
    fix_double_slash: bool = False,
    proc_label: str = "Official Feed",
    contract_type: str = "Policy Release",
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    t0 = time.perf_counter()
    records: list[dict[str, Any]] = []
    errors: list[str] = []
    try:
        resp = session.get(
            url,
            headers={"Accept": "application/rss+xml, application/xml, text/xml, */*"},
            timeout=REQUEST_TIMEOUT,
        )
        resp.raise_for_status()
        root = ET.fromstring(resp.content)
        parsed = []
        for it in root.findall(".//item"):
            title = " ".join(re.sub(r"<[^>]+>", " ", html.unescape(html.unescape(it.findtext("title") or ""))).split())
            link = (it.findtext("link") or "").strip()
            pub_raw = it.findtext("pubDate") or it.findtext("{http://purl.org/dc/elements/1.1/}date") or ""
            desc = " ".join(re.sub(r"<[^>]+>", " ", html.unescape(html.unescape(it.findtext("description") or ""))).split())
            if not title or not link:
                continue
            if upgrade_https and link.startswith("http://"):
                link = "https://" + link[7:]
            if fix_double_slash:
                link = re.sub(r"(https?://[^/]+)//+", r"\1/", link)
            if keywords:
                hay = f"{title} {desc}".lower()
                if not any(k in hay for k in keywords):
                    continue
            pub_iso = ""
            if pub_raw:
                try:
                    pub_iso = parsedate_to_datetime(pub_raw).strftime("%Y-%m-%d")
                except Exception:
                    pub_iso = _clean_date(pub_raw)
            parsed.append((pub_iso, title, link, desc))
        parsed.sort(key=lambda x: x[0], reverse=True)
        for idx, (pub_iso, title, link, desc) in enumerate(parsed[:limit], start=1):
            slug = re.sub(r"[^A-Za-z0-9]+", "-", link.rstrip("/").split("/")[-1])[:18].strip("-")
            rid = f"{id_prefix}-{slug or idx}"
            if len(desc) > 220:
                desc = desc[:217].rstrip() + "..."
            summary = f"{proc_label}{' · ' + desc if desc else ''} · Official {source_label} feed."
            records.append(
                {
                    "id": rid,
                    "source": source,
                    "source_label": source_label,
                    "notice_kind": "REGULATORY",
                    "title": title,
                    "buyer": buyer,
                    "country": country,
                    "sector_hint": sector_hint,
                    "published_date": pub_iso,
                    "deadline": "",
                    "summary": summary,
                    "url": link,
                    "value_amount": None,
                    "value_currency": "",
                    "procedure_type": proc_label,
                    "contract_type": contract_type,
                    "duration_display": "",
                    "lots_count": None,
                    "cpv_code": "",
                    "winner": "",
                    "extra": {},
                }
            )
    except Exception as exc:
        errors.append(str(exc))
    return records, _health(source, health_label, records, errors, t0)


def collect_us_ofac_ustr(session: requests.Session) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """U.S. OFAC Sanctions & USTR Trade/Tariff actions via Federal Register API."""
    t0 = time.perf_counter()
    records: list[dict[str, Any]] = []
    errors: list[str] = []
    queries = [
        ("OFAC", "foreign-assets-control-office", "U.S. Treasury — OFAC Sanctions", "OFAC Sanctions"),
        ("USTR", "trade-representative-office-of-united-states", "Office of the U.S. Trade Representative (USTR)", "USTR Trade / Tariffs"),
    ]
    for prefix, agency, buyer, label_type in queries:
        try:
            resp = session.get(
                FEDREG_BIS_ENDPOINT,
                params={"conditions[agencies][]": agency, "per_page": 12, "order": "newest"},
                timeout=REQUEST_TIMEOUT,
            )
            resp.raise_for_status()
            for doc in resp.json().get("results", []):
                doc_num = str(doc.get("document_number") or "").strip()
                title = " ".join(str(doc.get("title") or "").split())
                url = str(doc.get("html_url") or "").strip()
                if not doc_num or not title or not url:
                    continue
                pub_date = _clean_date(doc.get("publication_date"))
                doc_type = str(doc.get("type") or label_type).strip()
                abstract = " ".join(str(doc.get("abstract") or "").split())
                if len(abstract) > 220:
                    abstract = abstract[:217].rstrip() + "..."
                records.append(
                    {
                        "id": f"{prefix}-{doc_num}",
                        "source": "US_OFAC_USTR",
                        "source_label": "US OFAC/USTR",
                        "notice_kind": "EXPORT_CONTROL",
                        "title": title,
                        "buyer": buyer,
                        "country": "USA",
                        "sector_hint": "Trade, Sanctions & Geopolitics",
                        "published_date": pub_date,
                        "deadline": "",
                        "summary": f"{label_type} · {doc_type}{' · ' + abstract if abstract else ''} · U.S. Federal Register.",
                        "url": url,
                        "value_amount": None,
                        "value_currency": "",
                        "procedure_type": f"{label_type} · {doc_type}",
                        "contract_type": "Sanctions / Trade Rule",
                        "duration_display": "",
                        "lots_count": None,
                        "cpv_code": "",
                        "winner": "",
                        "extra": {"document_number": doc_num},
                    }
                )
        except Exception as exc:
            errors.append(f"{prefix}: {exc}")
    return records, _health("US_OFAC_USTR", "US OFAC Sanctions & USTR Trade", records, errors, t0)


def collect_cisa_kev(session: requests.Session) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """CISA Known Exploited Vulnerabilities (KEV) Catalog — newest critical CVEs."""
    t0 = time.perf_counter()
    records: list[dict[str, Any]] = []
    errors: list[str] = []
    try:
        resp = session.get(CISA_KEV_ENDPOINT, timeout=REQUEST_TIMEOUT)
        resp.raise_for_status()
        vulns = resp.json().get("vulnerabilities", [])
        vulns.sort(key=lambda x: str(x.get("dateAdded") or ""), reverse=True)
        for v in vulns[:15]:
            cve = str(v.get("cveID") or "").strip()
            name = " ".join(str(v.get("vulnerabilityName") or cve).split())
            if not cve:
                continue
            vendor = str(v.get("vendorProject") or "").strip()
            product = str(v.get("product") or "").strip()
            pub_date = _clean_date(v.get("dateAdded"))
            desc = " ".join(str(v.get("shortDescription") or "").split())
            if len(desc) > 210:
                desc = desc[:207].rstrip() + "..."
            title = f"{cve} — {vendor} {product}: {name}".strip()
            records.append(
                {
                    "id": f"CISA-{cve}",
                    "source": "CISA_KEV",
                    "source_label": "CISA KEV",
                    "notice_kind": "REGULATORY",
                    "title": title,
                    "buyer": "U.S. CISA — Cybersecurity & Infrastructure Security Agency",
                    "country": "USA",
                    "sector_hint": "AI, Cyber & Digital Policy",
                    "published_date": pub_date,
                    "deadline": _clean_date(v.get("dueDate")),
                    "summary": f"KEV Advisory ({cve}){' · ' + desc if desc else ''} · Official CISA KEV catalog.",
                    "url": f"https://nvd.nist.gov/vuln/detail/{cve}",
                    "value_amount": None,
                    "value_currency": "",
                    "procedure_type": "Critical CVE Advisory",
                    "contract_type": "Cyber Alert",
                    "duration_display": "",
                    "lots_count": None,
                    "cpv_code": "",
                    "winner": "",
                    "extra": {"cve": cve, "vendor": vendor},
                }
            )
    except Exception as exc:
        errors.append(str(exc))
    return records, _health("CISA_KEV", "CISA KEV Cyber Advisories", records, errors, t0)


def collect_gov_uk(session: requests.Session) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """GOV.UK Search API — filtered to strategic UK regulators & ministries (>= 2025)."""
    t0 = time.perf_counter()
    records: list[dict[str, Any]] = []
    errors: list[str] = []
    seen_links: set[str] = set()
    queries = [
        (
            "artificial intelligence OR cyber security OR digital standards",
            ["department-for-science-innovation-and-technology", "ofcom", "department-for-culture-media-and-sport"],
            "AI, Cyber & Digital Policy",
        ),
        (
            "sanctions OR export control OR trade strategy OR tariff",
            ["foreign-commonwealth-development-office", "department-for-business-and-trade", "hm-treasury"],
            "Trade, Sanctions & Geopolitics",
        ),
        (
            "defence OR nuclear OR energy security",
            ["ministry-of-defence", "department-for-energy-security-and-net-zero"],
            "Energy, Nuclear & Industry",
        ),
    ]
    title_terms = (
        "ai", "artificial intelligence", "cyber", "digital", "semiconductor", "quantum",
        "sanction", "export", "trade", "tariff", "budget", "defence", "defense",
        "nuclear", "energy", "grid", "ofcom", "gambling", "space", "security",
    )
    for q, orgs, sector_hint in queries:
        try:
            resp = session.get(
                GOV_UK_SEARCH_ENDPOINT,
                params={
                    "q": q,
                    "filter_organisations": orgs,
                    "filter_content_store_document_type": ["news_story", "press_release", "consultation", "policy_paper"],
                    "count": 8,
                },
                timeout=REQUEST_TIMEOUT,
            )
            resp.raise_for_status()
            for item in resp.json().get("results", []):
                link = str(item.get("link") or "").strip()
                title = " ".join(html.unescape(str(item.get("title") or "")).split())
                pub_date = _clean_date(item.get("public_timestamp"))
                if not link or not title or link in seen_links:
                    continue
                if pub_date and pub_date < "2025-01-01":
                    continue
                if not any(tt in title.lower() for tt in title_terms):
                    continue
                seen_links.add(link)
                full_url = f"https://www.gov.uk{link}" if link.startswith("/") else link
                org_list = item.get("organisations") or []
                buyer = str(org_list[0].get("title") if org_list and isinstance(org_list[0], dict) else "UK Government").strip()
                desc = " ".join(html.unescape(str(item.get("description") or "")).split())
                if len(desc) > 210:
                    desc = desc[:207].rstrip() + "..."
                slug = re.sub(r"[^A-Za-z0-9]+", "-", link.strip("/").split("/")[-1])[:18].strip("-")
                records.append(
                    {
                        "id": f"UKGOV-{slug or len(records)+1}",
                        "source": "GOV_UK",
                        "source_label": "GOV.UK",
                        "notice_kind": "REGULATORY",
                        "title": title,
                        "buyer": buyer,
                        "country": "GBR",
                        "sector_hint": sector_hint,
                        "published_date": pub_date,
                        "deadline": "",
                        "summary": f"UK Official Policy Release{' · ' + desc if desc else ''} · GOV.UK API.",
                        "url": full_url,
                        "value_amount": None,
                        "value_currency": "",
                        "procedure_type": "UK Policy / Consultation",
                        "contract_type": "Regulation / Guidance",
                        "duration_display": "",
                        "lots_count": None,
                        "cpv_code": "",
                        "winner": "",
                        "extra": {"query": q},
                    }
                )
        except Exception as exc:
            errors.append(f"{q}: {exc}")
    return records, _health("GOV_UK", "GOV.UK Policy & Regulators", records, errors, t0)


def collect_swiss_fed(session: requests.Session) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    kws = (
        "ai", "artificial intelligence", "cyber", "sanction", "export", "trade",
        "tariff", "security", "defence", "defense", "energy", "nuclear", "research",
        "eu", "digital", "finance", "health", "agriculture", "space", "cern", "seco",
    )
    return _parse_rss_feed(
        session,
        SWISS_FED_RSS_ENDPOINT,
        "SWISS_FED",
        "SWISS GOV",
        "Swiss Federal Council (admin.ch)",
        "Swiss Federal Council — News Service Bund",
        "CHE",
        "Trade, Sanctions & Geopolitics",
        limit=15,
        id_prefix="CH",
        keywords=kws,
        proc_label="Swiss Federal Release",
        contract_type="Policy Release",
    )


def collect_senat_fr(session: requests.Session) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """French Senate Atom 1.0 legislative texts feed."""
    t0 = time.perf_counter()
    records: list[dict[str, Any]] = []
    errors: list[str] = []
    ns = {"a": "http://www.w3.org/2005/Atom"}
    try:
        resp = session.get(
            SENAT_ATOM_ENDPOINT,
            headers={"Accept": "application/atom+xml, application/xml, text/xml, */*"},
            timeout=REQUEST_TIMEOUT,
        )
        resp.raise_for_status()
        root = ET.fromstring(resp.content)
        entries = root.findall("a:entry", ns)
        local_excl = (
            "indemnites des maires", "indemnités des maires", "débroussaillement",
            "grand gibier", "dépôts illégaux", "boisement", "communes de moins de cent",
        )
        for idx, entry in enumerate(entries[:25], start=1):
            title = " ".join(html.unescape(entry.findtext("a:title", default="", namespaces=ns) or "").split())
            link_el = entry.find("a:link", ns)
            link = (link_el.attrib.get("href", "") if link_el is not None else "").strip()
            updated = entry.findtext("a:updated", default="", namespaces=ns) or entry.findtext("a:published", default="", namespaces=ns) or ""
            summary_raw = entry.findtext("a:summary", default="", namespaces=ns) or entry.findtext("a:content", default="", namespaces=ns) or ""
            desc = " ".join(html.unescape(re.sub(r"<[^>]+>", " ", summary_raw)).split())
            if not title or not link:
                continue
            if any(ex in title.lower() for ex in local_excl):
                continue
            if len(records) >= 15:
                break
            if len(desc) > 210:
                desc = desc[:207].rstrip() + "..."
            slug = re.sub(r"[^A-Za-z0-9]+", "-", link.rstrip("/").split("/")[-1])[:18].strip("-")
            records.append(
                {
                    "id": f"SENAT-{slug or idx}",
                    "source": "SENAT_FR",
                    "source_label": "SÉNAT FR",
                    "notice_kind": "REGULATORY",
                    "title": title,
                    "buyer": "Sénat — République française",
                    "country": "FRA",
                    "sector_hint": "Health, Agri & Public Affairs",
                    "published_date": _clean_date(updated),
                    "deadline": "",
                    "summary": f"Legislative text{' · ' + desc if desc else ''} · Official French Senate Atom feed.",
                    "url": link,
                    "value_amount": None,
                    "value_currency": "",
                    "procedure_type": "FR Legislative Text",
                    "contract_type": "Bill / Law",
                    "duration_display": "",
                    "lots_count": None,
                    "cpv_code": "",
                    "winner": "",
                    "extra": {},
                }
            )
    except Exception as exc:
        errors.append(str(exc))
    return records, _health("SENAT_FR", "Sénat FR Legislative Feed", records, errors, t0)


def collect_vie_publique(session: requests.Session) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    return _parse_rss_feed(
        session,
        VIE_PUBLIQUE_RSS_ENDPOINT,
        "VIE_PUBLIQUE",
        "VIE-PUBLIQUE",
        "Vie-Publique.fr (DILA FR)",
        "DILA — Vie-Publique.fr",
        "FRA",
        "Health, Agri & Public Affairs",
        limit=15,
        id_prefix="VP",
        proc_label="FR Public Policy Brief",
        contract_type="Institutional Brief",
    )


def collect_cnil_fr(session: requests.Session) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    return _parse_rss_feed(
        session,
        CNIL_RSS_ENDPOINT,
        "CNIL_FR",
        "CNIL FR",
        "CNIL (FR Data & AI Regulator)",
        "CNIL — Commission Nationale de l'Informatique et des Libertés",
        "FRA",
        "AI, Cyber & Digital Policy",
        limit=10,
        id_prefix="CNIL",
        proc_label="Data & AI Governance",
        contract_type="Guidance / Decision",
    )


def collect_ema_eu(session: requests.Session) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    recs, health = _parse_rss_feed(
        session,
        EMA_RSS_ENDPOINT,
        "EMA_EU",
        "EMA HEALTH",
        "European Medicines Agency (EMA)",
        "European Medicines Agency (EMA)",
        "EUR",
        "Health, Agri & Public Affairs",
        limit=16,
        id_prefix="EMA",
        proc_label="EU Health / Pharma Release",
        contract_type="Regulatory News",
    )
    skip = ("business hours", "holiday period", "end-of-year message")
    recs = [r for r in recs if not any(k in r["title"].lower() for k in skip)][:12]
    health["raw_count"] = len(recs)
    return recs, health


def collect_iaea_nuc(session: requests.Session) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    return _parse_rss_feed(
        session,
        IAEA_RSS_ENDPOINT,
        "IAEA_NUC",
        "IAEA NUCLEAR",
        "IAEA Nuclear Policy & Safety",
        "International Atomic Energy Agency (IAEA)",
        "EUR",
        "Energy, Nuclear & Industry",
        limit=12,
        id_prefix="IAEA",
        upgrade_https=True,
        proc_label="Nuclear Safety / Policy",
        contract_type="International Update",
    )


def collect_wto_trade(session: requests.Session) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    return _parse_rss_feed(
        session,
        WTO_RSS_ENDPOINT,
        "WTO_TRADE",
        "WTO TRADE",
        "WTO Global Trade & Tariffs",
        "World Trade Organization (WTO)",
        "CHE",
        "Trade, Sanctions & Geopolitics",
        limit=12,
        id_prefix="WTO",
        proc_label="Global Trade / Tariff Update",
        contract_type="Trade Policy",
    )


def collect_ecb_eu(session: requests.Session) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    return _parse_rss_feed(
        session,
        ECB_RSS_ENDPOINT,
        "ECB_EU",
        "ECB MACRO",
        "European Central Bank (ECB)",
        "European Central Bank (ECB)",
        "EUR",
        "Trade, Sanctions & Geopolitics",
        limit=12,
        id_prefix="ECB",
        fix_double_slash=True,
        proc_label="EU Macro / Monetary Release",
        contract_type="Central Bank Press",
    )


def collect_all() -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Run all 25 official live collectors independently so one hiccup never breaks the pipeline."""
    session = _make_session()
    collectors = [
        ("BOAMP", "BOAMP FR", collect_boamp),
        ("BOAMP_AWARD", "BOAMP Awards (FR)", collect_boamp_awards),
        ("DECP_FR", "DECP Bercy (FR Contracts)", collect_decp_fr),
        ("TED", "TED EU", collect_ted),
        ("TED_AWARD", "TED Awards (EU)", collect_ted_awards),
        ("UK_FTS", "UK Find a Tender (OCDS)", collect_uk_fts),
        ("EU_FUNDING", "EU Funding (EDF/Digital/Horizon)", collect_eu_funding),
        ("US_BIS", "US BIS Export Controls", collect_us_bis),
        ("US_ITAR_DOD", "US ITAR / DDTC & DoD DFARS", collect_us_itar_dfars),
        ("US_OFAC_USTR", "US OFAC Sanctions & USTR Trade", collect_us_ofac_ustr),
        ("CISA_KEV", "CISA KEV Cyber Advisories", collect_cisa_kev),
        ("GOV_UK", "GOV.UK Policy & Regulators", collect_gov_uk),
        ("SWISS_FED", "Swiss Federal Council (admin.ch)", collect_swiss_fed),
        ("EURLEX", "EUR-Lex Official Journal", collect_eurlex),
        ("EC_PRESS", "EC Presscorner (EU)", collect_ec_press),
        ("EUROPARL", "European Parliament API v2", collect_europarl),
        ("SENAT_FR", "Sénat FR Legislative Feed", collect_senat_fr),
        ("VIE_PUBLIQUE", "Vie-Publique.fr (DILA FR)", collect_vie_publique),
        ("CNIL_FR", "CNIL (FR Data & AI Regulator)", collect_cnil_fr),
        ("CERT_FR", "ANSSI / CERT-FR Alerts", collect_cert_fr),
        ("EMA_EU", "European Medicines Agency (EMA)", collect_ema_eu),
        ("IAEA_NUC", "IAEA Nuclear Policy & Safety", collect_iaea_nuc),
        ("WTO_TRADE", "WTO Global Trade & Tariffs", collect_wto_trade),
        ("ECB_EU", "European Central Bank (ECB)", collect_ecb_eu),
        ("INSTITUTIONAL", "data.gouv.fr (FR)", collect_datagouv),
    ]
    all_records: list[dict[str, Any]] = []
    all_health: list[dict[str, Any]] = []
    for src_id, label, fn in collectors:
        try:
            recs, health = fn(session)
            all_records.extend(recs)
            all_health.append(health)
        except Exception as exc:
            all_health.append(
                {
                    "source": src_id,
                    "label": label,
                    "status": "ERROR",
                    "raw_count": 0,
                    "latency_ms": 0,
                    "errors": [str(exc)],
                    "checked_at_utc": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
                }
            )
    return all_records, all_health


if __name__ == "__main__":
    raw, health = collect_all()
    print(f"Collected {len(raw)} raw records.")
    for h in health:
        print(f"  - {h['label']}: status={h['status']} raw={h['raw_count']} latency={h['latency_ms']}ms errors={len(h['errors'])}")
