# 02 — 5-Person Team Workflow, Git/Data Sharing & Video Blueprint (R2)

**Team Size:** 5 Multidisciplinary Members  
**Sprint Window:** Mon Nov 30 (Kickoff) $\rightarrow$ Sat Dec 5 (Video Cutoff $\le$ 6:00) $\rightarrow$ Wed Dec 16 (Live Finals at GUC)

---

## 1. Role Charter & Exclusive Ownership Boundaries

To eliminate merge conflicts and waiting bottlenecks over a 5-day build, every member owns an isolated directory and clear upstream/downstream interfaces.

| Member Identifier | Profile & Tooling | Exclusive Write Ownership | Core Responsibilities (Build, Video & Finals) |
|---|---|---|---|
| **1. `CS Lead [Hermes+Antigravity]`** | CS Student using Hermes + Antigravity (AI off-camera) | `sql/`, `docs/openapi.yaml`, `spatial/scripts/coolwalk_graph.py`, `docker-compose.yml`, `infra/` | • Architecture, Day-1 Contract Freeze (`001_schema.sql`, `openapi.yaml`), `.gitignore`.<br>• GeoAI Python engine (`ST_ClusterDBSCAN` tuning, Cool-Walk NetworkX edge weights).<br>• PR integration, local Docker PostGIS, `Jarvis-Cloud` Discord/Colab bridge (`03_INFRA...`).<br>• Finals Q&A lead on Phase 2 scalability (FastAPI + Redis Streams + TimescaleDB). |
| **2. `Manual CS Dev A`** | CS Student (Manual Implementation) | `apps/web/` (React/TS/Vite/Tailwind + MapLibre GL JS 3D) | • Mobile-first PWA: Arabic PDPL 151/2020 consent modal, 1-tap "Start Shift" passive GPS, `IndexedDB` offline queue, oversized 3-state `Seats/Few/Full` crowding widget.<br>• Commuter UX: Live MapLibre 3D buildings (`fill-extrusion`), `Shortest` vs `Cool-Walk` toggle, Arabic geofenced fare lookup, **Flight-Recorder Replay Mode**.<br>• BI Radar tab UI + live outdoor phone demo on South Teseen. |
| **3. `Manual CS Dev B`** | CS Student (Manual Implementation) | `services/api/` (Python FastAPI + PostGIS + GTFS-RT) | • `POST /api/v1/telemetry` (`accuracy <= 30 m`, `speed <= 120 km/h` filter + `ST_ClosestPoint` snapping).<br>• `ST_ClusterDBSCAN` stop-discovery SQL job/view + `GET /api/v1/vehicles/live` + `GET /api/v1/gtfs-rt`.<br>• `GET /api/v1/routes/coolwalk` + `GET /api/v1/radar/summary` + automated Flight-Recorder DB seed/replay loader.<br>• Auditorium offline Docker mirror for Dec 16 Finals. |
| **4. `BI Lead`** | Business Informatics Student (Analytics, Business & Video Director) | `analytics/` (KPI specs, EGP financial workbook, legal/licensing docs, video storyboard) | • Bridges IS & business: defines B2B/B2G Radar KPI aggregations (demand vs. supply gap, shelter priority ranking, diesel savings readout).<br>• Owns pro-forma unit economics (**EGP 20.50/L** diesel ROI $\rightarrow$ EGP 1,675–2,513/mo saved; **1,200 EGP/bus/mo** B2B captive anchor; **~13 EGP/veh** cloud cost; **150k EGP/mo** Radar).<br>• Owns PDPL 151/2020, Law 87/2018 & GBA CC BY-NC clean-room matrix.<br>• **Video Director & Rubric QA**: 780–850 word script, field B-roll shoot, subtitle/audio QA, $\ge$ 4h early upload, delivers Cold Open & Commercial Pitch. |
| **5. `Biotech Lead [Claude AI]`** | Biotechnology Student with Claude AI subscription (AI off-camera) | `spatial/` (QGIS `.qgz`, `ogr2ogr` clipping scripts, UMEP/Landsat/S5P layers, ground-truth log) | • Downloads 3.1 GB GBA ZIP to local `data_raw/` (Drive/USB sync); clips `1.shp`/`2.shp` to Zone A `.gpkg` (`EPSG:32636`) + `<15 MB` WGS84 GeoJSON.<br>• Computes 400 m `$area * height`, runs **QGIS UMEP Shadow Generator + Landsat 8/9 TIRS (100 m) + macro Sentinel-5P** (assisted off-camera by Claude AI scripts).<br>• Translates heat-stress physiology into Cool-Walk UX & shelter metrics; leads **human ground-truthing** (post-2019 buildings, shaded vs. sun-baked stops); narrates 60 fps 3D flythrough. |

