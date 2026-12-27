"""Build v4.0 EU-FR Defense & Tech Monitor (Surgical Dark Interface — Helsing / Linear DNA).

Zero gimmicks (no F1-F5 function keys, no ticker marquee, no arbitrary % fit score, no fake SVG map).
Full instant EN / FR interface toggle, strictly 3 business workspaces:
1. Procurement & Grants (BOAMP FR, TED EU, EC SEDIA EDF/Digital/Horizon)
2. Contract Awards (BOAMP & TED winner intelligence)
3. Regulatory & Export (U.S. BIS Federal Register, EUR-Lex Official Journal, 2027 milestones, institutional data)

Reads:
- data/signals_live.json
- data/stats.json

Writes:
- docs/data.js  (zero external CDN, works via http:// and file://)
- docs/index.html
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
<title>EU–FR Defense &amp; Tech Monitor</title>
<style>
  :root {
    --bg: #090B10;
    --surface: #0F131A;
    --elevated: #141923;
    --hover: #19202D;
    --border: #1F2633;
    --border-hi: #2D3748;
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
  }

  * { box-sizing: border-box; margin: 0; padding: 0; }
  html, body {
    height: 100%;
    background: var(--bg);
    color: var(--text);
    font-family: var(--sans);
    font-size: 13.5px;
    line-height: 1.45;
    -webkit-font-smoothing: antialiased;
  }
  .num { font-family: var(--mono); font-variant-numeric: tabular-nums; }
  button, select, input, textarea { font-family: inherit; color: inherit; }

  .shell {
    display: flex;
    flex-direction: column;
    min-height: 100vh;
  }

  /* HEADER (54px) */
  .topbar {
    position: sticky;
    top: 0;
    z-index: 50;
    height: 54px;
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 16px;
    padding: 0 20px;
    background: rgba(9, 11, 16, 0.94);
    backdrop-filter: blur(8px);
    border-bottom: 1px solid var(--border);
  }
  .brand {
    display: flex;
    align-items: center;
    gap: 10px;
    cursor: pointer;
    flex-shrink: 0;
  }
  .brand-title {
    font-size: 13.5px;
    font-weight: 650;
    letter-spacing: -0.015em;
    color: var(--text-hi);
    white-space: nowrap;
  }
  .nav-tabs {
    display: flex;
    align-items: stretch;
    height: 100%;
    gap: 4px;
    overflow-x: auto;
  }
  .nav-tab {
    display: inline-flex;
    align-items: center;
    gap: 8px;
    padding: 0 14px;
    background: transparent;
    border: none;
    border-bottom: 2px solid transparent;
    color: var(--muted);
    font-size: 13px;
    font-weight: 500;
    cursor: pointer;
    white-space: nowrap;
    transition: color 0.14s, border-color 0.14s;
  }
  .nav-tab:hover { color: var(--text-hi); }
  .nav-tab.active {
    color: var(--text-hi);
    border-bottom-color: var(--accent);
    font-weight: 600;
  }
  .nav-cnt {
    font-family: var(--mono);
    font-size: 11px;
    color: var(--muted);
    background: var(--elevated);
    border: 1px solid var(--border);
    padding: 0 6px;
    border-radius: 99px;
    line-height: 18px;
  }
  .nav-tab.active .nav-cnt {
    background: var(--accent-soft);
    border-color: rgba(59, 130, 246, 0.35);
    color: var(--accent-hi);
  }

  .top-right {
    display: flex;
    align-items: center;
    gap: 8px;
    flex-shrink: 0;
  }
  .btn {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    gap: 6px;
    height: 30px;
    padding: 0 11px;
    border-radius: 6px;
    font-size: 12px;
    font-weight: 500;
    cursor: pointer;
    border: 1px solid var(--border-hi);
    background: var(--elevated);
    color: var(--text-hi);
    text-decoration: none;
    white-space: nowrap;
    transition: border-color 0.12s, background 0.12s;
  }
  .btn:hover { background: var(--hover); border-color: #3E4C63; }
  .btn-primary {
    background: var(--accent);
    border-color: var(--accent);
    color: #FFFFFF;
    font-weight: 600;
  }
  .btn-primary:hover { background: #2563EB; border-color: #2563EB; }
  .btn-subtle {
    background: transparent;
    border-color: var(--border);
    color: var(--muted);
  }
  .btn-subtle:hover { color: var(--text-hi); border-color: var(--border-hi); background: var(--elevated); }
  .btn-sm { height: 26px; padding: 0 9px; font-size: 11.5px; }

  .lang-seg {
    display: inline-flex;
    border: 1px solid var(--border-hi);
    border-radius: 6px;
    overflow: hidden;
    background: var(--surface);
  }
  .lang-btn {
    height: 28px;
    padding: 0 8px;
    border: none;
    background: transparent;
    color: var(--muted);
    font-family: var(--mono);
    font-size: 10.5px;
    font-weight: 600;
    cursor: pointer;
  }
  .lang-btn.active {
    background: var(--elevated);
    color: var(--text-hi);
  }

  .status-pill {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    height: 30px;
    padding: 0 10px;
    border-radius: 6px;
    background: var(--ok-soft);
    border: 1px solid rgba(16, 185, 129, 0.3);
    color: #34D399;
    font-family: var(--mono);
    font-size: 11px;
    font-weight: 600;
    cursor: pointer;
    white-space: nowrap;
  }
  .status-dot { width: 6px; height: 6px; border-radius: 50%; background: var(--ok); }
  .status-pill.degraded {
    background: var(--warn-soft);
    border-color: rgba(217, 119, 6, 0.35);
    color: #FBBF24;
  }
  .status-pill.degraded .status-dot { background: var(--warn); }

  .badge-count {
    font-family: var(--mono);
    font-size: 10px;
    background: var(--accent-soft);
    color: var(--accent-hi);
    padding: 0 5px;
    border-radius: 99px;
    font-weight: 700;
  }

  .exp-wrap { position: relative; }
  .exp-menu {
    position: absolute;
    right: 0; top: 36px;
    min-width: 245px;
    background: var(--elevated);
    border: 1px solid var(--border-hi);
    border-radius: 8px;
    box-shadow: 0 18px 40px rgba(0, 0, 0, 0.65);
    display: none;
    flex-direction: column;
    padding: 5px;
    z-index: 90;
  }
  .exp-menu.open { display: flex; }
  .exp-menu button {
    background: transparent;
    border: none;
    text-align: left;
    padding: 8px 10px;
    font-size: 12px;
    color: var(--text);
    border-radius: 5px;
    cursor: pointer;
  }
  .exp-menu button:hover { background: var(--hover); color: var(--text-hi); }

  /* 1-LINE TELEMETRY STRIP (34px) */
  .telemetry {
    height: 34px;
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 16px;
    padding: 0 20px;
    background: var(--surface);
    border-bottom: 1px solid var(--border);
    font-size: 11.5px;
    color: var(--muted);
    overflow-x: auto;
  }
  .tel-group { display: flex; align-items: center; gap: 14px; white-space: nowrap; }
  .tel-item strong { color: var(--text-hi); font-family: var(--mono); font-weight: 600; }
  .tel-sep { color: var(--border-hi); }
  .search-trigger {
    display: inline-flex;
    align-items: center;
    gap: 8px;
    height: 24px;
    padding: 0 8px;
    border-radius: 4px;
    border: 1px solid var(--border);
    background: var(--bg);
    color: var(--muted);
    font-size: 11px;
    cursor: pointer;
  }
  .search-trigger:hover { border-color: var(--border-hi); color: var(--text-hi); }
  .kbd {
    font-family: var(--mono);
    font-size: 9.5px;
    padding: 0 4px;
    border: 1px solid var(--border-hi);
    border-radius: 3px;
    color: var(--dim);
  }

  /* ANALYST TAKE STRIP */
  .analyst-strip {
    display: flex;
    align-items: flex-start;
    justify-content: space-between;
    gap: 14px;
    padding: 9px 20px;
    background: linear-gradient(90deg, rgba(59, 130, 246, 0.08), var(--bg) 55%);
    border-bottom: 1px solid var(--border);
    border-left: 3px solid var(--accent);
    font-size: 12px;
    line-height: 1.45;
  }
  .analyst-strip.hidden { display: none; }
  .analyst-k {
    font-family: var(--mono);
    font-size: 10px;
    font-weight: 600;
    color: var(--accent-hi);
    text-transform: uppercase;
    letter-spacing: 0.05em;
    white-space: nowrap;
    margin-bottom: 2px;
  }
  .analyst-txt { color: var(--text); max-width: 1180px; }
  .p-sov { background: rgba(59, 130, 246, 0.14); color: #93C5FD; border: 1px solid rgba(59, 130, 246, 0.35); font-size: 9.5px; }

  /* CONTEXTUAL INSIGHTS STRIP */
  .insights-wrap {
    background: #0C0F16;
    border-bottom: 1px solid var(--border);
    padding: 9px 20px;
  }
  .insights-wrap.collapsed { display: none; }
  .insights-grid {
    display: grid;
    grid-template-columns: repeat(3, 1fr);
    gap: 10px;
  }
  .ins-card {
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 7px;
    padding: 8px 11px;
  }
  .ins-title {
    font-size: 10.5px;
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: 0.06em;
    color: var(--muted);
    margin-bottom: 9px;
    display: flex;
    justify-content: space-between;
    align-items: center;
  }
  .bar-row {
    display: grid;
    grid-template-columns: 1fr auto;
    align-items: center;
    gap: 8px;
    padding: 3px 4px;
    margin: 0 -4px;
    border-radius: 4px;
    cursor: pointer;
    font-size: 11.5px;
  }
  .bar-row:hover { background: var(--hover); }
  .bar-lbl { color: var(--text); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .bar-val { font-family: var(--mono); font-size: 11px; color: var(--text-hi); font-weight: 600; }
  .bar-track {
    grid-column: 1 / -1;
    height: 3px;
    background: var(--elevated);
    border-radius: 2px;
    overflow: hidden;
    margin-top: 2px;
    margin-bottom: 3px;
  }
  .bar-fill { height: 100%; background: var(--accent); border-radius: 2px; }
  .bar-fill.ok { background: var(--ok); }
  .bar-fill.warn { background: var(--warn); }
  .bar-fill.alert { background: var(--alert); }
  .bar-fill.teal { background: var(--teal); }

  /* 2027 MILESTONES STRIP (Tab 3) */
  .ms-grid {
    display: grid;
    grid-template-columns: repeat(5, 1fr);
    gap: 10px;
    margin-bottom: 10px;
  }
  .ms-card {
    display: flex;
    flex-direction: column;
    gap: 4px;
    background: var(--surface);
    border: 1px solid var(--border);
    border-top: 2px solid var(--violet);
    border-radius: 7px;
    padding: 10px 11px;
    text-decoration: none;
    transition: border-color 0.12s, background 0.12s;
  }
  .ms-card:hover { background: var(--elevated); border-color: var(--accent); }
  .ms-top { display: flex; justify-content: space-between; align-items: center; gap: 6px; }
  .ms-date { font-family: var(--mono); font-size: 10.5px; font-weight: 600; color: #C4B5FD; }
  .ms-tag {
    font-family: var(--mono);
    font-size: 9px;
    font-weight: 600;
    padding: 1px 5px;
    border-radius: 3px;
    background: var(--violet-soft);
    color: #C4B5FD;
  }
  .ms-title { font-size: 12px; font-weight: 600; color: var(--text-hi); line-height: 1.3; }
  .ms-detail { font-size: 10.5px; color: var(--muted); line-height: 1.3; }

  .entity-strip {
    display: flex;
    align-items: center;
    gap: 6px;
    flex-wrap: wrap;
    padding-top: 6px;
  }
  .ent-chip {
    display: inline-flex;
    align-items: center;
    gap: 5px;
    padding: 3px 8px;
    border-radius: 4px;
    border: 1px solid var(--border);
    background: var(--surface);
    color: var(--text);
    font-family: var(--mono);
    font-size: 10.5px;
    cursor: pointer;
  }
  .ent-chip:hover { border-color: var(--accent); color: var(--text-hi); }
  .ent-chip span { color: var(--accent-hi); }

  /* MAIN SPLIT WORKSPACE — STICKY DESKTOP DOSSIER */
  .workspace {
    flex: 1;
    display: grid;
    grid-template-columns: 1fr 440px;
    align-items: start;
    overflow: visible;
  }
  .list-pane {
    display: flex;
    flex-direction: column;
    min-width: 0;
    border-right: 1px solid var(--border);
    background: var(--bg);
  }
  .list-footer {
    padding: 14px 20px;
    border-top: 1px solid var(--border);
    background: var(--surface);
    font-size: 11.5px;
    color: var(--muted);
    display: flex;
    justify-content: space-between;
    flex-wrap: wrap;
    gap: 8px;
  }
  .list-footer a { color: var(--accent-hi); text-decoration: none; }
  .list-footer a:hover { text-decoration: underline; }
  .rows-scroll { overflow: visible; }
  .filter-bar {
    padding: 11px 20px;
    background: var(--surface);
    border-bottom: 1px solid var(--border);
    display: flex;
    flex-direction: column;
    gap: 8px;
  }
  .f-row { display: flex; align-items: center; gap: 7px; flex-wrap: wrap; }
  .search-in {
    flex: 1 1 240px;
    height: 32px;
    background: var(--bg);
    border: 1px solid var(--border-hi);
    border-radius: 6px;
    padding: 0 11px;
    font-size: 12.5px;
    color: var(--text-hi);
    outline: none;
  }
  .search-in:focus { border-color: var(--accent); }
  .sel {
    height: 32px;
    background: var(--bg);
    border: 1px solid var(--border-hi);
    border-radius: 6px;
    padding: 0 9px;
    font-size: 12px;
    color: var(--text-hi);
    outline: none;
    cursor: pointer;
  }
  .sel:focus { border-color: var(--accent); }
  .chip {
    padding: 4px 9px;
    border-radius: 5px;
    border: 1px solid var(--border);
    background: var(--bg);
    color: var(--muted);
    font-size: 11.5px;
    font-weight: 500;
    cursor: pointer;
    transition: all 0.12s;
  }
  .chip:hover { color: var(--text-hi); border-color: var(--border-hi); }
  .chip.active {
    background: var(--accent-soft);
    border-color: rgba(59, 130, 246, 0.45);
    color: var(--accent-hi);
    font-weight: 600;
  }

  .rows-scroll { flex: 1; overflow-y: auto; min-height: 0; }
  .sig-row {
    display: grid;
    grid-template-columns: 30px 1fr auto;
    gap: 12px;
    align-items: start;
    padding: 13px 20px;
    border-bottom: 1px solid #161C27;
    cursor: pointer;
    transition: background 0.1s;
  }
  .sig-row:hover { background: var(--surface); }
  .sig-row.selected {
    background: rgba(59, 130, 246, 0.08);
    box-shadow: inset 2.5px 0 0 var(--accent);
  }
  .star-btn {
    background: transparent;
    border: none;
    font-size: 15px;
    color: var(--dim);
    cursor: pointer;
    padding-top: 1px;
  }
  .star-btn:hover { color: var(--accent-hi); }
  .star-btn.on { color: var(--accent-hi); }
  .sig-title {
    font-size: 13.5px;
    font-weight: 550;
    color: var(--text-hi);
    line-height: 1.38;
    display: -webkit-box;
    -webkit-line-clamp: 2;
    -webkit-box-orient: vertical;
    overflow: hidden;
  }
  .sig-sub {
    display: flex;
    align-items: center;
    gap: 6px;
    flex-wrap: wrap;
    margin-top: 5px;
    font-size: 11.5px;
    color: var(--muted);
  }
  .sig-winner {
    font-size: 11.5px;
    color: #2DD4BF;
    font-weight: 550;
    margin-top: 4px;
  }
  .sig-right {
    display: flex;
    flex-direction: column;
    align-items: flex-end;
    gap: 5px;
    min-width: 118px;
    text-align: right;
  }

  /* PILLS */
  .pill {
    display: inline-flex;
    align-items: center;
    padding: 1.5px 6.5px;
    border-radius: 4px;
    font-family: var(--mono);
    font-size: 10px;
    font-weight: 600;
    white-space: nowrap;
    letter-spacing: 0.01em;
  }
  .p-val { background: var(--ok-soft); color: #34D399; border: 1px solid rgba(16, 185, 129, 0.3); }
  .p-open { background: var(--ok-soft); color: #34D399; }
  .p-warn { background: var(--warn-soft); color: #FBBF24; }
  .p-alert { background: var(--alert-soft); color: #F87171; }
  .p-src { background: var(--elevated); color: var(--text); border: 1px solid var(--border-hi); }
  .p-award { background: var(--teal-soft); color: #2DD4BF; border: 1px solid rgba(20, 184, 166, 0.32); }
  .p-grant { background: var(--accent-soft); color: var(--accent-hi); border: 1px solid rgba(59, 130, 246, 0.35); }
  .p-bis { background: var(--alert-soft); color: #FCA5A5; border: 1px solid rgba(239, 68, 68, 0.35); }
  .p-reg { background: var(--violet-soft); color: #C4B5FD; border: 1px solid rgba(139, 92, 246, 0.35); }
  .p-ent { background: #161D2B; color: #93C5FD; border: 1px solid #26344B; font-size: 9.5px; }

  /* RIGHT FACTUAL DOSSIER */
  .dossier {
    position: sticky;
    top: 54px;
    height: calc(100vh - 54px);
    display: flex;
    flex-direction: column;
    min-height: 0;
    background: var(--surface);
  }
  .mob-back-btn {
    display: none;
    background: transparent;
    border: 1px solid currentColor;
    border-radius: 4px;
    color: inherit;
    font-family: var(--mono);
    font-size: 10px;
    font-weight: 600;
    padding: 2px 7px;
    cursor: pointer;
    margin-right: 8px;
  }
  .dos-banner {
    padding: 10px 18px;
    font-family: var(--mono);
    font-size: 10.5px;
    font-weight: 600;
    letter-spacing: 0.04em;
    display: flex;
    justify-content: space-between;
    align-items: center;
    border-bottom: 1px solid var(--border);
  }
  .dos-banner.open { background: var(--ok-soft); color: #34D399; }
  .dos-banner.urgent { background: var(--alert-soft); color: #F87171; }
  .dos-banner.warn { background: var(--warn-soft); color: #FBBF24; }
  .dos-banner.award { background: var(--teal-soft); color: #2DD4BF; }
  .dos-banner.reg { background: var(--violet-soft); color: #C4B5FD; }
  .dos-banner.bis { background: var(--alert-soft); color: #FCA5A5; }
  .dos-banner.info { background: var(--elevated); color: var(--muted); }
  .dos-body { flex: 1; overflow-y: auto; padding: 18px; }
  .dos-title {
    font-size: 16px;
    font-weight: 650;
    color: var(--text-hi);
    line-height: 1.38;
    margin: 10px 0 14px;
    letter-spacing: -0.01em;
  }
  .winner-box {
    background: rgba(20, 184, 166, 0.09);
    border: 1px solid rgba(20, 184, 166, 0.35);
    border-radius: 7px;
    padding: 10px 12px;
    margin-bottom: 14px;
  }
  .winner-k { font-family: var(--mono); font-size: 9.5px; text-transform: uppercase; letter-spacing: 0.06em; color: #2DD4BF; margin-bottom: 2px; }
  .winner-v { font-size: 13.5px; font-weight: 650; color: var(--text-hi); }

  .fact-grid {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 8px;
    margin-bottom: 14px;
  }
  .fact {
    background: var(--elevated);
    border: 1px solid var(--border);
    border-radius: 6px;
    padding: 8px 10px;
  }
  .fact-k { font-family: var(--mono); font-size: 9px; text-transform: uppercase; color: var(--muted); letter-spacing: 0.05em; }
  .fact-v { font-size: 12px; font-weight: 550; color: var(--text-hi); margin-top: 2px; word-break: break-word; }

  .dos-sec {
    background: var(--elevated);
    border: 1px solid var(--border);
    border-radius: 7px;
    padding: 11px 12px;
    margin-bottom: 12px;
  }
  .dos-sec-k {
    font-family: var(--mono);
    font-size: 9.5px;
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: 0.06em;
    color: var(--muted);
    margin-bottom: 7px;
  }
  .notes-area {
    width: 100%;
    min-height: 68px;
    background: var(--bg);
    border: 1px solid var(--border-hi);
    border-radius: 6px;
    padding: 8px 10px;
    font-size: 12px;
    color: var(--text-hi);
    resize: vertical;
    margin-top: 8px;
    outline: none;
  }
  .notes-area:focus { border-color: var(--accent); }
  .dos-foot {
    padding: 12px 18px;
    background: var(--bg);
    border-top: 1px solid var(--border);
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 8px;
  }

  /* DRAWER & MODALS */
  .overlay {
    position: fixed;
    inset: 0;
    background: rgba(3, 5, 9, 0.76);
    display: none;
    z-index: 150;
  }
  .overlay.open { display: flex; }
  .drawer-wrap { justify-content: flex-end; }
  .drawer {
    width: min(620px, 95vw);
    height: 100%;
    background: var(--surface);
    border-left: 1px solid var(--border-hi);
    display: flex;
    flex-direction: column;
    box-shadow: -24px 0 60px rgba(0, 0, 0, 0.65);
  }
  .modal-wrap { align-items: center; justify-content: center; padding: 20px; }
  .modal-box {
    width: min(820px, 95vw);
    max-height: 88vh;
    background: var(--surface);
    border: 1px solid var(--border-hi);
    border-radius: 10px;
    display: flex;
    flex-direction: column;
    overflow: hidden;
    box-shadow: 0 28px 70px rgba(0, 0, 0, 0.75);
  }
  .modal-hd {
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 14px 18px;
    border-bottom: 1px solid var(--border);
    background: var(--elevated);
  }
  .modal-hd h2 { font-size: 15px; font-weight: 650; color: var(--text-hi); }
  .modal-bd { flex: 1; overflow-y: auto; padding: 16px 18px; }
  .tbl { width: 100%; border-collapse: collapse; text-align: left; font-size: 12px; }
  .tbl th {
    padding: 8px 10px;
    font-family: var(--mono);
    font-size: 10px;
    text-transform: uppercase;
    letter-spacing: 0.05em;
    color: var(--muted);
    border-bottom: 1px solid var(--border);
  }
  .tbl td { padding: 9px 10px; border-bottom: 1px solid #18202D; vertical-align: middle; }

  .sl-item {
    border: 1px solid var(--border);
    background: var(--elevated);
    border-radius: 7px;
    padding: 11px 12px;
    margin-bottom: 9px;
  }
  .sl-top { display: flex; justify-content: space-between; gap: 10px; align-items: start; }
  .sl-title { font-size: 12.5px; font-weight: 600; color: var(--text-hi); line-height: 1.35; cursor: pointer; }
  .sl-title:hover { color: var(--accent-hi); }
  .sl-meta { display: flex; gap: 6px; flex-wrap: wrap; align-items: center; margin-top: 6px; font-size: 11px; color: var(--muted); }

  /* COMMAND SEARCH */
  .cmd-wrap { align-items: flex-start; justify-content: center; padding-top: 12vh; }
  .cmd-box {
    width: min(620px, 92vw);
    background: var(--surface);
    border: 1px solid var(--border-hi);
    border-radius: 10px;
    overflow: hidden;
    box-shadow: 0 28px 70px rgba(0, 0, 0, 0.8);
  }
  .cmd-box input {
    width: 100%;
    padding: 14px 16px;
    background: var(--bg);
    border: none;
    border-bottom: 1px solid var(--border);
    color: var(--text-hi);
    font-size: 14px;
    outline: none;
  }
  .cmd-list { max-height: 360px; overflow-y: auto; padding: 6px; }
  .cmd-item {
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 12px;
    padding: 9px 11px;
    border-radius: 6px;
    cursor: pointer;
    font-size: 12.5px;
    color: var(--text);
  }
  .cmd-item:hover { background: var(--hover); color: var(--text-hi); }
  .cmd-cat { font-family: var(--mono); font-size: 10px; color: var(--accent-hi); white-space: nowrap; }

  /* PRINTABLE EXECUTIVE BRIEF / NOTE CODIR */
  .brief-sheet {
    width: min(980px, 96vw);
    max-height: 92vh;
    overflow-y: auto;
    background: #FFFFFF;
    color: #0F172A;
    border-radius: 8px;
    padding: 28px 32px;
    box-shadow: 0 28px 70px rgba(0, 0, 0, 0.8);
  }
  .br-top {
    display: flex;
    justify-content: space-between;
    align-items: flex-start;
    gap: 16px;
    border-bottom: 2px solid #0F172A;
    padding-bottom: 12px;
    margin-bottom: 16px;
  }
  .br-kicker { font-family: var(--mono); font-size: 10px; font-weight: 700; color: #2563EB; letter-spacing: 0.08em; text-transform: uppercase; }
  .br-top h2 { font-size: 20px; font-weight: 700; color: #0F172A; margin: 2px 0; }
  .br-sub { font-size: 11.5px; color: #475569; }
  .br-kpis { display: grid; grid-template-columns: repeat(4, 1fr); gap: 10px; margin-bottom: 18px; }
  .br-kpi { background: #F8FAFC; border: 1px solid #E2E8F0; border-top: 2px solid #0F172A; padding: 9px 11px; border-radius: 4px; }
  .br-kpi .bk { font-size: 9.5px; text-transform: uppercase; color: #64748B; font-weight: 600; }
  .br-kpi .bv { font-family: var(--mono); font-size: 17px; font-weight: 700; color: #0F172A; margin-top: 2px; }
  .br-sec-title { font-size: 12px; font-weight: 700; text-transform: uppercase; letter-spacing: 0.05em; color: #0F172A; margin: 16px 0 6px; padding-bottom: 3px; border-bottom: 1px solid #CBD5E1; }
  .br-tbl { width: 100%; border-collapse: collapse; font-size: 11px; }
  .br-tbl th { background: #F1F5F9; color: #334155; padding: 6px 8px; text-align: left; font-size: 9.5px; text-transform: uppercase; border-bottom: 1px solid #CBD5E1; }
  .br-tbl td { padding: 6px 8px; border-bottom: 1px solid #E2E8F0; color: #1E293B; vertical-align: top; }
  .br-tbl td.nw { white-space: nowrap; font-family: var(--mono); }
  .br-actions { display: flex; gap: 8px; }
  .br-btn { padding: 6px 12px; border-radius: 5px; border: 1px solid #0F172A; background: #0F172A; color: #FFFFFF; font-size: 12px; font-weight: 600; cursor: pointer; }
  .br-btn.alt { background: #FFFFFF; color: #0F172A; }

  /* PRIVATE APPLY DESK (HIDDEN — Ctrl+Shift+A) */
  .ad-drawer {
    width: min(760px, 96vw);
    height: 100%;
    background: var(--surface);
    border-left: 1px solid var(--border-hi);
    display: flex;
    flex-direction: column;
    box-shadow: -28px 0 70px rgba(0, 0, 0, 0.78);
  }
  .ad-tabs {
    display: flex; gap: 4px; padding: 10px 18px 0;
    border-bottom: 1px solid var(--border); background: #0C0F16;
  }
  .ad-tab {
    padding: 8px 12px; background: transparent; border: none;
    border-bottom: 2px solid transparent; color: var(--muted);
    font-size: 12px; font-weight: 500; cursor: pointer;
  }
  .ad-tab.active { color: var(--text-hi); border-bottom-color: var(--accent); font-weight: 600; }
  .ad-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 8px; margin-bottom: 12px; }
  .ad-card {
    background: var(--elevated); border: 1px solid var(--border);
    border-radius: 6px; padding: 9px 11px; display: flex;
    flex-direction: column; gap: 4px;
  }
  .ad-card-top { display: flex; justify-content: space-between; align-items: center; gap: 8px; }
  .ad-lbl { font-family: var(--mono); font-size: 9.5px; text-transform: uppercase; letter-spacing: 0.05em; color: var(--muted); }
  .ad-val { font-size: 11.5px; color: var(--text-hi); word-break: break-all; line-height: 1.35; }
  .ad-val.clamp { display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden; }
  .ad-tip {
    background: var(--accent-soft); border: 1px solid rgba(59, 130, 246, 0.3);
    border-radius: 6px; padding: 8px 11px; font-size: 11.5px; color: #BFDBFE; margin-bottom: 12px;
  }
  .ad-qrow {
    background: var(--elevated); border: 1px solid var(--border);
    border-radius: 7px; padding: 10px 12px; margin-bottom: 8px;
  }
  .ad-qhead { display: flex; justify-content: space-between; align-items: start; gap: 10px; }
  .ad-qactions { display: flex; gap: 6px; flex-wrap: wrap; align-items: center; margin-top: 8px; }
  .ad-area {
    width: 100%; min-height: 170px; background: var(--bg);
    border: 1px solid var(--border-hi); border-radius: 6px;
    padding: 11px 12px; color: var(--text-hi); font-size: 12.5px;
    line-height: 1.5; resize: vertical; outline: none;
  }
  .ad-area:focus { border-color: var(--accent); }
  @media (max-width: 720px) { .ad-grid { grid-template-columns: 1fr; } }

  .toast {
    position: fixed; right: 20px; bottom: 20px;
    background: var(--elevated);
    border: 1px solid var(--accent);
    color: var(--text-hi);
    padding: 8px 14px;
    border-radius: 6px;
    font-size: 12px;
    font-weight: 500;
    opacity: 0; transform: translateY(8px);
    transition: all 0.16s;
    pointer-events: none; z-index: 300;
  }
  .toast.show { opacity: 1; transform: translateY(0); }

  @media print {
    body { background: #FFFFFF !important; }
    .shell, .overlay:not(#brief-overlay), .toast { display: none !important; }
    #brief-overlay { position: static; display: block !important; background: #FFFFFF; padding: 0; }
    .brief-sheet { width: 100%; max-height: none; box-shadow: none; padding: 0; }
    .br-actions { display: none !important; }
  }
  @media (max-width: 1180px) {
    .ms-grid { grid-template-columns: repeat(2, 1fr); }
    .insights-grid { grid-template-columns: 1fr; }
  }
  @media (max-width: 1024px) {
    .topbar {
      height: auto;
      padding: 8px 14px;
      flex-wrap: wrap;
      row-gap: 8px;
      gap: 8px;
    }
    .brand { order: 1; }
    .brand-title { font-size: 12.5px; }
    .top-right { order: 2; gap: 5px; }
    .top-right .btn { height: 27px; padding: 0 8px; font-size: 11px; }
    .status-pill, #open-shortlist, .exp-wrap { display: none; }
    .nav-tabs {
      order: 3;
      width: 100%;
      height: auto;
      border-top: 1px solid var(--border);
      padding-top: 4px;
      justify-content: space-between;
      gap: 2px;
    }
    .nav-tab { padding: 6px 3px; font-size: 10.5px; gap: 3px; flex: 1; justify-content: center; }
    .nav-cnt { font-size: 9px; padding: 0 3.5px; line-height: 14px; }
    .telemetry { padding: 6px 14px; height: auto; flex-wrap: wrap; gap: 6px; }
    .tel-group { gap: 8px; flex-wrap: wrap; font-size: 10.5px; }
    .search-trigger { display: none; }
    .analyst-strip { padding: 8px 14px; font-size: 11.5px; }
    .filter-bar { padding: 10px 14px; }
    .sig-row { padding: 12px 14px; grid-template-columns: 26px 1fr; gap: 8px; }
    .sig-right {
      grid-column: 2;
      flex-direction: row;
      align-items: center;
      flex-wrap: wrap;
      min-width: 0;
      text-align: left;
      margin-top: 2px;
    }
    .workspace { grid-template-columns: 1fr; }
    .list-pane { border-right: none; }
    .dossier {
      display: none;
      position: fixed;
      inset: 0;
      top: 0;
      height: 100vh;
      z-index: 140;
    }
    .dossier.mob-open { display: flex; }
    .mob-back-btn { display: inline-flex; }
    .ms-grid { grid-template-columns: 1fr; }
  }
</style>
</head>
<body>
<div class="shell">
  <!-- HEADER -->
  <header class="topbar">
    <div class="brand" id="brand-reset">
      <svg width="24" height="24" viewBox="0 0 24 24" fill="none" aria-hidden="true">
        <rect width="24" height="24" rx="5" fill="#141923" stroke="#2D3748"/>
        <path d="M5 12H19M12 5V19" stroke="#3B82F6" stroke-width="1.5" stroke-linecap="round"/>
        <circle cx="12" cy="12" r="3.2" fill="#090B10" stroke="#F3F5F8" stroke-width="1.5"/>
      </svg>
      <div class="brand-title">EU–FR Defense &amp; Tech Monitor</div>
    </div>

    <nav class="nav-tabs" aria-label="Workspaces">
      <button class="nav-tab active" data-tab="procurement"><span data-i18n="tab_procurement">Procurement &amp; Grants</span> <span class="nav-cnt" id="cnt-procurement">0</span></button>
      <button class="nav-tab" data-tab="awards"><span data-i18n="tab_awards">Contract Awards</span> <span class="nav-cnt" id="cnt-awards">0</span></button>
      <button class="nav-tab" data-tab="regulatory"><span data-i18n="tab_regulatory">Regulatory &amp; Export</span> <span class="nav-cnt" id="cnt-regulatory">0</span></button>
    </nav>

    <div class="top-right">
      <a class="btn btn-subtle" href="portfolio.html" data-i18n="nav_portfolio">Portfolio</a>
      <button class="btn" id="open-shortlist"><span data-i18n="btn_shortlist">Shortlist</span> <span class="badge-count" id="sl-badge">0</span></button>
      <div class="lang-seg" role="group" aria-label="Language">
        <button class="lang-btn active" data-lang="en">EN</button>
        <button class="lang-btn" data-lang="fr">FR</button>
      </div>
      <div class="exp-wrap">
        <button class="btn btn-primary" id="exp-toggle"><span data-i18n="btn_export">Export</span> ▾</button>
        <div class="exp-menu" id="exp-menu">
          <button id="exp-csv" data-i18n="exp_csv">Filtered view (.csv)</button>
          <button id="exp-sl-csv" data-i18n="exp_sl_csv">Shortlist (.csv)</button>
          <button id="exp-brief" data-i18n="exp_brief">Executive Brief / Print PDF</button>
        </div>
      </div>
      <button class="status-pill" id="open-sources"><span class="status-dot"></span><span id="api-status-lbl">8/8 APIs</span></button>
    </div>
  </header>

  <!-- 1-LINE TELEMETRY STRIP -->
  <div class="telemetry">
    <div class="tel-group" id="tel-metrics"></div>
    <div class="tel-group">
      <span id="tel-updated">—</span>
      <button class="btn btn-subtle btn-sm" id="toggle-insights" style="height:22px;font-size:10.5px;"></button>
      <button class="search-trigger" id="cmd-open"><span data-i18n="quick_search">Search</span> <span class="kbd">Ctrl+K</span></button>
    </div>
  </div>

  <!-- WEEKLY ANALYST TAKE (EDITABLE VIA data/editorial_note.json) -->
  <div class="analyst-strip hidden" id="analyst-strip">
    <div>
      <div class="analyst-k" id="analyst-meta"></div>
      <div class="analyst-txt" id="analyst-txt"></div>
    </div>
    <button class="btn btn-subtle btn-sm" id="analyst-dismiss" title="Hide">✕</button>
  </div>

  <!-- CONTEXTUAL INSIGHTS (PER TAB) -->
  <section class="insights-wrap" id="insights-wrap"></section>

  <!-- MASTER-DETAIL WORKSPACE -->
  <main class="workspace">
    <section class="list-pane">
      <div class="filter-bar">
        <div class="f-row">
          <input class="search-in" id="f-q" type="text" autocomplete="off">
          <select class="sel" id="f-country"></select>
          <select class="sel" id="f-source"></select>
          <select class="sel" id="f-sort"></select>
        </div>
        <div class="f-row" style="justify-content:space-between;">
          <div id="sector-chips" style="display:flex;gap:5px;flex-wrap:wrap;"></div>
          <div style="display:flex;align-items:center;gap:6px;flex-wrap:wrap;">
            <button class="chip" id="f-sov-only" data-i18n="chip_sov">Sovereign</button>
            <button class="chip" id="f-val-only" data-i18n="chip_val">€ Disclosed</button>
            <button class="chip" id="f-open-only" data-i18n="chip_open">Open Only</button>
            <button class="chip" id="f-sl-only" data-i18n="chip_sl">Shortlisted</button>
            <span class="num" style="font-size:11.5px;color:var(--muted);"><strong id="list-count" style="color:var(--text-hi);">0</strong> <span data-i18n="lbl_results">results</span></span>
            <button class="btn btn-subtle btn-sm" id="f-copy-link" data-i18n="btn_copy_link">Copy link</button>
            <button class="btn btn-subtle btn-sm" id="f-reset" data-i18n="btn_clear">Clear</button>
          </div>
        </div>
      </div>
      <div class="rows-scroll" id="list-rows"></div>
      <footer class="list-footer">
        <span id="list-footer-meta">EU–FR Defense &amp; Tech Monitor · Official public APIs · Daily refresh (07:00 CET)</span>
        <span>Allan Machado · <a href="portfolio.html" data-i18n="nav_portfolio">Portfolio</a> · <a href="https://www.linkedin.com/in/allan-m-09b7912b4" target="_blank" rel="noopener">LinkedIn ↗</a></span>
      </footer>
    </section>

    <aside class="dossier" id="dossier"></aside>
  </main>
</div>

<!-- SHORTLIST SLIDE-OVER DRAWER -->
<div class="overlay drawer-wrap" id="sl-overlay">
  <div class="drawer">
    <div class="modal-hd">
      <h2 data-i18n="sl_title">Shortlist &amp; Qualification</h2>
      <div style="display:flex;gap:7px;">
        <button class="btn btn-sm" id="sl-export-btn" data-i18n="btn_export_csv">Export CSV</button>
        <button class="btn btn-subtle btn-sm" id="sl-close">✕</button>
      </div>
    </div>
    <div style="padding:10px 18px;border-bottom:1px solid var(--border);display:flex;gap:6px;flex-wrap:wrap;" id="sl-stage-filters"></div>
    <div class="modal-bd" id="sl-body"></div>
  </div>
</div>

<!-- SOURCES & METHODOLOGY MODAL -->
<div class="overlay modal-wrap" id="src-overlay">
  <div class="modal-box">
    <div class="modal-hd">
      <h2 data-i18n="src_title">Sources, Methodology &amp; API Status</h2>
      <button class="btn btn-subtle btn-sm" id="src-close">✕</button>
    </div>
    <div class="modal-bd" id="src-body"></div>
  </div>
</div>

<!-- PRINTABLE EXECUTIVE BRIEF / NOTE CODIR -->
<div class="overlay modal-wrap" id="brief-overlay">
  <div class="brief-sheet" id="brief-sheet"></div>
</div>

<!-- CTRL+K QUICK SEARCH -->
<div class="overlay cmd-wrap" id="cmd-overlay">
  <div class="cmd-box">
    <input id="cmd-in" type="text" autocomplete="off">
    <div class="cmd-list" id="cmd-list"></div>
  </div>
</div>

<!-- PRIVATE APPLY DESK (NO VISIBLE BUTTON — Ctrl+Shift+A OR 5x LOGO CLICK) -->
<div class="overlay drawer-wrap" id="apply-overlay" aria-hidden="true">
  <div class="ad-drawer">
    <div class="modal-hd">
      <div>
        <h2 style="font-size:14.5px;">Apply Desk <span style="font-family:var(--mono);font-size:10px;color:var(--accent-hi);font-weight:500;margin-left:6px;">Local Browser Vault</span></h2>
      </div>
      <div style="display:flex;gap:6px;flex-wrap:wrap;">
        <input type="file" id="apply-import-input" accept=".json,application/json" style="display:none;">
        <button class="btn btn-sm" id="apply-import-btn">Import Vault (.json)</button>
        <button class="btn btn-subtle btn-sm" id="apply-export-btn">Export Vault</button>
        <button class="btn btn-subtle btn-sm" id="apply-csv-btn">Export CSV</button>
        <button class="btn btn-subtle btn-sm" id="apply-close">✕</button>
      </div>
    </div>
    <div class="ad-tabs">
      <button class="ad-tab active" data-adtab="quick">1. Quick Copy &amp; Files</button>
      <button class="ad-tab" data-adtab="cover">2. Cover Note Generator</button>
      <button class="ad-tab" data-adtab="queue">3. Portal Queue <span class="badge-count" id="ad-qcount">0</span></button>
    </div>
    <div class="modal-bd" id="apply-body"></div>
  </div>
</div>

<div class="toast" id="toast"></div>

<script src="data.js"></script>
<script>
(() => {
  const SIGNALS = (window.SIGNAL_RADAR_DATA && window.SIGNAL_RADAR_DATA.signals) || [];
  const STATS = (window.SIGNAL_RADAR_DATA && window.SIGNAL_RADAR_DATA.stats) || {};
  const EDITORIAL = (window.SIGNAL_RADAR_DATA && window.SIGNAL_RADAR_DATA.editorial) || null;
  const SL_KEY = "defmonitor_v4_shortlist";
  const LANG_KEY = "defmonitor_v4_lang";
  let analystDismissed = false;

  let lang = localStorage.getItem(LANG_KEY) || "en";
  if (lang !== "en" && lang !== "fr") lang = "en";
  let shortlist = JSON.parse(localStorage.getItem(SL_KEY) || "{}");
  let activeTab = "procurement";
  let showInsights = window.innerWidth > 960;
  let slStageFilter = "ALL";
  let selectedId = null;

  const filters = {
    q: "",
    sector: "ALL",
    country: "ALL",
    source: "ALL",
    horizon: "ALL",
    sovOnly: false,
    valOnly: false,
    openOnly: false,
    slOnly: false,
    sort: "priority",
  };

  const I18N = {
    en: {
      tab_procurement: "Procurement & Grants",
      tab_awards: "Contract Awards",
      tab_regulatory: "Regulatory & Export",
      btn_shortlist: "Shortlist",
      btn_export: "Export",
      btn_export_csv: "Export CSV",
      exp_csv: "Filtered view (.csv)",
      exp_sl_csv: "Shortlist (.csv)",
      exp_brief: "Executive Brief (Print / PDF)",
      quick_search: "Search",
      hide_insights: "Hide insights",
      show_insights: "Show insights",
      updated: "Updated",
      tel_open: "open calls",
      tel_disclosed: "disclosed",
      tel_awards: "awards",
      tel_reg: "regulatory & export",
      search_ph: "Filter by title, authority, winner, entity (DGA, BIS, EDF…), CPV or ID…",
      cmd_ph: "Jump to tab, shortlist, sources, export, or search any notice…",
      jur_all: "Jurisdiction: All",
      src_all: "Source: All",
      sec_all: "All Sectors",
      sort_priority: "Sort: High-impact open",
      sort_deadline: "Sort: Soonest deadline",
      sort_value: "Sort: Highest value (€)",
      sort_recent: "Sort: Most recent",
      sort_source: "Sort: Source",
      nav_portfolio: "Portfolio",
      chip_sov: "Sovereign Buyers",
      btn_copy_link: "Copy link",
      t_link_copied: "Filtered link copied",
      analyst_lbl: "Analyst Take",
      sov_badge: "Sovereign",
      chip_val: "€ Disclosed",
      chip_open: "Open Only",
      chip_sl: "Shortlisted",
      lbl_results: "results",
      btn_clear: "Clear",
      empty_list: "No records match the active filters.",
      ins_by_sector: "By Sector",
      ins_by_jur: "By Jurisdiction",
      ins_horizon: "Submission Horizon",
      ins_top_awards: "Largest Disclosed Awards",
      ins_award_cov: "Award Coverage",
      ins_named_winners: "With named winner",
      ins_eur_awarded: "Disclosed EUR awarded",
      ins_milestones: "2027 Statutory & Funding Milestones",
      ins_entities: "Entities & Programs",
      undisclosed: "Undisclosed",
      no_deadline: "No fixed deadline",
      days_left: "d left",
      closing_in: "Closing in",
      open_badge: "OPEN",
      award_badge: "AWARDED",
      bis_badge: "US BIS RULE",
      reg_badge: "EU LEGAL ACT",
      inst_badge: "DATASET",
      winner_lbl: "Awarded Winner",
      f_authority: "Authority / Issuer",
      f_sector: "Sector",
      f_value: "Disclosed Value",
      f_procedure: "Procedure / Type",
      f_published: "Published",
      f_deadline: "Deadline",
      f_duration: "Duration / Lots",
      f_cpv: "CPV Code",
      sec_entities: "Entities & Programs",
      sec_summary: "Official Summary",
      sec_qual: "Qualification (saved locally)",
      st_unrev: "Unreviewed",
      st_qual: "Qualifying",
      st_go: "Go — Priority",
      st_pass: "Passed",
      notes_ph: "Capture notes, partner / consortium thoughts, owner, or compliance flags…",
      btn_notice: "Open Official Notice ↗",
      btn_add_sl: "+ Shortlist",
      btn_in_sl: "★ Shortlisted",
      btn_brief_md: "Brief (.md)",
      btn_copy: "Copy Citation",
      select_prompt: "Select a record to inspect full factual details.",
      sl_title: "Shortlist & Qualification",
      sl_all: "All",
      sl_empty_title: "No shortlisted items yet",
      sl_empty_desc: "Star any tender, grant, award, or regulatory notice to track it here with notes persisted in your browser.",
      sl_seed: "Load 5 open calls",
      sl_open: "Open",
      src_title: "Sources, Methodology & API Status",
      src_th_feed: "Official Public Feed",
      src_th_status: "Status",
      src_th_count: "Pulled",
      src_th_lat: "Latency",
      src_th_ver: "Verified (UTC)",
      src_meth_title: "Data Integrity & Refresh Policy",
      src_m1: "Primary-source only: every record links directly to its canonical official URL (BOAMP, DECP, TED v3, UK FTS, EC SEDIA, U.S. Federal Register BIS/ITAR/DFARS, EUR-Lex, European Parliament, ANSSI CERT-FR, data.gouv.fr).",
      src_m2: "No synthetic figures: monetary values are displayed strictly when officially published; undisclosed contracts are labelled explicitly.",
      src_m3: "Automated filtering: excludes non-strategic municipal contracts (catering, apparel, waste, insurance, trade-show booths) and off-scope Horizon calls.",
      src_m4: "Daily refresh: GitHub Actions runs every morning at 07:00 CET and logs snapshots in data/history.json.",
      src_contact: 'Maintained by Allan Machado — Public Affairs & Strategic Intelligence · Paris, France · <a href="https://www.linkedin.com/in/allan-m-09b7912b4" target="_blank" rel="noopener" style="color:#60A5FA;">LinkedIn ↗</a> · allan.machado.ajm@gmail.com',
      br_kicker: "EU–FR DEFENSE & TECH MONITOR // EXECUTIVE BRIEF",
      br_title: "Procurement, Awards & Regulatory Snapshot",
      br_ref: "Reference date",
      br_print: "Print / Save PDF",
      br_close: "Close",
      br_kpi_open: "Open Calls & Grants",
      br_kpi_val: "Disclosed EUR",
      br_kpi_awd: "Contract Awards",
      br_kpi_reg: "BIS & EUR-Lex",
      br_s1: "1. Priority Open Calls & EU Grants",
      br_s2: "2. Key Contract Awards (Winner Intelligence)",
      br_s3: "3. Recent U.S. BIS Rules & EU Official Journal Acts",
      br_th_title: "Title",
      br_th_auth: "Authority",
      br_th_win: "Winner",
      br_th_src: "Source",
      br_th_val: "Value",
      br_th_date: "Date / DL",
      t_added: "Added to shortlist",
      t_removed: "Removed from shortlist",
      t_saved: "Saved",
      t_copied: "Citation copied",
      t_seeded: "Loaded 5 open calls into shortlist",
      t_exported: "Exported",
      rows: "rows",
      h_14: "≤ 14 days",
      h_30: "15–30 days",
      h_60: "31–60 days",
      h_60p: "60+ days",
    },
    fr: {
      tab_procurement: "Marchés & Subventions",
      tab_awards: "Attributions",
      tab_regulatory: "Réglementaire & Export",
      btn_shortlist: "Suivi",
      btn_export: "Exporter",
      btn_export_csv: "Exporter CSV",
      exp_csv: "Vue filtrée (.csv)",
      exp_sl_csv: "Suivi / Shortlist (.csv)",
      exp_brief: "Note CODIR (Imprimer / PDF)",
      quick_search: "Rechercher",
      hide_insights: "Masquer synthèses",
      show_insights: "Afficher synthèses",
      updated: "Mis à jour",
      tel_open: "appels ouverts",
      tel_disclosed: "publiés",
      tel_awards: "attributions",
      tel_reg: "réglem. & export",
      search_ph: "Filtrer par titre, acheteur, lauréat, entité (DGA, BIS, EDF…), CPV ou ID…",
      cmd_ph: "Aller vers un onglet, suivi, sources, export ou chercher un avis…",
      jur_all: "Juridiction : Toutes",
      src_all: "Source : Toutes",
      sec_all: "Tous secteurs",
      sort_priority: "Tri : Enjeux prioritaires",
      sort_deadline: "Tri : Échéance proche",
      sort_value: "Tri : Montant (€)",
      sort_recent: "Tri : Plus récent",
      sort_source: "Tri : Source",
      nav_portfolio: "Portfolio",
      chip_sov: "Acheteurs souverains",
      btn_copy_link: "Copier lien",
      t_link_copied: "Lien pré-filtré copié",
      analyst_lbl: "Lecture de la semaine",
      sov_badge: "Souverain",
      chip_val: "€ Publié",
      chip_open: "Ouverts",
      chip_sl: "Suivis",
      lbl_results: "résultats",
      btn_clear: "Réinitialiser",
      empty_list: "Aucun élément ne correspond aux filtres actifs.",
      ins_by_sector: "Par secteur",
      ins_by_jur: "Par juridiction",
      ins_horizon: "Horizon de dépôt",
      ins_top_awards: "Principales attributions publiées",
      ins_award_cov: "Couverture attributions",
      ins_named_winners: "Avec lauréat identifié",
      ins_eur_awarded: "Total EUR publié",
      ins_milestones: "Jalons réglementaires & financements 2027",
      ins_entities: "Entités & programmes",
      undisclosed: "Non communiqué",
      no_deadline: "Sans échéance fixe",
      days_left: "j restants",
      closing_in: "Clôture dans",
      open_badge: "OUVERT",
      award_badge: "ATTRIBUÉ",
      bis_badge: "RÈGLE US BIS",
      reg_badge: "ACTE EUR-LEX",
      inst_badge: "DONNÉES PUBLIQUES",
      winner_lbl: "Lauréat attribué",
      f_authority: "Autorité / Émetteur",
      f_sector: "Secteur",
      f_value: "Montant publié",
      f_procedure: "Procédure / Type",
      f_published: "Publication",
      f_deadline: "Échéance",
      f_duration: "Durée / Lots",
      f_cpv: "Code CPV",
      sec_entities: "Entités & programmes",
      sec_summary: "Résumé officiel",
      sec_qual: "Qualification (sauvegarde locale)",
      st_unrev: "À qualifier",
      st_qual: "En analyse",
      st_go: "Go — Prioritaire",
      st_pass: "Écarté",
      notes_ph: "Notes de suivi, partenaires potentiels, responsable ou point de conformité…",
      btn_notice: "Ouvrir l’avis officiel ↗",
      btn_add_sl: "+ Suivre",
      btn_in_sl: "★ Suivi",
      btn_brief_md: "Fiche (.md)",
      btn_copy: "Copier citation",
      select_prompt: "Sélectionnez un avis pour afficher les éléments factuels complets.",
      sl_title: "Suivi & Qualification",
      sl_all: "Tous",
      sl_empty_title: "Aucun élément en suivi",
      sl_empty_desc: "Ajoutez une étoile sur un appel d’offres, subvention, attribution ou acte réglementaire pour le suivre ici.",
      sl_seed: "Charger 5 appels ouverts",
      sl_open: "Ouvrir",
      src_title: "Sources, Méthodologie & Statut des API",
      src_th_feed: "Flux public officiel",
      src_th_status: "Statut",
      src_th_count: "Extraits",
      src_th_lat: "Latence",
      src_th_ver: "Vérifié (UTC)",
      src_meth_title: "Intégrité des données & actualisation",
      src_m1: "Sources primaires uniquement : chaque ligne renvoie vers son URL officielle canonique (BOAMP, DECP, TED v3, UK FTS, EC SEDIA, U.S. Federal Register BIS/ITAR/DFARS, EUR-Lex, Parlement européen, ANSSI CERT-FR, data.gouv.fr).",
      src_m2: "Zéro montant inventé : les montants ne sont affichés que lorsqu’ils sont publiés officiellement ; sinon la mention « Non communiqué » apparaît.",
      src_m3: "Filtrage automatisé : exclusion des marchés municipaux hors périmètre (restauration, vêtements, déchets, assurances, stands) et appels Horizon hors tech/défense.",
      src_m4: "Mise à jour quotidienne : GitHub Actions s’exécute chaque matin à 07h00 CET et conserve l’historique dans data/history.json.",
      src_contact: 'Maintenu par Allan Machado — Affaires publiques & Intelligence stratégique · Paris · <a href="https://www.linkedin.com/in/allan-m-09b7912b4" target="_blank" rel="noopener" style="color:#60A5FA;">LinkedIn ↗</a> · allan.machado.ajm@gmail.com',
      br_kicker: "EU–FR DEFENSE & TECH MONITOR // NOTE CODIR",
      br_title: "Synthèse Marchés, Attributions & Réglementaire",
      br_ref: "Date de référence",
      br_print: "Imprimer / PDF",
      br_close: "Fermer",
      br_kpi_open: "Appels & Subv. ouverts",
      br_kpi_val: "Total EUR publié",
      br_kpi_awd: "Attributions",
      br_kpi_reg: "BIS & EUR-Lex",
      br_s1: "1. Appels d’offres & subventions UE ouverts prioritaires",
      br_s2: "2. Principales attributions récentes (concurrence)",
      br_s3: "3. Dernières règles export U.S. BIS & actes EUR-Lex",
      br_th_title: "Intitulé",
      br_th_auth: "Autorité",
      br_th_win: "Lauréat",
      br_th_src: "Source",
      br_th_val: "Montant",
      br_th_date: "Date / Clôture",
      t_added: "Ajouté au suivi",
      t_removed: "Retiré du suivi",
      t_saved: "Enregistré",
      t_copied: "Citation copiée",
      t_seeded: "5 appels ouverts chargés dans le suivi",
      t_exported: "Exporté",
      rows: "lignes",
      h_14: "≤ 14 jours",
      h_30: "15–30 jours",
      h_60: "31–60 jours",
      h_60p: "60+ jours",
    },
  };

  const REF_DATE = STATS.reference_date || new Date().toISOString().slice(0, 10);
  const t = (k) => (I18N[lang] && I18N[lang][k]) || I18N.en[k] || k;
  const esc = (s) => String(s ?? "").replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
  const daysTo = (d) => d ? Math.round((new Date(d + "T00:00:00Z") - new Date(REF_DATE + "T00:00:00Z")) / 86400000) : null;
  const isOpen = (s) => {
    const d = daysTo(s.deadline);
    return d !== null && d >= 0 && (s.notice_kind === "TENDER" || s.notice_kind === "FUNDING");
  };
  const fmtEur = (n) => {
    if (!n || n <= 0) return "—";
    if (n >= 1e9) return `€${(n / 1e9).toFixed(2)}B`;
    if (n >= 1e6) return `€${(n / 1e6).toFixed(1)}M`;
    if (n >= 1e3) return `€${Math.round(n / 1e3)}k`;
    return `€${Math.round(n)}`;
  };
  const toast = (m) => {
    const el = document.getElementById("toast");
    el.textContent = m;
    el.classList.add("show");
    clearTimeout(el._t);
    el._t = setTimeout(() => el.classList.remove("show"), 1600);
  };
  const saveSL = () => {
    localStorage.setItem(SL_KEY, JSON.stringify(shortlist));
    document.getElementById("sl-badge").textContent = Object.keys(shortlist).length;
  };
  const inSL = (id) => Object.prototype.hasOwnProperty.call(shortlist, id);
  const toggleSL = (id, e) => {
    if (e) e.stopPropagation();
    if (inSL(id)) {
      delete shortlist[id];
      toast(t("t_removed"));
    } else {
      shortlist[id] = { stage: "Qualifying", notes: "" };
      toast(t("t_added"));
    }
    saveSL();
    renderList();
    renderDossier();
    if (document.getElementById("sl-overlay").classList.contains("open")) renderShortlistDrawer();
  };

  function tabSignals(tab) {
    if (tab === "procurement") return SIGNALS.filter((s) => s.notice_kind === "TENDER" || s.notice_kind === "FUNDING");
    if (tab === "awards") return SIGNALS.filter((s) => s.notice_kind === "AWARD");
    return SIGNALS.filter((s) => s.notice_kind === "EXPORT_CONTROL" || s.notice_kind === "REGULATORY" || s.notice_kind === "INSTITUTIONAL");
  }

  function srcPillCls(src) {
    if (src === "EU_FUNDING") return "p-grant";
    if (src === "BOAMP_AWARD" || src === "TED_AWARD" || src === "DECP_FR") return "p-award";
    if (src === "US_BIS" || src === "US_ITAR_DOD") return "p-bis";
    if (src === "EURLEX" || src === "EUROPARL") return "p-reg";
    if (src === "CERT_FR") return "p-warn";
    return "p-src";
  }

  function getFiltered() {
    const base = tabSignals(activeTab);
    const list = base.filter((s) => {
      if (filters.sector !== "ALL" && s.sector !== filters.sector) return false;
      if (filters.country !== "ALL" && s.country !== filters.country) return false;
      if (filters.source !== "ALL" && s.source !== filters.source) return false;
      if (filters.sovOnly && !s.is_sovereign_buyer) return false;
      if (filters.valOnly && !s.value_display) return false;
      if (filters.openOnly && !isOpen(s)) return false;
      if (filters.slOnly && !inSL(s.id)) return false;
      if (activeTab === "procurement" && filters.horizon !== "ALL") {
        const d = daysTo(s.deadline);
        if (d === null || d < 0) return false;
        if (filters.horizon === "14" && d > 14) return false;
        if (filters.horizon === "30" && (d <= 14 || d > 30)) return false;
        if (filters.horizon === "60" && (d <= 30 || d > 60)) return false;
        if (filters.horizon === "60p" && d <= 60) return false;
      }
      if (filters.q) {
        const hay = `${s.id} ${s.title} ${s.buyer} ${s.winner || ""} ${s.sector} ${s.country} ${s.procedure_type || ""} ${s.cpv_code || ""} ${(s.entities || []).join(" ")} ${(s.tags || []).join(" ")}`.toLowerCase();
        if (!hay.includes(filters.q.toLowerCase())) return false;
      }
      return true;
    });

    list.sort((a, b) => {
      if (filters.sort === "priority") {
        const ao = isOpen(a) ? 0 : 1;
        const bo = isOpen(b) ? 0 : 1;
        if (ao !== bo) return ao - bo;
        const aFlag = (a.is_sovereign_buyer ? 2 : 0) + ((a.value_eur || 0) >= 1_000_000 ? 3 : (a.value_eur || 0) >= 100_000 ? 1 : 0);
        const bFlag = (b.is_sovereign_buyer ? 2 : 0) + ((b.value_eur || 0) >= 1_000_000 ? 3 : (b.value_eur || 0) >= 100_000 ? 1 : 0);
        if (aFlag !== bFlag) return bFlag - aFlag;
        if ((a.value_eur || 0) !== (b.value_eur || 0)) return (b.value_eur || 0) - (a.value_eur || 0);
        if (ao === 0) return (a.deadline || "9999-12-31").localeCompare(b.deadline || "9999-12-31");
        return (b.published_date || "").localeCompare(a.published_date || "");
      }
      if (filters.sort === "value_desc") {
        return ((b.value_eur || b.value_amount || 0) - (a.value_eur || a.value_amount || 0)) || (b.published_date || "").localeCompare(a.published_date || "");
      }
      if (filters.sort === "date_desc") {
        return (b.published_date || "").localeCompare(a.published_date || "");
      }
      if (filters.sort === "source_asc") {
        return (a.source_label || "").localeCompare(b.source_label || "") || (b.published_date || "").localeCompare(a.published_date || "");
      }
      // Default deadline_asc: open calls soonest first, then undated by newest published
      const ao = isOpen(a) ? 0 : 1;
      const bo = isOpen(b) ? 0 : 1;
      if (ao !== bo) return ao - bo;
      if (ao === 0) return (a.deadline || "9999-12-31").localeCompare(b.deadline || "9999-12-31");
      return (b.published_date || "").localeCompare(a.published_date || "");
    });
    return list;
  }

  function renderAnalystNote() {
    const strip = document.getElementById("analyst-strip");
    if (!EDITORIAL || analystDismissed) {
      strip.classList.add("hidden");
      return;
    }
    const text = EDITORIAL[lang] || EDITORIAL.en || EDITORIAL.fr || "";
    if (!text) {
      strip.classList.add("hidden");
      return;
    }
    strip.classList.remove("hidden");
    document.getElementById("analyst-meta").textContent = `${t("analyst_lbl")} · ${EDITORIAL.author || "Allan Machado"} · ${EDITORIAL.date || REF_DATE}`;
    document.getElementById("analyst-txt").textContent = text;
  }

  function applyStaticI18n() {
    document.documentElement.lang = lang;
    document.querySelectorAll("[data-i18n]").forEach((el) => {
      el.textContent = t(el.dataset.i18n);
    });
    document.querySelectorAll(".lang-btn").forEach((b) => b.classList.toggle("active", b.dataset.lang === lang));
    document.getElementById("f-q").placeholder = t("search_ph");
    document.getElementById("cmd-in").placeholder = t("cmd_ph");
    document.getElementById("toggle-insights").textContent = showInsights ? t("hide_insights") : t("show_insights");
  }

  function renderTelemetry() {
    const openCount = SIGNALS.filter(isOpen).length;
    const eurTotal = STATS.disclosed_value_eur_total || 0;
    const awardsCount = SIGNALS.filter((s) => s.notice_kind === "AWARD").length;
    const regCount = SIGNALS.filter((s) => s.notice_kind === "EXPORT_CONTROL" || s.notice_kind === "REGULATORY").length;
    document.getElementById("tel-metrics").innerHTML = `
      <span class="tel-item"><strong>${openCount}</strong> ${t("tel_open")}</span>
      <span class="tel-sep">·</span>
      <span class="tel-item"><strong>${fmtEur(eurTotal)}</strong> ${t("tel_disclosed")}</span>
      <span class="tel-sep">·</span>
      <span class="tel-item"><strong>${awardsCount}</strong> ${t("tel_awards")}</span>
      <span class="tel-sep">·</span>
      <span class="tel-item"><strong>${regCount}</strong> ${t("tel_reg")}</span>
    `;
    document.getElementById("tel-updated").textContent = `${t("updated")} ${REF_DATE} · Daily 07:00 CET`;

    const health = STATS.source_health || [];
    const okCount = health.filter((h) => h.status === "OK").length;
    const sp = document.getElementById("open-sources");
    sp.classList.toggle("degraded", okCount < health.length);
    document.getElementById("api-status-lbl").textContent = `${okCount}/${health.length || 13} APIs`;
    const fm = document.getElementById("list-footer-meta");
    if (fm) fm.textContent = `EU–FR Defense & Tech Monitor · ${health.length || 13} official public APIs · Daily refresh (07:00 CET)`;

    document.getElementById("cnt-procurement").textContent = tabSignals("procurement").length;
    document.getElementById("cnt-awards").textContent = tabSignals("awards").length;
    document.getElementById("cnt-regulatory").textContent = tabSignals("regulatory").length;
  }

  function renderInsights() {
    const wrap = document.getElementById("insights-wrap");
    wrap.classList.toggle("collapsed", !showInsights);
    if (!showInsights) return;
    const base = tabSignals(activeTab);

    if (activeTab === "procurement") {
      const secCounts = Object.entries(base.reduce((a, s) => { a[s.sector] = (a[s.sector] || 0) + 1; return a; }, {})).sort((a, b) => b[1] - a[1]);
      const secMax = secCounts[0] ? secCounts[0][1] : 1;
      const ccCounts = Object.entries(base.reduce((a, s) => { a[s.country] = (a[s.country] || 0) + 1; return a; }, {})).sort((a, b) => b[1] - a[1]).slice(0, 5);
      const ccMax = ccCounts[0] ? ccCounts[0][1] : 1;
      const opens = base.filter(isOpen);
      const hBuckets = [
        ["14", t("h_14"), opens.filter((s) => daysTo(s.deadline) <= 14).length, "alert"],
        ["30", t("h_30"), opens.filter((s) => { const d = daysTo(s.deadline); return d > 14 && d <= 30; }).length, "warn"],
        ["60", t("h_60"), opens.filter((s) => { const d = daysTo(s.deadline); return d > 30 && d <= 60; }).length, ""],
        ["60p", t("h_60p"), opens.filter((s) => daysTo(s.deadline) > 60).length, "ok"],
      ];
      const hMax = Math.max(...hBuckets.map((b) => b[2]), 1);

      wrap.innerHTML = `<div class="insights-grid">
        <div class="ins-card">
          <div class="ins-title">${t("ins_by_sector")}</div>
          ${secCounts.map(([sec, n]) => `
            <div class="bar-row" data-ins-sec="${esc(sec)}">
              <span class="bar-lbl">${esc(sec)}</span><span class="bar-val">${n}</span>
              <div class="bar-track"><div class="bar-fill" style="width:${(n / secMax) * 100}%"></div></div>
            </div>`).join("")}
        </div>
        <div class="ins-card">
          <div class="ins-title">${t("ins_by_jur")}</div>
          ${ccCounts.map(([cc, n]) => `
            <div class="bar-row" data-ins-cc="${esc(cc)}">
              <span class="bar-lbl">${esc(cc)}</span><span class="bar-val">${n}</span>
              <div class="bar-track"><div class="bar-fill" style="width:${(n / ccMax) * 100}%"></div></div>
            </div>`).join("")}
        </div>
        <div class="ins-card">
          <div class="ins-title">${t("ins_horizon")} <span class="num">${opens.length}</span></div>
          ${hBuckets.map(([k, lbl, n, cls]) => `
            <div class="bar-row" data-ins-h="${k}">
              <span class="bar-lbl">${esc(lbl)}</span><span class="bar-val">${n}</span>
              <div class="bar-track"><div class="bar-fill ${cls}" style="width:${(n / hMax) * 100}%"></div></div>
            </div>`).join("")}
        </div>
      </div>`;

      wrap.querySelectorAll("[data-ins-sec]").forEach((el) => el.addEventListener("click", () => {
        filters.sector = filters.sector === el.dataset.insSec ? "ALL" : el.dataset.insSec;
        renderControls(); renderList(); renderDossier();
      }));
      wrap.querySelectorAll("[data-ins-cc]").forEach((el) => el.addEventListener("click", () => {
        filters.country = filters.country === el.dataset.insCc ? "ALL" : el.dataset.insCc;
        renderControls(); renderList(); renderDossier();
      }));
      wrap.querySelectorAll("[data-ins-h]").forEach((el) => el.addEventListener("click", () => {
        filters.horizon = filters.horizon === el.dataset.insH ? "ALL" : el.dataset.insH;
        filters.openOnly = filters.horizon !== "ALL";
        renderControls(); renderList(); renderDossier();
      }));
      return;
    }

    if (activeTab === "awards") {
      const topAwards = [...base].filter((s) => s.value_eur).sort((a, b) => (b.value_eur || 0) - (a.value_eur || 0)).slice(0, 4);
      const secCounts = Object.entries(base.reduce((a, s) => { a[s.sector] = (a[s.sector] || 0) + 1; return a; }, {})).sort((a, b) => b[1] - a[1]);
      const secMax = secCounts[0] ? secCounts[0][1] : 1;
      const frCount = base.filter((s) => s.source === "BOAMP_AWARD").length;
      const euCount = base.filter((s) => s.source === "TED_AWARD").length;
      const namedCount = base.filter((s) => s.winner).length;
      const totalEur = base.reduce((a, s) => a + (s.value_eur || 0), 0);

      wrap.innerHTML = `<div class="insights-grid">
        <div class="ins-card">
          <div class="ins-title">${t("ins_top_awards")}</div>
          ${topAwards.map((s) => `
            <div class="bar-row" data-jump-id="${esc(s.id)}">
              <span class="bar-lbl">${esc(s.winner || s.title)}</span>
              <span class="bar-val" style="color:#34D399;">${esc(s.value_display)}</span>
            </div>`).join("")}
        </div>
        <div class="ins-card">
          <div class="ins-title">${t("ins_by_sector")}</div>
          ${secCounts.map(([sec, n]) => `
            <div class="bar-row" data-ins-sec="${esc(sec)}">
              <span class="bar-lbl">${esc(sec)}</span><span class="bar-val">${n}</span>
              <div class="bar-track"><div class="bar-fill teal" style="width:${(n / secMax) * 100}%"></div></div>
            </div>`).join("")}
        </div>
        <div class="ins-card">
          <div class="ins-title">${t("ins_award_cov")}</div>
          <div style="display:grid;grid-template-columns:1fr 1fr;gap:8px;font-size:12px;">
            <div><div style="font-size:10px;color:var(--muted);">BOAMP FR / TED EU</div><div class="num" style="font-size:16px;font-weight:700;color:var(--text-hi);margin-top:2px;">${frCount} / ${euCount}</div></div>
            <div><div style="font-size:10px;color:var(--muted);">${t("ins_named_winners")}</div><div class="num" style="font-size:16px;font-weight:700;color:#2DD4BF;margin-top:2px;">${namedCount}/${base.length}</div></div>
            <div style="grid-column:1/-1;border-top:1px solid var(--border);padding-top:6px;display:flex;justify-content:space-between;align-items:center;">
              <span style="font-size:11px;color:var(--muted);">${t("ins_eur_awarded")}</span>
              <span class="num" style="font-size:14px;font-weight:700;color:#34D399;">${fmtEur(totalEur)}</span>
            </div>
          </div>
        </div>
      </div>`;

      wrap.querySelectorAll("[data-jump-id]").forEach((el) => el.addEventListener("click", () => {
        selectedId = el.dataset.jumpId; renderList(); renderDossier();
      }));
      wrap.querySelectorAll("[data-ins-sec]").forEach((el) => el.addEventListener("click", () => {
        filters.sector = filters.sector === el.dataset.insSec ? "ALL" : el.dataset.insSec;
        renderControls(); renderList(); renderDossier();
      }));
      return;
    }

    // Tab 3: Regulatory & Export — 2027 Milestones + Entities
    const ms = STATS.regulatory_milestones_2027 || [];
    const ents = Object.entries(base.reduce((acc, s) => {
      (s.entities || []).forEach((e) => { acc[e] = (acc[e] || 0) + 1; });
      return acc;
    }, {})).sort((a, b) => b[1] - a[1]).slice(0, 10);

    wrap.innerHTML = `
      <div style="font-size:10.5px;font-weight:600;text-transform:uppercase;letter-spacing:0.06em;color:var(--muted);margin-bottom:8px;">${t("ins_milestones")}</div>
      <div class="ms-grid">
        ${ms.map((m) => `
          <a class="ms-card" href="${esc(m.url)}" target="_blank" rel="noopener">
            <div class="ms-top"><span class="ms-date">${esc(m.date)}</span><span class="ms-tag">${esc(m.tag)}</span></div>
            <div class="ms-title">${esc(m.title)} ↗</div>
            <div class="ms-detail">${esc(m.detail)}</div>
          </a>`).join("")}
      </div>
      ${ents.length ? `<div class="entity-strip"><span style="font-size:10.5px;color:var(--muted);margin-right:4px;">${t("ins_entities")}:</span>${ents.map(([n, c]) => `<button class="ent-chip" data-ent-q="${esc(n)}">${esc(n)} <span>${c}</span></button>`).join("")}</div>` : ""}
    `;
    wrap.querySelectorAll("[data-ent-q]").forEach((b) => b.addEventListener("click", () => {
      filters.q = b.dataset.entQ;
      renderControls(); renderList(); renderDossier();
    }));
  }

  function renderControls() {
    const base = tabSignals(activeTab);
    document.getElementById("f-q").value = filters.q;

    const ccs = [...new Set(base.map((s) => s.country))].sort();
    document.getElementById("f-country").innerHTML = `<option value="ALL">${t("jur_all")}</option>` + ccs.map((c) => `<option value="${esc(c)}" ${filters.country === c ? "selected" : ""}>${esc(c)}</option>`).join("");

    const srcMap = {};
    base.forEach((s) => { srcMap[s.source] = s.source_label; });
    const srcs = Object.keys(srcMap).sort();
    document.getElementById("f-source").innerHTML = `<option value="ALL">${t("src_all")}</option>` + srcs.map((sc) => `<option value="${esc(sc)}" ${filters.source === sc ? "selected" : ""}>${esc(srcMap[sc])}</option>`).join("");

    const sortOpts = activeTab === "procurement"
      ? [["priority", t("sort_priority")], ["deadline_asc", t("sort_deadline")], ["value_desc", t("sort_value")], ["date_desc", t("sort_recent")]]
      : activeTab === "awards"
      ? [["value_desc", t("sort_value")], ["date_desc", t("sort_recent")], ["source_asc", t("sort_source")]]
      : [["date_desc", t("sort_recent")], ["source_asc", t("sort_source")]];
    if (!sortOpts.some(([k]) => k === filters.sort)) filters.sort = sortOpts[0][0];
    document.getElementById("f-sort").innerHTML = sortOpts.map(([k, lbl]) => `<option value="${k}" ${filters.sort === k ? "selected" : ""}>${lbl}</option>`).join("");

    const sectors = ["ALL", ...new Set(base.map((s) => s.sector))].sort((a, b) => a === "ALL" ? -1 : b === "ALL" ? 1 : a.localeCompare(b));
    document.getElementById("sector-chips").innerHTML = sectors.map((sec) =>
      `<button class="chip ${filters.sector === sec ? "active" : ""}" data-sec="${esc(sec)}">${sec === "ALL" ? t("sec_all") : esc(sec)}</button>`
    ).join("");
    document.querySelectorAll("[data-sec]").forEach((b) => b.addEventListener("click", () => {
      filters.sector = b.dataset.sec; renderControls(); renderList(); renderDossier();
    }));

    document.getElementById("f-open-only").style.display = activeTab === "procurement" ? "inline-flex" : "none";
    document.getElementById("f-val-only").style.display = activeTab === "regulatory" ? "none" : "inline-flex";
    document.getElementById("f-sov-only").classList.toggle("active", filters.sovOnly);
    document.getElementById("f-val-only").classList.toggle("active", filters.valOnly);
    document.getElementById("f-open-only").classList.toggle("active", filters.openOnly);
    document.getElementById("f-sl-only").classList.toggle("active", filters.slOnly);
  }

  function renderList() {
    const list = getFiltered();
    document.getElementById("list-count").textContent = list.length;
    if (list.length && !list.some((s) => s.id === selectedId)) selectedId = list[0].id;
    const box = document.getElementById("list-rows");
    if (!list.length) {
      box.innerHTML = `<div style="padding:48px 20px;text-align:center;color:var(--muted);">${t("empty_list")}</div>`;
      return;
    }

    box.innerHTML = list.map((s) => {
      const du = daysTo(s.deadline);
      const tracked = inSL(s.id);
      let statusPill = `<span class="num" style="font-size:11px;color:var(--muted);">${esc(s.published_date || "—")}</span>`;
      if (isOpen(s)) {
        const cls = du <= 7 ? "p-alert" : du <= 14 ? "p-warn" : "p-open";
        statusPill = `<span class="pill ${cls}">${t("open_badge")} · ${du}${t("days_left")}</span>`;
      } else if (s.notice_kind === "AWARD") {
        statusPill = `<span class="num" style="font-size:10.5px;color:var(--muted);">${esc(s.published_date || "")}</span>`;
      }
      const ents = (s.entities || []).slice(0, 2).map((e) => `<span class="pill p-ent">${esc(e)}</span>`).join("");

      return `<div class="sig-row ${s.id === selectedId ? "selected" : ""}" data-id="${esc(s.id)}">
        <button class="star-btn ${tracked ? "on" : ""}" data-star="${esc(s.id)}" title="${t("btn_shortlist")}">${tracked ? "★" : "☆"}</button>
        <div style="min-width:0;">
          <div class="sig-title">${esc(s.title)}</div>
          <div class="sig-sub">
            <span>${esc(s.buyer)}</span>
            <span>·</span>
            <span class="num">${esc(s.country)}</span>
            ${s.is_sovereign_buyer ? `<span class="pill p-sov">${t("sov_badge")}</span>` : ""}
            ${s.procedure_type ? `<span>·</span><span>${esc(s.procedure_type)}</span>` : ""}
            ${ents}
          </div>
          ${s.winner ? `<div class="sig-winner">${t("winner_lbl")}: ${esc(s.winner)}</div>` : ""}
        </div>
        <div class="sig-right">
          ${s.value_display ? `<span class="pill p-val">${esc(s.value_display)}</span>` : ""}
          ${statusPill}
          <span class="pill ${srcPillCls(s.source)}">${esc(s.source_label)}</span>
        </div>
      </div>`;
    }).join("");

    box.querySelectorAll(".sig-row").forEach((row) => row.addEventListener("click", () => {
      selectedId = row.dataset.id;
      box.querySelectorAll(".sig-row").forEach((r) => r.classList.toggle("selected", r.dataset.id === selectedId));
      renderDossier();
      if (window.innerWidth <= 1024) document.getElementById("dossier").classList.add("mob-open");
    }));
    box.querySelectorAll("[data-star]").forEach((btn) => btn.addEventListener("click", (e) => toggleSL(btn.dataset.star, e)));
  }

  function renderDossier() {
    const el = document.getElementById("dossier");
    const s = SIGNALS.find((x) => x.id === selectedId);
    if (!s) {
      el.innerHTML = `<div style="padding:36px 20px;color:var(--muted);">${t("select_prompt")}</div>`;
      return;
    }

    const du = daysTo(s.deadline);
    let bCls = "info", bTxt = t("inst_badge");
    if (isOpen(s)) {
      bCls = du <= 7 ? "urgent" : du <= 14 ? "warn" : "open";
      bTxt = `${t("open_badge")} · ${du} ${t("days_left")}`;
    } else if (s.notice_kind === "AWARD") {
      bCls = "award"; bTxt = t("award_badge");
    } else if (s.notice_kind === "EXPORT_CONTROL") {
      bCls = "bis"; bTxt = t("bis_badge");
    } else if (s.notice_kind === "REGULATORY") {
      bCls = "reg"; bTxt = t("reg_badge");
    }

    const tracked = inSL(s.id);
    const entry = shortlist[s.id] || { stage: "Unreviewed", notes: "" };
    const durLots = [s.duration_display, s.lots_count ? `${s.lots_count} lots` : ""].filter(Boolean).join(" · ");

    el.innerHTML = `
      <div class="dos-banner ${bCls}"><span style="display:inline-flex;align-items:center;"><button class="mob-back-btn" id="mob-dos-back">← ${lang === "fr" ? "Liste" : "Back"}</button>${bTxt}</span><span>${esc(s.id)}</span></div>
      <div class="dos-body">
        <div style="display:flex;gap:6px;flex-wrap:wrap;align-items:center;">
          <span class="pill ${srcPillCls(s.source)}">${esc(s.source_label)}</span>
          <span class="pill p-src">${esc(s.country)}</span>
          ${s.value_display ? `<span class="pill p-val">${esc(s.value_display)}</span>` : ""}
        </div>
        <div class="dos-title">${esc(s.title)}</div>

        ${s.winner ? `<div class="winner-box"><div class="winner-k">${t("winner_lbl")}</div><div class="winner-v">${esc(s.winner)}</div></div>` : ""}

        <div class="fact-grid">
          <div class="fact"><div class="fact-k">${t("f_authority")}</div><div class="fact-v">${esc(s.buyer || "—")}</div></div>
          <div class="fact"><div class="fact-k">${t("f_sector")}</div><div class="fact-v">${esc(s.sector)}</div></div>
          <div class="fact"><div class="fact-k">${t("f_value")}</div><div class="fact-v num" style="color:${s.value_display ? "#34D399" : "var(--muted)"};">${esc(s.value_display || t("undisclosed"))}</div></div>
          <div class="fact"><div class="fact-k">${t("f_procedure")}</div><div class="fact-v">${esc(s.procedure_type || s.contract_type || "—")}</div></div>
          <div class="fact"><div class="fact-k">${t("f_published")}</div><div class="fact-v num">${esc(s.published_date || "—")}</div></div>
          <div class="fact"><div class="fact-k">${t("f_deadline")}</div><div class="fact-v num">${esc(s.deadline || t("no_deadline"))}</div></div>
          ${durLots ? `<div class="fact"><div class="fact-k">${t("f_duration")}</div><div class="fact-v num">${esc(durLots)}</div></div>` : ""}
          ${s.cpv_code ? `<div class="fact"><div class="fact-k">${t("f_cpv")}</div><div class="fact-v num">${esc(s.cpv_code)}</div></div>` : ""}
        </div>

        ${(s.entities || []).length ? `<div class="dos-sec"><div class="dos-sec-k">${t("sec_entities")}</div><div style="display:flex;gap:5px;flex-wrap:wrap;">${s.entities.map((e) => `<button class="ent-chip" data-dos-ent="${esc(e)}">${esc(e)}</button>`).join("")}</div></div>` : ""}

        <div class="dos-sec">
          <div class="dos-sec-k">${t("sec_summary")}</div>
          <div style="font-size:12px;color:var(--text);line-height:1.5;">${esc(s.summary)}</div>
        </div>

        <div class="dos-sec">
          <div class="dos-sec-k">${t("sec_qual")}</div>
          <select class="sel" id="dos-stage" style="width:100%;">
            <option value="Unreviewed" ${entry.stage === "Unreviewed" ? "selected" : ""}>${t("st_unrev")}</option>
            <option value="Qualifying" ${entry.stage === "Qualifying" ? "selected" : ""}>${t("st_qual")}</option>
            <option value="Go — Priority" ${entry.stage === "Go — Priority" ? "selected" : ""}>${t("st_go")}</option>
            <option value="Passed" ${entry.stage === "Passed" ? "selected" : ""}>${t("st_pass")}</option>
          </select>
          <textarea class="notes-area" id="dos-notes" placeholder="${esc(t("notes_ph"))}">${esc(entry.notes || "")}</textarea>
        </div>
      </div>

      <div class="dos-foot">
        <a class="btn btn-primary" href="${esc(s.url)}" target="_blank" rel="noopener">${t("btn_notice")}</a>
        <button class="btn" id="dos-sl">${tracked ? t("btn_in_sl") : t("btn_add_sl")}</button>
        <button class="btn btn-sm" id="dos-md">${t("btn_brief_md")}</button>
        <button class="btn btn-sm" id="dos-copy">${t("btn_copy")}</button>
      </div>
    `;

    const backBtn = document.getElementById("mob-dos-back");
    if (backBtn) backBtn.addEventListener("click", () => document.getElementById("dossier").classList.remove("mob-open"));
    el.querySelectorAll("[data-dos-ent]").forEach((b) => b.addEventListener("click", () => {
      filters.q = b.dataset.dosEnt; renderControls(); renderList();
    }));
    document.getElementById("dos-stage").addEventListener("change", (e) => {
      const st = e.target.value;
      const notes = document.getElementById("dos-notes").value;
      if (st === "Unreviewed" && !notes.trim()) delete shortlist[s.id];
      else shortlist[s.id] = { stage: st, notes };
      saveSL(); renderList(); toast(t("t_saved"));
    });
    document.getElementById("dos-notes").addEventListener("change", (e) => {
      const curSt = document.getElementById("dos-stage").value;
      shortlist[s.id] = { stage: curSt === "Unreviewed" ? "Qualifying" : curSt, notes: e.target.value };
      saveSL(); renderList(); toast(t("t_saved"));
    });
    document.getElementById("dos-sl").addEventListener("click", () => toggleSL(s.id));
    document.getElementById("dos-copy").addEventListener("click", () => {
      navigator.clipboard.writeText(`[${s.id}] ${s.title} — ${s.buyer} (${s.country})${s.value_display ? " | " + s.value_display : ""} | ${s.url}`).then(() => toast(t("t_copied")));
    });
    document.getElementById("dos-md").addEventListener("click", () => {
      const md = `# ${s.id} — ${s.title}\n\n- **${t("f_authority")}:** ${s.buyer}\n- **${t("f_sector")}:** ${s.sector}\n- **${t("f_value")}:** ${s.value_display || t("undisclosed")}\n- **${t("f_procedure")}:** ${s.procedure_type || "—"}\n${s.winner ? `- **${t("winner_lbl")}:** ${s.winner}\n` : ""}- **${t("f_published")}:** ${s.published_date || "—"}\n- **${t("f_deadline")}:** ${s.deadline || t("no_deadline")}\n- **URL:** ${s.url}\n\n${s.summary}\n`;
      download(`${s.id}.md`, md, "text/markdown");
    });
  }

  function switchTab(tab, keepFilters = false) {
    activeTab = tab;
    if (!keepFilters) {
      Object.assign(filters, { q: "", sector: "ALL", country: "ALL", source: "ALL", horizon: "ALL", sovOnly: false, valOnly: false, openOnly: false, slOnly: false });
    }
    filters.sort = tab === "procurement" ? "priority" : tab === "awards" ? "value_desc" : "date_desc";
    document.getElementById("dossier").classList.remove("mob-open");
    document.querySelectorAll(".nav-tab").forEach((b) => b.classList.toggle("active", b.dataset.tab === tab));
    selectedId = null;
    renderInsights();
    renderControls();
    renderList();
    renderDossier();
  }

  function applyUrlParams() {
    const p = new URLSearchParams(window.location.search);
    const l = p.get("lang");
    if (l === "en" || l === "fr") {
      lang = l;
      localStorage.setItem(LANG_KEY, lang);
    }
    const tab = p.get("tab");
    if (tab === "procurement" || tab === "awards" || tab === "regulatory") {
      activeTab = tab;
    }
    if (p.get("q")) filters.q = p.get("q");
    if (p.get("country")) filters.country = p.get("country").toUpperCase();
    if (p.get("source")) filters.source = p.get("source").toUpperCase();
    if (p.get("sovereign") === "1") filters.sovOnly = true;
    if (p.get("open") === "1") filters.openOnly = true;
    if (p.get("val") === "1") filters.valOnly = true;
    const secParam = p.get("sector");
    if (secParam) {
      const avail = [...new Set(tabSignals(activeTab).map((s) => s.sector))];
      const match = avail.find((s) => s.toLowerCase().includes(secParam.toLowerCase()));
      if (match) filters.sector = match;
    }
  }

  function buildShareUrl() {
    const u = new URL(window.location.href.split("?")[0]);
    u.searchParams.set("tab", activeTab);
    u.searchParams.set("lang", lang);
    if (filters.q) u.searchParams.set("q", filters.q);
    if (filters.sector !== "ALL") u.searchParams.set("sector", filters.sector.split(" ")[0]);
    if (filters.country !== "ALL") u.searchParams.set("country", filters.country);
    if (filters.source !== "ALL") u.searchParams.set("source", filters.source);
    if (filters.sovOnly) u.searchParams.set("sovereign", "1");
    if (filters.openOnly) u.searchParams.set("open", "1");
    if (filters.valOnly) u.searchParams.set("val", "1");
    return u.toString();
  }

  function jumpToSignal(id) {
    const s = SIGNALS.find((x) => x.id === id);
    if (!s) return;
    const targetTab = (s.notice_kind === "TENDER" || s.notice_kind === "FUNDING") ? "procurement" : s.notice_kind === "AWARD" ? "awards" : "regulatory";
    switchTab(targetTab);
    selectedId = id;
    renderList();
    renderDossier();
  }

  function renderShortlistDrawer() {
    const stages = [["ALL", t("sl_all")], ["Qualifying", t("st_qual")], ["Go — Priority", t("st_go")], ["Passed", t("st_pass")]];
    document.getElementById("sl-stage-filters").innerHTML = stages.map(([k, l]) =>
      `<button class="chip ${slStageFilter === k ? "active" : ""}" data-sf="${esc(k)}">${esc(l)}</button>`
    ).join("");
    document.querySelectorAll("[data-sf]").forEach((b) => b.addEventListener("click", () => { slStageFilter = b.dataset.sf; renderShortlistDrawer(); }));

    const entries = Object.entries(shortlist)
      .map(([id, m]) => ({ s: SIGNALS.find((x) => x.id === id), id, ...m }))
      .filter((x) => x.s && (slStageFilter === "ALL" || x.stage === slStageFilter));

    const body = document.getElementById("sl-body");
    if (!entries.length) {
      body.innerHTML = `<div style="text-align:center;padding:42px 18px;">
        <div style="font-size:14px;font-weight:600;color:var(--text-hi);margin-bottom:6px;">${t("sl_empty_title")}</div>
        <div style="font-size:12px;color:var(--muted);margin-bottom:16px;">${t("sl_empty_desc")}</div>
        <button class="btn btn-primary" id="sl-seed-btn">${t("sl_seed")}</button>
      </div>`;
      document.getElementById("sl-seed-btn").addEventListener("click", () => {
        SIGNALS.filter(isOpen).sort((a, b) => (a.deadline || "").localeCompare(b.deadline || "")).slice(0, 5).forEach((s, i) => {
          if (!shortlist[s.id]) shortlist[s.id] = { stage: i < 2 ? "Go — Priority" : "Qualifying", notes: "" };
        });
        saveSL(); renderList(); renderDossier(); renderShortlistDrawer(); toast(t("t_seeded"));
      });
      return;
    }

    body.innerHTML = entries.map((e) => `
      <div class="sl-item">
        <div class="sl-top">
          <div class="sl-title" data-sl-jump="${esc(e.id)}">${esc(e.s.title)}</div>
          <button class="btn btn-subtle btn-sm" data-sl-rm="${esc(e.id)}">✕</button>
        </div>
        <div class="sl-meta">
          <span class="pill ${srcPillCls(e.s.source)}">${esc(e.s.source_label)}</span>
          ${e.s.value_display ? `<span class="pill p-val">${esc(e.s.value_display)}</span>` : ""}
          <span class="num">${esc(e.s.deadline || e.s.published_date || "—")}</span>
          <select class="sel" data-sl-st="${esc(e.id)}" style="height:24px;font-size:11px;margin-left:auto;">
            <option value="Qualifying" ${e.stage === "Qualifying" ? "selected" : ""}>${t("st_qual")}</option>
            <option value="Go — Priority" ${e.stage === "Go — Priority" ? "selected" : ""}>${t("st_go")}</option>
            <option value="Passed" ${e.stage === "Passed" ? "selected" : ""}>${t("st_pass")}</option>
          </select>
        </div>
        ${e.notes ? `<div style="margin-top:6px;font-size:11.5px;color:var(--muted);">${esc(e.notes)}</div>` : ""}
      </div>`).join("");

    body.querySelectorAll("[data-sl-jump]").forEach((el) => el.addEventListener("click", () => {
      document.getElementById("sl-overlay").classList.remove("open");
      jumpToSignal(el.dataset.slJump);
    }));
    body.querySelectorAll("[data-sl-rm]").forEach((b) => b.addEventListener("click", () => toggleSL(b.dataset.slRm)));
    body.querySelectorAll("[data-sl-st]").forEach((sel) => sel.addEventListener("change", (e) => {
      shortlist[sel.dataset.slSt].stage = e.target.value; saveSL(); toast(t("t_saved"));
    }));
  }

  function renderSourcesModal() {
    const health = STATS.source_health || [];
    document.getElementById("src-body").innerHTML = `
      <table class="tbl" style="margin-bottom:18px;">
        <thead><tr><th>${t("src_th_feed")}</th><th>${t("src_th_status")}</th><th>${t("src_th_count")}</th><th>${t("src_th_lat")}</th><th>${t("src_th_ver")}</th></tr></thead>
        <tbody>${health.map((h) => {
          const cls = h.status === "OK" ? "p-open" : h.status === "DEGRADED" ? "p-warn" : "p-alert";
          return `<tr>
            <td style="color:var(--text-hi);font-weight:550;">${esc(h.label)}</td>
            <td><span class="pill ${cls}">${esc(h.status)}</span></td>
            <td class="num">${h.raw_count}</td>
            <td class="num" style="color:var(--muted);">${h.latency_ms} ms</td>
            <td class="num" style="color:var(--muted);font-size:11px;">${esc((h.checked_at_utc || "").replace("T", " ").slice(0, 19))}</td>
          </tr>`;
        }).join("")}</tbody>
      </table>
      <div style="font-size:11px;font-weight:600;text-transform:uppercase;letter-spacing:0.06em;color:var(--muted);margin-bottom:8px;">${t("src_meth_title")}</div>
      <ul style="font-size:12px;color:var(--text);padding-left:18px;display:flex;flex-direction:column;gap:6px;line-height:1.45;">
        <li>${t("src_m1")}</li>
        <li>${t("src_m2")}</li>
        <li>${t("src_m3")}</li>
        <li>${t("src_m4")}</li>
      </ul>
      <div style="margin-top:16px;padding-top:12px;border-top:1px solid var(--border);font-size:11.5px;color:var(--muted);">${t("src_contact")}</div>
    `;
    document.getElementById("src-overlay").classList.add("open");
  }

  function renderBriefModal() {
    const openCalls = SIGNALS.filter(isOpen).sort((a, b) => (b.value_eur || 0) - (a.value_eur || 0) || (a.deadline || "").localeCompare(b.deadline || "")).slice(0, 7);
    const awards = SIGNALS.filter((s) => s.notice_kind === "AWARD").sort((a, b) => (b.value_eur || 0) - (a.value_eur || 0)).slice(0, 6);
    const regs = SIGNALS.filter((s) => s.notice_kind === "EXPORT_CONTROL" || s.notice_kind === "REGULATORY").sort((a, b) => (b.published_date || "").localeCompare(a.published_date || "")).slice(0, 6);
    const eurTotal = STATS.disclosed_value_eur_total || 0;

    document.getElementById("brief-sheet").innerHTML = `
      <div class="br-top">
        <div>
          <div class="br-kicker">${t("br_kicker")}</div>
          <h2>${t("br_title")}</h2>
          <div class="br-sub">${t("br_ref")}: <strong>${esc(REF_DATE)}</strong> · BOAMP (FR) · TED Europa v3 · EC SEDIA · U.S. BIS · EUR-Lex</div>
        </div>
        <div class="br-actions">
          <button class="br-btn" id="br-print">${t("br_print")}</button>
          <button class="br-btn alt" id="br-close">${t("br_close")}</button>
        </div>
      </div>
      <div class="br-kpis">
        <div class="br-kpi"><div class="bk">${t("br_kpi_open")}</div><div class="bv">${SIGNALS.filter(isOpen).length}</div></div>
        <div class="br-kpi"><div class="bk">${t("br_kpi_val")}</div><div class="bv">${fmtEur(eurTotal)}</div></div>
        <div class="br-kpi"><div class="bk">${t("br_kpi_awd")}</div><div class="bv">${SIGNALS.filter((s) => s.notice_kind === "AWARD").length}</div></div>
        <div class="br-kpi"><div class="bk">${t("br_kpi_reg")}</div><div class="bv">${SIGNALS.filter((s) => s.notice_kind === "EXPORT_CONTROL" || s.notice_kind === "REGULATORY").length}</div></div>
      </div>
      ${EDITORIAL && (EDITORIAL[lang] || EDITORIAL.en) ? `<div style="background:#F8FAFC;border-left:3px solid #2563EB;padding:9px 12px;margin-bottom:14px;font-size:11px;color:#1E293B;"><strong>${t("analyst_lbl")} (${esc(EDITORIAL.date || REF_DATE)}) :</strong> ${esc(EDITORIAL[lang] || EDITORIAL.en)}</div>` : ""}

      <div class="br-sec-title">${t("br_s1")}</div>
      <table class="br-tbl">
        <thead><tr><th>${t("br_th_title")}</th><th>${t("br_th_auth")}</th><th>${t("br_th_src")}</th><th>${t("br_th_val")}</th><th>${t("br_th_date")}</th></tr></thead>
        <tbody>${openCalls.map((s) => `<tr><td>${esc(s.title)}</td><td>${esc(s.buyer)}</td><td>${esc(s.source_label)}</td><td class="nw">${esc(s.value_display || "—")}</td><td class="nw">${esc(s.deadline || "—")}</td></tr>`).join("")}</tbody>
      </table>

      <div class="br-sec-title">${t("br_s2")}</div>
      <table class="br-tbl">
        <thead><tr><th>${t("br_th_title")}</th><th>${t("br_th_win")}</th><th>${t("br_th_auth")}</th><th>${t("br_th_val")}</th><th>${t("br_th_date")}</th></tr></thead>
        <tbody>${awards.map((s) => `<tr><td>${esc(s.title)}</td><td><strong>${esc(s.winner || "—")}</strong></td><td>${esc(s.buyer)}</td><td class="nw">${esc(s.value_display || "—")}</td><td class="nw">${esc(s.published_date || "—")}</td></tr>`).join("")}</tbody>
      </table>

      <div class="br-sec-title">${t("br_s3")}</div>
      <table class="br-tbl">
        <thead><tr><th>${t("br_th_title")}</th><th>${t("br_th_src")}</th><th>${t("f_procedure")}</th><th>${t("br_th_date")}</th></tr></thead>
        <tbody>${regs.map((s) => `<tr><td>${esc(s.title)}</td><td>${esc(s.source_label)}</td><td>${esc(s.procedure_type || "—")}</td><td class="nw">${esc(s.published_date || "—")}</td></tr>`).join("")}</tbody>
      </table>

      <div style="margin-top:16px;padding-top:8px;border-top:1px solid #CBD5E1;font-size:9.5px;color:#64748B;display:flex;justify-content:space-between;">
        <span>EU–FR Defense &amp; Tech Monitor · Verified primary sources only</span>
        <span>https://allanmachadoajm-hash.github.io/defense-ai-institutional-radar/</span>
      </div>
    `;
    document.getElementById("brief-overlay").classList.add("open");
    document.getElementById("br-print").addEventListener("click", () => window.print());
    document.getElementById("br-close").addEventListener("click", () => document.getElementById("brief-overlay").classList.remove("open"));
  }

  function download(name, content, type) {
    const a = document.createElement("a");
    a.href = URL.createObjectURL(new Blob([content], { type }));
    a.download = name;
    a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 500);
  }
  function exportFilteredCsv() {
    const cols = ["id", "source_label", "notice_kind", "country", "sector", "value_display", "procedure_type", "winner", "published_date", "deadline", "buyer", "title", "url"];
    const e = (v) => `"${String(v ?? "").replace(/"/g, '""')}"`;
    const rows = getFiltered();
    download(`defense_tech_monitor_${activeTab}.csv`, "\uFEFF" + [cols.join(","), ...rows.map((r) => cols.map((c) => e(r[c])).join(","))].join("\n"), "text/csv;charset=utf-8");
    toast(`${t("t_exported")} ${rows.length} ${t("rows")}`);
  }
  function exportShortlistCsv() {
    const cols = ["id", "stage", "notes", "source_label", "notice_kind", "value_display", "country", "sector", "deadline", "buyer", "winner", "title", "url"];
    const e = (v) => `"${String(v ?? "").replace(/"/g, '""')}"`;
    const rows = Object.entries(shortlist).map(([id, m]) => { const s = SIGNALS.find((x) => x.id === id); return s ? { ...s, stage: m.stage, notes: m.notes } : null; }).filter(Boolean);
    download("defense_tech_monitor_shortlist.csv", "\uFEFF" + [cols.join(","), ...rows.map((r) => cols.map((c) => e(r[c])).join(","))].join("\n"), "text/csv;charset=utf-8");
    toast(`${t("t_exported")} ${rows.length} ${t("rows")}`);
  }

  function renderCmd() {
    const q = document.getElementById("cmd-in").value.toLowerCase();
    const actions = [
      { cat: "Tab", l: t("tab_procurement"), r: () => switchTab("procurement") },
      { cat: "Tab", l: t("tab_awards"), r: () => switchTab("awards") },
      { cat: "Tab", l: t("tab_regulatory"), r: () => switchTab("regulatory") },
      { cat: "Action", l: t("sl_title"), r: () => { renderShortlistDrawer(); document.getElementById("sl-overlay").classList.add("open"); } },
      { cat: "Action", l: t("src_title"), r: renderSourcesModal },
      { cat: "Export", l: t("exp_brief"), r: renderBriefModal },
      { cat: "Export", l: t("exp_csv"), r: exportFilteredCsv },
      ...SIGNALS.slice(0, 60).map((s) => ({ cat: s.source_label, l: `${s.value_display ? s.value_display + " · " : ""}${s.title.slice(0, 68)}`, r: () => jumpToSignal(s.id) })),
    ];
    const items = actions.filter((x) => `${x.cat} ${x.l}`.toLowerCase().includes(q)).slice(0, 14);
    const list = document.getElementById("cmd-list");
    list.innerHTML = items.map((x, i) => `<div class="cmd-item" data-ci="${i}"><span>${esc(x.l)}</span><span class="cmd-cat">${esc(x.cat)}</span></div>`).join("");
    list.querySelectorAll(".cmd-item").forEach((el) => el.addEventListener("click", () => {
      items[el.dataset.ci].r();
      document.getElementById("cmd-overlay").classList.remove("open");
    }));
  }

  // Events
  document.getElementById("brand-reset").addEventListener("click", () => switchTab("procurement"));
  document.querySelectorAll(".nav-tab").forEach((b) => b.addEventListener("click", () => switchTab(b.dataset.tab)));
  document.querySelectorAll(".lang-btn").forEach((b) => b.addEventListener("click", () => {
    lang = b.dataset.lang;
    localStorage.setItem(LANG_KEY, lang);
    applyStaticI18n();
    renderAnalystNote();
    renderTelemetry();
    renderInsights();
    renderControls();
    renderList();
    renderDossier();
  }));
  document.getElementById("analyst-dismiss").addEventListener("click", () => {
    analystDismissed = true;
    renderAnalystNote();
  });
  document.getElementById("f-sov-only").addEventListener("click", () => { filters.sovOnly = !filters.sovOnly; renderControls(); renderList(); renderDossier(); });
  document.getElementById("f-copy-link").addEventListener("click", () => {
    navigator.clipboard.writeText(buildShareUrl()).then(() => toast(t("t_link_copied")));
  });
  document.getElementById("toggle-insights").addEventListener("click", () => {
    showInsights = !showInsights;
    applyStaticI18n();
    renderInsights();
  });

  document.getElementById("f-q").addEventListener("input", (e) => { filters.q = e.target.value; renderList(); renderDossier(); });
  document.getElementById("f-country").addEventListener("change", (e) => { filters.country = e.target.value; renderList(); renderDossier(); });
  document.getElementById("f-source").addEventListener("change", (e) => { filters.source = e.target.value; renderList(); renderDossier(); });
  document.getElementById("f-sort").addEventListener("change", (e) => { filters.sort = e.target.value; renderList(); renderDossier(); });
  document.getElementById("f-val-only").addEventListener("click", () => { filters.valOnly = !filters.valOnly; renderControls(); renderList(); renderDossier(); });
  document.getElementById("f-open-only").addEventListener("click", () => { filters.openOnly = !filters.openOnly; renderControls(); renderList(); renderDossier(); });
  document.getElementById("f-sl-only").addEventListener("click", () => { filters.slOnly = !filters.slOnly; renderControls(); renderList(); renderDossier(); });
  document.getElementById("f-reset").addEventListener("click", () => {
    Object.assign(filters, { q: "", sector: "ALL", country: "ALL", source: "ALL", horizon: "ALL", sovOnly: false, valOnly: false, openOnly: false, slOnly: false });
    renderControls(); renderList(); renderDossier();
  });

  const expMenu = document.getElementById("exp-menu");
  document.getElementById("exp-toggle").addEventListener("click", (e) => { e.stopPropagation(); expMenu.classList.toggle("open"); });
  document.addEventListener("click", () => expMenu.classList.remove("open"));
  document.getElementById("exp-csv").addEventListener("click", exportFilteredCsv);
  document.getElementById("exp-sl-csv").addEventListener("click", exportShortlistCsv);
  document.getElementById("exp-brief").addEventListener("click", renderBriefModal);

  document.getElementById("open-shortlist").addEventListener("click", () => { renderShortlistDrawer(); document.getElementById("sl-overlay").classList.add("open"); });
  document.getElementById("sl-close").addEventListener("click", () => document.getElementById("sl-overlay").classList.remove("open"));
  document.getElementById("sl-export-btn").addEventListener("click", exportShortlistCsv);
  document.getElementById("sl-overlay").addEventListener("click", (e) => { if (e.target.id === "sl-overlay") e.target.classList.remove("open"); });

  document.getElementById("open-sources").addEventListener("click", renderSourcesModal);
  document.getElementById("src-close").addEventListener("click", () => document.getElementById("src-overlay").classList.remove("open"));
  document.getElementById("src-overlay").addEventListener("click", (e) => { if (e.target.id === "src-overlay") e.target.classList.remove("open"); });

  document.getElementById("brief-overlay").addEventListener("click", (e) => { if (e.target.id === "brief-overlay") e.target.classList.remove("open"); });

  document.getElementById("cmd-open").addEventListener("click", () => {
    document.getElementById("cmd-overlay").classList.add("open");
    document.getElementById("cmd-in").value = "";
    renderCmd();
    document.getElementById("cmd-in").focus();
  });
  document.getElementById("cmd-overlay").addEventListener("click", (e) => { if (e.target.id === "cmd-overlay") e.target.classList.remove("open"); });
  document.getElementById("cmd-in").addEventListener("input", renderCmd);

  document.addEventListener("keydown", (e) => {
    if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") {
      e.preventDefault();
      const ov = document.getElementById("cmd-overlay");
      ov.classList.toggle("open");
      if (ov.classList.contains("open")) {
        document.getElementById("cmd-in").value = "";
        renderCmd();
        document.getElementById("cmd-in").focus();
      }
    } else if (e.key === "Escape") {
      document.querySelectorAll(".overlay.open").forEach((o) => o.classList.remove("open"));
      expMenu.classList.remove("open");
    }
  });

  // =========================================================================
  // PRIVATE APPLY DESK (HIDDEN — Ctrl+Shift+A / 5x logo click / ?apply=1)
  // Zero personal data hardcoded; vault lives strictly in localStorage.
  // =========================================================================
  const AD_KEY = "defmonitor_v4_apply_vault";
  let adTab = "quick";
  let adStatusFilter = "ALL";
  let adCoverState = {
    company: "",
    role: "",
    track: "Defense & Dual-Use",
    lang: "EN",
    hook: "",
  };
  let logoClicks = [];

  function loadVault() {
    try {
      const raw = localStorage.getItem(AD_KEY);
      return raw ? JSON.parse(raw) : null;
    } catch (_) {
      return null;
    }
  }
  function saveVault(v) {
    localStorage.setItem(AD_KEY, JSON.stringify(v));
    const qc = document.getElementById("ad-qcount");
    if (qc) qc.textContent = v && Array.isArray(v.portals) ? v.portals.length : 0;
  }
  function copyText(txt, msg) {
    if (!txt) return;
    navigator.clipboard.writeText(txt).then(() => toast(msg || "Copied"));
  }
  function addDaysIso(iso, days) {
    const d = new Date(iso + "T00:00:00Z");
    d.setUTCDate(d.getUTCDate() + days);
    return d.toISOString().slice(0, 10);
  }
  function generateCoverNote(cfg, prof) {
    const p = prof || {};
    const comp = (cfg.company || "[Company]").trim();
    const role = (cfg.role || (cfg.lang === "FR" ? "Affaires publiques / Stratégie" : "Public Affairs / Strategy")).trim();
    const hook = (cfg.hook || "").trim();
    const portfolioUrl = p.portfolio_url || (window.location.origin + window.location.pathname.replace(/[^/]*$/, "portfolio.html"));
    const baseMon = p.monitor_url || (window.location.origin + window.location.pathname);
    let deepUrl = baseMon;
    if (cfg.track === "Defense & Dual-Use") deepUrl = `${baseMon}?tab=procurement&sector=Defense&sovereign=1&lang=${cfg.lang.toLowerCase()}`;
    else if (cfg.track === "Semiconductors & Export") deepUrl = `${baseMon}?tab=regulatory&q=BIS&lang=${cfg.lang.toLowerCase()}`;
    else deepUrl = `${baseMon}?tab=procurement&lang=${cfg.lang.toLowerCase()}`;

    if (cfg.lang === "FR") {
      return [
        `Bonjour,`,
        ``,
        `Je candidate au poste « ${role} » chez ${comp}. Issu d’un parcours hybride affaires publiques et intelligence stratégique (Assemblée nationale, Préfecture des Hauts-de-Seine / France 2030, L’Oréal France, Puig Group, Master 2 Sorbonne Nouvelle sur les semi-conducteurs US–Chine), j’allie rédaction institutionnelle de niveau direction et automatisation OSINT / API.`,
        hook ? `En vue des échéances 2027, je m’intéresse particulièrement à ${hook}.` : `En vue des échéances 2027, j’ai développé un moniteur autonome couvrant les marchés souverains (BOAMP, TED EU, EDF/EDIP), les attributions et les contrôles export U.S. BIS / EUR-Lex.`,
        `Exemples concrets (accès direct, sans inscription) :`,
        `— Monitor live pré-filtré pour votre secteur : ${deepUrl}`,
        `— Portfolio & Brief Gallium/SiC (2 pages PDF) : ${portfolioUrl}`,
        ``,
        `Disponible immédiatement à Paris (mobilité France / UE), je serais ravi d’échanger 15 minutes.`,
        `Bien cordialement,`,
        `${p.name || ""}${p.phone ? " · " + p.phone : ""}${p.email ? " · " + p.email : ""}`.trim(),
      ].join("\n");
    }
    return [
      `Hello,`,
      ``,
      `I am applying for the ${role} role at ${comp}. My background bridges public affairs and strategic intelligence (French National Assembly, Prefecture of Hauts-de-Seine / France 2030, L’Oréal France, Puig Group, MA Political Economy on US–China wide-bandgap semiconductors) with hands-on Python, API, and OSINT automation.`,
      hook ? `With 2027 milestones approaching, I built my work directly around issues such as ${hook}.` : `Ahead of 2027 procurement and compliance milestones, I built a live institutional monitor tracking sovereign tenders (BOAMP, TED EU, EDF/EDIP), award winners, and U.S. BIS / EUR-Lex updates.`,
      `Direct work samples (no login required):`,
      `— Pre-filtered live Monitor for your sector: ${deepUrl}`,
      `— Portfolio & 2-page Gallium/SiC Brief (PDF): ${portfolioUrl}`,
      ``,
      `Based in Paris with unrestricted EU work authorization and immediate availability. Happy to schedule a brief 15-minute conversation.`,
      `Best regards,`,
      `${p.name || ""}${p.phone ? " · " + p.phone : ""}${p.email ? " · " + p.email : ""}`.trim(),
    ].join("\n");
  }

  function renderApplyDesk() {
    const v = loadVault();
    const qc = document.getElementById("ad-qcount");
    qc.textContent = v && Array.isArray(v.portals) ? v.portals.length : 0;
    document.querySelectorAll(".ad-tab").forEach((b) => b.classList.toggle("active", b.dataset.adtab === adTab));
    const body = document.getElementById("apply-body");

    if (!v) {
      body.innerHTML = `<div style="border:1px solid var(--border-hi);background:var(--elevated);border-radius:8px;padding:24px;text-align:center;">
        <div style="font-size:15px;font-weight:650;color:var(--text-hi);margin-bottom:6px;">Local Vault Not Loaded</div>
        <div style="font-size:12.5px;color:var(--muted);max-width:480px;margin:0 auto 16px;">No private data is stored on this public site. Import your local vault JSON once — it stays strictly in this browser’s localStorage.</div>
        <div style="display:flex;gap:8px;justify-content:center;flex-wrap:wrap;">
          <button class="btn btn-primary" id="ad-empty-import">Import Vault (.json)</button>
          <button class="btn" id="ad-empty-blank">Start Blank Vault</button>
        </div>
      </div>`;
      document.getElementById("ad-empty-import").addEventListener("click", () => document.getElementById("apply-import-input").click());
      document.getElementById("ad-empty-blank").addEventListener("click", () => {
        saveVault({ version: "1.0", profile: {}, files: {}, portals: [] });
        renderApplyDesk();
      });
      return;
    }

    const p = v.profile || {};
    const f = v.files || {};

    if (adTab === "quick") {
      const fileItems = [
        ["CV EN (PDF Path)", f.cv_en],
        ["CV FR (PDF Path)", f.cv_fr],
        ["Gallium / SiC Brief (PDF)", f.brief_pdf],
        ["Offer Sheet EN (PDF)", f.offer_en],
        ["Offer Sheet FR (PDF)", f.offer_fr],
      ].filter(([, val]) => val);
      const fieldItems = [
        ["Email", p.email],
        ["Phone", p.phone],
        ["Location", p.location],
        ["LinkedIn URL", p.linkedin],
        ["Portfolio URL (1-Link)", p.portfolio_url],
        ["Monitor — Defense Deep Link", p.monitor_defense_url],
        ["Monitor — U.S. BIS Deep Link", p.monitor_bis_url],
        ["EU Work Auth (EN)", p.work_auth_en],
        ["EU Work Auth (FR)", p.work_auth_fr],
        ["Languages (EN)", p.languages_en],
        ["Languages (FR)", p.languages_fr],
        ["Availability (EN)", p.availability_en],
        ["Availability (FR)", p.availability_fr],
        ["3-Line Pitch (EN)", p.pitch_en],
        ["3-Line Pitch (FR)", p.pitch_fr],
      ].filter(([, val]) => val);

      body.innerHTML = `
        <div class="ad-tip"><strong>Fast Upload Tip:</strong> Click any PDF path below → in the browser file picker press <span class="kbd">Ctrl+V</span> then <span class="kbd">Enter</span> (0.5s upload).</div>
        <div class="dos-sec-k" style="margin-bottom:8px;">Local Upload Paths</div>
        <div class="ad-grid">${fileItems.map(([lbl, val], i) => `
          <div class="ad-card">
            <div class="ad-card-top"><span class="ad-lbl">${esc(lbl)}</span><button class="btn btn-primary btn-sm" data-copy-file="${i}">Copy Path</button></div>
            <div class="ad-val clamp" style="font-family:var(--mono);font-size:10.5px;">${esc(val)}</div>
          </div>`).join("")}
        </div>
        <div class="dos-sec-k" style="margin:14px 0 8px;">1-Click ATS Fields</div>
        <div class="ad-grid">${fieldItems.map(([lbl, val], i) => `
          <div class="ad-card">
            <div class="ad-card-top"><span class="ad-lbl">${esc(lbl)}</span><button class="btn btn-sm" data-copy-field="${i}">Copy</button></div>
            <div class="ad-val clamp">${esc(val)}</div>
          </div>`).join("")}
        </div>
      `;
      body.querySelectorAll("[data-copy-file]").forEach((b) => b.addEventListener("click", () => copyText(fileItems[b.dataset.copyFile][1], `${fileItems[b.dataset.copyFile][0]} copied`)));
      body.querySelectorAll("[data-copy-field]").forEach((b) => b.addEventListener("click", () => copyText(fieldItems[b.dataset.copyField][1], `${fieldItems[b.dataset.copyField][0]} copied`)));
      return;
    }

    if (adTab === "cover") {
      const note = generateCoverNote(adCoverState, p);
      body.innerHTML = `
        <div class="ad-grid">
          <div><label class="ad-lbl">Company</label><input class="search-in" id="ad-c-comp" style="width:100%;margin-top:4px;" value="${esc(adCoverState.company)}" placeholder="e.g. Helsing"></div>
          <div><label class="ad-lbl">Role</label><input class="search-in" id="ad-c-role" style="width:100%;margin-top:4px;" value="${esc(adCoverState.role)}" placeholder="e.g. Government Affairs"></div>
          <div><label class="ad-lbl">Track / Deep Link</label><select class="sel" id="ad-c-track" style="width:100%;margin-top:4px;">
            ${["Defense & Dual-Use", "Semiconductors & Export", "Public Affairs & Cabinet"].map((tr) => `<option value="${tr}" ${adCoverState.track === tr ? "selected" : ""}>${tr}</option>`).join("")}
          </select></div>
          <div><label class="ad-lbl">Language</label><select class="sel" id="ad-c-lang" style="width:100%;margin-top:4px;">
            <option value="EN" ${adCoverState.lang === "EN" ? "selected" : ""}>English (EN)</option>
            <option value="FR" ${adCoverState.lang === "FR" ? "selected" : ""}>Français (FR)</option>
          </select></div>
        </div>
        <div style="margin-bottom:10px;"><label class="ad-lbl">Specific 2027 Hook (optional)</label><input class="search-in" id="ad-c-hook" style="width:100%;margin-top:4px;" value="${esc(adCoverState.hook)}" placeholder="e.g. EDF/EDIP 2027 alignment, EU 2021/821 export licensing..."></div>
        <textarea class="ad-area" id="ad-c-out">${esc(note)}</textarea>
        <div style="display:flex;gap:8px;margin-top:10px;">
          <button class="btn btn-primary" id="ad-c-copy">Copy Cover Note</button>
          <button class="btn" id="ad-c-subj">Copy Subject / Headline</button>
        </div>
      `;
      const refreshOut = () => { document.getElementById("ad-c-out").value = generateCoverNote(adCoverState, p); };
      document.getElementById("ad-c-comp").addEventListener("input", (e) => { adCoverState.company = e.target.value; refreshOut(); });
      document.getElementById("ad-c-role").addEventListener("input", (e) => { adCoverState.role = e.target.value; refreshOut(); });
      document.getElementById("ad-c-track").addEventListener("change", (e) => { adCoverState.track = e.target.value; refreshOut(); });
      document.getElementById("ad-c-lang").addEventListener("change", (e) => { adCoverState.lang = e.target.value; refreshOut(); });
      document.getElementById("ad-c-hook").addEventListener("input", (e) => { adCoverState.hook = e.target.value; refreshOut(); });
      document.getElementById("ad-c-copy").addEventListener("click", () => copyText(document.getElementById("ad-c-out").value, "Cover note copied"));
      document.getElementById("ad-c-subj").addEventListener("click", () => {
        const subj = `${adCoverState.role || "Public Affairs & Strategic Intelligence"} — ${p.name || "Allan Machado"} (${adCoverState.company || "Application"})`;
        copyText(subj, "Subject copied");
      });
      return;
    }

    // Tab 3: Portal Queue
    const portals = Array.isArray(v.portals) ? v.portals : [];
    const statuses = ["ALL", "To Apply", "Applied", "Follow-up", "Interview", "Passed"];
    const shown = portals.filter((x) => adStatusFilter === "ALL" || x.status === adStatusFilter);

    body.innerHTML = `
      <div style="display:grid;grid-template-columns:1.1fr 1.1fr 1.3fr 0.7fr auto;gap:6px;margin-bottom:10px;">
        <input class="search-in" id="ad-add-comp" placeholder="Company" style="height:28px;font-size:11.5px;">
        <input class="search-in" id="ad-add-role" placeholder="Role" style="height:28px;font-size:11.5px;">
        <input class="search-in" id="ad-add-url" placeholder="https://careers..." style="height:28px;font-size:11.5px;">
        <select class="sel" id="ad-add-lang" style="height:28px;font-size:11px;"><option value="EN">EN</option><option value="FR">FR</option></select>
        <button class="btn btn-primary btn-sm" id="ad-add-btn" style="height:28px;">+ Add</button>
      </div>
      <div style="display:flex;gap:5px;flex-wrap:wrap;margin-bottom:12px;">
        ${statuses.map((st) => `<button class="chip ${adStatusFilter === st ? "active" : ""}" data-adst="${esc(st)}">${esc(st)} (${st === "ALL" ? portals.length : portals.filter((x) => x.status === st).length})</button>`).join("")}
      </div>
      ${shown.map((item) => `
        <div class="ad-qrow">
          <div class="ad-qhead">
            <div style="min-width:0;">
              <div style="font-size:13px;font-weight:650;color:var(--text-hi);">${esc(item.company)} <span style="font-weight:400;color:var(--muted);">· ${esc(item.role || "")}</span></div>
              <div style="display:flex;gap:5px;flex-wrap:wrap;margin-top:3px;font-size:10.5px;color:var(--muted);">
                <span class="pill p-src">${esc(item.lang || "EN")}</span>
                <span class="pill p-ent">${esc(item.track || "Defense & Dual-Use")}</span>
                ${item.applied_date ? `<span class="num">Applied: ${esc(item.applied_date)}</span>` : ""}
                ${item.followup_date ? `<span class="num" style="color:#FBBF24;">Follow-up: ${esc(item.followup_date)}</span>` : ""}
              </div>
            </div>
            <div style="display:flex;gap:6px;align-items:center;">
              <select class="sel" data-q-status="${esc(item.id)}" style="height:25px;font-size:11px;">
                ${statuses.slice(1).map((st) => `<option value="${st}" ${item.status === st ? "selected" : ""}>${st}</option>`).join("")}
              </select>
              <button class="btn btn-subtle btn-sm" data-q-del="${esc(item.id)}" style="height:25px;">✕</button>
            </div>
          </div>
          <div class="ad-qactions">
            <a class="btn btn-primary btn-sm" href="${esc(item.portal_url)}" target="_blank" rel="noopener">Open Portal ↗</a>
            <button class="btn btn-sm" data-q-cover="${esc(item.id)}">Copy Cover</button>
            <button class="btn btn-sm" data-q-cv="${esc(item.id)}">Copy CV (${esc(item.lang || "EN")})</button>
            ${item.teardown_path ? `<button class="btn btn-sm" data-q-td="${esc(item.id)}">Copy Teardown PDF</button>` : ""}
            <button class="btn btn-subtle btn-sm" data-q-edit="${esc(item.id)}">Edit in Generator</button>
          </div>
          <input class="search-in" data-q-note="${esc(item.id)}" value="${esc(item.notes || "")}" placeholder="Quick note..." style="width:100%;height:26px;font-size:11px;margin-top:7px;">
        </div>`).join("")}
    `;

    body.querySelectorAll("[data-adst]").forEach((b) => b.addEventListener("click", () => { adStatusFilter = b.dataset.adst; renderApplyDesk(); }));
    document.getElementById("ad-add-btn").addEventListener("click", () => {
      const comp = document.getElementById("ad-add-comp").value.trim();
      const role = document.getElementById("ad-add-role").value.trim();
      const url = document.getElementById("ad-add-url").value.trim();
      const lg = document.getElementById("ad-add-lang").value;
      if (!comp) return;
      v.portals.unshift({ id: "p_" + Date.now(), company: comp, role: role || "Public Affairs / Strategy", portal_url: url || "https://www.google.com/search?q=" + encodeURIComponent(comp + " careers"), track: "Defense & Dual-Use", lang: lg, hook: "", teardown_path: "", status: "To Apply", applied_date: "", followup_date: "", notes: "" });
      saveVault(v); renderApplyDesk(); toast(`Added ${comp}`);
    });
    body.querySelectorAll("[data-q-status]").forEach((sel) => sel.addEventListener("change", (e) => {
      const it = v.portals.find((x) => x.id === sel.dataset.qStatus);
      if (!it) return;
      it.status = e.target.value;
      if (it.status === "Applied" && !it.applied_date) {
        const td = new Date().toISOString().slice(0, 10);
        it.applied_date = td;
        it.followup_date = addDaysIso(td, 7);
      }
      saveVault(v); renderApplyDesk(); toast(`${it.company}: ${it.status}`);
    }));
    body.querySelectorAll("[data-q-note]").forEach((inp) => inp.addEventListener("change", (e) => {
      const it = v.portals.find((x) => x.id === inp.dataset.qNote);
      if (it) { it.notes = e.target.value; saveVault(v); toast("Note saved"); }
    }));
    body.querySelectorAll("[data-q-del]").forEach((btn) => btn.addEventListener("click", () => {
      v.portals = v.portals.filter((x) => x.id !== btn.dataset.qDel);
      saveVault(v); renderApplyDesk();
    }));
    body.querySelectorAll("[data-q-cover]").forEach((btn) => btn.addEventListener("click", () => {
      const it = v.portals.find((x) => x.id === btn.dataset.qCover);
      if (it) copyText(generateCoverNote(it, p), `${it.company} cover copied`);
    }));
    body.querySelectorAll("[data-q-cv]").forEach((btn) => btn.addEventListener("click", () => {
      const it = v.portals.find((x) => x.id === btn.dataset.qCv);
      const path = (it && it.lang === "FR") ? f.cv_fr : f.cv_en;
      copyText(path || "", `CV ${(it && it.lang) || "EN"} path copied`);
    }));
    body.querySelectorAll("[data-q-td]").forEach((btn) => btn.addEventListener("click", () => {
      const it = v.portals.find((x) => x.id === btn.dataset.qTd);
      if (it && it.teardown_path) copyText(it.teardown_path, `${it.company} Teardown PDF path copied`);
    }));
    body.querySelectorAll("[data-q-edit]").forEach((btn) => btn.addEventListener("click", () => {
      const it = v.portals.find((x) => x.id === btn.dataset.qEdit);
      if (it) {
        adCoverState = { company: it.company || "", role: it.role || "", track: it.track || "Defense & Dual-Use", lang: it.lang || "EN", hook: it.hook || "" };
        adTab = "cover";
        renderApplyDesk();
      }
    }));
  }

  function openApplyDesk() {
    document.getElementById("apply-overlay").classList.add("open");
    renderApplyDesk();
  }
  document.getElementById("apply-close").addEventListener("click", () => document.getElementById("apply-overlay").classList.remove("open"));
  document.getElementById("apply-overlay").addEventListener("click", (e) => { if (e.target.id === "apply-overlay") e.target.classList.remove("open"); });
  document.querySelectorAll(".ad-tab").forEach((b) => b.addEventListener("click", () => { adTab = b.dataset.adtab; renderApplyDesk(); }));
  document.getElementById("apply-import-btn").addEventListener("click", () => document.getElementById("apply-import-input").click());
  document.getElementById("apply-import-input").addEventListener("change", (e) => {
    const file = e.target.files && e.target.files[0];
    if (!file) return;
    const reader = new FileReader();
    reader.onload = () => {
      try {
        const obj = JSON.parse(String(reader.result || "{}"));
        saveVault(obj);
        renderApplyDesk();
        toast("Vault imported locally");
      } catch (_) {
        toast("Invalid JSON vault");
      }
    };
    reader.readAsText(file, "utf-8");
    e.target.value = "";
  });
  document.getElementById("apply-export-btn").addEventListener("click", () => {
    const v = loadVault();
    if (!v) return;
    download("apply_vault_backup.json", JSON.stringify(v, null, 2), "application/json");
  });
  document.getElementById("apply-csv-btn").addEventListener("click", () => {
    const v = loadVault();
    if (!v || !Array.isArray(v.portals)) return;
    const cols = ["company", "role", "status", "lang", "track", "applied_date", "followup_date", "portal_url", "notes"];
    const e = (x) => `"${String(x ?? "").replace(/"/g, '""')}"`;
    download("portal_applications.csv", "\uFEFF" + [cols.join(","), ...v.portals.map((r) => cols.map((c) => e(r[c])).join(","))].join("\n"), "text/csv;charset=utf-8");
  });

  // Hidden triggers: Ctrl+Shift+A, 5x rapid click on brand logo, or ?apply=1
  document.getElementById("brand-reset").addEventListener("click", () => {
    const now = Date.now();
    logoClicks = logoClicks.filter((ts) => now - ts < 2000);
    logoClicks.push(now);
    if (logoClicks.length >= 5) {
      logoClicks = [];
      openApplyDesk();
    }
  });
  document.addEventListener("keydown", (e) => {
    if ((e.ctrlKey || e.metaKey) && e.shiftKey && e.key.toLowerCase() === "a") {
      e.preventDefault();
      const ov = document.getElementById("apply-overlay");
      if (ov.classList.contains("open")) ov.classList.remove("open");
      else openApplyDesk();
    }
  });

  // Boot
  applyUrlParams();
  saveSL();
  applyStaticI18n();
  renderAnalystNote();
  renderTelemetry();
  switchTab(activeTab, true);
  if (new URLSearchParams(window.location.search).get("apply") === "1") openApplyDesk();
})();
</script>
</body>
</html>
"""


