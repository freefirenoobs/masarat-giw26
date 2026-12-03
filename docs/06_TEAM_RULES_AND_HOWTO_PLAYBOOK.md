# 06 — GIW 2026 Official Rules, Team Guardrails & Step-by-Step Role Playbook

**Project:** **Masarat** (`https://masarat.app` | API: `https://masarat-api.masarat.app/docs` | Repo: `https://github.com/freefirenoobs/masarat-giw26`)  
**Track:** **Track 1 — Improving Urban Mobility in Greater Cairo** (Areas A: Multimodal, B: Micro-Mobility, C: Smart Navigation & Accessibility)  
**Key Dates:**
- **Feature Freeze:** **Thu Dec 3, 2026 — 20:00 EET**
- **Human-Led Video Filming & Edit:** **Fri Dec 4, 2026**
- **Qualifying Video Submission:** **Sat Dec 5, 2026** *(upload ≥4 hours early!)*
- **Live Finals (GUC H Building):** **Wed Dec 16, 2026**

---

## 1. Official GIW 2026 Hackathon Rules (Non-Negotiable for Every Member)

### Submission & Video Rules (from Official GIW26 Guidelines PDF)
1. **Max 6:00 Video (Target 5:30–5:45):** Zero long intros — get straight into the problem, live solution/simulation, geospatial proof, and practical + financial feasibility.
2. **NO Slideshow-Only Videos:** Must combine real team members explaining their work on camera, live interactive 3D maps (`https://masarat.app` mobile + desktop), QGIS 3D flythroughs, and real-world Cairo footage.
3. **100% Human-Authentic Presentation:** **ALL 5 team members** appear and speak on camera. **ZERO AI voiceovers, ZERO AI avatars, ZERO synthetic street video.**
4. **Burnt-in English Subtitles:** Hard-code clean English subtitles across the entire video.
5. **Explain *WHY* with Data (Track 1 Rule):** Every recommended route, transit link, shaded parking bay, and B2B siting hotspot must be justified by **geographical data** (3D shadows, UTCI heat, OSM street tiers, transit gap distance, building volume), never assumptions alone.
6. **Dataset Choice & Attribution (Official Red Note, p. 4–5):** Teams may combine any suitable geospatial datasets (GlobalBuildingAtlas is optional for Track 1). We MUST clearly identify our exact data sources:
   - **1,320,838 Greater Cairo 3D Buildings:** Overture Maps `2026-11-18.0` (`789,792` Microsoft Bing + `427,657` Google Open Buildings + `103,389` OpenStreetMap).
   - **East Cairo 3D Height Audit / QGIS 3D Flythrough:** GIW 2026 GlobalBuildingAtlas (`1.shp`, `2.shp` — CC BY-NC 4.0 academic prototype only; disclose 5.5 m global RMSE, unvalidated Africa domain shift, ~2019 vintage).
   - **217 Greater Cairo Transit Stations & 130 Drinking Water Fountains/Sabils:** OpenStreetMap Overpass + verified East Cairo pilot corridor.
   - **Real Road Routing & Geocoding:** OpenStreetMap road networks (FOSSGIS OSRM foot/bike/car) + Photon OSM.
   - **Basemaps:** OpenFreeMap (Dark 3D / Street 3D) + Esri World Imagery (Satellite).

### Evaluation Rubric (100%)
- **30% Technical & Spatial Precision:** Geospatial data quality, 3D shadow math, scale-correct remote sensing (never claim 19.25 km² Sentinel-5P pixels resolve 400 m bus stops!), real road routing, GeoAI algorithms.
- **25% Design & Experience:** Mobile-first PWA (`https://masarat.app`), 3D/2D map clarity, Google Maps search + GPS + 1-tap Nearest Transit/Water, Runner Mode UX, and engaging video pacing.
- **25% Business & Operational Feasibility:** Realistic late-2026 EGP costs/savings (diesel EGP 20.50/L), B2B-first captive fleet model (GUC/GIU/Midar Mostakbal City/Rabbit Mobility), legal & commercial data clean-room.
- **20% Interdisciplinary Integration:** True fusion across CS (Roles 1–3), Business Informatics (Role 4), and Biotechnology/GIS (Role 5).

