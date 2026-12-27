"""Build v3.1 Enterprise Bloomberg-Styled Institutional Procurement & Intelligence Terminal.

Freezes MAJ 1-7 UI and surfaces enriched live data layers:
- BOAMP FR & TED EU active tenders (with disclosed EUR value, procedure, duration, lots, CPV)
- BOAMP & TED Contract Award Notices (who won + awarded value)
- EU Funding & Tenders Portal (EDF/EDIP, Digital Europe, Horizon Europe strategic calls)
- U.S. Federal Register / BIS export controls & Entity List updates
- EUR-Lex Official Journal EU legislative acts
- Key entity/program auto-tags, WoW history deltas & 2027 regulatory milestones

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
<title>SIGNAL TERMINAL // EU &amp; FR Institutional Procurement &amp; Intel</title>
<style>
  :root {
    --bg: #000000;
    --surface: #0D0E12;
    --card: #14161D;
    --hover: #1B1E28;
    --border: #242733;
    --border-hi: #34394A;
    --orange: #FF8000;
    --orange-alt: #FB8B1E;
    --orange-soft: rgba(255, 128, 0, 0.14);
    --blue: #3898FF;
    --blue-deep: #0068FF;
    --blue-soft: rgba(0, 104, 255, 0.16);
    --green: #00C805;
    --green-soft: rgba(0, 200, 5, 0.14);
    --teal: #14B8A6;
    --teal-soft: rgba(20, 184, 166, 0.15);
    --purple: #A78BFA;
    --purple-soft: rgba(167, 139, 250, 0.15);
    --red: #FF3B30;
    --red-soft: rgba(255, 59, 48, 0.15);
    --amber: #FFB800;
    --white: #FFFFFF;
    --text: #C8CDD8;
    --muted: #8A91A0;
    --dim: #5D6475;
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

  /* APP SHELL */
  .shell {
    display: flex;
    flex-direction: column;
    min-height: 100vh;
  }

  /* BLOOMBERG TOP FUNCTION BAR */
  .topbar {
    position: sticky;
    top: 0;
    z-index: 50;
    height: 52px;
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 14px;
    padding: 0 18px;
    background: #0A0B0E;
    border-bottom: 2px solid var(--orange);
  }
  .brand {
    display: flex;
    align-items: center;
    gap: 10px;
    flex-shrink: 0;
    cursor: pointer;
  }
  .brand-mark {
    width: 28px; height: 28px;
    background: var(--orange);
    color: #000000;
    border-radius: 3px;
    font-family: var(--mono);
    font-weight: 900;
    font-size: 14px;
    display: flex;
    align-items: center;
    justify-content: center;
    letter-spacing: -0.05em;
  }
  .brand-title {
    font-family: var(--mono);
    font-size: 13.5px;
    font-weight: 800;
    letter-spacing: 0.06em;
    color: var(--white);
    line-height: 1.1;
  }
  .brand-sub {
    font-size: 10px;
    color: var(--muted);
    letter-spacing: 0.03em;
  }

  .fn-nav {
    display: flex;
    align-items: stretch;
    height: 100%;
    gap: 2px;
    overflow-x: auto;
  }
  .fn-btn {
    display: inline-flex;
    align-items: center;
    gap: 7px;
    padding: 0 13px;
    background: transparent;
    border: none;
    border-bottom: 3px solid transparent;
    color: var(--muted);
    font-size: 12px;
    font-weight: 600;
    cursor: pointer;
    white-space: nowrap;
    transition: all 0.12s;
  }
  .fn-btn:hover { color: var(--white); background: #14161D; }
  .fn-btn.active {
    color: var(--white);
    background: #14161D;
    border-bottom-color: var(--orange);
  }
  .fkey {
    font-family: var(--mono);
    font-size: 10px;
    font-weight: 800;
    padding: 1px 5px;
    border-radius: 2px;
    background: #1E212B;
    color: var(--orange);
    border: 1px solid #303545;
  }
  .fn-btn.active .fkey {
    background: var(--orange);
    color: #000000;
    border-color: var(--orange);
  }
  .fn-count {
    font-family: var(--mono);
    font-size: 10px;
    background: var(--blue-soft);
    color: var(--blue);
    padding: 0 5px;
    border-radius: 99px;
    font-weight: 700;
  }

  .top-right {
    display: flex;
    align-items: center;
    gap: 8px;
    flex-shrink: 0;
  }
  .cmd-trigger {
    display: inline-flex;
    align-items: center;
    gap: 8px;
    height: 32px;
    width: 225px;
    padding: 0 10px;
    background: #000000;
    border: 1px solid var(--border-hi);
    border-radius: 3px;
    color: var(--muted);
    font-size: 12px;
    cursor: pointer;
    text-align: left;
  }
  .cmd-trigger:hover { border-color: var(--orange); color: var(--white); }
  .cmd-trigger span:first-child { flex: 1; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .kbd { font-family: var(--mono); font-size: 10px; color: var(--orange); }

  .btn {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    gap: 6px;
    height: 32px;
    padding: 0 12px;
    border-radius: 3px;
    font-size: 12px;
    font-weight: 600;
    cursor: pointer;
    border: 1px solid var(--border-hi);
    background: var(--card);
    color: var(--white);
    text-decoration: none;
    white-space: nowrap;
  }
  .btn:hover { border-color: var(--orange); }
  .btn-orange {
    background: var(--orange);
    border-color: var(--orange);
    color: #000000;
    font-weight: 700;
  }
  .btn-orange:hover { background: var(--orange-alt); }
  .btn-blue {
    background: var(--blue-soft);
    border-color: rgba(56, 152, 255, 0.45);
    color: var(--blue);
  }
  .btn-sm { height: 26px; padding: 0 9px; font-size: 11.5px; }

  .exp-wrap { position: relative; }
  .exp-menu {
    position: absolute;
    right: 0; top: 36px;
    width: 225px;
    background: var(--card);
    border: 1px solid var(--border-hi);
    border-radius: 4px;
    box-shadow: 0 16px 36px rgba(0, 0, 0, 0.8);
    display: none;
    flex-direction: column;
    padding: 4px;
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
    border-radius: 3px;
    cursor: pointer;
  }
  .exp-menu button:hover { background: var(--orange-soft); color: var(--orange); }

  /* SUB-STATUS STRIP WITH DISCREET WHITE LIVE TAPE */
  .subbar {
    height: 28px;
    display: flex;
    align-items: center;
    background: #050608;
    border-bottom: 1px solid var(--border);
    font-family: var(--mono);
    font-size: 10.5px;
    color: var(--muted);
    overflow: hidden;
  }
  .tape-anchor-left, .tape-anchor-right {
    position: relative;
    z-index: 2;
    flex-shrink: 0;
    height: 100%;
    display: flex;
    align-items: center;
    gap: 7px;
    padding: 0 14px;
    background: #050608;
    white-space: nowrap;
  }
  .tape-anchor-left { border-right: 1px solid var(--border); font-size: 10px; letter-spacing: 0.05em; }
  .tape-anchor-right { border-left: 1px solid var(--border); font-size: 10px; }
  .live-dot {
    display: inline-block;
    width: 6px; height: 6px;
    border-radius: 50%;
    background: var(--green);
  }
  .subbar strong { color: var(--white); font-weight: 600; }
  .tape-viewport {
    flex: 1;
    min-width: 0;
    height: 100%;
    overflow: hidden;
    display: flex;
    align-items: center;
    -webkit-mask-image: linear-gradient(90deg, transparent 0, #000 22px, #000 calc(100% - 22px), transparent 100%);
    mask-image: linear-gradient(90deg, transparent 0, #000 22px, #000 calc(100% - 22px), transparent 100%);
  }
  .tape-track {
    display: flex;
    align-items: center;
    gap: 20px;
    white-space: nowrap;
    padding-left: 20px;
    animation: tape-scroll 80s linear infinite;
  }
  .tape-viewport:hover .tape-track,
  .tape-track.paused {
    animation-play-state: paused;
  }
  @keyframes tape-scroll {
    0% { transform: translateX(0); }
    100% { transform: translateX(-50%); }
  }
  .tape-item {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    background: transparent;
    border: none;
    font-family: var(--mono);
    font-size: 10.5px;
    color: #E5E7EB;
    cursor: pointer;
    padding: 0;
    transition: color 0.12s;
  }
  .tape-item:hover { color: #FFFFFF; }
  .tape-src { color: #8A91A0; font-size: 9.5px; }
  .tape-score { color: var(--orange); font-weight: 700; font-size: 10px; }
  .tape-val { color: #39E75F; font-weight: 700; font-size: 9.5px; }
  .tape-sep { color: #34394A; }
  .tape-toggle {
    background: transparent;
    border: 1px solid #242733;
    color: #9CA3AF;
    border-radius: 2px;
    width: 20px;
    height: 18px;
    font-size: 8.5px;
    line-height: 1;
    cursor: pointer;
    display: inline-flex;
    align-items: center;
    justify-content: center;
  }
  .tape-toggle:hover { border-color: var(--orange); color: var(--white); }

  /* MAIN CONTENT */
  .content {
    flex: 1;
    width: 100%;
    max-width: 1480px;
    margin: 0 auto;
    padding: 20px 20px 36px;
  }
  .content.full { max-width: 100%; padding: 0; }
  .view { display: none; }
  .view.active { display: block; }
  .view.active.desk-view {
    display: grid;
    grid-template-columns: 1fr 440px;
    height: calc(100vh - 80px);
    overflow: hidden;
  }

  .page-head {
    display: flex;
    align-items: flex-end;
    justify-content: space-between;
    gap: 16px;
    margin-bottom: 16px;
    padding-bottom: 10px;
    border-bottom: 1px solid var(--border);
  }
  .page-kicker {
    font-family: var(--mono);
    font-size: 10.5px;
    font-weight: 700;
    color: var(--orange);
    text-transform: uppercase;
    letter-spacing: 0.09em;
    margin-bottom: 3px;
  }
  .page-head h1 {
    font-size: 20px;
    font-weight: 700;
    color: var(--white);
    letter-spacing: -0.015em;
  }
  .page-desc { font-size: 12.5px; color: var(--muted); }

  /* KPI CARDS */
  .kpi-strip {
    display: grid;
    grid-template-columns: repeat(6, 1fr);
    gap: 10px;
    margin-bottom: 12px;
  }
  .kpi {
    background: var(--surface);
    border: 1px solid var(--border);
    border-top: 3px solid var(--orange);
    border-radius: 3px;
    padding: 11px 12px;
  }
  .kpi.green { border-top-color: var(--green); }
  .kpi.red { border-top-color: var(--red); }
  .kpi.blue { border-top-color: var(--blue); }
  .kpi.teal { border-top-color: var(--teal); }
  .kpi.purple { border-top-color: var(--purple); }
  .kpi-label {
    font-family: var(--mono);
    font-size: 9.5px;
    text-transform: uppercase;
    letter-spacing: 0.05em;
    color: var(--muted);
  }
  .kpi-val {
    font-family: var(--mono);
    font-size: 21px;
    font-weight: 800;
    color: var(--white);
    line-height: 1.2;
    margin: 3px 0 2px;
    font-variant-numeric: tabular-nums;
  }
  .kpi-sub { font-size: 10.5px; color: var(--dim); }

  /* AUTO EXECUTIVE BRIEFING BAR */
  .exec-brief-bar {
    background: linear-gradient(90deg, rgba(255,128,0,0.08), #0D0E12 45%);
    border: 1px solid var(--border);
    border-left: 3px solid var(--orange);
    border-radius: 3px;
    padding: 10px 14px;
    margin-bottom: 12px;
    display: grid;
    grid-template-columns: repeat(3, 1fr);
    gap: 14px;
    font-size: 12px;
  }
  .eb-col strong { color: var(--white); }
  .eb-k {
    font-family: var(--mono);
    font-size: 9.5px;
    font-weight: 700;
    color: var(--orange);
    text-transform: uppercase;
    letter-spacing: 0.07em;
    margin-bottom: 2px;
  }
  .eb-link {
    background: transparent;
    border: none;
    color: var(--orange);
    text-decoration: underline;
    cursor: pointer;
    font-size: 12px;
    padding: 0;
  }

  /* 2027 REGULATORY MILESTONES STRIP */
  .milestones-strip {
    display: grid;
    grid-template-columns: repeat(5, 1fr);
    gap: 10px;
    margin-bottom: 16px;
  }
  .ms-card {
    display: flex;
    flex-direction: column;
    gap: 4px;
    background: var(--surface);
    border: 1px solid var(--border);
    border-left: 2px solid var(--purple);
    border-radius: 3px;
    padding: 9px 11px;
    text-decoration: none;
    transition: border-color 0.12s, background 0.12s;
  }
  .ms-card:hover { background: var(--hover); border-color: var(--orange); }
  .ms-top { display: flex; justify-content: space-between; align-items: center; gap: 6px; }
  .ms-date { font-family: var(--mono); font-size: 10.5px; font-weight: 800; color: var(--orange); }
  .ms-tag { font-family: var(--mono); font-size: 8.5px; font-weight: 700; padding: 1px 5px; border-radius: 2px; background: var(--purple-soft); color: var(--purple); }
  .ms-title { font-size: 11.5px; font-weight: 700; color: var(--white); line-height: 1.25; }
  .ms-detail { font-size: 10px; color: var(--muted); line-height: 1.3; }

  /* PRIORITY & SOURCE PILLS */
  .p-p1 { background: var(--red-soft); color: #FF6B63; border: 1px solid rgba(255,59,48,0.45); }
  .p-p2 { background: var(--orange-soft); color: var(--orange); border: 1px solid rgba(255,128,0,0.42); }
  .p-p3 { background: #1B1E28; color: #9CA3AF; border: 1px solid var(--border-hi); }
  .p-meta { background: #10131B; color: #93C5FD; border: 1px solid #263146; }
  .p-val { background: var(--green-soft); color: #39E75F; border: 1px solid rgba(0,200,5,0.4); }
  .p-award { background: var(--teal-soft); color: #2DD4BF; border: 1px solid rgba(20,184,166,0.45); }
  .p-grant { background: rgba(56,152,255,0.18); color: #60A5FA; border: 1px solid rgba(56,152,255,0.5); }
  .p-bis { background: rgba(255,59,48,0.16); color: #FCA5A5; border: 1px solid rgba(255,59,48,0.45); }
  .p-reg { background: var(--purple-soft); color: #C4B5FD; border: 1px solid rgba(167,139,250,0.45); }
  .p-ent { background: #1A1D28; color: #FBBF24; border: 1px solid #3B3624; }
  .winner-line { font-size: 11px; color: #2DD4BF; font-weight: 600; margin-top: 2px; }

  /* TAG CLOUD */
  .tag-cloud { display: flex; flex-wrap: wrap; gap: 6px; }
  .tag-btn {
    display: inline-flex;
    align-items: center;
    gap: 5px;
    padding: 5px 9px;
    border-radius: 3px;
    background: #14161D;
    border: 1px solid var(--border-hi);
    color: var(--text);
    font-family: var(--mono);
    font-size: 11px;
    cursor: pointer;
  }
  .tag-btn:hover { border-color: var(--orange); color: var(--white); background: var(--orange-soft); }
  .tag-btn span { color: var(--orange); font-weight: 700; }

  /* CODIR PRINT MODAL */
  .codir-bg {
    position: fixed;
    inset: 0;
    background: rgba(0,0,0,0.86);
    display: none;
    align-items: center;
    justify-content: center;
    padding: 20px;
    z-index: 250;
  }
  .codir-bg.open { display: flex; }
  .codir-sheet {
    width: min(1020px, 96vw);
    max-height: 92vh;
    overflow-y: auto;
    background: #FFFFFF;
    color: #0F172A;
    border-radius: 4px;
    box-shadow: 0 28px 70px rgba(0,0,0,0.85);
    padding: 24px 28px;
  }
  .codir-top {
    display: flex;
    justify-content: space-between;
    align-items: flex-start;
    gap: 16px;
    border-bottom: 3px solid #FF8000;
    padding-bottom: 12px;
    margin-bottom: 14px;
  }
  .codir-sheet h2 { font-size: 20px; color: #0F172A; margin-bottom: 2px; }
  .codir-kpis { display: grid; grid-template-columns: repeat(6, 1fr); gap: 8px; margin-bottom: 14px; }
  .codir-kpi { background: #F8FAFC; border: 1px solid #CBD5E1; border-top: 2px solid #0F172A; padding: 7px 9px; border-radius: 3px; }
  .codir-kpi .ck { font-size: 9px; text-transform: uppercase; color: #475569; font-weight: 700; }
  .codir-kpi .cv { font-family: var(--mono); font-size: 16px; font-weight: 800; color: #0F172A; }
  .codir-table { width: 100%; border-collapse: collapse; font-size: 11px; margin-top: 8px; }
  .codir-table th { background: #0F172A; color: #FFFFFF; padding: 6px 7px; font-size: 9.5px; text-align: left; }
  .codir-table td { padding: 6px 7px; border-bottom: 1px solid #E2E8F0; color: #1E293B; vertical-align: top; }
  .codir-table td.num { white-space: nowrap; }
  .codir-actions { display: flex; gap: 8px; }
  .codir-btn { padding: 6px 12px; border-radius: 3px; border: 1px solid #0F172A; background: #0F172A; color: #FFFFFF; font-size: 12px; font-weight: 600; cursor: pointer; }
  .codir-btn.alt { background: #FFFFFF; color: #0F172A; }
  @media print {
    body { background: #FFFFFF !important; }
    .shell, .cmd-bg, .toast { display: none !important; }
    .codir-bg { position: static; display: block !important; background: #FFFFFF; padding: 0; }
    .codir-sheet { width: 100%; max-height: none; box-shadow: none; padding: 0; }
    .codir-actions { display: none !important; }
  }

  /* PANELS */
  .panel {
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 3px;
    overflow: hidden;
  }
  .panel-hd {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 10px;
    padding: 10px 14px;
    background: #111318;
    border-bottom: 1px solid var(--border);
    font-family: var(--mono);
    font-size: 11px;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.06em;
    color: var(--orange);
  }
  .panel-hd .meta { color: var(--muted); font-weight: 500; text-transform: none; letter-spacing: 0; font-size: 11.5px; }
  .panel-bd { padding: 14px; }

  .brief-grid {
    display: grid;
    grid-template-columns: 1.55fr 1fr;
    gap: 16px;
    align-items: start;
  }

  /* PRIORITY QUEUE CARDS */
  .q-item {
    display: grid;
    grid-template-columns: 58px 1fr auto;
    gap: 12px;
    align-items: center;
    padding: 12px 14px;
    border-bottom: 1px solid var(--border);
    cursor: pointer;
    transition: background 0.1s;
  }
  .q-item:last-child { border-bottom: none; }
  .q-item:hover { background: var(--hover); }
  .match-box {
    text-align: center;
    padding: 5px 4px;
    border-radius: 3px;
    font-family: var(--mono);
    font-weight: 800;
    font-size: 13px;
  }
  .m-high { background: var(--green-soft); color: #39E75F; border: 1px solid rgba(0,200,5,0.4); }
  .m-mid  { background: var(--orange-soft); color: var(--orange); border: 1px solid rgba(255,128,0,0.4); }
  .m-low  { background: var(--blue-soft); color: var(--blue); border: 1px solid rgba(56,152,255,0.35); }
  .q-title {
    font-size: 13.5px;
    font-weight: 600;
    color: var(--white);
    line-height: 1.35;
    display: -webkit-box;
    -webkit-line-clamp: 2;
    -webkit-box-orient: vertical;
    overflow: hidden;
  }
  .q-meta {
    display: flex;
    align-items: center;
    gap: 6px;
    flex-wrap: wrap;
    margin-top: 4px;
    font-size: 11px;
    color: var(--muted);
  }
  .pill {
    display: inline-flex;
    align-items: center;
    padding: 1px 6px;
    border-radius: 2px;
    font-family: var(--mono);
    font-size: 10px;
    font-weight: 700;
    white-space: nowrap;
  }
  .p-boamp { background: var(--blue-soft); color: var(--blue); border: 1px solid rgba(56,152,255,0.35); }
  .p-ted   { background: var(--orange-soft); color: var(--orange); border: 1px solid rgba(255,128,0,0.4); }
  .p-inst  { background: rgba(255,184,0,0.13); color: var(--amber); border: 1px solid rgba(255,184,0,0.35); }
  .p-sec   { background: #1B1E28; color: #D4D7DF; border: 1px solid var(--border-hi); }
  .p-red   { background: var(--red-soft); color: #FF6B63; border: 1px solid rgba(255,59,48,0.4); }
  .p-green { background: var(--green-soft); color: #39E75F; border: 1px solid rgba(0,200,5,0.35); }

  /* SECTOR SHORTCUTS */
  .sec-grid {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 8px;
    margin-top: 12px;
  }
  .sec-tile {
    background: var(--card);
    border: 1px solid var(--border);
    border-left: 3px solid var(--orange);
    padding: 10px 12px;
    border-radius: 3px;
    cursor: pointer;
    text-align: left;
  }
  .sec-tile:hover { background: var(--hover); border-color: var(--orange); }
  .sec-tile .st-name { font-size: 12px; font-weight: 700; color: var(--white); }
  .sec-tile .st-n { font-family: var(--mono); font-size: 11px; color: var(--orange); margin-top: 2px; }

  /* DESK SPLIT PANE (F2) */
  .desk-left {
    display: flex;
    flex-direction: column;
    min-width: 0;
    min-height: 0;
    border-right: 1px solid var(--border);
    background: var(--bg);
  }
  .desk-filters {
    padding: 10px 16px;
    background: #0D0E12;
    border-bottom: 1px solid var(--border);
    display: flex;
    flex-direction: column;
    gap: 8px;
  }
  .f-row { display: flex; align-items: center; gap: 7px; flex-wrap: wrap; }
  .input-box {
    flex: 1 1 220px;
    height: 32px;
    background: #000000;
    border: 1px solid var(--border-hi);
    color: var(--white);
    padding: 0 11px;
    border-radius: 3px;
    font-size: 12.5px;
    outline: none;
  }
  .input-box:focus { border-color: var(--orange); }
  .f-sel {
    height: 32px;
    background: #000000;
    border: 1px solid var(--border-hi);
    color: var(--white);
    padding: 0 9px;
    border-radius: 3px;
    font-size: 11.5px;
    outline: none;
    cursor: pointer;
  }
  .tab-chip {
    padding: 4px 9px;
    border-radius: 3px;
    border: 1px solid var(--border);
    background: #000000;
    color: var(--muted);
    font-size: 11px;
    font-weight: 600;
    cursor: pointer;
  }
  .tab-chip:hover { color: var(--white); border-color: var(--border-hi); }
  .tab-chip.active {
    background: var(--orange-soft);
    border-color: var(--orange);
    color: var(--orange);
  }
  .kind-chip.active {
    background: var(--blue-soft);
    border-color: var(--blue);
    color: var(--blue);
  }
  .table-area { flex: 1; overflow: auto; min-height: 0; }
  table { width: 100%; border-collapse: collapse; text-align: left; }
  thead th {
    position: sticky; top: 0; z-index: 4;
    background: #111318;
    color: var(--muted);
    font-family: var(--mono);
    font-size: 10px;
    text-transform: uppercase;
    letter-spacing: 0.05em;
    padding: 9px 11px;
    border-bottom: 1px solid var(--border);
    white-space: nowrap;
  }
  tbody tr {
    border-bottom: 1px solid #1A1D26;
    cursor: pointer;
    transition: background 0.1s;
  }
  tbody tr:hover { background: var(--surface); }
  tbody tr.selected { background: rgba(255, 128, 0, 0.09); box-shadow: inset 3px 0 0 var(--orange); }
  tbody td { padding: 10px 11px; vertical-align: middle; font-size: 12.5px; }
  .t-title { font-weight: 600; color: var(--white); display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden; line-height: 1.32; }
  .t-buyer { font-size: 11px; color: var(--muted); margin-top: 2px; }
  .star { background: transparent; border: none; font-size: 16px; color: var(--dim); cursor: pointer; }
  .star.on { color: var(--orange); }

  /* DOSSIER RIGHT PANEL */
  .dossier {
    display: flex;
    flex-direction: column;
    min-height: 0;
    background: #0D0E12;
  }
  .dos-banner {
    padding: 9px 16px;
    font-family: var(--mono);
    font-size: 10.5px;
    font-weight: 700;
    letter-spacing: 0.05em;
    display: flex;
    justify-content: space-between;
    align-items: center;
  }
  .dos-banner.open { background: var(--green-soft); color: #39E75F; border-bottom: 1px solid rgba(0,200,5,0.3); }
  .dos-banner.urgent { background: var(--red-soft); color: #FF6B63; border-bottom: 1px solid rgba(255,59,48,0.35); }
  .dos-banner.award { background: var(--teal-soft); color: #2DD4BF; border-bottom: 1px solid rgba(20,184,166,0.35); }
  .dos-banner.reg { background: var(--purple-soft); color: #C4B5FD; border-bottom: 1px solid rgba(167,139,250,0.35); }
  .dos-banner.info { background: var(--blue-soft); color: var(--blue); border-bottom: 1px solid rgba(56,152,255,0.35); }
  .dos-body { flex: 1; overflow-y: auto; padding: 15px; }
  .dos-title { font-size: 15.5px; font-weight: 700; color: var(--white); line-height: 1.35; margin: 10px 0 12px; }
  .fact-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 7px; margin-bottom: 12px; }
  .fact { background: var(--card); border: 1px solid var(--border); border-radius: 3px; padding: 8px 10px; }
  .fact-k { font-family: var(--mono); font-size: 9px; text-transform: uppercase; color: var(--muted); letter-spacing: 0.05em; }
  .fact-v { font-size: 12px; font-weight: 600; color: var(--white); margin-top: 2px; word-break: break-word; }
  .dos-sec { background: var(--card); border: 1px solid var(--border); border-radius: 3px; padding: 10px 12px; margin-bottom: 11px; }
  .dos-sec-k { font-family: var(--mono); font-size: 10px; font-weight: 700; text-transform: uppercase; letter-spacing: 0.07em; color: var(--orange); margin-bottom: 7px; }
  .fit-row { display: grid; grid-template-columns: 128px 1fr 38px; align-items: center; gap: 8px; margin-bottom: 6px; font-size: 11.5px; }
  .fit-bar { height: 6px; background: #07080A; border-radius: 2px; overflow: hidden; }
  .fit-fill { height: 100%; background: var(--orange); }
  .notes-area {
    width: 100%;
    min-height: 64px;
    background: #000000;
    border: 1px solid var(--border-hi);
    border-radius: 3px;
    padding: 8px 10px;
    font-size: 12px;
    color: var(--white);
    resize: vertical;
    margin-top: 8px;
    outline: none;
  }
  .notes-area:focus { border-color: var(--orange); }
  .dos-foot {
    padding: 11px 15px;
    background: #07080A;
    border-top: 1px solid var(--border);
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 8px;
  }

  /* MARKET & GEO (F3) */
  .geo-grid { display: grid; grid-template-columns: 1.25fr 1fr; gap: 16px; margin-bottom: 16px; }
  .map-box { position: relative; background: #050608; border: 1px solid var(--border); border-radius: 3px; }
  .map-tip { position: absolute; pointer-events: none; background: #14161D; border: 1px solid var(--orange); color: var(--white); padding: 5px 8px; font-family: var(--mono); font-size: 11px; border-radius: 3px; display: none; }
  .hm td, .hm th { text-align: center; padding: 7px 6px; font-family: var(--mono); font-size: 11px; }
  .hm td:first-child, .hm th:first-child { text-align: left; }
  .hm-cell { cursor: pointer; font-weight: 700; }
  .hm-cell:hover { outline: 1px solid var(--orange); }

  /* COMMAND PALETTE */
  .cmd-bg {
    position: fixed; inset: 0;
    background: rgba(0, 0, 0, 0.82);
    display: none; align-items: flex-start; justify-content: center;
    padding-top: 12vh; z-index: 200;
  }
  .cmd-bg.open { display: flex; }
  .cmd-box {
    width: min(640px, 92vw);
    background: #0D0E12;
    border: 1px solid var(--orange);
    border-radius: 4px;
    box-shadow: 0 28px 64px rgba(0,0,0,0.9);
    overflow: hidden;
  }
  .cmd-box input {
    width: 100%; padding: 14px 16px;
    background: #000000; border: none; border-bottom: 1px solid var(--border);
    color: var(--white); font-size: 14px; outline: none;
  }
  .cmd-list { max-height: 360px; overflow-y: auto; padding: 6px; }
  .cmd-item { display: flex; justify-content: space-between; align-items: center; gap: 10px; padding: 9px 10px; border-radius: 3px; cursor: pointer; font-size: 12.5px; }
  .cmd-item:hover, .cmd-item.active { background: var(--orange-soft); color: var(--white); }
  .cmd-cat { font-family: var(--mono); font-size: 10px; color: var(--orange); text-transform: uppercase; }

  .toast {
    position: fixed; right: 20px; bottom: 20px;
    background: var(--orange); color: #000000;
    padding: 8px 14px; border-radius: 3px;
    font-family: var(--mono); font-size: 11.5px; font-weight: 800;
    opacity: 0; transform: translateY(8px); transition: all 0.18s;
    pointer-events: none; z-index: 300;
  }
  .toast.show { opacity: 1; transform: translateY(0); }

  @media (max-width: 1200px) {
    .milestones-strip { grid-template-columns: repeat(2, 1fr); }
    .kpi-strip { grid-template-columns: repeat(3, 1fr); }
  }
  @media (max-width: 1100px) {
    .kpi-strip { grid-template-columns: repeat(2, 1fr); }
    .brief-grid, .geo-grid, .exec-brief-bar { grid-template-columns: 1fr; }
    .view.active.desk-view { grid-template-columns: 1fr; height: auto; }
    .cmd-trigger { display: none; }
  }
</style>
</head>
<body>
<div class="shell">
  <!-- BLOOMBERG TOP FUNCTION BAR -->
  <header class="topbar">
    <div class="brand" id="brand-home">
      <div class="brand-mark">ST</div>
      <div>
        <div class="brand-title">SIGNAL TERMINAL</div>
        <div class="brand-sub">EU, FR &amp; US Defense / Tech Intel</div>
      </div>
    </div>

    <nav class="fn-nav" aria-label="Primary navigation">
      <button class="fn-btn active" data-view="briefing"><span class="fkey">F1</span>Briefing</button>
      <button class="fn-btn" data-view="desk"><span class="fkey">F2</span>Opportunities</button>
      <button class="fn-btn" data-view="geo"><span class="fkey">F3</span>Market &amp; Geo</button>
      <button class="fn-btn" data-view="pipeline"><span class="fkey">F4</span>Bid Pipeline <span class="fn-count" id="pipe-count">0</span></button>
      <button class="fn-btn" data-view="sources"><span class="fkey">F5</span>Sources &amp; SLA</button>
    </nav>

    <div class="top-right">
      <button class="cmd-trigger" id="cmd-open"><span>Search tenders, winners, BIS…</span><span class="kbd">Ctrl+K</span></button>
      <button class="btn" id="codir-open">Brief CODIR</button>
      <div class="exp-wrap">
        <button class="btn btn-orange" id="exp-toggle">Export ▾</button>
        <div class="exp-menu" id="exp-menu">
          <button id="exp-csv">All Filtered Signals (.csv)</button>
          <button id="exp-pipe">Tracked Bid Pipeline (.csv)</button>
          <button id="exp-md">Executive Briefing Memo (.md)</button>
        </div>
      </div>
    </div>
  </header>

  <!-- DISCREET WHITE LIVE TAPE SUBBAR -->
  <div class="subbar">
    <div class="tape-anchor-left">
      <span class="live-dot"></span>
      <span>LIVE TAPE</span>
      <span style="color:#34394A;">|</span>
      <strong id="sb-sync">—</strong>
    </div>
    <div class="tape-viewport">
      <div class="tape-track" id="tape-track"></div>
    </div>
    <div class="tape-anchor-right">
      <span>MON 07:00 CET</span>
      <button class="tape-toggle" id="tape-toggle" title="Pause / Resume live tape">❚❚</button>
    </div>
  </div>

  <!-- MAIN -->
  <main class="content" id="main-content">
    <!-- F1: EXECUTIVE BRIEFING -->
    <section class="view active" id="view-briefing">
      <div class="page-head">
        <div>
          <div class="page-kicker">F1 // Morning Executive Briefing</div>
          <h1>Strategic Procurement, Awards, Grants &amp; Regulatory Radar</h1>
          <div class="page-desc">Live feeds: BOAMP (FR), TED Europa v3 (EU), Contract Awards, EDF / Digital Europe / Horizon Europe grants, U.S. BIS Export Controls &amp; EUR-Lex.</div>
        </div>
        <button class="btn btn-orange" id="go-desk">Open Opportunities Desk →</button>
      </div>

      <div class="kpi-strip" id="f1-kpis"></div>

      <div class="exec-brief-bar" id="f1-exec-brief"></div>

      <div class="milestones-strip" id="f1-milestones"></div>

      <div class="brief-grid">
        <div class="panel">
          <div class="panel-hd">
            <span>Priority Bid &amp; Grant Queue — Top Open Opportunities</span>
            <span class="meta">Ranked by strategic fit, budget &amp; deadline urgency</span>
          </div>
          <div id="priority-queue"></div>
        </div>

        <div style="display:flex;flex-direction:column;gap:14px;">
          <div class="panel">
            <div class="panel-hd"><span>Sector Distribution</span><span class="meta">Active multi-source corpus</span></div>
            <div class="panel-bd" id="f1-sectors"></div>
          </div>

          <div class="panel">
            <div class="panel-hd"><span>Submission Window Horizon</span><span class="meta">Open tenders &amp; EU grants</span></div>
            <div class="panel-bd">
              <svg id="f1-horizon" viewBox="0 0 380 86" width="100%" height="86"></svg>
              <div class="sec-grid" id="f1-shortcuts"></div>
            </div>
          </div>

          <div class="panel">
            <div class="panel-hd"><span>Chronological Activity &amp; Deadlines</span><span class="meta">Dec 2026 – Mar 2027</span></div>
            <div class="panel-bd">
              <svg id="f1-timeline" viewBox="0 0 380 120" width="100%" height="120"></svg>
            </div>
          </div>
        </div>
      </div>
    </section>

    <!-- F2: OPPORTUNITIES DESK -->
    <section class="view desk-view" id="view-desk">
      <div class="desk-left">
        <div class="desk-filters">
          <div class="f-row" id="kind-tabs"></div>
          <div class="f-row">
            <input class="input-box" id="f-q" type="text" placeholder="Filter by title, authority, winner, entity (DGA, BIS, EDF…), or keyword…" autocomplete="off">
            <select class="f-sel" id="f-country"></select>
            <select class="f-sel" id="f-source"></select>
            <select class="f-sel" id="f-sort">
              <option value="score_desc">Sort: Best Strategic Fit</option>
              <option value="value_desc">Sort: Highest Value (€)</option>
              <option value="deadline_asc">Sort: Soonest Deadline</option>
              <option value="date_desc">Sort: Most Recent</option>
            </select>
          </div>
          <div class="f-row" style="justify-content:space-between;">
            <div id="sector-tabs" style="display:flex;gap:5px;flex-wrap:wrap;"></div>
            <div style="display:flex;align-items:center;gap:5px;flex-wrap:wrap;">
              <div id="prio-chips" style="display:flex;gap:4px;">
                <button class="tab-chip active" data-prio="ALL">All P</button>
                <button class="tab-chip" data-prio="P1">P1</button>
                <button class="tab-chip" data-prio="P2">P2</button>
                <button class="tab-chip" data-prio="P3">P3</button>
              </div>
              <button class="tab-chip" id="f-val-only">€ Disclosed</button>
              <button class="tab-chip" id="f-open-only">Open Only</button>
              <span class="num" style="font-size:11.5px;color:var(--muted);"><strong id="desk-count" style="color:var(--orange);">0</strong> results</span>
              <button class="btn btn-sm" id="f-reset">Clear</button>
            </div>
          </div>
        </div>

        <div class="table-area">
          <table>
            <thead>
              <tr>
                <th style="width:38px;">Track</th>
                <th style="width:66px;">Fit</th>
                <th>Opportunity / Authority / Winner</th>
                <th style="width:128px;">Source / CC</th>
                <th style="width:118px;">Value / Deadline</th>
              </tr>
            </thead>
            <tbody id="desk-tbody"></tbody>
          </table>
        </div>
      </div>

      <aside class="dossier" id="dossier"></aside>
    </section>

    <!-- F3: MARKET & GEO INTEL -->
    <section class="view" id="view-geo">
      <div class="page-head">
        <div>
          <div class="page-kicker">F3 // Cross-Border &amp; Entity Intelligence</div>
          <h1>Market, Geographic &amp; Ecosystem Footprint</h1>
          <div class="page-desc">Click any European/US node, matrix cell, entity, or technical tag to open filtered records in F2.</div>
        </div>
      </div>

      <div class="geo-grid">
        <div class="panel">
          <div class="panel-hd"><span>Transatlantic &amp; European Signal Map</span><span class="meta">Interactive node filter</span></div>
          <div class="panel-bd">
            <div class="map-box">
              <svg id="f3-map" viewBox="0 0 640 310" width="100%" height="280"></svg>
              <div class="map-tip" id="f3-tip"></div>
            </div>
          </div>
        </div>
        <div class="panel">
          <div class="panel-hd"><span>Country × Sector Matrix</span><span class="meta">Click cell to drill down</span></div>
          <div class="panel-bd" style="overflow-x:auto;">
            <table class="hm" id="f3-heatmap"></table>
          </div>
        </div>
      </div>

      <div class="geo-grid">
        <div class="panel">
          <div class="panel-hd"><span>Source × Sector Breakdown</span><span class="meta">Active tenders, awards, grants &amp; reg</span></div>
          <div class="panel-bd" style="overflow-x:auto;">
            <table class="hm" id="f3-src-sector"></table>
          </div>
        </div>
        <div style="display:flex;flex-direction:column;gap:14px;">
          <div class="panel">
            <div class="panel-hd"><span>Key Entities &amp; Flagship Programs</span><span class="meta">Auto-tagged across all feeds</span></div>
            <div class="panel-bd">
              <div class="tag-cloud" id="f3-entities"></div>
            </div>
          </div>
          <div class="panel">
            <div class="panel-hd"><span>Top Technical Tags</span><span class="meta">Click any tag to filter F2</span></div>
            <div class="panel-bd">
              <div class="tag-cloud" id="f3-tags"></div>
            </div>
          </div>
        </div>
      </div>

      <div class="geo-grid">
        <div class="panel">
          <div class="panel-hd"><span>Top Contracting Authorities &amp; Institutions</span><span class="meta">By active record count</span></div>
          <div class="panel-bd" id="f3-buyers"></div>
        </div>
        <div class="panel">
          <div class="panel-hd"><span>Strategic Fit Distribution</span><span class="meta" id="f3-avg">Mean: —</span></div>
          <div class="panel-bd">
            <svg id="f3-hist" viewBox="0 0 460 220" width="100%" height="220"></svg>
          </div>
        </div>
      </div>
    </section>

    <!-- F4: BID PIPELINE -->
    <section class="view" id="view-pipeline">
      <div class="page-head">
        <div>
          <div class="page-kicker">F4 // Team Qualification Workspace</div>
          <h1>Tracked Bid &amp; Grant Pipeline</h1>
          <div class="page-desc">Saved opportunities, Go / No-Go decisions, and analyst notes persisted automatically in your browser.</div>
        </div>
        <div style="display:flex;gap:8px;">
          <button class="btn" id="pipe-seed">Load Top 5 Priority</button>
          <button class="btn btn-orange" id="pipe-export-btn">Export Pipeline (.csv)</button>
        </div>
      </div>

      <div class="panel">
        <div class="panel-hd">
          <span>Active Qualification Queue</span>
          <div id="stage-filters" style="display:flex;gap:6px;"></div>
        </div>
        <div style="overflow-x:auto;" id="pipe-content"></div>
      </div>
    </section>

    <!-- F5: SOURCES & GOVERNANCE -->
    <section class="view" id="view-sources">
      <div class="page-head">
        <div>
          <div class="page-kicker">F5 // Compliance, SLA &amp; Auditability</div>
          <h1>Official Data Sources &amp; Governance</h1>
          <div class="page-desc">Every signal links directly to an authoritative public API notice. Zero fabricated amounts, zero personal data.</div>
        </div>
      </div>

      <div class="panel" style="margin-bottom:16px;">
        <div class="panel-hd"><span>Connected Official Public Feeds</span><span class="meta">Automated weekly refresh (Mon 07:00 CET)</span></div>
        <div style="overflow-x:auto;">
          <table>
            <thead>
              <tr><th>Official Feed</th><th>Status</th><th>Records Pulled</th><th>Response Time</th><th>Last Verified (UTC)</th></tr>
            </thead>
            <tbody id="f5-health"></tbody>
          </table>
        </div>
      </div>

      <div class="geo-grid">
        <div class="panel">
          <div class="panel-hd"><span>Strategic Fit Scoring Methodology (100 pts)</span></div>
          <table>
            <thead><tr><th>Criterion</th><th style="width:70px;">Weight</th><th>Business Definition</th></tr></thead>
            <tbody>
              <tr><td><strong style="color:var(--white);">Domain Relevance</strong></td><td class="num">40 pts</td><td>Alignment with Defense, Dual-Use, Cyber/AI, Semiconductors/Optics, Critical Minerals, and Energy Sovereignty.</td></tr>
              <tr><td><strong style="color:var(--white);">Publication Freshness</strong></td><td class="num">25 pts</td><td>Prioritizes recently published notices, export controls, and grants to maximize response time.</td></tr>
              <tr><td><strong style="color:var(--white);">Actionability Window</strong></td><td class="num">20 pts</td><td>Higher priority for open tenders/grants and active export-control or legislative changes.</td></tr>
              <tr><td><strong style="color:var(--white);">Source Authority</strong></td><td class="num">15 pts</td><td>Weighted toward official statutory portals (EC SEDIA, TED EU, US BIS, EUR-Lex, BOAMP FR).</td></tr>
            </tbody>
          </table>
        </div>

        <div class="panel">
          <div class="panel-hd"><span>Enterprise Compliance &amp; Contact</span></div>
          <div class="panel-bd" style="display:flex;flex-direction:column;gap:10px;font-size:12.5px;">
            <div><strong style="color:var(--white);">Zero Black-Box Policy:</strong> No AI-invented tenders or secondary scrapers. Every row stores its canonical government URL and discloses monetary amounts only when published officially.</div>
            <div><strong style="color:var(--white);">Noise Filtering:</strong> Automated exclusion of non-strategic municipal tenders (apparel, catering, waste, insurance, trade-show booths) and off-scope Horizon calls.</div>
            <div><strong style="color:var(--white);">Self-Hosted &amp; Autonomous:</strong> Refreshed every Monday at 07:00 CET via GitHub Actions with rolling WoW history in <span class="num">data/history.json</span>.</div>
            <div style="padding-top:8px;border-top:1px solid var(--border);color:var(--muted);">
              Maintained by <strong style="color:var(--orange);">Allan Machado</strong> — Public Affairs, Strategy &amp; Geopolitical Intelligence · Paris, France · <span class="num">allan.machado.ajm@gmail.com</span>
            </div>
          </div>
        </div>
      </div>
    </section>
  </main>
</div>

<!-- PRINTABLE CODIR MODAL -->
<div class="codir-bg" id="codir-modal">
  <div class="codir-sheet" id="codir-sheet"></div>
</div>

<!-- COMMAND PALETTE -->
<div class="cmd-bg" id="cmd-bg">
  <div class="cmd-box">
    <input id="cmd-in" type="text" placeholder="Type a view, sector, winner, BIS, EDF, export, or keyword…" autocomplete="off">
    <div class="cmd-list" id="cmd-list"></div>
  </div>
</div>

<div class="toast" id="toast"></div>

<script src="data.js"></script>
<script>
(() => {
  const SIGNALS = (window.SIGNAL_RADAR_DATA && window.SIGNAL_RADAR_DATA.signals) || [];
  const STATS = (window.SIGNAL_RADAR_DATA && window.SIGNAL_RADAR_DATA.stats) || {};
  const REF_DATE = STATS.reference_date || new Date().toISOString().slice(0, 10);
  const STORE_KEY = "signal_terminal_v3_pipeline";

  let pipeline = JSON.parse(localStorage.getItem(STORE_KEY) || "{}");
  let currentView = "briefing";
  let selectedId = SIGNALS[0] ? SIGNALS[0].id : null;
  let pipeFilter = "ALL";

  const filters = {
    q: "",
    kind: "ALL",
    sector: "ALL",
    country: "ALL",
    source: "ALL",
    prio: "ALL",
    valOnly: false,
    openOnly: false,
    sort: "score_desc",
  };

  function parseMeta(s) {
    const sum = String(s.summary || "");
    const deptM = sum.match(/Dept:\s*([^·]+)/i);
    const cpvM = sum.match(/CPV:\s*([0-9, ]+)/i);
    return {
      contractType: s.contract_type || "",
      procedureType: s.procedure_type || "",
      dept: deptM ? deptM[1].trim() : "",
      cpv: s.cpv_code || (cpvM ? cpvM[1].trim().split(",")[0].trim() : ""),
    };
  }

  function getPriority(s) {
    const du = daysTo(s.deadline);
    if (du !== null && du >= 0 && (du <= 15 || s.score >= 73)) {
      return { tier: "P1", label: "P1 ACTION", cls: "p-p1" };
    }
    if ((du !== null && du >= 0) || s.score >= 68) {
      return { tier: "P2", label: "P2 QUALIFY", cls: "p-p2" };
    }
    return { tier: "P3", label: "P3 WATCH", cls: "p-p3" };
  }

  const COORDS = {
    USA: [58, 168, "United States (BIS)"],
    FRA: [242, 198, "France"], DEU: [338, 150, "Germany"], POL: [432, 134, "Poland"],
    ITA: [352, 240, "Italy"], ESP: [176, 256, "Spain"], PRT: [130, 254, "Portugal"],
    BEL: [268, 146, "Belgium"], NLD: [284, 128, "Netherlands"], AUT: [380, 190, "Austria"],
    CZE: [388, 156, "Czechia"], SWE: [370, 68, "Sweden"], NOR: [315, 62, "Norway"],
    FIN: [446, 56, "Finland"], DNK: [324, 100, "Denmark"], ROU: [498, 212, "Romania"],
    LTU: [460, 104, "Lithuania"], LVA: [464, 86, "Latvia"], EST: [466, 68, "Estonia"],
    GRC: [478, 270, "Greece"], GBR: [204, 124, "UK"], IRL: [158, 122, "Ireland"],
    HUN: [428, 196, "Hungary"], SVK: [422, 174, "Slovakia"], BGR: [506, 240, "Bulgaria"],
    HRV: [396, 224, "Croatia"], SVN: [374, 210, "Slovenia"], LUX: [278, 162, "Luxembourg"],
    EUR: [305, 178, "EU-Wide"],
  };

  const esc = (s) => String(s ?? "").replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
  const daysTo = (d) => d ? Math.round((new Date(d + "T00:00:00Z") - new Date(REF_DATE + "T00:00:00Z")) / 86400000) : null;
  const isOpen = (s) => {
    const d = daysTo(s.deadline);
    return d !== null && d >= 0 && (s.notice_kind === "TENDER" || s.notice_kind === "FUNDING");
  };
  const matchCls = (n) => n >= 70 ? "m-high" : n >= 55 ? "m-mid" : "m-low";
  const srcPill = (src) => {
    if (src === "BOAMP") return "p-boamp";
    if (src === "TED") return "p-ted";
    if (src === "BOAMP_AWARD" || src === "TED_AWARD") return "p-award";
    if (src === "EU_FUNDING") return "p-grant";
    if (src === "US_BIS") return "p-bis";
    if (src === "EURLEX") return "p-reg";
    return "p-inst";
  };
  const fmtEurCompact = (n) => {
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
  const saveStore = () => {
    localStorage.setItem(STORE_KEY, JSON.stringify(pipeline));
    document.getElementById("pipe-count").textContent = Object.keys(pipeline).length;
  };
  const isTracked = (id) => Object.prototype.hasOwnProperty.call(pipeline, id);
  const toggleTrack = (id, e) => {
    if (e) e.stopPropagation();
    if (isTracked(id)) {
      delete pipeline[id];
      toast("Removed from Bid Pipeline");
    } else {
      pipeline[id] = { stage: "Qualifying", notes: "" };
      toast("Added to Bid Pipeline");
    }
    saveStore();
    renderDesk();
    renderBriefing();
    if (currentView === "pipeline") renderPipeline();
  };

  function switchView(v) {
    currentView = v;
    document.querySelectorAll(".fn-btn").forEach((b) => b.classList.toggle("active", b.dataset.view === v));
    document.querySelectorAll(".view").forEach((el) => el.classList.remove("active"));
    document.getElementById(`view-${v}`).classList.add("active");
    document.getElementById("main-content").classList.toggle("full", v === "desk");
    if (v === "desk") { syncDeskControls(); renderDesk(); }
    if (v === "pipeline") renderPipeline();
  }

  function matchKindFilter(s, kindKey) {
    if (kindKey === "ALL") return true;
    if (kindKey === "REG_ALL") return s.notice_kind === "EXPORT_CONTROL" || s.notice_kind === "REGULATORY";
    return s.notice_kind === kindKey;
  }

  function getFiltered() {
    const list = SIGNALS.filter((s) => {
      if (!matchKindFilter(s, filters.kind)) return false;
      if (filters.sector !== "ALL" && s.sector !== filters.sector) return false;
      if (filters.country !== "ALL" && s.country !== filters.country) return false;
      if (filters.source !== "ALL" && s.source !== filters.source) return false;
      if (filters.prio !== "ALL" && getPriority(s).tier !== filters.prio) return false;
      if (filters.valOnly && !s.value_display) return false;
      if (filters.openOnly && !isOpen(s)) return false;
      if (filters.q) {
        const hay = `${s.id} ${s.title} ${s.buyer} ${s.winner || ""} ${s.sector} ${s.country} ${s.procedure_type || ""} ${(s.tags || []).join(" ")} ${(s.entities || []).join(" ")}`.toLowerCase();
        if (!hay.includes(filters.q.toLowerCase())) return false;
      }
      return true;
    });
    list.sort((a, b) => {
      if (filters.sort === "value_desc") return ((b.value_eur || b.value_amount || 0) - (a.value_eur || a.value_amount || 0)) || (b.score - a.score);
      if (filters.sort === "deadline_asc") return (a.deadline || "9999-12-31").localeCompare(b.deadline || "9999-12-31");
      if (filters.sort === "date_desc") return (b.published_date || "").localeCompare(a.published_date || "");
      return (b.score - a.score) || (b.published_date || "").localeCompare(a.published_date || "");
    });
    return list;
  }

  function renderTape() {
    const top = [...SIGNALS].sort((a, b) => (isOpen(b) - isOpen(a)) || ((b.notice_kind === "EXPORT_CONTROL") - (a.notice_kind === "EXPORT_CONTROL")) || (b.score - a.score)).slice(0, 14);
    const items = top.map((s) => {
      const label = s.title.length > 50 ? s.title.slice(0, 50) + "…" : s.title;
      const valTag = s.value_display ? `<span class="tape-val">${esc(s.value_display)}</span>` : "";
      return `<button class="tape-item" data-tape-id="${esc(s.id)}"><span class="tape-src">${esc(s.source_label)}·${esc(s.country)}</span><span class="tape-score">${s.score}%</span>${valTag}<span>${esc(label)}</span></button><span class="tape-sep">·</span>`;
    }).join("");
    const track = document.getElementById("tape-track");
    track.innerHTML = items + items;
    track.querySelectorAll("[data-tape-id]").forEach((btn) => {
      btn.addEventListener("click", () => {
        selectedId = btn.dataset.tapeId;
        switchView("desk");
      });
    });
    const toggle = document.getElementById("tape-toggle");
    if (toggle && !toggle.dataset.bound) {
      toggle.dataset.bound = "1";
      toggle.addEventListener("click", () => {
        const paused = track.classList.toggle("paused");
        toggle.textContent = paused ? "▶" : "❚❚";
        toggle.title = paused ? "Resume live tape" : "Pause live tape";
      });
    }
  }

  function renderBriefing() {
    document.getElementById("sb-sync").textContent = (STATS.reference_date || (STATS.generated_at_utc || "").slice(0, 10));
    const openList = SIGNALS.filter(isOpen);
    const p1Count = SIGNALS.filter((s) => getPriority(s).tier === "P1").length;
    const awardsCount = SIGNALS.filter((s) => s.notice_kind === "AWARD").length;
    const fundingCount = SIGNALS.filter((s) => s.notice_kind === "FUNDING").length;
    const regCount = SIGNALS.filter((s) => s.notice_kind === "EXPORT_CONTROL" || s.notice_kind === "REGULATORY").length;
    const eurTotal = STATS.disclosed_value_eur_total || 0;
    const eurCount = STATS.disclosed_value_count || 0;
    const wow = STATS.wow_delta;
    const wowText = wow ? `${wow.total >= 0 ? "+" : ""}${wow.total} vs ${wow.prev_date}` : "Baseline snapshot";
    const countries = Object.keys(STATS.by_country || {});

    const kpis = [
      { l: "P1 Action Immédiate", v: p1Count, s: "Urgent ≤15d or fit ≥73%", c: "red" },
      { l: "Open Bids & Grants", v: openList.length, s: `${fundingCount} EU grants live`, c: "green" },
      { l: "Disclosed Value (€)", v: fmtEurCompact(eurTotal), s: `${eurCount} EUR-denominated notices`, c: "" },
      { l: "Awards (Who Won)", v: awardsCount, s: "BOAMP & TED winner intel", c: "teal" },
      { l: "BIS & EU Reg Alerts", v: regCount, s: "Export control & EUR-Lex", c: "purple" },
      { l: "Coverage & WoW", v: `${SIGNALS.length} / ${countries.length}c`, s: wowText, c: "blue" },
    ];
    document.getElementById("f1-kpis").innerHTML = kpis.map((k) =>
      `<div class="kpi ${k.c}"><div class="kpi-label">${k.l}</div><div class="kpi-val">${k.v}</div><div class="kpi-sub">${k.s}</div></div>`
    ).join("");

    // Auto Executive Strategic Summary Bar
    const secCounts = Object.entries(SIGNALS.reduce((a, s) => { a[s.sector] = (a[s.sector] || 0) + 1; return a; }, {})).sort((a, b) => b[1] - a[1]);
    const topSec = secCounts[0] || ["Defense & Dual-Use", 0];
    const topGrant = [...SIGNALS].filter((s) => s.notice_kind === "FUNDING" && s.value_eur).sort((a, b) => (b.value_eur || 0) - (a.value_eur || 0))[0];
    const latestBis = [...SIGNALS].filter((s) => s.source === "US_BIS").sort((a, b) => (b.published_date || "").localeCompare(a.published_date || ""))[0];
    document.getElementById("f1-exec-brief").innerHTML = `
      <div class="eb-col"><div class="eb-k">Dominant Sector</div><strong>${esc(topSec[0])}</strong> leads with ${topSec[1]} signals (${Math.round((topSec[1] / Math.max(SIGNALS.length, 1)) * 100)}% share).</div>
      <div class="eb-col"><div class="eb-k">Largest Live EU Grant</div>${topGrant ? `<button class="eb-link" id="jump-grant">${esc(topGrant.value_display)} — ${esc(topGrant.title.slice(0, 44))}…</button>` : "Monitoring SEDIA calls."}</div>
      <div class="eb-col"><div class="eb-k">Latest U.S. BIS Export Rule</div>${latestBis ? `<button class="eb-link" id="jump-bis">${esc(latestBis.published_date)}: ${esc(latestBis.title.slice(0, 44))}…</button>` : "No recent BIS alerts."}</div>
    `;
    if (topGrant) document.getElementById("jump-grant").addEventListener("click", () => { selectedId = topGrant.id; filters.kind = "ALL"; switchView("desk"); });
    if (latestBis) document.getElementById("jump-bis").addEventListener("click", () => { selectedId = latestBis.id; filters.kind = "ALL"; switchView("desk"); });

    // 2027 Strategic Regulatory & Funding Milestones Strip
    const msList = STATS.regulatory_milestones_2027 || [];
    const msBox = document.getElementById("f1-milestones");
    if (msBox) {
      msBox.innerHTML = msList.map((m) => `
        <a class="ms-card" href="${esc(m.url)}" target="_blank" rel="noopener">
          <div class="ms-top"><span class="ms-date">${esc(m.date)}</span><span class="ms-tag">${esc(m.tag)}</span></div>
          <div class="ms-title">${esc(m.title)} ↗</div>
          <div class="ms-detail">${esc(m.detail)}</div>
        </a>`).join("");
    }

    // Priority Queue (open tenders & grants first, high fit)
    const queue = [...SIGNALS].sort((a, b) => (isOpen(b) - isOpen(a)) || (b.score - a.score)).slice(0, 10);
    document.getElementById("priority-queue").innerHTML = queue.map((s) => {
      const du = daysTo(s.deadline);
      const pr = getPriority(s);
      const m = parseMeta(s);
      const dlBadge = isOpen(s)
        ? `<span class="pill ${du <= 14 ? "p-red" : "p-green"}">OPEN · ${du}d</span>`
        : s.notice_kind === "AWARD" ? `<span class="pill p-award">AWARDED</span>`
        : s.notice_kind === "EXPORT_CONTROL" ? `<span class="pill p-bis">BIS RULE</span>`
        : `<span class="pill p-inst">${esc(s.notice_kind)}</span>`;
      const trk = isTracked(s.id);
      return `<div class="q-item" data-open-id="${esc(s.id)}">
        <div class="match-box ${matchCls(s.score)}">${s.score}%</div>
        <div style="min-width:0;">
          <div class="q-title">${esc(s.title)}</div>
          <div class="q-meta">
            <span class="pill ${pr.cls}">${pr.tier}</span>
            <span class="pill ${srcPill(s.source)}">${esc(s.source_label)}</span>
            ${s.value_display ? `<span class="pill p-val">${esc(s.value_display)}</span>` : ""}
            ${m.procedureType ? `<span class="pill p-meta">${esc(m.procedureType.slice(0, 22))}</span>` : ""}
            <span style="overflow:hidden;text-overflow:ellipsis;white-space:nowrap;max-width:200px;">${esc(s.buyer)}</span>
            ${dlBadge}
          </div>
          ${s.winner ? `<div class="winner-line">Winner: ${esc(s.winner)}</div>` : ""}
        </div>
        <button class="btn btn-sm ${trk ? "btn-orange" : ""}" data-track-id="${esc(s.id)}">${trk ? "★ Tracked" : "+ Track"}</button>
      </div>`;
    }).join("");
    document.querySelectorAll("#priority-queue .q-item").forEach((el) => {
      el.addEventListener("click", () => { selectedId = el.dataset.openId; switchView("desk"); });
    });
    document.querySelectorAll("#priority-queue [data-track-id]").forEach((btn) => {
      btn.addEventListener("click", (e) => toggleTrack(btn.dataset.trackId, e));
    });

    // Sector distribution bars
    const bySec = Object.entries(SIGNALS.reduce((a, s) => { a[s.sector] = (a[s.sector] || 0) + 1; return a; }, {})).sort((a, b) => b[1] - a[1]);
    const maxSec = bySec[0] ? bySec[0][1] : 1;
    document.getElementById("f1-sectors").innerHTML = bySec.map(([sec, n]) => `
      <div style="margin-bottom:10px;cursor:pointer;" data-jump-sec="${esc(sec)}">
        <div style="display:flex;justify-content:space-between;font-size:12px;margin-bottom:4px;">
          <span style="color:var(--white);font-weight:600;">${esc(sec)}</span>
          <span class="num" style="color:var(--orange);font-weight:700;">${n}</span>
        </div>
        <div style="height:7px;background:#1B1E28;border-radius:2px;overflow:hidden;">
          <div style="height:100%;width:${(n / maxSec) * 100}%;background:var(--orange);"></div>
        </div>
      </div>`).join("");
    document.querySelectorAll("[data-jump-sec]").forEach((el) => {
      el.addEventListener("click", () => { filters.sector = el.dataset.jumpSec; filters.kind = "ALL"; switchView("desk"); });
    });

    // Horizon bars
    const buckets = [
      ["≤ 14 days", openList.filter((s) => daysTo(s.deadline) <= 14).length, "#FF3B30"],
      ["15–30 days", openList.filter((s) => { const d = daysTo(s.deadline); return d > 14 && d <= 30; }).length, "#FF8000"],
      ["31–60 days", openList.filter((s) => { const d = daysTo(s.deadline); return d > 30 && d <= 60; }).length, "#3898FF"],
      ["60+ days", openList.filter((s) => daysTo(s.deadline) > 60).length, "#00C805"],
    ];
    const hMax = Math.max(...buckets.map((b) => b[1]), 1);
    document.getElementById("f1-horizon").innerHTML = buckets.map(([lbl, n, col], i) => {
      const y = 6 + i * 20;
      const w = Math.max((n / hMax) * 235, 3);
      return `<text x="0" y="${y + 11}" fill="#8A91A0" font-family="monospace" font-size="11">${lbl}</text>
              <rect x="86" y="${y}" width="235" height="12" rx="2" fill="#1B1E28"/>
              <rect x="86" y="${y}" width="${w}" height="12" rx="2" fill="${col}"/>
              <text x="332" y="${y + 11}" fill="#FFFFFF" font-family="monospace" font-size="11" font-weight="700">${n}</text>`;
    }).join("");

    document.getElementById("f1-shortcuts").innerHTML = bySec.map(([sec, n]) =>
      `<button class="sec-tile" data-sc-sec="${esc(sec)}"><div class="st-name">${esc(sec)}</div><div class="st-n">${n} live signals →</div></button>`
    ).join("");
    document.querySelectorAll("[data-sc-sec]").forEach((b) => {
      b.addEventListener("click", () => { filters.sector = b.dataset.scSec; filters.kind = "ALL"; switchView("desk"); });
    });

    // Chronological Activity & Deadlines SVG Timeline (Dec 2026 - Mar 2027)
    const months = [
      { k: "2026-12", lbl: "Dec 26" },
      { k: "2027-01", lbl: "Jan 27" },
      { k: "2027-02", lbl: "Feb 27" },
      { k: "2027-03", lbl: "Mar 27" },
    ];
    const pubCounts = months.map((m) => SIGNALS.filter((s) => (s.published_date || "").startsWith(m.k)).length);
    const dlCounts = months.map((m) => SIGNALS.filter((s) => (s.deadline || "").startsWith(m.k)).length);
    const tMax = Math.max(...pubCounts, ...dlCounts, 1);
    const tlSvg = document.getElementById("f1-timeline");
    if (tlSvg) {
      tlSvg.innerHTML = months.map((m, i) => {
        const x = 44 + i * 82;
        const hp = Math.max(2, (pubCounts[i] / tMax) * 62);
        const hd = Math.max(2, (dlCounts[i] / tMax) * 62);
        return `
          <rect x="${x}" y="${84 - hp}" width="22" height="${hp}" rx="2" fill="#3898FF"/>
          <rect x="${x + 26}" y="${84 - hd}" width="22" height="${hd}" rx="2" fill="#FF8000"/>
          <text x="${x + 11}" y="${79 - hp}" fill="#3898FF" font-family="monospace" font-size="9" text-anchor="middle">${pubCounts[i]}</text>
          <text x="${x + 37}" y="${79 - hd}" fill="#FF8000" font-family="monospace" font-size="9" text-anchor="middle">${dlCounts[i]}</text>
          <text x="${x + 24}" y="99" fill="#8A91A0" font-family="monospace" font-size="10" text-anchor="middle">${m.lbl}</text>`;
      }).join("") + `
        <line x1="28" y1="84" x2="366" y2="84" stroke="#34394A"/>
        <rect x="28" y="109" width="8" height="6" fill="#3898FF"/><text x="40" y="115" fill="#8A91A0" font-family="monospace" font-size="9">Published</text>
        <rect x="115" y="109" width="8" height="6" fill="#FF8000"/><text x="127" y="115" fill="#8A91A0" font-family="monospace" font-size="9">Deadlines (Tenders + Grants)</text>`;
    }
  }

  function initDeskControls() {
    // Kind tab bar
    const kinds = [
      ["ALL", "All Signals"],
      ["TENDER", "Active Tenders"],
      ["AWARD", "Awards (Who Won)"],
      ["FUNDING", "EU Grants (EDF/Horizon)"],
      ["REG_ALL", "BIS & EU Reg"],
      ["INSTITUTIONAL", "Institutional Data"],
    ];
    document.getElementById("kind-tabs").innerHTML = kinds.map(([k, lbl]) => {
      const cnt = SIGNALS.filter((s) => matchKindFilter(s, k)).length;
      return `<button class="tab-chip kind-chip ${k === "ALL" ? "active" : ""}" data-ktab="${k}">${esc(lbl)} <span class="num" style="opacity:0.75;">(${cnt})</span></button>`;
    }).join("");
    document.querySelectorAll("[data-ktab]").forEach((btn) => {
      btn.addEventListener("click", () => {
        filters.kind = btn.dataset.ktab;
        syncDeskControls();
        renderDesk();
      });
    });

    // Dynamic source dropdown
    const srcs = [...new Set(SIGNALS.map((s) => s.source))].sort();
    const srcLabels = {};
    SIGNALS.forEach((s) => { srcLabels[s.source] = s.source_label; });
    document.getElementById("f-source").innerHTML = `<option value="ALL">Source: All (${srcs.length})</option>` +
      srcs.map((sc) => `<option value="${esc(sc)}">${esc(srcLabels[sc] || sc)}</option>`).join("");

    const countries = ["ALL", ...new Set(SIGNALS.map((s) => s.country).sort())];
    document.getElementById("f-country").innerHTML = countries.map((c) => `<option value="${esc(c)}">${c === "ALL" ? "Jurisdiction: All" : esc(c)}</option>`).join("");

    const sectors = ["ALL", ...new Set(SIGNALS.map((s) => s.sector).sort())];
    document.getElementById("sector-tabs").innerHTML = sectors.map((s) =>
      `<button class="tab-chip ${s === "ALL" ? "active" : ""}" data-stab="${esc(s)}">${s === "ALL" ? "All Sectors" : esc(s)}</button>`
    ).join("");
    document.querySelectorAll("[data-stab]").forEach((btn) => {
      btn.addEventListener("click", () => {
        filters.sector = btn.dataset.stab;
        syncDeskControls();
        renderDesk();
      });
    });
  }

  function syncDeskControls() {
    document.getElementById("f-q").value = filters.q;
    document.getElementById("f-country").value = filters.country;
    document.getElementById("f-source").value = filters.source;
    document.getElementById("f-sort").value = filters.sort;
    document.getElementById("f-open-only").classList.toggle("active", filters.openOnly);
    document.getElementById("f-val-only").classList.toggle("active", filters.valOnly);
    document.querySelectorAll("[data-ktab]").forEach((b) => b.classList.toggle("active", b.dataset.ktab === filters.kind));
    document.querySelectorAll("[data-stab]").forEach((b) => b.classList.toggle("active", b.dataset.stab === filters.sector));
    document.querySelectorAll("[data-prio]").forEach((b) => b.classList.toggle("active", b.dataset.prio === filters.prio));
  }

  function renderDesk() {
    const list = getFiltered();
    document.getElementById("desk-count").textContent = list.length;
    if (list.length && !list.some((s) => s.id === selectedId)) selectedId = list[0].id;
    const tb = document.getElementById("desk-tbody");
    if (!list.length) {
      tb.innerHTML = `<tr><td colspan="5" style="text-align:center;padding:48px;color:var(--muted);">No signals match your current filters.</td></tr>`;
      renderDossier();
      return;
    }
    tb.innerHTML = list.map((s) => {
      const trk = isTracked(s.id);
      const du = daysTo(s.deadline);
      const pr = getPriority(s);
      const m = parseMeta(s);
      const valLine = s.value_display ? `<div style="margin-bottom:2px;"><span class="pill p-val">${esc(s.value_display)}</span></div>` : "";
      const dlHtml = isOpen(s)
        ? `${valLine}<div class="num" style="color:${du <= 14 ? "#FF6B63" : "#39E75F"};font-weight:700;font-size:11.5px;">${esc(s.deadline)}</div><div style="font-size:10px;color:var(--muted);">Closing in ${du}d</div>`
        : `${valLine}<div class="num" style="color:var(--muted);font-size:11px;">${esc(s.published_date || s.notice_kind)}</div>`;
      const entLine = (s.entities || []).slice(0, 2).map((en) => `<span class="pill p-ent" style="font-size:9px;padding:0 4px;">${esc(en)}</span>`).join(" ");
      return `<tr class="${s.id === selectedId ? "selected" : ""}" data-id="${esc(s.id)}">
        <td style="text-align:center;"><button class="star ${trk ? "on" : ""}" data-star="${esc(s.id)}" title="Track in Bid Pipeline">${trk ? "★" : "☆"}</button></td>
        <td><div class="match-box ${matchCls(s.score)}" style="font-size:11.5px;padding:3px;">${s.score}%</div><div style="text-align:center;margin-top:3px;"><span class="pill ${pr.cls}" style="font-size:9px;padding:0 4px;">${pr.tier}</span></div></td>
        <td>
          <div class="t-title">${esc(s.title)}</div>
          <div class="t-buyer">${esc(s.buyer)} · ${esc(s.sector)}${m.procedureType ? ` · <span style="color:#93C5FD;">${esc(m.procedureType.slice(0, 24))}</span>` : ""} ${entLine}</div>
          ${s.winner ? `<div class="winner-line">Winner: ${esc(s.winner)}</div>` : ""}
        </td>
        <td><span class="pill ${srcPill(s.source)}">${esc(s.source_label)}</span><div class="num" style="font-size:10.5px;color:var(--muted);margin-top:3px;">${esc(s.country)}</div></td>
        <td>${dlHtml}</td>
      </tr>`;
    }).join("");
    tb.querySelectorAll("tr").forEach((tr) => {
      tr.addEventListener("click", () => {
        selectedId = tr.dataset.id;
        tb.querySelectorAll("tr").forEach((r) => r.classList.toggle("selected", r.dataset.id === selectedId));
        renderDossier();
      });
    });
    tb.querySelectorAll("[data-star]").forEach((btn) => {
      btn.addEventListener("click", (e) => toggleTrack(btn.dataset.star, e));
    });
    renderDossier();
  }

  function renderDossier() {
    const el = document.getElementById("dossier");
    const s = SIGNALS.find((x) => x.id === selectedId);
    if (!s) {
      el.innerHTML = `<div style="padding:36px 20px;color:var(--muted);">Select a signal to review the full executive dossier.</div>`;
      return;
    }
    const du = daysTo(s.deadline);
    let bCls = "info";
    let bTxt = `${s.notice_kind} RECORD`;
    if (isOpen(s)) {
      bCls = du <= 14 ? "urgent" : "open";
      bTxt = `OPEN FOR SUBMISSION — ${du} DAYS LEFT`;
    } else if (s.notice_kind === "AWARD") {
      bCls = "award";
      bTxt = "CONTRACT AWARD NOTICE (COMPETITOR INTEL)";
    } else if (s.notice_kind === "EXPORT_CONTROL" || s.notice_kind === "REGULATORY") {
      bCls = "reg";
      bTxt = s.notice_kind === "EXPORT_CONTROL" ? "U.S. BIS EXPORT CONTROL ALERT" : "EU OFFICIAL JOURNAL ACT";
    }
    const bd = s.score_breakdown || {};
    const entry = pipeline[s.id] || { stage: "Unreviewed", notes: "" };
    const trk = isTracked(s.id);
    const pr = getPriority(s);
    const meta = parseMeta(s);

    el.innerHTML = `
      <div class="dos-banner ${bCls}"><span>${bTxt}</span><span>${esc(s.id)}</span></div>
      <div class="dos-body">
        <div style="display:flex;gap:5px;align-items:center;flex-wrap:wrap;">
          <span class="pill ${pr.cls}">${pr.label}</span>
          <span class="pill ${srcPill(s.source)}">${esc(s.source_label)}</span>
          <span class="pill p-sec">${esc(s.country)}</span>
          ${s.value_display ? `<span class="pill p-val">${esc(s.value_display)}</span>` : ""}
          ${meta.dept ? `<span class="pill p-sec">Dept ${esc(meta.dept)}</span>` : ""}
          <span class="match-box ${matchCls(s.score)}" style="margin-left:auto;font-size:11.5px;padding:2px 8px;">${s.score}% FIT</span>
        </div>
        <div class="dos-title">${esc(s.title)}</div>

        ${s.winner ? `<div class="dos-sec" style="border-color:rgba(20,184,166,0.5);background:rgba(20,184,166,0.08);">
          <div class="dos-sec-k" style="color:#2DD4BF;">Awarded Winner (Competitive Intel)</div>
          <div style="font-size:13px;font-weight:700;color:var(--white);">${esc(s.winner)}</div>
        </div>` : ""}

        <div class="fact-grid">
          <div class="fact"><div class="fact-k">Authority / Issuer</div><div class="fact-v">${esc(s.buyer || "—")}</div></div>
          <div class="fact"><div class="fact-k">Sector</div><div class="fact-v">${esc(s.sector)}</div></div>
          <div class="fact"><div class="fact-k">Value / Budget</div><div class="fact-v num" style="color:${s.value_display ? "#39E75F" : "var(--muted)"};">${esc(s.value_display || "Undisclosed")}</div></div>
          <div class="fact"><div class="fact-k">Procedure / Type</div><div class="fact-v">${esc(meta.procedureType || meta.contractType || "—")}</div></div>
          <div class="fact"><div class="fact-k">Published</div><div class="fact-v num">${esc(s.published_date || "—")}</div></div>
          <div class="fact"><div class="fact-k">Submission Deadline</div><div class="fact-v num">${esc(s.deadline || "No fixed deadline")}</div></div>
          ${s.duration_display || s.lots_count ? `<div class="fact"><div class="fact-k">Duration / Lots</div><div class="fact-v num">${esc([s.duration_display, s.lots_count ? s.lots_count + " lots" : ""].filter(Boolean).join(" · "))}</div></div>` : ""}
          ${meta.cpv ? `<div class="fact"><div class="fact-k">CPV Code</div><div class="fact-v num">${esc(meta.cpv)}</div></div>` : ""}
        </div>

        ${(s.entities || []).length ? `<div class="dos-sec">
          <div class="dos-sec-k">Entities &amp; Flagship Programs</div>
          <div style="display:flex;gap:5px;flex-wrap:wrap;">
            ${s.entities.map((en) => `<button class="tag-btn" data-ent-q="${esc(en)}" style="font-size:10px;padding:3px 7px;">${esc(en)}</button>`).join("")}
          </div>
        </div>` : ""}

        <div class="dos-sec">
          <div class="dos-sec-k">Executive Summary</div>
          <div style="font-size:12px;color:var(--text);line-height:1.45;">${esc(s.summary)}</div>
        </div>

        <div class="dos-sec">
          <div class="dos-sec-k">Strategic Fit Assessment</div>
          ${[
            ["Domain Relevance", bd.keyword_fit || 0, 40],
            ["Publication Freshness", bd.recency || 0, 25],
            ["Actionability Window", bd.open_window || 0, 20],
            ["Source Authority", bd.source_priority || 0, 15],
          ].map(([k, v, m]) => `
            <div class="fit-row">
              <span style="color:var(--muted);">${k}</span>
              <div class="fit-bar"><div class="fit-fill" style="width:${Math.min(100, (v / m) * 100)}%;"></div></div>
              <span class="num" style="text-align:right;color:var(--white);font-weight:700;">${v}/${m}</span>
            </div>`).join("")}
        </div>

        <div class="dos-sec">
          <div class="dos-sec-k">Team Qualification (Auto-Saved)</div>
          <select class="f-sel" id="dos-stage" style="width:100%;height:32px;">
            ${["Unreviewed", "Qualifying", "Go — Bidding", "No-Go"].map((st) => `<option value="${st}" ${entry.stage === st ? "selected" : ""}>Stage: ${st}</option>`).join("")}
          </select>
          <textarea class="notes-area" id="dos-notes" placeholder="Add capture notes, consortium partners, bid owner, or compliance flags…">${esc(entry.notes || "")}</textarea>
        </div>

        <details style="font-size:11.5px;color:var(--muted);margin-top:6px;">
          <summary style="cursor:pointer;font-family:var(--mono);font-size:10.5px;">Technical Record (JSON)</summary>
          <pre style="margin-top:6px;background:#000;border:1px solid var(--border);padding:8px;border-radius:3px;font-size:10px;overflow-x:auto;color:var(--blue);">${esc(JSON.stringify(s, null, 2))}</pre>
        </details>
      </div>

      <div class="dos-foot">
        <a class="btn btn-orange" href="${esc(s.url)}" target="_blank" rel="noopener">Open Official Notice ↗</a>
        <button class="btn ${trk ? "btn-blue" : ""}" id="dos-track">${trk ? "★ Tracked in Pipeline" : "+ Add to Pipeline"}</button>
        <button class="btn btn-sm" id="dos-brief">Download Brief (.md)</button>
        <button class="btn btn-sm" id="dos-copy">Copy Citation</button>
      </div>
    `;

    el.querySelectorAll("[data-ent-q]").forEach((b) => {
      b.addEventListener("click", () => {
        filters.q = b.dataset.entQ;
        syncDeskControls();
        renderDesk();
      });
    });

    document.getElementById("dos-stage").addEventListener("change", (e) => {
      const st = e.target.value;
      if (st === "Unreviewed" && !document.getElementById("dos-notes").value.trim()) {
        delete pipeline[s.id];
      } else {
        pipeline[s.id] = { stage: st, notes: document.getElementById("dos-notes").value };
      }
      saveStore();
      toast(`Stage set: ${st}`);
    });
    document.getElementById("dos-notes").addEventListener("change", (e) => {
      pipeline[s.id] = { stage: document.getElementById("dos-stage").value === "Unreviewed" ? "Qualifying" : document.getElementById("dos-stage").value, notes: e.target.value };
      saveStore();
      toast("Notes saved");
    });
    document.getElementById("dos-track").addEventListener("click", () => toggleTrack(s.id));
    document.getElementById("dos-copy").addEventListener("click", () => {
      navigator.clipboard.writeText(`[${s.id}] ${s.title} — ${s.buyer} (${s.country})${s.value_display ? " | " + s.value_display : ""} | ${s.url}`).then(() => toast("Citation copied"));
    });
    document.getElementById("dos-brief").addEventListener("click", () => {
      const md = `# Intelligence Brief: ${s.id}\n\n- **Title:** ${s.title}\n- **Type:** ${s.notice_kind}\n- **Authority:** ${s.buyer}\n- **Jurisdiction:** ${s.country}\n- **Sector:** ${s.sector}\n- **Value / Budget:** ${s.value_display || "Undisclosed"}\n- **Procedure:** ${s.procedure_type || "—"}\n${s.winner ? `- **Awarded Winner:** ${s.winner}\n` : ""}- **Fit Score:** ${s.score}%\n- **Deadline:** ${s.deadline || "N/A"}\n- **Official Notice:** ${s.url}\n\n## Summary\n${s.summary}\n`;
      download(`${s.id}_brief.md`, md, "text/markdown");
      toast(`Downloaded ${s.id}_brief.md`);
    });
  }

  function renderGeo() {
    const byC = STATS.by_country || {};
    const maxC = Math.max(...Object.values(byC), 1);
    const svg = document.getElementById("f3-map");
    const grid = [];
    for (let x = 40; x < 640; x += 60) grid.push(`<line x1="${x}" y1="0" x2="${x}" y2="310" stroke="#181B24"/>`);
    for (let y = 30; y < 310; y += 50) grid.push(`<line x1="0" y1="${y}" x2="640" y2="${y}" stroke="#181B24"/>`);
    const usaBox = `<rect x="20" y="130" width="76" height="76" rx="6" fill="#101218" stroke="#FF3B30" stroke-opacity="0.45" stroke-dasharray="3 3"/><text x="58" y="144" fill="#FCA5A5" font-family="monospace" font-size="8" text-anchor="middle">US BIS</text>`;
    const land = `<path d="M112,248 L145,212 L195,198 L225,165 L258,136 L300,118 L322,92 L352,48 L412,30 L478,42 L510,92 L505,152 L538,200 L520,256 L472,276 L432,248 L398,218 L368,242 L348,274 L322,240 L292,226 L236,232 L194,268 L138,276 Z" fill="#101218" stroke="#2D3242" stroke-width="1.2"/>`;
    const uk = `<path d="M180,104 L212,92 L226,134 L196,154 L176,138 Z" fill="#101218" stroke="#2D3242" stroke-width="1.2"/>`;
    const links = Object.keys(byC).filter((c) => c !== "FRA" && COORDS[c]).map((c) =>
      `<line x1="242" y1="198" x2="${COORDS[c][0]}" y2="${COORDS[c][1]}" stroke="${c === "USA" ? "#FF3B30" : "#FF8000"}" stroke-opacity="0.28" stroke-dasharray="3 3"/>`
    ).join("");
    const nodes = Object.entries(byC).filter(([c]) => COORDS[c]).map(([c, n]) => {
      const [x, y, name] = COORDS[c];
      const r = 7 + Math.sqrt(n / maxC) * 16;
      const col = c === "FRA" ? "#FF8000" : c === "USA" ? "#FF3B30" : c === "EUR" ? "#A78BFA" : n >= 4 ? "#00C805" : "#3898FF";
      return `<g class="gnode" data-cc="${c}" data-name="${esc(name)}" data-n="${n}" style="cursor:pointer;">
        <circle cx="${x}" cy="${y}" r="${r + 4}" fill="${col}" fill-opacity="0.14"/>
        <circle cx="${x}" cy="${y}" r="${r}" fill="${col}" fill-opacity="0.34" stroke="${col}" stroke-width="1.4"/>
        <text x="${x}" y="${y + 3}" fill="#FFFFFF" font-family="monospace" font-size="9" font-weight="700" text-anchor="middle">${n}</text>
        <text x="${x}" y="${y + r + 11}" fill="#9CA3AF" font-family="monospace" font-size="8.5" text-anchor="middle">${c}</text>
      </g>`;
    }).join("");
    svg.innerHTML = grid.join("") + usaBox + land + uk + links + nodes;
    const tip = document.getElementById("f3-tip");
    svg.querySelectorAll(".gnode").forEach((g) => {
      g.addEventListener("mousemove", (e) => {
        const r = svg.parentElement.getBoundingClientRect();
        tip.style.display = "block";
        tip.style.left = (e.clientX - r.left + 10) + "px";
        tip.style.top = (e.clientY - r.top - 26) + "px";
        tip.innerHTML = `<strong>${esc(g.dataset.name)} (${g.dataset.cc})</strong> · ${g.dataset.n} signals`;
      });
      g.addEventListener("mouseleave", () => { tip.style.display = "none"; });
      g.addEventListener("click", () => { filters.country = g.dataset.cc; filters.sector = "ALL"; filters.kind = "ALL"; switchView("desk"); });
    });

    // Heatmap
    const sectors = [...new Set(SIGNALS.map((s) => s.sector))].sort();
    const ccs = Object.entries(byC).sort((a, b) => b[1] - a[1]).slice(0, 12).map(([c]) => c);
    const mat = {};
    let mMax = 1;
    SIGNALS.forEach((s) => { const k = `${s.country}|${s.sector}`; mat[k] = (mat[k] || 0) + 1; if (mat[k] > mMax) mMax = mat[k]; });
    const hm = document.getElementById("f3-heatmap");
    hm.innerHTML = `<thead><tr><th>CC</th>${sectors.map((s) => `<th>${esc(s.split(" ")[0])}</th>`).join("")}<th>Total</th></tr></thead><tbody>${
      ccs.map((cc) => {
        const tot = SIGNALS.filter((s) => s.country === cc).length;
        return `<tr><td><span class="pill p-sec">${esc(cc)}</span></td>${
          sectors.map((sec) => {
            const v = mat[`${cc}|${sec}`] || 0;
            const a = v ? 0.16 + (v / mMax) * 0.65 : 0.04;
            return `<td class="hm-cell" data-cc="${esc(cc)}" data-sec="${esc(sec)}" style="background:rgba(255,128,0,${a.toFixed(2)});color:${v ? "#FFFFFF" : "#5D6475"};">${v || "·"}</td>`;
          }).join("")
        }<td style="color:var(--orange);font-weight:700;">${tot}</td></tr>`;
      }).join("")
    }</tbody>`;
    hm.querySelectorAll(".hm-cell").forEach((td) => {
      td.addEventListener("click", () => { filters.country = td.dataset.cc; filters.sector = td.dataset.sec; filters.kind = "ALL"; switchView("desk"); });
    });

    // Top buyers
    const buyers = Object.entries(SIGNALS.reduce((a, s) => { const b = s.buyer || "Public Authority"; a[b] = (a[b] || 0) + 1; return a; }, {})).sort((a, b) => b[1] - a[1]).slice(0, 8);
    const bMax = buyers[0] ? buyers[0][1] : 1;
    document.getElementById("f3-buyers").innerHTML = buyers.map(([name, n]) =>
      `<div style="margin-bottom:10px;">
        <div style="display:flex;justify-content:space-between;font-size:12px;margin-bottom:3px;">
          <span style="color:var(--white);white-space:nowrap;overflow:hidden;text-overflow:ellipsis;max-width:85%;">${esc(name)}</span>
          <span class="num" style="color:var(--orange);font-weight:700;">${n}</span>
        </div>
        <div style="height:5px;background:#1B1E28;border-radius:2px;"><div style="height:100%;width:${(n / bMax) * 100}%;background:var(--orange);"></div></div>
      </div>`
    ).join("");

    // Score histogram
    const bins = [[30,39],[40,49],[50,59],[60,69],[70,79],[80,100]].map(([lo, hi]) => ({
      l: `${lo}–${hi}`, n: SIGNALS.filter((s) => s.score >= lo && s.score <= hi).length, lo,
    }));
    const nMax = Math.max(...bins.map((b) => b.n), 1);
    const avg = (SIGNALS.reduce((a, b) => a + b.score, 0) / Math.max(SIGNALS.length, 1)).toFixed(1);
    document.getElementById("f3-avg").textContent = `Mean Fit: ${avg}%`;
    document.getElementById("f3-hist").innerHTML = bins.map((b, i) => {
      const x = 28 + i * 70;
      const h = (b.n / nMax) * 150;
      const col = b.lo >= 70 ? "#00C805" : b.lo >= 50 ? "#FF8000" : "#3898FF";
      return `<rect x="${x}" y="${180 - h}" width="48" height="${h}" rx="2" fill="${col}"/>
              <text x="${x + 24}" y="${174 - h}" fill="#FFFFFF" font-family="monospace" font-size="11" font-weight="700" text-anchor="middle">${b.n}</text>
              <text x="${x + 24}" y="198" fill="#8A91A0" font-family="monospace" font-size="10" text-anchor="middle">${b.l}</text>`;
    }).join("") + `<line x1="16" y1="180" x2="444" y2="180" stroke="#34394A"/>`;

    // Dynamic Source × Sector Matrix
    const srcs = [...new Set(SIGNALS.map((s) => s.source))].sort();
    const srcLbls = {};
    SIGNALS.forEach((s) => { srcLbls[s.source] = s.source_label; });
    const srcTbl = document.getElementById("f3-src-sector");
    if (srcTbl) {
      srcTbl.innerHTML = `<thead><tr><th>Source</th>${sectors.map((s) => `<th>${esc(s.split(" ")[0])}</th>`).join("")}<th>Total</th><th>%</th></tr></thead><tbody>${
        srcs.map((src) => {
          const tot = SIGNALS.filter((s) => s.source === src).length;
          const pct = Math.round((tot / Math.max(SIGNALS.length, 1)) * 100);
          return `<tr><td><span class="pill ${srcPill(src)}">${esc(srcLbls[src] || src)}</span></td>${
            sectors.map((sec) => {
              const v = SIGNALS.filter((s) => s.source === src && s.sector === sec).length;
              return `<td class="hm-cell" data-ss-src="${src}" data-ss-sec="${esc(sec)}" style="color:${v ? "#FFFFFF" : "#5D6475"};">${v || "·"}</td>`;
            }).join("")
          }<td style="color:var(--orange);font-weight:700;">${tot}</td><td style="color:var(--muted);">${pct}%</td></tr>`;
        }).join("")
      }</tbody>`;
      srcTbl.querySelectorAll(".hm-cell").forEach((td) => {
        td.addEventListener("click", () => {
          filters.source = td.dataset.ssSrc;
          filters.sector = td.dataset.ssSec;
          filters.country = "ALL";
          filters.kind = "ALL";
          filters.prio = "ALL";
          switchView("desk");
        });
      });
    }

    // Key Entities Cloud
    const entBox = document.getElementById("f3-entities");
    if (entBox) {
      const ents = Object.entries(STATS.by_entity || {});
      entBox.innerHTML = ents.length ? ents.map(([name, n]) =>
        `<button class="tag-btn" data-ent-f3="${esc(name)}" style="border-color:#3B3624;color:#FBBF24;">${esc(name)} <span>${n}</span></button>`
      ).join("") : `<span style="color:var(--muted);font-size:12px;">No entities detected yet.</span>`;
      entBox.querySelectorAll("[data-ent-f3]").forEach((b) => {
        b.addEventListener("click", () => {
          filters.q = b.dataset.entF3;
          filters.kind = "ALL";
          filters.sector = "ALL";
          filters.country = "ALL";
          filters.source = "ALL";
          filters.prio = "ALL";
          switchView("desk");
        });
      });
    }

    // Clickable Technical Tags Cloud
    const tagCounts = Object.entries(SIGNALS.reduce((acc, s) => {
      (s.tags || []).forEach((t) => { acc[t] = (acc[t] || 0) + 1; });
      return acc;
    }, {})).sort((a, b) => b[1] - a[1]).slice(0, 14);
    const tagBox = document.getElementById("f3-tags");
    if (tagBox) {
      tagBox.innerHTML = tagCounts.map(([t, n]) =>
        `<button class="tag-btn" data-tag-q="${esc(t)}">${esc(t)} <span>${n}</span></button>`
      ).join("");
      tagBox.querySelectorAll("[data-tag-q]").forEach((b) => {
        b.addEventListener("click", () => {
          filters.q = b.dataset.tagQ;
          filters.kind = "ALL";
          filters.sector = "ALL";
          filters.country = "ALL";
          filters.source = "ALL";
          filters.prio = "ALL";
          switchView("desk");
        });
      });
    }
  }

  function renderPipeline() {
    const stages = ["ALL", "Qualifying", "Go — Bidding", "No-Go"];
    document.getElementById("stage-filters").innerHTML = stages.map((st) =>
      `<button class="tab-chip ${pipeFilter === st ? "active" : ""}" data-pf="${esc(st)}">${esc(st)}</button>`
    ).join("");
    document.querySelectorAll("[data-pf]").forEach((b) => b.addEventListener("click", () => { pipeFilter = b.dataset.pf; renderPipeline(); }));

    const entries = Object.entries(pipeline)
      .map(([id, meta]) => ({ s: SIGNALS.find((x) => x.id === id), ...meta, id }))
      .filter((x) => x.s && (pipeFilter === "ALL" || x.stage === pipeFilter));

    const box = document.getElementById("pipe-content");
    if (!entries.length) {
      box.innerHTML = `<div style="padding:46px 24px;text-align:center;">
        <div style="font-size:15px;font-weight:700;color:var(--white);margin-bottom:6px;">Your Bid Pipeline is currently empty</div>
        <div style="color:var(--muted);margin-bottom:16px;">Track opportunities from F1 or F2, or load the top 5 priority open tenders/grants to test the workflow.</div>
        <button class="btn btn-orange" id="empty-seed">Load Top 5 Priority Opportunities</button>
      </div>`;
      document.getElementById("empty-seed").addEventListener("click", seedTop5);
      return;
    }

    box.innerHTML = `<table><thead><tr>
      <th style="width:70px;">Fit</th><th>Opportunity &amp; Authority</th><th style="width:150px;">Stage</th><th>Notes</th><th style="width:110px;">Value / DL</th><th style="width:90px;">Action</th>
    </tr></thead><tbody>${entries.map((e) => `
      <tr>
        <td><div class="match-box ${matchCls(e.s.score)}">${e.s.score}%</div></td>
        <td><div class="t-title">${esc(e.s.title)}</div><div class="t-buyer">${esc(e.s.buyer)} · ${esc(e.s.country)}</div></td>
        <td><select class="f-sel" data-pstage="${esc(e.id)}" style="height:28px;width:100%;">
          ${["Qualifying", "Go — Bidding", "No-Go"].map((st) => `<option value="${st}" ${e.stage === st ? "selected" : ""}>${st}</option>`).join("")}
        </select></td>
        <td style="font-size:12px;color:var(--muted);max-width:260px;">${esc(e.notes || "—")}</td>
        <td class="num" style="font-size:11px;color:var(--white);">${e.s.value_display ? `<div style="color:#39E75F;">${esc(e.s.value_display)}</div>` : ""}${esc(e.s.deadline || "—")}</td>
        <td><button class="btn btn-sm" data-pview="${esc(e.id)}">Open</button></td>
      </tr>`).join("")}</tbody></table>`;

    box.querySelectorAll("[data-pstage]").forEach((sel) => {
      sel.addEventListener("change", (e) => { pipeline[sel.dataset.pstage].stage = e.target.value; saveStore(); toast("Stage updated"); });
    });
    box.querySelectorAll("[data-pview]").forEach((btn) => {
      btn.addEventListener("click", () => { selectedId = btn.dataset.pview; switchView("desk"); });
    });
  }

  function seedTop5() {
    const top5 = [...SIGNALS].filter(isOpen).sort((a, b) => b.score - a.score).slice(0, 5);
    top5.forEach((s, i) => {
      if (!pipeline[s.id]) pipeline[s.id] = { stage: i < 2 ? "Go — Bidding" : "Qualifying", notes: "Added from priority queue." };
    });
    saveStore();
    renderPipeline();
    renderBriefing();
    toast("Loaded Top 5 priority opportunities");
  }

  function renderSources() {
    const health = STATS.source_health || [];
    document.getElementById("f5-health").innerHTML = health.map((h) => {
      const cls = h.status === "OK" ? "p-green" : h.status === "DEGRADED" ? "p-p2" : "p-red";
      return `<tr>
        <td><strong style="color:var(--white);">${esc(h.label)}</strong></td>
        <td><span class="pill ${cls}">${esc(h.status)}</span></td>
        <td class="num">${h.raw_count}</td>
        <td class="num" style="color:var(--orange);">${h.latency_ms} ms</td>
        <td class="num" style="color:var(--muted);">${esc((h.checked_at_utc || "").replace("T", " ").slice(0, 19))}</td>
      </tr>`;
    }).join("");
  }

  function download(name, content, type) {
    const a = document.createElement("a");
    a.href = URL.createObjectURL(new Blob([content], { type }));
    a.download = name;
    a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 500);
  }
  function exportAllCsv() {
    const cols = ["id", "source_label", "notice_kind", "country", "sector", "score", "value_display", "procedure_type", "winner", "published_date", "deadline", "buyer", "title", "url"];
    const e = (v) => `"${String(v ?? "").replace(/"/g, '""')}"`;
    const rows = getFiltered();
    download("signal_terminal_opportunities.csv", "\uFEFF" + [cols.join(","), ...rows.map((r) => cols.map((c) => e(r[c])).join(","))].join("\n"), "text/csv;charset=utf-8");
    toast(`Exported ${rows.length} rows`);
  }
  function exportPipelineCsv() {
    const cols = ["id", "stage", "notes", "notice_kind", "score", "value_display", "country", "sector", "deadline", "buyer", "winner", "title", "url"];
    const e = (v) => `"${String(v ?? "").replace(/"/g, '""')}"`;
    const rows = Object.entries(pipeline).map(([id, m]) => { const s = SIGNALS.find((x) => x.id === id); return s ? { ...s, stage: m.stage, notes: m.notes } : null; }).filter(Boolean);
    download("signal_terminal_bid_pipeline.csv", "\uFEFF" + [cols.join(","), ...rows.map((r) => cols.map((c) => e(r[c])).join(","))].join("\n"), "text/csv;charset=utf-8");
    toast(`Exported ${rows.length} tracked rows`);
  }
  function exportMemoMd() {
    const rows = [...SIGNALS].filter(isOpen).sort((a, b) => b.score - a.score).slice(0, 15);
    const md = [`# Executive Procurement & Regulatory Briefing (${REF_DATE})`, "", ...rows.map((s) => `- **[${s.score}%] ${s.source_label} (${s.country})**${s.value_display ? ` [${s.value_display}]` : ""} — ${s.title} | *${s.buyer}* | Deadline: ${s.deadline} | [Official Notice](${s.url})`)].join("\n");
    download("executive_procurement_briefing.md", md, "text/markdown");
    toast("Exported Executive Briefing (.md)");
  }

  // Command palette
  const cmdBg = document.getElementById("cmd-bg");
  const cmdIn = document.getElementById("cmd-in");
  const cmdList = document.getElementById("cmd-list");
  let cmdItems = [];
  function renderCmd() {
    const q = cmdIn.value.toLowerCase();
    const all = [
      { cat: "View", l: "F1 — Executive Briefing", r: () => switchView("briefing") },
      { cat: "View", l: "F2 — Opportunities Desk (All)", r: () => { filters.kind = "ALL"; switchView("desk"); } },
      { cat: "Filter", l: "F2 — Contract Awards (Who Won)", r: () => { filters.kind = "AWARD"; switchView("desk"); } },
      { cat: "Filter", l: "F2 — EU Grants (EDF / Digital / Horizon)", r: () => { filters.kind = "FUNDING"; switchView("desk"); } },
      { cat: "Filter", l: "F2 — US BIS & EUR-Lex Alerts", r: () => { filters.kind = "REG_ALL"; switchView("desk"); } },
      { cat: "View", l: "F3 — Market & Geo Intelligence", r: () => switchView("geo") },
      { cat: "View", l: "F4 — Bid Pipeline", r: () => switchView("pipeline") },
      { cat: "View", l: "F5 — Sources & SLA", r: () => switchView("sources") },
      { cat: "Export", l: "Export Opportunities (.csv)", r: exportAllCsv },
      { cat: "Export", l: "Export Bid Pipeline (.csv)", r: exportPipelineCsv },
      { cat: "Export", l: "Export Executive Briefing (.md)", r: exportMemoMd },
      ...SIGNALS.slice(0, 45).map((s) => ({ cat: s.source_label, l: `[${s.score}%]${s.value_display ? " " + s.value_display : ""} ${s.title.slice(0, 62)}`, r: () => { selectedId = s.id; filters.kind = "ALL"; switchView("desk"); } })),
    ];
    cmdItems = all.filter((x) => `${x.cat} ${x.l}`.toLowerCase().includes(q)).slice(0, 14);
    cmdList.innerHTML = cmdItems.map((x, i) => `<div class="cmd-item ${i === 0 ? "active" : ""}" data-ci="${i}"><span>${esc(x.l)}</span><span class="cmd-cat">${esc(x.cat)}</span></div>`).join("");
    cmdList.querySelectorAll(".cmd-item").forEach((el) => el.addEventListener("click", () => { cmdItems[el.dataset.ci].r(); cmdBg.classList.remove("open"); }));
  }

  function openCodir() {
    const openList = SIGNALS.filter(isOpen);
    const p1 = SIGNALS.filter((s) => getPriority(s).tier === "P1").length;
    const awards = SIGNALS.filter((s) => s.notice_kind === "AWARD").length;
    const reg = SIGNALS.filter((s) => s.notice_kind === "EXPORT_CONTROL" || s.notice_kind === "REGULATORY").length;
    const eurTotal = STATS.disclosed_value_eur_total || 0;
    const top12 = [...SIGNALS].sort((a, b) => (isOpen(b) - isOpen(a)) || (b.score - a.score)).slice(0, 12);
    const sheet = document.getElementById("codir-sheet");
    sheet.innerHTML = `
      <div class="codir-top">
        <div>
          <div style="font-family:var(--mono);font-size:10px;color:#D97706;font-weight:800;letter-spacing:0.08em;">SIGNAL TERMINAL // BRIEF CODIR IMPRIMABLE</div>
          <h2>Synthèse Exécutive — Marchés, Subventions &amp; Contrôles Export</h2>
          <div style="font-size:11.5px;color:#475569;">Date de référence : <strong>${esc(REF_DATE)}</strong> · BOAMP (FR), TED Europa v3 (UE), EC SEDIA (EDF/Digital/Horizon), U.S. BIS, EUR-Lex</div>
        </div>
        <div class="codir-actions">
          <button class="codir-btn" id="codir-print">Print / Save PDF</button>
          <button class="codir-btn alt" id="codir-close">Close</button>
        </div>
      </div>
      <div class="codir-kpis">
        <div class="codir-kpi"><div class="ck">Total Signaux</div><div class="cv">${SIGNALS.length}</div></div>
        <div class="codir-kpi"><div class="ck">P1 Action</div><div class="cv">${p1}</div></div>
        <div class="codir-kpi"><div class="ck">Ouverts</div><div class="cv">${openList.length}</div></div>
        <div class="codir-kpi"><div class="ck">Valeur EUR</div><div class="cv">${fmtEurCompact(eurTotal)}</div></div>
        <div class="codir-kpi"><div class="ck">Attributions</div><div class="cv">${awards}</div></div>
        <div class="codir-kpi"><div class="ck">BIS &amp; EUR-Lex</div><div class="cv">${reg}</div></div>
      </div>
      <table class="codir-table">
        <thead><tr><th>Prio</th><th>Fit</th><th>Titre</th><th>Autorité / Lauréat</th><th>Source</th><th>Valeur</th><th>Clôture</th></tr></thead>
        <tbody>${top12.map((s) => {
          const pr = getPriority(s);
          return `<tr>
            <td><strong>${pr.tier}</strong></td>
            <td class="num"><strong>${s.score}%</strong></td>
            <td>${esc(s.title)}</td>
            <td>${esc(s.buyer)}${s.winner ? `<br><span style="color:#0F766E;font-weight:700;">Winner: ${esc(s.winner)}</span>` : ""}</td>
            <td>${esc(s.source_label)}</td>
            <td class="num">${esc(s.value_display || "—")}</td>
            <td class="num">${esc(s.deadline || "—")}</td>
          </tr>`;
        }).join("")}</tbody>
      </table>
      <div style="margin-top:14px;font-size:10px;color:#64748B;border-top:1px solid #CBD5E1;padding-top:8px;display:flex;justify-content:space-between;">
        <span>Préparé via SIGNAL TERMINAL · Sources primaires vérifiées uniquement</span>
        <span>https://allanmachadoajm-hash.github.io/defense-ai-institutional-radar/</span>
      </div>
    `;
    document.getElementById("codir-modal").classList.add("open");
    document.getElementById("codir-print").addEventListener("click", () => window.print());
    document.getElementById("codir-close").addEventListener("click", () => document.getElementById("codir-modal").classList.remove("open"));
  }

  // Wire events
  document.getElementById("brand-home").addEventListener("click", () => switchView("briefing"));
  document.getElementById("go-desk").addEventListener("click", () => switchView("desk"));
  document.querySelectorAll(".fn-btn").forEach((b) => b.addEventListener("click", () => switchView(b.dataset.view)));
  document.getElementById("f-q").addEventListener("input", (e) => { filters.q = e.target.value; renderDesk(); });
  document.getElementById("f-country").addEventListener("change", (e) => { filters.country = e.target.value; renderDesk(); });
  document.getElementById("f-source").addEventListener("change", (e) => { filters.source = e.target.value; renderDesk(); });
  document.getElementById("f-sort").addEventListener("change", (e) => { filters.sort = e.target.value; renderDesk(); });
  document.getElementById("codir-open").addEventListener("click", openCodir);
  document.getElementById("codir-modal").addEventListener("click", (e) => { if (e.target.id === "codir-modal") e.target.classList.remove("open"); });
  document.querySelectorAll("[data-prio]").forEach((btn) => {
    btn.addEventListener("click", () => { filters.prio = btn.dataset.prio; syncDeskControls(); renderDesk(); });
  });
  document.getElementById("f-val-only").addEventListener("click", () => { filters.valOnly = !filters.valOnly; syncDeskControls(); renderDesk(); });
  document.getElementById("f-open-only").addEventListener("click", () => { filters.openOnly = !filters.openOnly; syncDeskControls(); renderDesk(); });
  document.getElementById("f-reset").addEventListener("click", () => {
    Object.assign(filters, { q: "", kind: "ALL", sector: "ALL", country: "ALL", source: "ALL", prio: "ALL", valOnly: false, openOnly: false, sort: "score_desc" });
    syncDeskControls();
    renderDesk();
  });
  document.getElementById("pipe-seed").addEventListener("click", seedTop5);
  document.getElementById("pipe-export-btn").addEventListener("click", exportPipelineCsv);

  const expMenu = document.getElementById("exp-menu");
  document.getElementById("exp-toggle").addEventListener("click", (e) => { e.stopPropagation(); expMenu.classList.toggle("open"); });
  document.addEventListener("click", () => expMenu.classList.remove("open"));
  document.getElementById("exp-csv").addEventListener("click", exportAllCsv);
  document.getElementById("exp-pipe").addEventListener("click", exportPipelineCsv);
  document.getElementById("exp-md").addEventListener("click", exportMemoMd);

  document.getElementById("cmd-open").addEventListener("click", () => { cmdBg.classList.add("open"); cmdIn.value = ""; renderCmd(); cmdIn.focus(); });
  cmdBg.addEventListener("click", (e) => { if (e.target === cmdBg) cmdBg.classList.remove("open"); });
  cmdIn.addEventListener("input", renderCmd);

  document.addEventListener("keydown", (e) => {
    if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") {
      e.preventDefault();
      cmdBg.classList.toggle("open");
      if (cmdBg.classList.contains("open")) { cmdIn.value = ""; renderCmd(); cmdIn.focus(); }
    } else if (e.key === "Escape") {
      cmdBg.classList.remove("open");
      expMenu.classList.remove("open");
      document.getElementById("codir-modal").classList.remove("open");
    } else if (e.key === "F1") { e.preventDefault(); switchView("briefing"); }
    else if (e.key === "F2") { e.preventDefault(); switchView("desk"); }
    else if (e.key === "F3") { e.preventDefault(); switchView("geo"); }
    else if (e.key === "F4") { e.preventDefault(); switchView("pipeline"); }
    else if (e.key === "F5") { e.preventDefault(); switchView("sources"); }
  });

  saveStore();
  initDeskControls();
  renderTape();
  renderBriefing();
  renderGeo();
  renderSources();
})();
</script>
</body>
</html>
"""


def build_site() -> None:
    DOCS_DIR.mkdir(parents=True, exist_ok=True)
    signals = json.loads((DATA_DIR / "signals_live.json").read_text(encoding="utf-8"))
    stats = json.loads((DATA_DIR / "stats.json").read_text(encoding="utf-8"))

    data_payload = {"signals": signals, "stats": stats}
    data_js = "window.SIGNAL_RADAR_DATA = " + json.dumps(data_payload, ensure_ascii=False) + ";\n"
    (DOCS_DIR / "data.js").write_text(data_js, encoding="utf-8")
    (DOCS_DIR / "index.html").write_text(HTML_TEMPLATE, encoding="utf-8")
    print(f"Built v3.1 enterprise site -> {DOCS_DIR / 'index.html'} ({len(signals)} signals, {len(data_js)} bytes data.js)")


if __name__ == "__main__":
    build_site()
