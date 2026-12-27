"""Build v6.0 EuroStrat Intelligence Monitor — Cross-Sector Anthology.

Upgrades v5.0 into an industrialized 25-API cross-sector intelligence platform:
- 6 Strategic Verticals covering every employer vertical (Defense & Space, AI/Cyber/Digital,
  Semiconductors & Critical Tech, Energy/Nuclear/Industry, Trade/Sanctions/Geopolitics,
  Health/Agri/Public Affairs)
- Cumulative SQLite Core (data/radar.db) with lifecycle tracking & NEW (<=72h) badges
- DINUM French Corporate Registry Enrichment (SIREN, NAF, HQ, Headcount, CA, Net Income, Executives)
- Module 01: Entities & Primes (+ DINUM Corporate Cards)
- Module 02: Interactive Relationship Graph (all 6 verticals & issuers)
- Module 03: 6x6 Cross-Sector Compliance & Export Risk Matrix
- Module 04: Database Explorer & ETL (paginated 50/page table, lifecycle filters, Full DB CSV/JSON,
  DINUM Corporate Directory, ETL Run Audit Log)
- Preserves EN/FR toggle, URL deep links, Watchlists, Memo Builder, Shortlist & hidden Apply Desk
"""

from __future__ import annotations

import json
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT_DIR / "data"
DOCS_DIR = ROOT_DIR / "docs"

