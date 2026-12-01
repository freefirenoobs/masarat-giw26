# GIW 2026 Track 1 — Masarat Execution Plan & Infra Runbook

> **Fresh-Start Blueprint (5-Day Qualifying Sprint + Live Finals)**  
> **Track:** GIW 2026 Track 1 — *Improving Urban Mobility in Greater Cairo* (Area A: Multimodal Transportation + Area C: Smart Navigation & Accessibility)  
> **Team:** 5-Person Multidisciplinary Squad (`CS Lead [Hermes+Antigravity]`, `Manual CS Dev A`, `Manual CS Dev B`, `BI Lead`, `Biotech Lead [Claude AI]`)  
> **Kickoff:** Monday, Nov 30, 2026 | **Qualifying Video Cutoff:** Saturday, Dec 5, 2026 ($\le$ 6:00) | **Live Finals:** Wednesday, Dec 16, 2026 (GUC, H Building)

---

## Document Index

| Document | Scope | Primary Audience |
|---|---|---|
| [`./TEAM_ANNOUNCEMENT_AND_ROLES.md`](./TEAM_ANNOUNCEMENT_AND_ROLES.md) | **Kickoff Brief & 5 Role Cards:** Copy-paste WhatsApp/Discord announcement for the unified **Masarat** product (3D Shade Routing, UTCI Feels-Like °C, Calories/CO₂, Water Fountains, Clean-Air Runner Mode, Shaded Car Parking, Multimodal Transit + B2B E-Scooter/Shelter Siting) + individual role briefs. | All 5 Members (Send Tonight) |
| [`./docs/01_PROBLEM_PRODUCT_TECH_STACK.md`](./docs/01_PROBLEM_PRODUCT_TECH_STACK.md) | **R1 — Problem, Product & Fresh-Start Stack:** Track 1 (Areas A+B+C) definition, Dual-Tier East Cairo Corridor, Solved vs. Out-of-Scope table, core user flows, geospatial analytics, 6 technical/legal traps & fixes, stack evaluation, and 4-day build guide. | All Members (esp. CS Lead, Manual CS A/B, Biotech Lead) |
| [`./docs/02_TEAM_WORKFLOW_DATA_SHARING.md`](./docs/02_TEAM_WORKFLOW_DATA_SHARING.md) | **R2 — Team Workflow, Git & Video Plan:** 5-person exclusive role charter, Day 1–5 & Dec 6–16 daily schedule, Red-Line Cut Gates, monorepo ownership, Day-1 Contract Freeze (`openapi.yaml`, `001_schema.sql`, GeoJSON schema), 3.1 GB GlobalBuildingAtlas Drive/USB vs. Git protocol, and $\le$ 5m45s human-authentic video blueprint. | All Members (esp. BI Lead / Video Director, CS Lead) |
| [`./docs/03_INFRA_COLAB_DISCORD_RUNBOOK.md`](./docs/03_INFRA_COLAB_DISCORD_RUNBOOK.md) | **R3 — Server, Colab Bridge & Discord Runbook:** Copy-paste-ready read-only preflight, reversible `/home/azureuser/.hermes/` backup (`UID 10000:10000`), old hackathon cleanup, Discord `hermes-gateway` onboarding, `jarvis.masarat.app` HTTP 525 diagnosis/fix, standalone path-restricted `/colab-bridge/*` endpoint, `Jarvis_Agent_Colab_Pro_GPU_Engine.ipynb` 5-line update (4 required + 1 conditional token check), and E2E GPU fallback test. | CS Lead `[Hermes+Antigravity]` |
| [`./docs/04_RUBRIC_AND_COMPLIANCE_CHECKLIST.md`](./docs/04_RUBRIC_AND_COMPLIANCE_CHECKLIST.md) | **Audit — Rubric & Legal Compliance Matrix:** Verification scorecard mapping every feature and doc section to GIW 2026 weights (30/25/25/20), 6 Proposal Hallmarks, PDPL Law 151/2020, Law 87/2018 & LTRA Law 73/2019, Drone Law 216/2017, and GBA CC BY-NC 4.0 vs. clean-room commercial stack. | BI Lead, CS Lead, All Members (Pre-Submit Gate) |

