"""Cumulative SQLite intelligence store for EU-FR Defense & Tech Monitor v6.0.

Stdlib-only (sqlite3). Normalized schema:
- signals: cumulative procurement, award, grant & regulatory records
- organizations: DINUM-enriched French corporate registry profiles (30d cache)
- signal_entities: normalized many-to-many entity/prime index
- run_logs: ETL execution audit log
"""

from __future__ import annotations

import datetime as dt
import json
import sqlite3
from pathlib import Path
from typing import Any

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS signals (
    id TEXT PRIMARY KEY,
    source TEXT NOT NULL,
    source_label TEXT NOT NULL,
    notice_kind TEXT NOT NULL,
    title TEXT NOT NULL,
    buyer TEXT,
    is_sovereign_buyer INTEGER NOT NULL DEFAULT 0,
    country TEXT,
    sector TEXT,
    published_date TEXT,
    deadline TEXT,
    score INTEGER NOT NULL DEFAULT 0,
    score_breakdown_json TEXT,
    tags_json TEXT,
    entities_json TEXT,
    value_amount REAL,
    value_currency TEXT,
    value_eur REAL,
    value_display TEXT,
    procedure_type TEXT,
    contract_type TEXT,
    duration_display TEXT,
    lots_count INTEGER,
    cpv_code TEXT,
    cpv_label TEXT,
    lead_time_days INTEGER,
    winner TEXT,
    winner_siret TEXT,
    summary TEXT,
    url TEXT NOT NULL,
    first_seen_utc TEXT NOT NULL,
    last_seen_utc TEXT NOT NULL,
    run_count INTEGER NOT NULL DEFAULT 1,
    lifecycle_status TEXT NOT NULL DEFAULT 'PUBLISHED',
    extra_json TEXT
);

CREATE INDEX IF NOT EXISTS idx_signals_kind ON signals(notice_kind);
CREATE INDEX IF NOT EXISTS idx_signals_source ON signals(source);
CREATE INDEX IF NOT EXISTS idx_signals_sector ON signals(sector);
CREATE INDEX IF NOT EXISTS idx_signals_lifecycle ON signals(lifecycle_status);
CREATE INDEX IF NOT EXISTS idx_signals_published ON signals(published_date DESC);
CREATE INDEX IF NOT EXISTS idx_signals_score ON signals(score DESC);

