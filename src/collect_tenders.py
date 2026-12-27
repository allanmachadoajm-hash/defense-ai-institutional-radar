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
import json
import re
import time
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

BOAMP_BUCKETS: list[dict[str, Any]] = [
    {
        "sector": "Defense & Dual-Use",
        "objet_where": (
            '(search(objet, "drone") OR search(objet, "radar") '
            'OR search(objet, "militaire") OR search(objet, "balistique") '
            'OR search(objet, "optronique") OR search(objet, "defense nationale") '
            'OR search(objet, "anti-drone") OR search(objet, "c-uas"))'
        ),
        "limit": 25,
    },
    {
        "sector": "AI & Cyber",
        "objet_where": (
            '(search(objet, "cybersecurite") OR search(objet, "intelligence artificielle") '
            'OR search(objet, "siem") OR search(objet, "cloud souverain") '
            'OR search(objet, "cryptographie") OR search(objet, "pentest") '
            'OR search(objet, "cyberdefense") OR search(objet, "analyse de la menace"))'
        ),
        "limit": 25,
    },
    {
        "sector": "Semiconductors & Critical Tech",
        "objet_where": (
            '(search(objet, "semi-conducteur") OR search(objet, "photonique") '
            'OR search(objet, "laser") OR search(objet, "quantique") '
            'OR search(objet, "satellite") OR search(objet, "spatial") '
            'OR search(objet, "microelectronique") OR search(objet, "optronique"))'
        ),
        "limit": 25,
    },
    {
        "sector": "Energy & Sovereignty",
        "objet_where": (
            '(search(objet, "hydrogene") OR search(objet, "nucleaire") '
            'OR search(objet, "decarbonation") OR search(objet, "batterie") '
            'OR search(objet, "souverainete") OR search(objet, "france 2030") '
            'OR search(objet, "smart grid") OR search(objet, "photovoltaique"))'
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
        "sector": "Defense & Dual-Use",
        "page_size": 12,
    },
    {
        "label": "Digital Europe",
        "programme_ids": ["43152860"],
        "text": "cybersecurity OR AI OR semiconductor OR chips OR cloud",
        "buyer": "European Commission — Digital Europe",
        "sector": "AI & Cyber",
        "page_size": 12,
    },
    {
        "label": "Horizon Europe",
        "programme_ids": ["43108390"],
        "text": 'semiconductor OR photonics OR quantum OR cybersecurity OR drone OR space OR "critical raw materials"',
        "buyer": "European Commission — Horizon Europe",
        "sector": "Semiconductors & Critical Tech",
        "page_size": 14,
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
            "limit": 20,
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
            "limit": 10,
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
                "per_page": 15,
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
    t0 = time.perf_counter()
    records: list[dict[str, Any]] = []
    errors: list[str] = []

    since_iso = (dt.date.today() - dt.timedelta(days=180)).isoformat()
    sparql = f"""PREFIX cdm: <http://publications.europa.eu/ontology/cdm#>
SELECT DISTINCT ?celex ?date ?title WHERE {{
  ?work cdm:resource_legal_id_celex ?celex .
  ?work cdm:work_date_document ?date .
  ?exp cdm:expression_belongs_to_work ?work .
  ?exp cdm:expression_uses_language <http://publications.europa.eu/resource/authority/language/ENG> .
  ?exp cdm:expression_title ?title .
  FILTER(?date >= "{since_iso}"^^<http://www.w3.org/2001/XMLSchema#date>)
  FILTER(REGEX(STR(?title), "artificial intelligence|dual-use|semiconductor|defence|cybersecurity|critical raw|chips|space", "i"))
}}
ORDER BY DESC(?date)
LIMIT 15"""

    try:
        resp = session.get(
            EURLEX_SPARQL_ENDPOINT,
            params={"query": sparql, "format": "application/sparql-results+json"},
            headers={"Accept": "application/sparql-results+json, application/json, */*"},
            timeout=35,
        )
        resp.raise_for_status()
        rows = resp.json().get("results", {}).get("bindings", [])
        for row in rows:
            celex = str(row.get("celex", {}).get("value") or "").strip()
            pub_date = _clean_date(row.get("date", {}).get("value"))
            title = " ".join(str(row.get("title", {}).get("value") or "").split())
            if not celex or not title:
                continue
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
                    "sector_hint": "Defense & Dual-Use",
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
    except Exception as exc:
        errors.append(str(exc))

    return records, _health("EURLEX", "EUR-Lex Official Journal", records, errors, t0)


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


def collect_all() -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Run all official live collectors independently so one hiccup never breaks the pipeline."""
    session = _make_session()
    collectors = [
        ("BOAMP", "BOAMP FR", collect_boamp),
        ("BOAMP_AWARD", "BOAMP Awards (FR)", collect_boamp_awards),
        ("TED", "TED EU", collect_ted),
        ("TED_AWARD", "TED Awards (EU)", collect_ted_awards),
        ("EU_FUNDING", "EU Funding (EDF/Digital/Horizon)", collect_eu_funding),
        ("US_BIS", "US BIS Export Controls", collect_us_bis),
        ("EURLEX", "EUR-Lex Official Journal", collect_eurlex),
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
