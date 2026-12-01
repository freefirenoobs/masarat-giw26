# 01 — Problem Definition, Viable Product & Fresh-Start Tech Stack (R1)

**Project:** Masarat — East Cairo Multimodal Feeder, Shaded Last-Mile & 3D Urban Mobility Radar  
**Track:** GIW 2026 Track 1 — *Improving Urban Mobility in Greater Cairo* (Areas A + C)  
**Starting Baseline:** Clean-room fresh start from zero code (`c:\Users\amrta\Downloads\GIW`)

---

## 1. Specific Track 1 Problem Definition

### 1.1 Why Track 1 (Areas A + C) Beats Track 2 and Standalone Area B
Per `FINAL GIW26 Geospatial Innovation Hackathon Guidelines.pdf` (p. 3), **Track 1** asks: *"How can geospatial technology make transportation in Greater Cairo easier, faster, safer, and more accessible?"* across three areas: **Area A (Multimodal Transportation)**, **Area B (Micro-Mobility)**, and **Area C (Smart Navigation and Accessibility)**.

1. **Why Track 1 over Track 2 (Smart Energy):** The guidelines recommend the 3.1 GB Greater Cairo 3D GlobalBuildingAtlas dataset primarily for Track 2 rooftop solar, pushing most competitors into Track 2. In late-2026 Egypt, residential rooftop solar faces turnkey EPC costs of EGP 30,000–55,000/kW against April 2026 EgyptERA tariffs (EGP 1.95–2.58/kWh), 21.5%–25.25% bank loan rates, and 13.4–39.6 year residential paybacks, while EV charging is already contested by incumbent Infinity (850+ stations). Deploying **3D building heights inside Track 1** gives Masarat genuine 3D spatial differentiation where most mobility entries submit flat 2D road maps.
2. **Why Areas A + C over Standalone Area B:** Private operators (Rabbit Mobility, Cairo Bike) already cover dockless e-scooters/bikes. Anchoring on **Area A (Multimodal Feeder)** + **Area C (Smart Shaded Navigation & Accessibility)** treats shaded walking as the last-mile connector into microbuses, university/compound shuttles, and the East Nile Monorail.

### 1.2 Verified Late-2026 East Cairo Mobility Gap
Three documented realities define the problem right outside GUC's gates:
- **Severe First/Last-Mile Feeder Gap:** The 56.5 km, 22-station **East Nile Monorail** (Phase 1 opened May 6, 2026; fares EGP 20–80) was observed in August 2026 carrying only **30–50 passengers per peak train** (vs. 45,000 pphpd design capacity) because commuters lack reliable last-mile feeders to stations. Meanwhile, **Cairo Ring Road BRT Phase 2** (~75 km, fares EGP 5–35) opened Sept 26, 2026, replacing informal roadside stops with structured access bridges.
- **Unmapped Informal Microbus Dependence:** Formal public buses and minibuses cover only **33.54%** of New Cairo's land area, leaving **66.46%** dependent on informal microbuses (July 2026 study). Region-wide, microbuses carry **$\ge$ 30%** of Greater Cairo work trips while private cars carry under 10% (Transport for Cairo, Nov 22, 2026).
- **Extreme Heat & Fuel Pressure:** Pedestrians avoid 400–800 m walks to Monorail/bus stops in Cairo afternoon heat because zero transit apps model 3D shade or surface heat. Concurrently, diesel rose 17.14% to **EGP 20.50/L** in March 2026 (EGP 16,751/month on a representative 220 km/day $\times$ 26 days shift at 7 km/L), punishing empty cruising ("deadhead" mileage).

### 1.3 Target Users (3 Core Personas)

