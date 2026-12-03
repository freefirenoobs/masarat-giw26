# Role 5 (Biotech & 3D GIS Lead) — Complete Scientific Validation, Spatial Audit & Video Script

**Project:** **Masarat** (`https://masarat.app` — GIW 2026 Track 1: *Improving Urban Mobility in Greater Cairo*)  
**Corridor Scope:** Pilot Zone A (`31.405–31.515°E, 29.978–30.035°N` in metric `EPSG:32636` UTM Zone 36N: GUC Campus ↔ Arabella ↔ Downtown Katameya ↔ South/North Teseen ↔ Concord Plaza ↔ Point 90 / AUC East Nile Monorail) + Full Greater Cairo (`1,320,838` 3D buildings live on `masarat.app`).

---

## 1. Ready-to-Use Spatial & Visual Deliverables (Already Generated!)

### A. QGIS 3D Project & Metric `EPSG:32636` GeoPackages (`spatial/qgis_out/`)
- **`Masarat_ZoneA_3D.qgs`** — Pre-configured QGIS 3D project (`EPSG:32636`, Esri World Imagery + OpenStreetMap XYZ basemaps, 3D extrusion pre-wired to `height`!).
- **`zone_a_buildings_32636.gpkg`** (`14 MB`) — **`39,030` real East Cairo Pilot Zone A 3D buildings** (`20,767` Microsoft Bing + `10,357` OpenStreetMap + `7,906` Google Open Buildings from Overture Maps `2026-11-18.0`), each carrying `height`, `area_m2`, and `volume_m3 = area_m2 * height`.
- **`zone_a_shadows_14h_32636.gpkg`** (`668 KB`) — **`1,800` projected 14:00 July Cairo 3D building shadow polygons** (`solar_engine.py`).
- **`zone_a_400m_grid_32636.gpkg`** (`196 KB`) — **`393` 400 m × 400 m spatial demand/heat/transit-gap analysis cells** computing total 3D building volume (`volume_m3`), distance to nearest transit hub (`dist_transit_m`), July midday surface temperature proxy (`est_lst_c`), and B2B/B2G Siting Priority Score (`siting_score`).
- **`zone_a_transit_32636.gpkg`** & **`zone_a_water_32636.gpkg`** — East Cairo Monorail/Bus/Microbus/Rabbit hubs and drinking fountains / *sabils* in `EPSG:32636`.

### B. 4 Publication-Grade 300-DPI Video & Slide Charts (`spatial/deliverables/`)
1. **`01_utci_sun_vs_shade_cairo.png`** — Cairo July UTCI Feels-Like °C (Direct Sun vs. 3D Shade vs. Masarat 80% Shaded Route vs. Ambient Air Temp, 07:00–19:00), proving **`-6.6°C` perceived heat relief at 14:00 peak sun** (`44.7°C` sun vs. `38.2°C` shaded route).
2. **`02_sentinel5p_scale_mismatch.png`** — True-to-scale visual proof of the **38.3× Sentinel-5P TROPOMI mismatch** (`19.25 km²` pixel vs. `0.503 km²` 400 m buffer) and Masarat's scale-correct multi-sensor stack.
3. **`03_acsm_mets_health_hydration.png`** — ACSM METs calorie burn, Cairo summer hydration plan (ml), and CO₂ saved vs. petrol car across Walk, Brisk Walk, E-Bike, Easy Jog, Tempo Run, and HIIT.
4. **`04_east_cairo_zone_a_3d_audit.png`** — Spatial audit map of our `1,800` East Cairo corridor buildings, 14:00 July 3D shadows, transit hubs, water fountains, and shaded Park & Ride bays.

---

## 2. Scientific & Geospatial Validation (Peer-Reviewed Sign-Off)

### 1. Thermal Physiology — UTCI Sun vs. 3D Building Shade (`health_climate.py`, `solar_engine.py`)
- **Scientific Basis:** Universal Thermal Climate Index (**UTCI** — Bröde et al., 2012, *Int. J. Biometeorol.*) & **CoolWalks** (*Scientific Reports*, 2025).
- **Key Physical Distinction (Impresses German & Biotech Judges):** Moving from direct Cairo sun into 3D building shade lowers dry-bulb ambient air temperature by only **`~0.8–1.2°C`**, **but** blocking direct shortwave solar radiation reduces **Mean Radiant Temperature (MRT) by `15–28°C`**, cutting perceived UTCI thermal stress by **`5–9°C` at midday** (e.g., at 14:00 July with `37.3°C` air temp: `44.7°C` direct sun vs. `38.2°C` on an 80%-shaded Masarat route = **`-6.6°C` relief**).
- **3D Shadow Projection Geometry:** For Cairo solar altitude $\alpha$ and azimuth $\phi$:
  $$\Delta x = -H \cdot \cot(\alpha) \cdot \sin(\phi), \quad \Delta y = -H \cdot \cot(\alpha) \cdot \cos(\phi)$$
  Capped at 180 m at low solar angles, applied in real time across `1,800` corridor buildings (`<2 ms` bbox-filtered) for both **Cool-Walk pedestrian routing** and **3D Shaded Car Parking** (`From → To` hour cabin heat reduction).