### Legal & Safety Rules (Egypt 2026 — Never Violate!)
- **ZERO Drones (Law 216/2017):** Never fly drones, never show drone footage, never pitch drone collection. Ground-level smartphone B-roll + satellite + QGIS 3D only.
- **Privacy (PDPL Law 151/2020):** Any live GPS tracking requires explicit Arabic consent, short raw-GPS TTL, and strictly aggregated/anonymized B2G analytics (never expose driver IDs).
- **Commercial Licensing Clean-Room:** GlobalBuildingAtlas (`1.shp`/`2.shp`) is **CC BY-NC 4.0 (Non-Commercial)** — used strictly for the academic hackathon prototype. Paid B2B/B2G deployments use commercially safe **WorldPop R2025A (CC BY 4.0)**, **Copernicus GHSL (CC BY 4.0)**, **OpenStreetMap (ODbL)**, and **client-owned BIM/LiDAR** (e.g., Midar).
- **Transport Law (Law 87/2018 & LTRA 73/2019):** Pitch strictly as B2B fleet-telemetry SaaS & B2G mobility analytics for licensed operators — never an unlicensed ride-hailing app.

### Git & Repo Rules (Protect Working Live Production!)
- **NEVER commit large raw files:** `data_raw/`, `*.shp`, `*.dbf`, `*.tif`, `*.mbtiles`, `*.mp4` stay local/Drive only.
- **NEVER overwrite `spatial/outputs/zone_a_buildings.geojson`** (`685 KB`, 1,800 corridor shadow buildings powering live `https://masarat.app`). Put QGIS exports in `spatial/qgis_out/`.
- **Backend is LOCKED to Python FastAPI + PostGIS** until after Dec 5 — do not rewrite the backend language.
- Always work on your own branch or folder (`apps/web/`, `services/api/`, `analytics/`, `spatial/`) and run `git pull` first.

---

## 2. Exact Windows-Safe Step-by-Step Playbook for All 5 Roles

### Role 1 — Amr (`freefirenoobs`, CS Lead — Architecture, Infra & Integration)
- **Already Completed & Live:** Monorepo, PostGIS DB, `1.32M` Greater Cairo 3D MVT tiles, real OSM road routing, `217` transit stations, `130` water fountains, mobile-first PWA (`https://masarat.app`), `GET /api/v1/nearby`, Discord Jarvis single-thread setup, and `docs/05_PROGRESS_AND_CHANGELOG.md`.
- **Remaining Before Thu Dec 3 20:00 Freeze:**
  1. Add the remaining 3 teammates' GitHub usernames (`.zero0_.`, `abdulrahmangamil_`, `hisham_000111`) to `freefirenoobs/masarat-giw26` (`Ryuza000` already invited).
  2. Review & merge PRs from Roles 2–5, verify live `https://masarat.app` on mobile (`Add to Home Screen`) & desktop, and record crisp 60fps screen-captures of all modes for Role 4's video edit.

---

### Role 2 — Frontend Dev A (`apps/web/` — React + TypeScript + MapLibre GL JS)
- **Setup on Windows (PowerShell / VS Code Terminal):**
  ```powershell
  git clone https://github.com/freefirenoobs/masarat-giw26
  cd masarat-giw26
  git pull
  cd apps\web
  npm install
  npm run dev
  ```
  *(To test against the live cloud backend without running Python locally: `$env:VITE_API_BASE="https://masarat-api.masarat.app"; npm run dev`)*
- **Remaining Deliverables (Before Thu Dec 3 20:00):**
  1. Add an **Arabic / English (`AR / EN`) UI language toggle** for key labels, headers, and route cards.
  2. Add a **Flight-Recorder Offline Demo toggle** (cached fallback JSON responses for GUC → Arabella, GUC → Point 90 Monorail, Shaded Park, and B2B Siting so the Dec 16 GUC auditorium pitch works even with Wi-Fi off).
  3. *(Quick polish)* Add `maplibregl.setRTLTextPlugin(...)` (`@mapbox/mapbox-gl-rtl-text`) in `App.tsx` so Arabic street labels on OpenFreeMap vector tiles connect right-to-left cleanly.
  4. Preserve the responsive mobile-first PWA rules in `apps/web/src/styles.css` (`@media (max-width: 860px)`).

---