PORTFOLIO_TEMPLATE = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Allan Machado — Public Affairs &amp; Strategic Intelligence</title>
<style>
  :root {
    --bg: #090B10;
    --surface: #0F131A;
    --elevated: #141923;
    --hover: #19202D;
    --border: #1F2633;
    --border-hi: #2D3748;
    --accent: #3B82F6;
    --accent-hi: #60A5FA;
    --accent-soft: rgba(59, 130, 246, 0.13);
    --ok: #10B981;
    --ok-soft: rgba(16, 185, 129, 0.13);
    --text-hi: #F3F5F8;
    --text: #CBD2DF;
    --muted: #8490A4;
    --sans: "Inter", "Segoe UI", -apple-system, BlinkMacSystemFont, Roboto, sans-serif;
    --mono: ui-monospace, SFMono-Regular, "JetBrains Mono", Menlo, Consolas, monospace;
  }
  * { box-sizing: border-box; margin: 0; padding: 0; }
  html, body { background: var(--bg); color: var(--text); font-family: var(--sans); font-size: 14px; line-height: 1.5; -webkit-font-smoothing: antialiased; }
  .num { font-family: var(--mono); font-variant-numeric: tabular-nums; }
  a { color: inherit; }

  .topbar {
    position: sticky; top: 0; z-index: 20; height: 54px;
    display: flex; align-items: center; justify-content: space-between;
    padding: 0 24px; background: rgba(9, 11, 16, 0.94); backdrop-filter: blur(8px);
    border-bottom: 1px solid var(--border);
  }
  .brand { display: flex; align-items: center; gap: 10px; text-decoration: none; color: var(--text-hi); font-weight: 650; font-size: 13.5px; }
  .top-actions { display: flex; align-items: center; gap: 8px; }
  .btn {
    display: inline-flex; align-items: center; justify-content: center; gap: 6px;
    height: 32px; padding: 0 13px; border-radius: 6px; font-size: 12.5px; font-weight: 500;
    border: 1px solid var(--border-hi); background: var(--elevated); color: var(--text-hi);
    text-decoration: none; cursor: pointer; white-space: nowrap;
  }
  .btn:hover { background: var(--hover); border-color: #3E4C63; }
  .btn-primary { background: var(--accent); border-color: var(--accent); color: #FFFFFF; font-weight: 600; }
  .btn-primary:hover { background: #2563EB; }
  .lang-seg { display: inline-flex; border: 1px solid var(--border-hi); border-radius: 6px; overflow: hidden; background: var(--surface); }
  .lang-btn { height: 28px; padding: 0 8px; border: none; background: transparent; color: var(--muted); font-family: var(--mono); font-size: 10.5px; font-weight: 600; cursor: pointer; }
  .lang-btn.active { background: var(--elevated); color: var(--text-hi); }

  .container { max-width: 1040px; margin: 0 auto; padding: 48px 24px 72px; }
  .kicker { font-family: var(--mono); font-size: 11px; color: var(--accent-hi); letter-spacing: 0.08em; text-transform: uppercase; margin-bottom: 10px; }
  h1 { font-size: 34px; font-weight: 700; color: var(--text-hi); letter-spacing: -0.025em; line-height: 1.15; margin-bottom: 8px; }
  .subtitle { font-size: 16.5px; color: var(--muted); font-weight: 500; margin-bottom: 16px; }
  .lead { font-size: 14.5px; color: var(--text); max-width: 780px; margin-bottom: 24px; line-height: 1.6; }
  .cta-row { display: flex; gap: 10px; flex-wrap: wrap; margin-bottom: 42px; }

  .sec-title {
    font-family: var(--mono); font-size: 11px; font-weight: 600; text-transform: uppercase;
    letter-spacing: 0.08em; color: var(--muted); margin-bottom: 14px;
    padding-bottom: 8px; border-bottom: 1px solid var(--border);
  }
  .section { margin-bottom: 40px; }

  .card {
    background: var(--surface); border: 1px solid var(--border); border-radius: 10px; padding: 22px;
  }
  .kpi-row { display: grid; grid-template-columns: repeat(4, 1fr); gap: 12px; margin: 18px 0 20px; }
  .kpi { background: var(--elevated); border: 1px solid var(--border); border-radius: 7px; padding: 12px 14px; }
  .kpi-k { font-family: var(--mono); font-size: 10px; text-transform: uppercase; color: var(--muted); letter-spacing: 0.04em; }
  .kpi-v { font-family: var(--mono); font-size: 22px; font-weight: 700; color: var(--text-hi); margin-top: 3px; }
  .link-grid { display: grid; grid-template-columns: repeat(3, 1fr); gap: 10px; }
  .deep-link {
    display: flex; flex-direction: column; gap: 3px; padding: 12px 14px;
    background: var(--elevated); border: 1px solid var(--border-hi); border-radius: 7px;
    text-decoration: none; transition: border-color 0.14s, background 0.14s;
  }
  .deep-link:hover { border-color: var(--accent); background: var(--hover); }
  .deep-link strong { font-size: 13px; color: var(--text-hi); }
  .deep-link span { font-size: 11.5px; color: var(--muted); }

  .samples-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 14px; }
  .sample-card {
    background: var(--surface); border: 1px solid var(--border); border-radius: 10px;
    padding: 20px; display: flex; flex-direction: column; gap: 10px;
  }
  .pill { display: inline-flex; align-items: center; padding: 2px 7px; border-radius: 4px; font-family: var(--mono); font-size: 10px; font-weight: 600; background: var(--accent-soft); color: var(--accent-hi); width: fit-content; }
  .sample-card h3 { font-size: 16px; color: var(--text-hi); font-weight: 650; }
  .sample-card p { font-size: 13px; color: var(--muted); flex: 1; }

  .track-grid { display: grid; grid-template-columns: repeat(4, 1fr); gap: 12px; }
  .track-item { background: var(--surface); border: 1px solid var(--border); border-radius: 8px; padding: 15px; }
  .track-item h4 { font-size: 13px; color: var(--text-hi); margin-bottom: 4px; }
  .track-item p { font-size: 12px; color: var(--muted); line-height: 1.45; }

  .footer {
    border-top: 1px solid var(--border); padding-top: 18px;
    display: flex; justify-content: space-between; flex-wrap: wrap; gap: 10px;
    font-size: 12px; color: var(--muted);
  }
  @media (max-width: 820px) {
    .kpi-row, .link-grid, .samples-grid, .track-grid { grid-template-columns: 1fr; }
    h1 { font-size: 27px; }
  }
</style>
</head>
<body>
<header class="topbar">
  <a class="brand" href="portfolio.html">
    <svg width="22" height="22" viewBox="0 0 24 24" fill="none" aria-hidden="true">
      <rect width="24" height="24" rx="5" fill="#141923" stroke="#2D3748"/>
      <path d="M5 12H19M12 5V19" stroke="#3B82F6" stroke-width="1.5" stroke-linecap="round"/>
      <circle cx="12" cy="12" r="3.2" fill="#090B10" stroke="#F3F5F8" stroke-width="1.5"/>
    </svg>
    Allan Machado
  </a>
  <div class="top-actions">
    <a class="btn" href="index.html" data-i18n="nav_monitor">Live Monitor →</a>
    <div class="lang-seg">
      <button class="lang-btn active" data-lang="en">EN</button>
      <button class="lang-btn" data-lang="fr">FR</button>
    </div>
  </div>
</header>

<main class="container">
  <section>
    <div class="kicker" data-i18n="hero_kicker">Paris, France · EU Citizen · Available Q1 2027</div>
    <h1>Allan Machado</h1>
    <div class="subtitle" data-i18n="hero_sub">Public Affairs &amp; Strategic Intelligence — Defense, Dual-Use &amp; Critical Tech</div>
    <p class="lead" data-i18n="hero_lead">
      Hybrid policy, strategy, and automated-intelligence operator combining French public-sector experience (National Assembly, Prefecture of Hauts-de-Seine / France 2030) with international corporate environments (L’Oréal France, Puig Group). I pair executive-grade regulatory writing with autonomous Python, API, and OSINT pipelines built for decision-makers.
    </p>
    <div class="cta-row">
      <a class="btn btn-primary" href="index.html" data-i18n="cta_monitor">Open Live Monitor →</a>
      <a class="btn" href="assets/Gallium_SiC_Chokepoint_Executive_Brief_2027.pdf" target="_blank" rel="noopener" data-i18n="cta_brief">Gallium / SiC Brief (PDF)</a>
      <a class="btn" href="https://www.linkedin.com/in/allan-m-09b7912b4" target="_blank" rel="noopener">LinkedIn ↗</a>
      <a class="btn" href="mailto:allan.machado.ajm@gmail.com">allan.machado.ajm@gmail.com</a>
    </div>
  </section>

  <section class="section">
    <div class="sec-title" data-i18n="s1_title">01 · Live Flagship Platform</div>
    <div class="card">
      <div style="display:flex;justify-content:space-between;align-items:flex-start;gap:14px;flex-wrap:wrap;">
        <div>
          <h2 style="font-size:19px;color:var(--text-hi);font-weight:650;margin-bottom:4px;">EU–FR Defense &amp; Tech Monitor</h2>
          <p style="font-size:13px;color:var(--muted);" data-i18n="s1_desc">Self-updating weekly procurement, awards, EU grants (EDF/EDIP, Digital, Horizon), U.S. BIS export-control &amp; EUR-Lex monitor — zero synthetic data, 100% canonical public sources.</p>
        </div>
        <span style="display:inline-flex;align-items:center;gap:6px;padding:4px 10px;border-radius:99px;background:var(--ok-soft);color:#34D399;font-family:var(--mono);font-size:11px;font-weight:600;" id="live-pill">8/8 APIs · Live</span>
      </div>

      <div class="kpi-row">
        <div class="kpi"><div class="kpi-k" data-i18n="k_total">Verified Signals</div><div class="kpi-v" id="k-total">—</div></div>
        <div class="kpi"><div class="kpi-k" data-i18n="k_open">Open Calls &amp; Grants</div><div class="kpi-v" id="k-open">—</div></div>
        <div class="kpi"><div class="kpi-k" data-i18n="k_val">Disclosed EUR</div><div class="kpi-v" id="k-val">—</div></div>
        <div class="kpi"><div class="kpi-k" data-i18n="k_reg">BIS &amp; EUR-Lex</div><div class="kpi-v" id="k-reg">—</div></div>
      </div>

      <div class="link-grid">
        <a class="deep-link" id="dl-def" href="index.html?tab=procurement&sector=Defense">
          <strong data-i18n="dl1_t">Defense &amp; EDF/EDIP Calls →</strong>
          <span data-i18n="dl1_d">Active sovereign &amp; EU defence procurement</span>
        </a>
        <a class="deep-link" id="dl-awd" href="index.html?tab=awards">
          <strong data-i18n="dl2_t">Contract Awards (Who Won) →</strong>
          <span data-i18n="dl2_d">BOAMP &amp; TED winners + disclosed amounts</span>
        </a>
        <a class="deep-link" id="dl-bis" href="index.html?tab=regulatory&q=BIS">
          <strong data-i18n="dl3_t">U.S. BIS Export Controls →</strong>
          <span data-i18n="dl3_d">Critical minerals, quantum, space &amp; Entity List</span>
        </a>
      </div>
    </div>
  </section>

  <section class="section">
    <div class="sec-title" data-i18n="s2_title">02 · Selected Work Samples (PDF)</div>
    <div class="samples-grid">
      <div class="sample-card">
        <span class="pill" data-i18n="sc1_pill">2 PAGES · EN · PRIMARY-SOURCE VERIFIED</span>
        <h3 data-i18n="sc1_t">Gallium &amp; SiC Chokepoints — 2027 Executive Brief</h3>
        <p data-i18n="sc1_d">Distilled geoeconomic memo on U.S.–China export controls, 10 U.S.C. § 4872 (Dec 2027), and European wide-bandgap semiconductor exposure. Reconciled against SEC, USGS, U.S. Census, and EIB sources.</p>
        <div><a class="btn btn-primary" href="assets/Gallium_SiC_Chokepoint_Executive_Brief_2027.pdf" target="_blank" rel="noopener" data-i18n="sc1_cta">Open Brief PDF ↗</a></div>
      </div>
      <div class="sample-card">
        <span class="pill" data-i18n="sc2_pill">1 PAGE · EN &amp; FR · SCOPED DELIVERABLES</span>
        <h3 data-i18n="sc2_t">Automated Monitoring &amp; OSINT Advisory Scopes</h3>
        <p data-i18n="sc2_d">Fixed-scope productized sheets showing how I deploy automated institutional tender pipelines (5-day delivery) and verified 72h regulatory/stakeholder briefs for advisory firms and industrials.</p>
        <div style="display:flex;gap:8px;flex-wrap:wrap;">
          <a class="btn" href="assets/B2B_Offer_Sheet_EN.pdf" target="_blank" rel="noopener">EN Sheet (PDF) ↗</a>
          <a class="btn" href="assets/B2B_Offer_Sheet_FR.pdf" target="_blank" rel="noopener">FR Sheet (PDF) ↗</a>
        </div>
      </div>
    </div>
  </section>

  <section class="section">
    <div class="sec-title" data-i18n="s3_title">03 · Track Record &amp; Profile</div>
    <div class="track-grid">
      <div class="track-item">
        <h4 data-i18n="tr1_t">French National Assembly</h4>
        <p data-i18n="tr1_d">Parliamentary Assistant (2025–2026). Briefs, corporate PA liaison, stakeholder mapping &amp; automated monitoring.</p>
      </div>
      <div class="track-item">
        <h4 data-i18n="tr2_t">Prefecture / France 2030</h4>
        <p data-i18n="tr2_d">Policy Officer to the Prefect (2025). Green Industry roadmap, energy &amp; industrial infrastructure memos.</p>
      </div>
      <div class="track-item">
        <h4 data-i18n="tr3_t">L’Oréal &amp; Puig Group</h4>
        <p data-i18n="tr3_d">Corporate comms &amp; regulatory watch across France and 7 international markets (2026).</p>
      </div>
      <div class="track-item">
        <h4 data-i18n="tr4_t">Sorbonne Nouvelle M2</h4>
        <p data-i18n="tr4_d">MA Political Economy (thesis on US–China wide-bandgap semis). FR / EN / ES bilingual · PT pro.</p>
      </div>
    </div>
  </section>

  <footer class="footer">
    <span>Allan Machado · Paris, France · <a href="mailto:allan.machado.ajm@gmail.com">allan.machado.ajm@gmail.com</a></span>
    <span><a href="https://github.com/allanmachadoajm-hash/defense-ai-institutional-radar" target="_blank" rel="noopener">GitHub Repo ↗</a> · <a href="https://www.linkedin.com/in/allan-m-09b7912b4" target="_blank" rel="noopener">LinkedIn ↗</a></span>
  </footer>
</main>

<script src="data.js"></script>
<script>
(() => {
  const STATS = (window.SIGNAL_RADAR_DATA && window.SIGNAL_RADAR_DATA.stats) || {};
  const LANG_KEY = "defmonitor_v4_lang";
  let lang = localStorage.getItem(LANG_KEY) || "en";
  if (lang !== "en" && lang !== "fr") lang = "en";

  const I18N = {
    en: {
      nav_monitor: "Live Monitor →",
      hero_kicker: "Paris, France · EU Citizen · Available Q1 2027",
      hero_sub: "Public Affairs & Strategic Intelligence — Defense, Dual-Use & Critical Tech",
      hero_lead: "Hybrid policy, strategy, and automated-intelligence operator combining French public-sector experience (National Assembly, Prefecture of Hauts-de-Seine / France 2030) with international corporate environments (L’Oréal France, Puig Group). I pair executive-grade regulatory writing with autonomous Python, API, and OSINT pipelines built for decision-makers.",
      cta_monitor: "Open Live Monitor →",
      cta_brief: "Gallium / SiC Brief (PDF)",
      s1_title: "01 · Live Flagship Platform",
      s1_desc: "Self-updating daily procurement, awards (BOAMP, DECP, TED, UK FTS), EU grants (EDF/EDIP, Digital, Horizon), U.S. BIS / ITAR / DFARS, EUR-Lex, European Parliament & ANSSI CERT-FR monitor.",
      k_total: "Verified Signals",
      k_open: "Open Calls & Grants",
      k_val: "Disclosed EUR",
      k_reg: "BIS & EUR-Lex",
      dl1_t: "Defense & EDF/EDIP Calls →",
      dl1_d: "Active sovereign & EU defence procurement",
      dl2_t: "Contract Awards (Who Won) →",
      dl2_d: "BOAMP & TED winners + disclosed amounts",
      dl3_t: "U.S. BIS Export Controls →",
      dl3_d: "Critical minerals, quantum, space & Entity List",
      s2_title: "02 · Selected Work Samples (PDF)",
      sc1_pill: "2 PAGES · EN · PRIMARY-SOURCE VERIFIED",
      sc1_t: "Gallium & SiC Chokepoints — 2027 Executive Brief",
      sc1_d: "Distilled geoeconomic memo on U.S.–China export controls, 10 U.S.C. § 4872 (Dec 2027), and European wide-bandgap semiconductor exposure. Reconciled against SEC, USGS, U.S. Census, and EIB sources.",
      sc1_cta: "Open Brief PDF ↗",
      sc2_pill: "1 PAGE · EN & FR · SCOPED DELIVERABLES",
      sc2_t: "Automated Monitoring & OSINT Advisory Scopes",
      sc2_d: "Fixed-scope productized sheets showing how I deploy automated institutional tender pipelines (5-day delivery) and verified 72h regulatory/stakeholder briefs for advisory firms and industrials.",
      s3_title: "03 · Track Record & Profile",
      tr1_t: "French National Assembly",
      tr1_d: "Parliamentary Assistant (2025–2026). Briefs, corporate PA liaison, stakeholder mapping & automated monitoring.",
      tr2_t: "Prefecture / France 2030",
      tr2_d: "Policy Officer to the Prefect (2025). Green Industry roadmap, energy & industrial infrastructure memos.",
      tr3_t: "L’Oréal & Puig Group",
      tr3_d: "Corporate comms & regulatory watch across France and 7 international markets (2026).",
      tr4_t: "Sorbonne Nouvelle M2",
      tr4_d: "MA Political Economy (thesis on US–China wide-bandgap semis). FR / EN / ES bilingual · PT pro.",
    },
    fr: {
      nav_monitor: "Monitor live →",
      hero_kicker: "Paris, France · Citoyen UE · Disponible T1 2027",
      hero_sub: "Affaires publiques & Intelligence stratégique — Défense, Dual-Use & Tech critique",
      hero_lead: "Profil hybride alliant affaires publiques (Assemblée nationale, Préfecture des Hauts-de-Seine / France 2030) et grands groupes internationaux (L’Oréal France, Puig Group). Je combine écriture exécutive et pipelines autonomes Python, API & OSINT dédiés aux décideurs.",
      cta_monitor: "Ouvrir le Monitor live →",
      cta_brief: "Brief Gallium / SiC (PDF)",
      s1_title: "01 · Plateforme live principale",
      s1_desc: "Veille quotidienne automatisée : marchés & attributions (BOAMP, DECP, TED, UK FTS), subventions UE (EDF/EDIP, Digital, Horizon), U.S. BIS / ITAR / DFARS, EUR-Lex, Parlement européen & ANSSI CERT-FR.",
      k_total: "Signaux vérifiés",
      k_open: "Appels & Subv. ouverts",
      k_val: "Total EUR publié",
      k_reg: "BIS & EUR-Lex",
      dl1_t: "Appels Défense & EDF/EDIP →",
      dl1_d: "Marchés souverains et européens ouverts",
      dl2_t: "Attributions (Qui a gagné) →",
      dl2_d: "Lauréats BOAMP & TED + montants publiés",
      dl3_t: "Contrôles Export U.S. BIS →",
      dl3_d: "Minéraux critiques, quantique, spatial & Entity List",
      s2_title: "02 · Échantillons de travaux (PDF)",
      sc1_pill: "2 PAGES · EN · SOURCES PRIMAIRES VÉRIFIÉES",
      sc1_t: "Goulots Gallium & SiC — Brief Exécutif 2027",
      sc1_d: "Note géoéconomique sur les contrôles export US–Chine, 10 U.S.C. § 4872 (déc. 2027) et l’exposition européenne dans les semi-conducteurs grand gap (sources SEC, USGS, Census, BEI).",
      sc1_cta: "Ouvrir le Brief PDF ↗",
      sc2_pill: "1 PAGE · EN & FR · LIVRABLES CADRÉS",
      sc2_t: "Offres Veille Automatisée & Briefs OSINT",
      sc2_d: "Fiches de cadrage présentant le déploiement de pipelines institutionnels (5 jours) et de notes réglementaires/cartographies d’acteurs vérifiées (72 h) pour cabinets et industriels.",
      s3_title: "03 · Parcours & Formation",
      tr1_t: "Assemblée nationale",
      tr1_d: "Collaborateur parlementaire (2025–2026). Notes, liaison corporate PA, cartographie & veille automatisée.",
      tr2_t: "Préfecture / France 2030",
      tr2_d: "Chargé de mission auprès du Préfet (2025). Feuille de route Industrie verte, énergie & infrastructures.",
      tr3_t: "L’Oréal & Puig Group",
      tr3_d: "Communication corporate & veille réglementaire sur la France et 7 marchés internationaux (2026).",
      tr4_t: "Sorbonne Nouvelle M2",
      tr4_d: "Master Économie politique (mémoire semi-conducteurs US–Chine). FR / EN / ES bilingue · PT pro.",
    },
  };

  function fmtEur(n) {
    if (!n || n <= 0) return "—";
    if (n >= 1e9) return `€${(n / 1e9).toFixed(2)}B`;
    if (n >= 1e6) return `€${(n / 1e6).toFixed(1)}M`;
    return `€${Math.round(n / 1e3)}k`;
  }

  function apply() {
    document.documentElement.lang = lang;
    document.querySelectorAll("[data-i18n]").forEach((el) => { el.textContent = I18N[lang][el.dataset.i18n] || el.textContent; });
    document.querySelectorAll(".lang-btn").forEach((b) => b.classList.toggle("active", b.dataset.lang === lang));
    document.getElementById("dl-def").href = `index.html?tab=procurement&sector=Defense&sovereign=1&lang=${lang}`;
    document.getElementById("dl-awd").href = `index.html?tab=awards&lang=${lang}`;
    document.getElementById("dl-bis").href = `index.html?tab=regulatory&q=BIS&lang=${lang}`;
  }

  const health = STATS.source_health || [];
  const ok = health.filter((h) => h.status === "OK").length;
  document.getElementById("live-pill").textContent = `${ok}/${health.length || 8} APIs · Live`;
  document.getElementById("k-total").textContent = STATS.total_signals ?? "—";
  document.getElementById("k-open").textContent = STATS.open_or_active ?? "—";
  document.getElementById("k-val").textContent = fmtEur(STATS.disclosed_value_eur_total);
  document.getElementById("k-reg").textContent = STATS.regulatory_count ?? "—";

  document.querySelectorAll(".lang-btn").forEach((b) => b.addEventListener("click", () => {
    lang = b.dataset.lang;
    localStorage.setItem(LANG_KEY, lang);
    apply();
  }));
  apply();
})();
</script>
</body>
</html>
"""


def build_site() -> None:
    DOCS_DIR.mkdir(parents=True, exist_ok=True)
    signals = json.loads((DATA_DIR / "signals_live.json").read_text(encoding="utf-8"))
    stats = json.loads((DATA_DIR / "stats.json").read_text(encoding="utf-8"))
    editorial_path = DATA_DIR / "editorial_note.json"
    editorial = json.loads(editorial_path.read_text(encoding="utf-8")) if editorial_path.exists() else None

    data_payload = {"signals": signals, "stats": stats, "editorial": editorial}
    data_js = "window.SIGNAL_RADAR_DATA = " + json.dumps(data_payload, ensure_ascii=False) + ";\n"
    (DOCS_DIR / "data.js").write_text(data_js, encoding="utf-8")
    (DOCS_DIR / "index.html").write_text(HTML_TEMPLATE, encoding="utf-8")
    (DOCS_DIR / "portfolio.html").write_text(PORTFOLIO_TEMPLATE, encoding="utf-8")
    print(f"Built v4.1 EU-FR Defense & Tech Monitor + Portfolio -> {DOCS_DIR} ({len(signals)} signals, {len(data_js)} bytes data.js)")


if __name__ == "__main__":
    build_site()