---

## Executive Summary (Fresh Start from Zero Code)

**Masarat** is East Cairo's **Multimodal Feeder, Shaded Cool-Walk Last-Mile, and B2B/B2G Urban Mobility Digital Twin**. In late 2026, formal buses and minibuses cover only **33.54%** of New Cairo's road network (leaving **66.46%** dependent on unmapped informal microbuses carrying $\ge$ 30% of Cairo work trips), while the newly opened 56.5 km **East Nile Monorail** (Phase 1 opened May 6, 2026; fares EGP 20–80) has been observed carrying just **30–50 riders per peak train** due to a broken first/last-mile feeder and extreme summer walking heat.

Starting from an empty repository in `c:\Users\amrta\Downloads\GIW` with 5 working days before the Saturday, Dec 5 video deadline, this plan:
1. **Focuses on a Dual-Tier East Cairo Corridor:**
   - **Pilot Zone A (~6 km $\times$ 6 km, Full 3D & Live GPS):** GUC (Fifth Settlement) $\leftrightarrow$ South & North Teseen $\leftrightarrow$ Point 90 Monorail Station.
   - **Corridor Extension B (2D Strategic Spine):** East Nile Monorail corridor linking Zone A to Gold Sponsor **Midar's Mostakbal City** and **GIU (New Administrative Capital)** ~35 km east.
2. **Recommends a Clean-Room Fresh-Start Stack Over Legacy Flutter + n8n:** Replaces legacy Android-only Flutter + n8n assumptions with a **Mobile-First PWA (React/TypeScript + Vite + Tailwind + MapLibre GL JS 3D) + Python FastAPI + PostgreSQL/PostGIS + QGIS 3D / UMEP**. Every teammate's phone (Android or iOS) collects live GPS over HTTPS with zero APK/Gradle friction, 3D extruded buildings render natively inside the live web demo, and Python handles both GeoAI (`ST_ClosestPoint`, `ST_ClusterDBSCAN`, Cool-Walk Dijkstra) and GTFS-RT JSON export cleanly.
3. **Fixes Six Critical Technical, Behavioral & Legal Traps Upfront:** Corrects the **38.3$\times$ Sentinel-5P pixel mismatch** ($19.25\text{ km}^2$ TROPOMI pixel vs. $0.503\text{ km}^2$ 400 m stop buffer) by pairing macro Sentinel-5P with block-scale **Landsat 8/9 TIRS (100 m)** + **QGIS UMEP Shadow Generator** + **GPS diesel idle-time hotspots**; discloses GlobalBuildingAtlas's **5.5 m height RMSE, ~2019 vintage, and CC BY-NC 4.0 restriction** via a clean-room commercial stack (**WorldPop R2025A CC BY 4.0**, **Copernicus GHSL CC BY 4.0**, **OSM ODbL**, **client BIM/LiDAR**); and engineers **PDPL Law 151/2020**, **Law 87/2018 & LTRA 73/2019**, **Drone Law 216/2017**, and **Flight-Recorder Replay Mode** compliance directly into the architecture.

---

## Key Deadlines & Cut Gates

