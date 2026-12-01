export type RoutePreference = "shaded" | "fastest" | "clean_air" | "multimodal";
export type ActivityType = "walk" | "brisk_walk" | "run" | "escooter";
export type BasemapMode = "dark" | "street" | "satellite";

export interface HealthResponse {
  status: string;
  project: string;
  buildings_source: string;
  buildings_loaded: number;
  greater_cairo_tiles_ready?: boolean;
  greater_cairo_stats?: {
    overture_release?: string;
    total_buildings: number;
    zone_a_shadow_buildings: number;
    mbtiles_size_mb: number;
    sources?: Record<string, number>;
  } | null;
  transit_stops_loaded: number;
  hydration_pois_loaded: number;
  parking_bays_loaded: number;
}

export interface PresetPoint {
  id: string;
  name: string;
  coord: [number, number];
}

export interface RouteResponse {
  preference: RoutePreference;
  activity: ActivityType;
  hour: number;
  recommendation_banner: string;
  total_distance_km: number;
  active_distance_km: number;
  shade_percentage: number;
  thermal_comfort: {
    ambient_air_c: number;
    feels_like_sun_c: number;
    feels_like_shade_c: number;
    route_feels_like_c: number;
    cooling_benefit_c: number;
  };
  health_and_climate: {
    calories_kcal: number;
    active_duration_min: number;
    co2_saved_grams: number;
    egp_saved_vs_taxi: number;
  };
  air_quality: {
    clean_air_score: number;
    air_quality_label: string;
    rush_hour_active: boolean;
  };
  nearest_water_fountain: {
    name_en: string;
    name_ar?: string;
    poi_type: string;
    is_free: boolean;
    distance_from_route_m: number;
    coord: [number, number];
  } | null;
  nearest_escooter_zone: {
    name_en: string;
    operator: string;
    distance_m: number;
  } | null;
  legs: Array<{
    mode: string;
    label: string;
    distance_m: number;
    duration_min: number;
    fare_egp?: number;
    coords: [number, number][];
  }>;
  geojson: GeoJSON.Feature<GeoJSON.LineString>;
}

export interface ShadedParkingResponse {
  window: string;
  unshaded_car_cabin_c: number;
  bays: Array<{
    id: string;
    name_en: string;
    coord: [number, number];
    is_park_and_ride: boolean;
    near_station?: string;
    shade_coverage_pct: number;
    shaded_window: string;
    casting_building: string;
    est_cabin_temp_c: number;
    cabin_heat_reduction_c: number;
    rating: string;
  }>;
}

export interface SitingResponse {
  recommendations: Array<{
    id: string;
    location_name: string;
    coord: [number, number];
    asset_type: string;
    priority_score: number;
    target_b2b_client: string;
    rationale: string;
  }>;
}
