# 04 — GIW 2026 Rubric, 6 Hallmarks & Legal Compliance Checklist

**Purpose:** Independent verification scorecard mapping every **Masarat** feature, dataset, and document section against the official `FINAL GIW26 Geospatial Innovation Hackathon Guidelines.pdf` rubric, the 6 Proposal Hallmarks, Egyptian statutory law, and open-data licensing rules.

---

## 1. GIW 2026 Weighted Rubric Verification Scorecard (30 / 25 / 25 / 20)

| Rubric Criterion & Weight | Official Evaluation Focus | Masarat Evidence & Feature Mapping | Document / Code Reference | Status / Verification Check |
|---|---|---|---|---|
| **1. Technical & Spatial Precision** *(30%)* | Quality of geospatial data, spatial analysis, GeoAI algorithms, simulation & scale rigor | • **Zone A Clipped 3D Pipeline:** 3.1 GB GBA `1.shp`/`2.shp` clipped to `~6 x 6 km` `.gpkg` in **`EPSG:32636`**; 400 m building volume `volume_m3 = $area * height`.<br>• **GeoAI Telemetry:** Accuracy/speed gate (`<= 30 m`, `<= 120 km/h`), PostGIS `ST_ClosestPoint` OSM road-snapping, `ST_ClusterDBSCAN(eps=40m, minpoints=3)` on dwell points (`< 3 km/h`, `>= 20 s`), standardized `GET /api/v1/gtfs-rt`.<br>• **Multi-Scale BioRoute:** Fixes 38.3$\times$ Sentinel-5P mismatch ($19.25\text{ km}^2$ vs. $0.503\text{ km}^2$); uses macro Sentinel-5P + block-scale **Landsat 8/9 TIRS (100 m)** + **QGIS UMEP Shadow Generator** + GPS idle diesel proxy (`< 5 km/h`); CoolWalks formula $L \cdot (1 + \alpha(1 - S))$.<br>• **Scientific Honesty:** Candidly discloses GBA 5.5 m RMSE, unvalidated Africa domain shift, and ~2019 vintage with visual New Cairo gap audit. | [`01_PROBLEM...` § 1.4, § 2.2, § 4](./01_PROBLEM_PRODUCT_TECH_STACK.md)<br>`spatial/`, `services/api/`, `sql/001_schema.sql` | [ ] Zone A `.gpkg` renders in QGIS 3D (`EPSG:32636`)<br>[ ] $\ge 2$ real GPS loops snapped & clustered in PostGIS<br>[ ] Cool-Walk vs Shortest edge-cost verified<br>[ ] Post-2019 building audit logged |
| **2. Design & Experience** *(25%)* | Creativity, UI/UX quality, 3D/2D visualizations, clarity, and user journey | • **Zero-Install Mobile-First PWA:** Works on any Android/iOS phone over HTTPS; `IndexedDB` offline queue for 4G desert dropouts.<br>• **Live MapLibre GL JS 3D:** Extruded Zone A buildings (`fill-extrusion`) + live shuttle markers + Cool-Walk vs Shortest route comparison + Arabic geofenced fare lookup.<br>• **Street-Hardened Driver UX:** 1-tap "Start Shift" + oversized 3-state crowding badge (`Seats / Few / Full`), avoiding +/-1 seat-tap distraction.<br>• **Auditorium Reliability:** Built-in **Flight-Recorder Replay Mode** + 60 fps OBS QGIS 3D flythroughs on ODbL-clean OSM XYZ tiles. | [`01_PROBLEM...` § 2.1, § 3, § 4](./01_PROBLEM_PRODUCT_TECH_STACK.md)<br>[`02_TEAM...` § 4](./02_TEAM_WORKFLOW_DATA_SHARING.md)<br>`apps/web/` | [ ] Live outdoor Teseen phone demo filmed<br>[ ] Arabic + English labels legible on mobile<br>[ ] Flight-Recorder Replay tested completely offline<br>[ ] Video $\le$ 5:45 with burnt-in English subtitles |
| **3. Business & Operational Feasibility** *(25%)* | Costs, implementation realism, financial sustainability, market fit & legal compliance | • **B2B-First Anchor:** Captive East Cairo fleets (GUC, GIU, **Midar Mostakbal City** shuttles) at **EGP 1,200/bus/mo** (3 contracts $\times$ 150 buses = EGP 180k/mo) — explicitly engineered to avoid *WhereIsMyTransport*'s pure-B2G shutdown.<br>• **Microbus Fuel ROI:** At **EGP 20.50/L** diesel (EGP 16,751/mo on 220 km/day $\times$ 26 days at 7 km/L), 10–15% deadhead reduction saves **EGP 1,675–2,513/mo/vehicle**.<br>• **Unit Economics:** ~**EGP 13/veh/mo** cloud cost ($120/mo VPS at ~54 EGP/USD for 500 buses = 98% infra gross margin); **EGP 150k/mo** B2B/B2G 3D Radar upsell (EGP 330k/mo MRR total).<br>• **Legal/License Clean-Room:** PDPL 151/2020, Law 87/2018 & LTRA 73/2019, Law 216/2017, CC BY 4.0 commercial separation. | [`01_PROBLEM...` § 1.2–1.5, § 2.3](./01_PROBLEM_PRODUCT_TECH_STACK.md)<br>[`04_RUBRIC...` § 3–4](./04_RUBRIC_AND_COMPLIANCE_CHECKLIST.md)<br>`analytics/` | [ ] EGP 20.50/L & 54 EGP/USD assumptions verified<br>[ ] Clean-room CC BY 4.0 commercial slide ready<br>[ ] Phase 2 FastAPI+Redis scale path diagrammed<br>[ ] Extension B Midar/GIU scenario pack ready (Finals) |
| **4. Interdisciplinary Integration** *(20%)* | Effective fusion of technical, business, and creative/domain skills across faculties | • **CS (`CS Lead` + `Dev A` + `Dev B`):** PostGIS GeoAI, FastAPI/GTFS-RT, React/MapLibre 3D PWA, `Jarvis-Cloud` / Colab GPU workflow.<br>• **Business Informatics (`BI Lead`):** Bridges systems & strategy—Radar KPI schema, shelter priority scoring, EGP financial model, PDPL/clean-room governance, Video Director.<br>• **Biotechnology (`Biotech Lead`):** Thermal/heat-stress physiology into Cool-Walk metrics, UMEP shadow + Landsat LST + macro S5P pipeline, human ground-truthing.<br>• **Human-Authentic Presentation:** All 5 members speak on camera in the $\le$ 5m45s video; AI strictly off-camera. | [`02_TEAM...` § 1, § 2, § 4](./02_TEAM_WORKFLOW_DATA_SHARING.md) | [ ] Exclusive Git folder boundaries respected<br>[ ] All 5 team members appear/narrate in video<br>[ ] Zero AI voiceovers, avatars, or synthetic street video |