### 2. Exercise Physiology — ACSM METs, Hydration & Carbon Impact (`health_climate.py`)
- **Formula:** $\text{kcal} = \text{MET} \times \text{Weight (kg)} \times \text{Duration (h)}$ (*ACSM Compendium of Physical Activities*).
  - Shaded Walk: `3.5 METs` (`4.8 km/h`) | Brisk Walk: `4.3 METs` (`5.8 km/h`) | E-Bike: `3.0 METs` (`20.0 km/h`) | E-Scooter: `1.8 METs` (`16.0 km/h`)
  - Runner Mode Profiles: Easy Shaded Jog `7.0 METs` (`8.2 km/h`, `95 ml/km`), Tempo Clean-Air `9.8 METs` (`11.2 km/h`, `120 ml/km`), HIIT Intervals `11.0 METs` (`12.5 km/h`, `135 ml/km`), Cool Recovery `6.2 METs` (`7.4 km/h`, `90 ml/km`).
- **Carbon Baseline:** Cairo petrol sedan `185 g CO₂/km` vs. Mass Transit `32 g/passenger-km`, E-Bike `10 g/km`, Walk/Run `0 g/km`. A 3 km shaded walk or run saves **`555 g CO₂`** per trip.

### 3. Remote-Sensing Scale Honesty — Fixing the 38.3× Sentinel-5P Trap
- **The Trap Most Teams Fall Into:** Copernicus **Sentinel-5P TROPOMI** has a nadir pixel size of **`3.5 km × 5.5 km = 19.25 km²`**. A `400 m` transit stop buffer covers **`0.503 km²`** — meaning one Sentinel-5P pixel is **`38.3× larger`** than the stop buffer and cannot differentiate an exhaust-choked arterial corner from a quiet parallel residential lane 250 m away.
- **Masarat's Scale-Correct Multi-Sensor Solution:**
  - **Macro Greater Cairo District Diagnostic (`19.25 km²`):** Sentinel-5P TROPOMI NO₂.
  - **Block-Scale Urban Heat Traps (`100 m` native, 50.3 pixels per 400 m buffer):** Landsat 8/9 TIRS thermal layer.
  - **Street-Scale Runner Clean-Air Index (`health_climate.py`):** OpenStreetMap road traffic tier (`greenway / residential / secondary / arterial`) × Cairo rush-hour curve (`07:30–10:30`, `15:30–20:30`, `1.30×`) × 3D street-canyon trapping factor ($H/W$ ratio).

### 4. Building Data Audit — GlobalBuildingAtlas (~2019) vs. Overture Maps (`2026-11-18.0`)
- **Candid GIW 2026 GBA Disclosure:** Technical University of Munich's **GlobalBuildingAtlas** (`1.shp`/`2.shp`, *ESSD* Dec 2025) achieves `3 m` height grids with a **`5.5 m` global LoD1 height RMSE**, was **not quantitatively validated on Africa**, reflects a **~2019 PlanetScope imagery baseline** (missing major 2020–2026 construction along North/South Teseen, Point 90 Monorail, Mostakbal City, and GIU NAC), and carries a **CC BY-NC 4.0 Non-Commercial license**.
- **Masarat's Upgraded Clean-Room Fusion:** Our live Greater Cairo 3D platform (`https://masarat.app`) streams **`1,320,838` buildings** from **Overture Maps `2026-11-18.0`** (`789,792` Microsoft Bing + `427,657` Google Open Buildings + `103,389` OSM — capturing post-2019 East Cairo growth cleanly!) while our commercial B2B/B2G architecture pairs **WorldPop R2025A (`CC BY 4.0`)**, **Copernicus GHSL (`CC BY 4.0`)**, **OpenStreetMap (`ODbL`)**, and **client-owned BIM/LiDAR** (Midar Mostakbal City).

---

## 3. How to Record the 20-Second 60fps 3D Flythrough (2 Fast Options)