### Cross-Team Interface Matrix (Zero Wait States)
- `CS Lead` $\rightarrow$ All: Freezes `sql/001_schema.sql`, `docs/openapi.yaml`, and `spatial/schemas/zone_a_contracts.md` by **Tue Dec 1, 12:00**.
- `Biotech Lead` $\rightarrow$ `Manual CS Dev A`, `Manual CS Dev B`, `BI Lead`: Drops clipped `zone_a_buildings.geojson` (`<15 MB`), `walkway_edges.geojson`, and `discovered_stops_seed.geojson` into `spatial/outputs/` by **Wed Dec 2, 16:00** (before then, Dev A/B use Day-1 mock fixtures matching the frozen schema).
- `BI Lead` $\rightarrow$ `Manual CS Dev A/B`: Supplies exact KPI formulas (shelter priority score, diesel EGP savings per fleet) on **Tue Dec 1, 15:00**.
- `Manual CS Dev A + B` $\rightarrow$ `BI Lead`: Delivers verified field GPS tracks + live working PWA + Flight-Recorder mode by **Thu Dec 3, 20:00** so Friday is 100% filming.

---

## 2. Day-by-Day Execution Schedule (Nov 30 – Dec 16)

### Phase 1: 5-Day Qualifying Video Sprint (Mon Nov 30 – Sat Dec 5)

| Day | Morning / Afternoon (09:00 – 18:00) | Evening / Gate Check (18:00 – 23:00) |
|---|---|---|
| **Mon Nov 30** *(Tonight)* | Team alignment call (25 min): lock Track 1 Areas A+C, Dual-Tier Zone A + Extension B, PWA+FastAPI+PostGIS stack, and 5-person charter. | Register team officially; start downloading 3.1 GB GBA ZIP to `data_raw/`; `CS Lead` executes `03_INFRA` read-only preflight on `Jarvis-Cloud`. |
| **Tue Dec 1** *(Day 1: Contracts & Core Scaffolds)* | **09:00–12:00 Contract Freeze:** `CS Lead` pushes monorepo, `.gitignore`, `sql/001_schema.sql`, `docs/openapi.yaml`, and mock JSON fixtures.<br>**12:00–18:00:** `Dev A` builds PWA shell + MapLibre OSM 3D + Driver consent/shift UI; `Dev B` builds FastAPI + PostGIS `POST /telemetry` + `ST_ClosestPoint`; `Biotech` clips 3.1 GB GBA to Zone A `.gpkg` (`EPSG:32636`); `BI` locks Radar KPI formulas & EGP model. | **20:00 Sync:** Verify local PostGIS receives test GPS fix from a phone over an HTTPS tunnel (e.g., cloudflared quick tunnel or local TLS — mobile browsers block navigator.geolocation on plain HTTP LAN origins); verify Zone A `.gpkg` extrudes in QGIS 3D without crashing; verify Discord `hermes-gateway` & Colab bridge (per `03_INFRA`). |
| **Wed Dec 2** *(Day 2: Field GPS, B-Roll & GeoAI)* | **09:00–15:00 Field Collection:** `Dev A` + `Biotech` + `BI` ride/walk **2+ real loops** along GUC $\leftrightarrow$ South Teseen $\leftrightarrow$ Point 90 Monorail collecting live PWA GPS telemetry, flagging post-2019 buildings, and shooting **45+ s real New Cairo microbus/Monorail phone B-roll**.<br>**15:00–18:00:** `Dev B` runs `ST_ClusterDBSCAN` & builds `/gtfs-rt`, `/vehicles/live`, `/radar/summary`; `Biotech` computes 400 m `$area * height`, UMEP Shadow Generator + Landsat 8/9 TIRS + macro Sentinel-5P. | **RED-LINE CUT GATE 1 (22:00 Sharp):** Must hold (1) Zone A `.gpkg` extruding in QGIS 3D, (2) $\ge$ 2 real GPS loops in PostGIS, (3) $\ge$ 45 s Cairo B-roll.<br>*Fallback:* If UMEP plugin throws env errors by 20:00, cut animated multi-hour shadows immediately and use static afternoon directional shadow + Landsat TIRS. |
| **Thu Dec 3** *(Day 3: Integration, Replay & Polish)* | **09:00–17:00:** `CS Lead` + `Biotech` export `walkway_edges` with CoolWalk weights (`cost = L*(1+alpha*(1-S))`) into PostGIS; `Dev A` wires MapLibre 3D extrusion + Cool-Walk toggle + Arabic fare lookup + BI Radar KPI view; `Dev B` snapshots real Dec 2–3 tracks into **Flight-Recorder Replay Mode**; `Biotech` records 60 fps QGIS 3D flythroughs via OBS Studio. | **RED-LINE CUT GATE 2 (20:00 Sharp — HARD FEATURE FREEZE):** Zero new PWA screens, SQL tables, or QGIS styles after 20:00.<br>*Fallback:* If live dynamic Cool-Walk routing lags, serve pre-computed `Shortest` vs `Cool-Walk` GeoJSON overlays cleanly in both PWA & QGIS 3D. Run end-to-end Flight-Recorder dress rehearsal at 21:00. |
| **Fri Dec 4** *(Day 4: 100% Filming & Edit)* | **09:00–15:00:** Outdoor live phone demo shoot on South Teseen (Dev A); on-camera segments for all 5 members (no slideshows, zero AI voices/avatars); screen-record BI Radar & Cool-Walk comparison. | **15:00–23:00:** `BI Lead` (Video Director) assembles $\le$ 5m45s cut matching storyboard; team reviews factual accuracy (38.3$\times$ S5P, 5.5 m GBA RMSE, EGP 20.50/L, PDPL 151/2020). |
| **Sat Dec 5** *(Day 5: QA & Early Upload)* | **08:00–11:00:** Audio loudness leveling, burnt-in **English subtitles** (critical for German/Austrian judges), verify runtime strictly $\le$ **5:45** (under 6:00 limit), verify 1080p MP4 playback. | **UPLOAD $\ge$ 4 HOURS BEFORE DEADLINE:** Submit qualifying video & backup confirmation screenshot in Discord; freeze `v1.0-qualifying` Git tag. |

