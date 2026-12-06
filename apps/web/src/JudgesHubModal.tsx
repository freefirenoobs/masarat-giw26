import { useEffect, useState } from "react";

interface JudgesHubModalProps {
  open: boolean;
  uiTheme?: "light" | "dark";
  onClose: () => void;
  totalBuildings?: number;
  transitStops?: number;
  waterFountains?: number;
}

type HubTab = "pitch" | "business" | "charts" | "legal";

const CHARTS: Array<{ src: string; title: string; caption: string }> = [
  {
    src: "/docs/charts/01_utci_sun_vs_shade_cairo.png",
    title: "01 · UTCI Sun vs. 3D Building Shade (-6.6°C Relief)",
    caption:
      "Removing direct shortwave radiation lowers Mean Radiant Temperature by 15–28°C, yielding up to -6.6°C UTCI perceived cooling at peak Cairo midday.",
  },
  {
    src: "/docs/charts/02_sentinel5p_scale_mismatch.png",
    title: "02 · Sentinel-5P 38.3× Pixel Scale Mismatch Honesty",
    caption:
      "7 × 3.5 km Sentinel-5P pixels cover ~38× wide arterial corridors. Masarat fuses live Open-Meteo CAMS AQ + OSM road tier + rush-hour + 3D canyon trapping.",
  },
  {
    src: "/docs/charts/03_acsm_mets_health_hydration.png",
    title: "03 · ACSM METs Calorie Burn & Cairo Hydration Model",
    caption:
      "Compares pedestrian/runner heat strain, ACSM metabolic expenditure, and dynamic 500 m drinking-water / Sabil interception under Cairo peak summer heat.",
  },
  {
    src: "/docs/charts/04_east_cairo_zone_a_3d_audit.png",
    title: "04 · East Cairo Zone A 3D Building & Transit Audit (EPSG:32636)",
    caption:
      "2,350 3D buildings across GUC–Teseen–Point 90 revealing a 66.46% rapid-transit gap (>600 m walk) and optimal 400–2,000 m micro-mobility bridge zones.",
  },
];

