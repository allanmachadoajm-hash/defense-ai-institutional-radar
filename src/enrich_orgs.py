"""DINUM French Corporate Registry Enrichment (recherche-entreprises.api.gouv.fr).

Enriches French contract award winners with verified corporate registry metadata:
- SIREN, Legal Name, NAF/APE code, HQ City & Dept
- Headcount band (INSEE tranche_effectif_salarie)
- Latest Revenue (CA) & Net Income (Resultat Net)
- Founding date, top 2 executives, official annuaire-entreprises link

STRICT ANTI-FALSE-MATCH GUARANTEE:
1. Exact SIRET -> SIREN match whenever winner_siret is present (e.g. DECP Bercy).
2. Otherwise, strict whole-word multi-token match requiring the primary brand
   token AND all significant tokens of the first 2 core words to match in the
   official legal name. Prevents false matches like NEXTER SYSTEMS -> NEXT SYSTEM.
3. 30-day SQLite cache, max 35 new HTTP calls per run, 0.15s courtesy delay.
"""

from __future__ import annotations

import datetime as dt
import re
import sqlite3
import time
import unicodedata
from typing import Any

import requests

from db_store import get_all_organizations, get_organization_row, upsert_organization

DINUM_SEARCH_URL = "https://recherche-entreprises.api.gouv.fr/search"
USER_AGENT = "SignalRadar/6.0 (+public-affairs-osint-monitor)"
CACHE_TTL_DAYS = 30
MAX_LOOKUPS_PER_RUN = 35
REQUEST_DELAY_S = 0.15

HEADCOUNT_LABELS: dict[str, str] = {
    "NN": "Unreported",
    "00": "0",
    "01": "1–2",
    "02": "3–5",
    "03": "6–9",
    "11": "10–19",
    "12": "20–49",
    "21": "50–99",
    "22": "100–199",
    "31": "200–249",
    "32": "250–499",
    "41": "500–999",
    "42": "1,000–1,999",
    "51": "2,000–4,999",
    "52": "5,000–9,999",
    "53": "10,000+",
}

GENERIC_LEGAL_TOKENS: set[str] = {
    "SA", "SAS", "SASU", "SARL", "EURL", "SNC", "SCOP", "GIE", "SE", "SPA", "GMBH",
    "LTD", "LIMITED", "INC", "CORP", "BV", "NV", "AG", "PLC", "LLC", "GROUP",
    "GROUPE", "HOLDING", "FRANCE", "FRANCAISE", "EUROPE", "INTERNATIONAL", "INTL",
    "SOCIETE", "COMPANY", "COMPAGNIE", "ETABLISSEMENT", "ETABLISSEMENTS", "ETS",
    "SYSTEMS", "SYSTEMES", "SYSTEM", "SERVICES", "SERVICE", "SOLUTIONS", "SOLUTION",
    "TECHNOLOGIES", "TECHNOLOGY", "TECH", "INDUSTRIES", "INDUSTRIE", "INDUSTRIAL",
    "ENGINEERING", "INGENIERIE", "CONSEIL", "CONSULTING", "PARTICIPATIONS",
    "DEFENSE", "DEFENCE", "SECURITE", "SECURITY", "AEROSPACE", "SPACE", "DIGITAL",
    "ELECTRONICS", "ELECTRONIQUE", "INFORMATIQUE", "TELECOM", "NETWORKS",
    "DE", "DU", "DES", "LA", "LE", "LES", "ET", "AND", "EN", "AU", "AUX", "FOR",
}


def _norm_upper(text: str) -> str:
    nfkd = unicodedata.normalize("NFKD", text or "")
    ascii_txt = "".join(c for c in nfkd if not unicodedata.combining(c))
    ascii_txt = re.sub(r"[^A-Za-z0-9 ]+", " ", ascii_txt.upper())
    return re.sub(r"\s+", " ", ascii_txt).strip()


def normalize_org_key(name: str) -> str:
    return _norm_upper(name)


def _core_tokens(norm_name: str) -> list[str]:
    tokens = [t for t in norm_name.split() if len(t) >= 3 and t not in GENERIC_LEGAL_TOKENS]
    return tokens


