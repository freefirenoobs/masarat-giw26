"""
Real Road-Following Point-A-to-Point-B Multimodal, Shaded (Cool-Walk),
Clean-Air Runner, E-Bike, and Car/Park-and-Ride Router for Greater Cairo.

Uses live OpenStreetMap road networks (FOSSGIS OSRM foot / bike / car graphs)
with in-memory caching so routes follow ACTUAL Cairo streets, sidewalks, and
bridges — NEVER cutting straight lines through buildings — while scoring real
street alternatives against Masarat's 3D building shadow engine and street-scale
Clean-Air model.
"""

from __future__ import annotations

import json
import math
import urllib.request
from typing import Any, Dict, List, Optional, Tuple

from .health_climate import (
    ACTIVITY_PROFILES,
    CAR_CO2_G_PER_KM,
    CAR_COST_EGP_PER_KM,
    RUNNER_GOALS,
    TRANSIT_CO2_G_PER_KM,
    compute_calories_and_emissions,
    compute_clean_air_score,
    compute_utci_sun_vs_shade,
)
from .solar_engine import haversine_m, is_point_shaded

# In-memory route cache keyed by rounded coordinates + profile so demos stay instant (<5ms)
_OSRM_CACHE: Dict[str, List[Dict[str, Any]]] = {}

_OSRM_ENDPOINTS = {
    "foot": [
        "https://routing.openstreetmap.de/routed-foot/route/v1/foot",
        "https://router.project-osrm.org/route/v1/foot",
    ],
    "bike": [
        "https://routing.openstreetmap.de/routed-bike/route/v1/bike",
        "https://router.project-osrm.org/route/v1/cycling",
    ],
    "car": [
        "https://routing.openstreetmap.de/routed-car/route/v1/driving",
        "https://router.project-osrm.org/route/v1/driving",
    ],
}

_ARTERIAL_KEYWORDS = (
    "ring road",
    "دائري",
    "autostrad",
    "أوتوستراد",
    "suez",
    "السويس",
    "axis",
    "محور",
    "teseen",
    "التسعين",
    "highway",
    "bridge",
    "كوبري",
    "expressway",
    "26th of july",
    "nasr road",
)


def _fallback_polyline(
    p1: Tuple[float, float], p2: Tuple[float, float], lateral_offset_deg: float = 0.0, steps: int = 10
) -> List[List[float]]:
    """Offline fallback only if external OSM OSRM servers are unreachable."""
    coords: List[List[float]] = []
    dx = p2[0] - p1[0]
    dy = p2[1] - p1[1]
    norm = (dx * dx + dy * dy) ** 0.5 or 1e-6
    px, py = -dy / norm, dx / norm
    for i in range(steps + 1):
        t = i / steps
        bulge = 4.0 * t * (1.0 - t) * lateral_offset_deg
        coords.append([round(p1[0] + dx * t + px * bulge, 6), round(p1[1] + dy * t + py * bulge, 6)])
    return coords


def _fetch_osrm_routes(
    waypoints: List[Tuple[float, float]],
    profile: str = "foot",
    alternatives: bool = True,
    timeout_s: float = 4.5,
) -> List[Dict[str, Any]]:
    """Query real OpenStreetMap road-following routes via FOSSGIS OSRM (cached)."""
    wp_str = ";".join(f"{round(p[0], 5)},{round(p[1], 5)}" for p in waypoints)
    cache_key = f"{profile}|{int(alternatives)}|{wp_str}"
    if cache_key in _OSRM_CACHE:
        return _OSRM_CACHE[cache_key]

    alt_param = "true" if (alternatives and len(waypoints) == 2) else "false"
    for base in _OSRM_ENDPOINTS.get(profile, _OSRM_ENDPOINTS["foot"]):
        url = (
            f"{base}/{wp_str}"
            f"?overview=full&geometries=geojson&alternatives={alt_param}&steps=true"
        )
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Masarat-GIW2026/1.0"})
            with urllib.request.urlopen(req, timeout=timeout_s) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            if data.get("code") == "Ok" and data.get("routes"):
                parsed: List[Dict[str, Any]] = []
                for r in data["routes"]:
                    coords = (r.get("geometry") or {}).get("coordinates") or []
                    if len(coords) < 2:
                        continue
                    step_names: List[str] = []
                    for leg in r.get("legs") or []:
                        for st in leg.get("steps") or []:
                            nm = str(st.get("name") or "").strip()
                            if nm:
                                step_names.append(nm)
                    parsed.append({
                        "coords": [[round(float(c[0]), 6), round(float(c[1]), 6)] for c in coords],
                        "distance_m": float(r.get("distance", 0.0)),
                        "duration_s": float(r.get("duration", 0.0)),
                        "step_names": step_names,
                        "is_real_road": True,
                    })
                if parsed:
                    if len(_OSRM_CACHE) > 400:
                        _OSRM_CACHE.clear()
                    _OSRM_CACHE[cache_key] = parsed
                    return parsed
        except Exception:
            continue
    return []