| User Persona | Concrete Pain Point in East Cairo | Value Delivered by Masarat |
|---|---|---|
| **1. Commuters** (GUC/GIU students, compound residents, Teseen workers) | Unpredictable informal microbus arrival/crowding, fare arguments, and punishing sun exposure on 400–800 m walks to Point 90 Monorail / Teseen stops. | Live road-snapped vehicle ETAs, 3-state crowding (`Seats / Few / Full`), Arabic geofenced fare lookup, and **Cool-Walk** 3D-shaded last-mile routing. |
| **2. Fleet & Microbus Operators** (Captive GUC/GIU/Midar shuttles + informal microbus drivers) | Zero live fleet visibility for institutional contractors; EGP 16,751/mo diesel burn with 10–15% wasted empty cruising; distrust of punitive surveillance. | Zero-hardware smartphone passive GPS, oversized 3-state crowding toggle, demand-hotspot alerts cutting deadhead fuel by **EGP 1,675–2,513/mo/vehicle**, and anonymized driver IDs. |
| **3. Urban Planners & Master Developers** (Gold Sponsor **Midar** — Mostakbal City/MADA, **NUCA**, **LTRA**, Ministry of Housing) | Static surveys go stale as informal stops shift; no empirical data showing where 3D residential volume lacks Monorail feeders or where heat-trap stops need shelters. | **B2B/B2G 3D Mobility Radar**: hex-binned 400 m building-volume demand, auto-discovered DBSCAN stops, speed bottlenecks, thermal shelter priorities, and open **GTFS-RT** JSON feed. |

### 1.4 Dual-Tier East Cairo Corridor Scope
Because GUC (Fifth Settlement) and GIU (New Administrative Capital) sit **~35 km apart** across desert, clipping a single 35 km 3D bounding box stalls laptop GPUs with empty desert. Masarat splits the geography cleanly:
- **Pilot Zone A (~6 km $\times$ 6 km — Full 3D Extrusion, UMEP/Landsat & Live Field GPS):** Centered on **GUC $\leftrightarrow$ South & North Teseen $\leftrightarrow$ Point 90 Monorail Station** and surrounding Fifth Settlement residential/commercial blocks.
- **Corridor Extension B (2D Strategic Multimodal Spine):** Maps how the operational **East Nile Monorail** bridges the 35 km gap from Point 90 / North Teseen east past Gold Sponsor **Midar's Mostakbal City** to **GIU (NAC)**, showing B2B/B2G expansion readiness.

### 1.5 Solved vs. Explicitly Out-of-Scope Boundaries

| Category | Solved in 5-Day MVP (Dec 1–5) | Hardened for Live Finals (Dec 6–16) | Explicitly Out-of-Scope |
|---|---|---|---|
| **Multimodal Tracking & Discovery** | Live & replayable smartphone GPS snapped to Zone A OSM roads (`ST_ClosestPoint`); `ST_ClusterDBSCAN` informal stop discovery; 3-state crowding; `GET /gtfs-rt` JSON. | Multi-vehicle simulated stress overlay (15 buses clearly labeled alongside real GPS loops) + Midar/GIU Extension B feed pack. | Hardware OBD/GPS dongles; nationwide coverage outside East Cairo; punitive driver speeding tickets. |
| **Cool-Walk Shaded Last-Mile** | Zone A `EPSG:32636` 3D extrusion; 400 m `$area * height` volume; UMEP Shadow Fraction + Landsat 8/9 TIRS (100 m) + macro Sentinel-5P; `Shortest` vs `Cool-Walk` route toggle. | Multi-time-of-day shadow slider (`09:00 / 13:00 / 16:00`) + live thermal/shade heatmap comparison in MapLibre 3D. | Real-time street-level IoT air-quality sensors; 3D building extrusion across empty 35 km desert. |
| **Fares & Payments** | Geofenced OSM zone lookup displaying verified distance-based fares in Arabic to end fare disputes immediately. | Captive B2B shuttle QR pass prototype (for GUC/Midar institutional fleets only). | In-app consumer cashless wallets/payments for informal cash microbuses; unlicensed ride-hailing dispatch (Law 87/2018). |
| **Reliability & Legal Compliance** | PDPL 151/2020 Arabic consent modal + short raw-GPS TTL; `IndexedDB` offline GPS queue; **Flight-Recorder Replay Mode**; clean-room CC BY 4.0 commercial separation. | Full local Docker Compose auditorium fail-safe mirror + pre-cached OSM tiles + backup 60 fps MP4s. | High-load 10,000-bus stress testing (documented as Phase 2 FastAPI + Redis Streams + TimescaleDB diagram); unauthorized drone capture (Law 216/2017). |