### Phase 2: Live Finals Hardening (Sun Dec 6 – Wed Dec 16)

| Window | Focus Area | Concrete Deliverables & Owners |
|---|---|---|
| **Dec 6 – Dec 8** | **Multi-Time Cool-Walk Slider** | `Biotech` + `CS Lead` pre-compute `09:00 / 13:00 / 16:00` UMEP shadow fractions; `Dev A` + `Dev B` add time-of-day slider & shade-gain delta readout in PWA. |
| **Dec 9 – Dec 11** | **Midar & GIU Extension B Pack** | `BI Lead` + `Biotech` + `Dev A` build dedicated Extension B interactive scenario (Point 90 Monorail $\rightarrow$ **Midar Mostakbal City** $\rightarrow$ **GIU NAC**) + GTFS-RT validator for Esri/Hexagon/Midar judges. |
| **Dec 12 – Dec 13** | **Auditorium Offline Fail-Safe** | `Dev B` + `CS Lead` package full local `docker-compose` + pre-cached Zone A OSM raster tiles + Flight-Recorder DB snapshot + backup 60 fps MP4s onto two laptops. |
| **Dec 14 – Dec 15** | **Technical & Business Q&A Drills** | Full 5-person stage rehearsals targeting: Prof. Sörgel/Gartner (38.3$\times$ S5P, 5.5 m GBA RMSE), Esri/Hexagon (GTFS-RT, FastAPI/Redis scale, CC BY 4.0 clean-room), Midar/Ministry (EGP 1,200/bus ROI, PDPL 151/2020). |
| **Wed Dec 16** | **GIW 2026 Live Finals (GUC H Bldg)** | Live pitch + interactive PWA / Flight-Recorder stage demo on *GeoAI & Location Intelligence Day*. |

---

## 3. Git Workflow, Contract Freeze & Large-Data Protocol

### 3.1 Git Branching & PR Rules
- **`main` is protected:** Direct pushes disabled after Day 1 scaffold; every merge uses a short-lived feature branch:
  - `feat/web-<topic>` (`Manual CS Dev A` — `apps/web/` only)
  - `feat/api-<topic>` (`Manual CS Dev B` — `services/api/` only)
  - `feat/spatial-<topic>` (`Biotech Lead` / `CS Lead` — `spatial/` only)
  - `feat/analytics-<topic>` (`BI Lead` — `analytics/` only)
  - `docs/<topic>` (`CS Lead` / `BI Lead` — `docs/`)