export default function JudgesHubModal({
  open,
  uiTheme = "light",
  onClose,
  totalBuildings = 1320838,
  transitStops = 217,
  waterFountains = 130,
}: JudgesHubModalProps) {
  const [hubTab, setHubTab] = useState<HubTab>("pitch");
  const [zoomChart, setZoomChart] = useState<{ src: string; title: string; caption: string } | null>(null);
  const accentGold = uiTheme === "light" ? "#b45309" : "#FFD700";
  const accentTeal = uiTheme === "light" ? "#047857" : "#00C9A7";

  useEffect(() => {
    if (!open) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") {
        if (zoomChart) setZoomChart(null);
        else onClose();
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [open, zoomChart, onClose]);

  if (!open) return null;

  return (
    <div className={`judges-modal-backdrop theme-${uiTheme}`} onClick={onClose}>
      <div className="judges-modal-shell" onClick={(e) => e.stopPropagation()}>
        <header className="judges-modal-header">
          <div>
            <h2 style={{ margin: 0, fontSize: 18 }}>Masarat 3D · GIW 2026 Judges & Documentation Hub</h2>
            <small style={{ color: "#94a3b8" }}>
              Track 1: Improving Urban Mobility in Greater Cairo · Live Platform, BI Model, Science & Governance
            </small>
          </div>
          <button className="icon-btn" onClick={onClose} aria-label="Close Judges Hub">
            ✕ Close
          </button>
        </header>

        <nav className="judges-tabs">
          <button className={hubTab === "pitch" ? "active" : ""} onClick={() => setHubTab("pitch")}>
            🎯 Pitch & Stack
          </button>
          <button className={hubTab === "business" ? "active" : ""} onClick={() => setHubTab("business")}>
            💼 Business & Financials
          </button>
          <button className={hubTab === "charts" ? "active" : ""} onClick={() => setHubTab("charts")}>
            🔬 Scientific Charts (4)
          </button>
          <button className={hubTab === "legal" ? "active" : ""} onClick={() => setHubTab("legal")}>
            ⚖️ Legal & Attributions
          </button>
        </nav>

        <div className="judges-modal-body">
          {hubTab === "pitch" && (
            <div className="judges-section">
              <div className="judges-hero">
                <div>
                  <span className="judges-kicker">GIW 2026 · TRACK 1 · GREATER CAIRO</span>
                  <h3>Cairo&apos;s Smart Car-Free 3D Commuter & B2B Spatial Intelligence Platform</h3>
                  <p>
                    Car-centric navigators force pedestrians to take detours, miss informal crossings, and walk exposed in
                    40°C+ sun. Masarat unifies real-time solar 3D building shadows across{" "}
                    <strong>{totalBuildings.toLocaleString()}</strong> Greater Cairo buildings with open pedestrian
                    crosswalk graph routing, multimodal Metro/Monorail/BRT/Microbus chains, live Open-Meteo telemetry, and
                    peer-reviewed B2B/B2G location scoring.
                  </p>
                </div>
                <div className="judges-action-row">
                  <button className="judges-cta" onClick={() => setHubTab("business")}>
                    💼 View Business Case & 3-Yr Model
                  </button>
                  <button className="judges-cta secondary" onClick={() => setHubTab("charts")}>
                    🔬 Inspect 300-DPI Validation Charts
                  </button>
                  <button className="judges-cta secondary" onClick={() => setHubTab("legal")}>
                    ⚖️ Data Licences & PDPL 151/2020
                  </button>
                </div>
              </div>

              <div className="judges-stats-grid">
                <div className="judges-stat-card">
                  <small>3D Buildings Indexed</small>
                  <strong>{totalBuildings.toLocaleString()}</strong>
                  <span>Overture 2026 MBTiles + real-time JS shadows</span>
                </div>
                <div className="judges-stat-card">
                  <small>Rapid & Local Transit</small>
                  <strong>{transitStops} Stations</strong>
                  <span>Metro L1–L3 (65 stops) + Monorail + BRT + Microbus</span>
                </div>
                <div className="judges-stat-card">
                  <small>Peak UTCI Shade Relief</small>
                  <strong style={{ color: accentTeal }}>-6.6°C</strong>
                  <span>Live Cairo temp & Day/Night honesty mode</span>
                </div>
                <div className="judges-stat-card">
                  <small>East Cairo Transit Gap</small>
                  <strong style={{ color: accentGold }}>66.46%</strong>
                  <span>&gt;600 m walk + {waterFountains} Cooling Sabil POIs</span>
                </div>
              </div>

              <div className="judges-card">
                <h4>Production Open-Source Architecture</h4>
                <div className="judges-stack-grid">
                  <div>
                    <strong>3D Web Client</strong>
                    <p>React 18 + TypeScript + MapLibre GL JS 3D + Real-time Shadow Projection Engine + Stepped Giza Pyramids + Live GPS Auto-Rerouting</p>
                  </div>
                  <div>
                    <strong>Geospatial & Routing API</strong>
                    <p>Python FastAPI + UTM EPSG:32636 Metric Engine + OpenStreetMap Crosswalk Graph + PostGIS ST_ClusterDBSCAN</p>
                  </div>
                  <div>
                    <strong>Live Telemetry & Models</strong>
                    <p>Open-Meteo Weather & CAMS AQ + UTCI MRT Thermal Comfort + ACSM METs Calorie/Hydration + Shaheen et al. Trapezoidal Siting</p>
                  </div>
                </div>
              </div>
            </div>
          )}

          {hubTab === "business" && (
            <div className="judges-section">
              <div className="judges-stats-grid">
                <div className="judges-stat-card">
                  <small>Egypt Shared Mobility TAM</small>
                  <strong>$1.26B+</strong>
                  <span>11.4% CAGR · $21–37M/yr MENA SAM</span>
                </div>
                <div className="judges-stat-card">
                  <small>SaaS Gross Margin</small>
                  <strong style={{ color: accentTeal }}>~82%</strong>
                  <span>Break-even at ~6 active B2B clients</span>
                </div>
                <div className="judges-stat-card">
                  <small>Year 1 → Year 3 Target (SOM)</small>
                  <strong style={{ color: accentGold }}>1.08M → 10.3M EGP</strong>
                  <span>3 pilot clients → 20 B2B clients + 4 Gov contracts</span>
                </div>
                <div className="judges-stat-card">
                  <small>NUCA Smart Cities Pipeline</small>
                  <strong>39 New Cities</strong>
                  <span>Backed by EGP 114.5B NUCA urban expenditure</span>
                </div>
              </div>

              <div className="judges-card">
                <h4>Three Validated Revenue Streams</h4>
                <div className="judges-stack-grid">
                  <div>
                    <strong>1. B2B Operator SaaS</strong>
                    <p>
                      <strong>EGP 4,500 / zone / month</strong> (EGP 540K/yr for 10 zones). Target: Rabbit Mobility
                      (450K users, 7 cities) & Cairo Bike for optimal dock & battery-safe shaded routing.
                    </p>
                  </div>
                  <div>
                    <strong>2. Smart Campus Licences</strong>
                    <p>
                      <strong>EGP 75K–180K / year</strong> (+ EGP 36K shaded parking add-on). Target: MIDAR Mostakbal City
                      (500K residents), GUC Smart City Network, AUC & GIU.
                    </p>
                  </div>
                  <div>
                    <strong>3. Gov Smart City Contracts</strong>
                    <p>
                      <strong>EGP 120K–350K / project</strong>. Heat Map Analytics, Shaded Shelter Siting & SDG 11 reporting
                      for NUCA, Ministry of Housing & Cairo Governorate.
                    </p>
                  </div>
                </div>
              </div>

              <div className="judges-doc-actions">
                <a
                  className="judges-doc-btn primary"
                  href="/docs/Masarat3D_Business_Analysis.pdf"
                  target="_blank"
                  rel="noopener noreferrer"
                >
                  📄 View / Download Business Analysis (38-Page PDF)
                </a>
                <a
                  className="judges-doc-btn secondary"
                  href="/docs/Masarat3D_Financial_Model.xlsx"
                  download
                >
                  📊 Download 3-Year Financial Model (.xlsx)
                </a>
              </div>
            </div>
          )}

          {hubTab === "charts" && (
            <div className="judges-section">
              <p style={{ margin: "0 0 10px", fontSize: 12.5, color: "#cbd5e1" }}>
                All 4 publication-grade 300-DPI validation charts generated from our biotech & GIS pipeline. Tap any chart to zoom.
              </p>
              <div className="charts-grid-2">
                {CHARTS.map((ch) => (
                  <div key={ch.src} className="chart-card" onClick={() => setZoomChart(ch)}>
                    <img src={ch.src} alt={ch.title} loading="lazy" />
                    <div className="chart-meta">
                      <strong>{ch.title}</strong>
                      <small>{ch.caption}</small>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}

          {hubTab === "legal" && (
            <div className="judges-section">
              <div className="judges-stats-grid">
                <div className="judges-stat-card" style={{ borderColor: "#00C9A7" }}>
                  <small>Clean-Room Commercial Stack</small>
                  <strong style={{ color: "#00C9A7" }}>Option A Live</strong>
                  <span>Production streams commercial-safe Overture Maps 2026 (1.32M buildings); GBA CC BY-NC 4.0 isolated offline for GIW26 academic validation.</span>
                </div>
                <div className="judges-stat-card" style={{ borderColor: "#00C9A7" }}>
                  <small>Egypt PDPL Law 151/2020</small>
                  <strong style={{ color: "#00C9A7" }}>Compliant</strong>
                  <span>Decree 816/2025: Zero personal GPS trajectories, account IDs, or rider identities collected or persisted on server.</span>
                </div>
                <div className="judges-stat-card" style={{ borderColor: "#00C9A7" }}>
                  <small>Aviation / Drone Law 216/2017</small>
                  <strong style={{ color: "#00C9A7" }}>Zero Drones</strong>
                  <span>100% computational 3D GIS + open building & satellite layers; no ECAA aerial flights required.</span>
                </div>
              </div>

              <div className="judges-card">
                <h4>Live Production APIs, Map Tiles & Required Attributions (§3.4)</h4>
                <pre className="legal-attrib-box">{`Live Runtime APIs & Vector/Imagery Basemaps (Production):
- Routing: FOSSGIS OSRM (routing.openstreetmap.de / router.project-osrm.org) — BSD-2-Clause + OSM ODbL 1.0
- Geocoding: Komoot Photon (photon.komoot.io) — Apache-2.0 + OSM ODbL 1.0
- Vector Basemaps: OpenFreeMap Fiord / Liberty (tiles.openfreemap.org) — ODbL 1.0
- Satellite Imagery: Esri World Imagery (Maxar / Earthstar Geographics) — Esri Master License w/ Attribution
- Map Engine: MapLibre GL JS v4.7.1 + self-hosted mapbox-gl-rtl-text v0.3.0 — BSD-3-Clause
- Live Weather & Air Quality: Open-Meteo Forecast & Copernicus CAMS AQ APIs — CC BY 4.0

Commercial 3D Buildings & POIs (Production):
- Overture Maps Foundation (release/2026-11-18.0): 1,320,838 Greater Cairo footprints (Bing + Google + OSM), CDLA Permissive 2.0 / ODbL 1.0.
- Road network & Transit/Sabil POIs: © OpenStreetMap contributors & Overpass API, ODbL 1.0 (www.openstreetmap.org/copyright).

Academic Validation & Calibration Benchmarks Only:
- Building volume data: © German Aerospace Center (DLR), GlobalBuildingAtlas 2023, CC BY-NC 4.0.
  Ching, L., Roth, A. (2023). Nature Scientific Data. DOI: 10.1038/s41597-023-02460-4
- Population data: WorldPop (www.worldpop.org), University of Southampton, CC BY 4.0.
- Climate reanalysis & AQ audit: Contains modified Copernicus CAMS / ERA5-Land & Sentinel-5P information [2024], CC BY 4.0.
- Human settlement data: © European Commission, Joint Research Centre, GHSL 2023, CC BY 4.0.`}</pre>
              </div>

              <div className="judges-doc-actions">
                <a
                  className="judges-doc-btn primary"
                  href="/docs/Masarat3D_Legal_Governance.pdf"
                  target="_blank"
                  rel="noopener noreferrer"
                >
                  ⚖️ View / Download Legal & Data Governance Framework (PDF)
                </a>
              </div>
            </div>
          )}
        </div>

        {zoomChart && (
          <div className="chart-lightbox" onClick={() => setZoomChart(null)}>
            <div className="chart-lightbox-inner" onClick={(e) => e.stopPropagation()}>
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 8 }}>
                <strong>{zoomChart.title}</strong>
                <button className="icon-btn" onClick={() => setZoomChart(null)}>
                  ✕ Close
                </button>
              </div>
              <img src={zoomChart.src} alt={zoomChart.title} />
              <small style={{ display: "block", marginTop: 8, color: "#cbd5e1" }}>{zoomChart.caption}</small>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