---

## 2. Viable App / Product Specification

### 2.1 Core User Flows
1. **Driver / Shuttle Flow (Zero-Hardware Passive Telemetry):**
   - Opens PWA on any Android/iOS phone over HTTPS $\rightarrow$ accepts **Arabic PDPL 151/2020 explicit consent modal** (explaining anonymized aggregation and short raw-GPS retention).
   - Selects Fleet/Line ID (lightweight ID, avoiding SMS-OTP login failures seen in Chalo Philippines reviews) and taps one oversized **"Start Shift"** button.
   - Browser Geolocation API streams `{lat, lon, accuracy_m, speed_mps, heading, ts}` every 5 s; if 4G drops, points buffer locally in **`IndexedDB`** and batch-flush when online.
   - Driver or *tabaa'* (fare collector) taps an oversized **3-state crowding badge** (`Seats` / `Few` / `Full`), corroborated by optional 1-tap commuter confirmation.
2. **Commuter Flow (Multimodal Feeder + Cool-Walk):**
   - Opens PWA $\rightarrow$ sees Zone A **MapLibre GL JS 3D** map with extruded buildings, live road-snapped shuttles/microbuses, crowding badges, and Point 90 Monorail transfer hub.
   - Enters or taps origin/destination $\rightarrow$ toggles **Shortest Path** vs. **Cool-Walk Shaded Path** (displaying extra walk time vs. solar/heat reduction % and UMEP shadow fraction) $\rightarrow$ views **Arabic geofenced fare estimate** (e.g., `EGP 10 – 15` based on corridor zone distance).
   - **Flight-Recorder Replay Mode** toggle replays real Dec 2–3 Teseen GPS loops + live telemetry stream seamlessly even if auditorium Wi-Fi drops.
3. **B2B / B2G 3D Mobility Radar Flow:**
   - Web dashboard tab consuming `GET /radar/summary` and `GET /gtfs-rt`.
   - Displays **250 m / 400 m H3/PostGIS hex-bins** (zero individual driver IDs) overlaying: (a) 3D building-volume demand proxy (`$area * height`), (b) `ST_ClusterDBSCAN` informal pickup clusters, (c) chronic low-speed bottlenecks (`< 5 km/h` diesel idle proxy), and (d) **Shaded Shelter Priority Rank** (high boarding demand $\times$ high Landsat LST $\times$ low UMEP shade).

### 2.2 Geospatial Analytics & Mathematical Formulations
- **3D Demand Proxy (400 m Buffer):**
  $$\text{Volume}_{400\text{m}} = \sum_{b \in \text{Buffer}(400\text{m})} \text{Area}(b) \times \text{Height}(b) \quad [\text{m}^3, \text{ in EPSG:32636}]$$
- **Road-Snapping & Velocity Gate (PostGIS):** Reject fixes with `accuracy_m > 30` or `implied_speed_kmh > 120`, then snap onto OSM road centerlines via `ST_ClosestPoint(road.geom, point.geom)`.
- **Informal Stop Discovery (PostGIS `ST_ClusterDBSCAN`):** Filter dwell breadcrumbs where `speed_kmh < 3.0` for `dwell_s >= 20`, transform to metric `EPSG:32636`, and cluster with `ST_ClusterDBSCAN(geom, eps := 40.0, minpoints := 3)` (adapted from Ndibatya et al., 2014 Stellenbosch minibus-taxi methodology).
- **Multi-Scale Environmental Fusion & CoolWalks Cost:**
  $$\text{cost}_{\text{edge}} = L \cdot \bigl(1 + \alpha \cdot (1 - S)\bigr)$$
  where $L$ is physical walkway segment length (m), $S \in [0, 1]$ is the **QGIS UMEP Shadow Generator** shadow fraction at peak Cairo afternoon sun (e.g., 14:00), and $\alpha = 2.0$ models pedestrian sun aversion (Scientific Reports *CoolWalks*, 2025). **Landsat 8/9 TIRS** (100 m native, providing 50.3 native pixels inside a 400 m buffer) identifies heat-trap stops; **Sentinel-5P TROPOMI** ($3.5 \times 5.5\text{ km} = 19.25\text{ km}^2$) is strictly restricted to macro Greater Cairo regional context.

