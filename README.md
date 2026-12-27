# Defense, AI & Critical-Tech Institutional Radar (EU & FR)

Live, self-updating open-source intelligence dashboard tracking public defense, dual-use, AI/cybersecurity, semiconductor, and energy/sovereignty procurement and institutional signals across France and the European Union.

- **Live Dashboard:** https://allanmachadoajm-hash.github.io/defense-ai-institutional-radar/
- **Refresh Schedule:** Automated every **Monday at 07:00 CET** via GitHub Actions (`.github/workflows/weekly_radar_refresh.yml`)

## Data Sources (100% Public Open APIs)
- **BOAMP OpenData API (France):** Active public procurement notices (`defense`, `drones`, `cybersecurity`, `AI`, `semiconductors`, `energy/industry`).
- **TED Europa v3 API (EU):** Cross-border European public tenders across CPV `35*`, `73*`, `72*`, and `31*`/`32*`.
- **data.gouv.fr API (France):** Institutional open datasets (`France 2030`, `defense`, `AI`, `semiconductors`, `industrial sovereignty`).

## Architecture
- `src/collect_tenders.py` — Live API ingestion with source health telemetry.
- `src/pipeline.py` — Normalization, deduplication, domain tagging, and 4-factor relevance scoring.
- `src/build_site.py` — Zero-CDN dark-mode static HTML generator (`docs/index.html` + `docs/data.js`).
- `src/run_radar.py` — Unified entrypoint executed locally or by GitHub Actions.

## Run Locally
```bash
pip install -r requirements.txt
python src/run_radar.py
```

Built by **Allan Machado** · Public Affairs, Strategy & Geopolitical Intelligence · `allan.machado.ajm@gmail.com`
