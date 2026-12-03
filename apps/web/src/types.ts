export type RoutePreference = "shaded" | "fastest" | "clean_air" | "multimodal";
export type ActivityType = "auto" | "walk" | "brisk_walk" | "run" | "ebike" | "escooter" | "car";
export type BasemapMode = "dark" | "street" | "satellite";
export type RunnerGoal = "easy_jog" | "tempo" | "intervals" | "cool_recovery";

export interface RunnerSettings {
  goal: RunnerGoal;
  avoid_traffic: boolean;
  prefer_shade: boolean;
  hydration_interval_km: number;
}

export interface SearchPlace {
  name: string;
  subtitle: string;
  coord: [number, number];
  source?: string;
}

export interface NearbyPOI {
  id: string;
  name_en: string;
  name_ar?: string;
  mode?: string;
  operator?: string;
  poi_type?: string;
  is_free?: boolean;
  distance_m: number;
  coord: [number, number];
}

export interface HealthResponse {
  status: string;
  project: string;
  buildings_source: string;
  transit_source?: string;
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

export interface ModeRecommendation {
  mode: string;
  label: string;
  duration_min: number;
  est_egp: number;
  calories_kcal: number;
  co2_saved_g: number;
  recommended: boolean;
  reason: string;
}

export interface TurnStep {
  icon: string;
  instruction: string;
  distance_m: number;
  landmark?: string;
  is_shaded?: boolean;
  coord: [number, number];
}

export interface TransitStopItem {
  name: string;
  name_ar?: string;
  coord: [number, number];
  transfer?: string[];
}

export interface TransitDetails {
  line_name: string;
  operator: string;
  color: string;
  headway_min: number;
  fare_egp: number;
  transfer_note?: string | null;
  stops: TransitStopItem[];
}

export interface TransitLineInfo {
  id: string;
  name: string;
  name_ar?: string;
  mode: string;
  operator: string;
  color: string;
  direction: string;
  fare_egp: number;
  headway_min: number;
  hours: string;
  nearest_stop: string;
  nearest_stop_ar?: string;
  nearest_stop_coord: [number, number];
  distance_m: number;
  nearest_stop_index: number;
  stops: TransitStopItem[];
}

export interface RouteResponse {
  preference: RoutePreference;
  activity: ActivityType;
  hour: number;
  real_road_routing?: boolean;
  crosswalk_shortcuts?: number;
  uturn_saved_m?: number;
  recommended_mode?: string;
  mode_recommendations?: ModeRecommendation[];
  transit_details?: TransitDetails | null;
  turn_by_turn?: TurnStep[];
  runner_summary?: {
    goal: RunnerGoal;
    goal_label: string;
    pace_min_per_km: number;
    est_hydration_ml: number;
    hydration_stops_needed: number;
    avoid_traffic: boolean;
    prefer_shade: boolean;
  } | null;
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