### 2.3 Six Technical, Geographic, Behavioral & Legal Traps — Mandatory Fixes

| # | Trap Identified in Prior Strategy/Slides | Mandatory Engineering & Product Fix |
|---|---|---|
| **1** | **Sentinel-5P 38.3$\times$ Resolution Mismatch:** 1 TROPOMI pixel ($19.25\text{ km}^2$) is 38.3$\times$ larger than a 400 m stop buffer ($0.503\text{ km}^2$). | Restrict Sentinel-5P strictly to macro Greater Cairo comparison. Use **Landsat 8/9 TIRS (100 m)** + **QGIS UMEP 3D shadows** + **GPS diesel idle-time hotspots (`< 5 km/h`)** inside 400 m buffers. |
| **2** | **GlobalBuildingAtlas (GBA) RMSE, ~2019 Vintage & CC BY-NC 4.0:** 5.5 m global RMSE, unvalidated on Africa, ~2019 PlanetScope baseline, and non-commercial CC BY-NC 4.0 license (+ MIT Commons Clause). | Disclose 5.5 m RMSE & ~2019 gaps openly; visually verify post-2019 New Cairo construction; isolate GBA to the academic GIW prototype and specify a **Clean-Room Commercial Stack** (**WorldPop R2025A CC BY 4.0**, **Copernicus GHSL CC BY 4.0**, **OSM ODbL**, **client BIM/LiDAR**). |
| **3** | **GUC–GIU–Teseen Geographic Error:** GUC (Fifth Settlement) and GIU (NAC) are ~35 km apart across desert. | Implement **Dual-Tier Corridor**: full 3D & live GPS in **Zone A (~6 $\times$ 6 km GUC–Teseen–Point 90)** + **2D Extension B** along the East Nile Monorail to Midar Mostakbal City & GIU. |
| **4** | **Naive Microbus Driver Assumptions:** Cash-first drivers will not tap +/-1 seat counters or submit speeding logs. | Zero-touch "Start Shift" passive GPS + `ST_ClusterDBSCAN`; oversized 3-state `Seats/Few/Full` + passenger confirmation; Arabic fare transparency; anonymized B2G speed aggregates + EGP 20.50/L diesel-saving alerts. |
| **5** | **2026 Egyptian Legal Landmines:** PDPL Law 151/2020 (Oct 2026 enforcement, EGP 500k–5M fines); Law 87/2018 & LTRA Law 73/2019; Drone Law 216/2017 (1–7 yr prison). | Arabic explicit PDPL consent + short raw-GPS retention + hex-binned B2G aggregation; position strictly as B2B telemetry SaaS for licensed fleets (not ride-hailing); zero unauthorized drones. |
| **6** | **Live Demo & 3.1 GB Failure Modes:** QGIS crashes on 3.1 GB SHPs; Google XYZ ToS/failures; GPS lane drift; 4G drops; n8n scale critique; auditorium Wi-Fi drop. | Clip early to Zone A `.gpkg` (`EPSG:32636`); default to **OSM XYZ** + pre-cached tiles; `ST_ClosestPoint` + accuracy/speed filter; `IndexedDB` offline queue; replace n8n with **FastAPI + PostGIS**; build **Flight-Recorder Replay Mode** + 60 fps MP4 backups. |

---

## 3. Fresh-Start Tech Stack Analysis & Recommendation

### 3.1 Stack Comparison (Evaluating Alternatives from Zero Code)
Prior notes (`strategy.txt`) assumed an existing Android Flutter + n8n codebase. Starting fresh from an empty repository in `c:\Users\amrta\Downloads\GIW` with **5 working days** and **5 distinct team roles** (`CS Lead [Hermes+Antigravity]`, `Manual CS Dev A`, `Manual CS Dev B`, `BI Lead`, `Biotech Lead [Claude AI]`), we evaluate the two realistic options:

