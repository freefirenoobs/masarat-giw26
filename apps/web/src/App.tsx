import { useCallback, useEffect, useRef, useState } from "react";
import maplibregl from "maplibre-gl";
import {
  API_BASE,
  fetchHealth,
  fetchMapLayers,
  fetchShadedParking,
  fetchSiting,
  planRoute,
  reverseGeocode,
  searchPlaces,
} from "./api";
import type {
  ActivityType,
  BasemapMode,
  HealthResponse,
  RoutePreference,
  RouteResponse,
  RunnerGoal,
  RunnerSettings,
  SearchPlace,
  ShadedParkingResponse,
  SitingResponse,
} from "./types";

const CAIRO_LANDMARKS: Array<{ id: string; label: string; center: [number, number]; zoom: number; bearing: number }> = [
  { id: "guc", label: "GUC Campus", center: [31.4425, 29.9885], zoom: 15.5, bearing: -20 },
  { id: "teseen", label: "Teseen & Point 90", center: [31.4915, 30.0215], zoom: 15.3, bearing: -15 },
  { id: "downtown", label: "Downtown & Nile", center: [31.2357, 30.0444], zoom: 15.2, bearing: -18 },
  { id: "giza", label: "Giza & Pyramids", center: [31.1342, 29.9792], zoom: 14.8, bearing: 25 },
  { id: "nac", label: "GIU / NAC", center: [31.734, 30.013], zoom: 14.8, bearing: -22 },
];