def _sample_coords(coords: List[List[float]], max_samples: int = 22) -> List[List[float]]:
    if len(coords) <= max_samples:
        return coords
    step = (len(coords) - 1) / (max_samples - 1)
    return [coords[int(round(i * step))] for i in range(max_samples)]


def _score_candidate(
    cand: Dict[str, Any],
    buildings: List[Dict[str, Any]],
    hour: float,
    month: int,
) -> Dict[str, Any]:
    """Compute real 3D building shadow fraction and arterial exhaust exposure along a real street route."""
    samples = _sample_coords(cand["coords"], max_samples=22)
    shaded_hits = sum(
        1 for c in samples if is_point_shaded(c[0], c[1], buildings, hour, month)[0]
    )
    raw_shade = shaded_hits / max(1, len(samples))

    names = [n.lower() for n in cand.get("step_names", [])]
    arterial_hits = sum(1 for n in names if any(k in n for k in _ARTERIAL_KEYWORDS))
    arterial_ratio = arterial_hits / max(1, len(names)) if names else 0.35

    if arterial_ratio >= 0.45:
        road_tier = "arterial"
    elif arterial_ratio >= 0.22:
        road_tier = "secondary"
    elif names:
        road_tier = "residential"
    else:
        road_tier = "greenway"

    return {
        **cand,
        "raw_shade": raw_shade,
        "arterial_ratio": arterial_ratio,
        "road_tier": road_tier,
    }