### Role 3 — Backend Dev B (`services/api/` — Python FastAPI + PostGIS)
- **Setup on Windows (PowerShell / VS Code Terminal):**
  ```powershell
  git clone https://github.com/freefirenoobs/masarat-giw26
  cd masarat-giw26
  git pull
  cd services\api
  python -m venv .venv
  .venv\Scripts\activate
  pip install -r requirements.txt
  python -m pytest tests\test_api.py -v
  uvicorn app.main:app --reload --port 8000
  ```
  *(All 9 baseline tests should pass immediately!)*
- **Remaining Deliverables (Before Thu Dec 3 20:00):**
  1. Upgrade multimodal transit in `services/api/app/routing_engine.py` with **true Cairo Metro Line 1/2/3 & East Nile Monorail station-to-station rail graphs + transfer hubs** (Sadat, Attaba, Cairo Stadium, Adly Mansour) so rail legs trace exact lines & station counts.
  2. Wire a **PostGIS `ST_ClusterDBSCAN` informal microbus stop discovery demo endpoint** (or SQL script) against `sql/001_schema.sql` for the 30% Technical & GeoAI rubric.
  3. Blend live **Open-Meteo Cairo hourly temperature + CAMS air-quality baseline** (with safe fallback) into `services/api/app/health_climate.py`.
  4. Expand **Shaded Car Parking & Metro/Monorail Park-and-Ride bays** in `spatial/outputs/seed_east_cairo.json` (currently 6 lots → target 12–15 East Cairo / Metro hubs).

---

