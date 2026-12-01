import type {
  ActivityType,
  HealthResponse,
  RoutePreference,
  RouteResponse,
  ShadedParkingResponse,
  SitingResponse,
} from "./types";

export const API_BASE = import.meta.env.VITE_API_BASE || "http://127.0.0.1:8000";

export async function fetchHealth(): Promise<HealthResponse> {
  const res = await fetch(`${API_BASE}/api/v1/health`);
  return res.json();
}

export async function fetchMapLayers(hour: number, month = 7, includeBuildings = true) {
  const res = await fetch(
    `${API_BASE}/api/v1/map/layers?hour=${hour}&month=${month}&include_buildings=${includeBuildings}`
  );
  return res.json();
}

export async function planRoute(params: {
  origin: [number, number];
  destination: [number, number];
  preference: RoutePreference;
  activity: ActivityType;
  hour: number;
  ambient_temp_c?: number;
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
