# GIW 2026 — Masarat: Team Announcement & 5-Person Role Briefs

---

## 1. Copy-Paste Message for the Team Group (WhatsApp / Discord)

> **GIW 2026 Hackathon — Final Locked Idea: Masarat (`https://masarat.app`)**
>
> Hey team! We are officially locked in for **GIW 2026 Track 1 (Improving Urban Mobility in Greater Cairo)** with **Masarat** (`masarat.app`) — Cairo's **Shade-Aware, Healthy & Multimodal Last-Mile Navigator** with an instant **2D Map / 3D View toggle**, **Shaded Car Parking Finder**, and **B2B Micro-Mobility Siting Engine**.
>
> **What Problem We Solve:**
> Moving around East Cairo / New Cairo (GUC ↔ North & South Teseen ↔ Point 90 East Nile Monorail ↔ Midar / GIU) is broken at the **first & last mile**: people avoid walking 400–1,500 m to transit stops in Cairo's sun/heat, don't know which streets have cleaner air vs. heavy exhaust, don't know where to park cars in the shade, and have no single map connecting walking, e-scooters (Rabbit / Cairo Bike zones), buses, microbus hubs, Metro, and the East Nile Monorail.
>
> **What Our App Does (Point A → Point B):**
> 1. **Smart Logical Multimodal Routing:** Never tells you to walk 15 km across cities!
>    - **≤ 2 km:** Direct Walk / Run / E-Scooter route.
>    - **2–25 km:** Shaded First-Mile Walk or E-Scooter → Nearest **Metro / East Nile Monorail / BRT / Bus / Microbus Hub** → Shaded Last-Mile Walk.
>    - **Unserved / Too Far / Extreme Heat:** Recommends **Taxi / Ride-Hail or Shaded Park & Ride** to the nearest rapid-transit station.
> 2. **3D Building-Shadow Routing & "Feels-Like" Heat Delta:** Uses the GIW 2026 3D GlobalBuildingAtlas building heights + live solar angles (`07:00–18:00` time slider) so you can toggle **Fastest** vs. **Shaded (Cool-Walk)** and see the exact **"Feels-Like" Radiant Thermal Stress (UTCI °C)** in building shade vs. direct sun (e.g., *31.4°C in shade vs. 39.2°C in sun — 7.8°C cooler*).
> 3. **Health, Calories, CO₂ Saved & Nearest Water Fountains:** Calculates **Calories burned** (ACSM METs formula for walking/running/e-scooter), **grams of CO₂ & EGP saved** vs. taking a car/taxi, and pinpoints the **nearest drinking-water / hydration & cooling stops** along the route.
> 4. **Clean-Air / Runner Mode (Time-of-Day Air Quality):** Combines hourly air quality + road traffic tier + rush-hour curves + 3D street-canyon trapping ($H/W$) to route runners/walkers onto cleaner parallel streets away from peak arterial exhaust.
> 5. **3D Shaded Car Parking Finder ("Park from Time X to Time Y"):** Pick your arrival & departure time (e.g., `10:00 → 15:00`) and see which parking bays stay covered by building shadows (with **% time shaded**, exact shade window, and estimated cabin heat reduction) — including **Shaded Park & Ride** at Point 90 Monorail!
> 6. **B2B / B2G Company Mode:** Ranks the **Top Optimal Locations** for **E-Scooter hubs (Rabbit / Cairo Bike)**, **Shaded Bus Shelters**, and **Public Water Stations** using 3D building volume density + transit gaps + heat deficit.
>
> **Timeline & Hard Deadlines:**
> - **Wed Dec 2 (10:00 PM) — Cut Gate 1:** Clipped 3D buildings loaded + real East Cairo stops/parking/water POIs + 45s Cairo street/Monorail B-roll filmed.
> - **Thu Dec 3 (8:00 PM) — Cut Gate 2:** Feature freeze! Working 3D app end-to-end with offline demo mode.
> - **Fri Dec 4:** 100% human-led filming (all 5 of us on camera, zero AI voices/avatars) + video edit.
> - **Sat Dec 5:** Submit max **6:00** qualifying video (target **5:45**) at least 4 hours early!
> - **Wed Dec 16:** Live Finals at GUC (H Building).
>
> **Tech Stack (Fresh Start, Fast & Zero Bloat):**
> - Frontend: **React + TypeScript + Vite + MapLibre GL JS 3D** (works on every laptop & phone browser)
> - Backend: **Python FastAPI + PostgreSQL/PostGIS**
> - GIS/3D: **QGIS 3D + Python solar shadow engine + GlobalBuildingAtlas 3D buildings**
> - Collaboration: GitHub repo (each person owns their own folder — zero merge conflicts!) + our **Jarvis AI assistant** in Discord to track tasks & answer questions.

---

## 2. Individual Role Briefs (Send Each Person Their Card)

### Role 1 — Amr (`CS Lead — Architecture, 3D Solar/Routing Core, Infra & AI Ops`)
- **Tooling:** Antigravity + Hermes/Jarvis (Colab Pro GPU)
- **Owns:** `sql/`, `docs/openapi.yaml`, `services/api/app/solar_engine.py`, `infra/`, GitHub PR merges, Discord Jarvis bot.
- **Responsibilities:**
  1. Freeze the API & database contracts (`docs/openapi.yaml`, `sql/001_schema.sql`) and ship the Day-1 working backend + frontend scaffold.
  2. Maintain the 3D solar shadow projection engine (`dx = -H * cot(alt) * sin(az)`) and integrate Biotech's clipped Zone A GlobalBuildingAtlas `.geojson`.
  3. Review & merge PRs from Dev A & Dev B every few hours; keep Jarvis Discord tracker & Colab Pro GPU running smoothly.