---

## 2. Six Proposal Hallmarks Verification (`FINAL GIW26` PDF, p. 4)

| Hallmark | How Masarat Demonstrates It | Verified? |
|---|---|---|
| **1. Innovation** | First Egyptian integration of unsupervised PostGIS `ST_ClusterDBSCAN` informal stop discovery + 3D UMEP/Landsat Cool-Walk shaded last-mile routing + live GTFS-RT feed. | [ ] |
| **2. Geospatial Analysis** | Scale-verified multi-sensor fusion in `EPSG:32636` (400 m 3D building volume, 100 m Landsat TIRS, UMEP shadow fraction, macro Sentinel-5P) plus candid 5.5 m GBA RMSE audit. | [ ] |
| **3. Technology & Design** | Clean-room Mobile-First PWA with interactive MapLibre GL JS 3D buildings, `IndexedDB` offline queue, Flight-Recorder Replay Mode, and 60 fps QGIS 3D flythrough. | [ ] |
| **4. Economic Feasibility** | Transparent late-2026 EGP math: EGP 20.50/L diesel savings (EGP 1,675–2,513/mo/bus), ~EGP 13/veh cloud infra cost, EGP 1,200/bus/mo SaaS pricing, EGP 330k/mo MRR pro-forma. | [ ] |
| **5. Business Model** | B2B-first captive institutional anchor (GUC, GIU, Midar Mostakbal City) funding Phase 2 free microbus onboarding and EGP 150k/mo B2G/Developer 3D Radar. | [ ] |
| **6. Impact** | Directly addresses New Cairo's **66.46% formal transit gap**, feeds riders to the under-utilized **East Nile Monorail** (30–50 riders/peak train), and protects commuters from extreme walking heat. | [ ] |

---

## 3. Egyptian Legal & Regulatory Compliance Checklist

