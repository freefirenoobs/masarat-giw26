# Masarat (`masarat.app`) — Engineering Progress, Data Provenance & Changelog

**Competition:** GIW 2026 Geospatial Innovation Hackathon (GUC / GIU — Track 1: *Improving Urban Mobility in Greater Cairo*)  
**Last Updated:** Wed, Dec 2, 2026 (22:15 EET)  
**Live Production URLs:**
- **Web App (Mobile PWA + Desktop 2D/3D):** https://masarat.app
- **FastAPI Backend + Swagger OpenAPI Docs:** https://masarat-api.masarat.app/docs
- **Health & Dataset Telemetry:** https://masarat-api.masarat.app/api/v1/health
- **GitHub Monorepo:** https://github.com/freefirenoobs/masarat-giw26 (`main`)

---

## 1. Completed Milestones (Role 1 Foundation + Live Greater Cairo 3D Platform)

### A. Infrastructure, Cloud & Team Ops
- **Unified Brand & Architecture Locked:** Single **`Masarat`** web app (`https://masarat.app`) with an instant in-app **`3D View / 2D Map`** toggle and **PWA Standalone Mobile App** support (`manifest.webmanifest`, `100dvh` full-screen edge-to-edge mobile layout — Add to Home Screen on Android/iOS opens full-screen without browser chrome).
- **Backend Architecture Decision Locked:** Keeping **Python FastAPI + PostGIS** (industry standard for Esri, QGIS, GDAL, DuckDB, and GeoAI; `9/9` automated `pytest` tests passing).
- **Always-On Cloud Deployment:**
  - `RemoteDesktop-VM` (`74.162.156.101`, Azure VNet `10.0.1.4`): runs `masarat-postgis` (`postgis/postgis:16-3.4`, port `5432`, all 5 schema tables from `sql/001_schema.sql`), `masarat-api.service` (port `8090`), and `masarat-web.service` (port `3080`).
  - `Jarvis-Cloud` (`40.123.205.68`, Azure VNet `10.0.0.4`): runs Cloudflare Tunnel routing `https://masarat.app` → `10.0.1.4:3080`, `https://masarat-api.masarat.app` → `10.0.1.4:8090`, and strictly path-restricted `https://colab-bridge.masarat.app/colab-bridge/{register,disconnect,status}` (`/v1/chat/completions` returns `404` publicly).
- **Discord AI Assistant (`Jarvis` / `hermes-gateway`):**
  - Connected to Google Colab Pro NVIDIA L4 (`qwen3-coder:30b`, `65,536` ctx) with automatic OpenRouter failover (`deepseek/deepseek-v4.1-flash`).
  - Custom single-thread Discord adapter active: `@Jarvis` mentions in `#general` react `🧵` and route cleanly into **`Jarvis - Masarat Team Chat`** (no channel spam, no duplicate threads).
  - Synced full project KB, live URLs, Hermes commands, and team task tracker into Jarvis's `SOUL.md` and `GIW26_PROJECT_TRACKER.md`.

---

### B. Geospatial Data Sources & Provenance (Transparent for GIW 2026 Judges)

