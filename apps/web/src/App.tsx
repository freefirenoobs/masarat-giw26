import { useCallback, useEffect, useRef, useState } from "react";
import maplibregl from "maplibre-gl";
import { API_BASE, fetchHealth, fetchMapLayers, fetchShadedParking, fetchSiting, planRoute } from "./api";
import type {
  ActivityType,
  BasemapMode,
  HealthResponse,
  PresetPoint,
  RoutePreference,
  RouteResponse,
  ShadedParkingResponse,
  SitingResponse,
} from "./types";

const CAIRO_LANDMARKS: Array<{ id: string; label: string; center: [number, number]; zoom: number; bearing: number }> = [
  { id: "guc", label: "GUC Campus", center: [31.4425, 29.9885], zoom: 15.5, bearing: -20 },
  { id: "teseen", label: "Teseen & Point 90", center: [31.4915, 30.0215], zoom: 15.3, bearing: -15 },
  { id: "downtown", label: "Downtown & Nile", center: [31.2357, 30.0444], zoom: 15.2, bearing: -18 },
  { id: "giza", label: "Giza & Pyramids", center: [31.1342, 29.9792], zoom: 14.8, bearing: 25 },
  { id: "nac", label: "GIU / NAC", center: [31.7340, 30.0130], zoom: 14.8, bearing: -22 },
];

function getMapStyle(mode: BasemapMode): string | maplibregl.StyleSpecification {
  if (mode === "street") return "https://tiles.openfreemap.org/styles/liberty";
  if (mode === "dark") return "https://tiles.openfreemap.org/styles/fiord";
  return {
    version: 8,
    sources: {
      "esri-satellite": {
        type: "raster",
        tiles: [
          "https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}",
        ],
        tileSize: 256,
        maxzoom: 18,
        attribution: "Imagery © Esri, Maxar, Earthstar Geographics",
      },
    },
    layers: [{ id: "esri-satellite-layer", type: "raster", source: "esri-satellite" }],
  };
}

function toPointFC(items: Array<{ id?: string; name_en?: string; coord: [number, number] }>): GeoJSON.FeatureCollection {
  return {
    type: "FeatureCollection",
    features: (items || []).map((item, idx) => ({
      type: "Feature",
      properties: { id: item.id || String(idx), name: item.name_en || "" },
      geometry: { type: "Point", coordinates: item.coord },
    })),
  };
}

/**
 * Masarat (masarat.app) — Unified 2D/3D Greater Cairo Navigator
 * Renders Greater Cairo 3D buildings (Overture Nov 2026: Bing + Google + Esri + OSM) via MVT vector tiles
 * plus real-time 3D building solar shadows, multimodal routing, shaded parking, and B2B siting.
 */
