import { useCallback, useEffect, useRef, useState } from "react";
import maplibregl from "maplibre-gl";
import {
  API_BASE,
  fetchHealth,
  fetchMapLayers,
  fetchNearby,
  fetchShadedParking,
  fetchSiting,
  fetchTransitLines,
  planRoute,
  reverseGeocode,
  searchPlaces,
} from "./api";
import { buildViewportShadowsGeoJSON } from "./shadowEngine";
import { buildGizaPyramidsGeoJSON } from "./pyramids3d";
import JudgesHubModal from "./JudgesHubModal";
import {
  bearingDeg,
  evaluatePositionOnRoute,
  evaluateTurnStep,
  haversineMeters,
  speakInstruction,
} from "./liveNav";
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
  TransitLineInfo,
  WeatherMode,
} from "./types";

type SheetSnap = "peek" | "half" | "full";

const CAIRO_LANDMARKS: Array<{ id: string; label: string; center: [number, number]; zoom: number; bearing: number }> = [
  { id: "auc_tahrir", label: "AUC Tahrir", center: [31.2367, 30.0442], zoom: 15.8, bearing: -16 },
  { id: "guc", label: "GUC Campus", center: [31.4425, 29.9885], zoom: 15.5, bearing: -20 },
  { id: "teseen", label: "Teseen & Point 90", center: [31.4915, 30.0215], zoom: 15.3, bearing: -15 },
  { id: "downtown", label: "Downtown & Nile", center: [31.2357, 30.0444], zoom: 15.2, bearing: -18 },
  { id: "giza", label: "Giza & Pyramids", center: [31.1342, 29.9792], zoom: 14.8, bearing: 25 },
  { id: "nac", label: "GIU / NAC", center: [31.734, 30.013], zoom: 14.8, bearing: -22 },
];

const POPULAR_PLACES: SearchPlace[] = [
  { name: "AUC Tahrir Campus (Mohamed Mahmoud St)", subtitle: "University • Downtown Cairo", coord: [31.2367, 30.0428] },
  { name: "Talaat Harb Square (Cairo Bike Dock)", subtitle: "Downtown Shaded Arcades • Cairo", coord: [31.2383, 30.0478] },
  { name: "GUC Main Gate (Fifth Settlement)", subtitle: "University • New Cairo", coord: [31.4415, 29.9868] },
  { name: "Arabella Plaza / West Arabella", subtitle: "Commercial • Fifth Settlement", coord: [31.4342, 29.9935] },
  { name: "Point 90 / AUC East Nile Monorail", subtitle: "Monorail & Mall • New Cairo", coord: [31.4945, 30.0206] },
  { name: "Cairo Tower & Zamalek (Opera Metro)", subtitle: "Landmark • Zamalek", coord: [31.2243, 30.0459] },
  { name: "Cairo Festival City Mall (CFC)", subtitle: "Mall • New Cairo", coord: [31.408, 30.0285] },
  { name: "GIU Campus (New Capital)", subtitle: "University • NAC", coord: [31.718, 30.0095] },
];