| Milestone / Gate | Date & Time (Cairo / EET) | Mandatory Exit Criteria |
|---|---|---|
| **Kickoff & Contract Freeze** | **Mon Nov 30 – Tue Dec 1 (12:00)** | Lock `docs/openapi.yaml`, `sql/001_schema.sql`, GeoJSON property schema; 3.1 GB GBA ZIP distributed via Drive/USB (`data_raw/` gitignored). |
| **Cut Gate 1: Field Data & GIS Lock** | **Wed Dec 2, 22:00** | (1) Clipped Zone A `.gpkg` (`EPSG:32636`) extruding smoothly in QGIS 3D; (2) $\ge$ 2 real smartphone GPS loops (GUC–Teseen–Point 90) in PostGIS; (3) $\ge$ 45 s real New Cairo microbus/Monorail phone B-roll. *Fallback:* cut animated multi-hour UMEP shadows if plugin fails; use static afternoon shadow + Landsat TIRS. |
| **Cut Gate 2: Hard Feature Freeze** | **Thu Dec 3, 20:00** | Zero new UI screens, SQL tables, or QGIS styles after 20:00. Flight-Recorder Replay Mode verified offline. *Fallback:* display pre-computed Shortest vs. Cool-Walk GeoJSON layers if live router lags. |
| **Filming & Rough Cut** | **Fri Dec 4** | All 5 members film human on-camera explanations, outdoor phone demo on Teseen, and 60 fps OBS QGIS 3D flythrough; assemble $\le$ 5m45s cut. |
| **Qualifying Video Submission** | **Sat Dec 5 (Upload $\ge$ 4h early)** | Final $\le$ 5m45s MP4 (strictly $\le$ 6:00 per `FINAL GIW26` PDF), English subtitles burnt in, audio leveled, submitted $\ge$ 4 hours before cutoff. |
| **Live Finals Hardening** | **Sun Dec 6 – Tue Dec 15** | Multi-time-of-day Cool-Walk slider (09:00/13:00/16:00), Midar/GIU Extension B scenario pack, Docker offline auditorium fail-safe bundle, Q&A rehearsals. |
| **GIW 2026 Live Finals** | **Wed Dec 16, 2026** | Live pitch & interactive demo on *GeoAI & Location Intelligence Day* at GUC Main Conference Hall (H Building). |

---

## GIW 2026 Evaluation Rubric Coverage

Per `FINAL GIW26 Geospatial Innovation Hackathon Guidelines.pdf` (p. 2), submissions are scored across four weighted criteria (and six proposal hallmarks):

| Criterion | Weight | How Masarat Scores Maximum Points |
|---|---|---|
| **Technical & Spatial Precision** | **30%** | Clipped `EPSG:32636` 3D volume (`$area * height` in 400 m buffers), `ST_ClosestPoint` OSM road-snapping, `ST_ClusterDBSCAN` informal stop discovery, Cool-Walk cost $L \cdot (1 + \alpha(1 - S))$ using UMEP shadows + Landsat 8/9 TIRS (100 m) + macro Sentinel-5P, GTFS-RT JSON export, candid 5.5 m GBA RMSE & ~2019 audit. |
| **Design & Experience** | **25%** | Zero-install Mobile-First PWA with live **MapLibre GL JS 3D** buildings, oversized 3-state crowding badge (`Seats / Few / Full`), Arabic geofenced fare lookup, Shortest vs. Cool-Walk route toggle, Flight-Recorder Replay Mode, and 60 fps QGIS 3D flythrough. |
| **Business & Operational Feasibility** | **25%** | B2B-first captive fleet anchor (GUC, GIU, Midar shuttles at EGP 1,200/bus/mo) avoiding *WhereIsMyTransport*'s pure-B2G trap; hard EGP 20.50/L diesel ROI (EGP 1,675–2,513/mo savings); ~EGP 13/veh cloud cost; EGP 150k/mo B2G/Developer Radar; PDPL 151/2020, Law 87/2018 & clean-room CC BY 4.0 compliance. |
| **Interdisciplinary Integration** | **20%** | Visible, non-overlapping contributions from CS (PWA, FastAPI/PostGIS, GeoAI), Business Informatics (KPI Radar, EGP unit economics, legal/licensing matrix, Video Director), and Biotechnology (thermal heat-stress physiology, UMEP/Landsat/Sentinel-5P BioRoute modeling, field ground-truthing). |

---

## 5-Person Quick-Start Table