| Dataset | Coverage | Record Count | Exact Source & Provenance | Where Served |
| :--- | :--- | ---: | :--- | :--- |
| **Greater Cairo 3D Buildings** | Greater Cairo (`30.88–31.76°E`, `29.82–30.22°N`: 6th of October & Giza → Downtown/Nile → New Cairo/GUC/Teseen/Monorail → GIU/NAC) | **1,320,838** | **Overture Maps `release/2026-11-18.0`**: **789,792** Microsoft (Bing) ML Buildings + **427,657** Google Open Buildings + **103,389** OpenStreetMap buildings. Explicit heights/floors where tagged + Cairo district/footprint urban-morphology height estimation. | `52.67 MB` MBTiles (`Z13–Z15`) via `GET /api/v1/tiles/buildings/{z}/{x}/{y}.pbf` (60 FPS WebGL) |
| **East Cairo Corridor 3D Shadow Buildings** | Pilot Zone A (GUC ↔ Arabella ↔ South/North Teseen ↔ Downtown Katameya ↔ Point 90 Monorail ↔ Concord Plaza) | **1,800** | Top 1,800 real Overture buildings (`height >= 9m`, `area >= 140 m²`) extracted by `spatial/scripts/build_greater_cairo_3d.py` | `spatial/outputs/zone_a_buildings.geojson` (`685 KB`, committed in Git) — powers real-time `solar_engine.py` |
| **Greater Cairo Transit Stations** | Greater Cairo (Metro Lines 1/2/3, East Nile Monorail, LRT/Rail, Bus/Microbus Hubs, Rabbit E-Scooter Zones) | **217** (deduped) | **220** stations queried from **OpenStreetMap Overpass API** (`railway=station`, `station=subway`, `station=monorail`, `amenity=bus_station`) merged & deduped (90m) with **9** verified East Cairo pilot hubs (`seed_east_cairo.json`). | `spatial/outputs/cairo_transit_pois.json` (`97 KB`, committed in Git) |
| **Drinking Water Fountains & Sabils** | Greater Cairo & East Cairo Pilot Corridor | **130** (deduped) | **139** public water points queried from **OpenStreetMap Overpass API** (`amenity=drinking_water` — mapped mosque *sabils*, park coolers, public taps) merged & deduped (50m) with **5** verified East Cairo pilot points (`GUC Gate B`, `Al-Rahma Mosque Sabil`, `Arabella Plaza`, `Point 90 Mall`, `Concord Plaza`). *Note: Sparse OSM coverage in newer New Cairo compounds directly demonstrates the need for Masarat's B2G Water Station Siting engine & future community crowdsourcing.* | `spatial/outputs/cairo_transit_pois.json` + `seed_east_cairo.json` |
| **Shaded Car Parking & Park-and-Ride Bays** | Pilot Zone A (GUC, Third District, South Teseen, Point 90 Monorail, Concord Plaza, Tech Park) | **6** | Curated East Cairo pilot lots with capacity, hourly EGP, and 3D building shadow window simulation (`From -> To` hour). | `spatial/outputs/seed_east_cairo.json` |
| **Basemaps** | Global / Greater Cairo | 3 modes | **OpenFreeMap Fiord** (Dark 3D vector), **OpenFreeMap Liberty** (Street 3D vector), and **Esri World Imagery** (Satellite + 3D extruded buildings). | Client-side MapLibre GL JS |

---

### C. Backend API Capabilities (`services/api/`)
- **`GET /api/v1/health`** — Live service status, building/transit/water/parking counts, and Greater Cairo 3D MBTiles stats.
- **`GET /api/v1/tiles/buildings/{z}/{x}/{y}.pbf`** — Sub-millisecond SQLite MBTiles Mapbox Vector Tile server (gzipped MVT, Cloudflare cacheable).
- **`GET /api/v1/geocode/search?q=...`** — Google Maps-style Greater Cairo search (English & Arabic): instant local landmark gazetteer + all 217 transit stations + live Photon OSM autocomplete bounded to Greater Cairo.
- **`GET /api/v1/geocode/reverse?lon=...&lat=...`** — Reverse geocoder turning GPS / map-tap coordinates into readable Cairo street/landmark names.
- **`GET /api/v1/nearby?lon=...&lat=...&kind=transit|water|parking`** — Returns ranked nearest Greater Cairo transit stations, drinking water fountains, or shaded parking bays with exact distance in meters.
- **`GET /api/v1/map/layers?hour=...&include_buildings=...`** — Dynamic 3D building sun-shadow polygons (`solar_engine.py`, fast bbox pre-filter `<2 ms`), presets, transit stops, water POIs, and parking bays.
- **`POST /api/v1/route/plan`** — Real OpenStreetMap road-following routing (`FOSSGIS OSRM` `foot`, `bike`, and `car` graphs + in-memory cache — **zero straight lines over buildings**), scoring real street alternatives for:
  - **Shaded Cool-Walk** (3D building shadow coverage + UTCI sun vs. shade Feels-Like °C)
  - **Clean-Air & Runner Mode** (workout goal presets: `easy_jog`, `tempo`, `intervals`, `cool_recovery`; `Max 3D Shade` & `Avoid Exhaust` toggles; pace min/km & hydration ml plan)
  - **Smart Mode Advisor** (ranked comparison of **Shaded Walk**, **E-Bike**, **E-Scooter / Rabbit**, **Run**, **Metro / Monorail / Bus**, and **Car / Shaded Park & Ride** with a logical `BEST` recommendation)