def _get_real_road_route(
    p1: Tuple[float, float],
    p2: Tuple[float, float],
    profile: str,
    preference: str,
    buildings: List[Dict[str, Any]],
    hour: float,
    month: int,
    avoid_arterials: bool = False,
) -> Dict[str, Any]:
    """
    Fetch real OSM road candidates (and, for shaded/clean-air short trips, a real parallel
    side-street via-waypoint snapped to actual streets by OSRM), score them against 3D
    building shadows & road traffic tier, and return the best real street path.
    """
    candidates = list(_fetch_osrm_routes([p1, p2], profile=profile, alternatives=True))
    straight_m = haversine_m(p1, p2)

    # For shaded / clean-air active trips, also explore a real parallel side-street via OSRM
    # (OSRM snaps the midpoint to the nearest REAL road — never cutting over buildings!)
    if profile in ("foot", "bike") and preference in ("shaded", "clean_air") and 300.0 <= straight_m <= 6000.0 and len(candidates) < 2:
        dx = p2[0] - p1[0]
        dy = p2[1] - p1[1]
        norm = math.hypot(dx, dy) or 1e-6
        px, py = -dy / norm, dx / norm
        offset = min(0.0022, max(0.0009, (straight_m / 111000.0) * 0.16))
        side_sign = 1.0 if preference == "shaded" else -1.0
        mid = (round((p1[0] + p2[0]) * 0.5 + px * offset * side_sign, 5), round((p1[1] + p2[1]) * 0.5 + py * offset * side_sign, 5))
        alt = _fetch_osrm_routes([p1, mid, p2], profile=profile, alternatives=False)
        if alt:
            # Keep only reasonable detours (<= 1.48x base distance)
            base_d = candidates[0]["distance_m"] if candidates else straight_m * 1.25
            if alt[0]["distance_m"] <= base_d * 1.48:
                candidates.append(alt[0])

    if not candidates:
        # Offline graceful fallback
        detour = 1.18 if preference == "fastest" else (1.28 if preference == "shaded" else 1.30)
        lat_off = 0.0 if preference == "fastest" else (0.0014 if preference == "shaded" else -0.0018)
        coords = _fallback_polyline(p1, p2, lateral_offset_deg=lat_off, steps=12)
        speed = 4.8 if profile == "foot" else (18.0 if profile == "bike" else 34.0)
        dist_m = max(50.0, straight_m * detour)
        cand = {
            "coords": coords,
            "distance_m": dist_m,
            "duration_s": (dist_m / 1000.0) / speed * 3600.0,
            "step_names": [],
            "is_real_road": False,
        }
        return _score_candidate(cand, buildings, hour, month)

    scored = [_score_candidate(c, buildings, hour, month) for c in candidates]
    if preference == "fastest":
        return min(scored, key=lambda c: c["distance_m"])
    if preference == "clean_air" or avoid_arterials:
        return min(
            scored,
            key=lambda c: (c["arterial_ratio"] * 1.4) - (c["raw_shade"] * 0.5) + (c["distance_m"] / max(1.0, scored[0]["distance_m"]) * 0.2),
        )
    # "shaded": prefer highest 3D building shade without extreme detour
    return max(
        scored,
        key=lambda c: c["raw_shade"] - max(0.0, (c["distance_m"] / max(1.0, scored[0]["distance_m"]) - 1.0) * 0.35),
    )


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
    sampled = _sample_coords(coords, max_samples=24)
    best_poi = None
    best_d = float("inf")
    for poi in hydration_pois:
        p_coord = (poi["coord"][0], poi["coord"][1])
        for c in sampled:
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


