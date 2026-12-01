import { useEffect, useRef, useState } from "react";
import maplibregl from "maplibre-gl";
import { fetchMapLayers, fetchShadedParking, fetchSiting, planRoute } from "./api";
import type {
  ActivityType,
  PresetPoint,
  RoutePreference,
  RouteResponse,
  ShadedParkingResponse,
  SitingResponse,
} from "./types";

/**
 * Masarat (masarat.app) — Main Interactive 2D/3D Map & Side Panel (Starter for Manual CS Dev A)
 * Single unified app with instant 2D Map <-> 3D View toggle (also supports ?view=2d or ?view=3d).
 * TODO (Manual CS Dev A):
 *  1. Add click-on-map origin/destination pin dropping alongside presets.
 *  2. Add Arabic/English bilingual toggle & Transit/Water/Parking popup tooltips.
 *  3. Add Flight-Recorder Offline Demo toggle for the Dec 16 GUC auditorium pitch.
 */
export default function App() {
  const mapEl = useRef<HTMLDivElement | null>(null);
  const mapRef = useRef<maplibregl.Map | null>(null);

  const initial3D = new URLSearchParams(window.location.search).get("view") !== "2d";
  const [is3D, setIs3D] = useState<boolean>(initial3D);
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

  // Initialize MapLibre GL JS 3D map with ODbL-clean OpenStreetMap tiles
  useEffect(() => {
    if (!mapEl.current || mapRef.current) return;
    const map = new maplibregl.Map({
      container: mapEl.current,
      center: [31.445, 29.995],
      zoom: 13.8,
      pitch: initial3D ? 52 : 0,
      bearing: initial3D ? -18 : 0,
      style: {
        version: 8,
        sources: {
          osm: {
            type: "raster",
            tiles: ["https://tile.openstreetmap.org/{z}/{x}/{y}.png"],
            tileSize: 256,
            attribution: "© OpenStreetMap contributors",
          },
        },
        layers: [{ id: "osm-tiles", type: "raster", source: "osm" }],
      },
    });
    map.addControl(new maplibregl.NavigationControl(), "top-right");
    mapRef.current = map;
    return () => {
      map.remove();
      mapRef.current = null;
    };
  }, []);

  // Refresh 3D buildings & dynamic shadows whenever hour slider moves
  useEffect(() => {
    fetchMapLayers(hour).then((data) => {
      if (data.presets?.length) setPresets(data.presets);
      const map = mapRef.current;
      if (!map) return;

      const applyLayers = () => {
        if (!map.getSource("shadows")) {
          map.addSource("shadows", { type: "geojson", data: data.shadows });
          map.addLayer({
            id: "shadows-fill",
            type: "fill",
            source: "shadows",
            paint: { "fill-color": "#0f172a", "fill-opacity": 0.45 },
          });
        } else {
          (map.getSource("shadows") as maplibregl.GeoJSONSource).setData(data.shadows);
        }

        if (!map.getSource("buildings")) {
          map.addSource("buildings", { type: "geojson", data: data.buildings });
          map.addLayer({
            id: "buildings-3d",
            type: "fill-extrusion",
            source: "buildings",
            paint: {
              "fill-extrusion-color": "#38bdf8",
              "fill-extrusion-height": ["get", "height_m"],
              "fill-extrusion-opacity": 0.85,
            },
          });
        }
      };

      if (map.isStyleLoaded()) applyLayers();
      else map.once("load", applyLayers);
    });
  }, [hour]);

  // Compute route when Route tab inputs change
  useEffect(() => {
    if (tab !== "route" || presets.length < 2) return;
    const o = presets[origIdx]?.coord;
    const d = presets[destIdx]?.coord;
    if (!o || !d) return;

    planRoute({ origin: o, destination: d, preference, activity, hour }).then((res) => {
      setRoute(res);
      const map = mapRef.current;
      if (!map || !res.geojson) return;
      if (!map.getSource("active-route")) {
        map.addSource("active-route", { type: "geojson", data: res.geojson });
        map.addLayer({
          id: "active-route-line",
          type: "line",
          source: "active-route",
          paint: { "line-color": "#10b981", "line-width": 6 },
        });
      } else {
        (map.getSource("active-route") as maplibregl.GeoJSONSource).setData(res.geojson);
      }
    });
  }, [tab, presets, origIdx, destIdx, preference, activity, hour]);

  // Smoothly toggle 2D flat map <-> 3D extruded buildings without reloading state
  useEffect(() => {
    const map = mapRef.current;
    if (!map) return;
    map.easeTo({
      pitch: is3D ? 52 : 0,
      bearing: is3D ? -18 : 0,
      duration: 450,
    });
    if (map.getLayer("buildings-3d")) {
      map.setLayoutProperty("buildings-3d", "visibility", is3D ? "visible" : "none");
    }
  }, [is3D]);

  useEffect(() => {
    if (tab === "parking") fetchShadedParking(parkStart, parkEnd).then(setParking);
  }, [tab, parkStart, parkEnd]);

  useEffect(() => {
    if (tab === "siting") fetchSiting("all").then(setSiting);
  }, [tab]);

  return (
    <div className="layout">
      <aside className="sidebar">
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 8 }}>
          <div>
            <h2 style={{ margin: 0 }}>Masarat</h2>
            <small style={{ color: "#94a3b8" }}>masarat.app — Shade, Health & Multimodal</small>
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
      <main ref={mapEl} className="map-container" />
    </div>
  );
}