- **`GET /api/v1/parking/shaded`** — Evaluates parking bays every 30 min across any `From -> To` hour window for % shade coverage and cabin heat reduction (°C).
- **`GET /api/v1/siting/recommendations`** — B2B / B2G hotspot scoring for E-Scooter hubs (Rabbit Mobility / Cairo Bike), Shaded Transit Shelters (NUCA / Midar / GUC), and Water Stations.

---

### D. Frontend Mobile-First App & UX (`apps/web/`)
- **Mobile-First PWA Experience (`<= 860px`):**
  - Full-screen (`100dvh`) edge-to-edge interactive 3D map with safe-area support and standalone PWA manifest (`Add to Home Screen`).
  - Floating Google Maps-style top `From → To` search pill opening a clean full-screen Cairo location picker modal (`✕` clear buttons, `📍 GPS`, `Map` pin pick, `⇅ Swap`, popular Cairo landmarks, EN/AR autocomplete).
  - Horizontal quick-action strip: **`🚆 Nearest Transit`**, **`💧 Nearest Water`**, **`🅿️ Shaded Park`**, **`🏃 Runner`**, and 5 Greater Cairo landmark fly-to chips (`GUC Campus`, `Teseen & Point 90`, `Downtown & Nile`, `Giza & Pyramids`, `GIU / NAC`).
  - Thumb-reachable floating right-side buttons (`3D/2D`, basemap cycler `🌙/🗺️/🛰️`, `📍 GPS`).
  - Touch-draggable 3-snap bottom sheet (`Peek` ↔ `Half` ↔ `Full`) with live trip headline and scrollable Smart Mode Advisor cards visible right in Peek mode.
- **Interactive Popups & Navigation Everywhere:**
  - Tapping any Transit Station, Water Fountain, Shaded Parking Bay, or B2B Siting Hotspot on the map opens a popup with EN/AR details and a working **`🧭 Route Here`** button.
  - Tapping any Shaded Parking card or B2B Siting card flies the 3D camera directly to that spot, with 1-tap navigation to shaded parking bays and nearest drinking fountains.

---

## 2. Remaining Team Tasks (Before Feature Freeze Thu Dec 3 20:00 & Submission Sat Dec 5)

- **Role 1 (Amr — CS Lead):** Invite remaining 3 teammates' GitHub handles to `freefirenoobs/masarat-giw26`, review/merge PRs, and lock Feature Freeze on Thu Dec 3 20:00.
- **Role 2 (Frontend — `apps/web/`):** Add **Arabic/English (`AR/EN`) UI language toggle** and a **Flight-Recorder Offline Demo toggle** (cached fallback payloads for the Dec 16 GUC auditorium pitch).
- **Role 3 (Backend — `services/api/`):** Wire true **Cairo Metro Line 1/2/3 & East Nile Monorail station-to-station rail graphs & transfer schedules**, PostGIS `ST_ClusterDBSCAN` informal microbus stop discovery endpoint, live **Open-Meteo Cairo weather + CAMS** baseline in `health_climate.py`, and expand shaded parking lots across Cairo Metro/Monorail Park & Ride hubs.
- **Role 4 (BI Lead & Video Director — `analytics/`):** Lock B2B EGP ROI/pricing & PDPL 151/2020 / CC BY-NC clean-room slides, finalize 780–850 word qualifying video script, shoot ≥45s real New Cairo / GUC / Monorail B-roll, film all 5 members on camera Fri Dec 4 (zero AI voices/avatars, zero drones), burn English subtitles, and upload Sat Dec 5 ≥4h early.
- **Role 5 (Biotech + GIS Lead — `spatial/`):** Produce the **60 fps QGIS 3D corridor flythrough** (GlobalBuildingAtlas + Landsat 8/9 TIRS + macro Sentinel-5P) and sign off on UTCI / ACSM METs / Clean-Air citations.
