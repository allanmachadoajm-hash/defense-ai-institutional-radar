"""Build v2.4 Defense & Institutional Intelligence Terminal dashboard.

Reads:
- data/signals_live.json
- data/stats.json

Writes:
- docs/data.js  (works seamlessly on both http:// and file:// with zero CDN calls)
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
<title>SIGNAL RADAR // v2.4 — Defense &amp; Institutional Intelligence Terminal</title>
<style>
  :root {
    --bg: #05080F;
    --panel: #0A0F1A;
    --elev: #0E1523;
    --elev-hover: #141E30;
    --border: #172235;
    --border-bright: #25344E;
    --text: #CBD5E1;
    --strong: #F8FAFC;
    --muted: #7B8BA5;
    --dim: #4E5E78;
    --cyan: #22D3EE;
    --cyan-soft: rgba(34, 211, 238, 0.11);
    --emerald: #10B981;
    --emerald-soft: rgba(16, 185, 129, 0.12);
    --amber: #F59E0B;
    --amber-soft: rgba(245, 158, 11, 0.12);
    --crimson: #F43F5E;
    --crimson-soft: rgba(244, 63, 94, 0.12);
    --indigo: #818CF8;
    --indigo-soft: rgba(129, 140, 248, 0.12);
    --blue: #3B82F6;
    --blue-soft: rgba(59, 130, 246, 0.12);
    --mono: ui-monospace, SFMono-Regular, "JetBrains Mono", Menlo, Consolas, monospace;
    --sans: "Inter", -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
    --row-py: 7px;
  }
  body.density-comfortable { --row-py: 11px; }

  * { box-sizing: border-box; margin: 0; padding: 0; }
  html, body {
    height: 100%;
    background: var(--bg);
    color: var(--text);
    font-family: var(--sans);
    font-size: 13px;
    line-height: 1.4;
    -webkit-font-smoothing: antialiased;
    overflow: hidden;
  }
  body {
    background-image:
      linear-gradient(rgba(34, 211, 238, 0.018) 1px, transparent 1px),
      linear-gradient(90deg, rgba(34, 211, 238, 0.018) 1px, transparent 1px);
    background-size: 28px 28px;
  }
  .num { font-family: var(--mono); font-variant-numeric: tabular-nums; }
  button, select, input { font-family: inherit; color: inherit; }

  /* Shell */
  .app {
    display: grid;
    grid-template-rows: 36px 28px 1fr;
    height: 100vh;
    width: 100vw;
  }

  /* Top Telemetry Ribbon */
  .ribbon {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 12px;
    padding: 0 12px;
    background: #070B14;
    border-bottom: 1px solid var(--border);
    z-index: 20;
  }
  .ribbon-left, .ribbon-right {
    display: flex;
    align-items: center;
    gap: 10px;
    min-width: 0;
  }
  .sys-badge {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    font-family: var(--mono);
    font-size: 10.5px;
    font-weight: 700;
    letter-spacing: 0.06em;
    color: var(--emerald);
    background: var(--emerald-soft);
    border: 1px solid rgba(16, 185, 129, 0.35);
    padding: 2px 7px;
    border-radius: 3px;
    white-space: nowrap;
  }
  .pulse {
    width: 6px; height: 6px; border-radius: 50%;
    background: var(--emerald);
    box-shadow: 0 0 8px var(--emerald);
    animation: blink 2s ease-in-out infinite;
  }
  @keyframes blink { 0%, 100% { opacity: 1; } 50% { opacity: 0.35; } }
  .tel-item {
    font-family: var(--mono);
    font-size: 10.5px;
    color: var(--muted);
    white-space: nowrap;
  }
  .tel-item strong { color: var(--strong); font-weight: 600; }
  .tel-sep { color: var(--dim); }

  .ctrl-btn {
    display: inline-flex;
    align-items: center;
    gap: 5px;
    height: 24px;
    padding: 0 8px;
    font-family: var(--mono);
    font-size: 10.5px;
    font-weight: 600;
    background: var(--panel);
    border: 1px solid var(--border-bright);
    color: var(--text);
    border-radius: 4px;
    cursor: pointer;
    white-space: nowrap;
  }
  .ctrl-btn:hover { border-color: var(--cyan); color: var(--cyan); }
  .ctrl-btn.primary {
    background: var(--cyan-soft);
    border-color: rgba(34, 211, 238, 0.45);
    color: var(--cyan);
  }
  .kbd {
    font-family: var(--mono);
    font-size: 9.5px;
    color: var(--muted);
    background: #05080F;
    border: 1px solid var(--border-bright);
    padding: 0 4px;
    border-radius: 3px;
  }

  /* Dropdown Export */
  .export-wrap { position: relative; }
  .export-menu {
    position: absolute;
    right: 0;
    top: 28px;
    width: 190px;
    background: var(--elev);
    border: 1px solid var(--border-bright);
    border-radius: 4px;
    box-shadow: 0 14px 30px rgba(0, 0, 0, 0.65);
    display: none;
    flex-direction: column;
    z-index: 60;
    padding: 4px;
  }
  .export-menu.open { display: flex; }
  .export-menu button {
    text-align: left;
    background: transparent;
    border: none;
    padding: 6px 8px;
    font-family: var(--mono);
    font-size: 11px;
    color: var(--text);
    border-radius: 3px;
    cursor: pointer;
  }
  .export-menu button:hover { background: var(--cyan-soft); color: var(--cyan); }

  /* Ticker */
  .ticker {
    display: flex;
    align-items: center;
    background: #090E18;
    border-bottom: 1px solid var(--border);
    overflow: hidden;
    font-family: var(--mono);
    font-size: 10.5px;
  }
  .ticker-tag {
    position: relative;
    z-index: 2;
    flex-shrink: 0;
    height: 100%;
    display: flex;
    align-items: center;
    padding: 0 10px;
    background: #1B0F18;
    color: #FDA4AF;
    border-right: 1px solid var(--border);
    font-weight: 700;
    letter-spacing: 0.06em;
  }
  .ticker-viewport {
    flex: 1;
    min-width: 0;
    overflow: hidden;
  }
  .ticker-track {
    display: flex;
    align-items: center;
    gap: 24px;
    white-space: nowrap;
    padding-left: 16px;
    animation: scroll-ticker 60s linear infinite;
  }
  .ticker:hover .ticker-track { animation-play-state: paused; }
  @keyframes scroll-ticker {
    0% { transform: translateX(0); }
    100% { transform: translateX(-50%); }
  }
  .tick-item {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    color: var(--text);
    cursor: pointer;
    background: transparent;
    border: none;
    font-family: var(--mono);
    font-size: 10.5px;
  }
  .tick-item:hover { color: var(--cyan); }
  .tick-score { color: var(--emerald); font-weight: 700; }

  /* Body Layout */
  .workspace {
    display: grid;
    grid-template-columns: 236px 1fr;
    min-height: 0;
    overflow: hidden;
  }

  /* Sidebar */
  .sidebar {
    background: #070B14;
    border-right: 1px solid var(--border);
    display: flex;
    flex-direction: column;
    min-height: 0;
    overflow-y: auto;
  }
  .brand-box {
    display: flex;
    align-items: center;
    gap: 10px;
    padding: 12px 14px;
    border-bottom: 1px solid var(--border);
  }
  .brand-name {
    font-family: var(--mono);
    font-size: 12.5px;
    font-weight: 800;
    letter-spacing: 0.06em;
    color: var(--strong);
  }
  .brand-name span { color: var(--cyan); }
  .brand-ver {
    font-family: var(--mono);
    font-size: 9.5px;
    color: var(--muted);
    letter-spacing: 0.05em;
  }
  .nav-group { padding: 10px 10px 6px; }
  .nav-label {
    font-family: var(--mono);
    font-size: 9.5px;
    text-transform: uppercase;
    letter-spacing: 0.1em;
    color: var(--dim);
    padding: 0 6px 6px;
  }
  .nav-btn {
    width: 100%;
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 8px;
    padding: 7px 8px;
    margin-bottom: 2px;
    background: transparent;
    border: 1px solid transparent;
    border-radius: 4px;
    color: var(--muted);
    font-size: 12px;
    font-weight: 500;
    cursor: pointer;
    text-align: left;
  }
  .nav-btn:hover { background: var(--elev); color: var(--strong); }
  .nav-btn.active {
    background: var(--cyan-soft);
    border-color: rgba(34, 211, 238, 0.35);
    color: var(--strong);
    font-weight: 600;
  }
  .nav-btn .idx {
    font-family: var(--mono);
    font-size: 10px;
    color: var(--cyan);
    margin-right: 4px;
  }
  .wl-count {
    font-family: var(--mono);
    font-size: 10px;
    color: var(--muted);
    background: var(--panel);
    border: 1px solid var(--border);
    padding: 0 5px;
    border-radius: 3px;
    font-variant-numeric: tabular-nums;
  }
  .nav-btn.active .wl-count { color: var(--cyan); border-color: rgba(34, 211, 238, 0.35); }

  .sidebar-health {
    margin-top: auto;
    padding: 10px 12px;
    border-top: 1px solid var(--border);
    background: #060911;
  }
  .sh-row {
    display: flex;
    align-items: center;
    justify-content: space-between;
    font-family: var(--mono);
    font-size: 10px;
    padding: 3px 0;
    color: var(--muted);
  }
  .sh-ok { color: var(--emerald); font-weight: 700; }
  .sh-warn { color: var(--amber); font-weight: 700; }

  /* Main viewport */
  .main {
    min-width: 0;
    min-height: 0;
    overflow-y: auto;
    padding: 14px 16px 24px;
  }
  .main.explorer-mode {
    padding: 0;
    overflow: hidden;
    display: flex;
    flex-direction: column;
  }
  .view { display: none; }
  .view.active { display: block; }
  .view.active.explorer-view {
    display: grid;
    grid-template-columns: 1fr 390px;
    height: 100%;
    min-height: 0;
    overflow: hidden;
  }

  /* View Headers */
  .vh {
    display: flex;
    align-items: flex-end;
    justify-content: space-between;
    gap: 12px;
    margin-bottom: 12px;
    padding-bottom: 8px;
    border-bottom: 1px solid var(--border);
  }
  .vh-kicker {
    font-family: var(--mono);
    font-size: 10px;
    color: var(--cyan);
    letter-spacing: 0.1em;
    text-transform: uppercase;
  }
  .vh h1 {
    font-size: 17px;
    font-weight: 700;
    color: var(--strong);
    letter-spacing: -0.01em;
  }
  .vh-sub { font-size: 11.5px; color: var(--muted); }

  /* KPI Grid */
  .kpi-grid {
    display: grid;
    grid-template-columns: repeat(6, 1fr);
    gap: 8px;
    margin-bottom: 12px;
  }
  .kpi {
    background: var(--panel);
    border: 1px solid var(--border);
    border-top: 2px solid var(--cyan);
    border-radius: 4px;
    padding: 9px 11px;
  }
  .kpi.emerald { border-top-color: var(--emerald); }
  .kpi.amber { border-top-color: var(--amber); }
  .kpi.crimson { border-top-color: var(--crimson); }
  .kpi.indigo { border-top-color: var(--indigo); }
  .kpi-k {
    font-family: var(--mono);
    font-size: 9.5px;
    text-transform: uppercase;
    letter-spacing: 0.06em;
    color: var(--muted);
  }
  .kpi-v {
    font-family: var(--mono);
    font-size: 21px;
    font-weight: 800;
    color: var(--strong);
    line-height: 1.2;
    margin-top: 2px;
    font-variant-numeric: tabular-nums;
  }
  .kpi-n { font-size: 10.5px; color: var(--dim); margin-top: 1px; }

  /* Panels */
  .panel {
    background: var(--panel);
    border: 1px solid var(--border);
    border-radius: 5px;
    overflow: hidden;
  }
  .panel-hd {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 8px;
    padding: 8px 12px;
    background: #080D17;
    border-bottom: 1px solid var(--border);
    font-family: var(--mono);
    font-size: 10.5px;
    font-weight: 700;
    letter-spacing: 0.07em;
    text-transform: uppercase;
    color: var(--strong);
  }
  .panel-hd .meta { color: var(--muted); font-weight: 500; font-size: 10px; }
  .panel-bd { padding: 11px 12px; }

  .cc-grid {
    display: grid;
    grid-template-columns: 1.35fr 1fr;
    gap: 10px;
    margin-bottom: 10px;
  }
  .map-wrap {
    position: relative;
    background: #060A12;
    border: 1px solid var(--border);
    border-radius: 4px;
    overflow: hidden;
  }
  .map-tooltip {
    position: absolute;
    pointer-events: none;
    background: rgba(10, 15, 26, 0.96);
    border: 1px solid var(--cyan);
    color: var(--strong);
    padding: 5px 8px;
    border-radius: 4px;
    font-family: var(--mono);
    font-size: 10.5px;
    display: none;
    z-index: 10;
  }
  .geo-node { cursor: pointer; transition: transform 0.15s; transform-box: fill-box; transform-origin: center; }
  .geo-node:hover { filter: brightness(1.35); }

  /* Urgency list */
  .urg-item {
    display: grid;
    grid-template-columns: 54px 1fr 48px;
    gap: 8px;
    align-items: center;
    padding: 6px 0;
    border-bottom: 1px solid rgba(23, 34, 53, 0.8);
    cursor: pointer;
  }
  .urg-item:last-child { border-bottom: none; }
  .urg-item:hover .urg-title { color: var(--cyan); }
  .urg-d {
    font-family: var(--mono);
    font-size: 10.5px;
    font-weight: 700;
    text-align: center;
    padding: 2px 4px;
    border-radius: 3px;
  }
  .urg-crit { background: var(--crimson-soft); color: #FDA4AF; border: 1px solid rgba(244,63,94,0.35); }
  .urg-warn { background: var(--amber-soft); color: #FCD34D; border: 1px solid rgba(245,158,11,0.35); }
  .urg-ok   { background: var(--cyan-soft); color: #67E8F9; border: 1px solid rgba(34,211,238,0.3); }
  .urg-title {
    font-size: 11.5px;
    color: var(--strong);
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
  }
  .urg-sub { font-size: 10px; color: var(--muted); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }

  /* Tables */
  table { width: 100%; border-collapse: collapse; text-align: left; }
  thead th {
    position: sticky;
    top: 0;
    z-index: 5;
    background: #080D17;
    color: var(--muted);
    font-family: var(--mono);
    font-size: 10px;
    text-transform: uppercase;
    letter-spacing: 0.06em;
    padding: 8px 9px;
    border-bottom: 1px solid var(--border);
    white-space: nowrap;
    cursor: pointer;
    user-select: none;
  }
  thead th:hover { color: var(--cyan); }
  tbody tr {
    border-bottom: 1px solid rgba(23, 34, 53, 0.72);
    cursor: pointer;
    transition: background 0.1s;
  }
  tbody tr:hover { background: var(--elev); }
  tbody tr.selected { background: rgba(34, 211, 238, 0.09); box-shadow: inset 2px 0 0 var(--cyan); }
  tbody td { padding: var(--row-py) 9px; vertical-align: middle; font-size: 12px; }

  .score-cell { display: flex; flex-direction: column; gap: 3px; width: 48px; }
  .score-pill {
    font-family: var(--mono);
    font-size: 11px;
    font-weight: 700;
    text-align: center;
    padding: 1px 4px;
    border-radius: 3px;
  }
  .s-high { background: var(--emerald-soft); color: #34D399; border: 1px solid rgba(16,185,129,0.38); }
  .s-mid  { background: var(--cyan-soft); color: #67E8F9; border: 1px solid rgba(34,211,238,0.35); }
  .s-low  { background: var(--amber-soft); color: #FCD34D; border: 1px solid rgba(245,158,11,0.32); }
  .micro-bar { height: 2px; background: #172235; border-radius: 2px; overflow: hidden; }
  .micro-bar span { display: block; height: 100%; }

  .badge {
    display: inline-block;
    font-family: var(--mono);
    font-size: 9.5px;
    font-weight: 700;
    padding: 2px 5px;
    border-radius: 3px;
    white-space: nowrap;
  }
  .b-BOAMP { background: var(--blue-soft); color: #60A5FA; border: 1px solid rgba(59,130,246,0.35); }
  .b-TED   { background: var(--indigo-soft); color: #A5B4FC; border: 1px solid rgba(129,140,248,0.35); }
  .b-INSTITUTIONAL { background: var(--amber-soft); color: #FCD34D; border: 1px solid rgba(245,158,11,0.35); }
  .b-cc { background: #111A2B; color: #E2E8F0; border: 1px solid var(--border-bright); }
  .b-sec { background: rgba(148,163,184,0.08); color: #CBD5E1; border: 1px solid rgba(148,163,184,0.2); }

  .star-btn {
    background: transparent;
    border: none;
    font-size: 14px;
    color: var(--dim);
    cursor: pointer;
    line-height: 1;
  }
  .star-btn.saved { color: var(--amber); }
  .t-title { font-weight: 600; color: var(--strong); display: -webkit-box; -webkit-line-clamp: 1; -webkit-box-orient: vertical; overflow: hidden; }
  .t-buyer { font-size: 10.5px; color: var(--muted); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; max-width: 420px; }

  /* Explorer Split Pane */
  .explorer-left {
    display: flex;
    flex-direction: column;
    min-width: 0;
    min-height: 0;
    border-right: 1px solid var(--border);
  }
  .filter-bar {
    padding: 10px 12px;
    background: #080D17;
    border-bottom: 1px solid var(--border);
    display: flex;
    flex-direction: column;
    gap: 8px;
  }
  .fb-row {
    display: flex;
    align-items: center;
    gap: 8px;
    flex-wrap: wrap;
  }
  .search-input {
    flex: 1 1 220px;
    background: var(--bg);
    border: 1px solid var(--border-bright);
    color: var(--strong);
    padding: 6px 10px;
    border-radius: 4px;
    font-size: 12px;
    outline: none;
  }
  .search-input:focus { border-color: var(--cyan); }
  .f-select {
    background: var(--bg);
    border: 1px solid var(--border-bright);
    color: var(--text);
    padding: 5px 8px;
    border-radius: 4px;
    font-family: var(--mono);
    font-size: 11px;
    outline: none;
  }
  .chip {
    background: var(--bg);
    border: 1px solid var(--border-bright);
    color: var(--muted);
    padding: 3px 8px;
    border-radius: 3px;
    font-family: var(--mono);
    font-size: 10.5px;
    cursor: pointer;
  }
  .chip.active { background: var(--cyan-soft); border-color: var(--cyan); color: var(--cyan); font-weight: 700; }
  .range-wrap { display: inline-flex; align-items: center; gap: 6px; font-family: var(--mono); font-size: 10.5px; color: var(--muted); }
  .range-wrap input[type=range] { width: 80px; accent-color: var(--cyan); }
  .table-scroll { flex: 1; overflow: auto; min-height: 0; }

  /* Right Docked Inspector */
  .inspector {
    background: #070B14;
    display: flex;
    flex-direction: column;
    min-height: 0;
    overflow: hidden;
  }
  .insp-hd {
    padding: 10px 14px;
    border-bottom: 1px solid var(--border);
    display: flex;
    align-items: center;
    justify-content: space-between;
    background: #090E19;
  }
  .insp-bd { flex: 1; overflow-y: auto; padding: 14px; }
  .insp-ft {
    padding: 10px 14px;
    border-top: 1px solid var(--border);
    background: #060911;
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 6px;
  }
  .insp-title { font-size: 14.5px; font-weight: 700; color: var(--strong); line-height: 1.35; margin: 8px 0 12px; }
  .meta-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 6px; margin-bottom: 12px; }
  .meta-box { background: var(--panel); border: 1px solid var(--border); border-radius: 4px; padding: 7px 9px; }
  .meta-k { font-family: var(--mono); font-size: 9px; text-transform: uppercase; letter-spacing: 0.08em; color: var(--dim); }
  .meta-v { font-size: 11.5px; color: var(--strong); font-weight: 600; margin-top: 2px; word-break: break-word; }
  .box { background: var(--panel); border: 1px solid var(--border); border-radius: 4px; padding: 10px 11px; margin-bottom: 10px; }
  .box-k { font-family: var(--mono); font-size: 9.5px; text-transform: uppercase; letter-spacing: 0.08em; color: var(--cyan); margin-bottom: 7px; }
  .bd-row { display: grid; grid-template-columns: 112px 1fr 34px; align-items: center; gap: 8px; margin-bottom: 5px; font-family: var(--mono); font-size: 10.5px; }
  .bd-bar { height: 5px; background: #141E30; border-radius: 2px; overflow: hidden; }
  .bd-fill { height: 100%; background: linear-gradient(90deg, #06B6D4, #3B82F6); }
  .raw-pre {
    background: #04070D;
    border: 1px solid var(--border);
    padding: 8px;
    border-radius: 4px;
    font-family: var(--mono);
    font-size: 10px;
    color: #93C5FD;
    overflow-x: auto;
    white-space: pre-wrap;
    word-break: break-word;
    margin-top: 6px;
    display: none;
  }
  .raw-pre.open { display: block; }

  /* Analytics */
  .an-grid { display: grid; grid-template-columns: 1.25fr 1fr; gap: 10px; margin-bottom: 10px; }
  .hm-table th, .hm-table td { text-align: center; padding: 6px 5px; font-family: var(--mono); font-size: 10.5px; cursor: default; }
  .hm-table th:first-child, .hm-table td:first-child { text-align: left; }
  .hm-cell { border-radius: 3px; font-weight: 700; cursor: pointer !important; }
  .hm-cell:hover { outline: 1px solid var(--cyan); }
  .funnel-row { display: grid; grid-template-columns: 140px 1fr 56px; align-items: center; gap: 10px; margin-bottom: 8px; font-family: var(--mono); font-size: 11px; }
  .funnel-bar { height: 16px; background: #0B1220; border: 1px solid var(--border); border-radius: 3px; overflow: hidden; }
  .funnel-fill { height: 100%; display: flex; align-items: center; padding-left: 6px; font-size: 9.5px; color: #05080F; font-weight: 800; }

  /* Command Palette */
  .cmdk-bg {
    position: fixed; inset: 0;
    background: rgba(2, 6, 14, 0.78);
    backdrop-filter: blur(4px);
    display: none;
    align-items: flex-start;
    justify-content: center;
    padding-top: 12vh;
    z-index: 200;
  }
  .cmdk-bg.open { display: flex; }
  .cmdk {
    width: min(620px, 92vw);
    background: #0A101D;
    border: 1px solid var(--border-bright);
    border-radius: 7px;
    box-shadow: 0 28px 60px rgba(0, 0, 0, 0.75);
    overflow: hidden;
  }
  .cmdk input {
    width: 100%;
    padding: 13px 16px;
    background: #070B14;
    border: none;
    border-bottom: 1px solid var(--border);
    color: var(--strong);
    font-size: 13.5px;
    outline: none;
  }
  .cmdk-list { max-height: 360px; overflow-y: auto; padding: 6px; }
  .cmdk-item {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 10px;
    padding: 8px 10px;
    border-radius: 4px;
    cursor: pointer;
    font-size: 12px;
    color: var(--text);
  }
  .cmdk-item.active, .cmdk-item:hover { background: var(--cyan-soft); color: var(--strong); }
  .cmdk-cat { font-family: var(--mono); font-size: 9.5px; color: var(--cyan); text-transform: uppercase; letter-spacing: 0.06em; }

  .toast {
    position: fixed;
    right: 18px;
    bottom: 18px;
    background: #065F46;
    border: 1px solid var(--emerald);
    color: #ECFDF5;
    padding: 7px 12px;
    border-radius: 4px;
    font-family: var(--mono);
    font-size: 11px;
    opacity: 0;
    transform: translateY(8px);
    transition: all 0.2s;
    pointer-events: none;
    z-index: 300;
  }
  .toast.show { opacity: 1; transform: translateY(0); }

  @media (max-width: 1120px) {
    .workspace { grid-template-columns: 1fr; }
    .sidebar { display: none; }
    .kpi-grid { grid-template-columns: repeat(3, 1fr); }
    .cc-grid, .an-grid { grid-template-columns: 1fr; }
    .view.active.explorer-view { grid-template-columns: 1fr; }
    .inspector { display: none; }
  }
</style>
</head>
<body>
<div class="app">
  <!-- TOP TELEMETRY RIBBON -->
  <header class="ribbon">
    <div class="ribbon-left">
      <span class="sys-badge"><span class="pulse"></span>FEEDS NOMINAL</span>
      <span class="tel-item">SYNC: <strong id="tel-sync">—</strong></span>
      <span class="tel-sep">|</span>
      <span class="tel-item">CRON: <strong>MON 07:00 CET</strong></span>
      <span class="tel-sep">|</span>
      <span class="tel-item">PIPELINE: <strong id="tel-yield">—</strong></span>
    </div>
    <div class="ribbon-right">
      <button class="ctrl-btn" id="cmdk-open">⌘K COMMAND <span class="kbd">Ctrl+K</span></button>
      <button class="ctrl-btn" id="density-toggle" title="Toggle row density">DENSITY: COMPACT</button>
      <div class="export-wrap">
        <button class="ctrl-btn primary" id="export-toggle">EXPORT ▾</button>
        <div class="export-menu" id="export-menu">
          <button id="exp-csv">Export Filtered CSV</button>
          <button id="exp-json">Export Filtered JSON</button>
          <button id="exp-md">Export Executive Digest (.md)</button>
        </div>
      </div>
    </div>
  </header>

  <!-- PRIORITY TICKER -->
  <div class="ticker">
    <div class="ticker-tag">PRIORITY FEED</div>
    <div class="ticker-viewport"><div class="ticker-track" id="ticker-track"></div></div>
  </div>

  <!-- WORKSPACE -->
  <div class="workspace">
    <!-- SIDEBAR -->
    <aside class="sidebar">
      <div class="brand-box">
        <svg width="28" height="28" viewBox="0 0 28 28" fill="none" aria-hidden="true">
          <rect x="1" y="1" width="26" height="26" rx="5" fill="#0A1628" stroke="#22D3EE" stroke-opacity="0.5"/>
          <circle cx="14" cy="14" r="9" stroke="#22D3EE" stroke-opacity="0.3" stroke-width="1"/>
          <circle cx="14" cy="14" r="5" stroke="#22D3EE" stroke-opacity="0.55" stroke-width="1"/>
          <line x1="14" y1="14" x2="21" y2="8" stroke="#22D3EE" stroke-width="1.5"/>
          <circle cx="14" cy="14" r="1.8" fill="#10B981"/>
          <circle cx="19" cy="10" r="1.6" fill="#F43F5E"/>
        </svg>
        <div>
          <div class="brand-name">SIGNAL<span>RADAR</span></div>
          <div class="brand-ver">EU/FR TERMINAL // v2.4</div>
        </div>
      </div>

      <div class="nav-group">
        <div class="nav-label">Workstation Views</div>
        <button class="nav-btn active" data-view="command"><span><span class="idx">01</span>Command Center</span></button>
        <button class="nav-btn" data-view="explorer"><span><span class="idx">02</span>Signal Explorer</span><span class="wl-count" id="nav-exp-count">0</span></button>
        <button class="nav-btn" data-view="analytics"><span><span class="idx">03</span>Geo &amp; Analytics</span></button>
        <button class="nav-btn" data-view="audit"><span><span class="idx">04</span>Pipeline &amp; Audit</span></button>
      </div>

      <div class="nav-group">
        <div class="nav-label">Live Watchlists</div>
        <button class="nav-btn wl-btn" data-wl="high"><span>High Priority (≥70)</span><span class="wl-count" id="wl-high">0</span></button>
        <button class="nav-btn wl-btn" data-wl="urgent"><span>Urgent Deadlines (≤21d)</span><span class="wl-count" id="wl-urgent">0</span></button>
        <button class="nav-btn wl-btn" data-wl="defense"><span>Defense, Drones &amp; C-UAS</span><span class="wl-count" id="wl-defense">0</span></button>
        <button class="nav-btn wl-btn" data-wl="semi"><span>Semiconductors &amp; RF</span><span class="wl-count" id="wl-semi">0</span></button>
        <button class="nav-btn wl-btn" data-wl="ai"><span>AI, Cyber &amp; Cloud</span><span class="wl-count" id="wl-ai">0</span></button>
        <button class="nav-btn wl-btn" data-wl="energy"><span>France 2030 &amp; Energy</span><span class="wl-count" id="wl-energy">0</span></button>
        <button class="nav-btn wl-btn" data-wl="saved"><span>★ Shortlist (Saved)</span><span class="wl-count" id="wl-saved">0</span></button>
      </div>

      <div class="sidebar-health" id="sidebar-health">
        <div class="nav-label" style="padding:0 0 5px;">Source Telemetry</div>
      </div>
    </aside>

    <!-- MAIN -->
    <main class="main" id="main-area">
      <!-- VIEW 1: COMMAND CENTER -->
      <section class="view active" id="view-command">
        <div class="vh">
          <div>
            <div class="vh-kicker">01 // Strategic Situation Overview</div>
            <h1>EU &amp; French Institutional Command Center</h1>
          </div>
          <div class="vh-sub num" id="cc-subtitle">Verified primary sources · Zero PII · Autonomous weekly ingestion</div>
        </div>

        <div class="kpi-grid" id="cc-kpis"></div>

        <div class="cc-grid">
          <div class="panel">
            <div class="panel-hd">
              <span>European Geo-Node Footprint</span>
              <span class="meta">Click any node to filter Signal Explorer</span>
            </div>
            <div class="panel-bd">
              <div class="map-wrap">
                <svg id="eu-map" viewBox="0 0 640 310" width="100%" height="260" aria-label="European tender node distribution"></svg>
                <div class="map-tooltip" id="map-tooltip"></div>
              </div>
            </div>
          </div>

          <div class="panel">
            <div class="panel-hd">
              <span>Deadline Urgency &amp; Horizon</span>
              <span class="meta" id="urg-meta">Active response windows</span>
            </div>
            <div class="panel-bd">
              <svg id="horizon-svg" viewBox="0 0 420 74" width="100%" height="74"></svg>
              <div style="margin-top:8px;" id="urgent-list"></div>
            </div>
          </div>
        </div>

        <div class="panel">
          <div class="panel-hd">
            <span>Top Priority Signals (Live Score Ranking)</span>
            <button class="ctrl-btn" id="jump-explorer">OPEN FULL EXPLORER →</button>
          </div>
          <div style="overflow-x:auto;">
            <table>
              <thead>
                <tr>
                  <th style="width:62px;">Score</th>
                  <th style="width:108px;">Source</th>
                  <th style="width:52px;">CC</th>
                  <th>Title &amp; Contracting Authority</th>
                  <th style="width:170px;">Sector</th>
                  <th style="width:104px;">Deadline</th>
                </tr>
              </thead>
              <tbody id="cc-top-body"></tbody>
            </table>
          </div>
        </div>
      </section>

      <!-- VIEW 2: SIGNAL EXPLORER -->
      <section class="view explorer-view" id="view-explorer">
        <div class="explorer-left">
          <div class="filter-bar">
            <div class="fb-row">
              <input id="search-input" class="search-input" type="text" placeholder="Search titles, buyers, tags, IDs... (press /)" autocomplete="off">
              <select id="sector-select" class="f-select"></select>
              <select id="country-select" class="f-select"></select>
              <select id="sort-select" class="f-select">
                <option value="score_desc">Sort: Score ↓</option>
                <option value="date_desc">Sort: Published ↓</option>
                <option value="deadline_asc">Sort: Deadline ↑</option>
              </select>
            </div>
            <div class="fb-row">
              <div id="source-chips" style="display:flex;gap:5px;flex-wrap:wrap;"></div>
              <div id="status-chips" style="display:flex;gap:5px;">
                <button class="chip active" data-st="ALL">ALL</button>
                <button class="chip" data-st="OPEN">OPEN</button>
                <button class="chip" data-st="SAVED">★ SAVED</button>
              </div>
              <div class="range-wrap">
                MIN SCORE: <strong id="min-score-val" style="color:var(--cyan);">0</strong>
                <input id="min-score" type="range" min="0" max="85" step="5" value="0">
              </div>
              <span class="tel-item" style="margin-left:auto;">MATCHING: <strong id="match-count">0</strong></span>
              <button class="ctrl-btn" id="reset-filters">RESET</button>
            </div>
          </div>

          <div class="table-scroll">
            <table>
              <thead>
                <tr>
                  <th style="width:32px;">★</th>
                  <th style="width:58px;">Score</th>
                  <th style="width:100px;">Source</th>
                  <th style="width:48px;">CC</th>
                  <th>Signal / Buyer</th>
                  <th style="width:140px;">Sector</th>
                  <th style="width:94px;">Published</th>
                  <th style="width:98px;">Deadline</th>
                </tr>
              </thead>
              <tbody id="exp-body"></tbody>
            </table>
          </div>
        </div>

        <aside class="inspector" id="inspector">
          <div class="insp-hd">
            <span class="tel-item" style="color:var(--cyan);font-weight:700;">INTELLIGENCE INSPECTOR</span>
            <span class="tel-item" id="insp-id">—</span>
          </div>
          <div class="insp-bd" id="insp-body"></div>
          <div class="insp-ft" id="insp-footer"></div>
        </aside>
      </section>

      <!-- VIEW 3: GEO & ANALYTICS -->
      <section class="view" id="view-analytics">
        <div class="vh">
          <div>
            <div class="vh-kicker">03 // Cross-Border Quantitative Breakdown</div>
            <h1>Geographic &amp; Sectoral Analytics</h1>
          </div>
          <div class="vh-sub">Click any matrix cell to drill directly into Signal Explorer</div>
        </div>

        <div class="an-grid">
          <div class="panel">
            <div class="panel-hd">
              <span>Country × Sector Intensity Matrix</span>
              <span class="meta">Interactive drill-down</span>
            </div>
            <div class="panel-bd" style="overflow-x:auto;">
              <table class="hm-table" id="heatmap-table"></table>
            </div>
          </div>

          <div class="panel">
            <div class="panel-hd">
              <span>Relevance Score Distribution</span>
              <span class="meta" id="hist-meta">Mean: —</span>
            </div>
            <div class="panel-bd">
              <svg id="hist-svg" viewBox="0 0 460 220" width="100%" height="220"></svg>
            </div>
          </div>
        </div>

        <div class="an-grid">
          <div class="panel">
            <div class="panel-hd">
              <span>Top Contracting Authorities &amp; Sources</span>
              <span class="meta">Live signal volume</span>
            </div>
            <div class="panel-bd" id="buyers-list"></div>
          </div>

          <div class="panel">
            <div class="panel-hd">
              <span>Ingestion &amp; OPSEC Funnel Telemetry</span>
              <span class="meta">Deterministic pipeline yield</span>
            </div>
            <div class="panel-bd" id="funnel-box"></div>
          </div>
        </div>
      </section>

      <!-- VIEW 4: PIPELINE & AUDIT -->
      <section class="view" id="view-audit">
        <div class="vh">
          <div>
            <div class="vh-kicker">04 // Architecture, Telemetry &amp; Verification</div>
            <h1>Pipeline Engineering &amp; Primary-Source Audit</h1>
          </div>
          <div class="vh-sub">100% open public APIs · Zero PII · GitHub Actions weekly refresh</div>
        </div>

        <div class="panel" style="margin-bottom:10px;">
          <div class="panel-hd">
            <span>End-to-End Ingestion &amp; Hosting Architecture</span>
            <span class="meta">Zero-Touch Autonomous Workflow</span>
          </div>
          <div class="panel-bd">
            <svg viewBox="0 0 980 124" width="100%" height="124">
              <defs>
                <marker id="arr" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto">
                  <path d="M0,1 L9,5 L0,9 Z" fill="#22D3EE"/>
                </marker>
              </defs>
              <rect x="10" y="18" width="155" height="88" rx="5" fill="#0B1322" stroke="#3B82F6"/>
              <text x="87" y="42" fill="#60A5FA" font-family="monospace" font-size="11" font-weight="700" text-anchor="middle">PUBLIC APIS</text>
              <text x="87" y="61" fill="#CBD5E1" font-family="monospace" font-size="10" text-anchor="middle">BOAMP OpenData</text>
              <text x="87" y="76" fill="#CBD5E1" font-family="monospace" font-size="10" text-anchor="middle">TED Europa v3</text>
              <text x="87" y="91" fill="#CBD5E1" font-family="monospace" font-size="10" text-anchor="middle">data.gouv.fr</text>

              <line x1="165" y1="62" x2="195" y2="62" stroke="#22D3EE" stroke-width="1.5" marker-end="url(#arr)"/>
              <rect x="198" y="18" width="155" height="88" rx="5" fill="#0B1322" stroke="#22D3EE"/>
              <text x="275" y="42" fill="#22D3EE" font-family="monospace" font-size="11" font-weight="700" text-anchor="middle">NORMALIZE &amp; DEDUP</text>
              <text x="275" y="62" fill="#CBD5E1" font-family="monospace" font-size="10" text-anchor="middle">Unified JSON schema</text>
              <text x="275" y="77" fill="#CBD5E1" font-family="monospace" font-size="10" text-anchor="middle">URL / ID fingerprint</text>
              <text x="275" y="92" fill="#CBD5E1" font-family="monospace" font-size="10" text-anchor="middle">Country ISO-3 map</text>

              <line x1="353" y1="62" x2="383" y2="62" stroke="#22D3EE" stroke-width="1.5" marker-end="url(#arr)"/>
              <rect x="386" y="18" width="155" height="88" rx="5" fill="#0B1322" stroke="#818CF8"/>
              <text x="463" y="42" fill="#A5B4FC" font-family="monospace" font-size="11" font-weight="700" text-anchor="middle">4-FACTOR SCORER</text>
              <text x="463" y="62" fill="#CBD5E1" font-family="monospace" font-size="10" text-anchor="middle">Keyword fit (35 pts)</text>
              <text x="463" y="77" fill="#CBD5E1" font-family="monospace" font-size="10" text-anchor="middle">Recency &amp; Window</text>
              <text x="463" y="92" fill="#CBD5E1" font-family="monospace" font-size="10" text-anchor="middle">Source priority</text>

              <line x1="541" y1="62" x2="571" y2="62" stroke="#22D3EE" stroke-width="1.5" marker-end="url(#arr)"/>
              <rect x="574" y="18" width="155" height="88" rx="5" fill="#0B1322" stroke="#10B981"/>
              <text x="651" y="42" fill="#34D399" font-family="monospace" font-size="11" font-weight="700" text-anchor="middle">OPSEC &amp; QA GATE</text>
              <text x="651" y="62" fill="#CBD5E1" font-family="monospace" font-size="10" text-anchor="middle">Denylist scan</text>
              <text x="651" y="77" fill="#CBD5E1" font-family="monospace" font-size="10" text-anchor="middle">Canonical link check</text>
              <text x="651" y="92" fill="#CBD5E1" font-family="monospace" font-size="10" text-anchor="middle">Zero-PII validation</text>

              <line x1="729" y1="62" x2="759" y2="62" stroke="#22D3EE" stroke-width="1.5" marker-end="url(#arr)"/>
              <rect x="762" y="18" width="206" height="88" rx="5" fill="#0B1322" stroke="#F59E0B"/>
              <text x="865" y="42" fill="#FCD34D" font-family="monospace" font-size="11" font-weight="700" text-anchor="middle">AUTO-PUBLISH EDGE</text>
              <text x="865" y="62" fill="#CBD5E1" font-family="monospace" font-size="10" text-anchor="middle">GitHub Actions Cron</text>
              <text x="865" y="77" fill="#CBD5E1" font-family="monospace" font-size="10" text-anchor="middle">Mon 07:00 CET (06 UTC)</text>
              <text x="865" y="92" fill="#CBD5E1" font-family="monospace" font-size="10" text-anchor="middle">Zero-CDN Static UI</text>
            </svg>
          </div>
        </div>

        <div class="an-grid">
          <div class="panel">
            <div class="panel-hd">
              <span>Live API Source Health &amp; Latency</span>
              <span class="meta">From latest stats.json</span>
            </div>
            <div style="overflow-x:auto;">
              <table>
                <thead>
                  <tr><th>Source</th><th>Status</th><th>Raw Rows</th><th>Latency</th><th>Checked (UTC)</th></tr>
                </thead>
                <tbody id="health-tbody"></tbody>
              </table>
            </div>
          </div>

          <div class="panel">
            <div class="panel-hd">
              <span>Deterministic 100-pt Scoring Model</span>
              <span class="meta">Explainable weights</span>
            </div>
            <table>
              <thead>
                <tr><th>Factor</th><th>Max</th><th>Logic</th></tr>
              </thead>
              <tbody>
                <tr><td class="num">keyword_fit</td><td class="num">35</td><td>Multi-term domain relevance across Defense, AI/Cyber, WBG/Semis &amp; Energy.</td></tr>
                <tr><td class="num">recency</td><td class="num">25</td><td>Freshness bonus for recently published tenders &amp; open institutional releases.</td></tr>
                <tr><td class="num">open_window</td><td class="num">20</td><td>Active bidding window prior to statutory submission deadline.</td></tr>
                <tr><td class="num">source_priority</td><td class="num">20</td><td>Institutional authority tier (BOAMP / TED v3 / data.gouv.fr).</td></tr>
              </tbody>
            </table>
          </div>
        </div>

        <div class="panel">
          <div class="panel-hd"><span>Provenance, Governance &amp; Maintainer</span><span class="meta">OPSEC-Verified Public Build</span></div>
          <div class="panel-bd" style="display:flex;justify-content:space-between;flex-wrap:wrap;gap:12px;font-size:12px;">
            <div>
              <strong style="color:var(--strong);">Allan Machado</strong> — Public Affairs, Strategy &amp; Geopolitical Intelligence · Paris, France<br>
              <span style="color:var(--muted);">Automated Python/OSINT pipelines · Multilingual FR / EN / ES / PT · allan.machado.ajm@gmail.com</span>
            </div>
            <div class="num" style="color:var(--muted);font-size:11px;text-align:right;">
              Zero external CDN dependencies<br>
              100% reproducible static build
            </div>
          </div>
        </div>
      </section>
    </main>
  </div>
</div>

<!-- GLOBAL CTRL+K COMMAND PALETTE -->
<div class="cmdk-bg" id="cmdk-bg">
  <div class="cmdk">
    <input id="cmdk-input" type="text" placeholder="Jump to view, watchlist, country, export, or signal..." autocomplete="off">
    <div class="cmdk-list" id="cmdk-list"></div>
  </div>
</div>

<div class="toast" id="toast"></div>

<script src="data.js"></script>
<script>
(() => {
  const SIGNALS = (window.SIGNAL_RADAR_DATA && window.SIGNAL_RADAR_DATA.signals) || [];
  const STATS = (window.SIGNAL_RADAR_DATA && window.SIGNAL_RADAR_DATA.stats) || {};
  const REF_DATE = STATS.reference_date || new Date().toISOString().slice(0, 10);
  const BOOKMARKS_KEY = "signal_radar_v24_saved";

  const COUNTRY_COORDS = {
    FRA: [242, 198, "France"],
    DEU: [338, 150, "Germany"],
    POL: [432, 134, "Poland"],
    ITA: [352, 240, "Italy"],
    ESP: [176, 256, "Spain"],
    PRT: [130, 254, "Portugal"],
    BEL: [268, 146, "Belgium"],
    NLD: [284, 128, "Netherlands"],
    AUT: [380, 190, "Austria"],
    CZE: [388, 156, "Czechia"],
    SWE: [370, 68, "Sweden"],
    NOR: [315, 62, "Norway"],
    FIN: [446, 56, "Finland"],
    DNK: [324, 100, "Denmark"],
    ROU: [498, 212, "Romania"],
    LTU: [460, 104, "Lithuania"],
    LVA: [464, 86, "Latvia"],
    EST: [466, 68, "Estonia"],
    GRC: [478, 270, "Greece"],
    GBR: [204, 124, "United Kingdom"],
    IRL: [158, 122, "Ireland"],
    HUN: [428, 196, "Hungary"],
    SVK: [422, 174, "Slovakia"],
    BGR: [506, 240, "Bulgaria"],
    HRV: [396, 224, "Croatia"],
    SVN: [374, 210, "Slovenia"],
    LUX: [278, 162, "Luxembourg"],
    EUR: [305, 166, "EU-Wide"],
  };

  let savedIds = new Set(JSON.parse(localStorage.getItem(BOOKMARKS_KEY) || "[]"));
  let currentView = "command";
  let selectedId = SIGNALS[0] ? SIGNALS[0].id : null;
  let activeWl = null;

  const filters = {
    q: "",
    source: "ALL",
    sector: "ALL",
    country: "ALL",
    status: "ALL",
    minScore: 0,
    sort: "score_desc",
  };

  const esc = (s) => String(s ?? "").replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
  const daysUntil = (d) => {
    if (!d) return null;
    const t = new Date(d + "T00:00:00Z") - new Date(REF_DATE + "T00:00:00Z");
    return Math.round(t / 86400000);
  };
  const isOpen = (s) => {
    if (!s.deadline) return false;
    const du = daysUntil(s.deadline);
    return du !== null && du >= 0;
  };
  const toast = (msg) => {
    const el = document.getElementById("toast");
    el.textContent = msg;
    el.classList.add("show");
    clearTimeout(el._t);
    el._t = setTimeout(() => el.classList.remove("show"), 1600);
  };

  const scoreCls = (n) => n >= 70 ? "s-high" : n >= 55 ? "s-mid" : "s-low";
  const scoreColor = (n) => n >= 70 ? "#10B981" : n >= 55 ? "#22D3EE" : "#F59E0B";

  function toggleSave(id, e) {
    if (e) e.stopPropagation();
    if (savedIds.has(id)) {
      savedIds.delete(id);
      toast(`Removed ${id} from shortlist`);
    } else {
      savedIds.add(id);
      toast(`Saved ${id} to shortlist`);
    }
    localStorage.setItem(BOOKMARKS_KEY, JSON.stringify([...savedIds]));
    updateWatchlistCounts();
    renderExplorer();
    if (selectedId === id) renderInspector();
  }

  function applyWatchlist(key) {
    activeWl = key;
    document.querySelectorAll(".wl-btn").forEach((b) => b.classList.toggle("active", b.dataset.wl === key));
    filters.q = "";
    filters.source = "ALL";
    filters.sector = "ALL";
    filters.country = "ALL";
    filters.status = "ALL";
    filters.minScore = 0;
    filters.sort = "score_desc";

    if (key === "high") filters.minScore = 70;
    else if (key === "urgent") { filters.status = "OPEN"; filters.sort = "deadline_asc"; }
    else if (key === "defense") filters.sector = "Defense & Dual-Use";
    else if (key === "semi") filters.sector = "Semiconductors & Critical Tech";
    else if (key === "ai") filters.sector = "AI & Cyber";
    else if (key === "energy") filters.sector = "Energy & Sovereignty";
    else if (key === "saved") filters.status = "SAVED";

    syncFilterControls();
    switchView("explorer");
    renderExplorer();
  }

  function getFiltered() {
    let list = SIGNALS.filter((s) => {
      if (activeWl === "urgent") {
        const du = daysUntil(s.deadline);
        if (du === null || du < 0 || du > 21) return false;
      }
      if (filters.source !== "ALL" && s.source !== filters.source) return false;
      if (filters.sector !== "ALL" && s.sector !== filters.sector) return false;
      if (filters.country !== "ALL" && s.country !== filters.country) return false;
      if (filters.status === "OPEN" && !isOpen(s)) return false;
      if (filters.status === "SAVED" && !savedIds.has(s.id)) return false;
      if (s.score < filters.minScore) return false;
      if (filters.q) {
        const hay = `${s.id} ${s.title} ${s.buyer} ${s.sector} ${s.country} ${(s.tags || []).join(" ")}`.toLowerCase();
        if (!hay.includes(filters.q.toLowerCase())) return false;
      }
      return true;
    });

    list.sort((a, b) => {
      if (filters.sort === "date_desc") return (b.published_date || "").localeCompare(a.published_date || "");
      if (filters.sort === "deadline_asc") {
        const da = a.deadline || "9999-12-31";
        const db = b.deadline || "9999-12-31";
        return da.localeCompare(db);
      }
      return (b.score - a.score) || (b.published_date || "").localeCompare(a.published_date || "");
    });
    return list;
  }

  function updateWatchlistCounts() {
    document.getElementById("nav-exp-count").textContent = SIGNALS.length;
    document.getElementById("wl-high").textContent = SIGNALS.filter((s) => s.score >= 70).length;
    document.getElementById("wl-urgent").textContent = SIGNALS.filter((s) => { const d = daysUntil(s.deadline); return d !== null && d >= 0 && d <= 21; }).length;
    document.getElementById("wl-defense").textContent = SIGNALS.filter((s) => s.sector === "Defense & Dual-Use").length;
    document.getElementById("wl-semi").textContent = SIGNALS.filter((s) => s.sector === "Semiconductors & Critical Tech").length;
    document.getElementById("wl-ai").textContent = SIGNALS.filter((s) => s.sector === "AI & Cyber").length;
    document.getElementById("wl-energy").textContent = SIGNALS.filter((s) => s.sector === "Energy & Sovereignty").length;
    document.getElementById("wl-saved").textContent = savedIds.size;
  }

  function switchView(v) {
    currentView = v;
    document.querySelectorAll(".nav-btn[data-view]").forEach((b) => b.classList.toggle("active", b.dataset.view === v));
    document.querySelectorAll(".view").forEach((el) => el.classList.remove("active"));
    document.getElementById(`view-${v}`).classList.add("active");
    document.getElementById("main-area").classList.toggle("explorer-mode", v === "explorer");
    if (v === "explorer") {
      renderExplorer();
      renderInspector();
    }
  }

  function renderTelemetry() {
    const sync = (STATS.generated_at_utc || "").replace("T", " ").slice(0, 16) + " UTC";
    document.getElementById("tel-sync").textContent = sync;
    document.getElementById("tel-yield").textContent = `${STATS.total_signals || SIGNALS.length}/${STATS.raw_collected || SIGNALS.length} · ${STATS.opsec_filtered_out || 0} OPSEC`;

    const sh = document.getElementById("sidebar-health");
    const health = STATS.source_health || [];
    for (const h of health) {
      const row = document.createElement("div");
      row.className = "sh-row";
      row.innerHTML = `<span>${esc(h.label)}</span><span class="${h.status === "OK" ? "sh-ok" : "sh-warn"}">${esc(h.status)} · ${h.latency_ms}ms</span>`;
      sh.appendChild(row);
    }

    // Priority ticker (duplicated for seamless loop)
    const top = [...SIGNALS].sort((a, b) => b.score - a.score).slice(0, 12);
    const itemsHtml = top.map((s) =>
      `<button class="tick-item" data-jump-id="${esc(s.id)}"><span class="tick-score">[${s.score}]</span><span style="color:var(--cyan);">${esc(s.source)}</span><span>${esc(s.country)}</span><span>${esc(s.title.slice(0, 58))}${s.title.length > 58 ? "…" : ""}</span></button>`
    ).join("");
    const track = document.getElementById("ticker-track");
    track.innerHTML = itemsHtml + itemsHtml;
    track.querySelectorAll(".tick-item").forEach((btn) => {
      btn.addEventListener("click", () => {
        selectedId = btn.dataset.jumpId;
        switchView("explorer");
      });
    });
  }

  function renderCommandCenter() {
    const urgentCount = SIGNALS.filter((s) => { const d = daysUntil(s.deadline); return d !== null && d >= 0 && d <= 21; }).length;
    const kpis = [
      { k: "Verified Signals", v: STATS.total_signals || SIGNALS.length, n: "Live open-data corpus", c: "" },
      { k: "Open Tenders", v: STATS.open_or_active || SIGNALS.filter(isOpen).length, n: "Active response windows", c: "emerald" },
      { k: "High Priority (≥70)", v: STATS.high_priority_70plus || SIGNALS.filter((s) => s.score >= 70).length, n: "Top-quartile fit", c: "indigo" },
      { k: "Urgent (≤21 Days)", v: urgentCount, n: "Imminent deadlines", c: "crimson" },
      { k: "Jurisdictions", v: STATS.countries_count || Object.keys(STATS.by_country || {}).length, n: "EU & allied coverage", c: "amber" },
      { k: "Pipeline Yield", v: `${Math.round(((STATS.total_signals || 0) / Math.max(STATS.raw_collected || 1, 1)) * 100)}%`, n: `${STATS.deduplicated_out || 0} dedup · ${STATS.opsec_filtered_out || 0} OPSEC`, c: "emerald" },
    ];
    document.getElementById("cc-kpis").innerHTML = kpis.map((x) =>
      `<div class="kpi ${x.c}"><div class="kpi-k">${x.k}</div><div class="kpi-v">${x.v}</div><div class="kpi-n">${x.n}</div></div>`
    ).join("");

    // EU Geo-Node SVG Map
    const svg = document.getElementById("eu-map");
    const byC = STATS.by_country || {};
    const maxC = Math.max(...Object.values(byC), 1);
    const gridLines = [];
    for (let x = 40; x < 640; x += 60) gridLines.push(`<line x1="${x}" y1="0" x2="${x}" y2="310" stroke="#111C2D" stroke-width="1"/>`);
    for (let y = 30; y < 310; y += 50) gridLines.push(`<line x1="0" y1="${y}" x2="640" y2="${y}" stroke="#111C2D" stroke-width="1"/>`);
    const landmass = `<path d="M112,248 L145,212 L195,198 L225,165 L258,136 L300,118 L322,92 L352,48 L412,30 L478,42 L510,92 L505,152 L538,200 L520,256 L472,276 L432,248 L398,218 L368,242 L348,274 L322,240 L292,226 L236,232 L194,268 L138,276 Z" fill="#0B1322" stroke="#1E304D" stroke-width="1.2"/>`;
    const ukPath = `<path d="M180,104 L212,92 L226,134 L196,154 L176,138 Z" fill="#0B1322" stroke="#1E304D" stroke-width="1.2"/>`;
    const links = Object.keys(byC).filter((c) => c !== "FRA" && COUNTRY_COORDS[c]).map((c) => {
      const [tx, ty] = COUNTRY_COORDS[c];
      return `<line x1="242" y1="198" x2="${tx}" y2="${ty}" stroke="#22D3EE" stroke-opacity="0.22" stroke-width="1" stroke-dasharray="3 3"/>`;
    }).join("");
    const nodes = Object.entries(byC).filter(([c]) => COUNTRY_COORDS[c]).map(([c, count]) => {
      const [x, y, name] = COUNTRY_COORDS[c];
      const r = 6 + Math.sqrt(count / maxC) * 16;
      const col = c === "FRA" ? "#22D3EE" : count >= 4 ? "#10B981" : "#818CF8";
      return `<g class="geo-node" data-country="${c}" data-name="${esc(name)}" data-count="${count}">
        <circle cx="${x}" cy="${y}" r="${r + 5}" fill="${col}" fill-opacity="0.12"/>
        <circle cx="${x}" cy="${y}" r="${r}" fill="${col}" fill-opacity="0.32" stroke="${col}" stroke-width="1.4"/>
        <text x="${x}" y="${y + 3}" fill="#F8FAFC" font-family="monospace" font-size="9" font-weight="700" text-anchor="middle">${count}</text>
        <text x="${x}" y="${y + r + 11}" fill="#94A3B8" font-family="monospace" font-size="8.5" text-anchor="middle">${c}</text>
      </g>`;
    }).join("");
    svg.innerHTML = gridLines.join("") + landmass + ukPath + links + nodes;

    const tip = document.getElementById("map-tooltip");
    svg.querySelectorAll(".geo-node").forEach((g) => {
      g.addEventListener("mousemove", (e) => {
        const rect = svg.parentElement.getBoundingClientRect();
        tip.style.display = "block";
        tip.style.left = (e.clientX - rect.left + 10) + "px";
        tip.style.top = (e.clientY - rect.top - 26) + "px";
        tip.innerHTML = `<strong>${esc(g.dataset.name)} (${g.dataset.country})</strong> · ${g.dataset.count} signal(s)`;
      });
      g.addEventListener("mouseleave", () => { tip.style.display = "none"; });
      g.addEventListener("click", () => {
        activeWl = null;
        document.querySelectorAll(".wl-btn").forEach((b) => b.classList.remove("active"));
        filters.country = g.dataset.country;
        syncFilterControls();
        switchView("explorer");
      });
    });

    // Deadline Horizon SVG + Urgent 6
    const openSigs = SIGNALS.filter(isOpen).sort((a, b) => a.deadline.localeCompare(b.deadline));
    const buckets = [
      { label: "≤14d", count: openSigs.filter((s) => daysUntil(s.deadline) <= 14).length, col: "#F43F5E" },
      { label: "15–30d", count: openSigs.filter((s) => { const d = daysUntil(s.deadline); return d > 14 && d <= 30; }).length, col: "#F59E0B" },
      { label: "31–60d", count: openSigs.filter((s) => { const d = daysUntil(s.deadline); return d > 30 && d <= 60; }).length, col: "#22D3EE" },
      { label: "60d+", count: openSigs.filter((s) => daysUntil(s.deadline) > 60).length, col: "#10B981" },
    ];
    const hMax = Math.max(...buckets.map((b) => b.count), 1);
    document.getElementById("horizon-svg").innerHTML = buckets.map((b, i) => {
      const y = 6 + i * 17;
      const w = Math.max((b.count / hMax) * 280, 3);
      return `<text x="0" y="${y + 10}" fill="#94A3B8" font-family="monospace" font-size="10">${b.label}</text>
              <rect x="52" y="${y}" width="280" height="11" rx="2" fill="#101827"/>
              <rect x="52" y="${y}" width="${w}" height="11" rx="2" fill="${b.col}"/>
              <text x="342" y="${y + 10}" fill="#F8FAFC" font-family="monospace" font-size="10" font-weight="700">${b.count}</text>`;
    }).join("");

    document.getElementById("urgent-list").innerHTML = openSigs.slice(0, 6).map((s) => {
      const d = daysUntil(s.deadline);
      const cls = d <= 14 ? "urg-crit" : d <= 21 ? "urg-warn" : "urg-ok";
      return `<div class="urg-item" data-id="${esc(s.id)}">
        <span class="urg-d ${cls}">D-${d}</span>
        <div style="min-width:0;"><div class="urg-title">${esc(s.title)}</div><div class="urg-sub">${esc(s.source_label)} · ${esc(s.country)} · ${esc(s.buyer)}</div></div>
        <span class="score-pill ${scoreCls(s.score)}">${s.score}</span>
      </div>`;
    }).join("");
    document.querySelectorAll("#urgent-list .urg-item").forEach((el) => {
      el.addEventListener("click", () => { selectedId = el.dataset.id; switchView("explorer"); });
    });

    // Top 10 priority table
    const top10 = [...SIGNALS].sort((a, b) => b.score - a.score).slice(0, 10);
    document.getElementById("cc-top-body").innerHTML = top10.map((s) => {
      const du = daysUntil(s.deadline);
      const dl = s.deadline ? `${esc(s.deadline)}${du !== null && du >= 0 ? ` <span style="color:var(--cyan);">(${du}d)</span>` : ""}` : "—";
      return `<tr data-id="${esc(s.id)}">
        <td><div class="score-cell"><span class="score-pill ${scoreCls(s.score)}">${s.score}</span><div class="micro-bar"><span style="width:${s.score}%;background:${scoreColor(s.score)};"></span></div></div></td>
        <td><span class="badge b-${esc(s.source)}">${esc(s.source_label)}</span></td>
        <td><span class="badge b-cc">${esc(s.country)}</span></td>
        <td><div class="t-title">${esc(s.title)}</div><div class="t-buyer">${esc(s.buyer)}</div></td>
        <td><span class="badge b-sec">${esc(s.sector)}</span></td>
        <td class="num" style="font-size:11px;color:var(--muted);white-space:nowrap;">${dl}</td>
      </tr>`;
    }).join("");
    document.querySelectorAll("#cc-top-body tr").forEach((tr) => {
      tr.addEventListener("click", () => { selectedId = tr.dataset.id; switchView("explorer"); });
    });
  }

  function populateFilterDropdowns() {
    const sectors = ["ALL", ...new Set(SIGNALS.map((s) => s.sector).sort())];
    document.getElementById("sector-select").innerHTML = sectors.map((x) => `<option value="${esc(x)}">${x === "ALL" ? "Sector: ALL" : esc(x)}</option>`).join("");
    const countries = ["ALL", ...new Set(SIGNALS.map((s) => s.country).sort())];
    document.getElementById("country-select").innerHTML = countries.map((x) => `<option value="${esc(x)}">${x === "ALL" ? "Country: ALL" : esc(x)}</option>`).join("");
    const sources = ["ALL", ...new Set(SIGNALS.map((s) => s.source))];
    document.getElementById("source-chips").innerHTML = sources.map((x) => `<button class="chip ${x === "ALL" ? "active" : ""}" data-src="${esc(x)}">${esc(x)}</button>`).join("");
    document.querySelectorAll("#source-chips .chip").forEach((c) => {
      c.addEventListener("click", () => {
        activeWl = null;
        document.querySelectorAll(".wl-btn").forEach((b) => b.classList.remove("active"));
        filters.source = c.dataset.src;
        syncFilterControls();
        renderExplorer();
      });
    });
  }

  function syncFilterControls() {
    document.getElementById("search-input").value = filters.q;
    document.getElementById("sector-select").value = filters.sector;
    document.getElementById("country-select").value = filters.country;
    document.getElementById("sort-select").value = filters.sort;
    document.getElementById("min-score").value = filters.minScore;
    document.getElementById("min-score-val").textContent = filters.minScore;
    document.querySelectorAll("#source-chips .chip").forEach((c) => c.classList.toggle("active", c.dataset.src === filters.source));
    document.querySelectorAll("#status-chips .chip").forEach((c) => c.classList.toggle("active", c.dataset.st === filters.status));
  }

  function renderExplorer() {
    const list = getFiltered();
    document.getElementById("match-count").textContent = list.length;
    if (list.length && !list.some((s) => s.id === selectedId)) {
      selectedId = list[0].id;
    }
    const tbody = document.getElementById("exp-body");
    if (!list.length) {
      tbody.innerHTML = `<tr><td colspan="8" style="text-align:center;padding:42px;color:var(--muted);font-family:var(--mono);">NO MATCHING SIGNALS — ADJUST FILTERS OR RESET</td></tr>`;
      renderInspector();
      return;
    }
    tbody.innerHTML = list.map((s) => {
      const saved = savedIds.has(s.id);
      const du = daysUntil(s.deadline);
      const dlBadge = s.deadline
        ? `${esc(s.deadline)}${du !== null && du >= 0 ? ` <span style="color:${du <= 14 ? "var(--crimson)" : "var(--cyan)"};">D-${du}</span>` : ""}`
        : "—";
      return `<tr class="${s.id === selectedId ? "selected" : ""}" data-id="${esc(s.id)}">
        <td><button class="star-btn ${saved ? "saved" : ""}" data-star="${esc(s.id)}" title="Bookmark">${saved ? "★" : "☆"}</button></td>
        <td><div class="score-cell"><span class="score-pill ${scoreCls(s.score)}">${s.score}</span><div class="micro-bar"><span style="width:${s.score}%;background:${scoreColor(s.score)};"></span></div></div></td>
        <td><span class="badge b-${esc(s.source)}">${esc(s.source_label)}</span></td>
        <td><span class="badge b-cc">${esc(s.country)}</span></td>
        <td><div class="t-title">${esc(s.title)}</div><div class="t-buyer">${esc(s.buyer)}</div></td>
        <td><span class="badge b-sec">${esc(s.sector.split(" ")[0])}</span></td>
        <td class="num" style="font-size:11px;color:var(--muted);white-space:nowrap;">${esc(s.published_date || "—")}</td>
        <td class="num" style="font-size:11px;color:var(--muted);white-space:nowrap;">${dlBadge}</td>
      </tr>`;
    }).join("");

    tbody.querySelectorAll("tr").forEach((tr) => {
      tr.addEventListener("click", () => {
        selectedId = tr.dataset.id;
        tbody.querySelectorAll("tr").forEach((r) => r.classList.toggle("selected", r.dataset.id === selectedId));
        renderInspector();
      });
    });
    tbody.querySelectorAll(".star-btn").forEach((btn) => {
      btn.addEventListener("click", (e) => toggleSave(btn.dataset.star, e));
    });
    renderInspector();
  }

  function renderInspector() {
    const s = SIGNALS.find((x) => x.id === selectedId);
    const idEl = document.getElementById("insp-id");
    const bdEl = document.getElementById("insp-body");
    const ftEl = document.getElementById("insp-footer");
    if (!s) {
      idEl.textContent = "NO SELECTION";
      bdEl.innerHTML = `<div style="color:var(--muted);font-family:var(--mono);font-size:11px;padding-top:20px;">Select any signal row to inspect metadata, score factors, and primary source links.</div>`;
      ftEl.innerHTML = "";
      return;
    }
    const saved = savedIds.has(s.id);
    const bd = s.score_breakdown || {};
    const factors = [
      ["keyword_fit", bd.keyword_fit || 0, 35],
      ["recency", bd.recency || 0, 25],
      ["open_window", bd.open_window || 0, 20],
      ["source_priority", bd.source_priority || 0, 20],
    ];
    idEl.textContent = s.id;
    bdEl.innerHTML = `
      <div style="display:flex;align-items:center;gap:6px;flex-wrap:wrap;">
        <span class="badge b-${esc(s.source)}">${esc(s.source_label)}</span>
        <span class="badge b-cc">${esc(s.country)}</span>
        <span class="badge ${isOpen(s) ? "s-high" : "b-sec"}">${isOpen(s) ? "OPEN WINDOW" : "ARCHIVED / INFO"}</span>
        <span class="score-pill ${scoreCls(s.score)}" style="margin-left:auto;">${s.score}/100</span>
      </div>
      <div class="insp-title">${esc(s.title)}</div>
      <div class="meta-grid">
        <div class="meta-box"><div class="meta-k">Contracting Authority</div><div class="meta-v">${esc(s.buyer || "—")}</div></div>
        <div class="meta-box"><div class="meta-k">Strategic Sector</div><div class="meta-v">${esc(s.sector)}</div></div>
        <div class="meta-box"><div class="meta-k">Published Date</div><div class="meta-v num">${esc(s.published_date || "—")}</div></div>
        <div class="meta-box"><div class="meta-k">Response Deadline</div><div class="meta-v num">${esc(s.deadline || "No deadline")}</div></div>
      </div>
      <div class="box">
        <div class="box-k">Primary Record Summary</div>
        <div style="font-size:12px;color:var(--text);line-height:1.45;">${esc(s.summary)}</div>
      </div>
      <div class="box">
        <div class="box-k">4-Factor Relevance Breakdown</div>
        ${factors.map(([name, val, max]) => `
          <div class="bd-row">
            <span style="color:var(--muted);">${name}</span>
            <div class="bd-bar"><div class="bd-fill" style="width:${Math.min(100, (val / max) * 100)}%;"></div></div>
            <span style="text-align:right;color:var(--strong);">${val}/${max}</span>
          </div>`).join("")}
      </div>
      <div class="box">
        <div class="box-k">Signal Tags</div>
        <div style="display:flex;flex-wrap:wrap;gap:5px;">
          ${(s.tags || []).map((t) => `<span class="badge b-sec">${esc(t)}</span>`).join("")}
        </div>
      </div>
      <div class="box">
        <div style="display:flex;justify-content:space-between;align-items:center;">
          <span class="box-k" style="margin:0;">Raw JSON Payload</span>
          <button class="ctrl-btn" id="toggle-raw" style="height:20px;font-size:9.5px;">TOGGLE</button>
        </div>
        <pre class="raw-pre" id="raw-pre">${esc(JSON.stringify(s, null, 2))}</pre>
      </div>
    `;
    document.getElementById("toggle-raw").addEventListener("click", () => {
      document.getElementById("raw-pre").classList.toggle("open");
    });

    ftEl.innerHTML = `
      <a class="ctrl-btn primary" href="${esc(s.url)}" target="_blank" rel="noopener" style="justify-content:center;height:29px;text-decoration:none;">PRIMARY SOURCE ↗</a>
      <button class="ctrl-btn" id="insp-star" style="justify-content:center;height:29px;">${saved ? "★ SHORTLISTED" : "☆ ADD SHORTLIST"}</button>
      <button class="ctrl-btn" id="insp-copy" style="justify-content:center;height:27px;">COPY CITATION</button>
      <button class="ctrl-btn" id="insp-brief" style="justify-content:center;height:27px;">EXPORT BRIEF .MD</button>
    `;
    document.getElementById("insp-star").addEventListener("click", () => toggleSave(s.id));
    document.getElementById("insp-copy").addEventListener("click", () => {
      navigator.clipboard.writeText(`[${s.id}] ${s.title} — ${s.buyer} (${s.country}, ${s.published_date}) | ${s.url}`).then(() => toast("Citation copied"));
    });
    document.getElementById("insp-brief").addEventListener("click", () => {
      const md = `# Intelligence Brief: ${s.id}\n\n- **Title:** ${s.title}\n- **Buyer:** ${s.buyer}\n- **Source:** ${s.source_label}\n- **Country:** ${s.country}\n- **Sector:** ${s.sector}\n- **Score:** ${s.score}/100\n- **Published:** ${s.published_date}\n- **Deadline:** ${s.deadline || "N/A"}\n- **URL:** ${s.url}\n\n## Summary\n${s.summary}\n`;
      downloadFile(`${s.id}.md`, md, "text/markdown");
      toast(`Exported ${s.id}.md`);
    });
  }

  function renderAnalytics() {
    const sectors = [...new Set(SIGNALS.map((s) => s.sector))].sort();
    const countries = Object.entries(SIGNALS.reduce((acc, s) => { acc[s.country] = (acc[s.country] || 0) + 1; return acc; }, {}))
      .sort((a, b) => b[1] - a[1]).map(([c]) => c);

    const matrix = {};
    let maxVal = 1;
    for (const s of SIGNALS) {
      const k = `${s.country}|${s.sector}`;
      matrix[k] = (matrix[k] || 0) + 1;
      if (matrix[k] > maxVal) maxVal = matrix[k];
    }
    const hm = document.getElementById("heatmap-table");
    const head = `<thead><tr><th>CC \\ Sector</th>${sectors.map((sec) => `<th>${esc(sec.split(" ")[0])}</th>`).join("")}<th>TOT</th></tr></thead>`;
    const body = `<tbody>${countries.map((cc) => {
      const tot = SIGNALS.filter((s) => s.country === cc).length;
      const cells = sectors.map((sec) => {
        const v = matrix[`${cc}|${sec}`] || 0;
        const alpha = v === 0 ? 0.03 : 0.14 + (v / maxVal) * 0.62;
        const col = v === 0 ? "var(--dim)" : "#F8FAFC";
        return `<td class="hm-cell" data-cc="${esc(cc)}" data-sec="${esc(sec)}" style="background:rgba(34,211,238,${alpha.toFixed(2)});color:${col};">${v || "·"}</td>`;
      }).join("");
      return `<tr><td><span class="badge b-cc">${esc(cc)}</span></td>${cells}<td style="color:var(--cyan);font-weight:700;">${tot}</td></tr>`;
    }).join("")}</tbody>`;
    hm.innerHTML = head + body;
    hm.querySelectorAll(".hm-cell").forEach((td) => {
      td.addEventListener("click", () => {
        activeWl = null;
        filters.country = td.dataset.cc;
        filters.sector = td.dataset.sec;
        syncFilterControls();
        switchView("explorer");
      });
    });

    // Score Histogram SVG
    const bins = [
      { l: "30–39", lo: 30, hi: 39 }, { l: "40–49", lo: 40, hi: 49 },
      { l: "50–59", lo: 50, hi: 59 }, { l: "60–69", lo: 60, hi: 69 },
      { l: "70–79", lo: 70, hi: 79 }, { l: "80–100", lo: 80, hi: 100 },
    ].map((b) => ({ ...b, n: SIGNALS.filter((s) => s.score >= b.lo && s.score <= b.hi).length }));
    const maxN = Math.max(...bins.map((b) => b.n), 1);
    const avg = (SIGNALS.reduce((a, b) => a + b.score, 0) / Math.max(SIGNALS.length, 1)).toFixed(1);
    document.getElementById("hist-meta").textContent = `Mean: ${avg} / 100`;
    document.getElementById("hist-svg").innerHTML = bins.map((b, i) => {
      const x = 32 + i * 68;
      const h = (b.n / maxN) * 150;
      const y = 180 - h;
      const col = b.lo >= 70 ? "#10B981" : b.lo >= 50 ? "#22D3EE" : "#F59E0B";
      return `<rect x="${x}" y="${y}" width="46" height="${h}" rx="3" fill="${col}" fill-opacity="0.78"/>
              <text x="${x + 23}" y="${y - 6}" fill="#F8FAFC" font-family="monospace" font-size="11" font-weight="700" text-anchor="middle">${b.n}</text>
              <text x="${x + 23}" y="198" fill="#94A3B8" font-family="monospace" font-size="10" text-anchor="middle">${b.l}</text>`;
    }).join("") + `<line x1="20" y1="180" x2="444" y2="180" stroke="#25344E" stroke-width="1"/>`;

    // Top buyers leaderboard
    const buyerCounts = Object.entries(SIGNALS.reduce((acc, s) => {
      const b = (s.buyer || "Public Authority").trim();
      acc[b] = (acc[b] || 0) + 1;
      return acc;
    }, {})).sort((a, b) => b[1] - a[1]).slice(0, 8);
    const maxB = buyerCounts[0] ? buyerCounts[0][1] : 1;
    document.getElementById("buyers-list").innerHTML = buyerCounts.map(([name, cnt]) =>
      `<div style="margin-bottom:8px;">
        <div style="display:flex;justify-content:space-between;font-size:11.5px;margin-bottom:3px;">
          <span style="color:var(--strong);white-space:nowrap;overflow:hidden;text-overflow:ellipsis;max-width:85%;">${esc(name)}</span>
          <span class="num" style="color:var(--cyan);font-weight:700;">${cnt}</span>
        </div>
        <div class="micro-bar" style="height:4px;"><span style="width:${(cnt / maxB) * 100}%;background:#22D3EE;"></span></div>
      </div>`
    ).join("");

    // Funnel telemetry
    const raw = STATS.raw_collected || SIGNALS.length;
    const ded = raw - (STATS.deduplicated_out || 0);
    const ops = ded - (STATS.opsec_filtered_out || 0);
    const live = STATS.total_signals || SIGNALS.length;
    const steps = [
      ["Raw API Records", raw, "#3B82F6"],
      ["Post-Deduplication", ded, "#818CF8"],
      ["Post-OPSEC Gate", ops, "#22D3EE"],
      ["Published Signals", live, "#10B981"],
    ];
    document.getElementById("funnel-box").innerHTML = steps.map(([label, val, col]) =>
      `<div class="funnel-row">
        <span style="color:var(--muted);">${label}</span>
        <div class="funnel-bar"><div class="funnel-fill" style="width:${Math.max(8, (val / Math.max(raw, 1)) * 100)}%;background:${col};">${Math.round((val / Math.max(raw, 1)) * 100)}%</div></div>
        <span style="text-align:right;color:var(--strong);font-weight:700;">${val}</span>
      </div>`
    ).join("");
  }

  function renderAudit() {
    const health = STATS.source_health || [];
    document.getElementById("health-tbody").innerHTML = health.map((h) => `
      <tr>
        <td><strong style="color:var(--strong);">${esc(h.label)}</strong></td>
        <td><span class="badge ${h.status === "OK" ? "s-high" : "s-low"}">${esc(h.status)}</span></td>
        <td class="num">${h.raw_count}</td>
        <td class="num" style="color:var(--cyan);">${h.latency_ms} ms</td>
        <td class="num" style="font-size:10.5px;color:var(--muted);">${esc((h.checked_at_utc || "").replace("T", " ").slice(0, 19))}</td>
      </tr>`).join("");
  }

  function downloadFile(name, content, type) {
    const blob = new Blob([content], { type });
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = name;
    a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 500);
  }

  function exportCsv() {
    const rows = getFiltered();
    const cols = ["id", "source", "country", "sector", "score", "published_date", "deadline", "buyer", "title", "url"];
    const escCsv = (v) => `"${String(v ?? "").replace(/"/g, '""')}"`;
    const csv = [cols.join(","), ...rows.map((r) => cols.map((c) => escCsv(r[c])).join(","))].join("\n");
    downloadFile("signal_radar_export.csv", "\uFEFF" + csv, "text/csv;charset=utf-8");
    toast(`Exported ${rows.length} rows to CSV`);
  }

  function exportJson() {
    const rows = getFiltered();
    downloadFile("signal_radar_export.json", JSON.stringify(rows, null, 2), "application/json");
    toast(`Exported ${rows.length} rows to JSON`);
  }

  function exportDigestMd() {
    const rows = getFiltered().slice(0, 20);
    const md = [
      `# SIGNAL RADAR // Executive Digest (${REF_DATE})`,
      `Filtered count: ${getFiltered().length} signals (top 20 shown below)`,
      "",
      ...rows.map((s) => `- **[${s.score}] ${s.source_label} (${s.country})** — ${s.title} | *${s.buyer}* | Deadline: ${s.deadline || "N/A"} | [Source](${s.url})`),
    ].join("\n");
    downloadFile("signal_radar_digest.md", md, "text/markdown");
    toast("Exported Executive Digest (.md)");
  }

  // Command Palette
  const cmdkBg = document.getElementById("cmdk-bg");
  const cmdkInput = document.getElementById("cmdk-input");
  const cmdkList = document.getElementById("cmdk-list");
  let cmdkActions = [];
  let cmdkIdx = 0;

  function buildCmdkActions() {
    const base = [
      { cat: "View", label: "01 // Command Center", run: () => switchView("command") },
      { cat: "View", label: "02 // Signal Explorer", run: () => switchView("explorer") },
      { cat: "View", label: "03 // Geo & Analytics", run: () => switchView("analytics") },
      { cat: "View", label: "04 // Pipeline & Audit", run: () => switchView("audit") },
      { cat: "Watchlist", label: "High Priority (score ≥ 70)", run: () => applyWatchlist("high") },
      { cat: "Watchlist", label: "Urgent Deadlines (≤ 21 days)", run: () => applyWatchlist("urgent") },
      { cat: "Watchlist", label: "Defense, Drones & C-UAS", run: () => applyWatchlist("defense") },
      { cat: "Watchlist", label: "Semiconductors, Optics & RF", run: () => applyWatchlist("semi") },
      { cat: "Watchlist", label: "AI, Cyber & Sovereign Cloud", run: () => applyWatchlist("ai") },
      { cat: "Watchlist", label: "Bookmarked Shortlist (★)", run: () => applyWatchlist("saved") },
      { cat: "Export", label: "Export Filtered Signals (CSV)", run: exportCsv },
      { cat: "Export", label: "Export Filtered Signals (JSON)", run: exportJson },
      { cat: "Export", label: "Export Executive Digest (.md)", run: exportDigestMd },
    ];
    const sigs = SIGNALS.slice(0, 40).map((s) => ({
      cat: s.source,
      label: `[${s.score}] ${s.title.slice(0, 68)}`,
      run: () => { selectedId = s.id; switchView("explorer"); },
    }));
    return base.concat(sigs);
  }

  function renderCmdk() {
    const q = cmdkInput.value.toLowerCase();
    const all = buildCmdkActions();
    cmdkActions = all.filter((a) => `${a.cat} ${a.label}`.toLowerCase().includes(q)).slice(0, 14);
    cmdkIdx = 0;
    cmdkList.innerHTML = cmdkActions.map((a, i) =>
      `<div class="cmdk-item ${i === 0 ? "active" : ""}" data-i="${i}"><span>${esc(a.label)}</span><span class="cmdk-cat">${esc(a.cat)}</span></div>`
    ).join("");
    cmdkList.querySelectorAll(".cmdk-item").forEach((el) => {
      el.addEventListener("click", () => {
        cmdkActions[Number(el.dataset.i)].run();
        closeCmdk();
      });
    });
  }
  function openCmdk() {
    cmdkBg.classList.add("open");
    cmdkInput.value = "";
    renderCmdk();
    cmdkInput.focus();
  }
  function closeCmdk() { cmdkBg.classList.remove("open"); }

  // Event bindings
  document.querySelectorAll(".nav-btn[data-view]").forEach((b) => b.addEventListener("click", () => switchView(b.dataset.view)));
  document.querySelectorAll(".wl-btn").forEach((b) => b.addEventListener("click", () => applyWatchlist(b.dataset.wl)));
  document.getElementById("jump-explorer").addEventListener("click", () => switchView("explorer"));

  document.getElementById("search-input").addEventListener("input", (e) => { filters.q = e.target.value; renderExplorer(); });
  document.getElementById("sector-select").addEventListener("change", (e) => { activeWl = null; filters.sector = e.target.value; renderExplorer(); });
  document.getElementById("country-select").addEventListener("change", (e) => { activeWl = null; filters.country = e.target.value; renderExplorer(); });
  document.getElementById("sort-select").addEventListener("change", (e) => { filters.sort = e.target.value; renderExplorer(); });
  document.getElementById("min-score").addEventListener("input", (e) => {
    filters.minScore = Number(e.target.value);
    document.getElementById("min-score-val").textContent = filters.minScore;
    renderExplorer();
  });
  document.querySelectorAll("#status-chips .chip").forEach((c) => c.addEventListener("click", () => {
    activeWl = null;
    filters.status = c.dataset.st;
    syncFilterControls();
    renderExplorer();
  }));
  document.getElementById("reset-filters").addEventListener("click", () => {
    activeWl = null;
    document.querySelectorAll(".wl-btn").forEach((b) => b.classList.remove("active"));
    Object.assign(filters, { q: "", source: "ALL", sector: "ALL", country: "ALL", status: "ALL", minScore: 0, sort: "score_desc" });
    syncFilterControls();
    renderExplorer();
  });

  document.getElementById("density-toggle").addEventListener("click", (e) => {
    const comf = document.body.classList.toggle("density-comfortable");
    e.currentTarget.textContent = comf ? "DENSITY: COMFORTABLE" : "DENSITY: COMPACT";
  });

  const expMenu = document.getElementById("export-menu");
  document.getElementById("export-toggle").addEventListener("click", (e) => {
    e.stopPropagation();
    expMenu.classList.toggle("open");
  });
  document.addEventListener("click", () => expMenu.classList.remove("open"));
  document.getElementById("exp-csv").addEventListener("click", exportCsv);
  document.getElementById("exp-json").addEventListener("click", exportJson);
  document.getElementById("exp-md").addEventListener("click", exportDigestMd);

  document.getElementById("cmdk-open").addEventListener("click", openCmdk);
  cmdkBg.addEventListener("click", (e) => { if (e.target === cmdkBg) closeCmdk(); });
  cmdkInput.addEventListener("input", renderCmdk);

  document.addEventListener("keydown", (e) => {
    if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") {
      e.preventDefault();
      cmdkBg.classList.contains("open") ? closeCmdk() : openCmdk();
    } else if (e.key === "Escape") {
      closeCmdk();
      expMenu.classList.remove("open");
    } else if (e.key === "/" && !cmdkBg.classList.contains("open") && document.activeElement.tagName !== "INPUT") {
      e.preventDefault();
      switchView("explorer");
      document.getElementById("search-input").focus();
    } else if (cmdkBg.classList.contains("open")) {
      if (e.key === "ArrowDown") {
        e.preventDefault();
        cmdkIdx = Math.min(cmdkIdx + 1, cmdkActions.length - 1);
      } else if (e.key === "ArrowUp") {
        e.preventDefault();
        cmdkIdx = Math.max(cmdkIdx - 1, 0);
      } else if (e.key === "Enter" && cmdkActions[cmdkIdx]) {
        e.preventDefault();
        cmdkActions[cmdkIdx].run();
        closeCmdk();
        return;
      } else { return; }
      cmdkList.querySelectorAll(".cmdk-item").forEach((el, i) => el.classList.toggle("active", i === cmdkIdx));
    }
  });

  // Init
  populateFilterDropdowns();
  updateWatchlistCounts();
  renderTelemetry();
  renderCommandCenter();
  renderAnalytics();
  renderAudit();
  renderExplorer();
})();
</script>
</body>
</html>
"""


def main() -> int:
    signals_path = DATA_DIR / "signals_live.json"
    stats_path = DATA_DIR / "stats.json"
    signals = json.loads(signals_path.read_text(encoding="utf-8"))
    stats = json.loads(stats_path.read_text(encoding="utf-8"))

    DOCS_DIR.mkdir(parents=True, exist_ok=True)
    payload = {"signals": signals, "stats": stats}
    data_js = "window.SIGNAL_RADAR_DATA = " + json.dumps(payload, ensure_ascii=False, indent=2) + ";\n"
    (DOCS_DIR / "data.js").write_text(data_js, encoding="utf-8")
    (DOCS_DIR / "index.html").write_text(HTML_TEMPLATE, encoding="utf-8")
    print(f"Built v2.4 terminal -> {DOCS_DIR / 'index.html'} ({len(signals)} signals)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