### Role 4 — BI Lead & Video Director (`analytics/`)
- **Key Files to Review:** `analytics/BI_SITING_AND_FINANCIAL_MODEL.md`, `docs/04_RUBRIC_AND_COMPLIANCE_CHECKLIST.md`, `docs/05_PROGRESS_AND_CHANGELOG.md`.
- **Remaining Deliverables (Thu Dec 3 → Sat Dec 5):**
  1. Lock the **EGP Financial & B2B SaaS Model** (Rabbit Mobility e-scooter hubs, Midar Mostakbal City shuttles at EGP 1,200/bus/mo, diesel savings EGP 1,675–2,513/mo at EGP 20.50/L, unit economics, avoiding WhereIsMyTransport's pure-B2G trap).
  2. Prepare 1 clean **Legal & Clean-Room Compliance slide** (PDPL 151/2020, Law 87/2018 & LTRA 73/2019, Law 216/2017 zero drones, CC BY-NC prototype vs. CC BY 4.0 commercial stack).
  3. Write the **780–850 word qualifying video script** (target **5:45**, max 6:00) assigning speaking lines to **all 5 teammates**, mapping directly to the 30/25/25/20 rubric & 6 Hallmarks.
  4. Shoot **≥45s real ground-level smartphone B-roll** around GUC / South Teseen / Point 90 Monorail (showing `https://masarat.app` running full-screen on a phone outdoors!).
  5. Direct **Fri Dec 4 filming** (all 5 humans on camera, zero AI voices/avatars), edit with burnt-in English subtitles, and **upload Sat Dec 5 ≥4 hours before deadline**.

---

### Role 5 — Hisham (`hisham_000111`, Biotech & GIS Lead — `spatial/`)
> **IMPORTANT NOTE FOR HISHAM:** The live web app (`https://masarat.app`) **already has 1.32M Greater Cairo 3D buildings + 1,800 East Cairo shadow buildings live**. You are **NOT blocking** the web app! Do **NOT** overwrite `spatial/outputs/zone_a_buildings.geojson`. Your mission is the **QGIS 3D 60fps flythrough** + **scientific validation** for the video & judges!

- **Exact Working Windows Steps (NO `pip install geopandas`, NO Linux `ls -lh`, MUST use OSGeo4W Shell!):**
  1. **Install QGIS LTR for Windows** (this automatically installs both QGIS 3D and `ogr2ogr`):
     https://qgis.org/download/
  2. **Download GUC's official GIW 2026 3.1 GB Greater Cairo shapefiles** (`Cairo Layers` folder containing `1.shp/.dbf/.shx/.prj` and `2.shp/.dbf/.shx/.prj`):
     https://drive.google.com/drive/folders/1p-Ms0bCX5wUOHQMmtt-wevfwfxZjw1jL?usp=sharing
  3. **Open `OSGeo4W Shell`** (Windows Start Menu → type `OSGeo4W Shell` — **do NOT use regular VS Code PowerShell**, because `ogr2ogr` is pre-configured inside OSGeo4W Shell!). Run:
     ```bat
     git clone https://github.com/freefirenoobs/masarat-giw26
     cd masarat-giw26
     git pull
     mkdir data_raw
     ```
     Copy the extracted `1.*` and `2.*` files into `masarat-giw26\data_raw\`.
  4. **Run the clip script FROM THE REPO ROOT (`masarat-giw26\`, do NOT `cd spatial`!) into `spatial\qgis_out`:**
     ```bat
     python spatial/scripts/clip_and_extrude_gba.py --raw-dir data_raw --out-dir spatial/qgis_out
     ```
  5. **Verify the clipped QGIS file exists:**
     ```bat
     dir spatial\qgis_out
     ```
     You should see `zone_a_buildings_32636.gpkg`.
  6. **Build & Record the 60fps QGIS 3D Flythrough (15–20 seconds for Fri Dec 4 video):**
     - Open QGIS → Project CRS = **`EPSG:32636`** (bottom-right CRS button).
     - Drag `spatial\qgis_out\zone_a_buildings_32636.gpkg` into Layers.
     - Add basemap: Browser → XYZ Tiles → OpenStreetMap (or Esri World Imagery).
     - Right-click `buildings_zone_a` → Properties → **3D View** → Single Symbol → Extrusion = **`height`** field, Base Height = `0`.
     - View → **3D Map Views → New 3D Map View** → zoom into GUC → South Teseen → Point 90 Monorail → tilt camera → record a smooth 15–20s 60fps clip with OBS / Windows Game Bar (`Win + Alt + R`).
     - *(Bonus if time allows)* Layer **Landsat 8/9 TIRS** (100m thermal) & **macro Sentinel-5P** (Greater Cairo overview only — never 400m street level!).
  7. **Scientific Validation Sign-Off (for your 45-second video segment & Finals Q&A):**
     - **UTCI Radiant Cooling:** Shade lowers air temp ~1°C but cuts Mean Radiant Temperature by 15–28°C → **5–10°C perceived Feels-Like °C relief** at Cairo midday.
     - **ACSM METs & Hydration:** Walk (`3.5 METs`), Brisk Walk (`4.3`), E-Bike (`3.0`), Run (`7.0–11.0` depending on Easy Jog/Tempo/HIIT) + Cairo summer hydration ml/km.
     - **Scale Honesty:** Sentinel-5P TROPOMI (`3.5 × 5.5 km = 19.25 km²`) is **38.3× larger** than a 400m stop buffer (`0.503 km²`) — strictly macro Greater Cairo only; street-level Clean-Air uses OSM road tier × rush-hour × 3D canyon $H/W$.
     - **GlobalBuildingAtlas Audit:** Disclose **5.5 m global height RMSE**, unvalidated Africa domain shift, and ~2019 vintage (note 2–3 post-2019 New Cairo buildings visible on satellite that GBA missed — which our Overture Nov 2026 web layer fills!).

---

## 3. Mandatory Instructions for Jarvis (Discord Bot)
When answering ANY teammate in Discord:
1. **Always check `/opt/data/masarat_kb/06_TEAM_RULES_AND_HOWTO_PLAYBOOK.md` and `/opt/data/masarat_kb/05_PROGRESS_AND_CHANGELOG.md`** before giving commands or citing project status.
2. **NEVER invent Python package installs or Linux-only flags (`ls -lh`) for Windows users.** Specifically, `clip_and_extrude_gba.py` uses `ogr2ogr` inside **OSGeo4W Shell** (NOT `pip install geopandas shapely fiona pyproj`), MUST run from the **repo root** (NOT `cd spatial`), and MUST output to `--out-dir spatial/qgis_out` so it never overwrites live `spatial/outputs/zone_a_buildings.geojson`.
3. **Never give outdated Day-1 tasks as "missing"** — `https://masarat.app` already has 1.32M Greater Cairo 3D buildings, real road routing, Google Maps search/GPS, Runner Mode, 217 transit stations, 130 water fountains, and full-screen mobile PWA live.
4. Keep replies clear, encouraging, bullet-formatted (no Markdown tables in Discord), and focused on what moves the needle before **Thu Dec 3 20:00 Feature Freeze** and **Sat Dec 5 Video Submission**.