const QUICK_ROUTES: Array<{ label: string; a: SearchPlace; b: SearchPlace }> = [
  {
    label: "GUC -> Arabella",
    a: { name: "GUC Main Gate (Fifth Settlement)", subtitle: "New Cairo", coord: [31.4415, 29.9868] },
    b: { name: "Arabella Plaza / West Arabella", subtitle: "New Cairo", coord: [31.4342, 29.9935] },
  },
  {
    label: "GUC -> Point 90 Monorail",
    a: { name: "GUC Main Gate (Fifth Settlement)", subtitle: "New Cairo", coord: [31.4415, 29.9868] },
    b: { name: "Point 90 / AUC East Nile Monorail", subtitle: "Monorail • New Cairo", coord: [31.4945, 30.0206] },
  },
  {
    label: "Tahrir -> Cairo Tower",
    a: { name: "Tahrir Square / Sadat Metro", subtitle: "Downtown Cairo", coord: [31.2357, 30.0444] },
    b: { name: "Cairo Tower & Zamalek", subtitle: "Zamalek", coord: [31.2243, 30.0459] },
  },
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

function toPointFC(
  items: Array<{ id?: string; name_en?: string; name_ar?: string; mode?: string; operator?: string; coord: [number, number] }>
): GeoJSON.FeatureCollection {
  return {
    type: "FeatureCollection",
    features: (items || []).map((item, idx) => ({
      type: "Feature",
      properties: {
        id: item.id || String(idx),
        name: item.name_en || item.name_ar || "Cairo POI",
        name_ar: item.name_ar || "",
        mode: item.mode || "",
        operator: item.operator || "",
      },
      geometry: { type: "Point", coordinates: item.coord },
    })),
  };
}

function buildLegsFC(route: RouteResponse | null): GeoJSON.FeatureCollection {
  if (!route) return { type: "FeatureCollection", features: [] };
  const features: GeoJSON.Feature[] = [];
  for (const leg of route.legs || []) {
    if (!leg.coords || leg.coords.length < 2) continue;
    const isTransit = ["metro", "monorail", "bus", "brt", "microbus_hub"].includes(leg.mode);
    const isCar = ["car", "taxi_or_park_and_ride"].includes(leg.mode);
    features.push({
      type: "Feature",
      properties: {
        mode: leg.mode,
        color: isCar ? "#38bdf8" : isTransit ? "#f59e0b" : "#10b981",
      },
      geometry: { type: "LineString", coordinates: leg.coords },
    });
  }
  if (!features.length && route.geojson) {
    features.push({
      ...route.geojson,
      properties: { color: "#10b981" },
    });
  }
  return { type: "FeatureCollection", features };
}

function modeIcon(mode: string): string {
  switch (mode) {
    case "walk":
    case "brisk_walk":
      return "🚶";
    case "run":
      return "🏃";
    case "ebike":
      return "🚲";
    case "escooter":
      return "🛴";
    case "car":
    case "taxi_or_park_and_ride":
      return "🚗";
    default:
      return "🚆";
  }
}

export default function App() {
  const mapEl = useRef<HTMLDivElement | null>(null);
  const mapRef = useRef<maplibregl.Map | null>(null);
  const layersDataRef = useRef<any>(null);
  const routeRef = useRef<RouteResponse | null>(null);
  const originMarkerRef = useRef<maplibregl.Marker | null>(null);
  const destMarkerRef = useRef<maplibregl.Marker | null>(null);

  const initial3D = new URLSearchParams(window.location.search).get("view") !== "2d";
  const [is3D, setIs3D] = useState<boolean>(initial3D);
  const [basemap, setBasemap] = useState<BasemapMode>("dark");
  const [activeLandmark, setActiveLandmark] = useState<string>("guc");
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [tab, setTab] = useState<"route" | "parking" | "siting">("route");
  const [hour, setHour] = useState<number>(14);

  // Google-Maps-style Origin & Destination state
  const [origin, setOrigin] = useState<SearchPlace>(QUICK_ROUTES[0].a);
  const [dest, setDest] = useState<SearchPlace>(QUICK_ROUTES[0].b);
  const [originQuery, setOriginQuery] = useState<string>(QUICK_ROUTES[0].a.name);
  const [destQuery, setDestQuery] = useState<string>(QUICK_ROUTES[0].b.name);
  const [originResults, setOriginResults] = useState<SearchPlace[]>([]);
  const [destResults, setDestResults] = useState<SearchPlace[]>([]);
  const [pickMode, setPickMode] = useState<"origin" | "dest" | null>(null);
  const [gpsStatus, setGpsStatus] = useState<string>("");

  const [preference, setPreference] = useState<RoutePreference>("shaded");
  const [activity, setActivity] = useState<ActivityType>("auto");
  const [runnerSettings, setRunnerSettings] = useState<RunnerSettings>({
    goal: "easy_jog",
    avoid_traffic: true,
    prefer_shade: true,
    hydration_interval_km: 2.0,
  });
  const [route, setRoute] = useState<RouteResponse | null>(null);
  const [routeLoading, setRouteLoading] = useState<boolean>(false);

  const [parkStart, setParkStart] = useState<number>(10);
  const [parkEnd, setParkEnd] = useState<number>(15);
  const [parking, setParking] = useState<ShadedParkingResponse | null>(null);
  const [siting, setSiting] = useState<SitingResponse | null>(null);

  const tilesReadyRef = useRef<boolean>(true);
  const is3DRef = useRef<boolean>(initial3D);
  const pickModeRef = useRef<"origin" | "dest" | null>(null);
  is3DRef.current = is3D;
  pickModeRef.current = pickMode;

  useEffect(() => {
    fetchHealth()
      .then((h) => {
        setHealth(h);
        tilesReadyRef.current = Boolean(h.greater_cairo_tiles_ready);
      })
      .catch(() => {});
  }, []);

  // Debounced Google-Maps autocomplete for Origin
  useEffect(() => {
    if (originQuery === origin.name || originQuery.trim().length < 2) {
      setOriginResults([]);
      return;
    }
    const timer = setTimeout(() => {
      searchPlaces(originQuery).then(setOriginResults).catch(() => setOriginResults([]));
    }, 240);
    return () => clearTimeout(timer);
  }, [originQuery, origin.name]);

  // Debounced Google-Maps autocomplete for Destination
  useEffect(() => {
    if (destQuery === dest.name || destQuery.trim().length < 2) {
      setDestResults([]);
      return;
    }
    const timer = setTimeout(() => {
      searchPlaces(destQuery).then(setDestResults).catch(() => setDestResults([]));
    }, 240);
    return () => clearTimeout(timer);
  }, [destQuery, dest.name]);

  const syncEndpointMarkers = useCallback((o: [number, number], d: [number, number]) => {
    const map = mapRef.current;
    if (!map) return;
    if (!originMarkerRef.current) {
      originMarkerRef.current = new maplibregl.Marker({ color: "#10b981" }).setLngLat(o).addTo(map);
    } else {
      originMarkerRef.current.setLngLat(o);
    }
    if (!destMarkerRef.current) {
      destMarkerRef.current = new maplibregl.Marker({ color: "#ef4444" }).setLngLat(d).addTo(map);
    } else {
      destMarkerRef.current.setLngLat(d);
    }
  }, []);

  // Re-attach Masarat 3D & transit layers whenever map style loads or switches
  const attachMasaratLayers = useCallback((force = false) => {
    const map = mapRef.current;
    if (!map) return;
    if (!force && !map.isStyleLoaded()) {
      // Inline raster styles (e.g. Esri Satellite) report isStyleLoaded()=false while tiles stream
      if (!map.getStyle()?.layers?.length) return;
    }

    const data = layersDataRef.current;
    const vis = is3DRef.current ? "visible" : "none";

    // 1. Dynamic 3D Sun Shadows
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

    // 2. Greater Cairo Full 3D Buildings Vector Tiles (1.32M Bing + Google + OSM buildings)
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
    } else if (data?.buildings?.features?.length && !map.getSource("buildings")) {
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

    // 3. Real Greater Cairo Transit Stops (229 Metro/Monorail/Bus), Water Fountains (144), Shaded Parking
    if (data?.transit_stops?.length && !map.getSource("transit-stops")) {
      map.addSource("transit-stops", { type: "geojson", data: toPointFC(data.transit_stops) });
      map.addLayer({
        id: "transit-stops-circle",
        type: "circle",
        source: "transit-stops",
        paint: {
          "circle-radius": ["interpolate", ["linear"], ["zoom"], 10, 3.5, 14, 6.5],
          "circle-color": "#f97316",
          "circle-stroke-width": 1.8,
          "circle-stroke-color": "#0f172a",
        },
      });
    }
    if (data?.hydration_pois?.length && !map.getSource("water-pois")) {
      map.addSource("water-pois", { type: "geojson", data: toPointFC(data.hydration_pois) });
      map.addLayer({
        id: "water-pois-circle",
        type: "circle",
        source: "water-pois",
        minzoom: 12,
        paint: {
          "circle-radius": 5,
          "circle-color": "#06b6d4",
          "circle-stroke-width": 1.6,
          "circle-stroke-color": "#0f172a",
        },
      });
    }
    if (data?.parking_bays?.length && !map.getSource("parking-bays")) {
      map.addSource("parking-bays", { type: "geojson", data: toPointFC(data.parking_bays) });
      map.addLayer({
        id: "parking-bays-circle",
        type: "circle",
        source: "parking-bays",
        paint: {
          "circle-radius": 6,
          "circle-color": "#a855f7",
          "circle-stroke-width": 2,
          "circle-stroke-color": "#0f172a",
        },
      });
    }

    // 4. Multi-Leg Real-Road Active Route
    const legsFC = buildLegsFC(routeRef.current);
    if (!map.getSource("active-route")) {
      map.addSource("active-route", { type: "geojson", data: legsFC });
      map.addLayer({
        id: "active-route-casing",
        type: "line",
        source: "active-route",
        layout: { "line-join": "round", "line-cap": "round" },
        paint: { "line-color": "#020617", "line-width": 9, "line-opacity": 0.78 },
      });
      map.addLayer({
        id: "active-route-line",
        type: "line",
        source: "active-route",
        layout: { "line-join": "round", "line-cap": "round" },
        paint: { "line-color": ["coalesce", ["get", "color"], "#10b981"], "line-width": 5 },
      });
    } else {
      (map.getSource("active-route") as maplibregl.GeoJSONSource).setData(legsFC);
    }
  }, []);

  // Initialize MapLibre GL JS 3D map
  useEffect(() => {
    if (!mapEl.current || mapRef.current) return;
    const map = new maplibregl.Map({
      container: mapEl.current,
      center: [31.4425, 29.9885],
      zoom: 15.2,
      pitch: initial3D ? 56 : 0,
      bearing: initial3D ? -20 : 0,
      style: getMapStyle("dark"),
      antialias: true,
    });
    map.addControl(new maplibregl.NavigationControl(), "top-right");
    map.on("style.load", () => attachMasaratLayers(true));

    // Click-on-map handler: drop A/B pin or inspect Transit/Water/Parking POI popup
    map.on("click", (e) => {
      const mode = pickModeRef.current;
      if (mode) {
        const coord: [number, number] = [Number(e.lngLat.lng.toFixed(6)), Number(e.lngLat.lat.toFixed(6))];
        setPickMode(null);
        reverseGeocode(coord[0], coord[1])
          .then((res) => {
            const place: SearchPlace = { name: res.label, subtitle: "Map Pin", coord };
            if (mode === "origin") {
              setOrigin(place);
              setOriginQuery(place.name);
            } else {
              setDest(place);
              setDestQuery(place.name);
            }
          })
          .catch(() => {
            const place: SearchPlace = { name: `Pin (${coord[1].toFixed(4)}, ${coord[0].toFixed(4)})`, subtitle: "Map Pin", coord };
            if (mode === "origin") {
              setOrigin(place);
              setOriginQuery(place.name);
            } else {
              setDest(place);
              setDestQuery(place.name);
            }
          });
        return;
      }

      const clickableLayers = ["transit-stops-circle", "water-pois-circle", "parking-bays-circle"].filter((id) =>
        map.getLayer(id)
      );
      if (!clickableLayers.length) return;
      const feats = map.queryRenderedFeatures(e.point, { layers: clickableLayers });
      if (!feats.length) return;
      const props = feats[0].properties || {};
      const coords = (feats[0].geometry as GeoJSON.Point).coordinates as [number, number];
      new maplibregl.Popup({ offset: 12 })
        .setLngLat(coords)
        .setHTML(
          `<strong>${props.name || "Cairo POI"}</strong>${props.name_ar ? `<div style="color:#94a3b8">${props.name_ar}</div>` : ""}${
            props.operator ? `<div style="color:#38bdf8;margin-top:3px">${String(props.mode || "").toUpperCase()} • ${props.operator}</div>` : ""
          }`
        )
        .addTo(map);
    });

    mapRef.current = map;
    return () => {
      map.remove();
      mapRef.current = null;
    };
  }, [attachMasaratLayers, initial3D]);

  const handleBasemapChange = (mode: BasemapMode) => {
    setBasemap(mode);
    const map = mapRef.current;
    if (!map) return;
    map.setStyle(getMapStyle(mode));
    map.once("style.load", () => attachMasaratLayers(true));
    map.once("idle", () => attachMasaratLayers(true));
  };

  // Refresh dynamic 3D shadows & Greater Cairo POIs whenever sun hour changes
  useEffect(() => {
    const includeBuildings = !tilesReadyRef.current;
    fetchMapLayers(hour, 7, includeBuildings).then((data) => {
      layersDataRef.current = data;
      attachMasaratLayers();
    });
  }, [hour, attachMasaratLayers]);

  // Compute real-road route whenever Origin / Destination / Mode / Runner Settings / Hour changes
  useEffect(() => {
    if (tab !== "route") return;
    syncEndpointMarkers(origin.coord, dest.coord);
    setRouteLoading(true);

    planRoute({
      origin: origin.coord,
      destination: dest.coord,
      preference,
      activity,
      hour,
      runner_settings: activity === "run" ? runnerSettings : undefined,
    })
      .then((res) => {
        setRoute(res);
        routeRef.current = res;
        attachMasaratLayers();

        // Smoothly fit camera to show the full real-road route
        const coords = res.geojson?.geometry?.coordinates || [];
        const map = mapRef.current;
        if (map && coords.length >= 2) {
          const bounds = new maplibregl.LngLatBounds(coords[0] as [number, number], coords[0] as [number, number]);
          for (const c of coords) bounds.extend(c as [number, number]);
          map.fitBounds(bounds, {
            padding: { top: 70, bottom: 50, left: 45, right: 45 },
            maxZoom: 16.0,
            pitch: is3DRef.current ? 54 : 0,
            duration: 900,
          });
        }
      })
      .finally(() => setRouteLoading(false));
  }, [tab, origin, dest, preference, activity, hour, runnerSettings, attachMasaratLayers, syncEndpointMarkers]);

  // Smoothly toggle 2D flat map <-> 3D extruded buildings
  useEffect(() => {
    const map = mapRef.current;
    if (!map) return;
    map.easeTo({ pitch: is3D ? 56 : 0, bearing: is3D ? -20 : 0, duration: 450 });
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

  const handleUseMyLocation = () => {
    if (!navigator.geolocation) {
      setGpsStatus("GPS unavailable in this browser.");
      return;
    }
    setGpsStatus("Locating you...");
    navigator.geolocation.getCurrentPosition(
      (pos) => {
        const coord: [number, number] = [Number(pos.coords.longitude.toFixed(6)), Number(pos.coords.latitude.toFixed(6))];
        reverseGeocode(coord[0], coord[1])
          .then((res) => {
            const p: SearchPlace = { name: `My Location (${res.label})`, subtitle: "Live GPS", coord };
            setOrigin(p);
            setOriginQuery(p.name);
            setGpsStatus("");
          })
          .catch(() => {
            const p: SearchPlace = { name: "My Current Location", subtitle: "Live GPS", coord };
            setOrigin(p);
            setOriginQuery(p.name);
            setGpsStatus("");
          });
      },
      () => setGpsStatus("Allow location permission or pick Point A on the map."),
      { enableHighAccuracy: true, timeout: 8000 }
    );
  };

  const swapEndpoints = () => {
    const prevO = origin;
    setOrigin(dest);
    setDest(prevO);
    setOriginQuery(dest.name);
    setDestQuery(prevO.name);
  };

  const selectRecommendedMode = (mode: string) => {
    if (mode === "multimodal") {
      setPreference("multimodal");
      setActivity("walk");
    } else {
      if (preference === "multimodal") setPreference("shaded");
      setActivity(mode as ActivityType);
    }
  };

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
            <span>
              🏙️ <strong>{(totalCairoBuildings / 1_000_000).toFixed(2)}M</strong> 3D Buildings
            </span>
            <span>
              🚆 <strong>{health?.transit_stops_loaded || 0}</strong> Stations • 💧 <strong>{health?.hydration_pois_loaded || 0}</strong> Water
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
            <span><span className="legend-dot" style={{ background: "#f97316" }} />Metro/Monorail/Bus</span>
            <span><span className="legend-dot" style={{ background: "#06b6d4" }} />Water</span>
            <span><span className="legend-dot" style={{ background: "#a855f7" }} />Shaded Park</span>
            <span><span className="legend-dot" style={{ background: "#10b981" }} />Active Route</span>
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
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 6 }}>
                <label style={{ margin: 0 }}>Start & Destination (Search Any Place in Cairo)</label>
                <button className="icon-btn" onClick={swapEndpoints} title="Swap A & B">⇅ Swap</button>
              </div>

              {/* Origin Search Box + GPS + Map Pick */}
              <div className="search-wrap">
                <div className="search-row">
                  <input
                    className="search-input"
                    value={originQuery}
                    onChange={(e) => setOriginQuery(e.target.value)}
                    placeholder="Start from (e.g. GUC, Maadi, Tahrir)..."
                  />
                  <button className="icon-btn" onClick={handleUseMyLocation} title="Use My GPS Location">📍 GPS</button>
                  <button
                    className={`icon-btn ${pickMode === "origin" ? "active" : ""}`}
                    onClick={() => setPickMode(pickMode === "origin" ? null : "origin")}
                    title="Click map to drop Start Pin A"
                  >
                    Pin A
                  </button>
                </div>
                {originResults.length > 0 && (
                  <div className="search-dropdown">
                    {originResults.map((p, idx) => (
                      <button
                        key={idx}
                        className="search-item"
                        onClick={() => {
                          setOrigin(p);
                          setOriginQuery(p.name);
                          setOriginResults([]);
                        }}
                      >
                        <strong>{p.name}</strong>
                        <small>{p.subtitle}</small>
                      </button>
                    ))}
                  </div>
                )}
              </div>

              {/* Destination Search Box + Map Pick */}
              <div className="search-wrap">
                <div className="search-row">
                  <input
                    className="search-input"
                    value={destQuery}
                    onChange={(e) => setDestQuery(e.target.value)}
                    placeholder="Go to (e.g. Point 90, Pyramids, CFC, GIU)..."
                  />
                  <button
                    className={`icon-btn ${pickMode === "dest" ? "active" : ""}`}
                    onClick={() => setPickMode(pickMode === "dest" ? null : "dest")}
                    title="Click map to drop Destination Pin B"
                  >
                    Pin B
                  </button>
                </div>
                {destResults.length > 0 && (
                  <div className="search-dropdown">
                    {destResults.map((p, idx) => (
                      <button
                        key={idx}
                        className="search-item"
                        onClick={() => {
                          setDest(p);
                          setDestQuery(p.name);
                          setDestResults([]);
                        }}
                      >
                        <strong>{p.name}</strong>
                        <small>{p.subtitle}</small>
                      </button>
                    ))}
                  </div>
                )}
              </div>

              {gpsStatus && <small style={{ color: "#fbbf24", display: "block", marginBottom: 6 }}>{gpsStatus}</small>}

              {/* Quick Demo Corridor Chips */}
              <div style={{ display: "flex", gap: 5, flexWrap: "wrap", marginBottom: 8 }}>
                {QUICK_ROUTES.map((qr) => (
                  <button
                    key={qr.label}
                    className="icon-btn"
                    style={{ fontSize: 10.5, padding: "4px 7px" }}
                    onClick={() => {
                      setOrigin(qr.a);
                      setDest(qr.b);
                      setOriginQuery(qr.a.name);
                      setDestQuery(qr.b.name);
                      setActivity("auto");
                    }}
                  >
                    {qr.label}
                  </button>
                ))}
              </div>

              {/* Smart Recommended Mode Cards */}
              <label>Smart Mode Advisor (Click Any Mode to Route)</label>
              <div className="mode-grid">
                {(route?.mode_recommendations || []).map((m) => {
                  const isActive =
                    (m.mode === "multimodal" && route?.preference === "multimodal") ||
                    (m.mode !== "multimodal" && route?.preference !== "multimodal" && route?.activity === m.mode);
                  return (
                    <button
                      key={m.mode}
                      className={`mode-card ${isActive ? "active" : ""} ${m.recommended ? "rec" : ""}`}
                      onClick={() => selectRecommendedMode(m.mode)}
                      title={m.reason}
                    >
                      {m.recommended && <div className="rec-tag">BEST</div>}
                      <div style={{ fontWeight: 700 }}>{modeIcon(m.mode)} {m.label.split(" (")[0]}</div>
                      <div style={{ color: "#34d399", fontWeight: 700 }}>{m.duration_min} min</div>
                      <small style={{ color: "#94a3b8" }}>{m.est_egp > 0 ? `~${m.est_egp} EGP` : "Free"}</small>
                    </button>
                  );
                })}
              </div>

              {/* Dedicated Runner Mode Settings Panel */}
              {activity === "run" && (
                <div className="runner-panel">
                  <strong style={{ fontSize: 12, color: "#34d399" }}>🏃 Runner Mode Settings</strong>
                  <label style={{ marginTop: 6 }}>Run Workout Type</label>
                  <select
                    value={runnerSettings.goal}
                    onChange={(e) => setRunnerSettings({ ...runnerSettings, goal: e.target.value as RunnerGoal })}
                  >
                    <option value="easy_jog">Easy Shaded Jog (8.2 km/h)</option>
                    <option value="tempo">Tempo Clean-Air Run (11.2 km/h)</option>
                    <option value="intervals">HIIT / Speed Intervals (12.5 km/h)</option>
                    <option value="cool_recovery">Max-Shade Cool Recovery (7.4 km/h)</option>
                  </select>
                  <div className="toggle-row">
                    <label>
                      <input
                        type="checkbox"
                        checked={runnerSettings.prefer_shade}
                        onChange={(e) => setRunnerSettings({ ...runnerSettings, prefer_shade: e.target.checked })}
                      />
                      Max 3D Shade
                    </label>
                    <label>
                      <input
                        type="checkbox"
                        checked={runnerSettings.avoid_traffic}
                        onChange={(e) => setRunnerSettings({ ...runnerSettings, avoid_traffic: e.target.checked })}
                      />
                      Avoid Traffic Exhaust
                    </label>
                  </div>
                  <label style={{ marginTop: 6 }}>
                    Hydration Reminder: Every <strong>{runnerSettings.hydration_interval_km.toFixed(1)} km</strong>
                  </label>
                  <input
                    type="range"
                    min={1.0}
                    max={4.0}
                    step={0.5}
                    value={runnerSettings.hydration_interval_km}
                    onChange={(e) => setRunnerSettings({ ...runnerSettings, hydration_interval_km: Number(e.target.value) })}
                  />
                  {route?.runner_summary && (
                    <div style={{ marginTop: 6, fontSize: 11.5, color: "#a7f3d0" }}>
                      Pace: <strong>{route.runner_summary.pace_min_per_km} min/km</strong> • Water needed:{" "}
                      <strong>{route.runner_summary.est_hydration_ml} ml</strong> ({route.runner_summary.hydration_stops_needed} stop)
                    </div>
                  )}
                </div>
              )}

              <label style={{ marginTop: 8 }}>Routing Priority</label>
              <div className="pills">
                {(["shaded", "fastest", "clean_air", "multimodal"] as RoutePreference[]).map((p) => (
                  <button
                    key={p}
                    className={preference === p ? "active" : ""}
                    onClick={() => {
                      setPreference(p);
                      if (p !== "multimodal" && activity === "auto") setActivity("walk");
                    }}
                  >
                    {p.replace("_", " ").toUpperCase()}
                  </button>
                ))}
              </div>
            </div>

            {route && (
              <div className="card">
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 6, marginBottom: 6 }}>
                  <span style={{ color: "#34d399", fontWeight: 600, fontSize: 12.5 }}>
                    {routeLoading ? "Routing on real Cairo roads..." : route.recommendation_banner}
                  </span>
                </div>
                {route.real_road_routing && (
                  <small style={{ color: "#7dd3fc", display: "block", marginBottom: 8 }}>
                    ✓ Snapped to real OpenStreetMap Cairo roads ({route.total_distance_km} km)
                  </small>
                )}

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

                {/* Step-by-step legs */}
                <div style={{ marginTop: 8 }}>
                  {route.legs.map((leg, i) => (
                    <div key={i} className="leg-item">
                      <strong>{modeIcon(leg.mode)} {leg.label}</strong>
                      <div style={{ color: "#94a3b8" }}>
                        {(leg.distance_m / 1000).toFixed(2)} km • {leg.duration_min} min
                        {leg.fare_egp ? ` • ~${leg.fare_egp} EGP` : ""}
                      </div>
                    </div>
                  ))}
                </div>

                {route.nearest_water_fountain && (
                  <p style={{ marginTop: 8, marginBottom: 0, fontSize: 12 }}>
                    <strong>💧 Nearest Water:</strong> {route.nearest_water_fountain.name_en} ({route.nearest_water_fountain.distance_from_route_m} m off route)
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
        {pickMode && (
          <div className="map-pick-banner">
            Click anywhere on the Greater Cairo map to set {pickMode === "origin" ? "Start Pin A" : "Destination Pin B"}
          </div>
        )}
        <main ref={mapEl} className="map-container" />
      </div>
    </div>
  );
}
