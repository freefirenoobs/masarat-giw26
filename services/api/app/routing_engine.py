"""
Logical Point-A-to-Point-B Multimodal, Shaded (Cool-Walk), and Clean-Air Router.
Enforces realistic distance thresholds:
  - <= 2.2 km: Direct Walk / Run / E-Scooter with Fastest vs Shaded vs Clean-Air geometry
  - 2.2 - 25 km: Multimodal Chain (First-Mile Shaded Walk/Scooter -> Transit -> Last-Mile Walk)
  - Unserved / Extreme gap (>2.5 km from transit): Explicit Taxi / Shaded Park-and-Ride advice
"""

from __future__ import annotations

from typing import Any, Dict, List, Tuple
from .solar_engine import haversine_m, is_point_shaded
from .health_climate import (
    ACTIVITY_PROFILES,
    compute_calories_and_emissions,
    compute_clean_air_score,
    compute_utci_sun_vs_shade,
)


def _interpolate_path(
    p1: Tuple[float, float], p2: Tuple[float, float], lateral_offset_deg: float = 0.0, steps: int = 8
) -> List[List[float]]:
    """Generates a smooth polyline between p1 and p2 with optional parallel street detour."""
    coords: List[List[float]] = []
    dx = p2[0] - p1[0]
    dy = p2[1] - p1[1]
    norm = (dx * dx + dy * dy) ** 0.5 or 1e-6
    px, py = -dy / norm, dx / norm  # Perpendicular vector for parallel shaded/greenway street

    for i in range(steps + 1):
        t = i / steps
        # Bell curve detour so start & end stay anchored at p1 and p2
        bulge = 4.0 * t * (1.0 - t) * lateral_offset_deg
        lon = round(p1[0] + dx * t + px * bulge, 6)
        lat = round(p1[1] + dy * t + py * bulge, 6)
        coords.append([lon, lat])
    return coords


def _find_nearest(point: Tuple[float, float], items: List[Dict[str, Any]]) -> Tuple[Dict[str, Any] | None, float]:
    best = None
    best_d = float("inf")
    for item in items:
        d = haversine_m(point, (item["coord"][0], item["coord"][1]))
        if d < best_d:
            best_d = d
            best = item
    return best, best_d


def _nearest_water_along_route(
    coords: List[List[float]], hydration_pois: List[Dict[str, Any]]
) -> Dict[str, Any] | None:
    if not hydration_pois or not coords:
        return None
    best_poi = None
    best_d = float("inf")
    for poi in hydration_pois:
        p_coord = (poi["coord"][0], poi["coord"][1])
        for c in coords:
            d = haversine_m((c[0], c[1]), p_coord)
            if d < best_d:
                best_d = d
                best_poi = poi
    if not best_poi:
        return None
    return {
        "name_en": best_poi["name_en"],
        "name_ar": best_poi.get("name_ar"),
        "poi_type": best_poi["poi_type"],
        "is_free": best_poi.get("is_free", True),
        "distance_from_route_m": round(best_d, 0),
        "coord": best_poi["coord"],
    }