### Role 2 — Manual CS Developer A (`Frontend 3D Map & UX Lead`)
- **Owns:** `apps/web/` (React + TypeScript + Vite + MapLibre GL JS 3D)
- **Manual Implementation Tasks:**
  1. Polish the interactive **MapLibre GL JS 3D** map showing extruded buildings, transit stops (Metro, Monorail, Bus, Microbus, E-Scooter zones), hydration fountains, and parking bays.
  2. Build the **Point A → Point B Route Panel** with toggle buttons (**Fastest / Shaded / Clean-Air / Multimodal**), the **Time-of-Day Sun/Shadow Slider (`07:00–18:00`)**, and metric cards (**Feels-Like °C Shade vs. Sun**, **Calories burned**, **CO₂ & EGP saved**, **Nearest Water Fountain**).
  3. Build the **Shaded Parking Finder Tab** (`From Hour` → `To Hour` picker highlighting green/yellow/red shaded parking spots) and the **B2B Siting Tab** (E-Scooter hubs, Shaded Shelters, Water Stations).
  4. Record the live interactive app walkthrough for the Dec 5 video.

### Role 3 — Manual CS Developer B (`Backend Routing, Transit & Parking API Lead`)
- **Owns:** `services/api/` (Python FastAPI + PostGIS/OSM data integration)
- **Manual Implementation Tasks:**
  1. Expand `routing_engine.py` with real OpenStreetMap pedestrian/road graph nodes around GUC, North/South Teseen, and Point 90 Monorail, plus full Metro/Monorail/BRT/Bus/Microbus transfer stations.
  2. Wire PostgreSQL/PostGIS (`sql/001_schema.sql`) persistence alongside the fast in-memory JSON fallback so the live demo works both with PostGIS and 100% offline.
  3. Enrich `shaded_parking.py` with real campus/mall/Monorail parking lots and `health_climate.py` with live hourly Open-Meteo Cairo weather & CAMS air-quality fetching (with safe offline cache fallback).
  4. Build automated `pytest` tests verifying every endpoint before Cut Gate 2.

### Role 4 — BI Lead (`Business Informatics — B2B Siting Analytics, Financials & Video Director`)
- **Owns:** `analytics/` (KPI definitions, B2B/B2G business model, compliance matrix, video production)
- **Tasks Tailored for Business Informatics:**
  1. **Information Systems & KPI Design:** Define the exact weighted scoring formula for the **B2B Siting Engine** (`siting_b2b.py`) — e.g., E-Scooter hub score (3D density × Monorail distance sweet-spot 400–2,000 m × road accessibility) and Shaded Shelter / Water Fountain priority score — and verify the dashboard KPI cards with CS Dev A.
  2. **Commercial Model & Financials (25% of Rubric):** Build the EGP financial model targeting **Rabbit Mobility / Cairo Bike** (e-scooter siting SaaS), **Midar Mostakbal City & GUC/GIU** (campus/compound smart mobility & shaded parking license), and **NUCA / Ministry of Housing** (3D heat & shelter siting analytics).
  3. **Legal & Data Governance:** Document **PDPL Law 151/2020** (privacy-by-design, no personal tracking), **GlobalBuildingAtlas CC BY-NC 4.0** academic prototype vs. **WorldPop/GHSL CC BY 4.0 + Client BIM** commercial separation, and **Zero Drones (Law 216/2017)**.
  4. **Video Director:** Own the **≤ 5m45s** storyboard, film 45s of real New Cairo street/Monorail B-roll, coordinate all 5 members on camera, add burnt-in English subtitles, and upload ≥ 4 hours before the Sat Dec 5 deadline.

### Role 5 — Biotech Lead (`Biotechnology + Claude AI — Thermal/Health/Air Science & 3D GIS Lead`)
- **Tooling:** Claude AI (strictly off-camera for Python/QGIS scripts & literature checks)
- **Owns:** `spatial/` (QGIS 3D, clipped GlobalBuildingAtlas, scientific health/climate parameters)
- **Tasks Tailored for Biotechnology + GIS:**
  1. **3D Building Data Pipeline:** Download the 3.1 GB GIW 2026 GlobalBuildingAtlas shapefiles (`1.shp`, `2.shp`) into gitignored `data_raw/` (share via Drive/USB, never Git), run `spatial/scripts/clip_and_extrude_gba.py` to clip Zone A (`~6×6 km` GUC–Teseen–Point 90) into `EPSG:32636` + `<15 MB` GeoJSON for the app, and visually audit post-2019 buildings & the 5.5 m GBA height RMSE.
  2. **Human Health & Thermal Comfort Science:** Validate and own the biological formulas in `health_climate.py` — **UTCI "Feels-Like" radiant thermal stress** (why building shade drops perceived thermal load by 6–12°C even when ambient air temp changes only ~1°C), **ACSM METs calorie burn** (walking/brisk/running), **hydration loss & water-stop intervals** in Cairo heat, and **street-canyon PM₂.₅/NO₂ respiratory exposure** (explaining why Sentinel-5P's 19.25 km² pixel is macro-only while street-canyon $H/W$ + traffic curves guide runner routing!).
  3. **QGIS 3D Flythrough:** Layer clipped 3D buildings + Landsat 8/9 thermal surface hotspots + macro Sentinel-5P regional context in QGIS 3D and record smooth 60 fps clips via OBS Studio for the video.