HTML_TEMPLATE = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>EuroStrat Intelligence Monitor // Cross-Sector Anthology</title>
<style>
  :root {
    --bg: #080A0F;
    --surface: #0E1219;
    --elevated: #141A24;
    --hover: #1A2230;
    --border: #1E2634;
    --border-hi: #2E3A4D;
    --accent: #3B82F6;
    --accent-hi: #60A5FA;
    --accent-soft: rgba(59, 130, 246, 0.13);
    --ok: #10B981;
    --ok-soft: rgba(16, 185, 129, 0.13);
    --warn: #D97706;
    --warn-soft: rgba(217, 119, 6, 0.14);
    --alert: #EF4444;
    --alert-soft: rgba(239, 68, 68, 0.14);
    --teal: #14B8A6;
    --teal-soft: rgba(20, 184, 166, 0.14);
    --violet: #8B5CF6;
    --violet-soft: rgba(139, 92, 246, 0.14);
    --text-hi: #F3F5F8;
    --text: #CBD2DF;
    --muted: #8490A4;
    --dim: #5A6578;
    --sans: "Inter", "Segoe UI", -apple-system, BlinkMacSystemFont, Roboto, sans-serif;
    --mono: ui-monospace, SFMono-Regular, "JetBrains Mono", Menlo, Consolas, monospace;
    --sb-w: 236px;
  }

  * { box-sizing: border-box; margin: 0; padding: 0; }
  html, body {
    height: 100%; background: var(--bg); color: var(--text);
    font-family: var(--sans); font-size: 13px; line-height: 1.42;
    -webkit-font-smoothing: antialiased;
  }
  .num { font-family: var(--mono); font-variant-numeric: tabular-nums; }
  button, select, input, textarea { font-family: inherit; color: inherit; }

  /* TOP BAR (50px) */
  .topbar {
    position: sticky; top: 0; z-index: 60; height: 50px;
    display: flex; align-items: center; justify-content: space-between;
    gap: 12px; padding: 0 14px;
    background: rgba(8, 10, 15, 0.95); backdrop-filter: blur(8px);
    border-bottom: 1px solid var(--border);
  }
  .tb-left { display: flex; align-items: center; gap: 10px; min-width: 0; }
  .brand { display: flex; align-items: center; gap: 9px; cursor: pointer; flex-shrink: 0; }
  .brand-title { font-size: 13px; font-weight: 650; letter-spacing: -0.015em; color: var(--text-hi); white-space: nowrap; }
  .mob-menu-btn {
    display: none; width: 30px; height: 30px; border-radius: 5px;
    border: 1px solid var(--border-hi); background: var(--elevated);
    color: var(--text-hi); font-size: 15px; cursor: pointer; align-items: center; justify-content: center;
  }
  .tb-mid { display: flex; align-items: center; gap: 10px; font-size: 11px; color: var(--muted); white-space: nowrap; overflow: hidden; }
  .tb-mid strong { color: var(--text-hi); font-family: var(--mono); }
  .tb-right { display: flex; align-items: center; gap: 6px; flex-shrink: 0; }

  .btn {
    display: inline-flex; align-items: center; justify-content: center; gap: 5px;
    height: 28px; padding: 0 10px; border-radius: 5px; font-size: 11.5px; font-weight: 500;
    cursor: pointer; border: 1px solid var(--border-hi); background: var(--elevated);
    color: var(--text-hi); text-decoration: none; white-space: nowrap;
  }
  .btn:hover { background: var(--hover); border-color: #3E4C63; }
  .btn-primary { background: var(--accent); border-color: var(--accent); color: #FFFFFF; font-weight: 600; }
  .btn-primary:hover { background: #2563EB; }
  .btn-subtle { background: transparent; border-color: var(--border); color: var(--muted); }
  .btn-subtle:hover { color: var(--text-hi); background: var(--elevated); border-color: var(--border-hi); }
  .btn-sm { height: 24px; padding: 0 8px; font-size: 11px; }

  .lang-seg { display: inline-flex; border: 1px solid var(--border-hi); border-radius: 5px; overflow: hidden; background: var(--surface); }
  .lang-btn { height: 26px; padding: 0 7px; border: none; background: transparent; color: var(--muted); font-family: var(--mono); font-size: 10px; font-weight: 600; cursor: pointer; }
  .lang-btn.active { background: var(--elevated); color: var(--text-hi); }

  .status-pill {
    display: inline-flex; align-items: center; gap: 5px; height: 28px; padding: 0 9px;
    border-radius: 5px; background: var(--ok-soft); border: 1px solid rgba(16, 185, 129, 0.3);
    color: #34D399; font-family: var(--mono); font-size: 10.5px; font-weight: 600; cursor: pointer; white-space: nowrap;
  }
  .status-pill.degraded { background: var(--warn-soft); border-color: rgba(217, 119, 6, 0.35); color: #FBBF24; }
  .status-dot { width: 6px; height: 6px; border-radius: 50%; background: var(--ok); }
  .status-pill.degraded .status-dot { background: var(--warn); }

  /* APP SHELL WITH PERMANENT SIDEBAR */
  .app-shell { display: flex; min-height: calc(100vh - 50px); }
  .sidebar {
    width: var(--sb-w); flex-shrink: 0;
    position: sticky; top: 50px; height: calc(100vh - 50px);
    overflow-y: auto; background: #0B0E14;
    border-right: 1px solid var(--border);
    padding: 12px 10px 24px;
    display: flex; flex-direction: column; gap: 13px;
  }
  .sb-group-title {
    font-family: var(--mono); font-size: 9.5px; font-weight: 700;
    text-transform: uppercase; letter-spacing: 0.08em; color: var(--dim);
    padding: 0 8px; margin-bottom: 4px;
  }
  .sb-item {
    width: 100%; display: flex; align-items: center; justify-content: space-between; gap: 6px;
    padding: 6px 8px; border-radius: 5px; border: none; background: transparent;
    color: var(--muted); font-size: 11.8px; font-weight: 500; cursor: pointer; text-align: left;
    text-decoration: none;
  }
  .sb-item:hover { background: var(--elevated); color: var(--text-hi); }
  .sb-item.active { background: var(--accent-soft); color: var(--accent-hi); font-weight: 600; }
  .sb-item .sb-cnt {
    font-family: var(--mono); font-size: 9.8px; color: var(--muted);
    background: var(--elevated); border: 1px solid var(--border);
    padding: 0 5px; border-radius: 99px; line-height: 16px; flex-shrink: 0;
  }
  .sb-item.active .sb-cnt { background: rgba(59, 130, 246, 0.22); border-color: rgba(59, 130, 246, 0.4); color: var(--accent-hi); }
  .sb-wl-row { display: flex; align-items: center; gap: 2px; }
  .sb-wl-del {
    background: transparent; border: none; color: var(--dim); cursor: pointer;
    font-size: 10px; padding: 4px 5px; border-radius: 3px;
  }
  .sb-wl-del:hover { color: #F87171; background: var(--alert-soft); }

  .main-stage { flex: 1; min-width: 0; display: flex; flex-direction: column; }

  /* ANALYST STRIP */
  .analyst-strip {
    display: flex; align-items: flex-start; justify-content: space-between; gap: 12px;
    padding: 8px 16px;
    background: linear-gradient(90deg, rgba(59, 130, 246, 0.08), var(--bg) 55%);
    border-bottom: 1px solid var(--border); border-left: 3px solid var(--accent);
    font-size: 11.5px; line-height: 1.4;
  }
  .analyst-k { font-family: var(--mono); font-size: 9.5px; font-weight: 600; color: var(--accent-hi); text-transform: uppercase; letter-spacing: 0.05em; margin-bottom: 1px; }

  /* INSIGHTS STRIP */
  .insights-wrap { background: #0B0E14; border-bottom: 1px solid var(--border); padding: 9px 16px; }
  .insights-wrap.collapsed { display: none; }
  .insights-grid { display: grid; grid-template-columns: repeat(3, 1fr); gap: 9px; }
  .ins-card { background: var(--surface); border: 1px solid var(--border); border-radius: 6px; padding: 8px 10px; }
  .ins-title { font-family: var(--mono); font-size: 9.5px; font-weight: 600; text-transform: uppercase; letter-spacing: 0.06em; color: var(--muted); margin-bottom: 6px; display: flex; justify-content: space-between; }
  .bar-row { display: grid; grid-template-columns: 1fr auto; gap: 8px; padding: 2px 3px; border-radius: 3px; cursor: pointer; font-size: 11px; }
  .bar-row:hover { background: var(--hover); }
  .bar-lbl { color: var(--text); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .bar-val { font-family: var(--mono); font-size: 10.5px; color: var(--text-hi); font-weight: 600; }
  .bar-track { grid-column: 1/-1; height: 3px; background: var(--elevated); border-radius: 2px; overflow: hidden; margin-bottom: 2px; }
  .bar-fill { height: 100%; background: var(--accent); }
  .bar-fill.ok { background: var(--ok); }
  .bar-fill.warn { background: var(--warn); }
  .bar-fill.alert { background: var(--alert); }

  /* MILESTONES */
  .ms-grid { display: grid; grid-template-columns: repeat(6, 1fr); gap: 7px; }
  .ms-card {
    display: flex; flex-direction: column; gap: 3px; background: var(--surface);
    border: 1px solid var(--border); border-top: 2px solid var(--violet);
    border-radius: 6px; padding: 7px 9px; text-decoration: none;
  }
  .ms-card:hover { background: var(--elevated); border-color: var(--accent); }
  .ms-top { display: flex; justify-content: space-between; align-items: center; gap: 4px; }
  .ms-date { font-family: var(--mono); font-size: 9.5px; font-weight: 700; color: #C4B5FD; }
  .ms-tag { font-family: var(--mono); font-size: 8px; padding: 1px 4px; border-radius: 3px; background: var(--violet-soft); color: #C4B5FD; white-space: nowrap; }
  .ms-title { font-size: 10.5px; font-weight: 600; color: var(--text-hi); line-height: 1.25; }
  .ms-detail { font-size: 9px; color: var(--muted); line-height: 1.25; }

  /* FEED SPLIT WORKSPACE */
  .workspace { display: grid; grid-template-columns: 1fr 420px; align-items: start; }
  .list-pane { display: flex; flex-direction: column; min-width: 0; border-right: 1px solid var(--border); background: var(--bg); }
  .filter-bar { padding: 9px 16px; background: var(--surface); border-bottom: 1px solid var(--border); display: flex; flex-direction: column; gap: 7px; }
  .f-row { display: flex; align-items: center; gap: 6px; flex-wrap: wrap; }
  .search-in {
    flex: 1 1 200px; height: 30px; background: var(--bg); border: 1px solid var(--border-hi);
    border-radius: 5px; padding: 0 10px; font-size: 12px; color: var(--text-hi); outline: none;
  }
  .search-in:focus { border-color: var(--accent); }
  .sel { height: 30px; background: var(--bg); border: 1px solid var(--border-hi); border-radius: 5px; padding: 0 8px; font-size: 11.5px; color: var(--text-hi); outline: none; cursor: pointer; }
  .chip {
    padding: 3px 8px; border-radius: 4px; border: 1px solid var(--border);
    background: var(--bg); color: var(--muted); font-size: 10.8px; font-weight: 500; cursor: pointer;
  }
  .chip:hover { color: var(--text-hi); border-color: var(--border-hi); }
  .chip.active { background: var(--accent-soft); border-color: rgba(59, 130, 246, 0.45); color: var(--accent-hi); font-weight: 600; }

  .sig-row {
    display: grid; grid-template-columns: 22px 22px 1fr auto; gap: 9px;
    align-items: start; padding: 10.5px 16px; border-bottom: 1px solid #151C27; cursor: pointer;
  }
  .sig-row:hover { background: var(--surface); }
  .sig-row.selected { background: rgba(59, 130, 246, 0.08); box-shadow: inset 2.5px 0 0 var(--accent); }
  .memo-chk { margin-top: 4px; width: 14px; height: 14px; accent-color: var(--accent); cursor: pointer; }
  .star-btn { background: transparent; border: none; font-size: 14px; color: var(--dim); cursor: pointer; padding-top: 1px; }
  .star-btn.on { color: var(--accent-hi); }
  .sig-title { font-size: 12.8px; font-weight: 550; color: var(--text-hi); line-height: 1.35; display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden; }
  .sig-sub { display: flex; align-items: center; gap: 5px; flex-wrap: wrap; margin-top: 4px; font-size: 10.8px; color: var(--muted); }
  .sig-winner { font-size: 10.8px; color: #2DD4BF; font-weight: 600; margin-top: 3px; }
  .sig-right { display: flex; flex-direction: column; align-items: flex-end; gap: 4px; min-width: 112px; }

  /* PILLS */
  .pill { display: inline-flex; align-items: center; padding: 1.5px 6px; border-radius: 4px; font-family: var(--mono); font-size: 9.3px; font-weight: 600; white-space: nowrap; }
  .p-val { background: var(--ok-soft); color: #34D399; border: 1px solid rgba(16, 185, 129, 0.3); }
  .p-open { background: var(--ok-soft); color: #34D399; }
  .p-new { background: rgba(59, 130, 246, 0.22); color: #93C5FD; border: 1px solid rgba(59, 130, 246, 0.45); }
  .p-warn { background: var(--warn-soft); color: #FBBF24; border: 1px solid rgba(217, 119, 6, 0.32); }
  .p-alert { background: var(--alert-soft); color: #F87171; }
  .p-src { background: var(--elevated); color: var(--text); border: 1px solid var(--border-hi); }
  .p-award { background: var(--teal-soft); color: #2DD4BF; border: 1px solid rgba(20, 184, 166, 0.32); }
  .p-grant { background: var(--accent-soft); color: var(--accent-hi); border: 1px solid rgba(59, 130, 246, 0.35); }
  .p-bis { background: var(--alert-soft); color: #FCA5A5; border: 1px solid rgba(239, 68, 68, 0.35); }
  .p-reg { background: var(--violet-soft); color: #C4B5FD; border: 1px solid rgba(139, 92, 246, 0.35); }
  .p-sov { background: rgba(59, 130, 246, 0.14); color: #93C5FD; border: 1px solid rgba(59, 130, 246, 0.35); }
  .p-ent { background: #161D2B; color: #93C5FD; border: 1px solid #26344B; }

  /* STICKY DOSSIER */
  .dossier { position: sticky; top: 50px; height: calc(100vh - 50px); display: flex; flex-direction: column; min-height: 0; background: var(--surface); }
  .dos-banner { padding: 9px 15px; font-family: var(--mono); font-size: 10px; font-weight: 600; display: flex; justify-content: space-between; align-items: center; border-bottom: 1px solid var(--border); }
  .dos-banner.open { background: var(--ok-soft); color: #34D399; }
  .dos-banner.urgent { background: var(--alert-soft); color: #F87171; }
  .dos-banner.warn { background: var(--warn-soft); color: #FBBF24; }
  .dos-banner.award { background: var(--teal-soft); color: #2DD4BF; }
  .dos-banner.reg { background: var(--violet-soft); color: #C4B5FD; }
  .dos-banner.bis { background: var(--alert-soft); color: #FCA5A5; }
  .dos-banner.info { background: var(--elevated); color: var(--muted); }
  .dos-body { flex: 1; overflow-y: auto; padding: 14px 15px; }
  .dos-title { font-size: 14.5px; font-weight: 650; color: var(--text-hi); line-height: 1.35; margin: 9px 0 11px; }
  .winner-box { background: rgba(20, 184, 166, 0.09); border: 1px solid rgba(20, 184, 166, 0.35); border-radius: 6px; padding: 9px 11px; margin-bottom: 10px; }
  .dinum-card {
    background: #0B111B; border: 1px solid rgba(59, 130, 246, 0.35);
    border-radius: 6px; padding: 10px 11px; margin-bottom: 11px;
  }
  .dinum-hd { display: flex; justify-content: space-between; align-items: center; gap: 6px; margin-bottom: 7px; }
  .dinum-title { font-family: var(--mono); font-size: 9px; font-weight: 700; color: var(--accent-hi); text-transform: uppercase; letter-spacing: 0.06em; }
  .dinum-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 6px; font-size: 11px; }
  .dinum-k { font-family: var(--mono); font-size: 8.5px; color: var(--muted); text-transform: uppercase; }
  .dinum-v { color: var(--text-hi); font-weight: 550; }
  .fact-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 7px; margin-bottom: 11px; }
  .fact { background: var(--elevated); border: 1px solid var(--border); border-radius: 5px; padding: 7px 9px; }
  .fact-k { font-family: var(--mono); font-size: 8.8px; text-transform: uppercase; color: var(--muted); letter-spacing: 0.04em; }
  .fact-v { font-size: 11.3px; font-weight: 550; color: var(--text-hi); margin-top: 2px; word-break: break-word; }
  .dos-sec { background: var(--elevated); border: 1px solid var(--border); border-radius: 6px; padding: 10px 11px; margin-bottom: 10px; }
  .dos-sec-k { font-family: var(--mono); font-size: 9px; font-weight: 600; text-transform: uppercase; letter-spacing: 0.06em; color: var(--muted); margin-bottom: 6px; }
  .notes-area { width: 100%; min-height: 58px; background: var(--bg); border: 1px solid var(--border-hi); border-radius: 5px; padding: 7px 9px; font-size: 11.5px; color: var(--text-hi); margin-top: 7px; resize: vertical; outline: none; }
  .dos-foot { padding: 10px 15px; background: var(--bg); border-top: 1px solid var(--border); display: grid; grid-template-columns: 1fr 1fr; gap: 7px; }
  .mob-back-btn { display: none; background: transparent; border: 1px solid currentColor; border-radius: 4px; color: inherit; font-family: var(--mono); font-size: 10px; padding: 2px 6px; cursor: pointer; margin-right: 6px; }

  /* MODULE SHELL */
  .mod-wrap { padding: 18px 20px 36px; display: flex; flex-direction: column; gap: 13px; }
  .mod-head { display: flex; justify-content: space-between; align-items: flex-end; gap: 12px; flex-wrap: wrap; border-bottom: 1px solid var(--border); padding-bottom: 10px; }
  .mod-kicker { font-family: var(--mono); font-size: 10px; color: var(--accent-hi); text-transform: uppercase; letter-spacing: 0.08em; }
  .mod-head h1 { font-size: 19px; font-weight: 700; color: var(--text-hi); margin-top: 2px; }
  .mod-desc { font-size: 12px; color: var(--muted); }

  /* KPI ROW FOR MODULE 04 */
  .db-kpis { display: grid; grid-template-columns: repeat(6, 1fr); gap: 8px; }
  .db-kpi { background: var(--surface); border: 1px solid var(--border); border-radius: 7px; padding: 10px 12px; }
  .db-kpi-k { font-family: var(--mono); font-size: 9px; text-transform: uppercase; color: var(--muted); letter-spacing: 0.04em; }
  .db-kpi-v { font-family: var(--mono); font-size: 20px; font-weight: 700; color: var(--text-hi); margin-top: 3px; }
  .sub-tabs { display: flex; gap: 6px; flex-wrap: wrap; align-items: center; border-bottom: 1px solid var(--border); padding-bottom: 8px; }
  .sub-tab { padding: 6px 11px; border-radius: 5px; border: 1px solid var(--border); background: var(--surface); color: var(--muted); font-size: 11.8px; font-weight: 500; cursor: pointer; }
  .sub-tab:hover { color: var(--text-hi); background: var(--elevated); }
  .sub-tab.active { background: var(--accent-soft); border-color: var(--accent); color: var(--accent-hi); font-weight: 600; }
  .tbl-wrap { overflow-x: auto; background: var(--surface); border: 1px solid var(--border); border-radius: 7px; }
  .tbl { width: 100%; border-collapse: collapse; text-align: left; font-size: 11.3px; }
  .tbl th { padding: 8px 10px; font-family: var(--mono); font-size: 9.2px; text-transform: uppercase; color: var(--muted); background: var(--elevated); border-bottom: 1px solid var(--border); white-space: nowrap; }
  .tbl td { padding: 7.5px 10px; border-bottom: 1px solid #18202D; vertical-align: top; }
  .tbl tr:hover td { background: rgba(255, 255, 255, 0.02); }
  .pager { display: flex; justify-content: space-between; align-items: center; gap: 10px; flex-wrap: wrap; font-size: 11.5px; color: var(--muted); }

  /* MODULE A: ENTITY PROFILES */
  .ent-layout { display: grid; grid-template-columns: 1.05fr 1fr; gap: 14px; align-items: start; }
  .ent-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 9px; }
  .ent-card {
    background: var(--surface); border: 1px solid var(--border); border-radius: 7px;
    padding: 10px 12px; cursor: pointer; transition: border-color 0.12s, background 0.12s;
  }
  .ent-card:hover { background: var(--elevated); border-color: var(--border-hi); }
  .ent-card.active { border-color: var(--accent); background: rgba(59, 130, 246, 0.08); }
  .ent-name { font-size: 12.8px; font-weight: 650; color: var(--text-hi); margin: 4px 0; }
  .ent-stats { display: flex; justify-content: space-between; font-family: var(--mono); font-size: 10.3px; color: var(--muted); margin-top: 5px; }
  .ent-dossier { position: sticky; top: 66px; background: var(--surface); border: 1px solid var(--border); border-radius: 8px; padding: 15px; max-height: calc(100vh - 82px); overflow-y: auto; }
  .mini-kpis { display: grid; grid-template-columns: repeat(4, 1fr); gap: 7px; margin: 12px 0; }
  .mk { background: var(--elevated); border: 1px solid var(--border); border-radius: 5px; padding: 7px 9px; }
  .mk-k { font-family: var(--mono); font-size: 9px; color: var(--muted); text-transform: uppercase; }
  .mk-v { font-family: var(--mono); font-size: 15px; font-weight: 700; color: var(--text-hi); margin-top: 2px; }

  /* MODULE B: RELATIONSHIP GRAPH */
  .graph-layout { display: grid; grid-template-columns: 1.55fr 1fr; gap: 14px; align-items: start; }
  .graph-card { background: #0B0E14; border: 1px solid var(--border); border-radius: 8px; padding: 12px; overflow-x: auto; }
  .g-node { cursor: pointer; }
  .g-edge { fill: none; }
  .graph-insp { background: var(--surface); border: 1px solid var(--border); border-radius: 8px; padding: 14px; max-height: 540px; overflow-y: auto; }

  /* MODULE C: 6x6 RISK MATRIX */
  .mx-tbl { width: 100%; border-collapse: collapse; background: var(--surface); border: 1px solid var(--border); border-radius: 8px; overflow: hidden; }
  .mx-tbl th { padding: 9px 8px; font-family: var(--mono); font-size: 9.5px; text-transform: uppercase; color: var(--muted); background: var(--elevated); border-bottom: 1px solid var(--border); text-align: center; }
  .mx-tbl th:first-child { text-align: left; }
  .mx-tbl td { padding: 10px 8px; border: 1px solid var(--border); text-align: center; font-family: var(--mono); cursor: pointer; }
  .mx-tbl td:first-child { text-align: left; font-family: var(--sans); font-weight: 600; font-size: 11.8px; color: var(--text-hi); background: #0C1017; cursor: default; white-space: nowrap; }
  .mx-cell:hover { outline: 2px solid var(--accent-hi); outline-offset: -2px; }
  .mx-cell.active { outline: 2px solid var(--accent); outline-offset: -2px; }
  .mx-cnt { font-size: 16px; font-weight: 700; color: var(--text-hi); }
  .mx-lvl { font-size: 8.2px; letter-spacing: 0.06em; margin-top: 2px; }

  /* FLOATING MULTI-SELECT BAR */
  .sel-bar {
    position: fixed; left: 50%; bottom: 18px; transform: translateX(-50%);
    background: var(--elevated); border: 1px solid var(--accent);
    border-radius: 99px; padding: 7px 14px; display: none;
    align-items: center; gap: 10px; box-shadow: 0 14px 36px rgba(0, 0, 0, 0.78);
    z-index: 110; font-size: 12px;
  }
  .sel-bar.show { display: flex; }

  .list-footer { padding: 12px 16px; border-top: 1px solid var(--border); background: var(--surface); font-size: 11px; color: var(--muted); display: flex; justify-content: space-between; flex-wrap: wrap; gap: 8px; }
  .list-footer a { color: var(--accent-hi); text-decoration: none; }

  /* MODALS & DRAWERS */
  .overlay { position: fixed; inset: 0; background: rgba(3, 5, 9, 0.78); display: none; z-index: 160; }
  .overlay.open { display: flex; }
  .drawer-wrap { justify-content: flex-end; }
  .drawer { width: min(620px, 95vw); height: 100%; background: var(--surface); border-left: 1px solid var(--border-hi); display: flex; flex-direction: column; }
  .ad-drawer { width: min(760px, 96vw); height: 100%; background: var(--surface); border-left: 1px solid var(--border-hi); display: flex; flex-direction: column; }
  .modal-wrap { align-items: center; justify-content: center; padding: 20px; }
  .modal-box { width: min(880px, 96vw); max-height: 90vh; background: var(--surface); border: 1px solid var(--border-hi); border-radius: 9px; display: flex; flex-direction: column; overflow: hidden; }
  .modal-hd { display: flex; justify-content: space-between; align-items: center; padding: 12px 16px; border-bottom: 1px solid var(--border); background: var(--elevated); }
  .modal-hd h2 { font-size: 14.5px; font-weight: 650; color: var(--text-hi); }
  .modal-bd { flex: 1; overflow-y: auto; padding: 14px 16px; }

  .exp-wrap { position: relative; }
  .exp-menu { position: absolute; right: 0; top: 34px; min-width: 240px; background: var(--elevated); border: 1px solid var(--border-hi); border-radius: 7px; padding: 4px; display: none; flex-direction: column; z-index: 95; box-shadow: 0 14px 34px rgba(0, 0, 0, 0.7); }
  .exp-menu.open { display: flex; }
  .exp-menu button { background: transparent; border: none; text-align: left; padding: 7px 9px; font-size: 12px; color: var(--text); border-radius: 4px; cursor: pointer; }
  .exp-menu button:hover { background: var(--hover); color: var(--text-hi); }

  /* PRINT MEMO */
  .memo-sheet { width: min(980px, 96vw); max-height: 92vh; overflow-y: auto; background: #FFFFFF; color: #0F172A; border-radius: 8px; padding: 26px 30px; }
  .br-top { display: flex; justify-content: space-between; align-items: flex-start; gap: 14px; border-bottom: 2px solid #0F172A; padding-bottom: 11px; margin-bottom: 14px; }
  .br-kicker { font-family: var(--mono); font-size: 9.5px; font-weight: 700; color: #2563EB; letter-spacing: 0.08em; text-transform: uppercase; }
  .br-sec-title { font-size: 11.5px; font-weight: 700; text-transform: uppercase; color: #0F172A; margin: 14px 0 6px; padding-bottom: 3px; border-bottom: 1px solid #CBD5E1; }
  .br-tbl { width: 100%; border-collapse: collapse; font-size: 10.5px; }
  .br-tbl th { background: #F1F5F9; color: #334155; padding: 5px 7px; text-align: left; font-size: 9px; text-transform: uppercase; border-bottom: 1px solid #CBD5E1; }
  .br-tbl td { padding: 5px 7px; border-bottom: 1px solid #E2E8F0; color: #1E293B; vertical-align: top; }
  .br-tbl td.nw { white-space: nowrap; font-family: var(--mono); }
  .br-btn { padding: 5px 11px; border-radius: 5px; border: 1px solid #0F172A; background: #0F172A; color: #FFFFFF; font-size: 11.5px; font-weight: 600; cursor: pointer; }
  .br-btn.alt { background: #FFFFFF; color: #0F172A; }

  /* APPLY DESK */
  .ad-tabs { display: flex; gap: 4px; padding: 9px 16px 0; border-bottom: 1px solid var(--border); background: #0B0E14; }
  .ad-tab { padding: 7px 11px; background: transparent; border: none; border-bottom: 2px solid transparent; color: var(--muted); font-size: 12px; cursor: pointer; }
  .ad-tab.active { color: var(--text-hi); border-bottom-color: var(--accent); font-weight: 600; }
  .ad-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 8px; margin-bottom: 10px; }
  .ad-card { background: var(--elevated); border: 1px solid var(--border); border-radius: 6px; padding: 8px 10px; display: flex; flex-direction: column; gap: 3px; }
  .ad-card-top { display: flex; justify-content: space-between; align-items: center; }
  .ad-lbl { font-family: var(--mono); font-size: 9px; text-transform: uppercase; color: var(--muted); }
  .ad-val { font-size: 11px; color: var(--text-hi); word-break: break-all; }
  .ad-val.clamp { display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden; }
  .ad-tip { background: var(--accent-soft); border: 1px solid rgba(59, 130, 246, 0.3); border-radius: 6px; padding: 7px 10px; font-size: 11px; color: #BFDBFE; margin-bottom: 10px; }
  .ad-qrow { background: var(--elevated); border: 1px solid var(--border); border-radius: 6px; padding: 9px 11px; margin-bottom: 7px; }
  .ad-qhead { display: flex; justify-content: space-between; gap: 8px; }
  .ad-qactions { display: flex; gap: 5px; flex-wrap: wrap; margin-top: 7px; }
  .ad-area { width: 100%; min-height: 160px; background: var(--bg); border: 1px solid var(--border-hi); border-radius: 5px; padding: 10px; color: var(--text-hi); font-size: 12px; }

  .toast { position: fixed; right: 18px; bottom: 18px; background: var(--elevated); border: 1px solid var(--accent); color: var(--text-hi); padding: 7px 12px; border-radius: 5px; font-size: 11.5px; opacity: 0; transform: translateY(6px); transition: all 0.15s; pointer-events: none; z-index: 300; }
  .toast.show { opacity: 1; transform: translateY(0); }

  @media print {
    body { background: #FFFFFF !important; }
    .topbar, .app-shell, .sel-bar, .overlay:not(#memo-overlay), .toast { display: none !important; }
    #memo-overlay { position: static; display: block !important; background: #FFFFFF; padding: 0; }
    .memo-sheet { width: 100%; max-height: none; padding: 0; }
    .no-print { display: none !important; }
  }
  @media (max-width: 1220px) {
    .ent-layout, .graph-layout { grid-template-columns: 1fr; }
    .ent-grid { grid-template-columns: 1fr; }
    .ms-grid { grid-template-columns: repeat(3, 1fr); }
    .db-kpis { grid-template-columns: repeat(3, 1fr); }
    .insights-grid { grid-template-columns: 1fr; }
  }
  @media (max-width: 1024px) {
    .mob-menu-btn { display: inline-flex; }
    .tb-mid, .status-pill, .exp-wrap, #cmd-open { display: none; }
    .sidebar { position: fixed; left: 0; top: 50px; z-index: 130; transform: translateX(-105%); transition: transform 0.18s; box-shadow: 18px 0 40px rgba(0,0,0,0.7); }
    .sidebar.mob-open { transform: translateX(0); }
    .workspace { grid-template-columns: 1fr; }
    .list-pane { border-right: none; }
    .sig-row { grid-template-columns: 20px 20px 1fr; padding: 10px 12px; }
    .sig-right { grid-column: 3; flex-direction: row; align-items: center; flex-wrap: wrap; min-width: 0; margin-top: 3px; }
    .dossier { display: none; position: fixed; inset: 0; top: 0; height: 100vh; z-index: 145; }
    .dossier.mob-open { display: flex; }
    .mob-back-btn { display: inline-flex; }
    .ms-grid { grid-template-columns: 1fr; }
    .db-kpis { grid-template-columns: repeat(2, 1fr); }
    .mod-wrap { padding: 14px 12px 32px; }
    .mx-tbl { font-size: 10px; }
  }
</style>
</head>
<body>
<header class="topbar">
  <div class="tb-left">
    <button class="mob-menu-btn" id="mob-menu-btn" aria-label="Menu">☰</button>
    <div class="brand" id="brand-reset">
      <svg width="22" height="22" viewBox="0 0 24 24" fill="none" aria-hidden="true">
        <rect width="24" height="24" rx="5" fill="#141A24" stroke="#2E3A4D"/>
        <path d="M5 12H19M12 5V19" stroke="#3B82F6" stroke-width="1.5" stroke-linecap="round"/>
        <circle cx="12" cy="12" r="3" fill="#080A0F" stroke="#F3F5F8" stroke-width="1.5"/>
      </svg>
      <div class="brand-title">EuroStrat Intelligence Monitor</div>
    </div>
  </div>

  <div class="tb-mid" id="tb-telemetry"></div>

  <div class="tb-right">
    <button class="btn btn-subtle" id="cmd-open">⌕ <span class="num" style="font-size:9.5px;color:var(--dim);">Ctrl+K</span></button>
    <div class="lang-seg">
      <button class="lang-btn active" data-lang="en">EN</button>
      <button class="lang-btn" data-lang="fr">FR</button>
    </div>
    <div class="exp-wrap">
      <button class="btn btn-primary" id="exp-toggle"><span data-i18n="btn_export">Export</span> ▾</button>
      <div class="exp-menu" id="exp-menu">
        <button id="exp-csv" data-i18n="exp_csv">Filtered feed (.csv)</button>
        <button id="exp-full-csv" data-i18n="exp_full_csv">Full DB (.csv)</button>
        <button id="exp-full-json" data-i18n="exp_full_json">Full DB (.json)</button>
        <button id="exp-sl-csv" data-i18n="exp_sl_csv">Shortlist (.csv)</button>
        <button id="exp-memo" data-i18n="exp_memo">Intelligence Memo Builder</button>
      </div>
    </div>
    <button class="status-pill" id="open-sources"><span class="status-dot"></span><span id="api-status-lbl">25/25 APIs</span></button>
  </div>
</header>

<div class="app-shell">
  <aside class="sidebar" id="sidebar"></aside>
  <main class="main-stage" id="main-stage"></main>
</div>

<!-- FLOATING MULTI-SELECT BAR -->
<div class="sel-bar" id="sel-bar">
  <span class="num" id="sel-bar-cnt" style="color:var(--accent-hi);font-weight:700;">0</span>
  <span id="sel-bar-lbl" data-i18n="sel_selected">selected</span>
  <button class="btn btn-primary btn-sm" id="sel-build-memo" data-i18n="sel_build_memo">Build Intelligence Memo</button>
  <button class="btn btn-subtle btn-sm" id="sel-clear" data-i18n="btn_clear">Clear</button>
</div>

<!-- SHORTLIST DRAWER -->
<div class="overlay drawer-wrap" id="sl-overlay">
  <div class="drawer">
    <div class="modal-hd">
      <h2 data-i18n="sl_title">Shortlist &amp; Qualification</h2>
      <div style="display:flex;gap:6px;">
        <button class="btn btn-sm" id="sl-export-btn">CSV</button>
        <button class="btn btn-subtle btn-sm" id="sl-close">✕</button>
      </div>
    </div>
    <div style="padding:9px 16px;border-bottom:1px solid var(--border);display:flex;gap:5px;flex-wrap:wrap;" id="sl-stage-filters"></div>
    <div class="modal-bd" id="sl-body"></div>
  </div>
</div>

<!-- SOURCES MODAL -->
<div class="overlay modal-wrap" id="src-overlay">
  <div class="modal-box">
    <div class="modal-hd">
      <h2 data-i18n="src_title">Sources, Methodology &amp; API Status</h2>
      <button class="btn btn-subtle btn-sm" id="src-close">✕</button>
    </div>
    <div class="modal-bd" id="src-body"></div>
  </div>
</div>

<!-- INTELLIGENCE MEMO BUILDER MODAL -->
<div class="overlay modal-wrap" id="memo-overlay">
  <div class="memo-sheet" id="memo-sheet"></div>
</div>

<!-- CTRL+K -->
<div class="overlay modal-wrap" id="cmd-overlay" style="align-items:flex-start;padding-top:11vh;">
  <div class="modal-box" style="width:min(620px,92vw);">
    <input id="cmd-in" class="search-in" style="width:100%;height:42px;border:none;border-bottom:1px solid var(--border);border-radius:0;padding:0 14px;" autocomplete="off">
    <div id="cmd-list" style="max-height:360px;overflow-y:auto;padding:6px;"></div>
  </div>
</div>

<!-- PRIVATE APPLY DESK (HIDDEN — Ctrl+Shift+A OR 5x LOGO CLICK) -->
<div class="overlay drawer-wrap" id="apply-overlay" aria-hidden="true">
  <div class="ad-drawer">
    <div class="modal-hd">
      <h2>Apply Desk <span style="font-family:var(--mono);font-size:10px;color:var(--accent-hi);font-weight:500;margin-left:6px;">Local Browser Vault</span></h2>
      <div style="display:flex;gap:5px;flex-wrap:wrap;">
        <input type="file" id="apply-import-input" accept=".json,application/json" style="display:none;">
        <button class="btn btn-sm" id="apply-import-btn">Import Vault (.json)</button>
        <button class="btn btn-subtle btn-sm" id="apply-export-btn">Export Vault</button>
        <button class="btn btn-subtle btn-sm" id="apply-csv-btn">CSV</button>
        <button class="btn btn-subtle btn-sm" id="apply-close">✕</button>
      </div>
    </div>
    <div class="ad-tabs">
      <button class="ad-tab active" data-adtab="quick">1. Quick Copy &amp; Files</button>
      <button class="ad-tab" data-adtab="cover">2. Cover Note Generator</button>
      <button class="ad-tab" data-adtab="queue">3. Portal Queue <span class="num" id="ad-qcount" style="color:var(--accent-hi);">0</span></button>
    </div>
    <div class="modal-bd" id="apply-body"></div>
  </div>
</div>

<div class="toast" id="toast"></div>

<script src="data.js"></script>
<script>
(() => {
  const DATA = window.SIGNAL_RADAR_DATA || {};
  const SIGNALS = DATA.signals || [];
  const STATS = DATA.stats || {};
  const ORGS = DATA.organizations || STATS.organizations || [];
  const RUN_LOGS = DATA.run_logs || STATS.run_logs || [];
  const DB_STATS = DATA.db_stats || STATS.db_stats || {};
  const EDITORIAL = DATA.editorial || null;
  const REF_DATE = STATS.reference_date || new Date().toISOString().slice(0, 10);

  const ALL_SECTORS = [
    "Defense & Space",
    "AI, Cyber & Digital Policy",
    "Semiconductors & Critical Tech",
    "Energy, Nuclear & Industry",
    "Trade, Sanctions & Geopolitics",
    "Health, Agri & Public Affairs",
  ];

  const LANG_KEY = "defmonitor_v4_lang";
  const SL_KEY = "defmonitor_v4_shortlist";
  const WL_KEY = "defmonitor_v6_watchlists";
  const AD_KEY = "defmonitor_v4_apply_vault";

  let lang = localStorage.getItem(LANG_KEY) || "en";
  if (lang !== "en" && lang !== "fr") lang = "en";
  let shortlist = JSON.parse(localStorage.getItem(SL_KEY) || "{}");
  let memoSel = new Set();
  let analystDismissed = false;
  let showInsights = window.innerWidth > 960;

  let activeView = "procurement"; // procurement | awards | regulatory | entities | graph | matrix | database
  let selectedId = null;
  let activeEntityKey = null;
  let activeGraphNode = null;
  let activeMatrixCell = null;
  let slStageFilter = "ALL";
  let entSearch = "";

  // Module 04 (Database Explorer) state
  let dbSubTab = "signals"; // signals | orgs | etl
  let dbSearch = "";
  let dbSector = "ALL";
  let dbSource = "ALL";
  let dbLifecycle = "ALL";
  let dbPage = 1;
  const DB_PAGE_SIZE = 50;
  let orgSearch = "";

  const DEFAULT_WATCHLISTS = [
    { id: "wl_def_space", name: "Defense & Space (EDF/ITAR)", builtin: true, view: "all", f: { sector: "Defense & Space" } },
    { id: "wl_ai_cyber", name: "AI, Cyber & Digital Policy", builtin: true, view: "all", f: { sector: "AI, Cyber & Digital Policy" } },
    { id: "wl_semis", name: "Semis & Critical Tech", builtin: true, view: "all", f: { sector: "Semiconductors & Critical Tech" } },
    { id: "wl_energy", name: "Energy, Nuclear & Industry", builtin: true, view: "all", f: { sector: "Energy, Nuclear & Industry" } },
    { id: "wl_trade", name: "Trade, Sanctions & Macro", builtin: true, view: "all", f: { sector: "Trade, Sanctions & Geopolitics" } },
    { id: "wl_health", name: "Health, Agri & FR/EU Law", builtin: true, view: "all", f: { sector: "Health, Agri & Public Affairs" } },
    { id: "wl_awd5", name: "Awards ≥ €5M", builtin: true, view: "awards", f: { valMin: 5000000 } },
  ];
  let customWatchlists = JSON.parse(localStorage.getItem(WL_KEY) || "[]");

  const filters = {
    q: "", sector: "ALL", country: "ALL", source: "ALL", sourceGroup: "",
    sovOnly: false, valOnly: false, openOnly: false, slOnly: false,
    valMin: 0, sort: "priority",
  };

  const I18N = {
    en: {
      sb_feeds: "Live Feeds", sb_intel: "Intelligence Modules", sb_wl: "Cross-Sector Watchlists", sb_tools: "Analyst Tools",
      v_procurement: "Procurement & Grants", v_awards: "Contract Awards", v_regulatory: "Policy, Reg & Export",
      v_entities: "Entities & Primes", v_graph: "Relationship Graph", v_matrix: "2027 Risk Matrix (6×6)",
      v_database: "Database Explorer & ETL",
      btn_memo: "Memo Builder", btn_shortlist: "Shortlist", btn_sources: "Sources & APIs", btn_portfolio: "Portfolio ↗",
      btn_export: "Export", exp_csv: "Filtered feed (.csv)", exp_full_csv: "Full SQLite DB (.csv)",
      exp_full_json: "Full SQLite DB (.json)", exp_sl_csv: "Shortlist (.csv)", exp_memo: "Intelligence Memo Builder",
      tel_db: "DB", tel_open: "open", tel_disclosed: "disclosed", tel_orgs: "DINUM orgs",
      search_ph: "Filter title, authority, winner, entity, CPV…", jur_all: "All CC", src_all: "All Sources",
      sec_all: "All Sectors", sort_priority: "High-impact open", sort_deadline: "Soonest deadline",
      sort_value: "Highest value (€)", sort_recent: "Most recent", sort_source: "Source",
      chip_sov: "Sovereign", chip_val: "€ Disclosed", chip_open: "Open", chip_sl: "Shortlisted",
      btn_save_wl: "+ Watchlist", btn_copy_link: "Copy link", btn_clear: "Clear",
      hide_ins: "Hide insights", show_ins: "Insights", analyst_lbl: "Analyst Take",
      sov_badge: "Sovereign", undisclosed: "Undisclosed", no_deadline: "No fixed deadline",
      open_badge: "OPEN", award_badge: "AWARDED", winner_lbl: "Awarded Winner",
      f_auth: "Authority / Issuer", f_sec: "Vertical", f_val: "Disclosed Value", f_proc: "Procedure / Type",
      f_pub: "Published", f_dl: "Deadline", f_dur: "Duration", f_cpv: "CPV Code", f_lead: "Bid Window",
      sec_ent: "Entities & Programs", sec_sum: "Official Summary", sec_qual: "Qualification (Local)",
      btn_notice: "Open Official Notice ↗", btn_add_sl: "+ Shortlist", btn_in_sl: "★ Shortlisted",
      btn_copy: "Copy Citation", sl_title: "Shortlist & Qualification",
      src_title: "Sources, Methodology & API Status",
      ent_title: "Entity, Authority & Corporate Profiles", ent_desc: "Consolidated exposure across sovereign authorities, EU/US/CH/UK programmes, and DINUM-verified French contractors.",
      gr_title: "Cross-Sector Relationship Graph", gr_desc: "Click any node to isolate linked issuers, regulatory regimes, and verticals across the 25-API anthology.",
      mx_title: "2027 Cross-Sector Compliance & Export Matrix", mx_desc: "6 verticals × 6 regulatory & procurement regimes. Click any cell to inspect live evidence.",
      db_title: "Database Explorer & ETL Audit", db_desc: "Cumulative SQLite repository backing the live monitor — paginated corpus, DINUM corporate directory & ETL run log.",
      ins_by_vert: "By Vertical", ins_by_jur: "By Jurisdiction", ins_top_win: "Top Disclosed Winners", ins_horizon: "Submission Horizon",
      dn_title: "DINUM Corporate Registry", dn_rev: "Revenue (CA", dn_ni: "Net Income", dn_hc: "Headcount (INSEE)", dn_founded: "Founded", dn_exec: "Key Executives",
      f_opens: "Opens", sel_selected: "selected", sel_build_memo: "Build Intelligence Memo",
      db_kpi_tot: "Total DB Signals", db_kpi_new: "New (≤72h)", db_kpi_open: "Open Tenders/Grants", db_kpi_orgs: "DINUM Orgs", db_kpi_apis: "Live APIs OK", db_kpi_runs: "ETL Runs",
      db_exp_csv: "Export Full DB (.csv)", db_exp_json: "Export Full DB (.json)",
      db_tab_sig: "Signals Database", db_tab_orgs: "Corporate Directory — DINUM", db_tab_etl: "ETL Run Audit Log",
      gr_sel_node: "SELECTED NODE", ent_linked: "Linked Notices & Rules", mx_ev: "Evidence", src_col_feed: "Official Public Feed",
    },
    fr: {
      sb_feeds: "Flux en direct", sb_intel: "Modules d’analyse", sb_wl: "Watchlists sectorielles", sb_tools: "Outils analyste",
      v_procurement: "Marchés & Subventions", v_awards: "Attributions", v_regulatory: "Politiques, Réglem. & Export",
      v_entities: "Acteurs & Entreprises", v_graph: "Graphe relationnel", v_matrix: "Matrice Risque 2027 (6×6)",
      v_database: "Base SQLite & ETL",
      btn_memo: "Note d’Intelligence", btn_shortlist: "Suivi", btn_sources: "Sources & API", btn_portfolio: "Portfolio ↗",
      btn_export: "Exporter", exp_csv: "Flux filtré (.csv)", exp_full_csv: "Base complète (.csv)",
      exp_full_json: "Base complète (.json)", exp_sl_csv: "Suivi (.csv)", exp_memo: "Générateur Note d’Intel",
      tel_db: "base", tel_open: "ouverts", tel_disclosed: "publiés", tel_orgs: "orgs DINUM",
      search_ph: "Filtrer titre, acheteur, lauréat, entité, CPV…", jur_all: "Tous pays", src_all: "Toutes sources",
      sec_all: "Tous secteurs", sort_priority: "Enjeux prioritaires", sort_deadline: "Échéance proche",
      sort_value: "Montant (€)", sort_recent: "Plus récent", sort_source: "Source",
      chip_sov: "Souverain", chip_val: "€ Publié", chip_open: "Ouverts", chip_sl: "Suivis",
      btn_save_wl: "+ Watchlist", btn_copy_link: "Copier lien", btn_clear: "Effacer",
      hide_ins: "Masquer", show_ins: "Synthèses", analyst_lbl: "Lecture de la semaine",
      sov_badge: "Souverain", undisclosed: "Non communiqué", no_deadline: "Sans échéance fixe",
      open_badge: "OUVERT", award_badge: "ATTRIBUÉ", winner_lbl: "Lauréat attribué",
      f_auth: "Autorité / Émetteur", f_sec: "Verticale", f_val: "Montant publié", f_proc: "Procédure / Type",
      f_pub: "Publication", f_dl: "Échéance", f_dur: "Durée", f_cpv: "Code CPV", f_lead: "Délai réponse",
      sec_ent: "Entités & programmes", sec_sum: "Résumé officiel", sec_qual: "Qualification (locale)",
      btn_notice: "Ouvrir l’avis officiel ↗", btn_add_sl: "+ Suivre", btn_in_sl: "★ Suivi",
      btn_copy: "Copier", sl_title: "Suivi & Qualification",
      src_title: "Sources, Méthodologie & Statut API",
      ent_title: "Fiches Acteurs, Autorités & Entreprises", ent_desc: "Exposition consolidée des autorités publiques, régimes UE/US/UK/CH et entreprises enrichies DINUM.",
      gr_title: "Graphe relationnel multi-sectoriel", gr_desc: "Cliquez un nœud pour isoler les émetteurs, régimes réglementaires et verticales liés.",
      mx_title: "Matrice d’exposition Conformité & Export 2027", mx_desc: "6 verticales × 6 régimes réglementaires et marchés. Cliquez une cellule pour afficher les preuves live.",
      db_title: "Explorateur Base SQLite & Journal ETL", db_desc: "Dépôt cumulatif SQLite du monitor — corpus paginé, annuaire DINUM enrichi et historique d’exécution ETL.",
      ins_by_vert: "Par verticale", ins_by_jur: "Par juridiction", ins_top_win: "Principaux lauréats", ins_horizon: "Horizon de dépôt",
      dn_title: "Registre DINUM Entreprises", dn_rev: "Chiffre d’affaires (CA", dn_ni: "Résultat net", dn_hc: "Effectifs (INSEE)", dn_founded: "Création", dn_exec: "Dirigeants clés",
      f_opens: "Ouverture", sel_selected: "sélectionné(s)", sel_build_memo: "Créer la note d’intel",
      db_kpi_tot: "Signaux en base", db_kpi_new: "Nouveaux (≤72h)", db_kpi_open: "Appels ouverts", db_kpi_orgs: "Orgs DINUM", db_kpi_apis: "API actives", db_kpi_runs: "Exécutions ETL",
      db_exp_csv: "Exporter la base (.csv)", db_exp_json: "Exporter la base (.json)",
      db_tab_sig: "Base des signaux", db_tab_orgs: "Annuaire entreprises — DINUM", db_tab_etl: "Journal d’audit ETL",
      gr_sel_node: "NŒUD SÉLECTIONNÉ", ent_linked: "Avis & textes liés", mx_ev: "Preuves", src_col_feed: "Flux public officiel",
    },
  };
  const t = (k) => (I18N[lang] && I18N[lang][k]) || I18N.en[k] || k;
  const esc = (s) => String(s ?? "").replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
  const daysTo = (d) => d ? Math.round((new Date(d + "T00:00:00Z") - new Date(REF_DATE + "T00:00:00Z")) / 86400000) : null;
  const isOpen = (s) => { const d = daysTo(s.deadline); return d !== null && d >= 0 && (s.notice_kind === "TENDER" || s.notice_kind === "FUNDING"); };
  const isFreshNew = (s) => {
    if (!s.is_new_72h) return false;
    if (RUN_LOGS.length > 1) return true;
    const d = daysTo(s.published_date);
    return d !== null && d <= 0 && d >= -3;
  };
  const fmtEur = (n) => { if (n == null || n <= 0) return "—"; if (n >= 1e9) return `€${(n / 1e9).toFixed(2)}B`; if (n >= 1e6) return `€${(n / 1e6).toFixed(1)}M`; return `€${Math.round(n / 1e3)}k`; };
  const fmtSignedEur = (n) => { if (n == null || n === 0) return "—"; const abs = Math.abs(n); const s = n < 0 ? "-" : ""; if (abs >= 1e9) return `${s}€${(abs / 1e9).toFixed(2)}B`; if (abs >= 1e6) return `${s}€${(abs / 1e6).toFixed(1)}M`; return `${s}€${Math.round(abs / 1e3)}k`; };
  const normKey = (str) => String(str || "").normalize("NFKD").replace(/[\u0300-\u036f]/g, "").toUpperCase().replace(/[^A-Z0-9 ]+/g, " ").replace(/\s+/g, " ").trim();
  const toast = (m) => { const el = document.getElementById("toast"); el.textContent = m; el.classList.add("show"); clearTimeout(el._t); el._t = setTimeout(() => el.classList.remove("show"), 1600); };
  const saveSL = () => localStorage.setItem(SL_KEY, JSON.stringify(shortlist));
  const inSL = (id) => Object.prototype.hasOwnProperty.call(shortlist, id);

  const srcPillCls = (src) =>
    src === "EU_FUNDING" ? "p-grant"
    : ["BOAMP_AWARD", "TED_AWARD", "DECP_FR"].includes(src) ? "p-award"
    : ["US_BIS", "US_ITAR_DOD", "US_OFAC_USTR"].includes(src) ? "p-bis"
    : ["EURLEX", "EUROPARL", "EC_PRESS", "SENAT_FR", "VIE_PUBLIQUE", "GOV_UK", "SWISS_FED"].includes(src) ? "p-reg"
    : ["CERT_FR", "CISA_KEV", "CNIL_FR"].includes(src) ? "p-warn"
    : "p-src";

  const lcPillCls = (lc) =>
    lc === "OPEN" ? "p-open"
    : lc === "CLOSING_SOON" ? "p-alert"
    : lc === "AWARDED" ? "p-award"
    : lc === "ACTIVE_RULE" ? "p-reg"
    : lc === "CLOSED" ? "p-src"
    : "p-ent";

  // Match French winner against DINUM registry (exact SIREN first, then normalized org_key)
  const orgBySiren = new Map();
  const orgByKey = new Map();
  ORGS.forEach((o) => {
    if (o.siren) orgBySiren.set(o.siren, o);
    if (o.org_key) orgByKey.set(o.org_key, o);
    if (o.legal_name) orgByKey.set(normKey(o.legal_name), o);
  });
  function findOrgForWinner(winnerName, winnerSiret) {
    if (winnerSiret) {
      const s9 = String(winnerSiret).replace(/\D/g, "").slice(0, 9);
      if (s9.length === 9 && orgBySiren.has(s9)) return orgBySiren.get(s9);
    }
    if (!winnerName) return null;
    const first = String(winnerName).replace(/\(\+\d+\)/g, "").split(/\s+\/\s+/)[0].trim();
    const k = normKey(first);
    if (orgByKey.has(k)) return orgByKey.get(k);
    return null;
  }

  function renderDinumCard(org) {
    if (!org) return "";
    const execs = (org.executives || []).map((e) => `${esc(e.name)}${e.role ? ` (${esc(e.role)})` : ""}`).join(" · ");
    return `<div class="dinum-card">
      <div class="dinum-hd">
        <span class="dinum-title">${t("dn_title")} · ${esc(org.match_method || "VERIFIED")}</span>
        ${org.registry_url ? `<a class="btn btn-subtle btn-sm" href="${esc(org.registry_url)}" target="_blank" rel="noopener">SIREN ${esc(org.siren)} ↗</a>` : `<span class="num" style="font-size:10px;">${esc(org.siren)}</span>`}
      </div>
      <div style="font-size:12.5px;font-weight:650;color:var(--text-hi);margin-bottom:7px;">${esc(org.legal_name || org.raw_name)}</div>
      <div class="dinum-grid">
        <div><div class="dinum-k">${t("dn_rev")}${org.latest_fin_year ? ` ${esc(org.latest_fin_year)}` : ""})</div><div class="dinum-v num" style="color:${org.revenue_eur ? "#34D399" : "var(--muted)"};">${org.revenue_eur ? fmtEur(org.revenue_eur) : t("undisclosed")}</div></div>
        <div><div class="dinum-k">${t("dn_ni")}</div><div class="dinum-v num" style="color:${org.net_income_eur != null ? (org.net_income_eur >= 0 ? "#34D399" : "#F87171") : "var(--muted)"};">${org.net_income_eur != null ? fmtSignedEur(org.net_income_eur) : t("undisclosed")}</div></div>
        <div><div class="dinum-k">${t("dn_hc")}</div><div class="dinum-v">${esc(org.headcount_band || "—")}</div></div>
        <div><div class="dinum-k">NAF / HQ</div><div class="dinum-v">${esc(org.naf_code || "—")}${org.hq_city ? ` · ${esc(org.hq_city)}` : ""}${org.hq_dept ? ` (${esc(org.hq_dept)})` : ""}</div></div>
        ${org.founded_date ? `<div><div class="dinum-k">${t("dn_founded")}</div><div class="dinum-v num">${esc(org.founded_date)}</div></div>` : ""}
        ${execs ? `<div style="grid-column:1/-1;"><div class="dinum-k">${t("dn_exec")}</div><div class="dinum-v" style="font-weight:500;font-size:10.8px;">${execs}</div></div>` : ""}
      </div>
    </div>`;
  }

  function viewSignals(view) {
    if (view === "all") return SIGNALS;
    if (view === "procurement") return SIGNALS.filter((s) => s.notice_kind === "TENDER" || s.notice_kind === "FUNDING");
    if (view === "awards") return SIGNALS.filter((s) => s.notice_kind === "AWARD");
    return SIGNALS.filter((s) => s.notice_kind === "EXPORT_CONTROL" || s.notice_kind === "REGULATORY" || s.notice_kind === "INSTITUTIONAL");
  }

  function applyFilterObj(base, f) {
    return base.filter((s) => {
      if (f.sector && f.sector !== "ALL" && s.sector !== f.sector) return false;
      if (f.country && f.country !== "ALL" && s.country !== f.country) return false;
      if (f.source && f.source !== "ALL" && s.source !== f.source) return false;
      if (f.sourceGroup === "US_EXPORT" && !["US_BIS", "US_ITAR_DOD", "US_OFAC_USTR"].includes(s.source)) return false;
      if (f.sovOnly && !s.is_sovereign_buyer) return false;
      if (f.valOnly && !s.value_display) return false;
      if (f.valMin && (s.value_eur || 0) < f.valMin) return false;
      if (f.openOnly && !isOpen(s)) return false;
      if (f.slOnly && !inSL(s.id)) return false;
      if (f.q) {
        const hay = `${s.id} ${s.title} ${s.buyer} ${s.winner || ""} ${s.sector} ${s.country} ${s.procedure_type || ""} ${s.cpv_code || ""} ${s.cpv_label || ""} ${(s.entities || []).join(" ")}`.toLowerCase();
        if (!hay.includes(f.q.toLowerCase())) return false;
      }
      return true;
    });
  }

  function getFiltered() {
    const list = applyFilterObj(viewSignals(activeView), filters);
    list.sort((a, b) => {
      if (filters.sort === "priority") {
        const ao = isOpen(a) ? 0 : 1, bo = isOpen(b) ? 0 : 1;
        if (ao !== bo) return ao - bo;
        const af = (a.is_sovereign_buyer ? 2 : 0) + ((a.value_eur || 0) >= 1e6 ? 3 : (a.value_eur || 0) >= 1e5 ? 1 : 0);
        const bf = (b.is_sovereign_buyer ? 2 : 0) + ((b.value_eur || 0) >= 1e6 ? 3 : (b.value_eur || 0) >= 1e5 ? 1 : 0);
        if (af !== bf) return bf - af;
        if ((a.value_eur || 0) !== (b.value_eur || 0)) return (b.value_eur || 0) - (a.value_eur || 0);
        return (ao === 0 ? (a.deadline || "9999").localeCompare(b.deadline || "9999") : (b.published_date || "").localeCompare(a.published_date || ""));
      }
      if (filters.sort === "value_desc") return ((b.value_eur || b.value_amount || 0) - (a.value_eur || a.value_amount || 0)) || (b.published_date || "").localeCompare(a.published_date || "");
      if (filters.sort === "date_desc") return (b.published_date || "").localeCompare(a.published_date || "");
      if (filters.sort === "source_asc") return (a.source_label || "").localeCompare(b.source_label || "");
      return (a.deadline || "9999").localeCompare(b.deadline || "9999");
    });
    return list;
  }

  // ENTITY PROFILES AGGREGATOR (including DINUM enriched French contractors)
  function buildEntityProfiles() {
    const map = new Map();
    const upsert = (key, name, type, org = null) => {
      if (!map.has(key)) map.set(key, { key, name, type, org, items: [], eur: 0, awards: 0, open: 0 });
      const entry = map.get(key);
      if (org && !entry.org) entry.org = org;
      return entry;
    };
    SIGNALS.forEach((s) => {
      (s.entities || []).forEach((ent) => {
        const typ = /Thales|KNDS|Heliaq|INEO|Airbus|Safran|Naval|Dassault|MBDA|Air Liquide|Veolia|Schneider|EDF \/ Engie|Eutelsat|LVMH/.test(ent) ? "Prime / Corporate"
          : /BIS|ITAR|DFARS|OFAC|USTR|ANSSI|CISA|CNIL|EMA|IAEA/.test(ent) ? "Regulatory / Agency"
          : /EDF \/ EDIP|Horizon|Digital|France 2030|ASML/.test(ent) ? "Programme"
          : "Authority / Regime";
        const p = upsert(ent, ent, typ);
        if (!p.items.some((x) => x.id === s.id)) {
          p.items.push(s); p.eur += s.value_eur || 0;
          if (s.notice_kind === "AWARD") p.awards += 1;
          if (isOpen(s)) p.open += 1;
        }
      });
      if (s.notice_kind === "AWARD" && s.winner) {
        const org = findOrgForWinner(s.winner, s.winner_siret);
        if (org) {
          const k = `ORG:${org.siren}`;
          const p = upsert(k, org.legal_name || org.raw_name, "DINUM Contractor", org);
          if (!p.items.some((x) => x.id === s.id)) {
            p.items.push(s); p.eur += s.value_eur || 0; p.awards += 1;
          }
        }
      }
    });
    return [...map.values()].filter((x) => x.items.length >= 1).sort((a, b) => (b.org ? 1 : 0) - (a.org ? 1 : 0) || (b.items.length - a.items.length) || (b.eur - a.eur));
  }

  function renderTopBar() {
    const health = STATS.source_health || [];
    const okCount = health.filter((h) => h.status === "OK").length;
    const sp = document.getElementById("open-sources");
    sp.classList.toggle("degraded", okCount < health.length);
    document.getElementById("api-status-lbl").textContent = `${okCount}/${health.length || 25} APIs`;
    document.querySelectorAll(".lang-btn").forEach((b) => b.classList.toggle("active", b.dataset.lang === lang));
    document.querySelectorAll("[data-i18n]").forEach((el) => { el.textContent = t(el.dataset.i18n); });

    document.getElementById("tb-telemetry").innerHTML = `
      <span><strong>${SIGNALS.length}</strong> ${t("tel_db")}</span><span>·</span>
      <span><strong>${SIGNALS.filter(isOpen).length}</strong> ${t("tel_open")}</span><span>·</span>
      <span><strong>${fmtEur(STATS.disclosed_value_eur_total)}</strong> ${t("tel_disclosed")}</span><span>·</span>
      <span><strong>${ORGS.length}</strong> ${t("tel_orgs")}</span><span>·</span>
      <span class="num">${REF_DATE} · Daily 07:00 CET</span>
    `;
    document.getElementById("sel-bar").classList.toggle("show", memoSel.size > 0);
    document.getElementById("sel-bar-cnt").textContent = memoSel.size;
  }

  function renderSidebar() {
    const profiles = buildEntityProfiles();
    const wls = [...DEFAULT_WATCHLISTS, ...customWatchlists];
    document.getElementById("sidebar").innerHTML = `
      <div>
        <div class="sb-group-title">${t("sb_feeds")}</div>
        <button class="sb-item ${activeView === "procurement" ? "active" : ""}" data-sv="procurement"><span>${t("v_procurement")}</span><span class="sb-cnt">${viewSignals("procurement").length}</span></button>
        <button class="sb-item ${activeView === "awards" ? "active" : ""}" data-sv="awards"><span>${t("v_awards")}</span><span class="sb-cnt">${viewSignals("awards").length}</span></button>
        <button class="sb-item ${activeView === "regulatory" ? "active" : ""}" data-sv="regulatory"><span>${t("v_regulatory")}</span><span class="sb-cnt">${viewSignals("regulatory").length}</span></button>
      </div>
      <div>
        <div class="sb-group-title">${t("sb_intel")}</div>
        <button class="sb-item ${activeView === "entities" ? "active" : ""}" data-sv="entities"><span>${t("v_entities")}</span><span class="sb-cnt">${profiles.length}</span></button>
        <button class="sb-item ${activeView === "graph" ? "active" : ""}" data-sv="graph"><span>${t("v_graph")}</span></button>
        <button class="sb-item ${activeView === "matrix" ? "active" : ""}" data-sv="matrix"><span>${t("v_matrix")}</span></button>
        <button class="sb-item ${activeView === "database" ? "active" : ""}" data-sv="database"><span>${t("v_database")}</span><span class="sb-cnt">${SIGNALS.length}</span></button>
      </div>
      <div>
        <div class="sb-group-title">${t("sb_wl")}</div>
        ${wls.map((w) => {
          const cnt = applyFilterObj(viewSignals(w.view), w.f).length;
          return `<div class="sb-wl-row">
            <button class="sb-item" data-wl="${esc(w.id)}"><span style="overflow:hidden;text-overflow:ellipsis;white-space:nowrap;">${esc(w.name)}</span><span class="sb-cnt">${cnt}</span></button>
            ${w.builtin ? "" : `<button class="sb-wl-del" data-wl-del="${esc(w.id)}" title="Delete">✕</button>`}
          </div>`;
        }).join("")}
      </div>
      <div style="margin-top:auto;">
        <div class="sb-group-title">${t("sb_tools")}</div>
        <button class="sb-item" id="sb-memo"><span>${t("btn_memo")}</span><span class="sb-cnt">${memoSel.size}</span></button>
        <button class="sb-item" id="sb-sl"><span>${t("btn_shortlist")}</span><span class="sb-cnt">${Object.keys(shortlist).length}</span></button>
        <button class="sb-item" id="sb-src"><span>${t("btn_sources")}</span></button>
        <a class="sb-item" href="portfolio.html"><span>${t("btn_portfolio")}</span></a>
      </div>
    `;
    document.querySelectorAll("[data-sv]").forEach((b) => b.addEventListener("click", () => {
      document.getElementById("sidebar").classList.remove("mob-open");
      switchView(b.dataset.sv);
    }));
    document.querySelectorAll("[data-wl]").forEach((b) => b.addEventListener("click", () => {
      const w = wls.find((x) => x.id === b.dataset.wl);
      if (!w) return;
      document.getElementById("sidebar").classList.remove("mob-open");
      Object.assign(filters, { q: "", sector: "ALL", country: "ALL", source: "ALL", sourceGroup: "", sovOnly: false, valOnly: false, openOnly: false, slOnly: false, valMin: 0 }, w.f);
      switchView(w.view, true);
    }));
    document.querySelectorAll("[data-wl-del]").forEach((b) => b.addEventListener("click", () => {
      customWatchlists = customWatchlists.filter((x) => x.id !== b.dataset.wlDel);
      localStorage.setItem(WL_KEY, JSON.stringify(customWatchlists));
      renderSidebar();
    }));
    document.getElementById("sb-memo").addEventListener("click", openMemoBuilder);
    document.getElementById("sb-sl").addEventListener("click", () => { renderShortlistDrawer(); document.getElementById("sl-overlay").classList.add("open"); });
    document.getElementById("sb-src").addEventListener("click", renderSourcesModal);
  }

  function renderMain() {
    if (activeView === "entities") return renderEntitiesView();
    if (activeView === "graph") return renderGraphView();
    if (activeView === "matrix") return renderMatrixView();
    if (activeView === "database") return renderDatabaseView();
    return renderFeedView();
  }

  function renderFeedView() {
    const stage = document.getElementById("main-stage");
    const base = viewSignals(activeView);
    const list = getFiltered();
    if (list.length && !list.some((s) => s.id === selectedId)) selectedId = list[0].id;
    const edText = EDITORIAL && !analystDismissed ? (EDITORIAL[lang] || EDITORIAL.en || "") : "";

    let insHtml = "";
    if (showInsights) {
      if (activeView === "regulatory") {
        const ms = STATS.regulatory_milestones_2027 || [];
        insHtml = `<div class="ms-grid">${ms.map((m) => `<a class="ms-card" href="${esc(m.url)}" target="_blank" rel="noopener"><div class="ms-top"><span class="ms-date">${esc(m.date)}</span><span class="ms-tag">${esc(m.tag)}</span></div><div class="ms-title">${esc(m.title)} ↗</div><div class="ms-detail">${esc(m.detail)}</div></a>`).join("")}</div>`;
      } else {
        const secCounts = Object.entries(base.reduce((a, s) => { a[s.sector] = (a[s.sector] || 0) + 1; return a; }, {})).sort((a, b) => b[1] - a[1]);
        const sMax = secCounts[0] ? secCounts[0][1] : 1;
        const ccCounts = Object.entries(base.reduce((a, s) => { a[s.country] = (a[s.country] || 0) + 1; return a; }, {})).sort((a, b) => b[1] - a[1]).slice(0, 5);
        const cMax = ccCounts[0] ? ccCounts[0][1] : 1;
        const thirdCard = activeView === "awards"
          ? `<div class="ins-card"><div class="ins-title">${t("ins_top_win")}</div>${[...base].filter((s) => s.value_eur).sort((a, b) => b.value_eur - a.value_eur).slice(0, 5).map((s) => `<div class="bar-row" data-jump="${esc(s.id)}"><span class="bar-lbl">${esc(s.winner || s.buyer)}</span><span class="bar-val" style="color:#34D399;">${esc(s.value_display)}</span></div>`).join("")}</div>`
          : `<div class="ins-card"><div class="ins-title">${t("ins_horizon")}</div>${[["≤ 14d", base.filter((s) => isOpen(s) && daysTo(s.deadline) <= 14).length, "alert"], ["15–30d", base.filter((s) => { const d = daysTo(s.deadline); return isOpen(s) && d > 14 && d <= 30; }).length, "warn"], ["31–60d", base.filter((s) => { const d = daysTo(s.deadline); return isOpen(s) && d > 30 && d <= 60; }).length, ""], ["60+ d", base.filter((s) => isOpen(s) && daysTo(s.deadline) > 60).length, "ok"]].map(([l, n, c]) => `<div class="bar-row"><span class="bar-lbl">${l}</span><span class="bar-val">${n}</span><div class="bar-track"><div class="bar-fill ${c}" style="width:${(n / Math.max(base.filter(isOpen).length, 1)) * 100}%"></div></div></div>`).join("")}</div>`;
        insHtml = `<div class="insights-grid">
          <div class="ins-card"><div class="ins-title">${t("ins_by_vert")}</div>${secCounts.map(([k, n]) => `<div class="bar-row" data-isec="${esc(k)}"><span class="bar-lbl">${esc(k)}</span><span class="bar-val">${n}</span><div class="bar-track"><div class="bar-fill" style="width:${(n / sMax) * 100}%"></div></div></div>`).join("")}</div>
          <div class="ins-card"><div class="ins-title">${t("ins_by_jur")}</div>${ccCounts.map(([k, n]) => `<div class="bar-row" data-icc="${esc(k)}"><span class="bar-lbl">${esc(k)}</span><span class="bar-val">${n}</span><div class="bar-track"><div class="bar-fill" style="width:${(n / cMax) * 100}%"></div></div></div>`).join("")}</div>
          ${thirdCard}
        </div>`;
      }
    }

    const ccs = [...new Set(base.map((s) => s.country))].sort();
    const srcMap = {}; base.forEach((s) => { srcMap[s.source] = s.source_label; });
    const sectors = ["ALL", ...ALL_SECTORS.filter((sec) => base.some((s) => s.sector === sec))];
    const sortOpts = activeView === "procurement" || activeView === "all"
      ? [["priority", t("sort_priority")], ["deadline_asc", t("sort_deadline")], ["value_desc", t("sort_value")], ["date_desc", t("sort_recent")]]
      : activeView === "awards" ? [["value_desc", t("sort_value")], ["date_desc", t("sort_recent")], ["source_asc", t("sort_source")]]
      : [["date_desc", t("sort_recent")], ["source_asc", t("sort_source")]];

    stage.innerHTML = `
      ${edText ? `<div class="analyst-strip"><div><div class="analyst-k">${t("analyst_lbl")} · ${esc(EDITORIAL.author || "Allan Machado")} · ${esc(EDITORIAL.date || REF_DATE)}</div><div>${esc(edText)}</div></div><button class="btn btn-subtle btn-sm" id="an-hide">✕</button></div>` : ""}
      <div class="insights-wrap ${showInsights ? "" : "collapsed"}">${insHtml}</div>
      <div class="workspace">
        <section class="list-pane">
          <div class="filter-bar">
            <div class="f-row">
              <input class="search-in" id="f-q" value="${esc(filters.q)}" placeholder="${esc(t("search_ph"))}">
              <select class="sel" id="f-cc"><option value="ALL">${t("jur_all")}</option>${ccs.map((c) => `<option value="${esc(c)}" ${filters.country === c ? "selected" : ""}>${esc(c)}</option>`).join("")}</select>
              <select class="sel" id="f-src"><option value="ALL">${t("src_all")}</option>${Object.keys(srcMap).sort().map((sc) => `<option value="${esc(sc)}" ${filters.source === sc ? "selected" : ""}>${esc(srcMap[sc])}</option>`).join("")}</select>
              <select class="sel" id="f-sort">${sortOpts.map(([k, l]) => `<option value="${k}" ${filters.sort === k ? "selected" : ""}>${l}</option>`).join("")}</select>
              <button class="btn btn-subtle btn-sm" id="tgl-ins">${showInsights ? t("hide_ins") : t("show_ins")}</button>
            </div>
            <div class="f-row" style="justify-content:space-between;">
              <div style="display:flex;gap:4px;flex-wrap:wrap;">${sectors.map((sec) => `<button class="chip ${filters.sector === sec ? "active" : ""}" data-sec="${esc(sec)}">${sec === "ALL" ? t("sec_all") : esc(sec)}</button>`).join("")}</div>
              <div style="display:flex;gap:5px;flex-wrap:wrap;align-items:center;">
                <button class="chip ${filters.sovOnly ? "active" : ""}" id="f-sov">${t("chip_sov")}</button>
                <button class="chip ${filters.valOnly ? "active" : ""}" id="f-val">${t("chip_val")}</button>
                ${activeView === "procurement" || activeView === "all" ? `<button class="chip ${filters.openOnly ? "active" : ""}" id="f-open">${t("chip_open")}</button>` : ""}
                <button class="chip ${filters.slOnly ? "active" : ""}" id="f-sl">${t("chip_sl")}</button>
                <span class="num" style="font-size:11px;color:var(--muted);"><strong style="color:var(--text-hi);">${list.length}</strong></span>
                <button class="btn btn-subtle btn-sm" id="f-save-wl">${t("btn_save_wl")}</button>
                <button class="btn btn-subtle btn-sm" id="f-copy-link">${t("btn_copy_link")}</button>
                <button class="btn btn-subtle btn-sm" id="f-reset">${t("btn_clear")}</button>
              </div>
            </div>
          </div>
          <div id="feed-rows">${renderFeedRowList(list)}</div>
          <footer class="list-footer">
            <span>EuroStrat Intelligence Monitor · ${(STATS.source_health || []).length || 25} official public APIs · Cumulative SQLite + DINUM Registry</span>
            <span>Allan Machado · <a href="portfolio.html">Portfolio</a> · <a href="https://www.linkedin.com/in/allan-m-09b7912b4" target="_blank" rel="noopener">LinkedIn ↗</a></span>
          </footer>
        </section>
        <aside class="dossier" id="dossier"></aside>
      </div>
    `;
    renderDossier();

    if (document.getElementById("an-hide")) document.getElementById("an-hide").addEventListener("click", () => { analystDismissed = true; renderMain(); });
    document.getElementById("tgl-ins").addEventListener("click", () => { showInsights = !showInsights; renderMain(); });
    document.getElementById("f-q").addEventListener("input", (e) => { filters.q = e.target.value; renderFeedRowsOnly(); });
    document.getElementById("f-cc").addEventListener("change", (e) => { filters.country = e.target.value; renderMain(); });
    document.getElementById("f-src").addEventListener("change", (e) => { filters.source = e.target.value; renderMain(); });
    document.getElementById("f-sort").addEventListener("change", (e) => { filters.sort = e.target.value; renderMain(); });
    document.querySelectorAll("[data-sec]").forEach((b) => b.addEventListener("click", () => { filters.sector = b.dataset.sec; renderMain(); }));
    document.querySelectorAll("[data-isec]").forEach((b) => b.addEventListener("click", () => { filters.sector = filters.sector === b.dataset.isec ? "ALL" : b.dataset.isec; renderMain(); }));
    document.querySelectorAll("[data-icc]").forEach((b) => b.addEventListener("click", () => { filters.country = filters.country === b.dataset.icc ? "ALL" : b.dataset.icc; renderMain(); }));
    document.querySelectorAll("[data-jump]").forEach((b) => b.addEventListener("click", () => { selectedId = b.dataset.jump; renderMain(); }));
    document.getElementById("f-sov").addEventListener("click", () => { filters.sovOnly = !filters.sovOnly; renderMain(); });
    document.getElementById("f-val").addEventListener("click", () => { filters.valOnly = !filters.valOnly; renderMain(); });
    if (document.getElementById("f-open")) document.getElementById("f-open").addEventListener("click", () => { filters.openOnly = !filters.openOnly; renderMain(); });
    document.getElementById("f-sl").addEventListener("click", () => { filters.slOnly = !filters.slOnly; renderMain(); });
    document.getElementById("f-reset").addEventListener("click", () => { Object.assign(filters, { q: "", sector: "ALL", country: "ALL", source: "ALL", sourceGroup: "", sovOnly: false, valOnly: false, openOnly: false, slOnly: false, valMin: 0 }); renderMain(); });
    document.getElementById("f-copy-link").addEventListener("click", () => {
      const u = new URL(window.location.href.split("?")[0]);
      u.searchParams.set("tab", activeView); u.searchParams.set("lang", lang);
      if (filters.q) u.searchParams.set("q", filters.q);
      if (filters.sector !== "ALL") u.searchParams.set("sector", filters.sector.split(" ")[0]);
      if (filters.sovOnly) u.searchParams.set("sovereign", "1");
      navigator.clipboard.writeText(u.toString()).then(() => toast("Link copied"));
    });
    document.getElementById("f-save-wl").addEventListener("click", () => {
      const name = prompt(lang === "fr" ? "Nom de la watchlist :" : "Watchlist name:", filters.q || filters.sector !== "ALL" ? `${filters.sector !== "ALL" ? filters.sector.split(" ")[0] : ""} ${filters.q}`.trim() : "Custom Watchlist");
      if (!name) return;
      customWatchlists.push({ id: "wl_" + Date.now(), name: name.slice(0, 28), builtin: false, view: activeView, f: { ...filters } });
      localStorage.setItem(WL_KEY, JSON.stringify(customWatchlists));
      renderSidebar(); toast("Watchlist saved");
    });
    wireRowHandlers();
  }

  function renderFeedRowList(list) {
    return list.map((s) => {
      const du = daysTo(s.deadline); const openS = isOpen(s);
      const statusHtml = openS ? `<span class="pill ${du <= 7 ? "p-alert" : du <= 14 ? "p-warn" : "p-open"}">${t("open_badge")} · ${du}d</span>` : `<span class="num" style="font-size:10.2px;color:var(--muted);">${esc(s.published_date || "")}</span>`;
      const hasOrg = s.notice_kind === "AWARD" && !!findOrgForWinner(s.winner, s.winner_siret);
      return `<div class="sig-row ${s.id === selectedId ? "selected" : ""}" data-id="${esc(s.id)}">
        <input type="checkbox" class="memo-chk" data-mchk="${esc(s.id)}" ${memoSel.has(s.id) ? "checked" : ""}>
        <button class="star-btn ${inSL(s.id) ? "on" : ""}" data-star="${esc(s.id)}">${inSL(s.id) ? "★" : "☆"}</button>
        <div style="min-width:0;">
          <div class="sig-title">${isFreshNew(s) ? `<span class="pill p-new" style="margin-right:5px;vertical-align:middle;">NEW</span>` : ""}${esc(s.title)}</div>
          <div class="sig-sub"><span>${esc(s.buyer)}</span><span>·</span><span class="num">${esc(s.country)}</span>${s.is_sovereign_buyer ? `<span class="pill p-sov">${t("sov_badge")}</span>` : ""}${hasOrg ? `<span class="pill p-grant">DINUM</span>` : ""}${(s.entities || []).slice(0, 2).map((e) => `<span class="pill p-ent">${esc(e)}</span>`).join("")}</div>
          ${s.winner ? `<div class="sig-winner">${t("winner_lbl")}: ${esc(s.winner)}</div>` : ""}
        </div>
        <div class="sig-right">${s.value_display ? `<span class="pill p-val">${esc(s.value_display)}</span>` : ""}${statusHtml}<span class="pill ${srcPillCls(s.source)}">${esc(s.source_label)}</span></div>
      </div>`;
    }).join("") || `<div style="padding:40px;text-align:center;color:var(--muted);">No records match active filters.</div>`;
  }

  function renderFeedRowsOnly() {
    const box = document.getElementById("feed-rows");
    if (!box) return;
    box.innerHTML = renderFeedRowList(getFiltered());
    wireRowHandlers();
  }

  function wireRowHandlers() {
    document.querySelectorAll(".sig-row").forEach((row) => row.addEventListener("click", (e) => {
      if (e.target.matches("input, button")) return;
      selectedId = row.dataset.id;
      document.querySelectorAll(".sig-row").forEach((r) => r.classList.toggle("selected", r.dataset.id === selectedId));
      renderDossier();
      if (window.innerWidth <= 1024) document.getElementById("dossier").classList.add("mob-open");
    }));
    document.querySelectorAll("[data-mchk]").forEach((cb) => cb.addEventListener("change", (e) => {
      if (e.target.checked) memoSel.add(cb.dataset.mchk); else memoSel.delete(cb.dataset.mchk);
      renderTopBar(); renderSidebar();
    }));
    document.querySelectorAll("[data-star]").forEach((btn) => btn.addEventListener("click", (e) => {
      e.stopPropagation();
      const id = btn.dataset.star;
      if (inSL(id)) delete shortlist[id]; else shortlist[id] = { stage: "Qualifying", notes: "" };
      saveSL(); renderSidebar(); btn.classList.toggle("on", inSL(id)); btn.textContent = inSL(id) ? "★" : "☆";
      if (selectedId === id) renderDossier();
    }));
  }

  function renderDossier() {
    const el = document.getElementById("dossier");
    if (!el) return;
    const s = SIGNALS.find((x) => x.id === selectedId);
    if (!s) { el.innerHTML = `<div style="padding:30px;color:var(--muted);">Select a record.</div>`; return; }
    const du = daysTo(s.deadline);
    let bCls = "info", bTxt = s.lifecycle_status || s.notice_kind;
    if (isOpen(s)) { bCls = du <= 7 ? "urgent" : du <= 14 ? "warn" : "open"; bTxt = `${t("open_badge")} · ${du}d`; }
    else if (s.notice_kind === "AWARD") { bCls = "award"; bTxt = t("award_badge"); }
    else if (s.notice_kind === "EXPORT_CONTROL") { bCls = "bis"; bTxt = "EXPORT / SANCTIONS"; }
    else if (s.notice_kind === "REGULATORY") { bCls = "reg"; bTxt = "REGULATORY / POLICY"; }
    const entry = shortlist[s.id] || { stage: "Unreviewed", notes: "" };
    const org = s.notice_kind === "AWARD" ? findOrgForWinner(s.winner, s.winner_siret) : null;

    el.innerHTML = `
      <div class="dos-banner ${bCls}"><span style="display:inline-flex;align-items:center;"><button class="mob-back-btn" id="mob-dos-back">← Back</button>${bTxt}</span><span>${esc(s.id)}</span></div>
      <div class="dos-body">
        <div style="display:flex;gap:5px;flex-wrap:wrap;"><span class="pill ${srcPillCls(s.source)}">${esc(s.source_label)}</span><span class="pill p-src">${esc(s.country)}</span>${isFreshNew(s) ? `<span class="pill p-new">NEW ≤72h</span>` : ""}${s.is_sovereign_buyer ? `<span class="pill p-sov">${t("sov_badge")}</span>` : ""}${s.value_display ? `<span class="pill p-val">${esc(s.value_display)}</span>` : ""}</div>
        <div class="dos-title">${esc(s.title)}</div>
        ${s.winner ? `<div class="winner-box"><div class="fact-k" style="color:#2DD4BF;">${t("winner_lbl")}</div><div style="font-size:13px;font-weight:650;color:var(--text-hi);">${esc(s.winner)}</div>${s.winner_siret ? `<div class="num" style="font-size:10px;color:var(--muted);margin-top:2px;">SIRET: ${esc(s.winner_siret)}</div>` : ""}</div>` : ""}
        ${renderDinumCard(org)}
        <div class="fact-grid">
          <div class="fact"><div class="fact-k">${t("f_auth")}</div><div class="fact-v">${esc(s.buyer)}</div></div>
          <div class="fact"><div class="fact-k">${t("f_sec")}</div><div class="fact-v">${esc(s.sector)}</div></div>
          <div class="fact"><div class="fact-k">${t("f_val")}</div><div class="fact-v num" style="color:${s.value_display ? "#34D399" : "var(--muted)"};">${esc(s.value_display || t("undisclosed"))}</div></div>
          <div class="fact"><div class="fact-k">${t("f_proc")}</div><div class="fact-v">${esc(s.procedure_type || s.contract_type || "—")}</div></div>
          <div class="fact"><div class="fact-k">${s.source === "EU_FUNDING" && s.published_date > REF_DATE ? t("f_opens") : t("f_pub")}</div><div class="fact-v num">${esc(s.published_date || "—")}</div></div>
          <div class="fact"><div class="fact-k">${t("f_dl")}</div><div class="fact-v num">${esc(s.deadline || t("no_deadline"))}</div></div>
          ${s.duration_display ? `<div class="fact"><div class="fact-k">${t("f_dur")}</div><div class="fact-v num">${esc(s.duration_display)}</div></div>` : ""}
          ${s.lead_time_days != null ? `<div class="fact"><div class="fact-k">${t("f_lead")}</div><div class="fact-v num">${s.lead_time_days} d</div></div>` : ""}
          ${s.cpv_code ? `<div class="fact" style="grid-column:1/-1;"><div class="fact-k">${t("f_cpv")}</div><div class="fact-v num">${esc(s.cpv_code)}${s.cpv_label ? ` — ${esc(s.cpv_label)}` : ""}</div></div>` : ""}
        </div>
        ${(s.entities || []).length ? `<div class="dos-sec"><div class="dos-sec-k">${t("sec_ent")}</div><div style="display:flex;gap:5px;flex-wrap:wrap;">${s.entities.map((e) => `<button class="chip" data-open-ent="${esc(e)}">${esc(e)}</button>`).join("")}</div></div>` : ""}
        <div class="dos-sec"><div class="dos-sec-k">${t("sec_sum")}</div><div style="font-size:11.5px;line-height:1.48;">${esc(s.summary)}</div></div>
        <div class="dos-sec"><div class="dos-sec-k">${t("sec_qual")}</div>
          <select class="sel" id="dos-st" style="width:100%;height:28px;">${["Unreviewed", "Qualifying", "Go — Priority", "Passed"].map((st) => `<option value="${st}" ${entry.stage === st ? "selected" : ""}>${st}</option>`).join("")}</select>
          <textarea class="notes-area" id="dos-nt" placeholder="Notes…">${esc(entry.notes || "")}</textarea>
        </div>
      </div>
      <div class="dos-foot">
        <a class="btn btn-primary" href="${esc(s.url)}" target="_blank" rel="noopener">${t("btn_notice")}</a>
        <button class="btn" id="dos-sl">${inSL(s.id) ? t("btn_in_sl") : t("btn_add_sl")}</button>
        <button class="btn btn-sm" id="dos-memo-add">${memoSel.has(s.id) ? "✓ In Memo" : "+ Add to Memo"}</button>
        <button class="btn btn-sm" id="dos-copy">${t("btn_copy")}</button>
      </div>
    `;
    const bb = document.getElementById("mob-dos-back"); if (bb) bb.addEventListener("click", () => el.classList.remove("mob-open"));
    el.querySelectorAll("[data-open-ent]").forEach((b) => b.addEventListener("click", () => { activeEntityKey = b.dataset.openEnt; switchView("entities"); }));
    document.getElementById("dos-st").addEventListener("change", (e) => { shortlist[s.id] = { stage: e.target.value, notes: document.getElementById("dos-nt").value }; saveSL(); renderSidebar(); toast("Saved"); });
    document.getElementById("dos-nt").addEventListener("change", (e) => { shortlist[s.id] = { stage: document.getElementById("dos-st").value === "Unreviewed" ? "Qualifying" : document.getElementById("dos-st").value, notes: e.target.value }; saveSL(); renderSidebar(); toast("Saved"); });
    document.getElementById("dos-sl").addEventListener("click", () => { if (inSL(s.id)) delete shortlist[s.id]; else shortlist[s.id] = { stage: "Qualifying", notes: "" }; saveSL(); renderSidebar(); renderDossier(); });
    document.getElementById("dos-memo-add").addEventListener("click", () => { if (memoSel.has(s.id)) memoSel.delete(s.id); else memoSel.add(s.id); renderTopBar(); renderSidebar(); renderDossier(); });
    document.getElementById("dos-copy").addEventListener("click", () => navigator.clipboard.writeText(`[${s.id}] ${s.title} — ${s.buyer} | ${s.url}`).then(() => toast("Copied")));
  }

  // MODULE 01: ENTITY & PRIME PROFILES (+ DINUM CARDS)
  function renderEntitiesView() {
    const profiles = buildEntityProfiles();
    const filtered = profiles.filter((p) => !entSearch || `${p.name} ${p.type} ${p.org ? p.org.siren : ""}`.toLowerCase().includes(entSearch.toLowerCase()));
    if (!activeEntityKey || !filtered.some((p) => p.key === activeEntityKey)) activeEntityKey = filtered[0] ? filtered[0].key : null;
    const cur = profiles.find((p) => p.key === activeEntityKey);

    document.getElementById("main-stage").innerHTML = `
      <div class="mod-wrap">
        <div class="mod-head">
          <div><div class="mod-kicker">INTELLIGENCE MODULE // 01</div><h1>${t("ent_title")}</h1><div class="mod-desc">${t("ent_desc")}</div></div>
          <input class="search-in" id="ent-q" value="${esc(entSearch)}" placeholder="Search actor, prime, SIREN…" style="max-width:260px;">
        </div>
        <div class="ent-layout">
          <div class="ent-grid">${filtered.map((p) => `
            <div class="ent-card ${p.key === activeEntityKey ? "active" : ""}" data-ek="${esc(p.key)}">
              <div style="display:flex;gap:4px;flex-wrap:wrap;">
                <span class="pill ${p.org ? "p-grant" : p.type === "Prime / Corporate" ? "p-award" : p.type === "Regulatory / Agency" ? "p-bis" : "p-sov"}">${esc(p.type)}</span>
                ${p.org && p.org.revenue_eur ? `<span class="pill p-val">CA ${fmtEur(p.org.revenue_eur)}</span>` : ""}
              </div>
              <div class="ent-name">${esc(p.name)}</div>
              <div class="ent-stats"><span>${p.items.length} signals</span><span style="color:#34D399;">${p.eur ? fmtEur(p.eur) : "—"}</span></div>
            </div>`).join("")}
          </div>
          <div class="ent-dossier">${cur ? `
            <span class="pill ${cur.org ? "p-grant" : "p-sov"}">${esc(cur.type)}</span>
            <h2 style="font-size:18px;color:var(--text-hi);margin:8px 0 8px;">${esc(cur.name)}</h2>
            ${renderDinumCard(cur.org)}
            <div class="mini-kpis">
              <div class="mk"><div class="mk-k">Signals</div><div class="mk-v">${cur.items.length}</div></div>
              <div class="mk"><div class="mk-k">Open Calls</div><div class="mk-v">${cur.open}</div></div>
              <div class="mk"><div class="mk-k">Awards</div><div class="mk-v">${cur.awards}</div></div>
              <div class="mk"><div class="mk-k">Disclosed</div><div class="mk-v" style="color:#34D399;">${fmtEur(cur.eur)}</div></div>
            </div>
            <div class="dos-sec-k" style="margin-top:10px;">${t("ent_linked")}</div>
            ${cur.items.slice(0, 20).map((s) => `<div style="padding:8px 0;border-bottom:1px solid var(--border);display:flex;justify-content:space-between;gap:10px;align-items:start;">
              <div style="min-width:0;"><div style="font-size:12px;font-weight:550;color:var(--text-hi);cursor:pointer;" data-ejump="${esc(s.id)}">${esc(s.title)}</div><div style="font-size:10.5px;color:var(--muted);margin-top:2px;">${esc(s.source_label)} · ${esc(s.published_date || s.deadline || "")}${s.winner ? ` · <span style="color:#2DD4BF;">${esc(s.winner)}</span>` : ""}</div></div>
              <div style="display:flex;flex-direction:column;align-items:flex-end;gap:4px;">${s.value_display ? `<span class="pill p-val">${esc(s.value_display)}</span>` : ""}<a class="btn btn-subtle btn-sm" href="${esc(s.url)}" target="_blank" rel="noopener">↗</a></div>
            </div>`).join("")}
          ` : `<div style="color:var(--muted);">No entity selected.</div>`}</div>
        </div>
      </div>
    `;
    document.getElementById("ent-q").addEventListener("input", (e) => { entSearch = e.target.value; renderEntitiesView(); });
    document.querySelectorAll("[data-ek]").forEach((c) => c.addEventListener("click", () => { activeEntityKey = c.dataset.ek; renderEntitiesView(); }));
    document.querySelectorAll("[data-ejump]").forEach((el) => el.addEventListener("click", () => jumpToSignal(el.dataset.ejump)));
  }

  // MODULE 02: CROSS-SECTOR RELATIONSHIP GRAPH
  function renderGraphView() {
    const cols = [
      [
        { id: "N_EU", lbl: "EC / EP / EUR-Lex", col: "#3B82F6", match: (s) => ["EU_FUNDING", "EURLEX", "EUROPARL", "EC_PRESS", "TED", "TED_AWARD"].includes(s.source) },
        { id: "N_FR", lbl: "FR State / Sénat / CNIL", col: "#14B8A6", match: (s) => ["BOAMP", "BOAMP_AWARD", "DECP_FR", "SENAT_FR", "VIE_PUBLIQUE", "CNIL_FR", "INSTITUTIONAL"].includes(s.source) },
        { id: "N_UKCH", lbl: "UK Gov / Swiss Fed", col: "#60A5FA", match: (s) => ["UK_FTS", "GOV_UK", "SWISS_FED"].includes(s.source) },
        { id: "N_US", lbl: "U.S. BIS / OFAC / ITAR", col: "#EF4444", match: (s) => ["US_BIS", "US_ITAR_DOD", "US_OFAC_USTR"].includes(s.source) },
        { id: "N_CYB", lbl: "ANSSI / CISA", col: "#D97706", match: (s) => ["CERT_FR", "CISA_KEV"].includes(s.source) },
        { id: "N_INT", lbl: "IAEA / EMA / WTO / ECB", col: "#8B5CF6", match: (s) => ["IAEA_NUC", "EMA_EU", "WTO_TRADE", "ECB_EU"].includes(s.source) },
      ],
      [
        { id: "R_TND", lbl: "Open Tenders & Grants", col: "#10B981", match: (s) => s.notice_kind === "TENDER" || s.notice_kind === "FUNDING" },
        { id: "R_AWD", lbl: "Contract Awards", col: "#14B8A6", match: (s) => s.notice_kind === "AWARD" },
        { id: "R_EXP", lbl: "Export & Sanctions", col: "#EF4444", match: (s) => s.notice_kind === "EXPORT_CONTROL" },
        { id: "R_LAW", lbl: "Law & Policy Feeds", col: "#8B5CF6", match: (s) => ["EURLEX", "EUROPARL", "EC_PRESS", "SENAT_FR", "VIE_PUBLIQUE", "GOV_UK", "SWISS_FED"].includes(s.source) },
        { id: "R_ALR", lbl: "Cyber & Data Advisories", col: "#D97706", match: (s) => ["CERT_FR", "CISA_KEV", "CNIL_FR"].includes(s.source) },
        { id: "R_GLO", lbl: "Trade, Macro & Safety", col: "#60A5FA", match: (s) => ["IAEA_NUC", "EMA_EU", "WTO_TRADE", "ECB_EU", "INSTITUTIONAL"].includes(s.source) },
      ],
      [
        { id: "S_DEF", lbl: "Defense & Space", col: "#3B82F6", match: (s) => s.sector === "Defense & Space" },
        { id: "S_AI", lbl: "AI, Cyber & Digital", col: "#D97706", match: (s) => s.sector === "AI, Cyber & Digital Policy" },
        { id: "S_SEM", lbl: "Semis & Critical Tech", col: "#8B5CF6", match: (s) => s.sector === "Semiconductors & Critical Tech" },
        { id: "S_ENE", lbl: "Energy, Nuclear & Ind.", col: "#10B981", match: (s) => s.sector === "Energy, Nuclear & Industry" },
        { id: "S_TRD", lbl: "Trade, Sanctions & Geo", col: "#EF4444", match: (s) => s.sector === "Trade, Sanctions & Geopolitics" },
        { id: "S_HEA", lbl: "Health, Agri & PA", col: "#14B8A6", match: (s) => s.sector === "Health, Agri & Public Affairs" },
      ],
    ];
    const allNodes = [];
    const xPos = [120, 440, 760];
    cols.forEach((col, ci) => {
      col.forEach((n, ni) => {
        const matched = SIGNALS.filter(n.match);
        allNodes.push({ ...n, colIdx: ci, x: xPos[ci], y: 68 + ni * 74, items: matched });
      });
    });
    const edges = [];
    for (let ci = 0; ci < 2; ci++) {
      const left = allNodes.filter((n) => n.colIdx === ci);
      const right = allNodes.filter((n) => n.colIdx === ci + 1);
      left.forEach((a) => right.forEach((b) => {
        const ids = new Set(a.items.map((x) => x.id));
        const shared = b.items.filter((x) => ids.has(x.id)).length;
        if (shared > 0) edges.push({ a, b, w: shared });
      }));
    }
    if (!activeGraphNode) activeGraphNode = "R_TND";
    const selNode = allNodes.find((n) => n.id === activeGraphNode) || allNodes[0];

    document.getElementById("main-stage").innerHTML = `
      <div class="mod-wrap">
        <div class="mod-head">
          <div><div class="mod-kicker">INTELLIGENCE MODULE // 02</div><h1>${t("gr_title")}</h1><div class="mod-desc">${t("gr_desc")}</div></div>
        </div>
        <div class="graph-layout">
          <div class="graph-card">
            <svg viewBox="0 0 880 490" width="100%" height="470">
              <text x="120" y="26" fill="#5A6578" font-family="monospace" font-size="10" text-anchor="middle" font-weight="700">ISSUING BLOCS (25 APIS)</text>
              <text x="440" y="26" fill="#5A6578" font-family="monospace" font-size="10" text-anchor="middle" font-weight="700">INSTRUMENTS &amp; REGIMES</text>
              <text x="760" y="26" fill="#5A6578" font-family="monospace" font-size="10" text-anchor="middle" font-weight="700">6 STRATEGIC VERTICALS</text>
              ${edges.map((e) => {
                const hi = e.a.id === selNode.id || e.b.id === selNode.id;
                const mx = (e.a.x + e.b.x) / 2;
                const sw = Math.min(7, 1 + Math.sqrt(e.w) * 0.65);
                return `<path class="g-edge" d="M${e.a.x + 92},${e.a.y} C${mx},${e.a.y} ${mx},${e.b.y} ${e.b.x - 92},${e.b.y}" stroke="${hi ? e.a.col : "#2E3A4D"}" stroke-opacity="${hi ? 0.85 : 0.22}" stroke-width="${hi ? sw + 1 : sw}"/>`;
              }).join("")}
              ${allNodes.map((n) => {
                const isSel = n.id === selNode.id;
                return `<g class="g-node" data-gn="${n.id}">
                  <rect x="${n.x - 92}" y="${n.y - 20}" width="184" height="40" rx="6" fill="${isSel ? "#1A2230" : "#0E1219"}" stroke="${isSel ? n.col : "#2E3A4D"}" stroke-width="${isSel ? 2 : 1}"/>
                  <circle cx="${n.x - 78}" cy="${n.y}" r="4.5" fill="${n.col}"/>
                  <text x="${n.x - 66}" y="${n.y + 4}" fill="#F3F5F8" font-family="Inter, sans-serif" font-size="11" font-weight="600">${esc(n.lbl)}</text>
                  <text x="${n.x + 82}" y="${n.y + 4}" fill="#8490A4" font-family="monospace" font-size="10.2" text-anchor="end">${n.items.length}</text>
                </g>`;
              }).join("")}
            </svg>
          </div>
          <div class="graph-insp">
            <span class="pill p-sov">${t("gr_sel_node")}</span>
            <h2 style="font-size:17px;color:var(--text-hi);margin:8px 0 4px;">${esc(selNode.lbl)}</h2>
            <div class="num" style="font-size:11.5px;color:var(--muted);margin-bottom:12px;">${selNode.items.length} connected records · ${fmtEur(selNode.items.reduce((a, b) => a + (b.value_eur || 0), 0))}</div>
            ${selNode.items.slice(0, 14).map((s) => `<div style="padding:7px 0;border-bottom:1px solid var(--border);"><div style="font-size:12px;color:var(--text-hi);font-weight:550;cursor:pointer;" data-gjump="${esc(s.id)}">${esc(s.title)}</div><div style="font-size:10px;color:var(--muted);margin-top:2px;">${esc(s.source_label)} ${s.value_display ? `· <span style="color:#34D399;">${esc(s.value_display)}</span>` : ""} ${s.winner ? `· <span style="color:#2DD4BF;">${esc(s.winner)}</span>` : ""}</div></div>`).join("")}
          </div>
        </div>
      </div>
    `;
    document.querySelectorAll("[data-gn]").forEach((g) => g.addEventListener("click", () => { activeGraphNode = g.dataset.gn; renderGraphView(); }));
    document.querySelectorAll("[data-gjump]").forEach((el) => el.addEventListener("click", () => jumpToSignal(el.dataset.gjump)));
  }

  // MODULE 03: 6×6 CROSS-SECTOR COMPLIANCE & EXPORT MATRIX
  function renderMatrixView() {
    const regimes = [
      { id: "US", lbl: "U.S. Export & Sanctions", fn: (s) => ["US_BIS", "US_ITAR_DOD", "US_OFAC_USTR"].includes(s.source) },
      { id: "EU", lbl: "EU Law & Trade", fn: (s) => ["EURLEX", "EUROPARL", "EC_PRESS"].includes(s.source) },
      { id: "NAT", lbl: "FR / UK / CH Policy", fn: (s) => ["SENAT_FR", "VIE_PUBLIQUE", "GOV_UK", "SWISS_FED", "INSTITUTIONAL"].includes(s.source) },
      { id: "CYB", lbl: "Cyber & Data", fn: (s) => ["CERT_FR", "CISA_KEV", "CNIL_FR"].includes(s.source) },
      { id: "INT", lbl: "Nuclear / Health / Macro", fn: (s) => ["IAEA_NUC", "EMA_EU", "WTO_TRADE", "ECB_EU"].includes(s.source) },
      { id: "PROC", lbl: "Tenders & EU Grants", fn: (s) => ["BOAMP", "BOAMP_AWARD", "DECP_FR", "TED", "TED_AWARD", "UK_FTS", "EU_FUNDING"].includes(s.source) },
    ];
    if (!activeMatrixCell) activeMatrixCell = { sec: "Defense & Space", reg: "PROC" };
    const selReg = regimes.find((r) => r.id === activeMatrixCell.reg) || regimes[0];
    const evidence = SIGNALS.filter((s) => s.sector === activeMatrixCell.sec && selReg.fn(s));

    document.getElementById("main-stage").innerHTML = `
      <div class="mod-wrap">
        <div class="mod-head">
          <div><div class="mod-kicker">INTELLIGENCE MODULE // 03</div><h1>${t("mx_title")}</h1><div class="mod-desc">${t("mx_desc")}</div></div>
        </div>
        <div style="overflow-x:auto;">
          <table class="mx-tbl">
            <thead><tr><th>Vertical (6)</th>${regimes.map((r) => `<th>${esc(r.lbl)}</th>`).join("")}</tr></thead>
            <tbody>${ALL_SECTORS.map((sec) => `<tr><td>${esc(sec)}</td>${regimes.map((r) => {
              const cnt = SIGNALS.filter((s) => s.sector === sec && r.fn(s)).length;
              const isAct = activeMatrixCell.sec === sec && activeMatrixCell.reg === r.id;
              const bg = cnt >= 25 ? "rgba(239,68,68,0.22)" : cnt >= 10 ? "rgba(217,119,6,0.18)" : cnt >= 1 ? "rgba(59,130,246,0.14)" : "transparent";
              const lvl = cnt >= 25 ? "HIGH" : cnt >= 10 ? "ACTIVE" : cnt >= 1 ? "WATCH" : "—";
              const col = cnt >= 25 ? "#FCA5A5" : cnt >= 10 ? "#FBBF24" : cnt >= 1 ? "#93C5FD" : "#5A6578";
              return `<td class="mx-cell ${isAct ? "active" : ""}" data-mxs="${esc(sec)}" data-mxr="${r.id}" style="background:${bg};"><div class="mx-cnt">${cnt}</div><div class="mx-lvl" style="color:${col};">${lvl}</div></td>`;
            }).join("")}</tr>`).join("")}</tbody>
          </table>
        </div>
        <div class="ins-card" style="padding:14px;">
          <div class="ins-title"><span>${t("mx_ev")}: ${esc(activeMatrixCell.sec)} × ${esc(selReg.lbl)} (${evidence.length})</span></div>
          ${evidence.slice(0, 30).map((s) => `<div style="display:flex;justify-content:space-between;gap:12px;padding:8px 0;border-bottom:1px solid var(--border);align-items:start;">
            <div><div style="font-size:12.2px;font-weight:550;color:var(--text-hi);cursor:pointer;" data-mxj="${esc(s.id)}">${esc(s.title)}</div><div style="font-size:10.8px;color:var(--muted);margin-top:2px;">${esc(s.source_label)} · ${esc(s.published_date || s.deadline || "")}${s.value_display ? ` · <span style="color:#34D399;">${esc(s.value_display)}</span>` : ""}</div></div>
            <div style="display:flex;gap:5px;"><button class="btn btn-subtle btn-sm" data-mxm="${esc(s.id)}">${memoSel.has(s.id) ? "✓ Memo" : "+ Memo"}</button><a class="btn btn-sm" href="${esc(s.url)}" target="_blank" rel="noopener">↗</a></div>
          </div>`).join("") || `<div style="color:var(--muted);padding:12px 0;">No active records in this cell.</div>`}
        </div>
      </div>
    `;
    document.querySelectorAll(".mx-cell").forEach((td) => td.addEventListener("click", () => { activeMatrixCell = { sec: td.dataset.mxs, reg: td.dataset.mxr }; renderMatrixView(); }));
    document.querySelectorAll("[data-mxj]").forEach((el) => el.addEventListener("click", () => jumpToSignal(el.dataset.mxj)));
    document.querySelectorAll("[data-mxm]").forEach((b) => b.addEventListener("click", () => { const id = b.dataset.mxm; if (memoSel.has(id)) memoSel.delete(id); else memoSel.add(id); renderTopBar(); renderSidebar(); renderMatrixView(); }));
  }

  // MODULE 04: DATABASE EXPLORER & ETL AUDIT
  function renderDatabaseView() {
    const health = STATS.source_health || [];
    const okApis = health.filter((h) => h.status === "OK").length;
    const new72 = SIGNALS.filter(isFreshNew).length;
    const openCnt = SIGNALS.filter(isOpen).length;
    const stage = document.getElementById("main-stage");

    let bodyHtml = "";
    if (dbSubTab === "signals") {
      const srcMap = {}; SIGNALS.forEach((s) => { srcMap[s.source] = s.source_label; });
      const rows = SIGNALS.filter((s) => {
        if (dbSector !== "ALL" && s.sector !== dbSector) return false;
        if (dbSource !== "ALL" && s.source !== dbSource) return false;
        if (dbLifecycle === "NEW72" && !isFreshNew(s)) return false;
        if (dbLifecycle !== "ALL" && dbLifecycle !== "NEW72" && (s.lifecycle_status || "") !== dbLifecycle) return false;
        if (dbSearch) {
          const hay = `${s.id} ${s.title} ${s.buyer} ${s.winner || ""} ${s.sector} ${s.source_label} ${s.cpv_code || ""} ${s.cpv_label || ""}`.toLowerCase();
          if (!hay.includes(dbSearch.toLowerCase())) return false;
        }
        return true;
      });
      const totalPages = Math.max(1, Math.ceil(rows.length / DB_PAGE_SIZE));
      if (dbPage > totalPages) dbPage = totalPages;
      const start = (dbPage - 1) * DB_PAGE_SIZE;
      const pageRows = rows.slice(start, start + DB_PAGE_SIZE);

      bodyHtml = `
        <div class="f-row">
          <input class="search-in" id="db-q" value="${esc(dbSearch)}" placeholder="Search all ${SIGNALS.length} DB records (ID, title, buyer, winner, CPV)…">
          <select class="sel" id="db-sec"><option value="ALL">${t("sec_all")}</option>${ALL_SECTORS.map((sec) => `<option value="${esc(sec)}" ${dbSector === sec ? "selected" : ""}>${esc(sec)}</option>`).join("")}</select>
          <select class="sel" id="db-src"><option value="ALL">${t("src_all")}</option>${Object.keys(srcMap).sort().map((sc) => `<option value="${esc(sc)}" ${dbSource === sc ? "selected" : ""}>${esc(srcMap[sc])}</option>`).join("")}</select>
        </div>
        <div class="f-row">
          ${[["ALL", "All"], ["NEW72", "NEW ≤72h"], ["OPEN", "Open"], ["CLOSING_SOON", "Closing ≤14d"], ["AWARDED", "Awarded"], ["ACTIVE_RULE", "Active Rules"], ["PUBLISHED", "Published"], ["CLOSED", "Closed"]].map(([k, l]) => `<button class="chip ${dbLifecycle === k ? "active" : ""}" data-dblc="${k}">${l}</button>`).join("")}
        </div>
        <div class="tbl-wrap">
          <table class="tbl">
            <thead><tr><th>ID</th><th>Status</th><th>Vertical</th><th>Title</th><th>Authority / Winner</th><th>Source</th><th>Value</th><th>Date / DL</th></tr></thead>
            <tbody>${pageRows.map((s) => `<tr style="cursor:pointer;" data-dbjump="${esc(s.id)}">
              <td class="num" style="color:var(--muted);white-space:nowrap;font-size:10px;">${esc(s.id)}</td>
              <td><span class="pill ${lcPillCls(s.lifecycle_status)}">${esc(s.lifecycle_status || s.notice_kind)}</span>${isFreshNew(s) ? ` <span class="pill p-new">NEW</span>` : ""}</td>
              <td style="white-space:nowrap;font-size:10.5px;color:var(--muted);">${esc(s.sector)}</td>
              <td style="color:var(--text-hi);font-weight:500;max-width:340px;">${esc(s.title)}</td>
              <td style="max-width:200px;font-size:10.8px;">${esc(s.buyer)}${s.winner ? `<br><span style="color:#2DD4BF;font-weight:600;">${esc(s.winner)}</span>` : ""}</td>
              <td><span class="pill ${srcPillCls(s.source)}">${esc(s.source_label)}</span></td>
              <td class="num" style="color:#34D399;white-space:nowrap;">${esc(s.value_display || "—")}</td>
              <td class="num" style="color:var(--muted);white-space:nowrap;">${esc(s.deadline || s.published_date || "—")}</td>
            </tr>`).join("") || `<tr><td colspan="8" style="text-align:center;color:var(--muted);padding:24px;">No matching records.</td></tr>`}</tbody>
          </table>
        </div>
        <div class="pager">
          <span>Showing <strong class="num">${rows.length ? start + 1 : 0}–${Math.min(start + DB_PAGE_SIZE, rows.length)}</strong> of <strong class="num">${rows.length}</strong> records (Page ${dbPage}/${totalPages})</span>
          <div style="display:flex;gap:6px;">
            <button class="btn btn-sm" id="db-prev" ${dbPage <= 1 ? "disabled" : ""}>← Prev</button>
            <button class="btn btn-sm" id="db-next" ${dbPage >= totalPages ? "disabled" : ""}>Next →</button>
          </div>
        </div>
      `;
    } else if (dbSubTab === "orgs") {
      const filteredOrgs = ORGS.filter((o) => !orgSearch || `${o.legal_name} ${o.raw_name} ${o.siren} ${o.naf_code} ${o.hq_city}`.toLowerCase().includes(orgSearch.toLowerCase()));
      bodyHtml = `
        <div class="f-row" style="justify-content:space-between;">
          <input class="search-in" id="org-q" value="${esc(orgSearch)}" placeholder="Search company, SIREN, NAF, city…" style="max-width:360px;">
          <button class="btn btn-sm" id="org-exp-csv">Export Directory (.csv)</button>
        </div>
        <div class="tbl-wrap">
          <table class="tbl">
            <thead><tr><th>Legal Name</th><th>SIREN</th><th>NAF</th><th>HQ</th><th>Headcount</th><th>Revenue (CA)</th><th>Net Income</th><th>Executives</th><th>Match</th></tr></thead>
            <tbody>${filteredOrgs.map((o) => `<tr>
              <td style="color:var(--text-hi);font-weight:600;">${esc(o.legal_name || o.raw_name)}</td>
              <td class="num">${o.registry_url ? `<a href="${esc(o.registry_url)}" target="_blank" rel="noopener" style="color:var(--accent-hi);text-decoration:none;">${esc(o.siren)} ↗</a>` : esc(o.siren)}</td>
              <td class="num" style="color:var(--muted);">${esc(o.naf_code || "—")}</td>
              <td style="white-space:nowrap;">${esc(o.hq_city || "—")}${o.hq_dept ? ` (${esc(o.hq_dept)})` : ""}</td>
              <td class="num" style="white-space:nowrap;">${esc(o.headcount_band || "—")}</td>
              <td class="num" style="color:${o.revenue_eur ? "#34D399" : "var(--muted)"};white-space:nowrap;">${o.revenue_eur ? `${fmtEur(o.revenue_eur)} (${esc(o.latest_fin_year)})` : "—"}</td>
              <td class="num" style="color:${o.net_income_eur != null ? (o.net_income_eur >= 0 ? "#34D399" : "#F87171") : "var(--muted)"};white-space:nowrap;">${o.net_income_eur != null ? fmtSignedEur(o.net_income_eur) : "—"}</td>
              <td style="font-size:10.5px;max-width:220px;">${(o.executives || []).map((e) => esc(e.name)).join(", ") || "—"}</td>
              <td><span class="pill p-grant">${esc(o.match_method || "—")}</span></td>
            </tr>`).join("") || `<tr><td colspan="9" style="text-align:center;color:var(--muted);padding:24px;">No enriched organizations found.</td></tr>`}</tbody>
          </table>
        </div>
      `;
    } else {
      bodyHtml = `
        <div class="tbl-wrap">
          <table class="tbl">
            <thead><tr><th>Run #</th><th>Timestamp (UTC)</th><th>Raw Collected</th><th>Normalized Batch</th><th>DB Total</th><th>New Signals</th><th>APIs OK</th><th>DINUM Orgs</th><th>OPSEC Dropped</th><th>Duration</th></tr></thead>
            <tbody>${RUN_LOGS.map((r) => `<tr>
              <td class="num" style="color:var(--muted);">#${esc(r.run_id)}</td>
              <td class="num">${esc((r.run_at_utc || "").replace("T", " ").slice(0, 19))}</td>
              <td class="num">${r.raw_collected}</td>
              <td class="num">${r.normalized_count}</td>
              <td class="num" style="color:var(--text-hi);font-weight:700;">${r.db_total_signals}</td>
              <td class="num" style="color:#34D399;">+${r.new_signals_count}</td>
              <td><span class="pill ${r.apis_ok === r.apis_total ? "p-open" : "p-warn"}">${r.apis_ok}/${r.apis_total}</span></td>
              <td class="num">${r.orgs_enriched}</td>
              <td class="num">${r.dropped_opsec}</td>
              <td class="num" style="color:var(--muted);">${(r.duration_ms / 1000).toFixed(1)}s</td>
            </tr>`).join("") || `<tr><td colspan="10" style="text-align:center;color:var(--muted);padding:24px;">No ETL runs logged yet.</td></tr>`}</tbody>
          </table>
        </div>
      `;
    }

    stage.innerHTML = `
      <div class="mod-wrap">
        <div class="mod-head">
          <div><div class="mod-kicker">INTELLIGENCE MODULE // 04</div><h1>${t("db_title")}</h1><div class="mod-desc">${t("db_desc")}</div></div>
          <div style="display:flex;gap:6px;flex-wrap:wrap;">
            <button class="btn btn-primary btn-sm" id="db-exp-csv">${t("db_exp_csv")}</button>
            <button class="btn btn-sm" id="db-exp-json">${t("db_exp_json")}</button>
          </div>
        </div>
        <div class="db-kpis">
          <div class="db-kpi"><div class="db-kpi-k">${t("db_kpi_tot")}</div><div class="db-kpi-v">${SIGNALS.length}</div></div>
          <div class="db-kpi"><div class="db-kpi-k">${t("db_kpi_new")}</div><div class="db-kpi-v" style="color:var(--accent-hi);">${new72}</div></div>
          <div class="db-kpi"><div class="db-kpi-k">${t("db_kpi_open")}</div><div class="db-kpi-v" style="color:#34D399;">${openCnt}</div></div>
          <div class="db-kpi"><div class="db-kpi-k">${t("db_kpi_orgs")}</div><div class="db-kpi-v" style="color:#2DD4BF;">${ORGS.length}</div></div>
          <div class="db-kpi"><div class="db-kpi-k">${t("db_kpi_apis")}</div><div class="db-kpi-v" style="color:#34D399;">${okApis}/${health.length || 25}</div></div>
          <div class="db-kpi"><div class="db-kpi-k">${t("db_kpi_runs")}</div><div class="db-kpi-v">${RUN_LOGS.length}</div></div>
        </div>
        <div class="sub-tabs">
          <button class="sub-tab ${dbSubTab === "signals" ? "active" : ""}" data-dbtab="signals">${t("db_tab_sig")} (${SIGNALS.length})</button>
          <button class="sub-tab ${dbSubTab === "orgs" ? "active" : ""}" data-dbtab="orgs">${t("db_tab_orgs")} (${ORGS.length})</button>
          <button class="sub-tab ${dbSubTab === "etl" ? "active" : ""}" data-dbtab="etl">${t("db_tab_etl")} (${RUN_LOGS.length})</button>
        </div>
        ${bodyHtml}
      </div>
    `;

    document.getElementById("db-exp-csv").addEventListener("click", () => exportCsv(SIGNALS, "eurostrat_full_db.csv"));
    document.getElementById("db-exp-json").addEventListener("click", () => download("eurostrat_full_db.json", JSON.stringify(SIGNALS, null, 2), "application/json"));
    document.querySelectorAll("[data-dbtab]").forEach((b) => b.addEventListener("click", () => { dbSubTab = b.dataset.dbtab; renderDatabaseView(); }));

    if (dbSubTab === "signals") {
      document.getElementById("db-q").addEventListener("input", (e) => { dbSearch = e.target.value; dbPage = 1; renderDatabaseView(); });
      document.getElementById("db-sec").addEventListener("change", (e) => { dbSector = e.target.value; dbPage = 1; renderDatabaseView(); });
      document.getElementById("db-src").addEventListener("change", (e) => { dbSource = e.target.value; dbPage = 1; renderDatabaseView(); });
      document.querySelectorAll("[data-dblc]").forEach((b) => b.addEventListener("click", () => { dbLifecycle = b.dataset.dblc; dbPage = 1; renderDatabaseView(); }));
      document.querySelectorAll("[data-dbjump]").forEach((tr) => tr.addEventListener("click", () => jumpToSignal(tr.dataset.dbjump)));
      const prev = document.getElementById("db-prev"), next = document.getElementById("db-next");
      if (prev) prev.addEventListener("click", () => { if (dbPage > 1) { dbPage -= 1; renderDatabaseView(); } });
      if (next) next.addEventListener("click", () => { dbPage += 1; renderDatabaseView(); });
    } else if (dbSubTab === "orgs") {
      document.getElementById("org-q").addEventListener("input", (e) => { orgSearch = e.target.value; renderDatabaseView(); });
      document.getElementById("org-exp-csv").addEventListener("click", () => {
        const cols = ["legal_name", "siren", "naf_code", "hq_city", "hq_dept", "headcount_band", "latest_fin_year", "revenue_eur", "net_income_eur", "match_method", "registry_url"];
        const e = (v) => `"${String(v ?? "").replace(/"/g, '""')}"`;
        download("dinum_corporate_directory.csv", "\uFEFF" + [cols.join(","), ...ORGS.map((r) => cols.map((c) => e(r[c])).join(","))].join("\n"), "text/csv;charset=utf-8");
        toast(`Exported ${ORGS.length} orgs`);
      });
    }
  }

  // INTELLIGENCE MEMO BUILDER
  function openMemoBuilder() {
    let items = SIGNALS.filter((s) => memoSel.has(s.id));
    if (!items.length) {
      const topP = viewSignals("procurement").filter(isOpen).sort((a, b) => (b.value_eur || 0) - (a.value_eur || 0)).slice(0, 3);
      const topA = viewSignals("awards").sort((a, b) => (b.value_eur || 0) - (a.value_eur || 0)).slice(0, 2);
      const topR = viewSignals("regulatory").slice(0, 3);
      items = [...topP, ...topA, ...topR];
    }
    const groups = [
      ["1. Procurement & Grants", items.filter((s) => s.notice_kind === "TENDER" || s.notice_kind === "FUNDING")],
      ["2. Contract Awards (Winner Intel)", items.filter((s) => s.notice_kind === "AWARD")],
      ["3. Policy, Regulatory, Sanctions & Cyber", items.filter((s) => ["EXPORT_CONTROL", "REGULATORY", "INSTITUTIONAL"].includes(s.notice_kind))],
    ].filter(([, arr]) => arr.length);

    document.getElementById("memo-sheet").innerHTML = `
      <div class="br-top">
        <div style="flex:1;">
          <div class="br-kicker">EUROSTRAT INTELLIGENCE MONITOR // INTELLIGENCE MEMO</div>
          <input id="memo-title-in" value="${lang === "fr" ? "Note d'Intelligence Multi-Sectorielle" : "Cross-Sector Executive Intelligence Memo"}" style="width:100%;font-size:19px;font-weight:700;color:#0F172A;border:none;border-bottom:1px dashed #CBD5E1;outline:none;margin:3px 0;background:transparent;">
          <div style="font-size:11px;color:#475569;">Date: <strong>${REF_DATE}</strong> · Signals selected: <strong>${items.length}</strong> · 25 official primary APIs</div>
        </div>
        <div class="no-print" style="display:flex;gap:6px;flex-wrap:wrap;">
          <button class="br-btn" id="memo-print">Print / PDF</button>
          <button class="br-btn alt" id="memo-dl-md">Download .md</button>
          <button class="br-btn alt" id="memo-close">Close</button>
        </div>
      </div>
      <textarea id="memo-exec-in" style="width:100%;min-height:60px;background:#F8FAFC;border:1px solid #E2E8F0;border-left:3px solid #2563EB;padding:8px 10px;font-size:11px;color:#1E293B;margin-bottom:12px;">${esc(EDITORIAL ? (EDITORIAL[lang] || EDITORIAL.en || "") : "")}</textarea>
      ${groups.map(([gt, arr]) => `
        <div class="br-sec-title">${gt}</div>
        <table class="br-tbl"><thead><tr><th>Title</th><th>Authority / Winner</th><th>Source</th><th>Value</th><th>Date / DL</th></tr></thead>
        <tbody>${arr.map((s) => `<tr><td>${esc(s.title)}</td><td>${esc(s.buyer)}${s.winner ? `<br><strong style="color:#0F766E;">Winner: ${esc(s.winner)}</strong>` : ""}</td><td>${esc(s.source_label)}</td><td class="nw">${esc(s.value_display || "—")}</td><td class="nw">${esc(s.deadline || s.published_date || "—")}</td></tr>`).join("")}</tbody></table>
      `).join("")}
      <div style="margin-top:14px;padding-top:8px;border-top:1px solid #CBD5E1;font-size:9.5px;color:#64748B;display:flex;justify-content:space-between;"><span>EuroStrat Intelligence Monitor · Allan Machado</span><span>https://allanmachadoajm-hash.github.io/defense-ai-institutional-radar/</span></div>
    `;
    document.getElementById("memo-overlay").classList.add("open");
    document.getElementById("memo-print").addEventListener("click", () => window.print());
    document.getElementById("memo-close").addEventListener("click", () => document.getElementById("memo-overlay").classList.remove("open"));
    document.getElementById("memo-dl-md").addEventListener("click", () => {
      const md = [`# ${document.getElementById("memo-title-in").value}`, `Date: ${REF_DATE}`, "", document.getElementById("memo-exec-in").value, "", ...items.map((s) => `- **[${s.source_label}]** ${s.title}${s.value_display ? ` (${s.value_display})` : ""}${s.winner ? ` — Winner: ${s.winner}` : ""} | [Notice](${s.url})`)].join("\n");
      download("intelligence_memo.md", md, "text/markdown");
    });
  }

  function switchView(view, keepFilters = false) {
    activeView = view;
    if (!keepFilters) Object.assign(filters, { q: "", sector: "ALL", country: "ALL", source: "ALL", sourceGroup: "", sovOnly: false, valOnly: false, openOnly: false, slOnly: false, valMin: 0 });
    filters.sort = (view === "procurement" || view === "all") ? "priority" : view === "awards" ? "value_desc" : "date_desc";
    selectedId = null;
    renderTopBar(); renderSidebar(); renderMain();
  }
  function jumpToSignal(id) {
    const s = SIGNALS.find((x) => x.id === id);
    if (!s) return;
    const v = (s.notice_kind === "TENDER" || s.notice_kind === "FUNDING") ? "procurement" : s.notice_kind === "AWARD" ? "awards" : "regulatory";
    switchView(v); selectedId = id; renderMain();
  }

  function renderShortlistDrawer() {
    const entries = Object.entries(shortlist).map(([id, m]) => ({ s: SIGNALS.find((x) => x.id === id), id, ...m })).filter((x) => x.s && (slStageFilter === "ALL" || x.stage === slStageFilter));
    document.getElementById("sl-stage-filters").innerHTML = ["ALL", "Qualifying", "Go — Priority", "Passed"].map((st) => `<button class="chip ${slStageFilter === st ? "active" : ""}" data-sf="${st}">${st}</button>`).join("");
    document.querySelectorAll("[data-sf]").forEach((b) => b.addEventListener("click", () => { slStageFilter = b.dataset.sf; renderShortlistDrawer(); }));
    document.getElementById("sl-body").innerHTML = entries.map((e) => `<div class="ad-qrow"><div style="display:flex;justify-content:space-between;gap:8px;"><div style="font-size:12.5px;font-weight:600;color:var(--text-hi);cursor:pointer;" data-slj="${esc(e.id)}">${esc(e.s.title)}</div><button class="btn btn-subtle btn-sm" data-slrm="${esc(e.id)}">✕</button></div><div style="margin-top:5px;display:flex;gap:6px;align-items:center;"><span class="pill ${srcPillCls(e.s.source)}">${esc(e.s.source_label)}</span>${e.s.value_display ? `<span class="pill p-val">${esc(e.s.value_display)}</span>` : ""}<span class="num" style="font-size:10.5px;color:var(--muted);">${esc(e.stage)}</span></div></div>`).join("") || `<div style="padding:30px;text-align:center;color:var(--muted);">Shortlist empty. Star any signal to track it here.</div>`;
    document.querySelectorAll("[data-slj]").forEach((el) => el.addEventListener("click", () => { document.getElementById("sl-overlay").classList.remove("open"); jumpToSignal(el.dataset.slj); }));
    document.querySelectorAll("[data-slrm]").forEach((b) => b.addEventListener("click", () => { delete shortlist[b.dataset.slrm]; saveSL(); renderSidebar(); renderShortlistDrawer(); }));
  }

  function renderSourcesModal() {
    const health = STATS.source_health || [];
    document.getElementById("src-body").innerHTML = `
      <table class="tbl"><thead><tr><th>${t("src_col_feed")}</th><th>Status</th><th>Pulled</th><th>Latency</th><th>Verified (UTC)</th></tr></thead>
      <tbody>${health.map((h) => `<tr><td style="color:var(--text-hi);font-weight:550;">${esc(h.label)}</td><td><span class="pill ${h.status === "OK" ? "p-open" : h.status === "DEGRADED" ? "p-warn" : "p-alert"}">${esc(h.status)}</span></td><td class="num">${h.raw_count}</td><td class="num" style="color:var(--muted);">${h.latency_ms} ms</td><td class="num" style="color:var(--muted);font-size:10.5px;">${esc((h.checked_at_utc || "").replace("T", " ").slice(0, 19))}</td></tr>`).join("")}</tbody></table>
      <div style="margin-top:14px;padding-top:10px;border-top:1px solid var(--border);font-size:11.5px;color:var(--muted);">Maintained by Allan Machado — Public Affairs &amp; Strategic Intelligence · Paris · <a href="https://www.linkedin.com/in/allan-m-09b7912b4" target="_blank" rel="noopener" style="color:#60A5FA;">LinkedIn ↗</a> · allan.machado.ajm@gmail.com</div>
    `;
    document.getElementById("src-overlay").classList.add("open");
  }

  function download(name, content, type) {
    const a = document.createElement("a"); a.href = URL.createObjectURL(new Blob([content], { type })); a.download = name; a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 400);
  }
  function exportCsv(rows, name) {
    const cols = ["id", "source_label", "notice_kind", "lifecycle_status", "country", "sector", "value_display", "procedure_type", "cpv_code", "cpv_label", "winner", "winner_siret", "published_date", "deadline", "lead_time_days", "buyer", "title", "url"];
    const e = (v) => `"${String(v ?? "").replace(/"/g, '""')}"`;
    download(name, "\uFEFF" + [cols.join(","), ...rows.map((r) => cols.map((c) => e(r[c])).join(","))].join("\n"), "text/csv;charset=utf-8");
    toast(`Exported ${rows.length} rows`);
  }

  // CTRL+K
  function renderCmd() {
    const q = document.getElementById("cmd-in").value.toLowerCase();
    const all = [
      { cat: "Feed", l: t("v_procurement"), r: () => switchView("procurement") },
      { cat: "Feed", l: t("v_awards"), r: () => switchView("awards") },
      { cat: "Feed", l: t("v_regulatory"), r: () => switchView("regulatory") },
      { cat: "Module", l: t("v_entities"), r: () => switchView("entities") },
      { cat: "Module", l: t("v_graph"), r: () => switchView("graph") },
      { cat: "Module", l: t("v_matrix"), r: () => switchView("matrix") },
      { cat: "Module", l: t("v_database"), r: () => switchView("database") },
      { cat: "Tool", l: t("btn_memo"), r: openMemoBuilder },
      ...SIGNALS.slice(0, 60).map((s) => ({ cat: s.source_label, l: `${s.value_display ? s.value_display + " · " : ""}${s.title.slice(0, 62)}`, r: () => jumpToSignal(s.id) })),
    ].filter((x) => `${x.cat} ${x.l}`.toLowerCase().includes(q)).slice(0, 14);
    const box = document.getElementById("cmd-list");
    box.innerHTML = all.map((x, i) => `<div style="display:flex;justify-content:space-between;padding:8px 10px;border-radius:5px;cursor:pointer;font-size:12px;" data-ci="${i}"><span>${esc(x.l)}</span><span class="num" style="color:var(--accent-hi);font-size:10px;">${esc(x.cat)}</span></div>`).join("");
    box.querySelectorAll("[data-ci]").forEach((el) => el.addEventListener("click", () => { all[el.dataset.ci].r(); document.getElementById("cmd-overlay").classList.remove("open"); }));
  }

  // PRIVATE APPLY DESK (HIDDEN — Ctrl+Shift+A / 5x logo click / ?apply=1)
  let adTab = "quick", adStatusFilter = "ALL", logoClicks = [];
  let adCover = { company: "", role: "", track: "Defense & Space", lang: "EN", hook: "" };
  const loadVault = () => { try { return JSON.parse(localStorage.getItem(AD_KEY) || "null"); } catch (_) { return null; } };
  const saveVault = (v) => { localStorage.setItem(AD_KEY, JSON.stringify(v)); document.getElementById("ad-qcount").textContent = v && v.portals ? v.portals.length : 0; };
  const copyTxt = (x, m) => x && navigator.clipboard.writeText(x).then(() => toast(m || "Copied"));
  function makeCover(cfg, p) {
    const mon = p.monitor_url || window.location.href.split("?")[0];
    const pf = p.portfolio_url || mon.replace(/[^/]*$/, "portfolio.html");
    const dl = cfg.track === "Defense & Dual-Use" || cfg.track === "Defense & Space" ? `${mon}?tab=procurement&sector=Defense&sovereign=1&lang=${cfg.lang.toLowerCase()}` : `${mon}?tab=regulatory&q=BIS&lang=${cfg.lang.toLowerCase()}`;
    return cfg.lang === "FR"
      ? `Bonjour,\n\nJe candidate au poste « ${cfg.role || "Affaires publiques / Stratégie"} » chez ${cfg.company || "[Entreprise]"}. Parcours hybride affaires publiques & intelligence stratégique (Assemblée nationale, Préfecture / France 2030, L’Oréal, Puig, M2 Sorbonne Nouvelle semi-conducteurs US–Chine) + pipelines autonomes Python/OSINT (25 API officielles).\n${cfg.hook ? "Focus 2027 : " + cfg.hook + ".\n" : ""}\n— Monitor live : ${dl}\n— Portfolio & Brief Gallium/SiC : ${pf}\n\nDisponible immédiatement à Paris.\nBien cordialement,\n${p.name || ""} ${p.phone || ""} ${p.email || ""}`.trim()
      : `Hello,\n\nApplying for ${cfg.role || "Public Affairs / Strategy"} at ${cfg.company || "[Company]"}. Hybrid public affairs & strategic intelligence background (French National Assembly, Prefecture / France 2030, L’Oréal, Puig, MA on US–China semiconductors) paired with autonomous Python/OSINT pipelines (25 official APIs).\n${cfg.hook ? "2027 focus: " + cfg.hook + ".\n" : ""}\n— Live Monitor: ${dl}\n— Portfolio & Gallium/SiC Brief: ${pf}\n\nBased in Paris, unrestricted EU work authorization, available immediately.\nBest regards,\n${p.name || ""} ${p.phone || ""} ${p.email || ""}`.trim();
  }
  function renderApplyDesk() {
    const v = loadVault();
    document.getElementById("ad-qcount").textContent = v && v.portals ? v.portals.length : 0;
    document.querySelectorAll(".ad-tab").forEach((b) => b.classList.toggle("active", b.dataset.adtab === adTab));
    const body = document.getElementById("apply-body");
    if (!v) { body.innerHTML = `<div style="padding:26px;text-align:center;"><div style="font-size:14px;font-weight:650;color:var(--text-hi);margin-bottom:8px;">Local Vault Not Loaded</div><p style="font-size:12px;color:var(--muted);margin-bottom:14px;">Import your local JSON vault (stored strictly in this browser).</p><button class="btn btn-primary" id="ad-eimp">Import Vault (.json)</button></div>`; document.getElementById("ad-eimp").addEventListener("click", () => document.getElementById("apply-import-input").click()); return; }
    const p = v.profile || {}, f = v.files || {};
    if (adTab === "quick") {
      const files = [["CV EN Path", f.cv_en], ["CV FR Path", f.cv_fr], ["Gallium/SiC Brief", f.brief_pdf], ["Offer EN", f.offer_en], ["Offer FR", f.offer_fr]].filter(([, x]) => x);
      const fields = [["Email", p.email], ["Phone", p.phone], ["LinkedIn", p.linkedin], ["Portfolio", p.portfolio_url], ["EU Work Auth (EN)", p.work_auth_en], ["Languages (EN)", p.languages_en], ["Pitch (EN)", p.pitch_en], ["Pitch (FR)", p.pitch_fr]].filter(([, x]) => x);
      body.innerHTML = `<div class="ad-tip"><strong>Fast Upload:</strong> Copy PDF path → in Windows file picker press Ctrl+V then Enter.</div><div class="ad-grid">${files.map(([l, x], i) => `<div class="ad-card"><div class="ad-card-top"><span class="ad-lbl">${esc(l)}</span><button class="btn btn-primary btn-sm" data-cf="${i}">Copy</button></div><div class="ad-val clamp num">${esc(x)}</div></div>`).join("")}</div><div class="ad-grid">${fields.map(([l, x], i) => `<div class="ad-card"><div class="ad-card-top"><span class="ad-lbl">${esc(l)}</span><button class="btn btn-sm" data-ct="${i}">Copy</button></div><div class="ad-val clamp">${esc(x)}</div></div>`).join("")}</div>`;
      body.querySelectorAll("[data-cf]").forEach((b) => b.addEventListener("click", () => copyTxt(files[b.dataset.cf][1], "Path copied")));
      body.querySelectorAll("[data-ct]").forEach((b) => b.addEventListener("click", () => copyTxt(fields[b.dataset.ct][1], "Copied")));
      return;
    }
    if (adTab === "cover") {
      body.innerHTML = `<div class="ad-grid"><input class="search-in" id="adc-c" value="${esc(adCover.company)}" placeholder="Company"><input class="search-in" id="adc-r" value="${esc(adCover.role)}" placeholder="Role"><select class="sel" id="adc-l"><option value="EN" ${adCover.lang === "EN" ? "selected" : ""}>EN</option><option value="FR" ${adCover.lang === "FR" ? "selected" : ""}>FR</option></select><input class="search-in" id="adc-h" value="${esc(adCover.hook)}" placeholder="2027 hook"></div><textarea class="ad-area" id="adc-o">${esc(makeCover(adCover, p))}</textarea><button class="btn btn-primary" id="adc-cp" style="margin-top:8px;">Copy Cover Note</button>`;
      const r = () => { document.getElementById("adc-o").value = makeCover(adCover, p); };
      ["adc-c", "adc-r", "adc-h"].forEach((id, idx) => document.getElementById(id).addEventListener("input", (e) => { adCover[["company", "role", "hook"][idx]] = e.target.value; r(); }));
      document.getElementById("adc-l").addEventListener("change", (e) => { adCover.lang = e.target.value; r(); });
      document.getElementById("adc-cp").addEventListener("click", () => copyTxt(document.getElementById("adc-o").value, "Cover copied"));
      return;
    }
    const portals = (v.portals || []).filter((x) => adStatusFilter === "ALL" || x.status === adStatusFilter);
    body.innerHTML = `<div style="display:flex;gap:5px;flex-wrap:wrap;margin-bottom:10px;">${["ALL", "To Apply", "Applied", "Interview"].map((st) => `<button class="chip ${adStatusFilter === st ? "active" : ""}" data-ast="${st}">${st}</button>`).join("")}</div>` + portals.map((it) => `<div class="ad-qrow"><div class="ad-qhead"><div><strong style="color:var(--text-hi);">${esc(it.company)}</strong> · <span style="color:var(--muted);">${esc(it.role)}</span></div><select class="sel" data-qs="${esc(it.id)}" style="height:24px;font-size:10.5px;">${["To Apply", "Applied", "Follow-up", "Interview", "Passed"].map((st) => `<option ${it.status === st ? "selected" : ""}>${st}</option>`).join("")}</select></div><div class="ad-qactions"><a class="btn btn-primary btn-sm" href="${esc(it.portal_url)}" target="_blank" rel="noopener">Open Portal ↗</a><button class="btn btn-sm" data-qc="${esc(it.id)}">Copy Cover</button><button class="btn btn-sm" data-qcv="${esc(it.id)}">Copy CV (${esc(it.lang)})</button>${it.teardown_path ? `<button class="btn btn-sm" data-qtd="${esc(it.id)}">Copy Teardown</button>` : ""}</div></div>`).join("");
    body.querySelectorAll("[data-ast]").forEach((b) => b.addEventListener("click", () => { adStatusFilter = b.dataset.ast; renderApplyDesk(); }));
    body.querySelectorAll("[data-qs]").forEach((sel) => sel.addEventListener("change", (e) => { const it = v.portals.find((x) => x.id === sel.dataset.qs); if (it) { it.status = e.target.value; saveVault(v); toast("Updated"); } }));
    body.querySelectorAll("[data-qc]").forEach((b) => b.addEventListener("click", () => { const it = v.portals.find((x) => x.id === b.dataset.qc); if (it) copyTxt(makeCover(it, p), "Cover copied"); }));
    body.querySelectorAll("[data-qcv]").forEach((b) => b.addEventListener("click", () => { const it = v.portals.find((x) => x.id === b.dataset.qcv); if (it) copyTxt(it.lang === "FR" ? f.cv_fr : f.cv_en, "CV path copied"); }));
    body.querySelectorAll("[data-qtd]").forEach((b) => b.addEventListener("click", () => { const it = v.portals.find((x) => x.id === b.dataset.qtd); if (it) copyTxt(it.teardown_path, "Teardown path copied"); }));
  }

  // WIRE GLOBAL EVENTS
  document.getElementById("mob-menu-btn").addEventListener("click", () => document.getElementById("sidebar").classList.toggle("mob-open"));
  document.getElementById("brand-reset").addEventListener("click", () => {
    const now = Date.now(); logoClicks = logoClicks.filter((ts) => now - ts < 2000); logoClicks.push(now);
    if (logoClicks.length >= 5) { logoClicks = []; document.getElementById("apply-overlay").classList.add("open"); renderApplyDesk(); }
  });
  document.querySelectorAll(".lang-btn").forEach((b) => b.addEventListener("click", () => { lang = b.dataset.lang; localStorage.setItem(LANG_KEY, lang); renderTopBar(); renderSidebar(); renderMain(); }));
  document.getElementById("open-sources").addEventListener("click", renderSourcesModal);
  document.getElementById("src-close").addEventListener("click", () => document.getElementById("src-overlay").classList.remove("open"));
  document.getElementById("sl-close").addEventListener("click", () => document.getElementById("sl-overlay").classList.remove("open"));
  document.getElementById("sl-export-btn").addEventListener("click", () => exportCsv(Object.keys(shortlist).map((id) => SIGNALS.find((x) => x.id === id)).filter(Boolean), "shortlist.csv"));
  const expMenu = document.getElementById("exp-menu");
  document.getElementById("exp-toggle").addEventListener("click", (e) => { e.stopPropagation(); expMenu.classList.toggle("open"); });
  document.addEventListener("click", () => expMenu.classList.remove("open"));
  document.getElementById("exp-csv").addEventListener("click", () => exportCsv(getFiltered(), `eurostrat_${activeView}.csv`));
  document.getElementById("exp-full-csv").addEventListener("click", () => exportCsv(SIGNALS, "eurostrat_full_db.csv"));
  document.getElementById("exp-full-json").addEventListener("click", () => download("eurostrat_full_db.json", JSON.stringify(SIGNALS, null, 2), "application/json"));
  document.getElementById("exp-sl-csv").addEventListener("click", () => exportCsv(Object.keys(shortlist).map((id) => SIGNALS.find((x) => x.id === id)).filter(Boolean), "shortlist.csv"));
  document.getElementById("exp-memo").addEventListener("click", openMemoBuilder);
  document.getElementById("sel-build-memo").addEventListener("click", openMemoBuilder);
  document.getElementById("sel-clear").addEventListener("click", () => { memoSel.clear(); renderTopBar(); renderSidebar(); renderMain(); });
  document.getElementById("cmd-open").addEventListener("click", () => { document.getElementById("cmd-overlay").classList.add("open"); document.getElementById("cmd-in").value = ""; renderCmd(); document.getElementById("cmd-in").focus(); });
  document.getElementById("cmd-in").addEventListener("input", renderCmd);
  ["sl-overlay", "src-overlay", "memo-overlay", "cmd-overlay", "apply-overlay"].forEach((id) => document.getElementById(id).addEventListener("click", (e) => { if (e.target.id === id) e.target.classList.remove("open"); }));
  document.getElementById("apply-close").addEventListener("click", () => document.getElementById("apply-overlay").classList.remove("open"));
  document.querySelectorAll(".ad-tab").forEach((b) => b.addEventListener("click", () => { adTab = b.dataset.adtab; renderApplyDesk(); }));
  document.getElementById("apply-import-btn").addEventListener("click", () => document.getElementById("apply-import-input").click());
  document.getElementById("apply-import-input").addEventListener("change", (e) => { const file = e.target.files && e.target.files[0]; if (!file) return; const r = new FileReader(); r.onload = () => { try { saveVault(JSON.parse(String(r.result || "{}"))); renderApplyDesk(); toast("Vault imported"); } catch (_) { toast("Invalid JSON"); } }; r.readAsText(file, "utf-8"); e.target.value = ""; });
  document.getElementById("apply-export-btn").addEventListener("click", () => { const v = loadVault(); if (v) download("apply_vault_backup.json", JSON.stringify(v, null, 2), "application/json"); });
  document.getElementById("apply-csv-btn").addEventListener("click", () => { const v = loadVault(); if (v && v.portals) exportCsv(v.portals.map((r) => ({ id: r.id, source_label: r.lang, notice_kind: r.status, country: "", sector: r.track, value_display: "", procedure_type: r.role, winner: "", published_date: r.applied_date, deadline: r.followup_date, buyer: r.company, title: r.notes, url: r.portal_url })), "portal_queue.csv"); });

  document.addEventListener("keydown", (e) => {
    if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") { e.preventDefault(); document.getElementById("cmd-overlay").classList.toggle("open"); renderCmd(); document.getElementById("cmd-in").focus(); }
    else if ((e.ctrlKey || e.metaKey) && e.shiftKey && e.key.toLowerCase() === "a") { e.preventDefault(); const ov = document.getElementById("apply-overlay"); ov.classList.toggle("open"); if (ov.classList.contains("open")) renderApplyDesk(); }
    else if (e.key === "Escape") { document.querySelectorAll(".overlay.open").forEach((o) => o.classList.remove("open")); expMenu.classList.remove("open"); }
  });

  // URL Deep Links
  const qp = new URLSearchParams(window.location.search);
  if (qp.get("lang") === "en" || qp.get("lang") === "fr") lang = qp.get("lang");
  const reqView = qp.get("view") || qp.get("tab");
  if (["procurement", "awards", "regulatory", "entities", "graph", "matrix", "database", "all"].includes(reqView)) activeView = reqView;
  if (qp.get("q")) filters.q = qp.get("q");
  if (qp.get("sovereign") === "1") filters.sovOnly = true;
  if (qp.get("open") === "1") filters.openOnly = true;
  if (qp.get("sector")) {
    const m = ALL_SECTORS.find((s) => s.toLowerCase().includes(qp.get("sector").toLowerCase()));
    if (m) filters.sector = m;
  }
  switchView(activeView, true);
  if (qp.get("apply") === "1") { document.getElementById("apply-overlay").classList.add("open"); renderApplyDesk(); }
})();
</script>
</body>
</html>
"""


def build_site() -> None:
    DOCS_DIR.mkdir(parents=True, exist_ok=True)
    signals = json.loads((DATA_DIR / "signals_live.json").read_text(encoding="utf-8"))
    stats = json.loads((DATA_DIR / "stats.json").read_text(encoding="utf-8"))
    orgs_path = DATA_DIR / "organizations.json"
    organizations = json.loads(orgs_path.read_text(encoding="utf-8")) if orgs_path.exists() else stats.get("organizations", [])
    editorial_path = DATA_DIR / "editorial_note.json"
    editorial = json.loads(editorial_path.read_text(encoding="utf-8")) if editorial_path.exists() else None

    data_payload = {
        "signals": signals,
        "stats": stats,
        "editorial": editorial,
        "organizations": organizations,
        "run_logs": stats.get("run_logs", []),
        "db_stats": stats.get("db_stats", {}),
    }
    data_js = "window.SIGNAL_RADAR_DATA = " + json.dumps(data_payload, ensure_ascii=False) + ";\n"
    (DOCS_DIR / "data.js").write_text(data_js, encoding="utf-8")
    (DOCS_DIR / "index.html").write_text(HTML_TEMPLATE, encoding="utf-8")
    print(
        f"Built v6.0 EuroStrat Intelligence Monitor -> {DOCS_DIR / 'index.html'} "
        f"({len(signals)} signals, {len(organizations)} DINUM orgs, {len(data_js):,} bytes data.js)"
    )


if __name__ == "__main__":
    build_site()