| Dimension | Option A (Recommended): **PWA (React/TS/Vite + MapLibre GL JS 3D) + Python FastAPI + PostgreSQL/PostGIS + QGIS 3D/UMEP** | Option B (Legacy Alternative): **Flutter Mobile + n8n Webhooks + PostGIS + QGIS** |
|---|---|---|
| **5-Day Build Speed & Device Access** | **Winner:** Instant HTTPS web deploy; works on all 5 teammates' Android *and* iOS phones with zero Gradle/Xcode/APK sideloading delays. | High risk of Android SDK/Gradle breakage and iOS exclusion during a 5-day sprint. |
| **Live 3D UX (25% Rubric)** | **Winner:** MapLibre GL JS renders `fill-extrusion` 3D buildings, live buses, Cool-Walk routes, and BI Radar hex-bins in one interactive browser app. | `flutter_map` is 2D tile-based; requires separate web/QGIS tools for interactive 3D Radar. |
| **Backend & GeoAI Integration (30% Rubric)** | **Winner:** Single Python ecosystem (`FastAPI` + `psycopg`/`asyncpg` + `geopandas`/`networkx`) runs PostGIS queries, Cool-Walk Dijkstra, and GTFS-RT JSON with zero middleware brittleness. | **n8n** webhooks are brittle for spatial math and explicitly flagged as a judge scalability target (`strategy.txt` Trap 6). |
| **5-Person Parallelism** | **Winner:** Clean split—Dev A owns `apps/web/`, Dev B owns `services/api/`, CS Lead owns contracts/GeoAI/infra, BI owns `analytics/`, Biotech owns `spatial/`. | Awkward split between Dart mobile code and visual n8n workflows; harder Git code reviews. |
| **Fallback Clause** | *Only* if Manual CS Dev A already has fluent Flutter mastery and zero React/JS experience, use Flutter Web/Android + FastAPI—still **drop n8n completely**. | Not recommended unless Dev A cannot write TypeScript. |

### 3.2 Recommended Stack Summary
- **Frontend (Commuter PWA + Driver Telemetry + B2B/B2G Radar):** **React 18 + TypeScript + Vite + Tailwind CSS + MapLibre GL JS** (`fill-extrusion` 3D buildings from clipped Zone A GeoJSON) + **`vite-plugin-pwa`** + **`idb` (`IndexedDB`)** offline queue.
- **Backend API & GeoAI:** **Python 3.11+ + FastAPI + Uvicorn + Pydantic v2 + `psycopg[binary]` (or `asyncpg`) + `networkx` + `osmnx`/`shapely`**.
- **Spatial Database:** **PostgreSQL 16 + PostGIS 3.4** (Dockerized locally and on demo laptop; `EPSG:4326` storage + `EPSG:32636` metric geometry/transforms).
- **3D GIS & Environmental Pipeline:** **QGIS 3.34+ LTR + UMEP Plugin (Shadow Generator)** + **OSGeo4W `ogr2ogr`** + **`geopandas` / `rasterio`** (for Landsat 8/9 TIRS & macro Sentinel-5P).
- **Screen Capture & Video:** **OBS Studio** (60 fps 1080p QGIS 3D + PWA capture) + **DaVinci Resolve / CapCut** (human narration + burnt-in English subtitles).

---

## 4. Step-by-Step Implementation Guide (4-Day Build Blueprint)

### Step 1: Repository & Local Infra Setup (Tue Dec 1, Hours 0–3)
1. Initialize monorepo layout inside `c:\Users\amrta\Downloads\GIW`:
   ```text
   GIW/
   ├── apps/web/               # Manual CS Dev A (React/Vite/MapLibre 3D PWA)
   ├── services/api/           # Manual CS Dev B (FastAPI + PostGIS + GTFS-RT)
   ├── spatial/                # Biotech Lead + CS Lead (QGIS .qgz, scripts, clipped <25 MB .gpkg/.geojson)
   ├── analytics/              # BI Lead (Radar KPI schemas, EGP unit-economics model, legal/video docs)
   ├── sql/                    # CS Lead (001_schema.sql, 002_views_geoai.sql, seed_flight_recorder.sql)
   ├── docs/                   # Shared contracts (openapi.yaml, plans, runbook, compliance)
   ├── data_raw/               # GITIGNORED! 3.1 GB GBA shapefiles & raw GeoTIFFs (Drive/USB only)
   ├── docker-compose.yml      # Local PostGIS 16-3.4 + FastAPI + Web dev/audit mirror
   └── .gitignore
   ```