export default function App() {
  const mapEl = useRef<HTMLDivElement | null>(null);
  const mapRef = useRef<maplibregl.Map | null>(null);
  const layersDataRef = useRef<any>(null);
  const routeGeojsonRef = useRef<GeoJSON.Feature<GeoJSON.LineString> | null>(null);

  const initial3D = new URLSearchParams(window.location.search).get("view") !== "2d";
  const [is3D, setIs3D] = useState<boolean>(initial3D);
  const [basemap, setBasemap] = useState<BasemapMode>("dark");
  const [activeLandmark, setActiveLandmark] = useState<string>("guc");
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [tab, setTab] = useState<"route" | "parking" | "siting">("route");
  const [hour, setHour] = useState<number>(14);
  const [presets, setPresets] = useState<PresetPoint[]>([]);
  const [origIdx, setOrigIdx] = useState<number>(0);
  const [destIdx, setDestIdx] = useState<number>(1);
  const [preference, setPreference] = useState<RoutePreference>("shaded");
  const [activity, setActivity] = useState<ActivityType>("walk");
  const [route, setRoute] = useState<RouteResponse | null>(null);

  const [parkStart, setParkStart] = useState<number>(10);
  const [parkEnd, setParkEnd] = useState<number>(15);
  const [parking, setParking] = useState<ShadedParkingResponse | null>(null);
  const [siting, setSiting] = useState<SitingResponse | null>(null);

  const tilesReadyRef = useRef<boolean>(true);
  const is3DRef = useRef<boolean>(initial3D);
  is3DRef.current = is3D;

  // Fetch API health & Greater Cairo 3D tile status once on mount
  useEffect(() => {
    fetchHealth()
      .then((h) => {
        setHealth(h);
        tilesReadyRef.current = Boolean(h.greater_cairo_tiles_ready);
      })
      .catch(() => {});
  }, []);

  // Re-attach Masarat custom vector/GeoJSON layers on any style load
  const attachMasaratLayers = useCallback(() => {
    const map = mapRef.current;
    if (!map || !map.isStyleLoaded()) return;

    const data = layersDataRef.current;
    const vis = is3DRef.current ? "visible" : "none";

    // 1. Dynamic 3D Sun Shadows (real corridor buildings)
    if (data?.shadows) {
      if (!map.getSource("shadows")) {
        map.addSource("shadows", { type: "geojson", data: data.shadows });
        map.addLayer({
          id: "shadows-fill",
          type: "fill",
          source: "shadows",
          paint: { "fill-color": "#020617", "fill-opacity": 0.48 },
        });
      } else {
        (map.getSource("shadows") as maplibregl.GeoJSONSource).setData(data.shadows);
      }
    }

    // 2. Greater Cairo Full 3D Buildings Vector Tiles (Overture Nov 2026: Bing + Google + Esri + OSM)
    if (tilesReadyRef.current) {
      if (!map.getSource("cairo-3d-tiles")) {
        map.addSource("cairo-3d-tiles", {
          type: "vector",
          tiles: [`${API_BASE}/api/v1/tiles/buildings/{z}/{x}/{y}.pbf`],
          minzoom: 13,
          maxzoom: 15,
        });
        map.addLayer({
          id: "cairo-buildings-3d",
          type: "fill-extrusion",
          source: "cairo-3d-tiles",
          "source-layer": "buildings",
          minzoom: 13,
          layout: { visibility: vis },
          paint: {
            "fill-extrusion-color": [
              "interpolate",
              ["linear"],
              ["coalesce", ["get", "h"], 12],
              6, "#38bdf8",
              16, "#60a5fa",
              28, "#818cf8",
              50, "#f59e0b",
            ],
            "fill-extrusion-height": ["coalesce", ["get", "h"], 12],
            "fill-extrusion-base": ["coalesce", ["get", "m"], 0],
            "fill-extrusion-opacity": 0.86,
          },
        });
      }
    } else if (data?.buildings?.features?.length) {
      // Fallback GeoJSON buildings for local offline dev without MBTiles
      if (!map.getSource("buildings")) {
        map.addSource("buildings", { type: "geojson", data: data.buildings });
        map.addLayer({
          id: "buildings-3d",
          type: "fill-extrusion",
          source: "buildings",
          layout: { visibility: vis },
          paint: {
            "fill-extrusion-color": "#38bdf8",
            "fill-extrusion-height": ["get", "height_m"],
            "fill-extrusion-opacity": 0.85,
          },
        });
      }
    }

    // 3. Transit Stops, Water Fountains, and Shaded Parking Bays
    if (data?.transit_stops?.length && !map.getSource("transit-stops")) {
      map.addSource("transit-stops", { type: "geojson", data: toPointFC(data.transit_stops) });
      map.addLayer({
        id: "transit-stops-circle",
        type: "circle",
        source: "transit-stops",
        paint: { "circle-radius": 6, "circle-color": "#f97316", "circle-stroke-width": 2, "circle-stroke-color": "#0f172a" },
      });
    }
    if (data?.hydration_pois?.length && !map.getSource("water-pois")) {
      map.addSource("water-pois", { type: "geojson", data: toPointFC(data.hydration_pois) });
      map.addLayer({
        id: "water-pois-circle",
        type: "circle",
        source: "water-pois",
        paint: { "circle-radius": 5.5, "circle-color": "#06b6d4", "circle-stroke-width": 2, "circle-stroke-color": "#0f172a" },
      });
    }
    if (data?.parking_bays?.length && !map.getSource("parking-bays")) {
      map.addSource("parking-bays", { type: "geojson", data: toPointFC(data.parking_bays) });
      map.addLayer({
        id: "parking-bays-circle",
        type: "circle",
        source: "parking-bays",
        paint: { "circle-radius": 6, "circle-color": "#a855f7", "circle-stroke-width": 2, "circle-stroke-color": "#0f172a" },
      });
    }

    // 4. Active Route Line
    if (routeGeojsonRef.current) {
      if (!map.getSource("active-route")) {
        map.addSource("active-route", { type: "geojson", data: routeGeojsonRef.current });
        map.addLayer({
          id: "active-route-casing",
          type: "line",
          source: "active-route",
          paint: { "line-color": "#064e3b", "line-width": 10, "line-opacity": 0.7 },
        });
        map.addLayer({
          id: "active-route-line",
          type: "line",
          source: "active-route",
          paint: { "line-color": "#10b981", "line-width": 5 },
        });
      } else {
        (map.getSource("active-route") as maplibregl.GeoJSONSource).setData(routeGeojsonRef.current);
      }
    }
  }, []);

  // Initialize MapLibre GL JS 3D map centered on GUC Campus & Fifth Settlement
  useEffect(() => {
    if (!mapEl.current || mapRef.current) return;
    const map = new maplibregl.Map({
      container: mapEl.current,
      center: [31.4425, 29.9885],
      zoom: 15.4,
      pitch: initial3D ? 56 : 0,
      bearing: initial3D ? -20 : 0,
      style: getMapStyle("dark"),
      antialias: true,
    });
    map.addControl(new maplibregl.NavigationControl(), "top-right");
    map.on("style.load", attachMasaratLayers);
    mapRef.current = map;
    return () => {
      map.remove();
      mapRef.current = null;
    };
  }, [attachMasaratLayers, initial3D]);

  // Switch basemap cleanly while preserving camera & Masarat 3D layers
  const handleBasemapChange = (mode: BasemapMode) => {
    setBasemap(mode);
    const map = mapRef.current;
    if (map) {
      map.setStyle(getMapStyle(mode));
    }
  };

  // Refresh dynamic 3D shadows & POIs whenever sun hour changes
  useEffect(() => {
    const includeBuildings = !tilesReadyRef.current;
    fetchMapLayers(hour, 7, includeBuildings).then((data) => {
      layersDataRef.current = data;
      if (data.presets?.length) setPresets(data.presets);
      attachMasaratLayers();
    });
  }, [hour, attachMasaratLayers]);

  // Compute route when Route tab inputs change
  useEffect(() => {
    if (tab !== "route" || presets.length < 2) return;
    const o = presets[origIdx]?.coord;
    const d = presets[destIdx]?.coord;
    if (!o || !d) return;

    planRoute({ origin: o, destination: d, preference, activity, hour }).then((res) => {
      setRoute(res);
      if (res.geojson) {
        routeGeojsonRef.current = res.geojson;
        attachMasaratLayers();
      }
    });
  }, [tab, presets, origIdx, destIdx, preference, activity, hour, attachMasaratLayers]);

  // Smoothly toggle 2D flat map <-> 3D extruded buildings
  useEffect(() => {
    const map = mapRef.current;
    if (!map) return;
    map.easeTo({
      pitch: is3D ? 56 : 0,
      bearing: is3D ? -20 : 0,
      duration: 450,
    });
    const vis = is3D ? "visible" : "none";
    if (map.getLayer("cairo-buildings-3d")) map.setLayoutProperty("cairo-buildings-3d", "visibility", vis);
    if (map.getLayer("buildings-3d")) map.setLayoutProperty("buildings-3d", "visibility", vis);
  }, [is3D]);

  useEffect(() => {
    if (tab === "parking") fetchShadedParking(parkStart, parkEnd).then(setParking);
  }, [tab, parkStart, parkEnd]);

  useEffect(() => {
    if (tab === "siting") fetchSiting("all").then(setSiting);
  }, [tab]);

  const flyToLandmark = (lm: (typeof CAIRO_LANDMARKS)[number]) => {
    setActiveLandmark(lm.id);
    mapRef.current?.flyTo({
      center: lm.center,
      zoom: lm.zoom,
      pitch: is3D ? 58 : 0,
      bearing: is3D ? lm.bearing : 0,
      duration: 1400,
    });
  };

  const totalCairoBuildings = health?.greater_cairo_stats?.total_buildings;

  return (
    <div className="layout">
      <aside className="sidebar">
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 8 }}>
          <div>
            <h2 style={{ margin: 0 }}>Masarat</h2>
            <small style={{ color: "#94a3b8" }}>masarat.app — Greater Cairo 3D Navigator</small>
          </div>
          <button
            onClick={() => setIs3D((v) => !v)}
            style={{
              padding: "6px 10px",
              borderRadius: 8,
              border: "1px solid #38bdf8",
              background: is3D ? "#0284c7" : "#1e293b",
              color: "#f8fafc",
              fontWeight: 700,
              fontSize: 12,
              cursor: "pointer",
            }}
          >
            {is3D ? "3D View" : "2D Map"}
          </button>
        </div>

        {totalCairoBuildings ? (
          <div className="badge-pill">
            <span>🏙️</span>
            <span>
              <strong>{(totalCairoBuildings / 1_000_000).toFixed(2)}M</strong> Greater Cairo 3D Buildings (Bing + Google + OSM)
            </span>
          </div>
        ) : null}

        <div className="card">
          <label>Basemap Layer</label>
          <div className="pills-3">
            <button className={basemap === "dark" ? "active" : ""} onClick={() => handleBasemapChange("dark")}>Dark 3D</button>
            <button className={basemap === "street" ? "active" : ""} onClick={() => handleBasemapChange("street")}>Street 3D</button>
            <button className={basemap === "satellite" ? "active" : ""} onClick={() => handleBasemapChange("satellite")}>Esri Satellite</button>
          </div>
          <div className="legend-row">
            <span><span className="legend-dot" style={{ background: "#f97316" }} />Transit</span>
            <span><span className="legend-dot" style={{ background: "#06b6d4" }} />Water</span>
            <span><span className="legend-dot" style={{ background: "#a855f7" }} />Shaded Park</span>
            <span><span className="legend-dot" style={{ background: "#10b981" }} />Route</span>
          </div>
        </div>

        <div className="tabs">
          <button className={tab === "route" ? "active" : ""} onClick={() => setTab("route")}>Navigator</button>
          <button className={tab === "parking" ? "active" : ""} onClick={() => setTab("parking")}>Shaded Park</button>
          <button className={tab === "siting" ? "active" : ""} onClick={() => setTab("siting")}>B2B Siting</button>
        </div>

        <div className="card">
          <label>Cairo Sun & Shadow Hour: <strong>{hour}:00</strong></label>
          <input type="range" min={7} max={18} step={0.5} value={hour} onChange={(e) => setHour(Number(e.target.value))} />
        </div>

        {tab === "route" && (
          <>
            <div className="card">
              <label>Point A (Origin)</label>
              <select value={origIdx} onChange={(e) => setOrigIdx(Number(e.target.value))}>
                {presets.map((p, i) => <option key={p.id} value={i}>{p.name}</option>)}
              </select>
              <label style={{ marginTop: 8 }}>Point B (Destination)</label>
              <select value={destIdx} onChange={(e) => setDestIdx(Number(e.target.value))}>
                {presets.map((p, i) => <option key={p.id} value={i}>{p.name}</option>)}
              </select>
              <label style={{ marginTop: 8 }}>Route Mode</label>
              <div className="pills">
                {(["shaded", "fastest", "clean_air", "multimodal"] as RoutePreference[]).map((p) => (
                  <button key={p} className={preference === p ? "active" : ""} onClick={() => setPreference(p)}>
                    {p.replace("_", " ").toUpperCase()}
                  </button>
                ))}
              </div>
              <label style={{ marginTop: 8 }}>Activity</label>
              <select value={activity} onChange={(e) => setActivity(e.target.value as ActivityType)}>
                <option value="walk">Walking (3.5 METs)</option>
                <option value="brisk_walk">Brisk Walk (4.3 METs)</option>
                <option value="run">Running (8.3 METs)</option>
                <option value="escooter">E-Scooter / Rabbit (1.8 METs)</option>
              </select>
            </div>

            {route && (
              <div className="card">
                <div style={{ marginBottom: 8, color: "#34d399", fontWeight: 600 }}>{route.recommendation_banner}</div>
                <div className="metrics">
                  <div className="metric-box">
                    <small>Feels-Like (Route vs Sun)</small>
                    <div className="metric-val">{route.thermal_comfort.route_feels_like_c}°C</div>
                    <small>vs {route.thermal_comfort.feels_like_sun_c}°C in sun ({route.shade_percentage}% shade)</small>
                  </div>
                  <div className="metric-box">
                    <small>Calories Burned</small>
                    <div className="metric-val">{route.health_and_climate.calories_kcal} kcal</div>
                    <small>{route.health_and_climate.active_duration_min} min active</small>
                  </div>
                  <div className="metric-box">
                    <small>CO₂ Saved vs Car</small>
                    <div className="metric-val">{route.health_and_climate.co2_saved_grams} g</div>
                    <small>~{route.health_and_climate.egp_saved_vs_taxi} EGP saved</small>
                  </div>
                  <div className="metric-box">
                    <small>Clean-Air Index</small>
                    <div className="metric-val">{route.air_quality.clean_air_score}/100</div>
                    <small>{route.air_quality.rush_hour_active ? "Rush Hour" : "Off-Peak"}</small>
                  </div>
                </div>
                {route.nearest_water_fountain && (
                  <p style={{ marginTop: 10, marginBottom: 0 }}>
                    <strong>Nearest Water:</strong> {route.nearest_water_fountain.name_en} ({route.nearest_water_fountain.distance_from_route_m} m off route)
                  </p>
                )}
              </div>
            )}
          </>
        )}

        {tab === "parking" && (
          <div className="card">
            <label>Park From: {parkStart}:00 to {parkEnd}:00</label>
            <input type="range" min={7} max={17} value={parkStart} onChange={(e) => setParkStart(Number(e.target.value))} />
            <input type="range" min={parkStart + 1} max={20} value={parkEnd} onChange={(e) => setParkEnd(Number(e.target.value))} />
            {parking?.bays.map((b) => (
              <div key={b.id} className="metric-box" style={{ marginTop: 8 }}>
                <strong>{b.name_en}</strong> — <span style={{ color: "#34d399" }}>{b.shade_coverage_pct}% Shaded</span>
                <div><small>Window: {b.shaded_window} | Cabin ~{b.est_cabin_temp_c}°C (-{b.cabin_heat_reduction_c}°C)</small></div>
              </div>
            ))}
          </div>
        )}

        {tab === "siting" && (
          <div className="card">
            <strong>B2B / B2G Optimal Siting Hotspots</strong>
            {siting?.recommendations.slice(0, 6).map((s) => (
              <div key={s.id} className="metric-box" style={{ marginTop: 8 }}>
                <strong>{s.location_name}</strong> — <span style={{ color: "#34d399" }}>{s.priority_score}/100</span>
                <div><small>{s.target_b2b_client}: {s.rationale}</small></div>
              </div>
            ))}
          </div>
        )}
      </aside>
      <div className="map-stage">
        <div className="map-overlay-bar">
          {CAIRO_LANDMARKS.map((lm) => (
            <button
              key={lm.id}
              className={`map-chip ${activeLandmark === lm.id ? "active" : ""}`}
              onClick={() => flyToLandmark(lm)}
            >
              {lm.label}
            </button>
          ))}
        </div>
        <main ref={mapEl} className="map-container" />
      </div>
    </div>
  );
}
