"""Build self-contained GitHub Pages-ready dark-mode intelligence dashboard.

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
<title>SIGNAL RADAR // EU &amp; FR Institutional Monitor</title>
<style>
  :root {
    --bg: #0B1120;
    --bg-elev: #0F172A;
    --card: #111827;
    --card-hover: #172133;
    --border: #1F2937;
    --border-bright: #334155;
    --text: #E5E7EB;
    --text-strong: #F9FAFB;
    --muted: #9CA3AF;
    --dim: #6B7280;
    --cyan: #06B6D4;
    --cyan-soft: rgba(6, 182, 212, 0.14);
    --blue: #3B82F6;
    --blue-soft: rgba(59, 130, 246, 0.14);
    --amber: #F59E0B;
    --amber-soft: rgba(245, 158, 11, 0.14);
    --emerald: #10B981;
    --emerald-soft: rgba(16, 185, 129, 0.14);
    --violet: #8B5CF6;
    --violet-soft: rgba(139, 92, 246, 0.14);
    --mono: ui-monospace, SFMono-Regular, "JetBrains Mono", Menlo, Consolas, monospace;
    --sans: "Inter", -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
  }

  * { box-sizing: border-box; margin: 0; padding: 0; }
  html, body {
    background: var(--bg);
    color: var(--text);
    font-family: var(--sans);
    font-size: 14px;
    line-height: 1.5;
    -webkit-font-smoothing: antialiased;
    min-height: 100vh;
  }
  body {
    background-image:
      radial-gradient(circle at 12% 0%, rgba(6, 182, 212, 0.08), transparent 38%),
      radial-gradient(circle at 88% 4%, rgba(59, 130, 246, 0.07), transparent 34%);
  }
  .shell {
    max-width: 1240px;
    margin: 0 auto;
    padding: 20px 24px 40px;
  }

  /* Header */
  .topbar {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 16px;
    flex-wrap: wrap;
    padding-bottom: 18px;
    border-bottom: 1px solid var(--border);
    margin-bottom: 20px;
  }
  .brand {
    display: flex;
    align-items: center;
    gap: 12px;
  }
  .radar-mark {
    width: 36px;
    height: 36px;
    border-radius: 10px;
    background: linear-gradient(135deg, rgba(6,182,212,0.22), rgba(59,130,246,0.12));
    border: 1px solid rgba(6,182,212,0.45);
    display: flex;
    align-items: center;
    justify-content: center;
    flex-shrink: 0;
  }
  .brand-title {
    font-family: var(--mono);
    font-size: 15px;
    font-weight: 700;
    letter-spacing: 0.06em;
    color: var(--text-strong);
  }
  .brand-title span { color: var(--cyan); }
  .brand-sub {
    font-size: 12px;
    color: var(--muted);
    margin-top: 1px;
  }
  .header-right {
    display: flex;
    align-items: center;
    gap: 10px;
    flex-wrap: wrap;
  }
  .health-pill {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    font-family: var(--mono);
    font-size: 11px;
    padding: 5px 10px;
    border-radius: 999px;
    background: var(--card);
    border: 1px solid var(--border);
    color: var(--text);
  }
  .dot {
    width: 7px;
    height: 7px;
    border-radius: 50%;
    background: var(--emerald);
    box-shadow: 0 0 8px rgba(16, 185, 129, 0.8);
  }
  .dot.degraded { background: var(--amber); box-shadow: 0 0 8px rgba(245, 158, 11, 0.8); }
  .ts-pill {
    font-family: var(--mono);
    font-size: 11px;
    color: var(--cyan);
    background: var(--cyan-soft);
    border: 1px solid rgba(6, 182, 212, 0.28);
    padding: 5px 10px;
    border-radius: 6px;
  }

  /* KPI Grid */
  .kpi-grid {
    display: grid;
    grid-template-columns: repeat(4, minmax(0, 1fr));
    gap: 14px;
    margin-bottom: 18px;
  }
  .kpi-card {
    background: var(--card);
    border: 1px solid var(--border);
    border-radius: 10px;
    padding: 15px 16px;
    position: relative;
    overflow: hidden;
  }
  .kpi-card::before {
    content: "";
    position: absolute;
    left: 0; top: 0; right: 0;
    height: 2px;
    background: linear-gradient(90deg, var(--accent, var(--cyan)), transparent);
  }
  .kpi-label {
    font-family: var(--mono);
    font-size: 11px;
    text-transform: uppercase;
    letter-spacing: 0.06em;
    color: var(--muted);
  }
  .kpi-value {
    font-size: 28px;
    font-weight: 700;
    color: var(--text-strong);
    font-family: var(--mono);
    margin: 4px 0 2px;
    line-height: 1.15;
  }
  .kpi-sub {
    font-size: 12px;
    color: var(--dim);
  }

  /* Distribution Strip */
  .dist-grid {
    display: grid;
    grid-template-columns: 1fr 1.35fr;
    gap: 14px;
    margin-bottom: 18px;
  }
  .panel {
    background: var(--card);
    border: 1px solid var(--border);
    border-radius: 10px;
    padding: 14px 16px;
  }
  .panel-title {
    font-family: var(--mono);
    font-size: 11px;
    text-transform: uppercase;
    letter-spacing: 0.07em;
    color: var(--muted);
    margin-bottom: 10px;
    display: flex;
    justify-content: space-between;
    align-items: center;
  }
  .bar-row {
    display: grid;
    grid-template-columns: 185px 1fr 34px;
    align-items: center;
    gap: 10px;
    margin-bottom: 7px;
    cursor: pointer;
    padding: 2px 4px;
    border-radius: 4px;
    transition: background 0.15s;
  }
  .bar-row:last-child { margin-bottom: 0; }
  .bar-row:hover { background: rgba(255,255,255,0.03); }
  .bar-name {
    font-size: 12px;
    color: var(--text);
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
  }
  .bar-track {
    height: 8px;
    background: #1B2436;
    border-radius: 999px;
    overflow: hidden;
  }
  .bar-fill {
    height: 100%;
    border-radius: 999px;
    transition: width 0.35s ease;
  }
  .bar-count {
    font-family: var(--mono);
    font-size: 11px;
    color: var(--muted);
    text-align: right;
  }

  /* Toolbar */
  .toolbar {
    background: var(--card);
    border: 1px solid var(--border);
    border-radius: 10px;
    padding: 14px 16px;
    margin-bottom: 16px;
    display: flex;
    flex-direction: column;
    gap: 12px;
  }
  .toolbar-top {
    display: flex;
    align-items: center;
    gap: 10px;
    flex-wrap: wrap;
  }
  .search-wrap {
    flex: 1 1 280px;
    position: relative;
  }
  .search-wrap svg {
    position: absolute;
    left: 11px;
    top: 50%;
    transform: translateY(-50%);
    color: var(--dim);
    pointer-events: none;
  }
  .search-input {
    width: 100%;
    background: var(--bg);
    border: 1px solid var(--border-bright);
    color: var(--text-strong);
    border-radius: 7px;
    padding: 8px 12px 8px 34px;
    font-size: 13px;
    font-family: var(--sans);
    outline: none;
    transition: border-color 0.15s, box-shadow 0.15s;
  }
  .search-input:focus {
    border-color: var(--cyan);
    box-shadow: 0 0 0 2px rgba(6, 182, 212, 0.2);
  }
  .select-ctrl {
    background: var(--bg);
    border: 1px solid var(--border-bright);
    color: var(--text);
    border-radius: 7px;
    padding: 8px 10px;
    font-size: 12px;
    font-family: var(--mono);
    outline: none;
    cursor: pointer;
  }
  .btn {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    padding: 8px 13px;
    border-radius: 7px;
    font-size: 12px;
    font-weight: 600;
    font-family: var(--mono);
    cursor: pointer;
    border: 1px solid var(--border-bright);
    background: var(--bg-elev);
    color: var(--text-strong);
    transition: all 0.15s;
    text-decoration: none;
  }
  .btn:hover { border-color: var(--cyan); color: var(--cyan); }
  .btn-primary {
    background: rgba(6, 182, 212, 0.16);
    border-color: rgba(6, 182, 212, 0.5);
    color: #67E8F9;
  }
  .btn-primary:hover {
    background: rgba(6, 182, 212, 0.28);
    color: #CFFAFE;
  }

  .chips-row {
    display: flex;
    align-items: center;
    gap: 16px;
    flex-wrap: wrap;
  }
  .chip-group {
    display: flex;
    align-items: center;
    gap: 6px;
    flex-wrap: wrap;
  }
  .chip-label {
    font-family: var(--mono);
    font-size: 10px;
    text-transform: uppercase;
    letter-spacing: 0.08em;
    color: var(--dim);
    margin-right: 2px;
  }
  .chip {
    background: var(--bg);
    border: 1px solid var(--border);
    color: var(--muted);
    padding: 4px 10px;
    border-radius: 999px;
    font-size: 11.5px;
    font-family: var(--mono);
    cursor: pointer;
    transition: all 0.15s;
  }
  .chip:hover { border-color: var(--border-bright); color: var(--text-strong); }
  .chip.active {
    background: var(--cyan-soft);
    border-color: rgba(6, 182, 212, 0.55);
    color: #67E8F9;
    font-weight: 600;
  }
  .results-meta {
    margin-left: auto;
    font-family: var(--mono);
    font-size: 11px;
    color: var(--muted);
  }
  .results-meta strong { color: var(--cyan); }

  /* Table */
  .table-wrap {
    background: var(--card);
    border: 1px solid var(--border);
    border-radius: 10px;
    overflow: hidden;
  }
  table {
    width: 100%;
    border-collapse: collapse;
    text-align: left;
  }
  thead th {
    font-family: var(--mono);
    font-size: 10.5px;
    text-transform: uppercase;
    letter-spacing: 0.07em;
    color: var(--muted);
    background: #0E1525;
    padding: 11px 12px;
    border-bottom: 1px solid var(--border);
    white-space: nowrap;
  }
  tbody tr {
    border-bottom: 1px solid rgba(31, 41, 55, 0.75);
    cursor: pointer;
    transition: background 0.12s;
  }
  tbody tr:last-child { border-bottom: none; }
  tbody tr:hover { background: var(--card-hover); }
  tbody td {
    padding: 11px 12px;
    vertical-align: middle;
  }
  .score-pill {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    width: 42px;
    height: 24px;
    border-radius: 6px;
    font-family: var(--mono);
    font-size: 12px;
    font-weight: 700;
  }
  .score-high { background: var(--emerald-soft); color: #34D399; border: 1px solid rgba(16,185,129,0.4); }
  .score-mid  { background: var(--cyan-soft); color: #22D3EE; border: 1px solid rgba(6,182,212,0.35); }
  .score-low  { background: var(--amber-soft); color: #FBBF24; border: 1px solid rgba(245,158,11,0.35); }

  .src-badge {
    display: inline-block;
    font-family: var(--mono);
    font-size: 10.5px;
    font-weight: 600;
    padding: 3px 7px;
    border-radius: 5px;
    white-space: nowrap;
  }
  .src-BOAMP { background: var(--blue-soft); color: #60A5FA; border: 1px solid rgba(59,130,246,0.35); }
  .src-TED   { background: var(--violet-soft); color: #A78BFA; border: 1px solid rgba(139,92,246,0.35); }
  .src-INSTITUTIONAL { background: var(--amber-soft); color: #FBBF24; border: 1px solid rgba(245,158,11,0.35); }

  .row-title {
    font-weight: 600;
    color: var(--text-strong);
    font-size: 13px;
    display: -webkit-box;
    -webkit-line-clamp: 2;
    -webkit-box-orient: vertical;
    overflow: hidden;
  }
  .row-buyer {
    font-size: 11.5px;
    color: var(--muted);
    margin-top: 2px;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
    max-width: 440px;
  }
  .country-code {
    font-family: var(--mono);
    font-size: 11px;
    color: var(--text);
    background: #1B2436;
    border: 1px solid var(--border-bright);
    padding: 2px 6px;
    border-radius: 4px;
  }
  .sector-tag {
    font-size: 11px;
    color: #CBD5E1;
    background: rgba(148, 163, 184, 0.1);
    border: 1px solid rgba(148, 163, 184, 0.22);
    padding: 2px 7px;
    border-radius: 999px;
    white-space: nowrap;
  }
  .date-cell {
    font-family: var(--mono);
    font-size: 11.5px;
    color: var(--muted);
    white-space: nowrap;
  }
  .open-chip {
    display: inline-block;
    font-family: var(--mono);
    font-size: 9.5px;
    color: #34D399;
    background: var(--emerald-soft);
    border: 1px solid rgba(16,185,129,0.35);
    padding: 1px 5px;
    border-radius: 4px;
    margin-left: 4px;
    vertical-align: middle;
  }
  .empty-state {
    padding: 40px 20px;
    text-align: center;
    color: var(--muted);
    font-family: var(--mono);
    font-size: 13px;
  }

  /* Slide-over Drawer */
  .drawer-backdrop {
    position: fixed;
    inset: 0;
    background: rgba(2, 6, 23, 0.72);
    backdrop-filter: blur(3px);
    opacity: 0;
    pointer-events: none;
    transition: opacity 0.2s ease;
    z-index: 90;
  }
  .drawer-backdrop.open { opacity: 1; pointer-events: auto; }
  .drawer {
    position: fixed;
    top: 0; right: 0; bottom: 0;
    width: min(520px, 94vw);
    background: #0E1525;
    border-left: 1px solid var(--border-bright);
    box-shadow: -18px 0 48px rgba(0, 0, 0, 0.55);
    transform: translateX(100%);
    transition: transform 0.26s cubic-bezier(0.22, 1, 0.36, 1);
    z-index: 100;
    display: flex;
    flex-direction: column;
  }
  .drawer.open { transform: translateX(0); }
  .drawer-header {
    padding: 18px 20px 14px;
    border-bottom: 1px solid var(--border);
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 12px;
  }
  .drawer-close {
    background: var(--bg);
    border: 1px solid var(--border-bright);
    color: var(--muted);
    width: 32px;
    height: 32px;
    border-radius: 7px;
    cursor: pointer;
    font-size: 18px;
    line-height: 1;
    display: flex;
    align-items: center;
    justify-content: center;
  }
  .drawer-close:hover { color: var(--text-strong); border-color: var(--cyan); }
  .drawer-body {
    padding: 18px 20px;
    overflow-y: auto;
    flex: 1;
  }
  .drawer-title {
    font-size: 17px;
    font-weight: 700;
    color: var(--text-strong);
    line-height: 1.35;
    margin-bottom: 14px;
  }
  .meta-grid {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 10px;
    margin-bottom: 16px;
  }
  .meta-box {
    background: var(--card);
    border: 1px solid var(--border);
    border-radius: 8px;
    padding: 9px 11px;
  }
  .meta-k {
    font-family: var(--mono);
    font-size: 10px;
    text-transform: uppercase;
    letter-spacing: 0.06em;
    color: var(--dim);
  }
  .meta-v {
    font-size: 12.5px;
    color: var(--text-strong);
    font-weight: 500;
    margin-top: 2px;
    word-break: break-word;
  }
  .section-box {
    background: var(--card);
    border: 1px solid var(--border);
    border-radius: 8px;
    padding: 12px 14px;
    margin-bottom: 14px;
  }
  .section-k {
    font-family: var(--mono);
    font-size: 10.5px;
    text-transform: uppercase;
    letter-spacing: 0.07em;
    color: var(--cyan);
    margin-bottom: 8px;
  }
  .bd-row {
    display: grid;
    grid-template-columns: 125px 1fr 44px;
    align-items: center;
    gap: 8px;
    margin-bottom: 6px;
    font-size: 12px;
  }
  .bd-row:last-child { margin-bottom: 0; }
  .tags-wrap {
    display: flex;
    flex-wrap: wrap;
    gap: 6px;
  }
  .tag-pill {
    font-family: var(--mono);
    font-size: 11px;
    color: #93C5FD;
    background: rgba(59,130,246,0.12);
    border: 1px solid rgba(59,130,246,0.28);
    padding: 3px 8px;
    border-radius: 999px;
  }
  .drawer-footer {
    padding: 14px 20px;
    border-top: 1px solid var(--border);
    display: flex;
    gap: 8px;
    flex-wrap: wrap;
    background: #0B1120;
  }

  /* Toast */
  .toast {
    position: fixed;
    bottom: 22px;
    right: 24px;
    background: #0F172A;
    border: 1px solid rgba(6,182,212,0.55);
    color: #CFFAFE;
    font-family: var(--mono);
    font-size: 12px;
    padding: 10px 14px;
    border-radius: 8px;
    box-shadow: 0 10px 28px rgba(0,0,0,0.45);
    opacity: 0;
    transform: translateY(10px);
    transition: all 0.2s ease;
    pointer-events: none;
    z-index: 150;
  }
  .toast.show { opacity: 1; transform: translateY(0); }

  /* Footer */
  .footer {
    margin-top: 24px;
    padding-top: 16px;
    border-top: 1px solid var(--border);
    display: flex;
    justify-content: space-between;
    align-items: center;
    flex-wrap: wrap;
    gap: 10px;
    font-size: 12px;
    color: var(--dim);
  }
  .footer a { color: var(--cyan); text-decoration: none; }
  .footer a:hover { text-decoration: underline; }

  @media (max-width: 960px) {
    .kpi-grid { grid-template-columns: repeat(2, 1fr); }
    .dist-grid { grid-template-columns: 1fr; }
    .bar-row { grid-template-columns: 150px 1fr 30px; }
  }
  @media (max-width: 640px) {
    .kpi-grid { grid-template-columns: 1fr; }
    .row-buyer { max-width: 220px; }
    .hide-sm { display: none; }
  }
</style>
</head>
<body>
<div class="shell">
  <header class="topbar">
    <div class="brand">
      <div class="radar-mark" aria-hidden="true">
        <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="#06B6D4" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
          <circle cx="12" cy="12" r="9" opacity="0.45"></circle>
          <circle cx="12" cy="12" r="5" opacity="0.7"></circle>
          <path d="M12 12 L18.5 5.5"></path>
          <circle cx="12" cy="12" r="1.5" fill="#06B6D4"></circle>
        </svg>
      </div>
      <div>
        <div class="brand-title">SIGNAL RADAR <span>//</span> EU &amp; FR INSTITUTIONAL MONITOR</div>
        <div class="brand-sub">Automated primary-source procurement &amp; industrial policy intelligence</div>
      </div>
    </div>
    <div class="header-right" id="healthBadges"></div>
  </header>

  <section class="kpi-grid" id="kpiGrid"></section>

  <section class="dist-grid">
    <div class="panel">
      <div class="panel-title"><span>Distribution by Source</span><span style="color:var(--dim)">Click to filter</span></div>
      <div id="sourceBars"></div>
    </div>
    <div class="panel">
      <div class="panel-title"><span>Distribution by Strategic Sector</span><span style="color:var(--dim)">Click to filter</span></div>
      <div id="sectorBars"></div>
    </div>
  </section>

  <section class="toolbar">
    <div class="toolbar-top">
      <div class="search-wrap">
        <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
          <circle cx="11" cy="11" r="8"></circle><path d="m21 21-4.3-4.3"></path>
        </svg>
        <input id="searchInput" class="search-input" type="text" placeholder="Search title, buyer, country, CPV, or strategic tag (e.g. cyber, defense, France 2030)...">
      </div>
      <select id="sortSelect" class="select-ctrl" aria-label="Sort signals">
        <option value="score_desc">Sort: Score (High → Low)</option>
        <option value="date_desc">Sort: Published (Newest)</option>
        <option value="deadline_asc">Sort: Deadline (Soonest)</option>
      </select>
      <button id="resetBtn" class="btn" type="button">Reset</button>
      <button id="exportCsvBtn" class="btn btn-primary" type="button">Export CSV ↓</button>
    </div>
    <div class="chips-row">
      <div class="chip-group" id="sourceChips"></div>
      <div class="chip-group" id="sectorChips"></div>
      <div class="results-meta" id="resultsMeta"></div>
    </div>
  </section>

  <section class="table-wrap">
    <table>
      <thead>
        <tr>
          <th style="width:66px">Score</th>
          <th style="width:118px">Source</th>
          <th>Title &amp; Contracting Authority</th>
          <th style="width:76px" class="hide-sm">Country</th>
          <th style="width:200px" class="hide-sm">Sector</th>
          <th style="width:104px">Published</th>
          <th style="width:128px" class="hide-sm">Deadline</th>
        </tr>
      </thead>
      <tbody id="signalsBody"></tbody>
    </table>
    <div id="emptyState" class="empty-state" style="display:none">No verified signals match your current filters.</div>
  </section>

  <footer class="footer">
    <div>SIGNAL RADAR — Built by <strong style="color:var(--text)">Allan Machado</strong> · <a href="mailto:allan.machado.ajm@gmail.com">allan.machado.ajm@gmail.com</a></div>
    <div>Live primary sources: BOAMP OpenData · TED Europa v3 · data.gouv.fr · Zero fabricated records</div>
  </footer>
</div>

<div class="drawer-backdrop" id="drawerBackdrop"></div>
<aside class="drawer" id="detailDrawer" aria-label="Signal detail drawer">
  <div class="drawer-header">
    <div id="drawerHeaderMeta" style="display:flex;align-items:center;gap:8px;flex-wrap:wrap"></div>
    <button class="drawer-close" id="drawerClose" type="button" aria-label="Close detail">&times;</button>
  </div>
  <div class="drawer-body" id="drawerBody"></div>
  <div class="drawer-footer">
    <a id="drawerPrimaryLink" class="btn btn-primary" href="#" target="_blank" rel="noopener noreferrer">Open Primary Source ↗</a>
    <button id="copyCitationBtn" class="btn" type="button">Copy Citation</button>
    <button id="copyJsonBtn" class="btn" type="button">Copy JSON</button>
  </div>
</aside>

<div class="toast" id="toast"></div>

<script src="./data.js"></script>
<script>
(function () {
  const SIGNALS = window.SIGNAL_RADAR_DATA || [];
  const STATS = window.SIGNAL_RADAR_STATS || {};
  const TODAY_ISO = STATS.reference_date || new Date().toISOString().slice(0, 10);

  const state = {
    source: "ALL",
    sector: "ALL",
    query: "",
    sort: "score_desc",
    selected: null
  };

  const els = {
    healthBadges: document.getElementById("healthBadges"),
    kpiGrid: document.getElementById("kpiGrid"),
    sourceBars: document.getElementById("sourceBars"),
    sectorBars: document.getElementById("sectorBars"),
    sourceChips: document.getElementById("sourceChips"),
    sectorChips: document.getElementById("sectorChips"),
    searchInput: document.getElementById("searchInput"),
    sortSelect: document.getElementById("sortSelect"),
    resetBtn: document.getElementById("resetBtn"),
    exportCsvBtn: document.getElementById("exportCsvBtn"),
    resultsMeta: document.getElementById("resultsMeta"),
    signalsBody: document.getElementById("signalsBody"),
    emptyState: document.getElementById("emptyState"),
    drawerBackdrop: document.getElementById("drawerBackdrop"),
    detailDrawer: document.getElementById("detailDrawer"),
    drawerClose: document.getElementById("drawerClose"),
    drawerHeaderMeta: document.getElementById("drawerHeaderMeta"),
    drawerBody: document.getElementById("drawerBody"),
    drawerPrimaryLink: document.getElementById("drawerPrimaryLink"),
    copyCitationBtn: document.getElementById("copyCitationBtn"),
    copyJsonBtn: document.getElementById("copyJsonBtn"),
    toast: document.getElementById("toast")
  };

  function esc(str) {
    return String(str == null ? "" : str)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  function showToast(msg) {
    els.toast.textContent = msg;
    els.toast.classList.add("show");
    clearTimeout(showToast._t);
    showToast._t = setTimeout(() => els.toast.classList.remove("show"), 2300);
  }

  function renderHeader() {
    const health = STATS.source_health || [];
    const pills = health.map(h => {
      const ok = h.status === "OK";
      return `<span class="health-pill" title="Latency: ${h.latency_ms}ms · Raw: ${h.raw_count}"><span class="dot ${ok ? "" : "degraded"}"></span>${esc(h.label)}</span>`;
    }).join("");
    const ts = (STATS.generated_at_utc || "").replace("T", " ").replace("+00:00", " UTC");
    els.healthBadges.innerHTML = `${pills}<span class="ts-pill">${esc(ts || "LIVE SNAPSHOT")}</span>`;
  }

  function renderKPIs() {
    const cards = [
      {
        label: "Total Verified Signals",
        value: STATS.total_signals || SIGNALS.length,
        sub: `${STATS.raw_collected || SIGNALS.length} raw fetched · ${STATS.deduplicated_out || 0} ${(STATS.deduplicated_out || 0) === 1 ? "dupe" : "dupes"} removed`,
        accent: "var(--cyan)"
      },
      {
        label: "Open / Active Notices",
        value: STATS.open_or_active != null ? STATS.open_or_active : SIGNALS.length,
        sub: `Future deadline or live dataset`,
        accent: "var(--emerald)"
      },
      {
        label: "High-Priority (Score ≥ 70)",
        value: STATS.high_priority_70plus || 0,
        sub: `Average relevance score: ${STATS.avg_score || "—"}/100`,
        accent: "var(--amber)"
      },
      {
        label: "Cross-Border Coverage",
        value: `${STATS.countries_count || 0} EU`,
        sub: `${STATS.sources_count || 3} live public API feeds`,
        accent: "var(--violet)"
      }
    ];
    els.kpiGrid.innerHTML = cards.map(c => `
      <div class="kpi-card" style="--accent:${c.accent}">
        <div class="kpi-label">${esc(c.label)}</div>
        <div class="kpi-value">${esc(c.value)}</div>
        <div class="kpi-sub">${esc(c.sub)}</div>
      </div>
    `).join("");
  }

  function renderBars() {
    const total = Math.max(1, SIGNALS.length);
    const srcColors = { "BOAMP FR": "#3B82F6", "TED EU": "#8B5CF6", "INSTITUTIONAL": "#F59E0B" };
    const srcEntries = Object.entries(STATS.by_source || {});
    els.sourceBars.innerHTML = srcEntries.map(([name, count]) => `
      <div class="bar-row" data-filter-source="${esc(name)}">
        <div class="bar-name">${esc(name)}</div>
        <div class="bar-track"><div class="bar-fill" style="width:${Math.round(count / total * 100)}%;background:${srcColors[name] || "#06B6D4"}"></div></div>
        <div class="bar-count">${count}</div>
      </div>
    `).join("");

    const secColors = {
      "Defense & Dual-Use": "#3B82F6",
      "AI & Cyber": "#06B6D4",
      "Semiconductors & Critical Tech": "#8B5CF6",
      "Energy & Sovereignty": "#10B981"
    };
    const secEntries = Object.entries(STATS.by_sector || {});
    els.sectorBars.innerHTML = secEntries.map(([name, count]) => `
      <div class="bar-row" data-filter-sector="${esc(name)}">
        <div class="bar-name">${esc(name)}</div>
        <div class="bar-track"><div class="bar-fill" style="width:${Math.round(count / total * 100)}%;background:${secColors[name] || "#06B6D4"}"></div></div>
        <div class="bar-count">${count}</div>
      </div>
    `).join("");

    document.querySelectorAll("[data-filter-source]").forEach(el => {
      el.addEventListener("click", () => {
        const val = el.getAttribute("data-filter-source");
        state.source = (state.source === val) ? "ALL" : val;
        renderChips();
        renderTable();
      });
    });
    document.querySelectorAll("[data-filter-sector]").forEach(el => {
      el.addEventListener("click", () => {
        const val = el.getAttribute("data-filter-sector");
        state.sector = (state.sector === val) ? "ALL" : val;
        renderChips();
        renderTable();
      });
    });
  }

  function renderChips() {
    const sources = ["ALL", "BOAMP FR", "TED EU", "INSTITUTIONAL"];
    els.sourceChips.innerHTML = `<span class="chip-label">Source</span>` + sources.map(s =>
      `<button class="chip ${state.source === s ? "active" : ""}" data-src="${esc(s)}" type="button">${esc(s)}</button>`
    ).join("");

    const sectors = ["ALL", "Defense & Dual-Use", "AI & Cyber", "Semiconductors & Critical Tech", "Energy & Sovereignty"];
    els.sectorChips.innerHTML = `<span class="chip-label">Sector</span>` + sectors.map(s =>
      `<button class="chip ${state.sector === s ? "active" : ""}" data-sec="${esc(s)}" type="button">${esc(s === "Semiconductors & Critical Tech" ? "Semiconductors & Tech" : s)}</button>`
    ).join("");

    els.sourceChips.querySelectorAll(".chip").forEach(btn => {
      btn.addEventListener("click", () => {
        state.source = btn.getAttribute("data-src");
        renderChips();
        renderTable();
      });
    });
    els.sectorChips.querySelectorAll(".chip").forEach(btn => {
      btn.addEventListener("click", () => {
        state.sector = btn.getAttribute("data-sec");
        renderChips();
        renderTable();
      });
    });
  }

  function getFiltered() {
    const q = state.query.trim().toLowerCase();
    const filtered = SIGNALS.filter(item => {
      if (state.source !== "ALL" && item.source_label !== state.source) return false;
      if (state.sector !== "ALL" && item.sector !== state.sector) return false;
      if (q) {
        const hay = [
          item.id, item.title, item.buyer, item.country, item.sector,
          item.summary, (item.tags || []).join(" ")
        ].join(" ").toLowerCase();
        if (!hay.includes(q)) return false;
      }
      return true;
    });

    filtered.sort((a, b) => {
      if (state.sort === "date_desc") {
        return (b.published_date || "").localeCompare(a.published_date || "") || (b.score - a.score);
      }
      if (state.sort === "deadline_asc") {
        const ad = a.deadline || "9999-99-99";
        const bd = b.deadline || "9999-99-99";
        return ad.localeCompare(bd) || (b.score - a.score);
      }
      return (b.score - a.score) || (b.published_date || "").localeCompare(a.published_date || "");
    });
    return filtered;
  }

  function scoreClass(s) {
    if (s >= 75) return "score-high";
    if (s >= 55) return "score-mid";
    return "score-low";
  }

  function renderTable() {
    const rows = getFiltered();
    els.resultsMeta.innerHTML = `Showing <strong>${rows.length}</strong> of ${SIGNALS.length} signals`;
    if (!rows.length) {
      els.signalsBody.innerHTML = "";
      els.emptyState.style.display = "block";
      return;
    }
    els.emptyState.style.display = "none";

    els.signalsBody.innerHTML = rows.map(item => {
      const isOpen = item.deadline && item.deadline >= TODAY_ISO;
      const dlHtml = item.deadline
        ? `${esc(item.deadline)}${isOpen ? `<span class="open-chip">OPEN</span>` : ""}`
        : (item.source === "INSTITUTIONAL" ? `<span style="color:var(--amber)">ONGOING</span>` : "—");
      return `
        <tr data-id="${esc(item.id)}">
          <td><span class="score-pill ${scoreClass(item.score)}">${item.score}</span></td>
          <td><span class="src-badge src-${esc(item.source)}">${esc(item.source_label)}</span></td>
          <td>
            <div class="row-title">${esc(item.title)}</div>
            <div class="row-buyer">${esc(item.buyer)}</div>
          </td>
          <td class="hide-sm"><span class="country-code">${esc(item.country)}</span></td>
          <td class="hide-sm"><span class="sector-tag">${esc(item.sector)}</span></td>
          <td class="date-cell">${esc(item.published_date || "—")}</td>
          <td class="date-cell hide-sm">${dlHtml}</td>
        </tr>
      `;
    }).join("");

    els.signalsBody.querySelectorAll("tr").forEach(tr => {
      tr.addEventListener("click", () => {
        const id = tr.getAttribute("data-id");
        const found = SIGNALS.find(x => x.id === id);
        if (found) openDrawer(found);
      });
    });
  }

  function openDrawer(item) {
    state.selected = item;
    const bd = item.score_breakdown || {};
    const bdItems = [
      ["Keyword Fit", bd.keyword_fit || 0, 40, "#06B6D4"],
      ["Recency", bd.recency || 0, 25, "#10B981"],
      ["Open Window", bd.open_window || 0, 20, "#3B82F6"],
      ["Source Priority", bd.source_priority || 0, 15, "#8B5CF6"]
    ];

    els.drawerHeaderMeta.innerHTML = `
      <span class="src-badge src-${esc(item.source)}">${esc(item.source_label)}</span>
      <span class="score-pill ${scoreClass(item.score)}">${item.score}</span>
      <span style="font-family:var(--mono);font-size:11px;color:var(--dim)">${esc(item.id)}</span>
    `;

    els.drawerBody.innerHTML = `
      <h2 class="drawer-title">${esc(item.title)}</h2>
      <div class="meta-grid">
        <div class="meta-box"><div class="meta-k">Contracting Authority</div><div class="meta-v">${esc(item.buyer)}</div></div>
        <div class="meta-box"><div class="meta-k">Country</div><div class="meta-v">${esc(item.country)}</div></div>
        <div class="meta-box"><div class="meta-k">Strategic Sector</div><div class="meta-v">${esc(item.sector)}</div></div>
        <div class="meta-box"><div class="meta-k">Published / Deadline</div><div class="meta-v">${esc(item.published_date || "—")} → ${esc(item.deadline || "Ongoing")}</div></div>
      </div>

      <div class="section-box">
        <div class="section-k">Relevance Score Breakdown (${item.score}/100)</div>
        ${bdItems.map(([label, val, max, color]) => `
          <div class="bd-row">
            <span style="color:var(--muted)">${label}</span>
            <div class="bar-track"><div class="bar-fill" style="width:${Math.round(val / max * 100)}%;background:${color}"></div></div>
            <span style="font-family:var(--mono);font-size:11px;text-align:right;color:var(--text)">${val}/${max}</span>
          </div>
        `).join("")}
      </div>

      <div class="section-box">
        <div class="section-k">Summary &amp; Source Context</div>
        <div style="font-size:13px;color:var(--text);line-height:1.55">${esc(item.summary)}</div>
      </div>

      <div class="section-box">
        <div class="section-k">Strategic Tags</div>
        <div class="tags-wrap">
          ${(item.tags || []).map(t => `<span class="tag-pill">${esc(t)}</span>`).join("")}
        </div>
      </div>
    `;

    els.drawerPrimaryLink.href = item.url;
    els.drawerBackdrop.classList.add("open");
    els.detailDrawer.classList.add("open");
  }

  function closeDrawer() {
    els.drawerBackdrop.classList.remove("open");
    els.detailDrawer.classList.remove("open");
  }

  function copyText(text, label) {
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(text).then(() => showToast(label)).catch(() => showToast(label));
    } else {
      const ta = document.createElement("textarea");
      ta.value = text;
      document.body.appendChild(ta);
      ta.select();
      try { document.execCommand("copy"); } catch (_) {}
      document.body.removeChild(ta);
      showToast(label);
    }
  }

  function exportCsv() {
    const rows = getFiltered();
    const cols = ["id", "source_label", "score", "title", "buyer", "country", "sector", "published_date", "deadline", "tags", "url"];
    const escCsv = v => `"${String(v == null ? "" : v).replace(/"/g, '""')}"`;
    const lines = [cols.join(",")];
    rows.forEach(r => {
      lines.push(cols.map(c => c === "tags" ? escCsv((r.tags || []).join(" | ")) : escCsv(r[c])).join(","));
    });
    const blob = new Blob([lines.join("\n")], { type: "text/csv;charset=utf-8;" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `signal_radar_export_${TODAY_ISO}.csv`;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    setTimeout(() => URL.revokeObjectURL(url), 1000);
    showToast(`Exported ${rows.length} filtered signals to CSV`);
  }

  // Wire events
  els.searchInput.addEventListener("input", e => { state.query = e.target.value; renderTable(); });
  els.sortSelect.addEventListener("change", e => { state.sort = e.target.value; renderTable(); });
  els.resetBtn.addEventListener("click", () => {
    state.source = "ALL"; state.sector = "ALL"; state.query = ""; state.sort = "score_desc";
    els.searchInput.value = ""; els.sortSelect.value = "score_desc";
    renderChips(); renderTable(); showToast("Filters reset");
  });
  els.exportCsvBtn.addEventListener("click", exportCsv);
  els.drawerClose.addEventListener("click", closeDrawer);
  els.drawerBackdrop.addEventListener("click", closeDrawer);
  els.copyCitationBtn.addEventListener("click", () => {
    if (!state.selected) return;
    const s = state.selected;
    copyText(`[${s.source_label}] ${s.title} — ${s.buyer} (${s.country}, ${s.published_date}). Score: ${s.score}/100. Source: ${s.url}`, "Citation copied to clipboard");
  });
  els.copyJsonBtn.addEventListener("click", () => {
    if (!state.selected) return;
    copyText(JSON.stringify(state.selected, null, 2), "JSON record copied to clipboard");
  });
  document.addEventListener("keydown", e => { if (e.key === "Escape") closeDrawer(); });

  // Boot
  renderHeader();
  renderKPIs();
  renderBars();
  renderChips();
  renderTable();
})();
</script>
</body>
</html>
"""


def build_site() -> None:
    DOCS_DIR.mkdir(parents=True, exist_ok=True)
    signals = json.loads((DATA_DIR / "signals_live.json").read_text(encoding="utf-8"))
    stats = json.loads((DATA_DIR / "stats.json").read_text(encoding="utf-8"))

    data_js = (
        "// Auto-generated from live primary-source pipeline\n"
        f"window.SIGNAL_RADAR_DATA = {json.dumps(signals, ensure_ascii=False)};\n"
        f"window.SIGNAL_RADAR_STATS = {json.dumps(stats, ensure_ascii=False)};\n"
    )
    (DOCS_DIR / "data.js").write_text(data_js, encoding="utf-8")
    (DOCS_DIR / "index.html").write_text(HTML_TEMPLATE, encoding="utf-8")

    print(f"Built docs/index.html and docs/data.js ({len(signals)} signals embedded).")


if __name__ == "__main__":
    build_site()