2. Start local PostGIS via `docker-compose.yml` (`postgis/postgis:16-3.4`, exposing `5432` locally—never on `Jarvis-Cloud`).

### Step 2: Apply PostgreSQL/PostGIS Schema (`sql/001_schema.sql`)
Create core tables with metric `EPSG:32636` indexing and PDPL 151/2020 retention hygiene:
- `road_edges (id, osm_way_id, name_ar, name_en, geom GEOMETRY(LineString, 4326), geom_utm GEOMETRY(LineString, 32636))` — GIST indexed.
- `walkway_edges (id, u, v, length_m, shadow_frac REAL, lst_c REAL, cost_shortest REAL, cost_coolwalk REAL, geom GEOMETRY(LineString, 4326))`.
- `telemetry_raw (id, session_hash TEXT, fleet_type TEXT, crowding SMALLINT, lat DOUBLE PRECISION, lon DOUBLE PRECISION, accuracy_m REAL, speed_mps REAL, recorded_at TIMESTAMPTZ, geom GEOMETRY(Point, 4326))` — filtered on ingest (`accuracy_m <= 30`, `speed_mps <= 33.33`), auto-purged/anonymized after short PDPL retention window.
- `telemetry_snapped (id, session_hash TEXT, road_edge_id BIGINT, crowding SMALLINT, speed_kmh REAL, recorded_at TIMESTAMPTZ, geom_utm GEOMETRY(Point, 32636))` — populated using `ST_ClosestPoint(road.geom, raw.geom)`.
- `discovered_stops (cluster_id INT, centroid_4326 GEOMETRY(Point, 4326), point_count INT, avg_dwell_s REAL, avg_lst_c REAL, avg_shadow_frac REAL, vol_400m DOUBLE PRECISION)`.
- `zone_buildings (id, height_m REAL, area_m2 DOUBLE PRECISION, volume_m3 DOUBLE PRECISION, post_2019_flag BOOLEAN, geom GEOMETRY(MultiPolygon, 4326))` — clipped Zone A buildings for MapLibre `fill-extrusion` and 400 m demand queries.

### Step 3: GeoAI & QGIS 3D / UMEP Spatial Pipeline (`spatial/`)
1. **Clip 3.1 GB GlobalBuildingAtlas:** Extract `1.shp`, `2.shp`, `Borders.shp` (with `.shx/.dbf/.prj/.cpg`) into gitignored `data_raw/`. Define Zone A polygon (`~6 km x 6 km` covering GUC, South/North Teseen, Point 90 Monorail). Save a CRS-tagged Zone A boundary (`spatial/zone_a.geojson` in `EPSG:4326`) and run `ogr2ogr -clipsrc spatial/zone_a.geojson -t_srs EPSG:32636` on `2.shp` and `1.shp` (never pass raw WGS84 coordinates to `-clipsrc` on `EPSG:3857` shapefiles without a CRS-tagged clip geometry or `-spat` + `-spat_srs EPSG:4326`), merge into `spatial/outputs/zone_a_buildings_32636.gpkg`, and export simplified WGS84 GeoJSON (`<15 MB`) for MapLibre 3D.
2. **Compute 400 m Volume & Check Post-2019 Gaps:** In QGIS Field Calculator (`EPSG:32636`), calculate `volume_m3 = $area * "height"`, aggregate sums inside 400 m stop buffers, and visually flag post-2019 buildings against current imagery (documenting the 5.5 m GBA RMSE).
3. **Microclimate Layers:** Run **QGIS UMEP Shadow Generator** for Cairo peak afternoon sun (July, 14:00) over clipped Zone A buildings (Cut Gate 1 fallback: static directional afternoon shadow). Sample **Landsat 8/9 TIRS** (100 m native LST) onto stop buffers & walkway edges. Export one **Sentinel-5P TROPOMI NO₂** regional raster strictly for the macro Greater Cairo slide/view.
4. **Cool-Walk Graph Export:** In Python (`osmnx` + `geopandas` + `networkx`), attach `shadow_frac` and `lst_c` to Zone A pedestrian edges, compute `cost_coolwalk = length_m * (1 + 2.0 * (1 - shadow_frac))`, and load into `walkway_edges` (plus export pre-computed GeoJSON fallback pairs for Cut Gate 2).
5. **QGIS 3D Flythrough:** Use **OpenStreetMap XYZ** basemap (ODbL-clean), extrude buildings by `height` (`0` base; test `20 m` fixed extrusion first if walls appear flat), overlay speed-bottleneck lines, extruded DBSCAN stop pillars, and UMEP shadow rasters, and record 60 fps clips in OBS Studio.