CREATE TABLE IF NOT EXISTS organizations (
    org_key TEXT PRIMARY KEY,
    raw_name TEXT NOT NULL,
    siren TEXT,
    siret TEXT,
    legal_name TEXT,
    naf_code TEXT,
    hq_city TEXT,
    hq_dept TEXT,
    headcount_band TEXT,
    founded_date TEXT,
    latest_fin_year TEXT,
    revenue_eur REAL,
    net_income_eur REAL,
    executives_json TEXT,
    registry_url TEXT,
    match_method TEXT,
    enriched_at_utc TEXT NOT NULL,
    status TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_orgs_siren ON organizations(siren);
CREATE INDEX IF NOT EXISTS idx_orgs_status ON organizations(status);

CREATE TABLE IF NOT EXISTS signal_entities (
    signal_id TEXT NOT NULL,
    entity_name TEXT NOT NULL,
    PRIMARY KEY (signal_id, entity_name),
    FOREIGN KEY (signal_id) REFERENCES signals(id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_se_entity ON signal_entities(entity_name);

CREATE TABLE IF NOT EXISTS run_logs (
    run_id INTEGER PRIMARY KEY AUTOINCREMENT,
    run_at_utc TEXT NOT NULL,
    raw_collected INTEGER NOT NULL DEFAULT 0,
    normalized_count INTEGER NOT NULL DEFAULT 0,
    db_total_signals INTEGER NOT NULL DEFAULT 0,
    new_signals_count INTEGER NOT NULL DEFAULT 0,
    apis_ok INTEGER NOT NULL DEFAULT 0,
    apis_total INTEGER NOT NULL DEFAULT 0,
    orgs_enriched INTEGER NOT NULL DEFAULT 0,
    dropped_opsec INTEGER NOT NULL DEFAULT 0,
    duration_ms INTEGER NOT NULL DEFAULT 0
);
"""


def init_db(db_path: Path) -> sqlite3.Connection:
    """Open SQLite connection, enable foreign keys & WAL, and initialize schema."""
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute("PRAGMA foreign_keys=ON;")
    conn.executescript(SCHEMA_SQL)
    conn.commit()
    return conn


def _parse_iso_date(value: str) -> dt.date | None:
    if not value or len(value) < 10:
        return None
    try:
        return dt.date.fromisoformat(value[:10])
    except ValueError:
        return None


def _parse_iso_utc(value: str) -> dt.datetime | None:
    if not value:
        return None
    try:
        norm = value.replace("Z", "+00:00")
        parsed = dt.datetime.fromisoformat(norm)
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=dt.timezone.utc)
        return parsed
    except ValueError:
        return None


def compute_lifecycle_status(rec: dict[str, Any], today_iso: str) -> str:
    """Derive deterministic lifecycle status from notice_kind and deadline."""
    kind = str(rec.get("notice_kind") or "").upper()
    if kind == "AWARD":
        return "AWARDED"
    if kind in ("EXPORT_CONTROL", "REGULATORY"):
        return "ACTIVE_RULE"
    if kind == "INSTITUTIONAL":
        return "PUBLISHED"

    today = _parse_iso_date(today_iso) or dt.date.today()
    dl = _parse_iso_date(str(rec.get("deadline") or ""))
    if dl is None:
        return "PUBLISHED"
    days_left = (dl - today).days
    if days_left < 0:
        return "CLOSED"
    if days_left <= 14:
        return "CLOSING_SOON"
    return "OPEN"


def upsert_signals(
    conn: sqlite3.Connection,
    signals: list[dict[str, Any]],
    now_utc: str,
    today_iso: str,
) -> tuple[int, int]:
    """Upsert normalized signals, preserving first_seen_utc and incrementing run_count."""
    new_count = 0
    updated_count = 0

    existing_ids = {
        row["id"] for row in conn.execute("SELECT id FROM signals").fetchall()
    }

    with conn:
        for rec in signals:
            sid = str(rec.get("id") or "").strip()
            if not sid:
                continue
            lifecycle = compute_lifecycle_status(rec, today_iso)
            rec["lifecycle_status"] = lifecycle

            entities = rec.get("entities") or []
            tags = rec.get("tags") or []
            breakdown = rec.get("score_breakdown") or {}
            extra = rec.get("extra") or {}

            params = (
                sid,
                str(rec.get("source") or ""),
                str(rec.get("source_label") or ""),
                str(rec.get("notice_kind") or "TENDER"),
                str(rec.get("title") or ""),
                str(rec.get("buyer") or ""),
                1 if rec.get("is_sovereign_buyer") else 0,
                str(rec.get("country") or "EUR").upper(),
                str(rec.get("sector") or ""),
                str(rec.get("published_date") or ""),
                str(rec.get("deadline") or ""),
                int(rec.get("score") or 0),
                json.dumps(breakdown, ensure_ascii=False),
                json.dumps(tags, ensure_ascii=False),
                json.dumps(entities, ensure_ascii=False),
                rec.get("value_amount"),
                str(rec.get("value_currency") or ""),
                rec.get("value_eur"),
                str(rec.get("value_display") or ""),
                str(rec.get("procedure_type") or ""),
                str(rec.get("contract_type") or ""),
                str(rec.get("duration_display") or ""),
                rec.get("lots_count"),
                str(rec.get("cpv_code") or ""),
                str(rec.get("cpv_label") or ""),
                rec.get("lead_time_days"),
                str(rec.get("winner") or ""),
                str(rec.get("winner_siret") or ""),
                str(rec.get("summary") or ""),
                str(rec.get("url") or ""),
                now_utc,
                now_utc,
                lifecycle,
                json.dumps(extra, ensure_ascii=False),
            )

            conn.execute(
                """
                INSERT INTO signals (
                    id, source, source_label, notice_kind, title, buyer, is_sovereign_buyer,
                    country, sector, published_date, deadline, score, score_breakdown_json,
                    tags_json, entities_json, value_amount, value_currency, value_eur,
                    value_display, procedure_type, contract_type, duration_display, lots_count,
                    cpv_code, cpv_label, lead_time_days, winner, winner_siret, summary, url,
                    first_seen_utc, last_seen_utc, run_count, lifecycle_status, extra_json
                ) VALUES (
                    ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?,
                    ?, ?, ?, ?, ?, ?, ?, ?, ?, 1, ?, ?
                )
                ON CONFLICT(id) DO UPDATE SET
                    source = excluded.source,
                    source_label = excluded.source_label,
                    notice_kind = excluded.notice_kind,
                    title = excluded.title,
                    buyer = excluded.buyer,
                    is_sovereign_buyer = excluded.is_sovereign_buyer,
                    country = excluded.country,
                    sector = excluded.sector,
                    published_date = excluded.published_date,
                    deadline = excluded.deadline,
                    score = excluded.score,
                    score_breakdown_json = excluded.score_breakdown_json,
                    tags_json = excluded.tags_json,
                    entities_json = excluded.entities_json,
                    value_amount = excluded.value_amount,
                    value_currency = excluded.value_currency,
                    value_eur = excluded.value_eur,
                    value_display = excluded.value_display,
                    procedure_type = excluded.procedure_type,
                    contract_type = excluded.contract_type,
                    duration_display = excluded.duration_display,
                    lots_count = excluded.lots_count,
                    cpv_code = excluded.cpv_code,
                    cpv_label = excluded.cpv_label,
                    lead_time_days = excluded.lead_time_days,
                    winner = excluded.winner,
                    winner_siret = excluded.winner_siret,
                    summary = excluded.summary,
                    url = excluded.url,
                    last_seen_utc = excluded.last_seen_utc,
                    run_count = signals.run_count + 1,
                    lifecycle_status = excluded.lifecycle_status,
                    extra_json = excluded.extra_json
                """,
                params,
            )

            conn.execute("DELETE FROM signal_entities WHERE signal_id = ?", (sid,))
            for ent in entities:
                ent_clean = str(ent).strip()
                if ent_clean:
                    conn.execute(
                        "INSERT OR IGNORE INTO signal_entities (signal_id, entity_name) VALUES (?, ?)",
                        (sid, ent_clean),
                    )

            if sid in existing_ids:
                updated_count += 1
            else:
                new_count += 1

    return new_count, updated_count


def export_corpus(
    conn: sqlite3.Connection,
    now_utc: str,
    today_iso: str,
    limit: int = 600,
) -> list[dict[str, Any]]:
    """Export cumulative corpus with refreshed lifecycle_status and is_new_72h flag."""
    now_dt = _parse_iso_utc(now_utc) or dt.datetime.now(dt.timezone.utc)
    rows = conn.execute(
        """
        SELECT * FROM signals
        ORDER BY is_sovereign_buyer DESC, score DESC, published_date DESC
        LIMIT ?
        """,
        (limit,),
    ).fetchall()

    exported: list[dict[str, Any]] = []
    for row in rows:
        first_seen_str = str(row["first_seen_utc"] or "")
        first_dt = _parse_iso_utc(first_seen_str)
        is_new_72h = False
        if first_dt is not None:
            age_hours = (now_dt - first_dt).total_seconds() / 3600.0
            is_new_72h = age_hours <= 72.0

        rec: dict[str, Any] = {
            "id": row["id"],
            "source": row["source"],
            "source_label": row["source_label"],
            "notice_kind": row["notice_kind"],
            "title": row["title"],
            "buyer": row["buyer"] or "",
            "is_sovereign_buyer": bool(row["is_sovereign_buyer"]),
            "country": row["country"] or "EUR",
            "sector": row["sector"] or "",
            "published_date": row["published_date"] or "",
            "deadline": row["deadline"] or "",
            "score": int(row["score"] or 0),
            "score_breakdown": json.loads(row["score_breakdown_json"] or "{}"),
            "tags": json.loads(row["tags_json"] or "[]"),
            "entities": json.loads(row["entities_json"] or "[]"),
            "value_amount": row["value_amount"],
            "value_currency": row["value_currency"] or "",
            "value_eur": row["value_eur"],
            "value_display": row["value_display"] or "",
            "procedure_type": row["procedure_type"] or "",
            "contract_type": row["contract_type"] or "",
            "duration_display": row["duration_display"] or "",
            "lots_count": row["lots_count"],
            "cpv_code": row["cpv_code"] or "",
            "cpv_label": row["cpv_label"] or "",
            "lead_time_days": row["lead_time_days"],
            "winner": row["winner"] or "",
            "winner_siret": row["winner_siret"] or "",
            "summary": row["summary"] or "",
            "url": row["url"],
            "first_seen_utc": first_seen_str,
            "last_seen_utc": row["last_seen_utc"] or "",
            "run_count": int(row["run_count"] or 1),
            "is_new_72h": is_new_72h,
        }
        rec["lifecycle_status"] = compute_lifecycle_status(rec, today_iso)
        exported.append(rec)

    return exported


def upsert_organization(conn: sqlite3.Connection, org: dict[str, Any]) -> None:
    with conn:
        conn.execute(
            """
            INSERT INTO organizations (
                org_key, raw_name, siren, siret, legal_name, naf_code, hq_city, hq_dept,
                headcount_band, founded_date, latest_fin_year, revenue_eur, net_income_eur,
                executives_json, registry_url, match_method, enriched_at_utc, status
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(org_key) DO UPDATE SET
                raw_name = excluded.raw_name,
                siren = excluded.siren,
                siret = excluded.siret,
                legal_name = excluded.legal_name,
                naf_code = excluded.naf_code,
                hq_city = excluded.hq_city,
                hq_dept = excluded.hq_dept,
                headcount_band = excluded.headcount_band,
                founded_date = excluded.founded_date,
                latest_fin_year = excluded.latest_fin_year,
                revenue_eur = excluded.revenue_eur,
                net_income_eur = excluded.net_income_eur,
                executives_json = excluded.executives_json,
                registry_url = excluded.registry_url,
                match_method = excluded.match_method,
                enriched_at_utc = excluded.enriched_at_utc,
                status = excluded.status
            """,
            (
                org["org_key"],
                org.get("raw_name", ""),
                org.get("siren") or "",
                org.get("siret") or "",
                org.get("legal_name") or "",
                org.get("naf_code") or "",
                org.get("hq_city") or "",
                org.get("hq_dept") or "",
                org.get("headcount_band") or "",
                org.get("founded_date") or "",
                str(org.get("latest_fin_year") or ""),
                org.get("revenue_eur"),
                org.get("net_income_eur"),
                json.dumps(org.get("executives") or [], ensure_ascii=False),
                org.get("registry_url") or "",
                org.get("match_method") or "",
                org.get("enriched_at_utc") or "",
                org.get("status") or "UNMATCHED",
            ),
        )


def get_organization_row(conn: sqlite3.Connection, org_key: str) -> dict[str, Any] | None:
    row = conn.execute("SELECT * FROM organizations WHERE org_key = ?", (org_key,)).fetchone()
    if not row:
        return None
    return {
        "org_key": row["org_key"],
        "raw_name": row["raw_name"],
        "siren": row["siren"] or "",
        "siret": row["siret"] or "",
        "legal_name": row["legal_name"] or "",
        "naf_code": row["naf_code"] or "",
        "hq_city": row["hq_city"] or "",
        "hq_dept": row["hq_dept"] or "",
        "headcount_band": row["headcount_band"] or "",
        "founded_date": row["founded_date"] or "",
        "latest_fin_year": row["latest_fin_year"] or "",
        "revenue_eur": row["revenue_eur"],
        "net_income_eur": row["net_income_eur"],
        "executives": json.loads(row["executives_json"] or "[]"),
        "registry_url": row["registry_url"] or "",
        "match_method": row["match_method"] or "",
        "enriched_at_utc": row["enriched_at_utc"] or "",
        "status": row["status"] or "UNMATCHED",
    }


def get_all_organizations(conn: sqlite3.Connection, matched_only: bool = True) -> list[dict[str, Any]]:
    if matched_only:
        rows = conn.execute(
            """
            SELECT * FROM organizations
            WHERE status = 'MATCHED'
            ORDER BY COALESCE(revenue_eur, 0) DESC, legal_name ASC
            """
        ).fetchall()
    else:
        rows = conn.execute(
            "SELECT * FROM organizations ORDER BY status ASC, legal_name ASC, raw_name ASC"
        ).fetchall()
    return [
        {
            "org_key": r["org_key"],
            "raw_name": r["raw_name"],
            "siren": r["siren"] or "",
            "siret": r["siret"] or "",
            "legal_name": r["legal_name"] or "",
            "naf_code": r["naf_code"] or "",
            "hq_city": r["hq_city"] or "",
            "hq_dept": r["hq_dept"] or "",
            "headcount_band": r["headcount_band"] or "",
            "founded_date": r["founded_date"] or "",
            "latest_fin_year": r["latest_fin_year"] or "",
            "revenue_eur": r["revenue_eur"],
            "net_income_eur": r["net_income_eur"],
            "executives": json.loads(r["executives_json"] or "[]"),
            "registry_url": r["registry_url"] or "",
            "match_method": r["match_method"] or "",
            "enriched_at_utc": r["enriched_at_utc"] or "",
            "status": r["status"] or "UNMATCHED",
        }
        for r in rows
    ]


def log_run(conn: sqlite3.Connection, stats: dict[str, Any]) -> None:
    with conn:
        conn.execute(
            """
            INSERT INTO run_logs (
                run_at_utc, raw_collected, normalized_count, db_total_signals,
                new_signals_count, apis_ok, apis_total, orgs_enriched,
                dropped_opsec, duration_ms
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                stats.get("run_at_utc", dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")),
                int(stats.get("raw_collected", 0)),
                int(stats.get("normalized_count", 0)),
                int(stats.get("db_total_signals", 0)),
                int(stats.get("new_signals_count", 0)),
                int(stats.get("apis_ok", 0)),
                int(stats.get("apis_total", 0)),
                int(stats.get("orgs_enriched", 0)),
                int(stats.get("dropped_opsec", 0)),
                int(stats.get("duration_ms", 0)),
            ),
        )


def get_recent_runs(conn: sqlite3.Connection, limit: int = 15) -> list[dict[str, Any]]:
    rows = conn.execute(
        "SELECT * FROM run_logs ORDER BY run_id DESC LIMIT ?", (limit,)
    ).fetchall()
    return [dict(r) for r in rows]


def get_db_stats(conn: sqlite3.Connection) -> dict[str, Any]:
    total_signals = conn.execute("SELECT COUNT(*) FROM signals").fetchone()[0]
    new_72h_row = conn.execute(
        """
        SELECT COUNT(*) FROM signals
        WHERE julianday('now') - julianday(replace(replace(first_seen_utc, 'T', ' '), 'Z', '')) <= 3.0
        """
    ).fetchone()
    new_72h = int(new_72h_row[0]) if new_72h_row else 0
    matched_orgs = conn.execute(
        "SELECT COUNT(*) FROM organizations WHERE status = 'MATCHED'"
    ).fetchone()[0]
    total_runs = conn.execute("SELECT COUNT(*) FROM run_logs").fetchone()[0]
    lifecycle_rows = conn.execute(
        "SELECT lifecycle_status, COUNT(*) AS cnt FROM signals GROUP BY lifecycle_status"
    ).fetchall()
    return {
        "total_signals": int(total_signals),
        "new_72h": new_72h,
        "matched_orgs": int(matched_orgs),
        "total_runs": int(total_runs),
        "by_lifecycle": {r["lifecycle_status"]: int(r["cnt"]) for r in lifecycle_rows},
    }
