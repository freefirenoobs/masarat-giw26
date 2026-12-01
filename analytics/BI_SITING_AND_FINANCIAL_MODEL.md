# BI Lead Workbook — Business Informatics KPIs, B2B Siting Model & Financials

**Owner:** BI Lead (Business Informatics)  
**Rubric Target:** 25% Business & Operational Feasibility + 20% Interdisciplinary Integration + Video Direction

---

## 1. B2B / B2G Siting Engine KPI Weights (Synced with `services/api/app/siting_b2b.py`)

| Target Asset | B2B/B2G Customer | Weighted Scoring Formula (`0–100`) |
|---|---|---|
| **E-Scooter / Micro-Mobility Hub** | **Rabbit Mobility**, **Cairo Bike**, **Midar Mostakbal City** | `45%` 3D Building Volume Density (`400m area × height`) + `35%` Transit Last-Mile Sweet Spot (`400–2,000 m` from Monorail/Metro) + `20%` Heat/Sun Urgency (riders pay for scooters when walking is too hot) |
| **Shaded Transit Shelter** | **NUCA**, **Ministry of Housing**, **GUC / GIU** | `40%` 3D Building Volume Demand + `35%` Shade Deficit (`1 - shadow_frac`) + `25%` Landsat Surface Heat (`LST °C`) |
| **Hydration / Water Station** | **GUC / GIU Campuses**, **Midar ESG**, **Beverage/CSR Sponsors** | `40%` Hydration Desert Penalty (`no water within 500m`) + `35%` Landsat Surface Heat (`LST °C`) + `25%` 3D Pedestrian Density |

---

## 2. Commercial Model & Pro-Forma Unit Economics (Late-2026 Egypt)

- **B2C Commuter App (Free):** Acquires users via Shaded Cool-Walk, Shaded Car Parking, Calories & CO₂ savings — zero paywall friction.
- **Revenue Stream 1 — B2B Micro-Mobility & Campus SaaS (Month 1 Cash Flow):**
  - **Target:** Rabbit Mobility (optimal dock siting + heat-demand rebalancing), Midar Mostakbal City (LEED/ESG smart mobility + shaded parking), GUC/GIU campuses.
  - **Pricing:** `EGP 35,000 / month` per campus/developer zone or `EGP 120,000 / quarter` per micro-mobility operator city license.
- **Revenue Stream 2 — B2G 3D Urban Heat & Mobility Radar (Month 6+):**
  - **Target:** NUCA, Ministry of Housing, LTRA.
  - **Pricing:** `EGP 150,000 / month` per urban district (New Cairo, NAC, 6th of October) for shaded shelter, water station, and transit feeder siting analytics.
- **Cloud Infrastructure Cost:** Self-hosted PostGIS + FastAPI + OSM tile cache = `~$120/month` (`~EGP 6,480/month` at EGP 54/USD) → **>90% gross margin**.

---

## 3. Data Licensing & Egyptian Legal Compliance Matrix

1. **GlobalBuildingAtlas (`CC BY-NC 4.0`):** Strictly used for the non-commercial GIW 2026 academic prototype. Commercial deployments switch cleanly to **WorldPop R2025A (`CC BY 4.0`)**, **Copernicus GHSL (`CC BY 4.0`)**, **OpenStreetMap (`ODbL`)**, and **Client-owned BIM/LiDAR** (e.g., Midar masterplan data).
2. **PDPL Law 151/2020:** Zero personal GPS tracking or user surveillance — all routing & parking calculations run statelessly on user-selected coordinates.
3. **Law 87/2018 & LTRA Law 73/2019:** Masarat is a navigation & spatial analytics platform, NOT an unlicensed ride-hailing operator.
4. **Law 216/2017 (Drone Ban):** Zero drone footage in the video — 100% phone street B-roll + QGIS 3D / MapLibre 3D flythroughs.

---

## 4. Qualifying Video Checklist (Max 6:00 — Target 5:45, Sat Dec 5)
- [ ] **0:00–0:45** Real New Cairo street/Monorail B-roll + Problem Hook (**BI Lead**)
- [ ] **0:45–2:00** Live 3D MapLibre App Demo: Point A→B Shaded vs. Fastest, Calories/CO₂, Water Fountain, Multimodal + **Shaded Car Parking (`10:00→15:00`)** (**CS Dev A + CS Dev B**)
- [ ] **2:00–3:30** 3D Solar Shadow Math, UTCI Feels-Like °C, ACSM METs, Street-Canyon Clean-Air (vs. macro Sentinel-5P), & QGIS 3D Flythrough (**Biotech Lead + Amr**)
- [ ] **3:30–4:45** B2B Siting Mode (Rabbit E-Scooter Hubs, Shaded Shelters, Water Stations), Financials & Clean-Room Legal Compliance (**BI Lead**)
- [ ] **4:45–5:45** 5-Person Interdisciplinary Integration & Dec 16 Finals Invite (**Full Team**)
- [ ] Burnt-in **English subtitles**, 100% human voices, uploaded **≥ 4 hours early** on Sat Dec 5.