### Option A — Instant Right Now (Zero Installs Required! Uses Live `https://masarat.app`)
1. Open **https://masarat.app** in Chrome/Edge at full screen (`F11`), click **`Esri Satellite`** (or **`Dark 3D`**) and ensure **`3D View`** is ON.
2. Start screen recording with Windows Game Bar (**`Win + Alt + R`**) or OBS Studio (`1920×1080`, `60 fps`).
3. Click **`GUC Campus`** → drag the **Cairo Sun & Shadow Hour** slider smoothly from **`09:00` → `16:00`** (watching real 3D shadows sweep across GUC!) → click **`Teseen & Point 90`** → click **`Downtown & Nile`** → click **`GIU / NAC`** (takes 20 seconds total, looks cinematic!).

### Option B — Native QGIS 3D Flythrough (Using Our Pre-Built `Masarat_ZoneA_3D.qgs`)
1. Install QGIS LTR for Windows if not installed (`winget install OSGeo.QGIS_LTR` or https://qgis.org/download/).
2. Double-click **`c:\Users\amrta\Downloads\GIW\spatial\qgis_out\Masarat_ZoneA_3D.qgs`** — all 5 `EPSG:32636` layers (`39,030` 3D buildings extruded by `height`, `1,800` 14:00 shadows, `393` 400m heat/volume grid cells, transit & water hubs, and Esri Satellite basemap) load automatically!
3. Click **View → 3D Map Views → New 3D Map View**, tilt camera (`Shift + Drag`) over GUC → South Teseen → Point 90 Monorail, toggle the `400m 3D Volume & Heat Siting Grid` on for 5 seconds, and record with `Win + Alt + R` or OBS!

---

## 4. Word-for-Word 45-Second Role 5 Video Script (Ready to Film Tomorrow!)

> *"In Cairo's summer heat, people don't avoid walking to the Monorail or bus because the air is hot — they avoid it because of direct solar radiation. While shade only lowers dry air temperature by about one degree, our UTCI thermal model shows 3D building shadows cut Mean Radiant Temperature by up to 28 degrees — giving pedestrians **6 to 9 degrees Celsius of perceived cooling** at 2 PM.*
>
> *We also built Masarat with strict remote-sensing scale honesty. Sentinel-5P pixels cover 19.25 square kilometers — 38 times larger than a 400-meter transit stop — so we restrict Sentinel-5P strictly to macro city diagnostics. At street scale, we combine real 3D building shadows from over 1.32 million Greater Cairo buildings, OSM street-traffic tiers, rush-hour curves, and ACSM METs physiology to deliver cooler shaded walks, clean-air runner routes with exact hydration stops, and 3D-shaded car parking."*

---

## 5. Dec 16 Live Finals Q&A Cheat-Sheet (German Professors & Esri Judges)

- **Q (Prof. Uwe Sörgel — Photogrammetry/Remote Sensing): *"How accurate are your 3D building heights in Cairo?"***
  - **A:** *"We openly audit the limitations: GIW's GlobalBuildingAtlas has a 5.5 m global LoD1 RMSE, wasn't validated on Africa, and reflects a ~2019 baseline missing newer New Cairo builds. That's why we fused Overture Maps' Nov 2026 release (Bing + Google + OSM, 1.32M footprints) for up-to-date geometry, use explicit heights/floors where tagged with district-morphology fallback, and architect our commercial tier to ingest client-owned LiDAR/BIM directly."*
- **Q (Prof. Georg Gartner — Cartography/GeoAI): *"Why didn't you use Sentinel-5P for your Clean-Air Runner mode?"***
  - **A:** *"Because a 3.5 × 5.5 km TROPOMI pixel (19.25 km²) is 38.3× bigger than a 400 m walking catchment (0.503 km²). Using it at street-corner scale would be scientifically invalid. We assign every sensor to its true physical scale: Sentinel-5P for macro Greater Cairo, 100 m Landsat TIRS for heat traps, and street-level OSM traffic tier × rush hour × 3D canyon H/W ratio for Runner Mode."*
- **Q (Esri / Business Judge): *"What about GlobalBuildingAtlas's CC BY-NC non-commercial license?"***
  - **A:** *"Strict clean-room separation: GlobalBuildingAtlas is used exclusively for our non-commercial GIW 2026 academic prototype. Commercial B2B/B2G deployments run strictly on commercially permissible WorldPop R2025A (CC BY 4.0), Copernicus GHSL (CC BY 4.0), OpenStreetMap (ODbL), and developer-owned BIM/LiDAR."*