| Statute / Regulation | 2026 Enforcement & Risk | Mandatory Engineering & Pitch Guardrail | Verified? |
|---|---|---|---|
| **PDPL Law No. 151 of 2020** *(Exec. Regs. Decision 816/2025; enforced Oct 2026)* | Continuous geolocation tracking is regulated personal data; non-compliance carries fines of **EGP 500,000 – EGP 5,000,000** plus potential criminal penalties. | 1. Mandatory **Arabic explicit consent modal** before Driver GPS starts.<br>2. Short raw-GPS retention TTL (`telemetry_raw` purged/anonymized after processing).<br>3. B2G/B2B Radar exposes **only hex-binned / road-segment aggregates** — never raw driver identities or individual violation logs. | [ ] |
| **Law No. 87 of 2018** *(IT Road Transport)* & **LTRA Law No. 73 of 2019** | Operating an unlicensed consumer ride-hailing service violates Law 87/2018; intra-city buses/microbuses are regulated by LTRA. | Position Masarat strictly as **B2B fleet-telemetry SaaS & B2G urban analytics** serving already-licensed operators (GUC/GIU shuttles, Midar fleets, LTRA-licensed lines) — **never** an unlicensed ride-hailing operator or cashless consumer dispatch. | [ ] |
| **Law No. 216 of 2017** *(Strict Drone Ban)* | Importing, possessing, or flying drones without a Ministry of Defense permit carries **1 to 7 years imprisonment**. | **Zero** drone imagery, **zero** drone B-roll, and **zero** drone collection pitches. Use strictly open satellite layers, ground-level smartphone footage, and QGIS 3D flythroughs. | [ ] |

---

## 4. Data Licensing & Clean-Room Commercial Governance Matrix

| Dataset / Basemap | License & Limitations | Role in Masarat | Compliance Rule |
|---|---|---|---|
| **GlobalBuildingAtlas (`1.shp`, `2.shp`)** | `GBA.Polygon`, `LoD1`, `Height` = **CC BY-NC 4.0** (Non-Commercial); repo code = MIT Commons Clause; `ODbLPolygon` = ODbL (mixing ODbL + CC BY-NC conflicts). **5.5 m global RMSE**, unvalidated on Africa, **~2019 baseline**. | **Academic GIW 2026 Prototype ONLY** (Zone A 3D visualization & academic Cool-Walk modeling). | **NEVER** bundle GBA into a paid commercial SaaS pitch; disclose 5.5 m RMSE & ~2019 vintage openly; keep raw 3.1 GB files in gitignored `data_raw/`. |
| **WorldPop R2025A** (~100 m, 2015–2030) | **CC BY 4.0** (Commercial-safe with attribution) | **Clean-Room Commercial Demand Layer** replacing GBA for paid B2B/B2G Radar deployments. | Cite WorldPop R2025A (CC BY 4.0) explicitly in commercial architecture & Radar docs. |
| **Copernicus GHSL** | **CC BY 4.0** (Commercial-safe with attribution) | **Clean-Room Built-Up Volume / Urbanization Layer** for commercial East Cairo / NAC scaling. | Cite Copernicus GHSL (CC BY 4.0) alongside client BIM/LiDAR. |
| **OpenStreetMap & OSM XYZ Tiles** | **ODbL** (Official fallback in GIW 2026 QGIS guide) | Road centerlines (`ST_ClosestPoint`), walkways, fare zones, and 3D/PWA basemap tiles. | Default to **OSM XYZ** instead of Google Maps XYZ to avoid Google ToS objections; pre-cache Zone A tiles. |
| **Client-Owned BIM / LiDAR** *(Midar / Vexcel / Hexagon)* | Proprietary client/enterprise license | High-precision 3D geometry for paying Phase 1/2 developer zones (e.g., Midar Mostakbal City). | Present as the enterprise upgrade path over ~2019 GBA data. |
| **Landsat 8/9 TIRS & Sentinel-5P TROPOMI** | Public USGS / Copernicus ESA open data | Landsat (100 m) = 400 m stop heat-traps; Sentinel-5P ($3.5 \times 5.5\text{ km}$) = macro Greater Cairo ONLY. | Enforce scale boundary strictly in code, visuals, and narration. |

---

## 5. Pre-Submission & Infrastructure Final Sign-Off Gates

- [ ] **Video Submission Gate (Sat Dec 5):** Runtime $\le$ **5:45** (strictly $\le$ 6:00), no title-card filler, real human team speakers only (zero AI voice/avatar), burnt-in English subtitles, uploaded $\ge$ 4 hours early.
- [ ] **Infrastructure Hygiene (`03_INFRA_COLAB_DISCORD_RUNBOOK.md`):** `Jarvis-Cloud` (`1 vCPU / 887 MiB RAM / 6 GiB swap`) kept strictly free of `swapoff`/builds/QGIS, `/home/azureuser/.hermes/` owned by `UID 10000:10000`, `gateway-planner`/`teacher`/`trainer` stopped, and `RemoteDesktop-VM` deallocated when idle.
- [ ] **Dec 16 Live Finals Readiness:** Offline `docker-compose` + pre-cached OSM tiles + Flight-Recorder Replay Mode verified on stage laptop with Wi-Fi turned off.