### Step 4: FastAPI Backend & GTFS-RT (`services/api/`)
Implement the Day-1 frozen endpoints:
- `POST /api/v1/telemetry`: Accepts single or batched offline-queued fixes; validates `accuracy_m <= 30` and `speed_mps <= 33.33`; snaps to `road_edges` via `ST_ClosestPoint`; inserts into `telemetry_raw` & `telemetry_snapped`.
- `GET /api/v1/vehicles/live`: Returns latest vehicle positions, snapped bearing, `crowding` (`0=Seats, 1=Few, 2=Full`), and ETA to Point 90 Monorail / GUC (or streams `flight_recorder_frames` table when `mode=replay`).
- `GET /api/v1/gtfs-rt`: Returns GTFS-Realtime-compliant JSON (`header` + `entity[].vehicle` with `position`, `occupancy_status`, `timestamp`) for Esri/B2G interoperability.
- `GET /api/v1/routes/coolwalk?orig_lat=...&orig_lon=...&dest_lat=...&dest_lon=...&alpha=2.0`: Runs NetworkX Dijkstra for both `cost_shortest` and `cost_coolwalk`, returning dual GeoJSON LineStrings, distance delta (m), walk time, mean `shadow_frac`, shade gain (%), and Arabic geofenced `fare_egp` estimate.
- `GET /api/v1/radar/summary`: Returns hex-binned anonymized speeds, `ST_ClusterDBSCAN` informal stop clusters, 400 m building volumes, and ranked shelter-siting priorities for the BI Radar UI.

### Step 5: Mobile-First PWA + MapLibre 3D (`apps/web/`)
1. Configure **MapLibre GL JS** with OSM raster tiles (`ODbL`) + Zone A `fill-extrusion` 3D building layer (`fill-extrusion-height: ['get', 'height_m']`).
2. Build 3 clean mobile/desktop tabs: **Commuter** (live buses + crowding + Cool-Walk vs Shortest toggle + Arabic fare card), **Driver** (Arabic PDPL consent modal + 1-tap "Start Shift" + `IndexedDB` queue + oversized `Seats/Few/Full` buttons), and **3D Radar** (BI KPI cards, hex-bin bottlenecks, shelter priority table, Extension B Monorail–Midar–GIU overlay).
3. Wire a persistent header pill toggling **`LIVE GPS`** $\leftrightarrow$ **`FLIGHT RECORDER REPLAY`** so the Dec 5 outdoor demo uses live GPS while the Dec 16 stage demo survives any Wi-Fi drop.

### Step 6: Flight-Recorder & Dec 6–16 Finals Hardening
- Freeze real Dec 2–3 Teseen GPS loops into `sql/seed_flight_recorder.sql`.
- During Dec 6–15, add the `09:00 / 13:00 / 16:00` UMEP shadow time slider, the **Midar Mostakbal City / GIU Extension B** scenario pack, and a single-command offline Docker Compose + local OSM tile cache bundle for the GUC auditorium.
