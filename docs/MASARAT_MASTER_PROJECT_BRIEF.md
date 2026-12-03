# Masarat (`masarat.app`) — Master Project Brief, Strategy, Complete Data Inventory & Final App Outcome

> **Single-File Project Reference** — Everything about **Masarat** in one place: where the project stands today, our full hackathon, video, business, and legal strategy, every dataset we **already used** and **will use next**, and the exact **final outcome** of the live app and platform.

**Competition:** GIW 2026 Geospatial Innovation Hackathon (GUC / GIU — Track 1: *Improving Urban Mobility in Greater Cairo*)  
**As Of:** Thursday, December 3, 2026 (`23:55 EET`)  
**Latest Verified Production Commit:** `a1d9173` (`main`)  
**Live Production URLs:**
- **Web App (Full-Screen Mobile PWA + Desktop 2D/3D):** [https://masarat.app](https://masarat.app)
- **FastAPI Backend & Interactive Swagger Docs:** [https://masarat-api.masarat.app/docs](https://masarat-api.masarat.app/docs)
- **Live Dataset Telemetry Endpoint:** [https://masarat-api.masarat.app/api/v1/health](https://masarat-api.masarat.app/api/v1/health)
- **GitHub Monorepo:** [https://github.com/freefirenoobs/masarat-giw26](https://github.com/freefirenoobs/masarat-giw26) (`main`)

---

## 1. Executive Summary & Project Identity

**What Masarat Is:**  
Masarat (*"Paths"* in Arabic) is a **walking-, biking-, and transit-first Google Maps for Greater Cairo** built on a live 3D city model (**1,320,838 real Greater Cairo 3D buildings**), **physics-based solar shadow routing**, **thermal physiology (UTCI)**, **street-level Clean-Air scoring**, and a **B2B/B2G Urban Mobility & Shade Siting Engine**.

**Why Greater Cairo Needs Masarat (The Problem):**
- Standard car-centric navigation apps send Cairo pedestrians down sun-baked, exhaust-heavy arterials or force walkers into car-oriented divided-boulevard U-turns just to cross a street.
- Extreme heat and lack of shaded first/last-mile corridors discourage walking and biking to high-capacity public transit (such as Cairo Metro Lines 1–3 and the East Nile Monorail), leaving East Cairo's formal transit gap at **66.46%** and under-utilizing new rail infrastructure.
- At the same time, cities and micro-mobility operators lack block-scale 3D solar, volume, and hydration metrics to know *exactly* where to install shaded transit shelters, water fountains/*sabils*, and e-bike/e-scooter docks.

**Live Infrastructure & AI Team Ops:**
- **Production App Host (`RemoteDesktop-VM` — `74.162.156.101`, Azure VNet `10.0.1.4`):** Runs `masarat-postgis` (PostgreSQL 16 + PostGIS 3.4, port `5432`), `masarat-api.service` (Python FastAPI, port `8090`, `9/9` `pytest` passing), and `masarat-web.service` (React + MapLibre GL JS Vite PWA build, port `3080`, `0` console/network errors verified).
- **Edge Tunnel & Team AI Ops Host (`Jarvis-Cloud` — `40.123.205.68`, Azure VNet `10.0.0.4`):** Runs Cloudflare Tunnel routing `masarat.app` → `10.0.1.4:3080` and `masarat-api.masarat.app` → `10.0.1.4:8090`, plus **Jarvis** (our Discord engineering/team assistant in `Jarvis - Masarat Team Chat` powered by **DeepSeek Pro `deepseek/deepseek-v4-pro`** via OpenRouter + `openai/gpt-4o-mini` auxiliary vision/compression).

---

## 2. Where We Are Right Now (Complete Status Snapshot — Thu Dec 3, 2026)

### Done vs. Remaining Matrix Across All Workstreams

| Workstream | What Is Already Built & Verified Live | Remaining Before Submission / Live Finals |
| :--- | :--- | :--- |
| **1. Core Architecture & Backend (`services/api/`)** | • Locked to **Python FastAPI + PostGIS** (`9/9` `pytest` passing).<br>• Real OSM road-following routing (`FOSSGIS OSRM` foot, bike, car graphs) with **pedestrian divided-avenue U-turn pruning** (`_prune_pedestrian_uturn_loops`) + **landmark-aware turn-by-turn guidance**.<br>• Sub-millisecond MVT vector tile server (`52.67 MB` MBTiles, `Z13–Z15`) streaming **1,320,838** Greater Cairo 3D buildings.<br>• **2,350** corridor shadow buildings (`1,800` East Cairo Zone A + `550` AUC Tahrir/Downtown), **217** transit stations, **130** water fountains/*sabils*, **6** shaded parking bays, **6** ordered Cairo Metro/Monorail/Bus lines (`transit_lines.py`).<br>• Google Maps EN/AR search (`CAIRO_GAZETTEER` + transit POIs + live Photon OSM autocomplete), reverse geocoder, `/nearby`, `/transit/lines`, `/parking/shaded`, `/siting/recommendations`. | • **For Dec 16 Live Finals / Phase 2:** Wire live **Open-Meteo Cairo weather + CAMS** feed into `health_climate.py`, execute PostGIS `ST_ClusterDBSCAN` informal microbus stop demo + `GET /api/v1/gtfs-rt`, expand curated Shaded Parking & Park-and-Ride bays from `6` to `12–50+`, and activate local **Flight-Recorder Offline Demo** pack for stage failover. |
| **2. Frontend Mobile PWA & 3D Map (`apps/web/`)** | • Full-screen (`100dvh`) edge-to-edge Mobile PWA (`manifest.webmanifest`) + Desktop 3D Navigator at **`https://masarat.app`** (`0` console/network errors).<br>• **Real-Time Full-Viewport & Full-Path 3D Shadow Engine (`shadowEngine.ts`, commit `a1d9173`):** Dynamically casts up to **4,500 live height-accurate shadows** directly from the `1.32M` Greater Cairo 3D tiles across every building in view + active route (`Dark 3D`, `Street 3D`, `Esri Satellite`, 3D & 2D).<br>• Boots onto **AUC Tahrir → Talaat Harb**, plus 1-tap `AUC Tahrir → Cairo Tower`, `GUC → Arabella`, `GUC → Point 90 Monorail`.<br>• Live green **`▶ Start Navigation`** landmark turn-by-turn HUD (`◀ Prev / Next ▶` flies the 3D camera down each street canyon).<br>• Unified 5-mode advisor (**Walk**, **Bike / E-Bike**, **1 Transit**, **Run** + Runner Mode Settings, **Car**) & dedicated **`🚆 Transit` Lines Explorer** (`🗺️ Show Line` overlays full route + stops). | • **For Dec 16 Live Finals / Polish:** Add **Arabic/English (`AR/EN`) UI language toggle**, connect `mapbox-gl-rtl-text` for crisp Arabic map labels on custom overlays, add explicit offline **Flight-Recorder Demo Mode** UI switch. |
| **3. Geospatial / QGIS 4.4 Validation (`spatial/`)** | • **5 metric `EPSG:32636` GeoPackages** in `spatial/qgis_out/`: `39,030` Zone A 3D buildings (`14.5 MB`), `1,800` 14:00 July shadow polygons, `393` 400m×400m heat/volume/siting grid cells, transit & water hubs — loaded cleanly with `Google Hybrid` in QGIS 4.4 over GUC Campus.<br>• **4 publication-grade 300-DPI scientific charts** in `spatial/deliverables/` (`01` UTCI sun vs shade `-6.6°C`, `02` Sentinel-5P `38.3×` scale mismatch, `03` ACSM METs/hydration/CO₂, `04` Zone A 3D audit).<br>• Peer-reviewed sign-off guide: [ROLE5_BIOTECH_GIS_VALIDATION_AND_SCRIPT.md](file:///c:/Users/amrta/Downloads/GIW/spatial/deliverables/ROLE5_BIOTECH_GIS_VALIDATION_AND_SCRIPT.md). | • **Fri Dec 4 (11:00–12:30):** Record crisp 10–15s 60fps screen capture inside **QGIS Desktop 4.4** (`EPSG:32636` layers + 3D extrusion) and `https://masarat.app` for Act 3 & Act 4 of the qualifying video. |
| **4. Business, Legal & Clean-Room (`analytics/`)** | • B2B/B2G Siting formulas codified (`services/api/app/siting_b2b.py` + `analytics/BI_SITING_AND_FINANCIAL_MODEL.md`).<br>• Full unit economics (`EGP 20.50/L` diesel ROI, `EGP 1,200/bus/mo` SaaS, `EGP 35k/mo` campus, `EGP 150k/mo` B2G Radar, `~$120/mo` VPS infra → `>90%` gross margin).<br>• Statutory compliance matrix locked: **PDPL 151/2020**, **Law 87/2018 & LTRA 73/2019**, **Law 216/2017**, and **CC BY-NC 4.0 vs. CC BY 4.0** clean-room separation. | • Finalize clean governance & clean-room slide graphic for Act 5 (`<= 30s` crisp summary) + prepare **Midar Mostakbal City / GIU Enterprise Scenario Pack** for Dec 16 Live Finals. |
| **5. Qualifying Video & Team Filming (`docs/07...`)** | • Complete AUC Tahrir **"Google Maps vs. Masarat — Downtown Cairo Walking Challenge"** filming plan, GPS spot table, 3D flythrough recipe, and word-for-word **5:40 script across all 5 speakers** locked in [07_WINNING_VIDEO_SCRIPT_AND_FILMING_GUIDE.md](file:///c:/Users/amrta/Downloads/GIW/docs/07_WINNING_VIDEO_SCRIPT_AND_FILMING_GUIDE.md) and synced to Jarvis/Discord. | • **Fri Dec 4 (13:30–15:30 EET):** Film live street challenge at AUC Tahrir → Talaat Harb + presenter segments (**all 5 humans on camera, ZERO drones, ZERO AI voices**).<br>• **Fri Night:** Edit (`5:35–5:45`), add burnt-in English subtitles.<br>• **Sat Dec 5:** Upload ≥4 hours before deadline. |

### Master Repository Document Index
- **Problem, Product & Tech Stack Architecture:** [01_PROBLEM_PRODUCT_TECH_STACK.md](file:///c:/Users/amrta/Downloads/GIW/docs/01_PROBLEM_PRODUCT_TECH_STACK.md)
- **Team Roles & Git Workflow:** [02_TEAM_WORKFLOW_DATA_SHARING.md](file:///c:/Users/amrta/Downloads/GIW/docs/02_TEAM_WORKFLOW_DATA_SHARING.md)
- **Cloud, Colab GPU & Discord Runbook:** [03_INFRA_COLAB_DISCORD_RUNBOOK.md](file:///c:/Users/amrta/Downloads/GIW/docs/03_INFRA_COLAB_DISCORD_RUNBOOK.md)
- **GIW 2026 Rubric, 6 Hallmarks & Legal Compliance:** [04_RUBRIC_AND_COMPLIANCE_CHECKLIST.md](file:///c:/Users/amrta/Downloads/GIW/docs/04_RUBRIC_AND_COMPLIANCE_CHECKLIST.md)
- **Milestone Progress & Changelog:** [05_PROGRESS_AND_CHANGELOG.md](file:///c:/Users/amrta/Downloads/GIW/docs/05_PROGRESS_AND_CHANGELOG.md)
- **Team Rules & How-To Playbook:** [06_TEAM_RULES_AND_HOWTO_PLAYBOOK.md](file:///c:/Users/amrta/Downloads/GIW/docs/06_TEAM_RULES_AND_HOWTO_PLAYBOOK.md)
- **Winning AUC Tahrir Filming Guide & 5:40 Script:** [07_WINNING_VIDEO_SCRIPT_AND_FILMING_GUIDE.md](file:///c:/Users/amrta/Downloads/GIW/docs/07_WINNING_VIDEO_SCRIPT_AND_FILMING_GUIDE.md)
- **Biotech & GIS Scientific Validation + Charts:** [ROLE5_BIOTECH_GIS_VALIDATION_AND_SCRIPT.md](file:///c:/Users/amrta/Downloads/GIW/spatial/deliverables/ROLE5_BIOTECH_GIS_VALIDATION_AND_SCRIPT.md)
- **Business Informatics Siting & Financial Model:** [BI_SITING_AND_FINANCIAL_MODEL.md](file:///c:/Users/amrta/Downloads/GIW/analytics/BI_SITING_AND_FINANCIAL_MODEL.md)
- **PostGIS Schema & OpenAPI Spec:** [001_schema.sql](file:///c:/Users/amrta/Downloads/GIW/sql/001_schema.sql) · [openapi.yaml](file:///c:/Users/amrta/Downloads/GIW/docs/openapi.yaml)

---

## 3. Our Complete Strategy (Hackathon, Video, Business & Legal)

### A. GIW 2026 Rubric & 6 Hallmarks Strategy (`30 / 25 / 25 / 20`)
1. **Technical & Spatial Precision (`30%`):** Prove real multi-scale geospatial rigor — metric `EPSG:32636` spatial cubes (`400 m` building volume = `area × height`), trigonometry-based 3D building shadows (`dx = -H·cot(α)·sin(φ)`), road-network pedestrian crosswalk pruning, and **scientific scale honesty** (exposing why `19.25 km²` Sentinel-5P pixels are `38.3×` too coarse for a `400 m` transit stop buffer and assigning every sensor to its physically valid scale).
2. **Design & Experience (`25%`):** Deliver a real, zero-install Mobile-First PWA (`https://masarat.app`) that anyone — judge or commuter — can open on their phone during the pitch: instant Google Maps flow, live 3D buildings & viewport shadows, landmark turn-by-turn `▶ Start Navigation`, unified `🚆 Transit` line explorer, and resilient offline **Flight-Recorder** replay for the auditorium stage.
3. **Business & Operational Feasibility (`25%`):** Show a realistic Egyptian unit-economics model engineered **NOT to repeat *WhereIsMyTransport*'s pure-B2G shutdown**: land fast Day-1 B2B revenue with captive East Cairo shuttles/developers before upselling municipal B2G dashboards, backed by explicit Egyptian legal compliance.
4. **Interdisciplinary Integration (`20%`):** Seamlessly unite Computer Science (PostGIS, FastAPI, WebGL MVT tiles, real-time solar engine), Business Informatics (Siting KPI weights, EGP ROI financials, PDPL governance), and Biotechnology (UTCI Mean Radiant Temperature relief, ACSM METs calorie burn, Cairo summer hydration ml plans) — with **all 5 team members** presenting their domain in the video.

### B. Winning Qualifying Video Strategy (Fri Dec 4 Filming → Sat Dec 5 Submission)
Instead of a passive slideshow, Masarat opens with a real outdoor Cairo street experiment:
- **Concept — *"Google Maps vs. Masarat: The AUC Tahrir Walking Challenge"*:** Two teammates start simultaneously outside **AUC Tahrir Main Gate (`30.0428°N, 31.2367°E`)** racing to **Talaat Harb Square / Cairo Bike Dock (`30.0478°N, 31.2383°E`)** during peak oblique afternoon sun (**`13:30–15:30 EET`**):
  - **🔴 Teammate A (Google Maps "Fastest"):** Exposed Tahrir perimeter & Qasr El Nil arterial — direct sun glare, heavy car exhaust, car-oriented crossing delays.
  - **🟢 Teammate B (Masarat "Shaded Cool-Walk"):** Follows `https://masarat.app` along **Hoda Shaarawy St → El-Bostan St → Talaat Harb shaded Khedivial arcades** using direct pedestrian crossings, **`▶ Start Navigation`** landmark cues, and a street water *sabil* — arriving fresh at **`-6.2°C` cooler feels-like temperature** and **`>80%` continuous shade**.
- **Cutting With Live 3D Digital Twin & Science:** The race cuts directly into screen captures of **`masarat.app`** (sweeping the Sun Hour slider across 4,500 live 3D shadows and stepping `Next ▶` through the AUC Tahrir 3D street canyon), **QGIS 4.4 `EPSG:32636`**, and our **4 300-DPI validation charts**.
- **Strict Format Compliance:** Runtime **`5:40`** (`<= 6:00`), all 5 humans on camera, **ZERO** AI voices/avatars/synthetic video, **ZERO** drones, handheld phones only (avoiding police/embassy facades), burnt-in **English subtitles**, uploaded **≥4 hours before Sat Dec 5 deadline**.

### C. Business & Go-To-Market Strategy (Avoiding the B2G Trap)
- **Citizen Tier (`B2C Free`):** Free PWA driving commuter acquisition via Shaded Cool-Walk, Shaded Car Parking, Calories/Hydration, and Unified Transit Line discovery (linking last-mile walkers/cyclists to the East Nile Monorail, Cairo Metro, and Cairo Bike).
- **Phase 1 Anchor (`B2B Micro-Mobility, Shuttle Fleets & Smart Campuses — Month 1 Cash Flow`):**
  - **Campus / Developer Zone SaaS:** **`EGP 35,000 / month`** (GUC, GIU, Midar Mostakbal City — ESG heat mitigation + campus mobility).
  - **Micro-Mobility Operator License:** **`EGP 120,000 / quarter`** (Rabbit Mobility, Cairo Bike — heat-demand dock siting & fleet rebalancing).
  - **Captive Shuttle Fleet Telemetry SaaS:** **`EGP 1,200 / bus / month`** (`3` contracts × `150` buses = **`EGP 180,000/mo`** MRR). At **`EGP 20.50/L`** diesel (`~EGP 16,751/mo` fuel per bus on 220 km/day × 26 days at 7 km/L), cutting deadhead/idle fuel by `10–15%` saves **`EGP 1,675–2,513 / bus / month`** (1.4×–2.1× SaaS payback).
- **Phase 2 Upsell (`B2G 3D Urban Heat & Mobility Radar — Month 6+`):** **`EGP 150,000 / month`** per urban district (NUCA, Ministry of Housing, LTRA) for 400m 3D shade-shelter and water-station siting analytics (`EGP 330k/mo` combined MRR at scale).
- **Unit Economics:** Self-hosted PostGIS + FastAPI + MVT/OSM tile stack costs **`~$120 / month`** (`~EGP 6,480 / month` at ~54 EGP/USD, or `~EGP 13/vehicle/mo` at 500 buses), yielding **`>90%` (up to `98%`) cloud infrastructure gross margin**.

### D. Egyptian Statutory Law & Clean-Room Data Strategy
- **Egypt PDPL Law No. 151 of 2020 (Exec. Regs. Decision 816/2025, enforced Oct 2026):** Stateless consumer routing stores zero GPS history on servers; any future captive-fleet telemetry mandates an explicit **Arabic consent modal**, short raw-GPS retention TTL, and strictly **400m hex/grid aggregates** in B2B/B2G outputs (zero personal identities).
- **Law No. 87 of 2018 & LTRA Law No. 73 of 2019:** Masarat operates strictly as a navigation and spatial SaaS/analytics layer serving licensed institutional fleets and transit agencies — never an unlicensed ride-hailing or dispatch operator.
- **Law No. 216 of 2017 (Strict Drone Ban):** Zero unauthorized UAV/drone filming or imagery — strictly ground-level smartphones, open satellite layers, and 3D GIS rendering.
- **Clean-Room Licensing Wall:** Academic **GlobalBuildingAtlas (`CC BY-NC 4.0`)** is strictly isolated to non-commercial GIW 2026 prototyping/benchmarking; commercial B2B/B2G tiers run cleanly on **WorldPop R2025A (`CC BY 4.0`)**, **Copernicus GHSL (`CC BY 4.0`)**, **OpenStreetMap (`ODbL`)**, and **Client-owned BIM/LiDAR**.

---

## 4. Complete Data Inventory — ALL Data We Used & ALL Data We Will Use

### Part A — Data Already Used & Live Today in Production

| Dataset / Model | Exact Scope & Volume | Exact Source & Provenance | License / Caveats | Where & How Used in Masarat |
| :--- | :--- | :--- | :--- | :--- |
| **Greater Cairo 3D Buildings** | **1,320,838** buildings across `30.88–31.76°E, 29.82–30.22°N` (6th of October & Giza → Downtown/Nile → New Cairo/GUC/Teseen → GIU/NAC) | **Overture Maps `release/2026-11-18.0`**: **789,792** Microsoft Bing + **427,657** Google Open Buildings + **103,389** OpenStreetMap, with explicit height/floor tags + Cairo district/footprint morphology estimation | Open Overture / CDLA-Permissive / ODbL constituent metadata; captures post-2019 East Cairo growth | Compiled into `52.67 MB` `greater_cairo_buildings.mbtiles` (`Z13–Z15`) served via `/api/v1/tiles/buildings/{z}/{x}/{y}.pbf`; drives WebGL 3D extrusions AND real-time client viewport/full-path solar shadows (`shadowEngine.ts`, up to **4,500** live shadows in `<30 ms`) |
| **Corridor Shadow Building Subset** | **2,350** high-impact buildings (`1,800` East Cairo Zone A + `550` AUC Tahrir / Downtown Cairo) | Clipped from real Overture buildings (`height >= 9 m`, `area >= 140 m²` in Zone A + top Downtown/AUC Tahrir buildings) | Same Overture Maps open provenance (`zone_a_buildings.geojson`, `934 KB` / `956,015` bytes local) | Loaded into FastAPI RAM (`_extract_geojson_buildings`) for instant server-side route shade scoring (`solar_engine.py`), turn-by-turn casting building hints, and `From → To` Shaded Car Parking windows |
| **Pilot Zone A Metric QGIS 3D Package** | **39,030** buildings (`20,767` Bing + `10,357` OSM + `7,906` Google; `82` explicit height, `43` explicit floors, `38,905` Cairo morphology), **1,800** 14:00 shadows, **393** `400 m` grid cells | `spatial/qgis_out/*.gpkg` + `Masarat_ZoneA_3D.qgs` over `31.405–31.515°E, 29.978–30.035°N` in metric **`EPSG:32636`** (UTM Zone 36N) | Academic spatial audit & cartographic export | Validated in **QGIS Desktop 4.4** over `Google Hybrid` for 3D volume (`area_m2 * height`), midday LST heat proxy, and B2B/B2G Siting Score (`siting_score`); also powers `04_east_cairo_zone_a_3d_audit.png` |
| **Greater Cairo Transit Stations & POIs** | **217** deduped stations across Metro Lines 1/2/3, East Nile Monorail, LRT/Rail, Bus/Microbus hubs, Rabbit E-Scooter zones | **220** stations from **OpenStreetMap Overpass API** merged & deduped (`90 m`) with **9** verified East Cairo hubs (`seed_east_cairo.json`) | **ODbL** (OSM) + verified local field seed (`cairo_transit_pois.json`) | Powers map station markers, clickable `"🧭 Route Here"` popups, `🚆 Nearest Transit`, geocoder boosts, and Multimodal fallback stops |
| **Structured Greater Cairo Transit Lines Network** | **6** ordered multi-stop corridors (Cairo Metro **Line 1** [12 stops], **Line 2** [10 stops], **Line 3** [13 stops], **East Nile Monorail** [11 stops incl. Cairo Stadium → Point 90 → GIU → Iconic Tower], **New Cairo Feeder Bus/GUC Shuttle** [7 stops], **Downtown Circular Bus & Cairo Bike Loop** [6 stops]) | Curated station sequences, headways (`4–8 min`), fares (`10–35 EGP`), operating hours, and interchange hubs (`Sadat`, `Attaba`, `Nasser`, `Cairo Stadium`, `Concord`, `Point 90`) in `services/api/app/transit_lines.py` | Open public network timetable reference (synthetic headway/route graph modeling) | Powers `GET /api/v1/transit/lines`, the unified **`🚆 Transit`** tab (station lists, `"🗺️ Show Line"`, `"🚶 Walk to Stop"`), and 1-transfer Multimodal chain routing |
| **Drinking Water Fountains & Sabils** | **130** deduped public drinking water points across Greater Cairo | **139** points from **OSM Overpass API** (`amenity=drinking_water` — mosque *sabils*, park coolers, public taps) merged & deduped (`50 m`) with **5** verified East Cairo points | **ODbL** + local seed; sparse New Cairo OSM coverage directly validates Masarat's B2G Water Siting layer | Powers cyan map markers, `💧 Nearest Water` 1-tap routing, nearest water callout along routes, and Hydration/Water Station B2G siting desert penalty (`500 m`) |
| **Shaded Car Parking Bays** | **6** curated East Cairo Zone A lots & Park-and-Ride bays (GUC, Third District, South Teseen, Point 90 Monorail, Concord Plaza, Tech Park) | `spatial/outputs/seed_east_cairo.json` | Verified pilot inventory with hourly EGP & capacity | Evaluated every 30 minutes via `/api/v1/parking/shaded` against surrounding 3D building shadows to predict shaded windows & cabin cooling (°C) |
| **Road Routing Network & Geocoding** | Full Greater Cairo walkable, bikeable, and drivable OSM street topology + local EN/AR landmarks | **OpenStreetMap** via **FOSSGIS OSRM** (`routed-foot`, `routed-bike`, `routed-car`) + **Photon (Komoot OSM)** Greater Cairo bbox autocomplete/reverse + **26** `CAIRO_GAZETTEER` anchors | **ODbL** (OSM routing & Photon); cached in RAM for speed & fallback resilience | Real road-following routes (zero straight lines over buildings), divided-avenue pedestrian crosswalk U-turn pruning, and turn-by-turn steps enriched with Cairo landmarks |
| **Basemaps** | Global / Greater Cairo 3D & Raster context | **OpenFreeMap Fiord** (Dark 3D), **OpenFreeMap Liberty** (Street 3D), **Esri World Imagery** (Satellite), **Google Hybrid XYZ** (QGIS Desktop reference only) | OpenFreeMap / OSM (free WebGL vector); Esri World Imagery attribution; Google Hybrid strictly internal QGIS check | Client-side MapLibre GL JS basemap switcher (`🌙/🗺️/🛰️`) with automatic custom-layer re-attachment |
| **Benchmark 3D & Physiological Parameter Datasets** | GIW GlobalBuildingAtlas (`1.shp`, `2.shp` — `3.1 GB`), UTCI curves (`Bröde et al. 2012` / `CoolWalks 2025`), ACSM Compendium METs, Cairo petrol car `185 g CO₂/km` vs. Transit `32 g/pkm`, Sentinel-5P `19.25 km²` scale proof | TUM GlobalBuildingAtlas (*ESSD* Dec 2025) + published thermal/exercise physiology literature (`health_climate.py`) + 4 300-DPI charts | GBA = **CC BY-NC 4.0** (academic prototype/audit ONLY: `5.5 m` RMSE, ~2019 vintage, unvalidated on Africa) | Powers thermal heat-relief calculation (`-6.6°C` at 14:00 July sun: `44.7°C` sun vs. `38.2°C` 80%-shaded route), calories burned, summer ml hydration stops, CO₂ saved, and Zone A scientific honesty audit |

---

### Part B — Data We Will Use Next (Dec 16 Live Finals & Phase 2 Commercial Rollout)

| Planned Dataset / Feed | Resolution / Coverage | Source & License | Why We Need It Next & Where It Plugs In |
| :--- | :--- | :--- | :--- |
| **WorldPop R2025A** | `~100 m` gridded population estimates (2015–2030) | WorldPop / Univ. of Southampton (**CC BY 4.0** — commercial-safe) | Replaces academic `CC BY-NC` building volume proxies in commercial **B2B/B2G Siting Radar** (`siting_b2b.py`) for legally compliant paid deployments |
| **Copernicus GHSL** | Global Human Settlement Layer built-up surface & volume (`10–100 m`) | European Commission JRC (**CC BY 4.0** — commercial-safe) | Commercial-safe built-up density & vertical expansion tracking across New Cairo, Mostakbal City, NAC, and 6th of October |
| **Landsat 8/9 TIRS (Band 10)** | `100 m` native Land Surface Temperature (`50.3` pixels per `400 m` stop buffer) | USGS / NASA (**Public Domain**) | Replaces interpolated LST proxies with real summer satellite surface-heat anomalies at `road_walk_edges.lst_c` and the 400m B2B Siting Grid |
| **Copernicus Sentinel-5P TROPOMI NO₂** | `3.5 × 5.5 km` (`19.25 km²`) tropospheric column density | ESA Copernicus (**Public Domain / Free Open**) | Used **strictly at macro Greater Cairo district scale** to benchmark citywide seasonal pollution basins (never misused for street-level alley comparisons) |
| **Open-Meteo Weather + Copernicus CAMS API** | Live hourly Cairo air temp (`°C`), UV/solar irradiance, relative humidity, background PM2.5 / NO₂ | Open-Meteo / ECMWF CAMS (**CC BY 4.0 / Open**) | Feeds live dynamic `ambient_temp_c` and background air index into `health_climate.py` instead of default static `35°C` summer baseline |
| **Opt-In Anonymized Fleet GPS Telemetry + `ST_ClusterDBSCAN`** | Captive institutional shuttles (GUC, GIU, Midar) filtered at `<= 30 m` accuracy, `<= 120 km/h`, dwell `< 3 km/h` for `>= 20 s` | Client operator fleets with **PDPL 151/2020 Arabic consent** + short TTL purge; clustered via PostGIS `ST_ClusterDBSCAN(eps=40m, minpoints=3)` | Uncovers informal microbus/shuttle boarding hot-spots and feeds standardized **`GET /api/v1/gtfs-rt`** live shuttle arrival ETAs |
| **Client-Owned BIM / LiDAR Geometry** | Sub-meter LoD2/LoD3 architectural meshes | Paying enterprise developers (**Midar Mostakbal City**, Vexcel / Hexagon) | Upgrades 2019–2026 building footprints in private smart-city developments to sub-meter balcony/overhang shade accuracy |
| **Expanded Park & Ride Bays + Crowdsourced Sabil / Crosswalk Layer** | Expansion from `6` to `50+` Metro & Monorail Park & Ride lots + verified shaded canopies/water *sabils* | Municipal / client parking inventories + moderated citizen POI reports | Closes Cairo's missing OSM pedestrian crosswalk & New Cairo drinking-water mapping gap at city scale |

---

## 5. The Final Outcome of the App (End-to-End Capabilities & Deliverables)

When a commuter, athlete, driver, or urban planner opens **[https://masarat.app](https://masarat.app)** (or installs it via **Add to Home Screen** as a standalone mobile PWA), here is the complete live product they get:

### 1. Citizen & Commuter Experience (`B2C — 100% Free`)
- **True Walking- & Biking-First Map:** Automatically strips car-style divided-avenue U-turn loops (`_prune_pedestrian_uturn_loops`) so pedestrians cross streets naturally and see exact meters saved (e.g., *`🚶 Pedestrian street crossing saved X m vs. car U-turn!`*).
- **Google Maps-Style Flow:** Search any Greater Cairo landmark, street, mall, university, or transit station in English or Arabic, pick **My GPS Location (`📍`)**, tap **Pin A/B** directly on the map, or launch preset showcase routes (`AUC Tahrir -> Talaat Harb`, `AUC Tahrir -> Cairo Tower`, `GUC -> Arabella`, `GUC -> Point 90 Monorail`).
- **Smart Mode Advisor (5 Clean Modes):** Compares **Walk**, **Bike / E-Bike**, **1 Unified Transit Mode**, **Run**, and **Car** with duration, estimated EGP fare, calories burned, CO₂ saved, and a `BEST` recommendation badge.
- **Live `▶ Start Navigation` (Landmark Turn-by-Turn HUD):** Launches a Google Maps-style green top navigation banner giving street maneuvers paired with **real Cairo landmarks, casting-shade status, and nearby water fountains** (*e.g., "Step 1 of 14 · 64 m · 🌤️ Shaded Street — Head right · 📍 Near AUC Tahrir Campus (39 m)"*), while **`◀ Prev / Next ▶`** smoothly flies the 3D camera down each street turn.
- **Real-Time 3D Digital Twin & Sun Simulator:** Streamed 1.32M Greater Cairo 3D buildings (`Dark 3D` / `Street 3D` / `Esri Satellite`, `3D View` / `2D Map`) plus a **`07:00–18:00` Sun Hour Slider** projecting up to **4,500 live shadows** across every visible building and the entire active route.
- **Unified `🚆 Transit` Line Explorer:** Given any origin or GPS pin, displays **every Metro Line (1/2/3), East Nile Monorail, and Bus corridor** serving the user — with direction, EGP fare, headway, nearest boarding station, full expandable ordered stop list with 1-tap **`🧭 Go`** routing, and **`🗺️ Show Line`** highlighting the full corridor on the 3D map.
- **Runner Mode & 1-Tap Hydration:** Custom workout profiles (`Easy Shaded Jog`, `Tempo Clean-Air`, `HIIT Intervals`, `Max-Shade Cool Recovery`) with pace min/km, `Max 3D Shade` & `Avoid Exhaust` toggles, estimated fluid loss (`ml`), and 1-tap routing to the **`💧 Nearest Water`** fountain along the corridor.

### 2. Driver Utility (`🅿️ Shaded Park`)
- Evaluates parking bays and Park-and-Ride hubs every 30 minutes across any parked window (`07:00 → 20:00`) using 3D building shadows to show **% shade coverage**, **casting building**, and predicted **cabin heat reduction (°C)** with 1-tap navigation to cool bays.

### 3. Urban Planner, Municipality & Operator Portal (`📊 B2B/B2G Siting`)
- Scores and maps ranked priority intersections (`0–100`) for **E-Scooter / Cairo Bike Hubs** (Rabbit Mobility, Cairo Bike, Midar), **Shaded Transit Shelters** (NUCA, Ministry of Housing, campuses), and **Hydration / Water Stations** based on 3D building demand density, shade deficit, heat urgency, and transit/hydration deserts.

### 4. Production FastAPI Service Surface (`https://masarat-api.masarat.app/docs`)

| Endpoint | Purpose |
| :--- | :--- |
| `GET /api/v1/health` | Service health, loaded shadow/POI/parking counts, and `1,320,838`-building MBTiles telemetry |
| `GET /api/v1/tiles/buildings/{z}/{x}/{y}.pbf` | High-speed gzipped MVT vector tiles (`Z13–Z15`) of all Greater Cairo 3D buildings |
| `GET /api/v1/geocode/search?q=...` | EN/AR Greater Cairo landmark + station + Photon OSM autocomplete search |
| `GET /api/v1/geocode/reverse?lon=...&lat=...` | Coordinate-to-landmark/street reverse geocoding |
| `GET /api/v1/nearby?lon=...&lat=...&kind=...` | Nearest Transit Stations, Drinking Water Fountains/*Sabils*, or Shaded Parking Bays |
| `GET /api/v1/transit/lines?lon=...&lat=...` | Nearby Cairo Metro Lines 1/2/3, East Nile Monorail, and Bus routes with ordered stops |
| `GET /api/v1/map/layers?hour=...&month=...` | Solar sun angles, corridor building shadows, transit stops, water POIs, and parking bays |
| `POST /api/v1/route/plan` | Multi-mode real-road routing, U-turn crosswalk pruning, UTCI thermal relief, ACSM METs, Clean-Air, transit chains, and landmark turn-by-turn steps |
| `GET /api/v1/parking/shaded` | Dynamic `From → To` hour parking shade coverage & cabin cooling estimates |
| `GET /api/v1/siting/recommendations` | B2B/B2G spatial siting scores (`escooter_hub`, `shaded_shelter`, `water_station`) |

---

## 6. Final Pre-Finals Calendar

- **Fri Dec 4 (`11:00–12:30`):** Record `1920×1080` screen captures of **`masarat.app`** (AUC Tahrir & GUC 3D shadow sweep + `▶ Start Navigation` flythrough + `🚆 Transit` explorer) and **QGIS 4.4 `EPSG:32636`**.
- **Fri Dec 4 (`13:30–15:30`):** Film the **AUC Tahrir → Talaat Harb** split-screen *"Google Maps vs. Masarat"* walking challenge + presenter segments (handheld phones only, all 5 humans on camera, zero AI voices, zero drones).
- **Fri Dec 4 Evening → Sat Dec 5 Morning:** Edit `5:35–5:45` MP4 with burnt-in English subtitles and submit **≥4 hours before the Saturday Dec 5 deadline**.
- **Dec 6 → Wed Dec 16 (Live Finals at GUC H Building):** Layer Phase 2 live Open-Meteo/CAMS feeds, PostGIS `ST_ClusterDBSCAN` shuttle telemetry + `/api/v1/gtfs-rt`, AR/EN UI toggle, Midar enterprise scenario pack, and offline auditorium **Flight-Recorder Mode** for a zero-failure live finals pitch.