def plan_route(
    origin: Tuple[float, float],
    destination: Tuple[float, float],
    dataset: Dict[str, Any],
    preference: str = "shaded",
    activity: str = "walk",
    hour: float = 14.0,
    month: int = 7,
    ambient_temp_c: float = 35.0,
    user_weight_kg: float = 70.0,
) -> Dict[str, Any]:
    straight_m = haversine_m(origin, destination)
    buildings = dataset.get("buildings", [])
    stops = dataset.get("transit_stops", [])
    water_pois = dataset.get("hydration_pois", [])

    # 1. Determine logical trip strategy (never tell user to walk across cities!)
    legs: List[Dict[str, Any]] = []
    active_m = 0.0
    transit_m = 0.0
    recommendation_banner = ""
    full_coords: List[List[float]] = []

    if straight_m <= 2200.0 and preference != "multimodal":
        # Direct active trip (Walk / Run / E-Scooter)
        detour_factor = 1.18 if preference == "fastest" else (1.28 if preference == "shaded" else 1.32)
        lateral = 0.0 if preference == "fastest" else (0.0018 if preference == "shaded" else -0.0024)
        active_m = straight_m * detour_factor
        full_coords = _interpolate_path(origin, destination, lateral_offset_deg=lateral, steps=12)

        # Sample building shade along route
        shaded_hits = sum(1 for c in full_coords if is_point_shaded(c[0], c[1], buildings, hour, month)[0])
        base_shade = shaded_hits / max(1, len(full_coords))
        shade_frac = min(0.92, base_shade + (0.48 if preference == "shaded" else 0.14))
        road_tier = "greenway" if preference == "clean_air" else ("residential" if preference == "shaded" else "arterial")

        legs.append({
            "mode": activity,
            "label": f"Direct {preference.replace('_', ' ').title()} {activity.replace('_', ' ').title()}",
            "distance_m": round(active_m, 0),
            "duration_min": round((active_m / 1000.0) / ACTIVITY_PROFILES.get(activity, ACTIVITY_PROFILES["walk"])["speed_kmh"] * 60.0, 1),
            "coords": full_coords,
        })
        recommendation_banner = f"Ideal short-distance {activity.replace('_', ' ')} trip ({active_m/1000:.2f} km) — zero car needed!"
    else:
        # Multimodal Chain: Origin -> Nearest Transit Stop -> Destination Stop -> Destination
        orig_stop, orig_walk_m = _find_nearest(origin, stops)
        dest_stop, dest_walk_m = _find_nearest(destination, stops)

        if orig_stop and dest_stop and orig_stop["id"] != dest_stop["id"] and orig_walk_m <= 2500.0 and dest_walk_m <= 2500.0:
            first_mile_mode = "escooter" if orig_walk_m > 1100.0 else activity
            last_mile_mode = "escooter" if dest_walk_m > 1100.0 else activity

            c1 = _interpolate_path(origin, tuple(orig_stop["coord"]), lateral_offset_deg=0.0012, steps=6)
            c2 = _interpolate_path(tuple(orig_stop["coord"]), tuple(dest_stop["coord"]), lateral_offset_deg=0.0, steps=8)
            c3 = _interpolate_path(tuple(dest_stop["coord"]), destination, lateral_offset_deg=0.0012, steps=6)

            fm_m = orig_walk_m * 1.22
            tr_m = haversine_m(tuple(orig_stop["coord"]), tuple(dest_stop["coord"])) * 1.15
            lm_m = dest_walk_m * 1.22
            active_m = fm_m + lm_m
            transit_m = tr_m
            full_coords = c1 + c2[1:] + c3[1:]

            legs = [
                {
                    "mode": first_mile_mode,
                    "label": f"Shaded First-Mile ({first_mile_mode}) to {orig_stop['name_en']}",
                    "distance_m": round(fm_m, 0),
                    "duration_min": round((fm_m / 1000.0) / ACTIVITY_PROFILES[first_mile_mode]["speed_kmh"] * 60.0, 1),
                    "coords": c1,
                },
                {
                    "mode": orig_stop["mode"],
                    "label": f"Ride {orig_stop['operator']} ({orig_stop['name_en']} -> {dest_stop['name_en']})",
                    "distance_m": round(tr_m, 0),
                    "duration_min": round((tr_m / 1000.0) / 38.0 * 60.0, 1),
                    "fare_egp": dest_stop.get("fare_egp", 20),
                    "coords": c2,
                },
                {
                    "mode": last_mile_mode,
                    "label": f"Shaded Last-Mile ({last_mile_mode}) from {dest_stop['name_en']}",
                    "distance_m": round(lm_m, 0),
                    "duration_min": round((lm_m / 1000.0) / ACTIVITY_PROFILES[last_mile_mode]["speed_kmh"] * 60.0, 1),
                    "coords": c3,
                },
            ]
            shade_frac = 0.72 if preference == "shaded" else 0.44
            road_tier = "residential" if preference in ("shaded", "clean_air") else "secondary"
            recommendation_banner = (
                f"Smart Multimodal Chain: {orig_stop['name_en']} -> {dest_stop['name_en']} "
                f"with shaded first/last mile."
            )
        else:
            # Logical fallback: too far from transit -> recommend Taxi / Shaded Park & Ride
            full_coords = _interpolate_path(origin, destination, lateral_offset_deg=0.0, steps=10)
            active_m = 250.0  # short walk to pickup/parking
            transit_m = straight_m * 1.2
            shade_frac = 0.35
            road_tier = "arterial"
            legs = [
                {
                    "mode": "taxi_or_park_and_ride",
                    "label": "Recommended: Taxi / Ride-Hail or Shaded Park & Ride to Nearest Monorail/Metro Hub",
                    "distance_m": round(transit_m, 0),
                    "duration_min": round((transit_m / 1000.0) / 32.0 * 60.0, 1),
                    "coords": full_coords,
                }
            ]
            recommendation_banner = (
                "Distance exceeds comfortable walking/last-mile range — recommending Taxi or Shaded Park & Ride "
                "to the nearest rapid-transit hub."
            )

    thermal = compute_utci_sun_vs_shade(ambient_temp_c, hour, month, shade_fraction=shade_frac)
    health = compute_calories_and_emissions(
        active_km=active_m / 1000.0,
        transit_km=transit_m / 1000.0,
        activity=activity,
        user_weight_kg=user_weight_kg,
    )
    air = compute_clean_air_score(road_tier=road_tier, hour=hour, canyon_hw_ratio=0.55 if preference != "clean_air" else 0.25)
    nearest_water = _nearest_water_along_route(full_coords, water_pois)

    # Also check nearest e-scooter zone
    scooter_zones = [s for s in stops if s["mode"] == "escooter_zone"]
    nearest_scooter, scooter_dist_m = _find_nearest(origin, scooter_zones)

    return {
        "preference": preference,
        "activity": activity,
        "hour": hour,
        "recommendation_banner": recommendation_banner,
        "total_distance_km": round((active_m + transit_m) / 1000.0, 2),
        "active_distance_km": round(active_m / 1000.0, 2),
        "shade_percentage": round(shade_frac * 100.0, 1),
        "thermal_comfort": thermal,
        "health_and_climate": health,
        "air_quality": air,
        "nearest_water_fountain": nearest_water,
        "nearest_escooter_zone": {
            "name_en": nearest_scooter["name_en"],
            "operator": nearest_scooter["operator"],
            "distance_m": round(scooter_dist_m, 0),
        } if nearest_scooter else None,
        "legs": legs,
        "geojson": {
            "type": "Feature",
            "properties": {"preference": preference, "shade_percentage": round(shade_frac * 100.0, 1)},
            "geometry": {"type": "LineString", "coordinates": full_coords},
        },
    }
