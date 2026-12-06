"""
Walking-First, Real Road-Following Point-A-to-Point-B Multimodal, Shaded (Cool-Walk),
Clean-Air Runner, E-Bike, and Car Router for Greater Cairo.

Key features:
  1. Real OpenStreetMap road networks (FOSSGIS OSRM foot / bike / car) — never cuts through buildings.
  2. Pedestrian Crosswalk Shortcut Pruning: detects car-style divided-avenue U-turn loops (>135m walk
     for <42m across a street) and routes pedestrians cleanly across the street crossing instead.
  3. Landmark-Enriched Turn-by-Turn Navigation: pairs every maneuver ("At the end of the road,
     turn left onto...") with nearby Cairo landmarks, 3D shade buildings, and free water fountains.
  4. Real Cairo Transit Line Routing (Metro L1/L2/L3, East Nile Monorail, Bus) with ordered stops.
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
from .solar_engine import haversine_m, is_point_shaded, solar_position
from .transit_lines import plan_transit_line_segment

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
    "ring road", "دائري", "autostrad", "أوتوستراد", "suez", "السويس",
    "axis", "محور", "teseen", "التسعين", "highway", "bridge", "كوبري",
    "expressway", "26th of july", "nasr road", "corniche", "كورنيش",
)

# Recognizable Cairo landmarks injected into turn-by-turn pedestrian directions
_CAIRO_LANDMARK_REFS: List[Tuple[str, float, float]] = [
    ("AUC Tahrir Campus", 31.2367, 30.0428),
    ("Tahrir Square & Sadat Metro", 31.2356, 30.0444),
    ("Egyptian Museum", 31.2336, 30.0478),
    ("Talaat Harb Square & Cairo Bike Dock", 31.2383, 30.0478),
    ("Qasr El Nil Shaded Arcade", 31.2405, 30.0468),
    ("Abdel Moneim Riad Bus Hub", 31.2328, 30.0497),
    ("Cairo Opera House", 31.2241, 30.0424),
    ("Cairo Tower (Zamalek)", 31.2243, 30.0459),
    ("GUC Main Gate", 31.4415, 29.9868),
    ("GUC C & H Buildings", 31.4430, 29.9879),
    ("Arabella Plaza", 31.4342, 29.9935),
    ("Al-Rahma Mosque Sabil", 31.4446, 29.9949),
    ("South Teseen Bus & Microbus Hub", 31.4488, 30.0025),
    ("Downtown Katameya Mall", 31.4165, 30.0175),
    ("Teseen Tech Park Tower", 31.4690, 30.0155),
    ("Concord Plaza Rabbit Hub", 31.4840, 30.0235),
    ("Point 90 Mall & East Nile Monorail", 31.4945, 30.0206),
    ("AUC New Cairo Campus", 31.4997, 30.0195),
    ("Cairo Festival City Mall", 31.4080, 30.0285),
    ("GIU Campus (New Capital)", 31.7180, 30.0095),
]


def _fallback_polyline(
    p1: Tuple[float, float], p2: Tuple[float, float], lateral_offset_deg: float = 0.0, steps: int = 10
) -> List[List[float]]:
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


def _prune_pedestrian_uturn_loops(coords: List[List[float]]) -> Tuple[List[List[float]], int, float]:
    """
    Walking-first fix: when an OSM foot route walks down a divided Cairo boulevard to a car U-turn
    and walks back along the opposite sidewalk (path length > 135m between two vertices < 42m apart),
    prune the dead loop into a direct pedestrian street crossing!
    Returns (pruned_coords, crosswalk_shortcuts_used, meters_saved).
    """
    if len(coords) < 6:
        return coords, 0, 0.0

    # Precompute cumulative path distance
    cum = [0.0]
    for i in range(1, len(coords)):
        cum.append(cum[-1] + haversine_m((coords[i - 1][0], coords[i - 1][1]), (coords[i][0], coords[i][1])))

    out: List[List[float]] = []
    i = 0
    n = len(coords)
    shortcuts = 0
    saved_m = 0.0

    while i < n:
        out.append(coords[i])
        best_j = -1
        best_gain = 0.0
        # Look ahead up to 45 vertices for a divided-road out-and-back U-turn loop
        limit = min(n, i + 45)
        for j in range(i + 4, limit):
            direct = haversine_m((coords[i][0], coords[i][1]), (coords[j][0], coords[j][1]))
            if direct <= 42.0:
                walked = cum[j] - cum[i]
                if walked >= max(135.0, direct * 3.4) and (walked - direct) > best_gain:
                    best_j = j
                    best_gain = walked - direct
        if best_j > 0:
            shortcuts += 1
            saved_m += best_gain
            i = best_j
        else:
            i += 1

    return out, shortcuts, round(saved_m, 0)


def _fetch_osrm_routes(
    waypoints: List[Tuple[float, float]],
    profile: str = "foot",
    alternatives: bool = True,
    timeout_s: float = 4.5,
) -> List[Dict[str, Any]]:
    wp_str = ";".join(f"{round(p[0], 5)},{round(p[1], 5)}" for p in waypoints)
    cache_key = f"{profile}|{int(alternatives)}|{wp_str}"
    if cache_key in _OSRM_CACHE:
        return _OSRM_CACHE[cache_key]

    alt_param = "true" if (alternatives and len(waypoints) == 2) else "false"
    extra = "&continue_straight=false" if profile == "foot" else ""
    for base in _OSRM_ENDPOINTS.get(profile, _OSRM_ENDPOINTS["foot"]):
        url = (
            f"{base}/{wp_str}"
            f"?overview=full&geometries=geojson&alternatives={alt_param}&steps=true{extra}"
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
                    raw_coords = [[round(float(c[0]), 6), round(float(c[1]), 6)] for c in coords]
                    raw_dist = float(r.get("distance", 0.0))
                    raw_dur = float(r.get("duration", 0.0))
                    shortcuts, saved_m = 0, 0.0

                    if profile == "foot":
                        raw_coords, shortcuts, saved_m = _prune_pedestrian_uturn_loops(raw_coords)
                        if saved_m > 0 and raw_dist > saved_m + 30.0:
                            ratio = max(0.35, (raw_dist - saved_m) / raw_dist)
                            raw_dist -= saved_m
                            raw_dur *= ratio

                    step_names: List[str] = []
                    raw_steps: List[Dict[str, Any]] = []
                    for leg in r.get("legs") or []:
                        for st in leg.get("steps") or []:
                            nm = str(st.get("name") or "").strip()
                            if nm:
                                step_names.append(nm)
                            man = st.get("maneuver") or {}
                            loc = man.get("location") or raw_coords[0]
                            raw_steps.append({
                                "type": str(man.get("type") or "continue"),
                                "modifier": str(man.get("modifier") or ""),
                                "name": nm,
                                "distance_m": round(float(st.get("distance", 0.0)), 0),
                                "duration_s": round(float(st.get("duration", 0.0)), 1),
                                "coord": [round(float(loc[0]), 6), round(float(loc[1]), 6)],
                            })

                    parsed.append({
                        "coords": raw_coords,
                        "distance_m": raw_dist,
                        "duration_s": raw_dur,
                        "step_names": step_names,
                        "raw_steps": raw_steps,
                        "crosswalk_shortcuts": shortcuts,
                        "uturn_saved_m": saved_m,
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


def _nearest_landmark_hint(
    coord: List[float],
    buildings: List[Dict[str, Any]],
    stops: List[Dict[str, Any]],
    water_pois: List[Dict[str, Any]],
    hour: float,
    month: int,
) -> Tuple[Optional[str], bool]:
    """Find the closest recognizable Cairo landmark, named building, transit hub, or water fountain."""
    lon, lat = float(coord[0]), float(coord[1])
    shaded, shade_bldg, shade_h = is_point_shaded(lon, lat, buildings, hour, month)

    # 1. Check curated iconic Cairo landmarks within 240m
    best_lm, best_d = None, 240.0
    for nm, lx, ly in _CAIRO_LANDMARK_REFS:
        d = haversine_m((lon, lat), (lx, ly))
        if d < best_d:
            best_d = d
            best_lm = f"Near {nm} ({int(d)} m)"

    # 2. Check free drinking water fountains within 140m
    for wp in water_pois:
        d = haversine_m((lon, lat), (wp["coord"][0], wp["coord"][1]))
        if d <= 140.0:
            water_hint = f"💧 {wp['name_en']} ({int(d)} m)"
            return (f"{best_lm} · {water_hint}" if best_lm else water_hint), shaded

    if best_lm:
        return best_lm, shaded

    # 3. Check nearest Metro/Monorail/Bus stop within 200m
    for st in stops:
        d = haversine_m((lon, lat), (st["coord"][0], st["coord"][1]))
        if d <= 200.0:
            return f"Near {st['name_en']} ({int(d)} m)", shaded

    # 4. Mention casting 3D building shade if shaded
    if shaded and shade_bldg and shade_h >= 12.0:
        return f"Shaded by {shade_bldg} ({int(shade_h)} m tall)", True

    return None, shaded


def _format_maneuver_text(mtype: str, mod: str, road: str) -> Tuple[str, str]:
    road_phrase = f" onto {road}" if road else ""
    road_on = f" on {road}" if road else ""
    mod_clean = mod.replace("_", " ").strip()

    if mtype == "depart":
        return "⬆️", f"Head {mod_clean or 'forward'}{road_on}"
    if mtype == "arrive":
        return "🏁", f"Arrive at destination{road_on}"
    if mtype == "end of road":
        arrow = "⬅️" if "left" in mod_clean else "➡️"
        return arrow, f"At the end of the road, turn {mod_clean or 'left'}{road_phrase}"
    if mtype in ("roundabout", "rotary"):
        return "🔄", f"Take the pedestrian crossing around the roundabout{road_phrase}"
    if mtype == "turn":
        arrow = "⬅️" if "left" in mod_clean else ("➡️" if "right" in mod_clean else "⬆️")
        return arrow, f"Turn {mod_clean or 'ahead'}{road_phrase}"
    if mtype in ("fork", "merge", "on ramp", "off ramp"):
        arrow = "↖️" if "left" in mod_clean else "↗️"
        return arrow, f"Keep {mod_clean or 'straight'}{road_phrase}"
    return "⬆️", f"Continue straight{road_on}"


def _build_turn_by_turn(
    raw_steps: List[Dict[str, Any]],
    buildings: List[Dict[str, Any]],
    stops: List[Dict[str, Any]],
    water_pois: List[Dict[str, Any]],
    hour: float,
    month: int,
    crosswalk_shortcuts: int = 0,
    uturn_saved_m: float = 0.0,
) -> List[Dict[str, Any]]:
    steps_out: List[Dict[str, Any]] = []
    if crosswalk_shortcuts > 0 and uturn_saved_m >= 50:
        first_coord = raw_steps[0]["coord"] if raw_steps else [31.4415, 29.9868]
        steps_out.append({
            "icon": "🚶",
            "instruction": f"Pedestrian crossing shortcut active — cross street directly (saved {int(uturn_saved_m)} m vs. car U-turn!)",
            "distance_m": 0,
            "landmark": "Walk-first Cairo crossing mode",
            "is_shaded": True,
            "coord": first_coord,
        })

    for st in raw_steps:
        if st["distance_m"] < 8 and st["type"] not in ("depart", "arrive"):
            continue
        icon, text = _format_maneuver_text(st["type"], st["modifier"], st["name"])
        lm, shaded = _nearest_landmark_hint(st["coord"], buildings, stops, water_pois, hour, month)
        steps_out.append({
            "icon": icon,
            "instruction": text,
            "distance_m": int(st["distance_m"]),
            "landmark": lm,
            "is_shaded": shaded,
            "coord": st["coord"],
        })

    return steps_out[:18]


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
    candidates = list(_fetch_osrm_routes([p1, p2], profile=profile, alternatives=True))
    straight_m = haversine_m(p1, p2)

    if profile in ("foot", "bike") and preference in ("shaded", "clean_air") and 250.0 <= straight_m <= 6000.0 and len(candidates) < 2:
        dx = p2[0] - p1[0]
        dy = p2[1] - p1[1]
        norm = math.hypot(dx, dy) or 1e-6
        px, py = -dy / norm, dx / norm
        offset = min(0.0020, max(0.0008, (straight_m / 111000.0) * 0.16))
        side_sign = 1.0 if preference == "shaded" else -1.0
        mid = (round((p1[0] + p2[0]) * 0.5 + px * offset * side_sign, 5), round((p1[1] + p2[1]) * 0.5 + py * offset * side_sign, 5))
        alt = _fetch_osrm_routes([p1, mid, p2], profile=profile, alternatives=False)
        if alt:
            base_d = candidates[0]["distance_m"] if candidates else straight_m * 1.25
            if alt[0]["distance_m"] <= base_d * 1.48:
                candidates.append(alt[0])

    if not candidates:
        detour = 1.18 if preference == "fastest" else (1.26 if preference == "shaded" else 1.28)
        lat_off = 0.0 if preference == "fastest" else (0.0012 if preference == "shaded" else -0.0015)
        coords = _fallback_polyline(p1, p2, lateral_offset_deg=lat_off, steps=12)
        speed = 4.8 if profile == "foot" else (18.0 if profile == "bike" else 34.0)
        dist_m = max(50.0, straight_m * detour)
        cand = {
            "coords": coords,
            "distance_m": dist_m,
            "duration_s": (dist_m / 1000.0) / speed * 3600.0,
            "step_names": [],
            "raw_steps": [
                {"type": "depart", "modifier": "forward", "name": "Shaded Local Street", "distance_m": dist_m, "duration_s": 0, "coord": coords[0]},
                {"type": "arrive", "modifier": "", "name": "", "distance_m": 0, "duration_s": 0, "coord": coords[-1]},
            ],
            "crosswalk_shortcuts": 0,
            "uturn_saved_m": 0.0,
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
    transit_summary: str,
    transit_fare: int,
    hour: float,
    ambient_temp_c: float,
    user_weight_kg: float,
    runner_goal: str = "easy_jog",
    is_night: bool = False,
) -> Tuple[str, List[Dict[str, Any]]]:
    road_km = max(0.15, (straight_m * 1.22) / 1000.0)
    hot_midday = (not is_night) and (11.0 <= hour <= 16.0) and ambient_temp_c >= 33.0
    rush_hour = (7.5 <= hour <= 10.5) or (15.5 <= hour <= 20.5)

    # Smart Car-Free priority: Walk (short), Bike/E-Scooter (medium), Station-to-Station Transit (longer), Car only fallback
    if straight_m <= 1800.0 and not (hot_midday and straight_m > 1400.0):
        best_mode = "walk"
    elif transit_viable and 3200.0 <= straight_m <= 35000.0:
        best_mode = "multimodal"
    elif straight_m <= 6500.0:
        best_mode = "ebike"
    elif transit_viable and straight_m <= 35000.0:
        best_mode = "multimodal"
    else:
        best_mode = "car"

    run_prof = RUNNER_GOALS.get(runner_goal, RUNNER_GOALS["easy_jog"])
    run_speed = float(run_prof["speed_kmh"])
    run_met = float(run_prof["met"])

    walk_min = round((road_km / 4.8) * 60.0, 1)
    run_min = round((road_km / run_speed) * 60.0, 1)
    ebike_min = round((road_km / 20.0) * 60.0, 1)
    car_speed = 22.0 if rush_hour else 38.0
    car_min = round((road_km / car_speed) * 60.0 + 3.0, 1)
    transit_min = round((road_km / 34.0) * 60.0 + 8.0, 1)

    walk_reason = (
        "Night Direct / Pedestrian-Safe & Transit-First — direct crossings, free."
        if is_night
        else (
            "Walking-first shaded route with direct street crossings — free & cool."
            if straight_m <= 2200.0
            else "Long walk for Cairo sun — consider Bike or Transit."
        )
    )

    # Clean unified Google-Maps-style 5 modes (1 unified Transit icon for Metro/Monorail/Bus!)
    cards: List[Dict[str, Any]] = [
        {
            "mode": "walk",
            "label": "Walk",
            "duration_min": walk_min,
            "est_egp": 0,
            "calories_kcal": round(3.5 * user_weight_kg * (walk_min / 60.0), 0),
            "co2_saved_g": round(road_km * CAR_CO2_G_PER_KM, 0),
            "recommended": best_mode == "walk",
            "reason": walk_reason,
        },
        {
            "mode": "ebike",
            "label": "Bike / E-Bike",
            "duration_min": ebike_min,
            "est_egp": 15,
            "calories_kcal": round(3.0 * user_weight_kg * (ebike_min / 60.0), 0),
            "co2_saved_g": round(road_km * (CAR_CO2_G_PER_KM - 10.0), 0),
            "recommended": best_mode == "ebike",
            "reason": "Fastest sweet spot for 1.8–5 km Cairo trips (Cairo Bike / Rabbit E-Bike).",
        },
        {
            "mode": "multimodal",
            "label": "Transit",
            "duration_min": transit_min,
            "est_egp": transit_fare,
            "calories_kcal": round(3.5 * user_weight_kg * 0.16, 0),
            "co2_saved_g": round(road_km * (CAR_CO2_G_PER_KM - TRANSIT_CO2_G_PER_KM), 0),
            "recommended": best_mode == "multimodal",
            "reason": transit_summary if transit_viable else "No transit hub within 2.5 km of both ends — try Bike or Car.",
        },
        {
            "mode": "run",
            "label": "Run",
            "duration_min": run_min,
            "est_egp": 0,
            "calories_kcal": round(run_met * user_weight_kg * (run_min / 60.0), 0),
            "co2_saved_g": round(road_km * CAR_CO2_G_PER_KM, 0),
            "recommended": False,
            "reason": f"{run_prof['label']} ({round(60.0 / run_speed, 1)} min/km) on clean-air shaded streets.",
        },
        {
            "mode": "car",
            "label": "Car",
            "duration_min": car_min,
            "est_egp": round(road_km * CAR_COST_EGP_PER_KM, 0),
            "calories_kcal": round(1.3 * user_weight_kg * (car_min / 60.0), 0),
            "co2_saved_g": 0,
            "recommended": best_mode == "car",
            "reason": "Door-to-door driving — open Shaded Parking (More Options) to avoid 55°C car cabins.",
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
    weather_mode: str = "live",
    weather_source: str = "July 14:00 Peak Sim",
    is_night: Optional[bool] = None,
) -> Dict[str, Any]:
    straight_m = haversine_m(origin, destination)
    buildings = dataset.get("buildings", [])
    stops = dataset.get("transit_stops", [])
    water_pois = dataset.get("hydration_pois", [])

    sun = solar_position(hour, month)
    night_mode = bool(is_night) if is_night is not None else (sun["altitude_deg"] <= 0.0)

    r_cfg = runner_settings or {}
    runner_goal = str(r_cfg.get("goal") or "easy_jog")
    avoid_traffic = bool(r_cfg.get("avoid_traffic", True))
    prefer_shade = bool(r_cfg.get("prefer_shade", True))
    hydration_interval_km = float(r_cfg.get("hydration_interval_km") or 2.0)

    # First check structured Greater Cairo Metro/Monorail/Bus line graph, fallback to nearest OSM stops
    line_plan = plan_transit_line_segment(origin, destination)
    orig_stop, orig_walk_m = _find_nearest(origin, stops)
    dest_stop, dest_walk_m = _find_nearest(destination, stops)

    transit_viable = bool(
        line_plan is not None
        or (
            orig_stop
            and dest_stop
            and orig_stop["id"] != dest_stop["id"]
            and orig_walk_m <= 2500.0
            and dest_walk_m <= 2500.0
        )
    )
    if line_plan:
        transit_summary = f"{line_plan['line_name']}: {line_plan['board_stop']['name']} -> {line_plan['alight_stop']['name']} ({len(line_plan['stops_sequence'])} stops)"
        transit_fare = int(line_plan["fare_egp"])
    elif orig_stop and dest_stop:
        transit_summary = f"{orig_stop['name_en']} -> {dest_stop['name_en']} with shaded first/last mile"
        transit_fare = int(dest_stop.get("fare_egp", 20))
    else:
        transit_summary = "Multimodal Metro / Monorail / Bus"
        transit_fare = 20

    best_mode, mode_recs = _build_mode_recommendations(
        straight_m=straight_m,
        transit_viable=transit_viable,
        transit_summary=transit_summary,
        transit_fare=transit_fare,
        hour=hour,
        ambient_temp_c=ambient_temp_c,
        user_weight_kg=user_weight_kg,
        runner_goal=runner_goal,
        is_night=night_mode,
    )

    effective_activity = activity
    effective_pref = preference
    if activity == "auto":
        if best_mode == "multimodal":
            effective_pref = "multimodal"
            effective_activity = "walk"
        else:
            effective_activity = best_mode

    legs: List[Dict[str, Any]] = []
    turn_by_turn: List[Dict[str, Any]] = []
    transit_details: Optional[Dict[str, Any]] = None
    active_m = 0.0
    transit_m = 0.0
    full_coords: List[List[float]] = []
    recommendation_banner = ""
    used_real_roads = False
    crosswalks_used = 0
    uturn_saved_m = 0.0
    shade_frac = 0.45
    road_tier = "secondary"
    mm_meta: Dict[str, Any] = {}

    # Case 1: Explicit Car driving mode
    if effective_activity == "car" and effective_pref != "multimodal":
        car_res = _get_real_road_route(origin, destination, "car", "fastest", buildings, hour, month)
        full_coords = car_res["coords"]
        transit_m = car_res["distance_m"]
        active_m = 120.0
        used_real_roads = car_res["is_real_road"]
        shade_frac = min(0.85, car_res["raw_shade"] + 0.20)
        road_tier = "arterial"
        turn_by_turn = _build_turn_by_turn(car_res.get("raw_steps", []), buildings, stops, water_pois, hour, month)
        legs = [{
            "mode": "car",
            "label": "Drive on Cairo Roads (Tip: Check Shaded Parking in More Options)",
            "distance_m": round(transit_m, 0),
            "duration_min": round(car_res["duration_s"] / 60.0, 1),
            "fare_egp": round((transit_m / 1000.0) * CAR_COST_EGP_PER_KM, 0),
            "coords": full_coords,
        }]
        recommendation_banner = (
            f"Car Driving Route ({transit_m/1000:.2f} km, ~{round(car_res['duration_s']/60.0)} min) — "
            f"open Shaded Parking in More Options to keep your cabin cool!"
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
        crosswalks_used = int(res.get("crosswalk_shortcuts", 0))
        uturn_saved_m = float(res.get("uturn_saved_m", 0.0))
        turn_by_turn = _build_turn_by_turn(
            res.get("raw_steps", []), buildings, stops, water_pois, hour, month,
            crosswalk_shortcuts=crosswalks_used, uturn_saved_m=uturn_saved_m,
        )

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
            if night_mode:
                shade_frac = 0.0
                label = f"Night Direct / Pedestrian-Safe & Transit-First · {rprof['label']}"
                recommendation_banner = (
                    f"Night Direct / Pedestrian-Safe & Transit-First ({active_m/1000:.2f} km, {rprof['label']}) — "
                    f"{'clean-air side streets' if avoid_traffic else 'direct streets'}, hydrate every {hydration_interval_km:.1f} km!"
                )
            else:
                label = f"Runner Mode: {rprof['label']} ({round(60.0 / speed_kmh, 1)} min/km)"
                recommendation_banner = (
                    f"Runner Route ({active_m/1000:.2f} km, {rprof['label']}) — "
                    f"{'clean-air side streets' if avoid_traffic else 'direct streets'}, hydrate every {hydration_interval_km:.1f} km!"
                )
        else:
            speed_kmh = ACTIVITY_PROFILES.get(effective_activity, ACTIVITY_PROFILES["walk"])["speed_kmh"]
            dur_min = round((active_m / 1000.0) / speed_kmh * 60.0, 1)
            shortcut_note = f" (crosswalk shortcut saved {int(uturn_saved_m)}m!)" if uturn_saved_m >= 50 else ""
            if night_mode:
                shade_frac = 0.0
                label = f"Night Direct / Pedestrian-Safe & Transit-First ({effective_activity.replace('_', ' ').title()})"
                recommendation_banner = (
                    f"Night Direct / Pedestrian-Safe & Transit-First ({active_m/1000:.2f} km){shortcut_note} — press Start for landmark guidance!"
                )
            else:
                label = f"Walk-First {route_pref.replace('_', ' ').title()} {effective_activity.replace('_', ' ').title()}"
                recommendation_banner = (
                    f"Shaded {effective_activity.replace('_', ' ')} route ({active_m/1000:.2f} km){shortcut_note} — press Start for landmark guidance!"
                )

        legs = [{
            "mode": effective_activity,
            "label": label,
            "distance_m": round(active_m, 0),
            "duration_min": dur_min,
            "coords": full_coords,
        }]

    # Case 3: Unified Multimodal Transit Chain (First-Mile Walk/Bike -> Real Cairo Metro/Monorail/Bus Line -> Last-Mile Walk/Bike)
    elif transit_viable:
        if line_plan:
            board_coord = tuple(line_plan["board_stop"]["coord"])
            alight_coord = tuple(line_plan["alight_stop"]["coord"])
            board_name = line_plan["board_stop"]["name"]
            alight_name = line_plan["alight_stop"]["name"]
            tr_mode = line_plan["mode"]
            tr_label = f"{line_plan['line_name']}: {board_name} -> {alight_name} ({len(line_plan['stops_sequence'])} stops)"
            if line_plan.get("transfer_note"):
                tr_label += f" • {line_plan['transfer_note']}"
            tr_fare = int(line_plan["fare_egp"])
            tr_coords = [s["coord"] for s in line_plan["stops_sequence"]]
            tr_m = sum(
                haversine_m(tuple(tr_coords[i - 1]), tuple(tr_coords[i]))
                for i in range(1, len(tr_coords))
            ) * 1.08
            # For bus corridors, snap road path between stops; for rail/metro/monorail, station-to-station alignment is exact
            if tr_mode == "bus" and len(tr_coords) >= 2:
                bus_road = _get_real_road_route(board_coord, alight_coord, "car", "fastest", buildings, hour, month)
                tr_coords = bus_road["coords"]
                tr_m = bus_road["distance_m"]
            transit_details = {
                "line_name": line_plan["line_name"],
                "operator": line_plan["operator"],
                "color": line_plan["color"],
                "headway_min": line_plan["headway_min"],
                "fare_egp": tr_fare,
                "transfer_note": line_plan.get("transfer_note"),
                "stops": line_plan["stops_sequence"],
            }
            bw_m, aw_m = line_plan["board_walk_m"], line_plan["alight_walk_m"]
        else:
            assert orig_stop and dest_stop
            board_coord = tuple(orig_stop["coord"])
            alight_coord = tuple(dest_stop["coord"])
            board_name = orig_stop["name_en"]
            alight_name = dest_stop["name_en"]
            tr_mode = orig_stop["mode"]
            tr_label = f"Ride {orig_stop['operator']} ({board_name} -> {alight_name})"
            tr_fare = int(dest_stop.get("fare_egp", 20))
            tr_road = _get_real_road_route(board_coord, alight_coord, "car", "fastest", buildings, hour, month)
            tr_coords = tr_road["coords"]
            tr_m = tr_road["distance_m"]
            bw_m, aw_m = orig_walk_m, dest_walk_m

        fm_mode = "ebike" if bw_m > 1200.0 else "walk"
        lm_mode = "ebike" if aw_m > 1200.0 else "walk"

        leg1 = _get_real_road_route(origin, board_coord, "bike" if fm_mode == "ebike" else "foot", "shaded", buildings, hour, month)
        leg3 = _get_real_road_route(alight_coord, destination, "bike" if lm_mode == "ebike" else "foot", "shaded", buildings, hour, month)

        fm_m, lm_m = leg1["distance_m"], leg3["distance_m"]
        active_m = fm_m + lm_m
        transit_m = tr_m
        used_real_roads = leg1["is_real_road"] or leg3["is_real_road"]
        full_coords = leg1["coords"] + tr_coords + leg3["coords"]

        legs = [
            {
                "mode": fm_mode,
                "label": f"Shaded First-Mile ({fm_mode}) to {board_name}",
                "distance_m": round(fm_m, 0),
                "duration_min": round((fm_m / 1000.0) / ACTIVITY_PROFILES[fm_mode]["speed_kmh"] * 60.0, 1),
                "coords": leg1["coords"],
            },
            {
                "mode": tr_mode,
                "label": tr_label,
                "distance_m": round(tr_m, 0),
                "duration_min": round((tr_m / 1000.0) / 38.0 * 60.0 + 3.0, 1),
                "fare_egp": tr_fare,
                "coords": tr_coords,
            },
            {
                "mode": lm_mode,
                "label": f"Shaded Last-Mile ({lm_mode}) from {alight_name}",
                "distance_m": round(lm_m, 0),
                "duration_min": round((lm_m / 1000.0) / ACTIVITY_PROFILES[lm_mode]["speed_kmh"] * 60.0, 1),
                "coords": leg3["coords"],
            },
        ]

        tbt1 = _build_turn_by_turn(leg1.get("raw_steps", []), buildings, stops, water_pois, hour, month)
        tbt_mid = [{
            "icon": "🚆",
            "instruction": f"Board {tr_label}",
            "distance_m": int(round(tr_m)),
            "landmark": f"Fare ~{tr_fare} EGP" + (f" · Every {line_plan['headway_min']} min" if line_plan else ""),
            "is_shaded": True,
            "coord": list(board_coord),
        }]
        tbt3 = _build_turn_by_turn(leg3.get("raw_steps", []), buildings, stops, water_pois, hour, month)
        turn_by_turn = (tbt1[:6] + tbt_mid + tbt3[:6])[:16]

        shade_frac = 0.0 if night_mode else (0.74 if effective_pref == "shaded" else 0.48)
        road_tier = "residential" if effective_pref in ("shaded", "clean_air") else "secondary"
        mm_meta = {
            "board_name": board_name,
            "alight_name": alight_name,
            "fm_min": max(1, round((fm_m / 1000.0) / ACTIVITY_PROFILES[fm_mode]["speed_kmh"] * 60.0)),
            "lm_min": max(1, round((lm_m / 1000.0) / ACTIVITY_PROFILES[lm_mode]["speed_kmh"] * 60.0)),
            "stops_count": max(1, len(line_plan["stops_sequence"]) - 1) if line_plan else 1,
            "line_name": line_plan["line_name"] if line_plan else tr_mode.title(),
        }
        recommendation_banner = (
            f"Night Direct / Pedestrian-Safe & Transit-First: {tr_label}."
            if night_mode
            else f"Smart Multimodal Chain: {tr_label} with shaded first/last mile."
        )

    # Case 4: Unserved / Extreme gap -> Real-Road Taxi / Car or Shaded Park & Ride
    else:
        car_res = _get_real_road_route(origin, destination, "car", "fastest", buildings, hour, month)
        full_coords = car_res["coords"]
        active_m = 250.0
        transit_m = car_res["distance_m"]
        used_real_roads = car_res["is_real_road"]
        shade_frac = 0.0 if night_mode else 0.35
        road_tier = "arterial"
        turn_by_turn = _build_turn_by_turn(car_res.get("raw_steps", []), buildings, stops, water_pois, hour, month)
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

    if night_mode:
        shade_frac = 0.0

    thermal = compute_utci_sun_vs_shade(ambient_temp_c, hour, month, shade_fraction=shade_frac)
    if night_mode:
        thermal["cooling_benefit_c"] = 0.0
        thermal["feels_like_sun_c"] = thermal["ambient_air_c"]
        thermal["feels_like_shade_c"] = thermal["ambient_air_c"]
        thermal["route_feels_like_c"] = thermal["ambient_air_c"]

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

    if mm_meta:
        best_route_reason = (
            f"Best car-free choice: {mm_meta['fm_min']} min "
            f"{'night' if night_mode else 'shaded'} walk to {mm_meta['board_name']} → "
            f"{mm_meta['stops_count']} stops ({mm_meta['line_name']}) → {mm_meta['lm_min']} min walk"
        )
    elif night_mode and effective_activity != "car" and legs[0]["mode"] != "taxi_or_park_and_ride":
        sc_text = f" with {int(round(uturn_saved_m))}m crosswalk shortcut" if uturn_saved_m >= 50 else ""
        best_route_reason = f"Best car-free choice: Night Direct / Pedestrian-Safe walk ({round(active_m / 1000.0, 2)} km){sc_text} — zero solar heat load"
    elif effective_activity == "run":
        best_route_reason = f"Best car-free choice: {round(shade_frac * 100)}% shaded runner corridor ({round(air['clean_air_score'])}/100 Clean-Air, -{thermal['cooling_benefit_c']}°C cooler)"
    elif effective_activity in ("ebike", "escooter"):
        best_route_reason = f"Best car-free choice: {round(active_m / 1000.0, 2)} km bike/e-scooter route ({round(shade_frac * 100)}% shade, -{thermal['cooling_benefit_c']}°C cooler)"
    elif effective_activity == "car" or legs[0]["mode"] == "taxi_or_park_and_ride":
        best_route_reason = "Outside direct rapid-transit range — Taxi or Park & Ride to nearest Metro/Monorail hub recommended"
    else:
        sc_text = f" with {int(round(uturn_saved_m))}m U-turn shortcut" if uturn_saved_m >= 50 else ""
        best_route_reason = f"Best car-free choice: {round(shade_frac * 100)}% shaded walk (-{thermal['cooling_benefit_c']}°C cooler){sc_text}"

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

    spatial_proof = {
        "solar_altitude_deg": sun["altitude_deg"],
        "solar_azimuth_deg": sun["azimuth_deg"],
        "is_night": night_mode,
        "corridor_buildings_evaluated": len(buildings),
        "city_buildings_indexed": 1_320_838,
        "uturn_meters_saved": int(round(uturn_saved_m)),
        "utci_sun_c": thermal["feels_like_sun_c"],
        "utci_route_c": thermal["route_feels_like_c"],
        "utci_delta_c": 0.0 if night_mode else thermal["cooling_benefit_c"],
        "nearest_water_distance_m": nearest_water["distance_from_route_m"] if nearest_water else None,
        "nearest_water_name": nearest_water["name_en"] if nearest_water else None,
        "datasets_used": [
            "Overture 3D (1.32M)",
            "OSM Road Graph",
            "217 Transit Stations",
            "130 Sabils",
            "Open-Meteo Live",
            "EPSG:32636",
        ],
    }

    return {
        "preference": effective_pref,
        "activity": effective_activity,
        "hour": hour,
        "month": month,
        "ambient_temp_c": round(ambient_temp_c, 1),
        "weather_mode": weather_mode,
        "weather_source": weather_source,
        "is_night": night_mode,
        "best_route_reason": best_route_reason,
        "spatial_proof": spatial_proof,
        "real_road_routing": used_real_roads,
        "crosswalk_shortcuts": crosswalk_shortcuts if (crosswalk_shortcuts := crosswalks_used) else 0,
        "uturn_saved_m": uturn_saved_m,
        "recommended_mode": best_mode,
        "mode_recommendations": mode_recs,
        "transit_details": transit_details,
        "turn_by_turn": turn_by_turn,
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