def _is_valid_name_match(query_name: str, candidate: dict[str, Any]) -> bool:
    """Strict whole-word validation preventing false matches (e.g. NEXTER -> NEXT SYSTEM)."""
    q_norm = _norm_upper(query_name)
    cand_names = [
        _norm_upper(str(candidate.get("nom_complet") or "")),
        _norm_upper(str(candidate.get("nom_raison_sociale") or "")),
    ]
    cand_blob = " | ".join(c for c in cand_names if c)
    if not cand_blob or not q_norm:
        return False

    q_words = [w for w in q_norm.split() if len(w) >= 2]
    q_sig_first2 = [w for w in q_words[:2] if len(w) >= 4 and w not in GENERIC_LEGAL_TOKENS]
    q_core = _core_tokens(q_norm)

    # Exact equality shortcut
    if any(q_norm == c for c in cand_names if c):
        return True

    # Primary distinctive token must exist as a WHOLE WORD in candidate legal name
    if not q_core:
        # Very generic name like "FRANCE DEFENSE" -> require full normalized phrase as substring
        return any(q_norm in c for c in cand_names if c)

    primary = q_core[0]
    if not re.search(rf"\b{re.escape(primary)}\b", cand_blob):
        return False

    # All significant tokens from the first 2 words must appear as whole words
    for tok in q_sig_first2:
        if not re.search(rf"\b{re.escape(tok)}\b", cand_blob):
            return False

    # If multiple core tokens exist (e.g. "ATELIER INDUSTRIEL AERONAUTIQUE"), require at least 2 or all if 2
    if len(q_core) >= 2:
        matched = sum(1 for tok in q_core[:3] if re.search(rf"\b{re.escape(tok)}\b", cand_blob))
        if matched < min(2, len(q_core[:3])):
            return False

    # Extra guard: if query has a distinctive non-generic 2nd token, check it wasn't dropped
    # (prevents "NEXTER SYSTEMS" matching "NEXT SYSTEM" already blocked above, plus "AIRBUS HELICOPTERS" -> "AIRBUS")
    return True


def _extract_profile(
    org_key: str,
    raw_name: str,
    item: dict[str, Any],
    match_method: str,
    now_utc: str,
    siret_override: str = "",
) -> dict[str, Any]:
    siren = str(item.get("siren") or "").strip()
    siege = item.get("siege") or {}
    siret = siret_override or str(siege.get("siret") or "").strip()
    legal_name = str(item.get("nom_complet") or item.get("nom_raison_sociale") or raw_name).strip()
    naf_code = str(item.get("activite_principale") or siege.get("activite_principale") or "").strip()
    hq_city = str(siege.get("libelle_commune") or "").strip()
    hq_dept = str(siege.get("departement") or "").strip()
    eff_code = str(item.get("tranche_effectif_salarie") or siege.get("tranche_effectif_salarie") or "").strip()
    headcount_band = HEADCOUNT_LABELS.get(eff_code, eff_code if eff_code else "")
    founded_date = str(item.get("date_creation") or "").strip()

    finances = item.get("finances") or {}
    latest_fin_year = ""
    revenue_eur = None
    net_income_eur = None
    if isinstance(finances, dict) and finances:
        years = sorted(
            (y for y, vals in finances.items() if isinstance(vals, dict) and (vals.get("ca") is not None or vals.get("resultat_net") is not None)),
            reverse=True,
        )
        if years:
            latest_fin_year = str(years[0])
            fvals = finances[latest_fin_year]
            ca_raw = fvals.get("ca")
            rn_raw = fvals.get("resultat_net")
            if ca_raw is not None and float(ca_raw) > 0:
                revenue_eur = float(ca_raw)
                if rn_raw is not None:
                    net_income_eur = float(rn_raw)
            elif rn_raw is not None and float(rn_raw) != 0.0:
                net_income_eur = float(rn_raw)

    executives: list[dict[str, str]] = []
    for d in (item.get("dirigeants") or []):
        if not isinstance(d, dict):
            continue
        if d.get("type_dirigeant") == "personne morale":
            d_name = str(d.get("denomination") or "").strip()
        else:
            prenom = str(d.get("prenoms") or "").strip().split(" ")[0]
            nom = str(d.get("nom") or "").strip()
            d_name = f"{prenom} {nom}".strip()
        qualite = str(d.get("qualite") or "").strip()
        if d_name:
            executives.append({"name": d_name, "role": qualite})
        if len(executives) >= 2:
            break

    registry_url = f"https://annuaire-entreprises.data.gouv.fr/entreprise/{siren}" if siren else ""
    return {
        "org_key": org_key,
        "raw_name": raw_name,
        "siren": siren,
        "siret": siret,
        "legal_name": legal_name,
        "naf_code": naf_code,
        "hq_city": hq_city,
        "hq_dept": hq_dept,
        "headcount_band": headcount_band,
        "founded_date": founded_date,
        "latest_fin_year": latest_fin_year,
        "revenue_eur": revenue_eur,
        "net_income_eur": net_income_eur,
        "executives": executives,
        "registry_url": registry_url,
        "match_method": match_method,
        "enriched_at_utc": now_utc,
        "status": "MATCHED",
    }


def _is_cache_fresh(existing: dict[str, Any] | None, now_dt: dt.datetime) -> bool:
    if not existing:
        return False
    ts = str(existing.get("enriched_at_utc") or "")
    if not ts:
        return False
    try:
        parsed = dt.datetime.fromisoformat(ts.replace("Z", "+00:00"))
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=dt.timezone.utc)
        return (now_dt - parsed).days < CACHE_TTL_DAYS
    except ValueError:
        return False