const QUICK_ROUTES: Array<{ label: string; a: SearchPlace; b: SearchPlace }> = [
  { label: "AUC Tahrir -> Talaat Harb", a: POPULAR_PLACES[0], b: POPULAR_PLACES[1] },
  { label: "AUC Tahrir -> Cairo Tower", a: POPULAR_PLACES[0], b: POPULAR_PLACES[5] },
  { label: "GUC -> Arabella", a: POPULAR_PLACES[2], b: POPULAR_PLACES[3] },
  { label: "GUC -> Point 90 Monorail", a: POPULAR_PLACES[2], b: POPULAR_PLACES[4] },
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
  items: Array<{
    id?: string;
    name_en?: string;
    name_ar?: string;
    location_name?: string;
    mode?: string;
    operator?: string;
    target_b2b_client?: string;
    coord: [number, number];
  }>
): GeoJSON.FeatureCollection {
  return {
    type: "FeatureCollection",
    features: (items || []).map((item, idx) => ({
      type: "Feature",
      properties: {
        id: item.id || String(idx),
        name: item.name_en || item.location_name || item.name_ar || "Cairo POI",
        name_ar: item.name_ar || "",
        mode: item.mode || "",
        operator: item.operator || item.target_b2b_client || "",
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
    features.push({ ...route.geojson, properties: { color: "#10b981" } });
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

function shortLabel(name: string): string {
  return name.split(" (")[0].slice(0, 34);
}

export default function App() {
  const mapEl = useRef<HTMLDivElement | null>(null);
  const mapRef = useRef<maplibregl.Map | null>(null);
  const layersDataRef = useRef<any>(null);
  const sitingRef = useRef<SitingResponse | null>(null);
  const routeRef = useRef<RouteResponse | null>(null);
  const originMarkerRef = useRef<maplibregl.Marker | null>(null);
  const destMarkerRef = useRef<maplibregl.Marker | null>(null);
  const navMarkerRef = useRef<maplibregl.Marker | null>(null);
  const selectedTransitLineRef = useRef<TransitLineInfo | null>(null);
  const shadowTimerRef = useRef<number | null>(null);
  const arrowAnimRef = useRef<number | null>(null);
  const dragStartYRef = useRef<number | null>(null);
  const navWatchIdRef = useRef<number | null>(null);
  const navSimTimerRef = useRef<number | null>(null);
  const lastRerouteAtRef = useRef<number>(0);
  const navStepIdxRef = useRef<number>(0);
  const navLiveCoordRef = useRef<[number, number] | null>(null);
  const navVoiceOnRef = useRef<boolean>(true);
  const navAutoFollowRef = useRef<boolean>(true);
  const navGpsModeRef = useRef<"live" | "preview" | "simulating">("live");

  const initial3D = new URLSearchParams(window.location.search).get("view") !== "2d";
  const [is3D, setIs3D] = useState<boolean>(initial3D);
  const [basemap, setBasemap] = useState<BasemapMode>("street");
  const [uiTheme, setUiTheme] = useState<"light" | "dark">("light");
  const [optionsOpen, setOptionsOpen] = useState<boolean>(false);
  const [weatherOpen, setWeatherOpen] = useState<boolean>(false);
  const [stepsOpen, setStepsOpen] = useState<boolean>(false);
  const [activeLandmark, setActiveLandmark] = useState<string>("auc_tahrir");
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [tab, setTab] = useState<"route" | "transit" | "parking" | "siting">("route");
  const [hour, setHour] = useState<number>(14);
  const [weatherMode, setWeatherMode] = useState<WeatherMode>("live");
  const [manualHour, setManualHour] = useState<boolean>(false);
  const [weatherMeta, setWeatherMeta] = useState<{
    ambientTempC: number;
    weatherSource: string;
    month: number;
    isNight: boolean;
    liveHour: number;
  }>({
    ambientTempC: 19.5,
    weatherSource: "Open-Meteo Live Cairo",
    month: 12,
    isNight: false,
    liveHour: 14,
  });
  const [proofOpen, setProofOpen] = useState<boolean>(false);
  const [judgesOpen, setJudgesOpen] = useState<boolean>(() => {
    const h = window.location.hash.toLowerCase();
    return h === "#judges" || h === "#docs";
  });
  const [shadowCount, setShadowCount] = useState<number>(0);

  // Live Turn-by-Turn Landmark Navigation + Cairo Transit Lines Explorer state
  const [navActive, setNavActive] = useState<boolean>(false);
  const [navStepIdx, setNavStepIdx] = useState<number>(0);
  const [navGpsMode, setNavGpsMode] = useState<"live" | "preview" | "simulating">("live");
  const [navRerouting, setNavRerouting] = useState<boolean>(false);
  const [navLiveDistM, setNavLiveDistM] = useState<number | null>(null);
  const [navRemainingM, setNavRemainingM] = useState<number | null>(null);
  const [navVoiceOn, setNavVoiceOn] = useState<boolean>(true);
  const [navArrived, setNavArrived] = useState<boolean>(false);
  const [transitLines, setTransitLines] = useState<TransitLineInfo[]>([]);
  const [expandedLineId, setExpandedLineId] = useState<string | null>(null);
  const [selectedTransitLine, setSelectedTransitLine] = useState<TransitLineInfo | null>(null);

  // Mobile native bottom sheet & full-screen search modal state
  const [sheetSnap, setSheetSnap] = useState<SheetSnap>("peek");
  const [searchModalOpen, setSearchModalOpen] = useState<boolean>(false);
  const [activeSearchField, setActiveSearchField] = useState<"origin" | "dest">("dest");
  const [toast, setToast] = useState<string>("");

  // Google-Maps-style Origin & Destination state
  const [origin, setOrigin] = useState<SearchPlace>(QUICK_ROUTES[0].a);
  const [dest, setDest] = useState<SearchPlace>(QUICK_ROUTES[0].b);
  const [originQuery, setOriginQuery] = useState<string>(QUICK_ROUTES[0].a.name);
  const [destQuery, setDestQuery] = useState<string>(QUICK_ROUTES[0].b.name);
  const [originResults, setOriginResults] = useState<SearchPlace[]>([]);
  const [destResults, setDestResults] = useState<SearchPlace[]>([]);
  const [pickMode, setPickMode] = useState<"origin" | "dest" | null>(null);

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
  const hourRef = useRef<number>(weatherMode === "live" && !manualHour ? weatherMeta.liveHour : hour);
  const monthRef = useRef<number>(weatherMode === "summer_peak" ? 7 : weatherMeta.month);
  const basemapRef = useRef<BasemapMode>(basemap);
  is3DRef.current = is3D;
  pickModeRef.current = pickMode;
  hourRef.current = weatherMode === "live" && !manualHour ? weatherMeta.liveHour : hour;
  monthRef.current = weatherMode === "summer_peak" ? 7 : weatherMeta.month;
  basemapRef.current = basemap;

  // Real-time 3D shadow engine: casts exact solar shadows for ALL visible buildings in viewport + whole active path
  const refreshViewportShadows = useCallback(() => {
    const map = mapRef.current;
    if (!map || !map.getSource("shadows")) return;
    const src = map.getSource("shadows") as maplibregl.GeoJSONSource;

    let tileFeats: GeoJSON.Feature[] = [];
    if (map.getSource("cairo-3d-tiles")) {
      try {
        tileFeats = map.querySourceFeatures("cairo-3d-tiles", {
          sourceLayer: "buildings",
        }) as unknown as GeoJSON.Feature[];
      } catch {
        tileFeats = [];
      }
    }

    if (tileFeats.length > 0) {
      const b = map.getBounds();
      const routeCoords = routeRef.current?.geojson?.geometry?.coordinates as number[][] | undefined;
      const vpShadows = buildViewportShadowsGeoJSON(
        tileFeats,
        hourRef.current,
        monthRef.current,
        { west: b.getWest(), south: b.getSouth(), east: b.getEast(), north: b.getNorth() },
        routeCoords,
        4500
      );
      src.setData(vpShadows);
      setShadowCount(vpShadows.features.length);
    } else if (layersDataRef.current?.shadows) {
      src.setData(layersDataRef.current.shadows);
      setShadowCount(layersDataRef.current.shadows.features?.length || 0);
    }
  }, []);

  const scheduleShadowRefresh = useCallback(
    (delayMs = 80) => {
      if (shadowTimerRef.current !== null) {
        window.clearTimeout(shadowTimerRef.current);
      }
      shadowTimerRef.current = window.setTimeout(() => {
        shadowTimerRef.current = null;
        refreshViewportShadows();
      }, delayMs);
    },
    [refreshViewportShadows]
  );

  // Open Judges & Docs modal automatically when navigating to #judges or #docs
  useEffect(() => {
    const syncHash = () => {
      const h = window.location.hash.toLowerCase();
      if (h === "#judges" || h === "#docs") setJudgesOpen(true);
    };
    window.addEventListener("hashchange", syncHash);
    return () => window.removeEventListener("hashchange", syncHash);
  }, []);

  const showToast = useCallback((msg: string) => {
    setToast(msg);
    window.setTimeout(() => setToast((cur) => (cur === msg ? "" : cur)), 3400);
  }, []);

  useEffect(() => {
    fetchHealth()
      .then((h) => {
        setHealth(h);
        tilesReadyRef.current = Boolean(h.greater_cairo_tiles_ready);
      })
      .catch(() => {});
  }, []);

  // Debounced Greater Cairo autocomplete for Origin
  useEffect(() => {
    if (originQuery === origin.name || originQuery.trim().length < 2) {
      setOriginResults([]);
      return;
    }
    const timer = setTimeout(() => {
      searchPlaces(originQuery).then(setOriginResults).catch(() => setOriginResults([]));
    }, 220);
    return () => clearTimeout(timer);
  }, [originQuery, origin.name]);

  // Debounced Greater Cairo autocomplete for Destination
  useEffect(() => {
    if (destQuery === dest.name || destQuery.trim().length < 2) {
      setDestResults([]);
      return;
    }
    const timer = setTimeout(() => {
      searchPlaces(destQuery).then(setDestResults).catch(() => setDestResults([]));
    }, 220);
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

  const routeToPlace = useCallback(
    (place: SearchPlace, forcedMode?: ActivityType, forcedPref?: RoutePreference) => {
      setTab("route");
      setDest(place);
      setDestQuery(place.name);
      setDestResults([]);
      if (forcedMode) setActivity(forcedMode);
      if (forcedPref) setPreference(forcedPref);
      setSearchModalOpen(false);
    },
    []
  );

  // Re-attach Masarat 3D & transit layers whenever style loads or switches (including Esri Satellite)
  const attachMasaratLayers = useCallback((force = false) => {
    const map = mapRef.current;
    if (!map) return;
    if (!force && !map.isStyleLoaded()) {
      if (!map.getStyle()?.layers?.length) return;
    }

    const data = layersDataRef.current;
    const vis = is3DRef.current ? "visible" : "none";

    // 1. Dynamic 3D Sun Shadows (always mounted beneath 3D buildings; dynamically cast for ALL visible Cairo buildings + route!)
    const shadowColor =
      basemapRef.current === "dark"
        ? "#000000"
        : basemapRef.current === "street"
          ? "#0f172a"
          : "#020617";
    const shadowOpacity =
      basemapRef.current === "dark"
        ? 0.72
        : basemapRef.current === "street"
          ? 0.44
          : 0.56;
    if (!map.getSource("shadows")) {
      map.addSource("shadows", {
        type: "geojson",
        data: data?.shadows || { type: "FeatureCollection", features: [] },
      });
      map.addLayer({
        id: "shadows-fill",
        type: "fill",
        source: "shadows",
        paint: { "fill-color": shadowColor, "fill-opacity": shadowOpacity },
      });
    } else {
      if (map.getLayer("shadows-fill")) {
        map.setPaintProperty("shadows-fill", "fill-color", shadowColor);
        map.setPaintProperty("shadows-fill", "fill-opacity", shadowOpacity);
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
        // Keep 2D footprint layer active when 3D is toggled off so viewport shadows still cast in 2D mode!
        map.addLayer({
          id: "cairo-buildings-2d",
          type: "fill",
          source: "cairo-3d-tiles",
          "source-layer": "buildings",
          minzoom: 13,
          layout: { visibility: is3DRef.current ? "none" : "visible" },
          paint: {
            "fill-color": "#38bdf8",
            "fill-opacity": 0.24,
            "fill-outline-color": "#0284c7",
          },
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
            "fill-extrusion-vertical-gradient": true,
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

    // 2b. Realistic Stepped 3D Giza Pyramids (replaces flat cube footprints on Giza Plateau)
    if (!map.getSource("giza-pyramids")) {
      map.addSource("giza-pyramids", {
        type: "geojson",
        data: buildGizaPyramidsGeoJSON(),
      });
      map.addLayer({
        id: "giza-pyramids-3d",
        type: "fill-extrusion",
        source: "giza-pyramids",
        layout: { visibility: vis },
        paint: {
          "fill-extrusion-color": ["get", "color"],
          "fill-extrusion-base": ["get", "base"],
          "fill-extrusion-height": ["get", "height"],
          "fill-extrusion-opacity": 0.96,
          "fill-extrusion-vertical-gradient": true,
        },
      });
    }

    // 3. Transit Stations (217), Water Fountains (130), Shaded Parking (6), and B2B Siting Hotspots
    if (data?.transit_stops?.length && !map.getSource("transit-stops")) {
      map.addSource("transit-stops", { type: "geojson", data: toPointFC(data.transit_stops) });
      map.addLayer({
        id: "transit-stops-circle",
        type: "circle",
        source: "transit-stops",
        paint: {
          "circle-radius": ["interpolate", ["linear"], ["zoom"], 10, 4, 14, 7],
          "circle-color": "#f97316",
          "circle-stroke-width": 2,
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
          "circle-radius": 5.5,
          "circle-color": "#06b6d4",
          "circle-stroke-width": 1.8,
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
          "circle-radius": 6.5,
          "circle-color": "#a855f7",
          "circle-stroke-width": 2,
          "circle-stroke-color": "#0f172a",
        },
      });
    }
    if (sitingRef.current?.recommendations?.length && !map.getSource("siting-hotspots")) {
      map.addSource("siting-hotspots", { type: "geojson", data: toPointFC(sitingRef.current.recommendations) });
      map.addLayer({
        id: "siting-hotspots-circle",
        type: "circle",
        source: "siting-hotspots",
        paint: {
          "circle-radius": 7.5,
          "circle-color": "#ec4899",
          "circle-stroke-width": 2,
          "circle-stroke-color": "#ffffff",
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
        paint: { "line-color": "#020617", "line-width": 9, "line-opacity": 0.8 },
      });
      map.addLayer({
        id: "active-route-line",
        type: "line",
        source: "active-route",
        layout: { "line-join": "round", "line-cap": "round" },
        paint: { "line-color": ["coalesce", ["get", "color"], "#10b981"], "line-width": 5 },
      });
      // Animated flowing white direction dashes along active route (MapLibre-safe dasharray animation)
      map.addLayer({
        id: "active-route-arrows",
        type: "line",
        source: "active-route",
        layout: { "line-join": "round", "line-cap": "round" },
        paint: {
          "line-color": "#ffffff",
          "line-width": 2.2,
          "line-opacity": 0.72,
          "line-dasharray": [0, 4, 3],
        },
      });
    } else {
      (map.getSource("active-route") as maplibregl.GeoJSONSource).setData(legsFC);
    }

    // 5. Highlighted Cairo Transit Line Preview (Metro / Monorail / Bus Explorer)
    const tl = selectedTransitLineRef.current;
    const transitPreviewFC: GeoJSON.FeatureCollection = tl
      ? {
          type: "FeatureCollection",
          features: [
            {
              type: "Feature",
              properties: { color: tl.color, name: tl.name },
              geometry: { type: "LineString", coordinates: tl.stops.map((s) => s.coord) },
            },
            ...tl.stops.map((s) => ({
              type: "Feature" as const,
              properties: { color: tl.color, name: s.name },
              geometry: { type: "Point" as const, coordinates: s.coord },
            })),
          ],
        }
      : { type: "FeatureCollection", features: [] };

    if (!map.getSource("transit-line-preview")) {
      map.addSource("transit-line-preview", { type: "geojson", data: transitPreviewFC });
      map.addLayer({
        id: "transit-line-preview-stroke",
        type: "line",
        source: "transit-line-preview",
        filter: ["==", ["geometry-type"], "LineString"],
        layout: { "line-join": "round", "line-cap": "round" },
        paint: { "line-color": ["coalesce", ["get", "color"], "#f59e0b"], "line-width": 6, "line-opacity": 0.9 },
      });
      map.addLayer({
        id: "transit-line-preview-stops",
        type: "circle",
        source: "transit-line-preview",
        filter: ["==", ["geometry-type"], "Point"],
        paint: {
          "circle-radius": 7,
          "circle-color": "#ffffff",
          "circle-stroke-width": 3,
          "circle-stroke-color": ["coalesce", ["get", "color"], "#f59e0b"],
        },
      });
    } else {
      (map.getSource("transit-line-preview") as maplibregl.GeoJSONSource).setData(transitPreviewFC);
    }

    // Trigger live viewport + full-path 3D shadow projection
    scheduleShadowRefresh(60);

    // Hide raw flat-topped pyramid cubes when viewing Giza Plateau so stepped 3D pyramids stand cleanly
    const c = map.getCenter();
    const inGizaPlateau = c.lng >= 31.11 && c.lng <= 31.155 && c.lat >= 29.955 && c.lat <= 29.995;
    const gizaFilter: maplibregl.FilterSpecification | null = inGizaPlateau
      ? ["<", ["coalesce", ["get", "h"], 12], 14]
      : null;
    if (map.getLayer("cairo-buildings-3d")) map.setFilter("cairo-buildings-3d", gizaFilter);
    if (map.getLayer("cairo-buildings-2d")) map.setFilter("cairo-buildings-2d", gizaFilter);
    // Also hide OpenFreeMap basemap native 3D building layer on Giza Plateau so pyramids aren't engulfed
    for (const lyr of map.getStyle()?.layers || []) {
      if (lyr.type === "fill-extrusion" && lyr.id !== "cairo-buildings-3d" && lyr.id !== "giza-pyramids-3d" && lyr.id !== "buildings-3d") {
        try {
          map.setLayoutProperty(lyr.id, "visibility", inGizaPlateau ? "none" : "visible");
        } catch {
          // Ignore immutable style layers
        }
      }
    }
  }, [scheduleShadowRefresh]);

  // Initialize MapLibre GL JS 3D map (with Arabic RTL text plugin + animated route dashes)
  useEffect(() => {
    if (!mapEl.current || mapRef.current) return;
    if (maplibregl.getRTLTextPluginStatus() === "unavailable") {
      try {
        void Promise.resolve(
          maplibregl.setRTLTextPlugin(
            `${window.location.origin}/mapbox-gl-rtl-text-v023.js`,
            true
          )
        ).catch(() => {});
      } catch {
        // Ignore if already registered
      }
    }
    const map = new maplibregl.Map({
      container: mapEl.current,
      center: [31.2375, 30.0453],
      zoom: 15.6,
      pitch: initial3D ? 56 : 0,
      bearing: initial3D ? -16 : 0,
      style: getMapStyle("street"),
      antialias: true,
    });
    map.addControl(new maplibregl.NavigationControl(), "top-right");
    map.on("style.load", () => attachMasaratLayers(true));
    map.on("moveend", () => {
      scheduleShadowRefresh(70);
      const c = map.getCenter();
      const inGiza = c.lng >= 31.11 && c.lng <= 31.155 && c.lat >= 29.955 && c.lat <= 29.995;
      const gizaFilter: maplibregl.FilterSpecification | null = inGiza
        ? ["<", ["coalesce", ["get", "h"], 12], 14]
        : null;
      if (map.getLayer("cairo-buildings-3d")) map.setFilter("cairo-buildings-3d", gizaFilter);
      if (map.getLayer("cairo-buildings-2d")) map.setFilter("cairo-buildings-2d", gizaFilter);
      for (const lyr of map.getStyle()?.layers || []) {
        if (lyr.type === "fill-extrusion" && lyr.id !== "cairo-buildings-3d" && lyr.id !== "giza-pyramids-3d" && lyr.id !== "buildings-3d") {
          try {
            map.setLayoutProperty(lyr.id, "visibility", inGiza ? "none" : "visible");
          } catch {
            // Ignore immutable style layers
          }
        }
      }
      // Keep landmark chip highlight synced with current map center
      const near = CAIRO_LANDMARKS.find(
        (lm) => Math.abs(lm.center[0] - c.lng) < 0.035 && Math.abs(lm.center[1] - c.lat) < 0.035
      );
      setActiveLandmark(near ? near.id : "");
    });
    map.on("sourcedata", (e) => {
      if (e.sourceId === "cairo-3d-tiles" && e.isSourceLoaded) {
        scheduleShadowRefresh(90);
      }
    });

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
              showToast(`Start set: ${shortLabel(place.name)}`);
            } else {
              setDest(place);
              setDestQuery(place.name);
              showToast(`Destination set: ${shortLabel(place.name)}`);
            }
          })
          .catch(() => {
            const place: SearchPlace = {
              name: `Pin (${coord[1].toFixed(4)}, ${coord[0].toFixed(4)})`,
              subtitle: "Map Pin",
              coord,
            };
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

      const clickableLayers = [
        "transit-stops-circle",
        "water-pois-circle",
        "parking-bays-circle",
        "siting-hotspots-circle",
      ].filter((id) => map.getLayer(id));
      if (!clickableLayers.length) return;
      const feats = map.queryRenderedFeatures(e.point, { layers: clickableLayers });
      if (!feats.length) return;

      const props = feats[0].properties || {};
      const coords = (feats[0].geometry as GeoJSON.Point).coordinates as [number, number];
      const title = String(props.name || "Cairo POI");
      const wrap = document.createElement("div");
      wrap.innerHTML =
        `<strong>${title}</strong>` +
        (props.name_ar ? `<div style="color:#94a3b8;margin-top:2px">${props.name_ar}</div>` : "") +
        (props.operator
          ? `<div style="color:#38bdf8;margin-top:3px">${String(props.mode || "POI").toUpperCase()} • ${props.operator}</div>`
          : "");
      const btn = document.createElement("button");
      btn.className = "popup-route-btn";
      btn.textContent = "🧭 Route Here";
      const popup = new maplibregl.Popup({ offset: 12 }).setLngLat(coords).setDOMContent(wrap).addTo(map);
      btn.onclick = () => {
        popup.remove();
        routeToPlace({ name: title, subtitle: String(props.operator || "Greater Cairo"), coord: coords }, "auto");
        showToast(`Routing to ${shortLabel(title)}`);
      };
      wrap.appendChild(btn);
    });

    mapRef.current = map;

    // Smooth MapLibre-safe flowing dash animation along active route (12fps, zero console warnings)
    const dashSeq: number[][] = [
      [0, 4, 3],
      [0.5, 4, 2.5],
      [1, 4, 2],
      [1.5, 4, 1.5],
      [2, 4, 1],
      [2.5, 4, 0.5],
      [3, 4, 0],
      [0, 0.5, 3, 3.5],
      [0, 1, 3, 3],
      [0, 1.5, 3, 2.5],
      [0, 2, 3, 2],
      [0, 2.5, 3, 1.5],
      [0, 3, 3, 1],
      [0, 3.5, 3, 0.5],
    ];
    let lastStep = -1;
    const animateDashes = (ts: number) => {
      const step = Math.floor(ts / 90) % dashSeq.length;
      if (step !== lastStep && map.getLayer("active-route-arrows")) {
        lastStep = step;
        try {
          map.setPaintProperty("active-route-arrows", "line-dasharray", dashSeq[step]);
        } catch {
          // Ignore transient style swap
        }
      }
      arrowAnimRef.current = requestAnimationFrame(animateDashes);
    };
    arrowAnimRef.current = requestAnimationFrame(animateDashes);

    return () => {
      if (shadowTimerRef.current !== null) window.clearTimeout(shadowTimerRef.current);
      if (arrowAnimRef.current !== null) {
        cancelAnimationFrame(arrowAnimRef.current);
        arrowAnimRef.current = null;
      }
      map.remove();
      mapRef.current = null;
    };
  }, [attachMasaratLayers, initial3D, routeToPlace, scheduleShadowRefresh, showToast]);

  const handleBasemapChange = (mode: BasemapMode) => {
    basemapRef.current = mode;
    setBasemap(mode);
    const map = mapRef.current;
    if (!map) return;
    map.setStyle(getMapStyle(mode));
    map.once("style.load", () => attachMasaratLayers(true));
    map.once("idle", () => {
      attachMasaratLayers(true);
      scheduleShadowRefresh(50);
    });
  };

  const cycleBasemap = () => {
    const order: BasemapMode[] = ["street", "dark", "satellite"];
    const next = order[(order.indexOf(basemap) + 1) % order.length];
    handleBasemapChange(next);
    showToast(
      next === "satellite"
        ? "Esri Satellite + 3D"
        : next === "street"
          ? "Street 3D Map"
          : "Dark 3D Map"
    );
  };

  // Instantly re-cast all viewport & full-path 3D shadows when Sun Hour or Weather Mode changes
  const effectiveSliderHour = manualHour ? hour : undefined;
  useEffect(() => {
    let cancelled = false;
    scheduleShadowRefresh(16);
    const includeBuildings = !tilesReadyRef.current;
    fetchMapLayers(effectiveSliderHour, weatherMode, includeBuildings).then((data) => {
      if (cancelled) return;
      layersDataRef.current = data;
      const hVal = typeof data.hour === "number" ? data.hour : 14;
      const mVal = typeof data.month === "number" ? data.month : 7;
      hourRef.current = hVal;
      monthRef.current = mVal;
      setWeatherMeta({
        ambientTempC: typeof data.ambient_temp_c === "number" ? data.ambient_temp_c : 19.5,
        weatherSource: data.weather_source || "Open-Meteo Live Cairo",
        month: mVal,
        isNight: Boolean(data.is_night),
        liveHour: hVal,
      });
      if (!manualHour) {
        setHour(Math.round(hVal * 2) / 2);
      }
      attachMasaratLayers();
    });
    return () => {
      cancelled = true;
    };
  }, [weatherMode, manualHour, effectiveSliderHour, attachMasaratLayers, scheduleShadowRefresh]);

  // Compute real-road route whenever Origin / Destination / Mode / Runner Settings / Weather changes
  useEffect(() => {
    if (tab !== "route") return;
    let cancelled = false;
    syncEndpointMarkers(origin.coord, dest.coord);
    setRouteLoading(true);

    planRoute({
      origin: origin.coord,
      destination: dest.coord,
      preference,
      activity,
      weather_mode: weatherMode,
      hour: effectiveSliderHour,
      runner_settings: activity === "run" ? runnerSettings : undefined,
    })
      .then((res) => {
        if (cancelled) return;
        setRoute(res);
        routeRef.current = res;
        attachMasaratLayers();

        const coords = res.geojson?.geometry?.coordinates || [];
        const map = mapRef.current;
        if (map && coords.length >= 2) {
          const isMobile = window.innerWidth <= 860;
          const bounds = new maplibregl.LngLatBounds(coords[0] as [number, number], coords[0] as [number, number]);
          for (const c of coords) bounds.extend(c as [number, number]);
          map.fitBounds(bounds, {
            padding: isMobile
              ? { top: 130, bottom: 225, left: 36, right: 56 }
              : { top: 75, bottom: 55, left: 50, right: 50 },
            maxZoom: 16.0,
            pitch: is3DRef.current ? 54 : 0,
            duration: 850,
          });
        }
      })
      .finally(() => {
        if (!cancelled) setRouteLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [tab, origin, dest, preference, activity, weatherMode, manualHour, effectiveSliderHour, runnerSettings, attachMasaratLayers, syncEndpointMarkers]);

  // Smoothly toggle 2D flat map <-> 3D extruded buildings (keeping viewport shadows active in both!)
  useEffect(() => {
    const map = mapRef.current;
    if (!map) return;
    map.easeTo({ pitch: is3D ? 56 : 0, bearing: is3D ? -20 : 0, duration: 450 });
    const vis = is3D ? "visible" : "none";
    const vis2D = is3D ? "none" : "visible";
    if (map.getLayer("cairo-buildings-3d")) map.setLayoutProperty("cairo-buildings-3d", "visibility", vis);
    if (map.getLayer("cairo-buildings-2d")) map.setLayoutProperty("cairo-buildings-2d", "visibility", vis2D);
    if (map.getLayer("buildings-3d")) map.setLayoutProperty("buildings-3d", "visibility", vis);
    if (map.getLayer("giza-pyramids-3d")) map.setLayoutProperty("giza-pyramids-3d", "visibility", vis);
    scheduleShadowRefresh(120);
  }, [is3D, scheduleShadowRefresh]);

  useEffect(() => {
    if (tab === "parking") fetchShadedParking(parkStart, parkEnd).then(setParking);
  }, [tab, parkStart, parkEnd]);

  // Fetch all Greater Cairo Metro / Monorail / Bus lines serving current Start location
  useEffect(() => {
    fetchTransitLines(origin.coord[0], origin.coord[1], 5500)
      .then((lines) => {
        setTransitLines(lines);
        if (lines.length && !expandedLineId) setExpandedLineId(lines[0].id);
      })
      .catch(() => {});
  }, [origin.coord]);

  useEffect(() => {
    if (tab === "siting") {
      fetchSiting("all").then((s) => {
        setSiting(s);
        sitingRef.current = s;
        attachMasaratLayers(true);
      });
    }
  }, [tab, attachMasaratLayers]);

  useEffect(() => {
    navVoiceOnRef.current = navVoiceOn;
  }, [navVoiceOn]);

  useEffect(() => {
    navStepIdxRef.current = navStepIdx;
  }, [navStepIdx]);

  useEffect(() => {
    navGpsModeRef.current = navGpsMode;
  }, [navGpsMode]);

  const placeNavPuck = useCallback((coord: [number, number]) => {
    const map = mapRef.current;
    if (!map) return;
    if (!navMarkerRef.current) {
      const el = document.createElement("div");
      el.className = "gps-puck-marker";
      el.innerHTML = '<div class="gps-puck-pulse"></div><div class="gps-puck-dot"></div>';
      navMarkerRef.current = new maplibregl.Marker({ element: el }).setLngLat(coord).addTo(map);
    } else {
      navMarkerRef.current.setLngLat(coord);
    }
  }, []);

  const stopNavSimulation = useCallback(() => {
    if (navSimTimerRef.current !== null) {
      window.clearInterval(navSimTimerRef.current);
      navSimTimerRef.current = null;
    }
  }, []);

  const stopNavigation = useCallback(() => {
    if (navWatchIdRef.current !== null && navigator.geolocation) {
      navigator.geolocation.clearWatch(navWatchIdRef.current);
      navWatchIdRef.current = null;
    }
    stopNavSimulation();
    if (typeof window !== "undefined" && "speechSynthesis" in window) {
      try {
        window.speechSynthesis.cancel();
      } catch {
        // ignore
      }
    }
    setNavActive(false);
    setNavStepIdx(0);
    setNavRerouting(false);
    setNavLiveDistM(null);
    setNavRemainingM(null);
    setNavArrived(false);
    setNavGpsMode("live");
    navLiveCoordRef.current = null;
    navAutoFollowRef.current = true;
    if (navMarkerRef.current) {
      navMarkerRef.current.remove();
      navMarkerRef.current = null;
    }
  }, [stopNavSimulation]);

  const goToNavStep = useCallback(
    (idx: number, announce = false) => {
      const steps = routeRef.current?.turn_by_turn || [];
      if (!steps.length) return;
      const clamped = Math.max(0, Math.min(idx, steps.length - 1));
      setNavStepIdx(clamped);
      navStepIdxRef.current = clamped;
      const st = steps[clamped];
      const nextSt = steps[Math.min(clamped + 1, steps.length - 1)];
      const map = mapRef.current;
      if (map && st?.coord?.length === 2) {
        placeNavPuck(st.coord);
        navLiveCoordRef.current = st.coord;
        let bearing = is3DRef.current ? -16 : 0;
        if (nextSt && nextSt !== st) {
          bearing = bearingDeg(st.coord, nextSt.coord);
        }
        map.flyTo({
          center: st.coord,
          zoom: 17.4,
          pitch: is3DRef.current ? 62 : 0,
          bearing,
          duration: 700,
        });
      }
      if (announce && navVoiceOnRef.current && st?.instruction) {
        speakInstruction(st.instruction);
      }
    },
    [placeNavPuck]
  );

  // Live Google-Maps-style GPS watcher & automatic off-route rerouting during active navigation
  useEffect(() => {
    if (!navActive) return;
    if (!navigator.geolocation) {
      setNavGpsMode("preview");
      return;
    }

    const triggerLiveReroute = async (liveCoord: [number, number]) => {
      lastRerouteAtRef.current = Date.now();
      setNavRerouting(true);
      showToast("🔄 Off route — recalculating fastest shaded path...");
      if (navVoiceOnRef.current) speakInstruction("Off route. Recalculating.");
      try {
        const res = await planRoute({
          origin: liveCoord,
          destination: dest.coord,
          preference,
          activity,
          weather_mode: weatherMode,
          hour: effectiveSliderHour,
          runner_settings: activity === "run" ? runnerSettings : undefined,
        });
        setRoute(res);
        routeRef.current = res;
        attachMasaratLayers();
        setNavStepIdx(0);
        navStepIdxRef.current = 0;
        setNavArrived(false);
        const firstStep = res.turn_by_turn?.[0];
        if (firstStep) {
          showToast(`New route: ${firstStep.instruction}`);
          if (navVoiceOnRef.current) speakInstruction(`New route. ${firstStep.instruction}`);
        }
      } catch {
        showToast("Reroute failed — keeping current path.");
      } finally {
        setNavRerouting(false);
      }
    };

    const watchId = navigator.geolocation.watchPosition(
      (pos) => {
        if (navGpsModeRef.current === "simulating") return;
        const liveCoord: [number, number] = [
          Number(pos.coords.longitude.toFixed(6)),
          Number(pos.coords.latitude.toFixed(6)),
        ];
        const curRoute = routeRef.current;
        const routeCoords = (curRoute?.geojson?.geometry?.coordinates || []) as Array<[number, number]>;
        const steps = curRoute?.turn_by_turn || [];
        if (routeCoords.length < 2 || !steps.length) return;

        const { offRouteMeters, remainingMeters, forwardBearing } = evaluatePositionOnRoute(
          liveCoord,
          routeCoords
        );
        const distFromStart = haversineMeters(liveCoord, origin.coord);
        const isAtTrip =
          origin.subtitle === "Live GPS" || offRouteMeters <= 400 || distFromStart <= 400;

        if (!isAtTrip) {
          if (navGpsModeRef.current !== "preview") {
            setNavGpsMode("preview");
          }
          return;
        }

        setNavGpsMode("live");
        navLiveCoordRef.current = liveCoord;
        placeNavPuck(liveCoord);
        setNavRemainingM(remainingMeters);

        const stepEval = evaluateTurnStep(liveCoord, steps, navStepIdxRef.current);
        setNavLiveDistM(stepEval.distToNextManeuverM);

        if (stepEval.arrived) {
          if (!navArrived) {
            setNavArrived(true);
            showToast(`🎉 You have arrived at ${shortLabel(dest.name)}!`);
            if (navVoiceOnRef.current) speakInstruction(`You have arrived at ${shortLabel(dest.name)}.`);
          }
        } else if (stepEval.stepIdx !== navStepIdxRef.current) {
          setNavStepIdx(stepEval.stepIdx);
          navStepIdxRef.current = stepEval.stepIdx;
          const nextInstruction = steps[stepEval.stepIdx]?.instruction;
          if (nextInstruction && navVoiceOnRef.current) {
            speakInstruction(nextInstruction);
          }
        }

        // Smooth 3D follow-cam rotated in heading of travel
        const map = mapRef.current;
        if (map && navAutoFollowRef.current) {
          const heading =
            typeof pos.coords.heading === "number" && !Number.isNaN(pos.coords.heading) && pos.coords.heading >= 0
              ? pos.coords.heading
              : forwardBearing ?? (is3DRef.current ? -16 : 0);
          map.easeTo({
            center: liveCoord,
            zoom: 17.6,
            pitch: is3DRef.current ? 62 : 0,
            bearing: heading,
            duration: 600,
          });
        }

        // Automatic Google-Maps-style off-route rerouting (> 45 m off path, 6s cooldown)
        if (offRouteMeters > 45 && Date.now() - lastRerouteAtRef.current > 6000) {
          void triggerLiveReroute(liveCoord);
        }
      },
      () => {
        if (navGpsModeRef.current !== "simulating") {
          setNavGpsMode("preview");
        }
      },
      { enableHighAccuracy: true, maximumAge: 1500, timeout: 10000 }
    );

    navWatchIdRef.current = watchId;
    return () => {
      navigator.geolocation.clearWatch(watchId);
      if (navWatchIdRef.current === watchId) navWatchIdRef.current = null;
    };
  }, [
    navActive,
    origin,
    dest,
    preference,
    activity,
    weatherMode,
    effectiveSliderHour,
    runnerSettings,
    attachMasaratLayers,
    placeNavPuck,
    showToast,
    navArrived,
  ]);

  const toggleNavSimulation = useCallback(() => {
    if (navGpsModeRef.current === "simulating") {
      stopNavSimulation();
      setNavGpsMode("preview");
      showToast("Walk simulation paused.");
      return;
    }
    const curRoute = routeRef.current;
    const coords = (curRoute?.geojson?.geometry?.coordinates || []) as Array<[number, number]>;
    const steps = curRoute?.turn_by_turn || [];
    if (coords.length < 2 || !steps.length) return;

    // Resample polyline into smooth ~15m walkthrough points
    const track: Array<[number, number]> = [coords[0]];
    for (let i = 0; i < coords.length - 1; i++) {
      const segM = haversineMeters(coords[i], coords[i + 1]);
      const pieces = Math.max(1, Math.round(segM / 15));
      for (let k = 1; k <= pieces; k++) {
        const f = k / pieces;
        track.push([
          coords[i][0] + (coords[i + 1][0] - coords[i][0]) * f,
          coords[i][1] + (coords[i + 1][1] - coords[i][1]) * f,
        ]);
      }
    }

    stopNavSimulation();
    setNavGpsMode("simulating");
    setNavArrived(false);
    navAutoFollowRef.current = true;
    showToast("▶ Live 3D Walk Simulation Started");

    let ptIdx = 0;
    const advanceSim = () => {
      if (ptIdx >= track.length) {
        stopNavSimulation();
        setNavArrived(true);
        setNavGpsMode("preview");
        showToast(`🎉 Arrived at ${shortLabel(dest.name)}!`);
        if (navVoiceOnRef.current) speakInstruction(`You have arrived at ${shortLabel(dest.name)}.`);
        return;
      }
      const coord = track[ptIdx];
      const nextCoord = track[Math.min(ptIdx + 1, track.length - 1)];
      navLiveCoordRef.current = coord;
      placeNavPuck(coord);

      const { remainingMeters, forwardBearing } = evaluatePositionOnRoute(coord, coords);
      setNavRemainingM(remainingMeters);
      const stepEval = evaluateTurnStep(coord, steps, navStepIdxRef.current);
      setNavLiveDistM(stepEval.distToNextManeuverM);
      if (stepEval.stepIdx !== navStepIdxRef.current) {
        setNavStepIdx(stepEval.stepIdx);
        navStepIdxRef.current = stepEval.stepIdx;
        const instr = steps[stepEval.stepIdx]?.instruction;
        if (instr && navVoiceOnRef.current) speakInstruction(instr);
      }

      const map = mapRef.current;
      if (map && navAutoFollowRef.current) {
        const heading =
          coord !== nextCoord ? bearingDeg(coord, nextCoord) : forwardBearing ?? (is3DRef.current ? -16 : 0);
        map.easeTo({
          center: coord,
          zoom: 17.6,
          pitch: is3DRef.current ? 62 : 0,
          bearing: heading,
          duration: 550,
        });
      }
      ptIdx += 1;
    };

    advanceSim();
    navSimTimerRef.current = window.setInterval(advanceSim, 650);
  }, [dest.name, placeNavPuck, showToast, stopNavSimulation]);

  const startNavigation = useCallback(
    (stepIdx = 0) => {
      const steps = routeRef.current?.turn_by_turn || [];
      if (!steps.length) {
        showToast("Route steps loading — try again in a second.");
        return;
      }
      setTab("route");
      setNavActive(true);
      setNavArrived(false);
      setNavRerouting(false);
      navAutoFollowRef.current = true;
      if (window.innerWidth <= 860) setSheetSnap("peek");
      goToNavStep(stepIdx, true);
      showToast("🧭 Live 3D Navigation Started (GPS Auto-Track & Reroute ON)");
    },
    [goToNavStep, showToast]
  );

  const previewTransitLine = useCallback(
    (line: TransitLineInfo | null) => {
      selectedTransitLineRef.current = line;
      setSelectedTransitLine(line);
      attachMasaratLayers(true);
      const map = mapRef.current;
      if (map && line && line.stops.length >= 2) {
        const bounds = new maplibregl.LngLatBounds(line.stops[0].coord, line.stops[0].coord);
        for (const s of line.stops) bounds.extend(s.coord);
        map.fitBounds(bounds, {
          padding: window.innerWidth <= 860 ? { top: 130, bottom: 230, left: 36, right: 36 } : 70,
          maxZoom: 14.5,
          duration: 900,
        });
        showToast(`Showing ${line.name} (${line.stops.length} stops)`);
      }
    },
    [attachMasaratLayers, showToast]
  );

  // Stop live navigation automatically if endpoints change
  useEffect(() => {
    stopNavigation();
  }, [origin, dest, stopNavigation]);

  // 1-Tap Quick Action: Nearest Public Transport Station or Nearest Water Fountain
  const handleFindNearest = async (kind: "transit" | "water") => {
    try {
      const items = await fetchNearby(origin.coord[0], origin.coord[1], kind, 1);
      if (!items.length) {
        showToast(kind === "water" ? "No water fountains nearby." : "No transit stations nearby.");
        return;
      }
      const best = items[0];
      const place: SearchPlace = {
        name: best.name_en || best.name_ar || (kind === "water" ? "Nearest Water Fountain" : "Nearest Transit Station"),
        subtitle: `${Math.round(best.distance_m)} m away • ${best.operator || best.poi_type || "Greater Cairo"}`,
        coord: best.coord,
      };
      routeToPlace(place, "walk", "shaded");
      showToast(
        `${kind === "water" ? "💧" : "🚆"} Routing to ${shortLabel(place.name)} (${Math.round(best.distance_m)} m)`
      );
    } catch {
      showToast("Could not query nearby places right now.");
    }
  };

  const handleUseMyLocation = useCallback((silent = false) => {
    if (!navigator.geolocation) {
      if (!silent) showToast("GPS unavailable — tap Pin A to pick on the map.");
      return;
    }
    if (!silent) showToast("Locating your GPS position...");
    navigator.geolocation.getCurrentPosition(
      (pos) => {
        const coord: [number, number] = [Number(pos.coords.longitude.toFixed(6)), Number(pos.coords.latitude.toFixed(6))];
        reverseGeocode(coord[0], coord[1])
          .then((res) => {
            const p: SearchPlace = { name: `My Location (${res.label})`, subtitle: "Live GPS", coord };
            setOrigin(p);
            setOriginQuery(p.name);
            mapRef.current?.flyTo({ center: coord, zoom: 15.6, duration: 900 });
            if (!silent) showToast(`GPS locked: ${shortLabel(res.label)}`);
          })
          .catch(() => {
            const p: SearchPlace = { name: "My Current Location", subtitle: "Live GPS", coord };
            setOrigin(p);
            setOriginQuery(p.name);
            mapRef.current?.flyTo({ center: coord, zoom: 15.6, duration: 900 });
            if (!silent) showToast("GPS location set as Start!");
          });
      },
      () => {
        if (!silent) showToast("Allow GPS permission or tap Pin A on the map.");
      },
      { enableHighAccuracy: true, timeout: 8000 }
    );
  }, [showToast]);

  // Note: Keep default AUC Tahrir -> Talaat Harb showcase route on initial load;
  // live GPS activates on user tap (📍 GPS or ▶ Start Navigation) rather than hijacking the opening demo.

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
      if (mode === "run" && window.innerWidth <= 860) setSheetSnap("half");
    }
  };

  const flyToLandmark = (lm: (typeof CAIRO_LANDMARKS)[number]) => {
    setActiveLandmark(lm.id);
    mapRef.current?.flyTo({
      center: lm.center,
      zoom: lm.zoom,
      pitch: is3D ? 58 : 0,
      bearing: is3D ? lm.bearing : 0,
      duration: 1300,
    });
  };

  // Touch drag support for native mobile bottom sheet
  const onSheetTouchStart = (e: React.TouchEvent) => {
    dragStartYRef.current = e.touches[0].clientY;
  };
  const onSheetTouchEnd = (e: React.TouchEvent) => {
    if (dragStartYRef.current === null) return;
    const dy = e.changedTouches[0].clientY - dragStartYRef.current;
    dragStartYRef.current = null;
    if (dy < -35) {
      setSheetSnap((s) => (s === "peek" ? "half" : "full"));
    } else if (dy > 35) {
      setSheetSnap((s) => (s === "full" ? "half" : "peek"));
    }
  };

  const toggleSheetExpand = () => {
    setSheetSnap((s) => (s === "peek" ? "half" : s === "half" ? "full" : "peek"));
  };

  const totalCairoBuildings = health?.greater_cairo_stats?.total_buildings;
  const activeDurMin = route
    ? Math.round(route.legs.reduce((acc, l) => acc + (l.duration_min || 0), 0) * 10) / 10
    : null;

  return (
    <div className={`app-shell theme-${uiTheme}`}>
      {/* ===== MOBILE FLOATING TOP SEARCH BAR + 1-TAP QUICK-ACTION STRIP ===== */}
      {!navActive && (
        <div className="mobile-top-hud">
          <button
            className="mobile-search-bar"
            onClick={() => {
              setActiveSearchField("dest");
              setSearchModalOpen(true);
            }}
          >
            <span style={{ fontSize: 18 }}>🔍</span>
            <div className="mobile-search-routes">
              <div className="mobile-search-line from">
                <span style={{ color: "#10b981" }}>●</span> {shortLabel(origin.name)}
              </div>
              <div className="mobile-search-line to">
                <span style={{ color: "#ef4444" }}>●</span> {shortLabel(dest.name)}
              </div>
            </div>
            <span className="mobile-edit-pill">Edit</span>
          </button>

          <div className="mobile-pill-strip">
            <button
              className="map-chip action-transit"
              onClick={() => {
                setTab("transit");
                setSheetSnap("half");
              }}
            >
              🚆 Transit Lines
            </button>
            <button className="map-chip action-water" onClick={() => handleFindNearest("water")}>
              💧 Nearest Water
            </button>
            <button
              className="map-chip action-judges"
              onClick={() => setJudgesOpen(true)}
            >
              💼 Judges & Docs
            </button>
            <button
              className="map-chip action-run"
              onClick={() => {
                setTab("route");
                setActivity("run");
                setPreference("clean_air");
                setSheetSnap("half");
              }}
            >
              🏃 Runner
            </button>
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
        </div>
      )}

      {/* ===== MOBILE FLOATING RIGHT-SIDE MAP FABS (3D / BASEMAP / GPS) ===== */}
      <div className="mobile-fab-stack">
        <button className={`mobile-fab ${is3D ? "active" : ""}`} onClick={() => setIs3D((v) => !v)} title="Toggle 3D/2D">
          {is3D ? "3D" : "2D"}
        </button>
        <button className="mobile-fab" onClick={cycleBasemap} title="Switch Map Layer">
          {basemap === "satellite" ? "🛰️" : basemap === "street" ? "🗺️" : "🌙"}
        </button>
        <button
          className="mobile-fab"
          onClick={() => setUiTheme((t) => (t === "light" ? "dark" : "light"))}
          title={uiTheme === "light" ? "Switch to Dark UI" : "Switch to Light UI"}
        >
          {uiTheme === "light" ? "🌙" : "☀️"}
        </button>
        <button className="mobile-fab" onClick={() => handleUseMyLocation(false)} title="Use My GPS Location">
          📍
        </button>
      </div>

      {/* ===== MOBILE FULL-SCREEN GOOGLE MAPS-STYLE LOCATION PICKER MODAL ===== */}
      {searchModalOpen && (
        <div className="mobile-search-modal">
          <div className="mobile-modal-header">
            <strong style={{ fontSize: 16 }}>Choose Start & Destination</strong>
            <button className="icon-btn" onClick={() => setSearchModalOpen(false)}>✕ Close</button>
          </div>

          <div className="search-wrap">
            <label>From (Start)</label>
            <div className="search-row">
              <div className="input-box">
                <span className="pin-dot a" />
                <input
                  className="search-input"
                  value={originQuery}
                  onFocus={() => setActiveSearchField("origin")}
                  onChange={(e) => setOriginQuery(e.target.value)}
                  placeholder="Search start location in Cairo..."
                />
                {originQuery && (
                  <button className="clear-btn" onClick={() => setOriginQuery("")}>✕</button>
                )}
              </div>
              <button className="icon-btn" onClick={() => handleUseMyLocation(false)}>📍 GPS</button>
              <button
                className="icon-btn"
                onClick={() => {
                  setSearchModalOpen(false);
                  setPickMode("origin");
                }}
              >
                Map
              </button>
            </div>
          </div>

          <div className="search-wrap">
            <label>To (Destination)</label>
            <div className="search-row">
              <div className="input-box">
                <span className="pin-dot b" />
                <input
                  className="search-input"
                  autoFocus={activeSearchField === "dest"}
                  value={destQuery}
                  onFocus={() => setActiveSearchField("dest")}
                  onChange={(e) => setDestQuery(e.target.value)}
                  placeholder="Search mall, Metro, university, street..."
                />
                {destQuery && (
                  <button className="clear-btn" onClick={() => setDestQuery("")}>✕</button>
                )}
              </div>
              <button className="icon-btn" onClick={swapEndpoints}>⇅</button>
              <button
                className="icon-btn"
                onClick={() => {
                  setSearchModalOpen(false);
                  setPickMode("dest");
                }}
              >
                Map
              </button>
            </div>
          </div>

          <div className="quick-actions-grid">
            <button className="quick-action-btn transit" onClick={() => handleFindNearest("transit")}>
              🚆 Nearest Transit
            </button>
            <button className="quick-action-btn water" onClick={() => handleFindNearest("water")}>
              💧 Nearest Water
            </button>
          </div>

          <label>
            {(activeSearchField === "origin" ? originResults : destResults).length > 0
              ? "Greater Cairo Matches"
              : "Popular Greater Cairo Destinations"}
          </label>
          <div style={{ display: "flex", flexDirection: "column", gap: 4 }}>
            {((activeSearchField === "origin" ? originResults : destResults).length > 0
              ? activeSearchField === "origin"
                ? originResults
                : destResults
              : POPULAR_PLACES
            ).map((p, idx) => (
              <button
                key={idx}
                className="search-item popular-card"
                onClick={() => {
                  if (activeSearchField === "origin") {
                    setOrigin(p);
                    setOriginQuery(p.name);
                    setOriginResults([]);
                    setActiveSearchField("dest");
                  } else {
                    routeToPlace(p);
                  }
                }}
              >
                <strong>{p.name}</strong>
                <small>{p.subtitle}</small>
              </button>
            ))}
          </div>
        </div>
      )}

      {/* ===== DESKTOP SIDEBAR / MOBILE DRAGGABLE BOTTOM SHEET ===== */}
      <aside className={`panel sheet-${sheetSnap}`}>
        {/* Mobile Native Sheet Drag Handle + Always-Visible Trip Summary */}
        <div
          className="sheet-handle-bar"
          onTouchStart={onSheetTouchStart}
          onTouchEnd={onSheetTouchEnd}
        >
          <div className="sheet-pill" onClick={toggleSheetExpand} />
          <div className="sheet-peek-header">
            <div className="sheet-trip-summary" onClick={toggleSheetExpand}>
              <div className="sheet-trip-title">
                {route ? (
                  <>
                    <span>{modeIcon(route.activity)}</span>
                    <span>{activeDurMin} min</span>
                    <span className="accent-emerald">· {route.total_distance_km} km</span>
                    <span className="accent-sky" style={{ fontSize: 12 }}>· {route.thermal_comfort.route_feels_like_c}°C</span>
                  </>
                ) : (
                  <span>Masarat · Smart Car-Free Commuter</span>
                )}
              </div>
              <div className="sheet-trip-sub">
                {route
                  ? route.is_night
                    ? `Night Direct · ${route.health_and_climate.calories_kcal} kcal · ${route.ambient_temp_c ?? weatherMeta.ambientTempC}°C`
                    : `${route.shade_percentage}% shaded (-${route.thermal_comfort.cooling_benefit_c}°C cooler) · ${route.health_and_climate.calories_kcal} kcal`
                  : "1.32M 3D Buildings • 217 Stations • 130 Water"}
              </div>
            </div>
            <div style={{ display: "flex", alignItems: "center", gap: 6 }}>
              {route?.turn_by_turn?.length ? (
                <button
                  className={`start-nav-btn ${navActive ? "stop" : ""}`}
                  style={{ padding: "6px 11px", fontSize: 12 }}
                  onClick={() => (navActive ? stopNavigation() : startNavigation(0))}
                >
                  {navActive ? "■ End" : "▶ Start"}
                </button>
              ) : null}
              <button className="sheet-expand-btn" onClick={toggleSheetExpand}>
                {sheetSnap === "full" ? "▼ Map" : sheetSnap === "half" ? "▲ More" : "▲ Info"}
              </button>
            </div>
          </div>

          <div className="tabs">
            <button className={tab === "route" ? "active" : ""} onClick={() => setTab("route")}>🧭 Commute</button>
            <button
              className={tab === "transit" ? "active" : ""}
              onClick={() => {
                setTab("transit");
                if (sheetSnap === "peek") setSheetSnap("half");
              }}
            >
              🚆 Transit
            </button>
            <button
              className={tab === "siting" ? "active" : ""}
              onClick={() => {
                setTab("siting");
                if (sheetSnap === "peek") setSheetSnap("half");
              }}
            >
              📊 Location Intel
            </button>
          </div>
        </div>

        <div className="panel-scroll">
          {/* Desktop Brand + Minimalist Controls */}
          <div className="desktop-only">
            <div className="brand-row">
              <div>
                <h2 style={{ margin: 0, letterSpacing: "-0.02em" }}>Masarat</h2>
                <small className="brand-sub">Cairo 3D Commuter</small>
              </div>
              <div style={{ display: "flex", gap: 6, alignItems: "center" }}>
                <button className="judges-pill-btn" onClick={() => setJudgesOpen(true)} title="Judges & Documentation Hub">
                  💼 Docs
                </button>
                <button
                  className="icon-btn"
                  style={{ padding: "5px 8px", fontSize: 12 }}
                  onClick={() => setUiTheme((t) => (t === "light" ? "dark" : "light"))}
                  title={uiTheme === "light" ? "Switch UI to Dark Theme" : "Switch UI to Light Theme"}
                >
                  {uiTheme === "light" ? "🌙" : "☀️"}
                </button>
                <button className={`btn-3d ${is3D ? "active" : ""}`} onClick={() => setIs3D((v) => !v)}>
                  {is3D ? "3D" : "2D"}
                </button>
              </div>
            </div>
          </div>

          <div className="tabs desktop-only">
            <button className={tab === "route" ? "active" : ""} onClick={() => setTab("route")}>🧭 Commute</button>
            <button className={tab === "transit" ? "active" : ""} onClick={() => setTab("transit")}>🚆 Transit</button>
            <button className={tab === "siting" ? "active" : ""} onClick={() => setTab("siting")}>📊 Location Intel</button>
          </div>

          {tab === "route" && (
            <>
              {/* Minimalist Google-Maps-Style Start/Dest Search + Compact Presets & Tools */}
              <div className="card desktop-only">
                <div className="search-wrap" style={{ marginBottom: 6 }}>
                  <div className="search-row">
                    <div className="input-box">
                      <span className="pin-dot a" />
                      <input
                        className="search-input"
                        value={originQuery}
                        onChange={(e) => setOriginQuery(e.target.value)}
                        placeholder="Start location in Cairo..."
                      />
                      {originQuery && (
                        <button className="clear-btn" onClick={() => setOriginQuery("")}>✕</button>
                      )}
                    </div>
                    <button className="icon-btn" onClick={() => handleUseMyLocation(false)} title="Use My GPS Location">📍 GPS</button>
                    <button
                      className={`icon-btn ${pickMode === "origin" ? "active" : ""}`}
                      onClick={() => setPickMode(pickMode === "origin" ? null : "origin")}
                      title="Pick Start on Map"
                    >
                      A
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

                <div className="search-wrap" style={{ marginBottom: 8 }}>
                  <div className="search-row">
                    <div className="input-box">
                      <span className="pin-dot b" />
                      <input
                        className="search-input"
                        value={destQuery}
                        onChange={(e) => setDestQuery(e.target.value)}
                        placeholder="Destination in Cairo..."
                      />
                      {destQuery && (
                        <button className="clear-btn" onClick={() => setDestQuery("")}>✕</button>
                      )}
                    </div>
                    <button className="icon-btn" onClick={swapEndpoints} title="Swap Start & Destination">⇅</button>
                    <button
                      className={`icon-btn ${pickMode === "dest" ? "active" : ""}`}
                      onClick={() => setPickMode(pickMode === "dest" ? null : "dest")}
                      title="Pick Destination on Map"
                    >
                      B
                    </button>
                  </div>
                  {destResults.length > 0 && (
                    <div className="search-dropdown">
                      {destResults.map((p, idx) => (
                        <button
                          key={idx}
                          className="search-item"
                          onClick={() => routeToPlace(p)}
                        >
                          <strong>{p.name}</strong>
                          <small>{p.subtitle}</small>
                        </button>
                      ))}
                    </div>
                  )}
                </div>

                <div className="quick-actions-3">
                  <button className="quick-action-btn transit" onClick={() => handleFindNearest("transit")}>
                    🚆 Transit
                  </button>
                  <button className="quick-action-btn water" onClick={() => handleFindNearest("water")}>
                    💧 Water
                  </button>
                  <button
                    className="quick-action-btn park"
                    onClick={() => {
                      setTab("parking");
                      if (sheetSnap === "peek") setSheetSnap("half");
                    }}
                  >
                    🅿️ Parking
                  </button>
                </div>

                <div className="preset-strip">
                  {QUICK_ROUTES.slice(0, 2).map((qr) => (
                    <button
                      key={qr.label}
                      className="preset-chip"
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
              </div>

              {/* Hero Route Card (Primary Focus: Summary + Shade/Cool Delta + Start Nav + 4 Metrics) */}
              {route && (
                <div className="card">
                  {route.best_route_reason && !routeLoading && (
                    <div className="best-reason-banner">✨ {route.best_route_reason}</div>
                  )}

                  <div className="delta-strip">
                    {route.is_night ? (
                      <>
                        <span className="delta-chip night">🌙 Night Direct · Pedestrian-Safe</span>
                        <span className="delta-chip">0°C Solar Delta</span>
                      </>
                    ) : (
                      <>
                        <span className="delta-chip cool">🌤️ {route.shade_percentage}% Shaded</span>
                        <span className="delta-chip cool">❄️ -{route.thermal_comfort.cooling_benefit_c}°C vs Sun</span>
                      </>
                    )}
                    {route.uturn_saved_m && route.uturn_saved_m >= 50 ? (
                      <span className="delta-chip">🚶 -{Math.round(route.uturn_saved_m)}m U-turn Saved</span>
                    ) : null}
                  </div>

                  <div className="route-sub-banner">
                    {routeLoading
                      ? "Routing on real Cairo roads..."
                      : `${route.recommendation_banner}${route.real_road_routing ? ` · ${route.total_distance_km} km` : ""}`}
                  </div>

                  {route.turn_by_turn && route.turn_by_turn.length > 0 && (
                    <button
                      className={`start-nav-btn full ${navActive ? "stop" : ""}`}
                      onClick={() => (navActive ? stopNavigation() : startNavigation(0))}
                    >
                      {navActive ? "■ Stop Live 3D Navigation" : "▶ Start Navigation"}
                    </button>
                  )}

                  <div className="metrics" style={{ marginTop: 10 }}>
                    <div className="metric-box">
                      <small>{route.is_night ? "Night Temp" : "Feels-Like"}</small>
                      <div className="metric-val">{route.thermal_comfort.route_feels_like_c}°C</div>
                      <small>
                        {route.is_night
                          ? "Zero solar load"
                          : `vs ${route.thermal_comfort.feels_like_sun_c}°C sun`}
                      </small>
                    </div>
                    <div className="metric-box">
                      <small>Calories</small>
                      <div className="metric-val">{route.health_and_climate.calories_kcal} kcal</div>
                      <small>{route.health_and_climate.active_duration_min} min active</small>
                    </div>
                    <div className="metric-box">
                      <small>
                        {route.activity === "car" || (route.activity === "auto" && route.recommended_mode === "car")
                          ? "CO₂ Saved (Car)"
                          : "CO₂ Saved"}
                      </small>
                      <div className="metric-val">{route.health_and_climate.co2_saved_grams} g</div>
                      <small>
                        {route.activity === "car" || (route.activity === "auto" && route.recommended_mode === "car")
                          ? "Switch to Walk/Transit"
                          : `~${route.health_and_climate.egp_saved_vs_taxi} EGP saved`}
                      </small>
                    </div>
                    <div className="metric-box">
                      <small>Clean Air</small>
                      <div className="metric-val">{route.air_quality.clean_air_score}/100</div>
                      <small>{route.air_quality.rush_hour_active ? "Rush Hour" : "Off-Peak"}</small>
                    </div>
                  </div>

                  {route.transit_details && (
                    <div className="transit-line-card" style={{ marginTop: 10 }}>
                      <span className="transit-pill" style={{ background: route.transit_details.color }}>
                        {route.transit_details.line_name}
                      </span>
                      <div style={{ fontSize: 11.5, marginTop: 3 }}>
                        {route.transit_details.operator} · Every {route.transit_details.headway_min} min · ~{route.transit_details.fare_egp} EGP
                      </div>
                      {route.transit_details.transfer_note && (
                        <div style={{ fontSize: 11.5, color: "#d97706", marginTop: 3, fontWeight: 600 }}>
                          🔄 {route.transit_details.transfer_note}
                        </div>
                      )}
                      <div className="transit-stop-list" style={{ borderLeftColor: route.transit_details.color }}>
                        {route.transit_details.stops.map((st, idx) => (
                          <div key={idx} className="transit-stop-row">
                            <span>
                              {idx === 0 ? "🟢 Board: " : idx === route.transit_details!.stops.length - 1 ? "🔴 Alight: " : "• "}
                              {st.name}
                            </span>
                          </div>
                        ))}
                      </div>
                      <button className="route-here-inline" onClick={() => setTab("transit")}>
                        🚆 Explore All Transit Lines
                      </button>
                    </div>
                  )}

                  {route.nearest_water_fountain && (
                    <div className="water-inline-row">
                      <span>
                        <strong>💧 Water:</strong> {shortLabel(route.nearest_water_fountain.name_en)} (
                        {route.nearest_water_fountain.distance_from_route_m} m)
                      </span>
                      <button
                        className="icon-btn"
                        style={{ padding: "4px 8px", fontSize: 11 }}
                        onClick={() =>
                          routeToPlace(
                            {
                              name: route.nearest_water_fountain!.name_en,
                              subtitle: "Drinking Water / Sabil",
                              coord: route.nearest_water_fountain!.coord,
                            },
                            "walk",
                            "shaded"
                          )
                        }
                      >
                        Go →
                      </button>
                    </div>
                  )}
                </div>
              )}

              {/* Accordion 1: Mode, Routing Preferences & Map Style (Collapsed by default for clean UI) */}
              <div className="card accordion-card">
                <button className="drawer-toggle" onClick={() => setOptionsOpen((v) => !v)}>
                  <span>⚙️ Mode, Preferences & Map</span>
                  <span className="drawer-meta">
                    {activity === "auto" ? "Auto" : activity.replace("_", " ")} · {preference.replace("_", " ")} ·{" "}
                    {basemap === "street" ? "Street 3D" : basemap === "dark" ? "Dark 3D" : "Satellite"} {optionsOpen ? "▴" : "▾"}
                  </span>
                </button>
                {optionsOpen && (
                  <div className="drawer-body">
                    <label>Travel Modes (Tap Any Mode)</label>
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
                            <div style={{ fontWeight: 700, whiteSpace: "nowrap" }}>
                              {modeIcon(m.mode)} {m.label.split(" (")[0]}
                            </div>
                            <div style={{ fontWeight: 700, color: "#059669" }}>{m.duration_min} min</div>
                            <small>{m.est_egp > 0 ? `~${m.est_egp} EGP` : "Free"}</small>
                          </button>
                        );
                      })}
                    </div>

                    {activity === "run" && (
                      <div className="runner-panel">
                        <strong style={{ fontSize: 12 }}>🏃 Runner Mode Settings</strong>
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
                            Avoid Exhaust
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
                          onChange={(e) =>
                            setRunnerSettings({ ...runnerSettings, hydration_interval_km: Number(e.target.value) })
                          }
                        />
                        {route?.runner_summary && (
                          <div style={{ marginTop: 6, fontSize: 11.5 }}>
                            Pace: <strong>{route.runner_summary.pace_min_per_km} min/km</strong> · Water:{" "}
                            <strong>{route.runner_summary.est_hydration_ml} ml</strong> ({route.runner_summary.hydration_stops_needed} stop)
                          </div>
                        )}
                      </div>
                    )}

                    <label style={{ marginTop: 10 }}>Routing Priority</label>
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

                    <label style={{ marginTop: 10 }}>Map Basemap</label>
                    <div className="pills-3">
                      <button className={basemap === "street" ? "active" : ""} onClick={() => handleBasemapChange("street")}>
                        Street 3D
                      </button>
                      <button className={basemap === "dark" ? "active" : ""} onClick={() => handleBasemapChange("dark")}>
                        Dark 3D
                      </button>
                      <button className={basemap === "satellite" ? "active" : ""} onClick={() => handleBasemapChange("satellite")}>
                        Satellite
                      </button>
                    </div>
                  </div>
                )}
              </div>

              {/* Accordion 2: Weather Telemetry & Sun Shadow Hour Slider */}
              <div className="card accordion-card">
                <button className="drawer-toggle" onClick={() => setWeatherOpen((v) => !v)}>
                  <span>☀️ Weather & Sun Hour</span>
                  <span className="drawer-meta">
                    {weatherMode === "live" ? `${weatherMeta.ambientTempC}°C Live` : "35°C Peak"} ·{" "}
                    {`${Math.floor(hour)}:${hour % 1 === 0 ? "00" : "30"}`} {weatherOpen ? "▴" : "▾"}
                  </span>
                </button>
                {weatherOpen && (
                  <div className="drawer-body">
                    <div className="weather-toggle-row">
                      <button
                        className={`weather-pill live ${weatherMode === "live" ? "active" : ""}`}
                        onClick={() => {
                          setWeatherMode("live");
                          setManualHour(false);
                        }}
                      >
                        🌡️ Live {weatherMode === "live" ? `${weatherMeta.ambientTempC}°C Cairo` : "Cairo"}
                      </button>
                      <button
                        className={`weather-pill summer ${weatherMode === "summer_peak" ? "active" : ""}`}
                        onClick={() => {
                          setWeatherMode("summer_peak");
                          setManualHour(false);
                          setHour(14);
                        }}
                      >
                        ☀️ July Peak (35°C)
                      </button>
                    </div>
                    <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 6, marginTop: 8 }}>
                      <label style={{ margin: 0 }}>
                        {(route?.is_night ?? weatherMeta.isNight) ? "🌙 Night Hour:" : "☀️ Cairo Sun Hour:"}{" "}
                        <strong>{`${Math.floor(hour)}:${hour % 1 === 0 ? "00" : "30"}`}</strong>
                      </label>
                      <span style={{ fontSize: 10.5, fontWeight: 700, color: "#0284c7" }}>
                        {(route?.is_night ?? weatherMeta.isNight)
                          ? "🌙 Night Direct"
                          : shadowCount > 0
                          ? `🌑 ${shadowCount.toLocaleString()} live shadows`
                          : "🌤️ Solar Active"}
                      </span>
                    </div>
                    <input
                      type="range"
                      min={0}
                      max={23}
                      step={0.5}
                      value={hour}
                      onChange={(e) => {
                        setManualHour(true);
                        setHour(Number(e.target.value));
                      }}
                    />
                  </div>
                )}
              </div>

              {/* Accordion 3: Spatial Data Proof */}
              {route?.spatial_proof && (
                <div className="card accordion-card">
                  <button className="drawer-toggle" onClick={() => setProofOpen((v) => !v)}>
                    <span>🔬 Data Proof · 1.32M 3D Buildings</span>
                    <span className="drawer-meta">{proofOpen ? "▴ Hide" : "▾ Inspect"}</span>
                  </button>
                  {proofOpen && (
                    <div className="proof-drawer" style={{ marginTop: 8 }}>
                      <div>
                        <strong>Viewport Live Shadows:</strong> {shadowCount.toLocaleString()} polygons (plus{" "}
                        {route.spatial_proof.corridor_buildings_evaluated.toLocaleString()} corridor /{" "}
                        {route.spatial_proof.city_buildings_indexed.toLocaleString()} city 3D buildings)
                      </div>
                      <div>
                        <strong>Solar Geometry:</strong> Alt {route.spatial_proof.solar_altitude_deg}° · Az{" "}
                        {route.spatial_proof.solar_azimuth_deg}° (
                        {route.spatial_proof.is_night ? "Night — 0°C solar load" : `UTCI -${route.spatial_proof.utci_delta_c}°C`}
                        )
                      </div>
                      <div>
                        <strong>Weather Telemetry:</strong> {route.ambient_temp_c ?? weatherMeta.ambientTempC}°C via{" "}
                        {route.weather_source || weatherMeta.weatherSource}
                      </div>
                      {route.spatial_proof.nearest_water_name && (
                        <div>
                          <strong>Nearest Water:</strong> {route.spatial_proof.nearest_water_name} (
                          {route.spatial_proof.nearest_water_distance_m} m)
                        </div>
                      )}
                      <div className="proof-chips">
                        {route.spatial_proof.datasets_used.map((ds) => (
                          <span key={ds} className="proof-chip">{ds}</span>
                        ))}
                      </div>
                    </div>
                  )}
                </div>
              )}

              {/* Accordion 4: Turn-by-Turn Steps */}
              {route?.turn_by_turn && route.turn_by_turn.length > 0 && (
                <div className="card accordion-card">
                  <button className="drawer-toggle" onClick={() => setStepsOpen((v) => !v)}>
                    <span>🗺️ Turn-by-Turn Steps ({route.turn_by_turn.length})</span>
                    <span className="drawer-meta">{stepsOpen ? "▴ Hide" : "▾ View"}</span>
                  </button>
                  {stepsOpen && (
                    <div className="drawer-body">
                      <div className="tbt-list" style={{ maxHeight: 240 }}>
                        {route.turn_by_turn.map((st, idx) => (
                          <button
                            key={idx}
                            className={`tbt-step ${navActive && navStepIdx === idx ? "active" : ""}`}
                            onClick={() => startNavigation(idx)}
                          >
                            <span style={{ fontSize: 15 }}>{st.icon}</span>
                            <div style={{ flex: 1, minWidth: 0 }}>
                              <div style={{ fontWeight: 700 }}>
                                {st.instruction}{" "}
                                {st.distance_m > 0 ? <span style={{ color: "#059669" }}>({st.distance_m} m)</span> : null}
                              </div>
                              {st.landmark && <div className="tbt-step-landmark">📍 {st.landmark}</div>}
                            </div>
                          </button>
                        ))}
                      </div>
                    </div>
                  )}
                </div>
              )}
            </>
          )}

          {tab === "transit" && (
            <div className="card">
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 8 }}>
                <div>
                  <strong>🚆 Public Transit Near {shortLabel(origin.name)}</strong>
                  <small className="muted-sub" style={{ display: "block", marginTop: 2 }}>
                    Metro, East Nile Monorail & Buses serving your area — tap any line to see every stop.
                  </small>
                </div>
                {selectedTransitLine && (
                  <button className="icon-btn" style={{ fontSize: 11, padding: "4px 8px" }} onClick={() => previewTransitLine(null)}>
                    Clear
                  </button>
                )}
              </div>

              {transitLines.length === 0 ? (
                <div className="metric-box" style={{ marginTop: 10 }}>
                  No rapid transit lines within 5.5 km of this pin. Tap GPS or pick Downtown / GUC / Point 90.
                </div>
              ) : (
                transitLines.map((line) => {
                  const isExpanded = expandedLineId === line.id;
                  const isPreviewed = selectedTransitLine?.id === line.id;
                  return (
                    <div key={line.id} className="transit-line-card" style={{ borderColor: isPreviewed ? line.color : undefined }}>
                      <div className="transit-line-head">
                        <div style={{ flex: 1, minWidth: 0 }}>
                          <span className="transit-pill" style={{ background: line.color }}>
                            {line.mode} · ~{line.fare_egp} EGP · Every {line.headway_min} min
                          </span>
                          <div style={{ fontWeight: 700, fontSize: 13 }}>{line.name}</div>
                          <div className="muted-sub" style={{ fontSize: 11.5, marginTop: 2 }}>{line.direction}</div>
                          <div className="accent-emerald" style={{ fontSize: 11.5, marginTop: 4 }}>
                            📍 Nearest Stop: <strong>{line.nearest_stop}</strong> ({Math.round(line.distance_m)} m)
                          </div>
                        </div>
                      </div>

                      <div style={{ display: "flex", gap: 6, marginTop: 8, flexWrap: "wrap" }}>
                        <button
                          className="transit-stop-btn"
                          onClick={() => setExpandedLineId(isExpanded ? null : line.id)}
                        >
                          {isExpanded ? `▲ Hide Stops (${line.stops.length})` : `▼ All ${line.stops.length} Stops`}
                        </button>
                        <button
                          className="transit-stop-btn"
                          style={isPreviewed ? { background: line.color, color: "#fff", borderColor: line.color } : undefined}
                          onClick={() => previewTransitLine(isPreviewed ? null : line)}
                        >
                          {isPreviewed ? "✓ Shown on Map" : "🗺️ Show Line"}
                        </button>
                        <button
                          className="transit-stop-btn"
                          onClick={() => {
                            routeToPlace(
                              {
                                name: line.nearest_stop,
                                subtitle: `${line.name} • ${line.operator}`,
                                coord: line.nearest_stop_coord,
                              },
                              "walk",
                              "shaded"
                            );
                            showToast(`Walking to ${line.nearest_stop}`);
                          }}
                        >
                          🚶 Walk to Stop
                        </button>
                      </div>

                      {isExpanded && (
                        <div className="transit-stop-list" style={{ borderLeftColor: line.color }}>
                          {line.stops.map((st, sIdx) => (
                            <div
                              key={sIdx}
                              className={`transit-stop-row ${sIdx === line.nearest_stop_index ? "nearest" : ""}`}
                            >
                              <span>
                                {sIdx === line.nearest_stop_index ? "📍 " : "• "}
                                {st.name}
                                {st.transfer?.length ? " 🔄" : ""}
                              </span>
                              <button
                                className="transit-stop-btn"
                                onClick={() => {
                                  routeToPlace(
                                    {
                                      name: st.name,
                                      subtitle: `${line.name} Station`,
                                      coord: st.coord,
                                    },
                                    "auto"
                                  );
                                  showToast(`Routing to ${st.name}`);
                                }}
                              >
                                🧭 Go
                              </button>
                            </div>
                          ))}
                        </div>
                      )}
                    </div>
                  );
                })
              )}
            </div>
          )}

          {tab === "parking" && (
            <div className="card">
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 8 }}>
                <strong>🅿️ Shaded Car Parking (Secondary Utility)</strong>
                <button className="icon-btn" style={{ padding: "4px 8px", fontSize: 11 }} onClick={() => setTab("route")}>
                  ← Back to Commute
                </button>
              </div>
              <label>
                Park From: <strong>{parkStart}:00</strong> to <strong>{parkEnd}:00</strong>
              </label>
              <input type="range" min={7} max={17} value={parkStart} onChange={(e) => setParkStart(Number(e.target.value))} />
              <input
                type="range"
                min={parkStart + 1}
                max={20}
                value={parkEnd}
                onChange={(e) => setParkEnd(Number(e.target.value))}
              />
              {parking?.bays.map((b) => (
                <div
                  key={b.id}
                  className="metric-box clickable"
                  style={{ marginTop: 8 }}
                  onClick={() => {
                    mapRef.current?.flyTo({ center: b.coord, zoom: 16.0, pitch: is3D ? 56 : 0, duration: 900 });
                  }}
                >
                  <strong>{b.name_en}</strong> — <span className="accent-emerald">{b.shade_coverage_pct}% Shaded</span>
                  <div>
                    <small>
                      Window: {b.shaded_window} · Cabin ~{b.est_cabin_temp_c}°C (-{b.cabin_heat_reduction_c}°C)
                    </small>
                  </div>
                  <button
                    className="route-here-inline"
                    onClick={(e) => {
                      e.stopPropagation();
                      routeToPlace({ name: b.name_en, subtitle: "Shaded Car Parking", coord: b.coord }, "car", "fastest");
                      showToast(`Driving to ${shortLabel(b.name_en)}`);
                    }}
                  >
                    🚗 Navigate to Shaded Bay
                  </button>
                </div>
              ))}
            </div>
          )}

          {tab === "siting" && (
            <div className="card">
              <strong>📊 B2B / B2G Spatial Location Intelligence</strong>
              <small className="muted-sub" style={{ display: "block", marginTop: 2 }}>
                EPSG:32636 · Role 4 Weighted Siting Formulas (Shaheen et al. + Bröde et al. UTCI)
              </small>
              {siting?.kpi && (
                <div className="kpi-grid-4">
                  {[
                    siting.kpi.high_priority_zones,
                    siting.kpi.avg_shade_cover,
                    siting.kpi.monorail_connectivity,
                    siting.kpi.population_reached,
                  ].map((card) => (
                    <div
                      key={card.label}
                      className="kpi-card"
                      style={{ borderColor: card.colour }}
                      title={card.tooltip}
                    >
                      <small>{card.label}</small>
                      <strong style={{ color: card.colour }}>
                        {typeof card.value === "number" ? card.value.toLocaleString() : card.value}
                      </strong>
                      <span>{card.unit}</span>
                    </div>
                  ))}
                </div>
              )}
              {siting?.recommendations.slice(0, 8).map((s) => (
                <div
                  key={s.id}
                  className="metric-box clickable"
                  style={{ marginTop: 8, borderLeft: s.colour ? `3px solid ${s.colour}` : undefined }}
                  onClick={() => {
                    mapRef.current?.flyTo({ center: s.coord, zoom: 15.8, pitch: is3D ? 56 : 0, duration: 900 });
                    if (window.innerWidth <= 860) setSheetSnap("peek");
                  }}
                >
                  <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 6 }}>
                    <strong>{s.location_name}</strong>
                    <span
                      style={{
                        color: s.colour || "#34d399",
                        fontWeight: 800,
                        whiteSpace: "nowrap",
                        fontSize: 12,
                      }}
                    >
                      {s.priority_score}/100 {s.tier ? `· ${s.tier}` : ""}
                    </span>
                  </div>
                  <div style={{ marginTop: 3 }}>
                    <small className="siting-rationale">
                      <strong>{s.target_b2b_client}:</strong> {s.rationale}
                    </small>
                  </div>
                  {s.factor_breakdown && (
                    <div className="factor-bars">
                      {[
                        ["3D Building Density", s.factor_breakdown.demand_volume_score],
                        ["Shade Deficit", s.factor_breakdown.shade_deficit_score],
                        ["Heat Urgency", s.factor_breakdown.heat_urgency_score],
                        ["Transit/Water Gap", s.factor_breakdown.service_gap_score],
                      ].map(([label, val]) => (
                        <div key={String(label)} className="factor-row">
                          <div className="factor-head">
                            <span>{label}</span>
                            <span>{val}%</span>
                          </div>
                          <div className="factor-track">
                            <div className="factor-fill" style={{ width: `${Math.min(100, Number(val))}%` }} />
                          </div>
                        </div>
                      ))}
                    </div>
                  )}
                  {s.data_justification && (
                    <div className="siting-justif">
                      📌 {s.data_justification}
                    </div>
                  )}
                </div>
              ))}
            </div>
          )}
        </div>
      </aside>

      {/* ===== FULL-SCREEN INTERACTIVE 3D MAP ===== */}
      <div className="map-stage">
        <div className="desktop-overlay-bar">
          {CAIRO_LANDMARKS.map((lm) => (
            <button
              key={lm.id}
              className={`map-chip ${activeLandmark === lm.id ? "active" : ""}`}
              onClick={() => flyToLandmark(lm)}
            >
              {lm.label}
            </button>
          ))}
          <button className="map-chip action-judges" onClick={() => setJudgesOpen(true)}>
            💼 Judges & Docs
          </button>
        </div>

        {navActive && route?.turn_by_turn && route.turn_by_turn[navStepIdx] && (() => {
          const st = route.turn_by_turn![navStepIdx];
          const totalSteps = route.turn_by_turn!.length;
          const displayDistM = navLiveDistM !== null ? navLiveDistM : st.distance_m;
          const remMin = navRemainingM !== null ? Math.max(1, Math.round(navRemainingM / 80)) : null;
          return (
            <div className="nav-hud">
              <div className="nav-status-strip">
                <span className={`nav-status-pill ${navRerouting ? "rerouting" : navGpsMode}`}>
                  {navRerouting
                    ? "🔄 Rerouting..."
                    : navArrived
                      ? "🎉 Arrived"
                      : navGpsMode === "live"
                        ? "🟢 LIVE GPS · Auto-Reroute"
                        : navGpsMode === "simulating"
                          ? "▶ Live 3D Simulation"
                          : "📍 Preview Mode (Not at Start)"}
                </span>
                {navRemainingM !== null && !navArrived && (
                  <span className="nav-rem-chip">
                    {navRemainingM >= 1000
                      ? `${(navRemainingM / 1000).toFixed(1)} km`
                      : `${navRemainingM} m`}{" "}
                    left{remMin ? ` · ~${remMin} min` : ""}
                  </span>
                )}
              </div>
              <div className="nav-hud-main">
                <div className="nav-hud-icon">{navArrived ? "🏁" : st.icon}</div>
                <div className="nav-hud-text">
                  <div className="nav-hud-step-meta">
                    Step {navStepIdx + 1} of {totalSteps}
                    {displayDistM > 0 ? ` · In ${displayDistM} m` : ""}
                    {st.is_shaded ? " · 🌤️ Shaded" : ""}
                  </div>
                  <div className="nav-hud-instruction">
                    {navArrived ? `Arrived at ${shortLabel(dest.name)}` : st.instruction}
                  </div>
                  {st.landmark && !navArrived && <div className="nav-hud-landmark">📍 {st.landmark}</div>}
                </div>
              </div>
              <div className="nav-hud-controls">
                <div style={{ display: "flex", gap: 5, flexWrap: "wrap" }}>
                  <button
                    className="nav-hud-btn"
                    disabled={navStepIdx <= 0}
                    onClick={() => {
                      stopNavSimulation();
                      goToNavStep(navStepIdx - 1, true);
                    }}
                  >
                    ◀ Prev
                  </button>
                  <button
                    className="nav-hud-btn"
                    disabled={navStepIdx >= totalSteps - 1}
                    onClick={() => {
                      stopNavSimulation();
                      goToNavStep(navStepIdx + 1, true);
                    }}
                  >
                    Next ▶
                  </button>
                  <button
                    className={`nav-hud-btn ${navGpsMode === "simulating" ? "active" : ""}`}
                    onClick={toggleNavSimulation}
                    title="Watch live 3D turn-by-turn walkthrough"
                  >
                    {navGpsMode === "simulating" ? "⏸ Pause" : "▶ Simulate"}
                  </button>
                  <button
                    className={`nav-hud-btn ${navVoiceOn ? "active" : ""}`}
                    onClick={() => setNavVoiceOn((v) => !v)}
                    title="Toggle spoken turn-by-turn directions"
                  >
                    {navVoiceOn ? "🔊" : "🔇"}
                  </button>
                  <button
                    className="nav-hud-btn"
                    onClick={() => {
                      navAutoFollowRef.current = true;
                      const c = navLiveCoordRef.current || st.coord;
                      mapRef.current?.flyTo({ center: c, zoom: 17.6, pitch: is3DRef.current ? 62 : 0, duration: 500 });
                    }}
                    title="Re-center on live GPS position"
                  >
                    📍
                  </button>
                </div>
                <button className="nav-hud-btn exit" onClick={stopNavigation}>
                  ✕ End
                </button>
              </div>
            </div>
          );
        })()}

        {toast && <div className="toast-banner">{toast}</div>}

        {pickMode && (
          <div className="map-pick-banner">
            Tap anywhere on the Cairo map to set {pickMode === "origin" ? "Start Pin A" : "Destination Pin B"}
          </div>
        )}
        <main ref={mapEl} className="map-container" />
      </div>

      <JudgesHubModal
        open={judgesOpen}
        uiTheme={uiTheme}
        onClose={() => {
          setJudgesOpen(false);
          if (window.location.hash === "#judges" || window.location.hash === "#docs") {
            window.history.replaceState(null, "", window.location.pathname + window.location.search);
          }
        }}
        totalBuildings={totalCairoBuildings}
        transitStops={health?.transit_stops_loaded}
        waterFountains={health?.hydration_pois_loaded}
      />
    </div>
  );
}
