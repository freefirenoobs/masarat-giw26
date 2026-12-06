import type {
  ActivityType,
  HealthResponse,
  NearbyPOI,
  RoutePreference,
  RouteResponse,
  RunnerSettings,
  SearchPlace,
  ShadedParkingResponse,
  SitingResponse,
  TransitLineInfo,
  WeatherMode,
} from "./types";

export const API_BASE =
  import.meta.env.VITE_API_BASE ||
  (typeof window !== "undefined" && window.location.hostname.endsWith("masarat.app")
    ? "https://masarat-api.masarat.app"
    : "http://127.0.0.1:8000");

export async function fetchHealth(): Promise<HealthResponse> {
  const res = await fetch(`${API_BASE}/api/v1/health`);
  return res.json();
}

export async function fetchTransitLines(
  lon: number,
  lat: number,
  maxDistM = 4500
): Promise<TransitLineInfo[]> {
  const res = await fetch(`${API_BASE}/api/v1/transit/lines?lon=${lon}&lat=${lat}&max_dist_m=${maxDistM}`);
  const data = await res.json();
  return data.lines || [];
}

export async function fetchNearby(
  lon: number,
  lat: number,
  kind: "transit" | "water" | "parking",
  limit = 5
): Promise<NearbyPOI[]> {
  const res = await fetch(`${API_BASE}/api/v1/nearby?lon=${lon}&lat=${lat}&kind=${kind}&limit=${limit}`);
  const data = await res.json();
  return data.results || [];
}

export async function searchPlaces(q: string): Promise<SearchPlace[]> {
  if (q.trim().length < 2) return [];
  const res = await fetch(`${API_BASE}/api/v1/geocode/search?q=${encodeURIComponent(q.trim())}&limit=6`);
  const data = await res.json();
  return data.results || [];
}

export async function reverseGeocode(lon: number, lat: number): Promise<{ label: string; coord: [number, number] }> {
  const res = await fetch(`${API_BASE}/api/v1/geocode/reverse?lon=${lon}&lat=${lat}`);
  return res.json();
}

export async function fetchMapLayers(
  hour?: number,
  weatherMode: WeatherMode = "live",
  includeBuildings = true
) {
  const qs = new URLSearchParams({
    weather_mode: weatherMode,
    include_buildings: String(includeBuildings),
  });
  if (hour !== undefined) qs.set("hour", String(hour));
  const res = await fetch(`${API_BASE}/api/v1/map/layers?${qs.toString()}`);
  return res.json();
}

export async function planRoute(params: {
  origin: [number, number];
  destination: [number, number];
  preference: RoutePreference;
  activity: ActivityType;
  weather_mode?: WeatherMode;
  hour?: number;
  month?: number;
  ambient_temp_c?: number;
  runner_settings?: RunnerSettings;
}): Promise<RouteResponse> {
  const res = await fetch(`${API_BASE}/api/v1/route/plan`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(params),
  });
  return res.json();
}

export async function fetchShadedParking(startHour: number, endHour: number): Promise<ShadedParkingResponse> {
  const res = await fetch(`${API_BASE}/api/v1/parking/shaded?start_hour=${startHour}&end_hour=${endHour}`);
  return res.json();
}

export async function fetchSiting(assetType = "all"): Promise<SitingResponse> {
  const res = await fetch(`${API_BASE}/api/v1/siting/recommendations?asset_type=${assetType}`);
  return res.json();
}