- **Fast Review Rule:** PRs stay under ~300 lines where possible; `CS Lead` merges within 30 minutes after verifying CI/lint + zero cross-directory edits.

### 3.2 Day-1 Contract Freeze (Tue Dec 1, 09:00–12:00)
Before writing feature code, `CS Lead` freezes three contract files in Git:
1. **`sql/001_schema.sql`**: Canonical PostGIS tables (`road_edges`, `walkway_edges`, `telemetry_raw`, `telemetry_snapped`, `discovered_stops`, `zone_buildings`, `flight_recorder_frames`).
2. **`docs/openapi.yaml`**: Exact JSON request/response schemas for `POST /api/v1/telemetry`, `GET /api/v1/vehicles/live`, `GET /api/v1/gtfs-rt`, `GET /api/v1/routes/coolwalk`, and `GET /api/v1/radar/summary`.
3. **`spatial/schemas/zone_a_contracts.md` (GeoJSON Property Schema)**:
   - Buildings (`zone_a_buildings.geojson`): `id`, `height_m` (float), `area_m2` (float), `volume_m3` (float), `post_2019_flag` (bool).
   - Discovered Stops / Buffers (`stops_400m.geojson`): `cluster_id` (int), `point_count` (int), `avg_dwell_s` (float), `vol_400m` (float), `shadow_frac` (float `0..1`), `lst_c` (float), `shelter_priority` (float `0..100`).
   - Walkways (`walkway_edges.geojson`): `edge_id`, `length_m`, `shadow_frac`, `lst_c`, `cost_shortest`, `cost_coolwalk`.
   - Fare Zones (`fare_zones.geojson`): `zone_id`, `name_ar`, `name_en`, `fare_egp` (int/range string).

### 3.3 `.gitignore` & 3.1 GB GlobalBuildingAtlas Sharing Protocol
**Strict Rule:** **NEVER** commit the 3.1 GB `CairoBuildings` shapefiles (`1.shp`, `2.shp`, `Borders.shp`) or raw Landsat/Sentinel GeoTIFFs to Git.

```gitignore
# Raw geospatial & 3.1 GB GlobalBuildingAtlas data (Drive/USB only)
data_raw/
*.shp
*.shx
*.dbf
*.prj
*.cpg
*.tif
*.tiff
*.zip
*.7z

# Environments, secrets & build artifacts
.env
.env.*
node_modules/
__pycache__/
*.pyc
.venv/
dist/
spatial/cache/
video_raw/
```

**How the 5-person team shares data cleanly:**
- **Raw 3.1 GB Source (`data_raw/`):** Downloaded once to shared **Google Drive** + copied via **USB-C SSD/flash drive** at campus onto `Biotech Lead`'s and `CS Lead`'s laptops (and `RemoteDesktop-VM` if needed).
- **Git-Tracked Spatial Outputs (`spatial/outputs/`):** Store **only** clipped Zone A (`~6 km x 6 km`) `.gpkg` / simplified `.geojson` files strictly **< 25 MB** total, plus the exact Python/`ogr2ogr` clipping scripts in `spatial/scripts/` so anyone can reproduce them identically.

---

## 4. $\le$ 5m45s Human-Authentic Qualifying Video Blueprint

### 4.1 Compliance with GIW 2026 Video Rules
Per `FINAL GIW26 Geospatial Innovation Hackathon Guidelines.pdf` (p. 1):
- Hard ceiling: **max 6:00** (*"avoid all the intros and get right to it"*). Target **5:35 – 5:45** for a 15-second safety margin.
- Anti-AI / Anti-Slideshow Rule: *"Your video should not simply be a slideshow presentation. Include team members real time explaining their ideas, maps, animations, simulations, app prototypes, real world footage, and other engaging visuals... We want to see your team's own thinking, creativity, and effort, not just AI-generated content."*
- **Strict Team Policy:**
  - **AI Strictly Off-Camera:** `Hermes+Antigravity` and `Claude AI` accelerate SQL/Python/scripts behind the scenes. **Zero** AI voiceovers, **zero** AI avatars, **zero** AI-generated Cairo street clips.
  - **100% Real Human Voices & Field Footage:** Every segment features real team members speaking clearly (780–850 total spoken words at ~140 wpm), real New Cairo phone B-roll (no drones per **Law 216/2017**), live outdoor PWA screen + phone footage, and 60 fps QGIS 3D OBS captures.
  - **Burnt-in English Subtitles:** Added across the entire video for crystal-clear comprehension by German/Austrian keynotes and sponsors.