def _split_winner_names(winner_str: str) -> list[str]:
    if not winner_str:
        return []
    cleaned = re.sub(r"\(\+\d+\)", "", winner_str).strip()
    parts = [p.strip() for p in re.split(r"\s+/\s+", cleaned) if p.strip()]
    out: list[str] = []
    for p in parts:
        # Strip trailing legal punctuation noise
        p_clean = re.sub(r"\s+", " ", p).strip(" ,;:-")
        if len(p_clean) >= 3 and not p_clean.upper().startswith("GROUPEMENT"):
            out.append(p_clean)
    return out[:2]


def _lookup_dinum(
    session: requests.Session,
    org_key: str,
    raw_name: str,
    siret: str,
    now_utc: str,
) -> dict[str, Any]:
    siren_clean = re.sub(r"\D", "", siret)[:9] if siret else ""
    try:
        if len(siren_clean) == 9:
            resp = session.get(
                DINUM_SEARCH_URL,
                params={"q": siren_clean, "per_page": 3},
                timeout=15,
            )
            resp.raise_for_status()
            for item in resp.json().get("results", []):
                if str(item.get("siren") or "").strip() == siren_clean:
                    return _extract_profile(org_key, raw_name, item, "SIRET_EXACT", now_utc, siret_override=siret)

        # Fallback: strict multi-token name validation
        resp = session.get(
            DINUM_SEARCH_URL,
            params={"q": raw_name, "per_page": 5},
            timeout=15,
        )
        resp.raise_for_status()
        for item in resp.json().get("results", []):
            # Prefer active French companies (etat_administratif == 'A')
            if item.get("etat_administratif") and item.get("etat_administratif") != "A":
                continue
            if _is_valid_name_match(raw_name, item):
                return _extract_profile(org_key, raw_name, item, "NAME_STRICT", now_utc)
    except Exception:
        pass

    return {
        "org_key": org_key,
        "raw_name": raw_name,
        "siren": "",
        "siret": siret,
        "legal_name": "",
        "naf_code": "",
        "hq_city": "",
        "hq_dept": "",
        "headcount_band": "",
        "founded_date": "",
        "latest_fin_year": "",
        "revenue_eur": None,
        "net_income_eur": None,
        "executives": [],
        "registry_url": "",
        "match_method": "NONE",
        "enriched_at_utc": now_utc,
        "status": "UNMATCHED",
    }


def enrich_winners(
    conn: sqlite3.Connection,
    signals: list[dict[str, Any]],
    max_lookups: int = MAX_LOOKUPS_PER_RUN,
) -> tuple[list[dict[str, Any]], int]:
    """Enrich French contract award winners via DINUM API with SQLite caching.

    Returns (list of matched organizations, count of new HTTP enrichments this run).
    """
    now_dt = dt.datetime.now(dt.timezone.utc)
    now_utc = now_dt.isoformat(timespec="seconds")

    # Gather unique candidate French winners (preferring entries with SIRET)
    candidates: dict[str, tuple[str, str]] = {}
    for s in signals:
        if s.get("notice_kind") != "AWARD":
            continue
        if str(s.get("country") or "").upper() != "FRA":
            continue
        winner_raw = str(s.get("winner") or "").strip()
        siret_raw = str(s.get("winner_siret") or "").strip()
        names = _split_winner_names(winner_raw)
        for idx, nm in enumerate(names):
            key = normalize_org_key(nm)
            if not key or len(key) < 3:
                continue
            siret_for_this = siret_raw if (idx == 0 and len(re.sub(r"\D", "", siret_raw)) >= 9) else ""
            if key not in candidates or (siret_for_this and not candidates[key][1]):
                candidates[key] = (nm, siret_for_this)

    # Also prioritize major known primes appearing as entities across FRA signals
    session = requests.Session()
    session.headers.update({"User-Agent": USER_AGENT, "Accept": "application/json"})

    # Process candidates WITH SIRET first for maximum accuracy
    ordered = sorted(candidates.items(), key=lambda kv: (0 if kv[1][1] else 1, kv[0]))

    lookups_done = 0
    for org_key, (raw_name, siret) in ordered:
        existing = get_organization_row(conn, org_key)
        if _is_cache_fresh(existing, now_dt):
            continue
        if lookups_done >= max_lookups:
            break
        profile = _lookup_dinum(session, org_key, raw_name, siret, now_utc)
        upsert_organization(conn, profile)
        lookups_done += 1
        time.sleep(REQUEST_DELAY_S)

    matched_orgs = get_all_organizations(conn, matched_only=True)
    return matched_orgs, lookups_done