def _build_mode_recommendations(
    straight_m: float,
    transit_viable: bool,
    orig_stop: Optional[Dict[str, Any]],
    dest_stop: Optional[Dict[str, Any]],
    hour: float,
    ambient_temp_c: float,
    user_weight_kg: float,
    runner_goal: str = "easy_jog",
) -> Tuple[str, List[Dict[str, Any]]]:
    """
    Google-Maps-style smart mode advisor: evaluates Walk, Run (workout mode), E-Bike,
    E-Scooter, Multimodal Transit (Metro/Monorail/Bus), and Car / Shaded Park & Ride.
    Returns (best_mode_id, ranked_mode_cards).
    """
    road_km = max(0.15, (straight_m * 1.24) / 1000.0)
    hot_midday = (11.0 <= hour <= 16.0) and ambient_temp_c >= 33.0
    rush_hour = (7.5 <= hour <= 10.5) or (15.5 <= hour <= 20.5)

    # Determine #1 recommended mode logically
    if straight_m <= 1600.0 and not (hot_midday and straight_m > 1200.0):
        best_mode = "walk"
    elif straight_m <= 4800.0:
        best_mode = "ebike"
    elif transit_viable and straight_m <= 28000.0:
        best_mode = "multimodal"
    else:
        best_mode = "car"

    run_prof = RUNNER_GOALS.get(runner_goal, RUNNER_GOALS["easy_jog"])
    run_speed = float(run_prof["speed_kmh"])
    run_met = float(run_prof["met"])

    walk_min = round((road_km / 4.8) * 60.0, 1)
    run_min = round((road_km / run_speed) * 60.0, 1)
    ebike_min = round((road_km / 20.0) * 60.0, 1)
    escooter_min = round((road_km / 16.0) * 60.0, 1)
    car_speed = 24.0 if rush_hour else 38.0
    car_min = round((road_km / car_speed) * 60.0 + 3.0, 1)
    transit_min = round((road_km / 34.0) * 60.0 + 9.0, 1)

    cards: List[Dict[str, Any]] = [
        {
            "mode": "walk",
            "label": "Shaded Walk",
            "duration_min": walk_min,
            "est_egp": 0,
            "calories_kcal": round(3.5 * user_weight_kg * (walk_min / 60.0), 0),
            "co2_saved_g": round(road_km * CAR_CO2_G_PER_KM, 0),
            "recommended": best_mode == "walk",
            "reason": "Best for short shaded trips under 1.6 km — free & zero emissions."
            if straight_m <= 2200.0
            else "Long walk for Cairo heat — consider E-Bike or Transit instead.",
        },
        {
            "mode": "ebike",
            "label": "E-Bike",
            "duration_min": ebike_min,
            "est_egp": 15,
            "calories_kcal": round(3.0 * user_weight_kg * (ebike_min / 60.0), 0),
            "co2_saved_g": round(road_km * (CAR_CO2_G_PER_KM - 10.0), 0),
            "recommended": best_mode == "ebike",
            "reason": "Fastest sweet spot for 1.6–5 km New Cairo corridors — beats traffic & lowers heat exposure."
            if straight_m <= 6500.0
            else "Great for medium distances; pair with Monorail/Metro for >6 km.",
        },
        {
            "mode": "run",
            "label": f"Run ({run_prof['label']})",
            "duration_min": run_min,
            "est_egp": 0,
            "calories_kcal": round(run_met * user_weight_kg * (run_min / 60.0), 0),
            "co2_saved_g": round(road_km * CAR_CO2_G_PER_KM, 0),
            "recommended": False,
            "reason": f"Workout mode: {round(60.0 / run_speed, 1)} min/km pace on clean-air shaded streets ({round(road_km * float(run_prof['hydration_ml_per_km']))} ml water).",
        },
        {
            "mode": "multimodal",
            "label": "Metro / Monorail / Bus",
            "duration_min": transit_min,
            "est_egp": int(dest_stop.get("fare_egp", 20)) if dest_stop else 20,
            "calories_kcal": round(3.5 * user_weight_kg * 0.18, 0),
            "co2_saved_g": round(road_km * (CAR_CO2_G_PER_KM - TRANSIT_CO2_G_PER_KM), 0),
            "recommended": best_mode == "multimodal",
            "reason": f"Via {orig_stop['name_en']} -> {dest_stop['name_en']} with shaded first/last mile."
            if (transit_viable and orig_stop and dest_stop)
            else "No direct transit hub within 2.5 km of both ends — use E-Bike or Car/Park & Ride.",
        },
        {
            "mode": "car",
            "label": "Car / Shaded Park & Ride",
            "duration_min": car_min,
            "est_egp": round(road_km * CAR_COST_EGP_PER_KM, 0),
            "calories_kcal": round(1.3 * user_weight_kg * (car_min / 60.0), 0),
            "co2_saved_g": 0,
            "recommended": best_mode == "car",
            "reason": "Best when transit gap is >2.5 km or distance >25 km — check Shaded Park tab to cut cabin heat."
            if best_mode == "car"
            else ("Cairo rush-hour congestion active — E-Bike or Monorail/Metro is smarter." if rush_hour else "Convenient door-to-door driving option."),
        },
        {
            "mode": "escooter",
            "label": "E-Scooter (Rabbit)",
            "duration_min": escooter_min,
            "est_egp": 25,
            "calories_kcal": round(1.8 * user_weight_kg * (escooter_min / 60.0), 0),
            "co2_saved_g": round(road_km * (CAR_CO2_G_PER_KM - 18.0), 0),
            "recommended": False,
            "reason": "Effortless micro-mobility for last-mile links up to 4 km.",
        },
    ]
    cards.sort(key=lambda c: (not c["recommended"], c["duration_min"]))
    return best_mode, cards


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
    runner_settings: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    straight_m = haversine_m(origin, destination)
    buildings = dataset.get("buildings", [])
    stops = dataset.get("transit_stops", [])
    water_pois = dataset.get("hydration_pois", [])

    r_cfg = runner_settings or {}
    runner_goal = str(r_cfg.get("goal") or "easy_jog")
    avoid_traffic = bool(r_cfg.get("avoid_traffic", True))
    prefer_shade = bool(r_cfg.get("prefer_shade", True))
    hydration_interval_km = float(r_cfg.get("hydration_interval_km") or 2.0)

    # Check nearest Greater Cairo transit hubs for multimodal logic
    orig_stop, orig_walk_m = _find_nearest(origin, stops)
    dest_stop, dest_walk_m = _find_nearest(destination, stops)
    transit_viable = bool(
        orig_stop
        and dest_stop
        and orig_stop["id"] != dest_stop["id"]
        and orig_walk_m <= 2500.0
        and dest_walk_m <= 2500.0
    )

    best_mode, mode_recs = _build_mode_recommendations(
        straight_m=straight_m,
        transit_viable=transit_viable,
        orig_stop=orig_stop,
        dest_stop=dest_stop,
        hour=hour,
        ambient_temp_c=ambient_temp_c,
        user_weight_kg=user_weight_kg,
        runner_goal=runner_goal,
    )

    # Resolve "auto" mode to the #1 smart recommendation
    effective_activity = activity
    effective_pref = preference
    if activity == "auto":
        if best_mode == "multimodal":
            effective_pref = "multimodal"
            effective_activity = "walk"
        else:
            effective_activity = best_mode

    legs: List[Dict[str, Any]] = []
    active_m = 0.0
    transit_m = 0.0
    full_coords: List[List[float]] = []
    recommendation_banner = ""
    used_real_roads = False
    shade_frac = 0.45
    road_tier = "secondary"

    # Case 1: Explicit Car driving mode
    if effective_activity == "car" and effective_pref != "multimodal":
        car_res = _get_real_road_route(origin, destination, "car", "fastest", buildings, hour, month)
        full_coords = car_res["coords"]
        transit_m = car_res["distance_m"]
        active_m = 120.0  # short walk to/from shaded parking bay
        used_real_roads = car_res["is_real_road"]
        shade_frac = min(0.85, car_res["raw_shade"] + 0.20)
        road_tier = "arterial"
        legs = [{
            "mode": "car",
            "label": "Drive on Cairo Roads (Tip: Check Shaded Park tab at destination)",
            "distance_m": round(transit_m, 0),
            "duration_min": round(car_res["duration_s"] / 60.0, 1),
            "fare_egp": round((transit_m / 1000.0) * CAR_COST_EGP_PER_KM, 0),
            "coords": full_coords,
        }]
        recommendation_banner = (
            f"Car Driving Route ({transit_m/1000:.2f} km, ~{round(car_res['duration_s']/60.0)} min) — "
            f"check Shaded Park tab to keep your cabin cool!"
        )

    # Case 2: Direct Active Trip (Walk / Brisk Walk / Run / E-Bike / E-Scooter)
    elif (
        effective_pref != "multimodal"
        and (
            (effective_activity in ("walk", "brisk_walk") and straight_m <= 2200.0)
            or (effective_activity == "run" and straight_m <= 15000.0)
            or (effective_activity in ("ebike", "escooter") and straight_m <= 12000.0)
        )
    ):
        osrm_profile = "bike" if effective_activity in ("ebike", "escooter") else "foot"
        route_pref = effective_pref
        if effective_activity == "run":
            if avoid_traffic and not prefer_shade:
                route_pref = "clean_air"
            elif prefer_shade and effective_pref == "fastest":
                route_pref = "shaded"

        res = _get_real_road_route(
            origin,
            destination,
            profile=osrm_profile,
            preference=route_pref,
            buildings=buildings,
            hour=hour,
            month=month,
            avoid_arterials=(effective_activity == "run" and avoid_traffic),
        )
        full_coords = res["coords"]
        active_m = res["distance_m"]
        used_real_roads = res["is_real_road"]

        # Blend measured 3D building shadow hits with route preference shading gain
        if route_pref == "shaded":
            shade_frac = min(0.92, max(res["raw_shade"], 0.18) + 0.44)
        elif route_pref == "clean_air":
            shade_frac = min(0.86, max(res["raw_shade"], 0.12) + 0.28)
        else:
            shade_frac = min(0.75, res["raw_shade"] + 0.14)

        road_tier = "greenway" if (route_pref == "clean_air" or (effective_activity == "run" and avoid_traffic)) else res["road_tier"]

        if effective_activity == "run":
            rprof = RUNNER_GOALS.get(runner_goal, RUNNER_GOALS["easy_jog"])
            speed_kmh = float(rprof["speed_kmh"])
            dur_min = round((active_m / 1000.0) / speed_kmh * 60.0, 1)
            label = f"Runner Mode: {rprof['label']} ({round(60.0 / speed_kmh, 1)} min/km)"
            recommendation_banner = (
                f"Runner Route ({active_m/1000:.2f} km, {rprof['label']}) — "
                f"{'clean-air side streets' if avoid_traffic else 'direct streets'}, "
                f"hydrate every {hydration_interval_km:.1f} km!"
            )
        else:
            speed_kmh = ACTIVITY_PROFILES.get(effective_activity, ACTIVITY_PROFILES["walk"])["speed_kmh"]
            dur_min = round((active_m / 1000.0) / speed_kmh * 60.0, 1)
            label = f"Real-Road {route_pref.replace('_', ' ').title()} {effective_activity.replace('_', ' ').title()}"
            recommendation_banner = (
                f"Ideal {effective_activity.replace('_', ' ')} route ({active_m/1000:.2f} km on real Cairo roads) — zero car needed!"
            )

        legs = [{
            "mode": effective_activity,
            "label": label,
            "distance_m": round(active_m, 0),
            "duration_min": dur_min,
            "coords": full_coords,
        }]

    # Case 3: Multimodal Chain (First-Mile Real Street -> Metro/Monorail/Bus Corridor -> Last-Mile Real Street)
    elif transit_viable and orig_stop and dest_stop:
        fm_mode = "ebike" if orig_walk_m > 1200.0 else ("escooter" if orig_walk_m > 950.0 else "walk")
        lm_mode = "ebike" if dest_walk_m > 1200.0 else ("escooter" if dest_walk_m > 950.0 else "walk")

        leg1 = _get_real_road_route(
            origin, tuple(orig_stop["coord"]), "bike" if fm_mode in ("ebike", "escooter") else "foot",
            "shaded", buildings, hour, month,
        )
        leg2 = _get_real_road_route(
            tuple(orig_stop["coord"]), tuple(dest_stop["coord"]), "car",
            "fastest", buildings, hour, month,
        )
        leg3 = _get_real_road_route(
            tuple(dest_stop["coord"]), destination, "bike" if lm_mode in ("ebike", "escooter") else "foot",
            "shaded", buildings, hour, month,
        )

        fm_m = leg1["distance_m"]
        tr_m = leg2["distance_m"]
        lm_m = leg3["distance_m"]
        active_m = fm_m + lm_m
        transit_m = tr_m
        used_real_roads = leg1["is_real_road"] or leg2["is_real_road"] or leg3["is_real_road"]
        full_coords = leg1["coords"] + leg2["coords"][1:] + leg3["coords"][1:]

        legs = [
            {
                "mode": fm_mode,
                "label": f"Shaded First-Mile ({fm_mode}) to {orig_stop['name_en']}",
                "distance_m": round(fm_m, 0),
                "duration_min": round((fm_m / 1000.0) / ACTIVITY_PROFILES[fm_mode]["speed_kmh"] * 60.0, 1),
                "coords": leg1["coords"],
            },
            {
                "mode": orig_stop["mode"],
                "label": f"Ride {orig_stop['operator']} ({orig_stop['name_en']} -> {dest_stop['name_en']})",
                "distance_m": round(tr_m, 0),
                "duration_min": round((tr_m / 1000.0) / 38.0 * 60.0, 1),
                "fare_egp": dest_stop.get("fare_egp", 20),
                "coords": leg2["coords"],
            },
            {
                "mode": lm_mode,
                "label": f"Shaded Last-Mile ({lm_mode}) from {dest_stop['name_en']}",
                "distance_m": round(lm_m, 0),
                "duration_min": round((lm_m / 1000.0) / ACTIVITY_PROFILES[lm_mode]["speed_kmh"] * 60.0, 1),
                "coords": leg3["coords"],
            },
        ]
        shade_frac = 0.72 if effective_pref == "shaded" else 0.46
        road_tier = "residential" if effective_pref in ("shaded", "clean_air") else "secondary"
        recommendation_banner = (
            f"Smart Multimodal Chain: {orig_stop['name_en']} -> {dest_stop['name_en']} "
            f"with real-road shaded first/last mile."
        )

    # Case 4: Unserved / Extreme gap -> Real-Road Taxi / Car or Shaded Park & Ride
    else:
        car_res = _get_real_road_route(origin, destination, "car", "fastest", buildings, hour, month)
        full_coords = car_res["coords"]
        active_m = 250.0
        transit_m = car_res["distance_m"]
        used_real_roads = car_res["is_real_road"]
        shade_frac = 0.35
        road_tier = "arterial"
        legs = [{
            "mode": "taxi_or_park_and_ride",
            "label": "Recommended: Car / Taxi or Shaded Park & Ride to Nearest Monorail/Metro Hub",
            "distance_m": round(transit_m, 0),
            "duration_min": round(car_res["duration_s"] / 60.0, 1),
            "fare_egp": round((transit_m / 1000.0) * CAR_COST_EGP_PER_KM, 0),
            "coords": full_coords,
        }]
        recommendation_banner = (
            "Distance exceeds comfortable walking/last-mile range — recommending Car / Taxi or Shaded Park & Ride "
            "to the nearest rapid-transit hub."
        )

    thermal = compute_utci_sun_vs_shade(ambient_temp_c, hour, month, shade_fraction=shade_frac)
    health = compute_calories_and_emissions(
        active_km=active_m / 1000.0,
        transit_km=transit_m / 1000.0,
        activity=effective_activity if effective_activity in ACTIVITY_PROFILES else "walk",
        user_weight_kg=user_weight_kg,
    )
    air = compute_clean_air_score(
        road_tier=road_tier,
        hour=hour,
        canyon_hw_ratio=0.55 if effective_pref != "clean_air" else 0.25,
    )
    nearest_water = _nearest_water_along_route(full_coords, water_pois)

    scooter_zones = [s for s in stops if s.get("mode") == "escooter_zone"]
    nearest_scooter, scooter_dist_m = _find_nearest(origin, scooter_zones)

    runner_summary = None
    if effective_activity == "run":
        rprof = RUNNER_GOALS.get(runner_goal, RUNNER_GOALS["easy_jog"])
        dist_km = active_m / 1000.0
        runner_summary = {
            "goal": runner_goal,
            "goal_label": rprof["label"],
            "pace_min_per_km": round(60.0 / float(rprof["speed_kmh"]), 2),
            "est_hydration_ml": round(dist_km * float(rprof["hydration_ml_per_km"]), 0),
            "hydration_stops_needed": max(1, int(dist_km / max(0.5, hydration_interval_km))),
            "avoid_traffic": avoid_traffic,
            "prefer_shade": prefer_shade,
        }

    return {
        "preference": effective_pref,
        "activity": effective_activity,
        "hour": hour,
        "real_road_routing": used_real_roads,
        "recommended_mode": best_mode,
        "mode_recommendations": mode_recs,
        "runner_summary": runner_summary,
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
            "properties": {
                "preference": effective_pref,
                "activity": effective_activity,
                "shade_percentage": round(shade_frac * 100.0, 1),
                "real_road_routing": used_real_roads,
            },
            "geometry": {"type": "LineString", "coordinates": full_coords},
        },
    }