### 4.2 Second-by-Second Storyboard (Target: 5 Minutes 45 Seconds)

| Timestamp | Segment & Visual Proof | Lead Speaker(s) | Primary Rubric Target |
|---|---|---|---|
| **0:00 – 0:45** *(45 s)* | **Cold Open (Real New Cairo B-Roll, Zero Title Intro):** Ground-level phone footage of crowded Teseen microbuses cutting to a near-empty East Nile Monorail train at Point 90. `BI Lead` on campus: *"66.46% of New Cairo lacks formal transit, microbuses carry over 30% of Cairo commutes, and East Nile Monorail trains run with 30–50 riders because nobody solved the shaded last-mile feeder."* | `BI Lead` | Impact + Creativity (No Slideshow) |
| **0:45 – 1:45** *(60 s)* | **Live Outdoor App Demo (South Teseen):** `Dev A` stands outdoors on Teseen holding a smartphone running the **Masarat PWA** over HTTPS: taps Arabic PDPL consent, starts passive GPS tracking snapped to OSM, flips 3-state crowding (`Seats/Few/Full`), checks Arabic geofenced fare, and toggles **Shortest vs. Cool-Walk Shaded Route** in live **MapLibre 3D** to Point 90 Monorail. | `Manual CS Dev A` + `Manual CS Dev B` (voiceover/cut) | **Design & Experience (25%)** + Working Proof |
| **1:45 – 3:25** *(100 s)* | **3D Geospatial & GeoAI Engine (60 fps QGIS 3D + PostGIS):** Glide over clipped `EPSG:32636` Zone A 3D blocks on OSM XYZ. `Biotech` + `CS Lead` show: (1) 400 m `$area * height` demand density & post-2019 ground-truth check, (2) PostGIS `ST_ClosestPoint` + `ST_ClusterDBSCAN` auto-discovering informal stops & bottlenecks, and (3) **Multi-Scale Rigor**—explaining why Sentinel-5P ($19.25\text{ km}^2$) stays macro while **UMEP 3D shadows + Landsat TIRS (100 m) + GPS idle proxy** power Cool-Walk $L(1+\alpha(1-S))$. | `Biotech Lead` + `CS Lead` | **Technical & Spatial Precision (30%)** |
| **3:25 – 4:40** *(75 s)* | **B2B/B2G 3D Radar, Clean-Room Legal & Unit Economics:** Live screen capture of BI Radar hex-bins & shelter priority table + Extension B (GUC $\leftrightarrow$ Monorail $\leftrightarrow$ **Midar Mostakbal City** $\leftrightarrow$ GIU). Explain GBA CC BY-NC 4.0 / 5.5 m RMSE disclosure vs. **WorldPop/GHSL CC BY 4.0** commercial stack, **PDPL 151/2020** anonymization, **EGP 20.50/L** diesel ROI (EGP 1,675–2,513/mo saved), and **B2B captive anchor** (1,200 EGP/bus/mo $\rightarrow$ ~13 EGP/veh cloud cost, avoiding *WhereIsMyTransport*'s pure-B2G trap). | `BI Lead` | **Business & Operational Feasibility (25%)** |
| **4:40 – 5:45** *(65 s)* | **5-Member Multidisciplinary Integration & Dec 16 Invite:** Tight 5-way split-screen showing how CS, BI, and Biotechnology fused into one live GTFS-RT + 3D Cool-Walk system—closing on the Dual-Tier East Cairo map and inviting judges to test the live PWA & Flight-Recorder on Dec 16. | All 5 Team Members | **Interdisciplinary Integration (20%)** |

### 4.3 Technical Recording & Upload Checklist
- [ ] **OBS Studio Capture:** 1920$\times$1080, 60 fps, MP4/MKV remux, crisp dark/light MapLibre & QGIS 3D contrast.
- [ ] **Audio Check:** Quiet room or lapel/phone mic close to mouth; normalize voice track to `-14 LUFS` so outdoor wind never masks speech.
- [ ] **Runtime Gate:** Confirm total exported duration $\le$ **05:45** (never 06:01).
- [ ] **Early Upload:** Upload finished MP4 **at least 4 hours before** Saturday Dec 5 deadline and verify playback in the submission portal.