| Role Identifier | Faculty / Tooling | Exclusive Ownership | Day 1 First 3 Actions (Tue Dec 1) |
|---|---|---|---|
| **`CS Lead [Hermes+Antigravity]`** | CS (AI-Assisted + Hermes Discord/Colab) | Architecture, `sql/001_schema.sql`, `docs/openapi.yaml`, GeoAI/Cool-Walk Python engine, Git PR merges, `Jarvis-Cloud` / Colab bridge (`03_INFRA...`) | 1. Run read-only `Jarvis-Cloud` preflight & fix Discord/Colab bridge.<br>2. Push monorepo scaffold, `.gitignore`, and Day-1 frozen SQL/OpenAPI contracts.<br>3. Set up shared PostGIS instance & Colab GPU endpoint. |
| **`Manual CS Dev A`** | CS (Manual Implementation) | `apps/web/` — Mobile-first React/Vite PWA, MapLibre GL JS 3D, Driver & Commuter modes, `IndexedDB` offline queue, B2G Radar UI, Flight-Recorder Replay | 1. Initialize `apps/web` (Vite + React + TS + Tailwind + MapLibre GL JS).<br>2. Build PDPL Arabic consent modal + Driver "Start Shift" GPS logger.<br>3. Wire mock GeoJSON matching frozen contract until backend goes live. |
| **`Manual CS Dev B`** | CS (Manual Implementation) | `services/api/` — FastAPI endpoints, PostGIS `ST_ClosestPoint` & `ST_ClusterDBSCAN` queries, `/gtfs-rt` feed, `/routes/coolwalk`, Flight-Recorder seed/replay | 1. Initialize `services/api` (FastAPI + `psycopg`/`asyncpg` + Pydantic).<br>2. Apply `sql/001_schema.sql` & build `POST /telemetry` with `<=30m` / `<=120 km/h` filter.<br>3. Implement `/vehicles/live`, `/gtfs-rt`, and `/radar/summary`. |
| **`BI Lead`** | Business Informatics | `analytics/` — B2B/B2G Radar KPI schema, EGP 20.50/L diesel & SaaS model, PDPL/Law 87/clean-room matrix, **Video Director** & Rubric QA | 1. Lock Radar KPI JSON fields with CS Lead & Dev A.<br>2. Finalize EGP 20.50/L unit economics & clean-room data governance sheet.<br>3. Draft 780–850 word ≤5m45s storyboard & schedule Wed field shoot. |
| **`Biotech Lead [Claude AI]`** | Biotechnology (Claude AI off-camera) | `spatial/` — Clip 3.1 GB GBA to Zone A `.gpkg` (`EPSG:32636`), 400 m `$area * height`, UMEP shadows + Landsat TIRS + macro S5P, ground-truthing | 1. Download 3.1 GB GBA ZIP to local `data_raw/` (never Git) & share via Drive/USB.<br>2. Clip `1.shp`/`2.shp` to Zone A (`~6x6 km`) `.gpkg` in `EPSG:32636` & verify 3D extrusion.<br>3. Map post-2019 gaps & inspect sun-exposed vs. shaded stops along Teseen. |

---

## Compute Allocation Summary

| Compute Tier | Specs / Role | Allowed Workloads | Forbidden Workloads |
|---|---|---|---|
| **`Jarvis-Cloud`** | `1 vCPU / 887 MiB RAM / 6 GiB swap` | 24/7 lightweight `hermes-gateway` (Telegram, Discord, `api_server:9120`), `jarvis-colab-bridge.service` (`:11434`), Caddy/Nginx TLS proxy. | **NEVER** run `swapoff`, QGIS, Docker/Vite/pip-compile builds, Chromium, parallel `hermes` CLI, unbounded `journalctl`, or start `gateway-planner`/`teacher`/`trainer`. |
| **`Colab Pro`** | L4 / A100 / T4 GPU | `Jarvis_Agent_Colab_Pro_GPU_Engine.ipynb` (Ollama `qwen3-coder:30b`/`qwen3:32b` + Cloudflare tunnel to `/colab-bridge/register`), optional heavy GeoPandas/UMEP batch jobs. | Do not store persistent canonical DB state on ephemeral Colab disk. |
| **`RemoteDesktop-VM`** | On-demand heavy Windows/Linux VM | Fallback heavy QGIS 3D / UMEP raster rendering or large builds if a teammate's laptop struggles. | **Keep deallocated when not actively needed** to preserve credits. |
| **Team Laptops & Phones** | Local dev machines + Android/iOS phones | Vite/React PWA dev, FastAPI + local PostGIS dev, clipped Zone A (`<25 MB`) QGIS 3D + OBS 60 fps recording, real outdoor GPS collection & street B-roll. | Never commit `data_raw/` (3.1 GB shapefiles / raw GeoTIFFs) to Git. |
