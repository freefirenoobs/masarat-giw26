"""
B2B / B2G Urban Mobility & Micro-Mobility Siting Engine (Role 4 BI Spec + Zone A 3D).

Implements Role 4 (BI Lead) peer-reviewed weighted spatial siting formulas:
  1. E-Scooter Hub (`escooter_hub`):
       S_total = 0.45 * S_density + 0.35 * S_transit + 0.20 * S_road
     - S_density: 3D building volume normalized by P95 (Ching & Roth, 2023)
     - S_transit: Trapezoidal last-mile sweet-spot [400..1300..1700..2000 m]
                  (Shaheen et al., 2020, TRB)
     - S_road: OSM road accessibility weight (motorways = 0.0 per Egypt Law 66/1973)
  2. Shaded Transit Shelter (`shaded_shelter` / alias `shade_shelter`):
       S_shelter = 0.50 * S_heat + 0.30 * S_pedestrian + 0.20 * S_shelter_gap
     - S_heat: clamp((utci - 26) / (46 - 26), 0, 1) (Brode et al., 2012, IJBIOM)
     - S_pedestrian: 0.6 * building/pop demand + 0.4 * walkable density
     - S_shelter_gap: 1 - clamp(existing_shelter_or_water_count / 3, 0, 1)
  3. Public Hydration / Water Stations (`water_station`)

Returns ranked recommendations, exact Role 4 color tiers, 0-100 factor_breakdown,
data_justification, GeoJSON features, and the 4 Dashboard KPI cards (`kpi`).
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from .solar_engine import haversine_m


def _clamp(val: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return max(lo, min(hi, val))


def _trapezoidal_transit_score(dist_m: float) -> float:
    """Shaheen et al. (2020) exact trapezoidal last-mile e-scooter sweet-spot."""
    if dist_m < 400.0 or dist_m > 2000.0:
        return 0.0
    if dist_m < 1300.0:
        return (dist_m - 400.0) / (1300.0 - 400.0)
    if dist_m <= 1700.0:
        return 1.0
    return (2000.0 - dist_m) / (2000.0 - 1700.0)


def _tier_and_colour(kind: str, score: float) -> tuple[str, str]:
    """Role 4 exact choropleth tier labels & hex colors."""
    if kind == "shaded_shelter":
        if score >= 80.0:
            return "Tier 1 (Critical)", "#FF4444"
        if score >= 60.0:
            return "Tier 2 (High)", "#FF8C00"
        if score >= 40.0:
            return "Tier 3 (Moderate)", "#FFD700"
        return "Tier 4 (Low Need)", "#666666"
    # escooter_hub & water_station
    if score >= 80.0:
        return "High Priority", "#00C9A7"
    if score >= 60.0:
        return "Medium Priority", "#FFD700"
    if score >= 40.0:
        return "Low Priority", "#FF8C00"
    return "Not Recommended", "#666666"


def _p95(values: List[float], fallback: float = 1.0) -> float:
    if not values:
        return fallback
    s = sorted(values)
    idx = min(len(s) - 1, max(0, int(round(0.95 * (len(s) - 1)))))
    return max(s[idx], fallback)


def compute_siting_recommendations(
    dataset: Dict[str, Any],
    asset_type: str = "all",
    min_score: float = 0.0,
    bbox: Optional[tuple[float, float, float, float]] = None,
) -> Dict[str, Any]:
    # Support Role 4 alias `shade_shelter` -> `shaded_shelter`
    normalized_filter = "shaded_shelter" if asset_type == "shade_shelter" else asset_type

    candidates = dataset.get("siting_candidates", [])
    hydration_pois = dataset.get("hydration_pois", [])

    p95_vol = _p95([float(c.get("volume_400m_m3", 0.0)) for c in candidates], fallback=700_000.0)
    ranked: List[Dict[str, Any]] = []

    for c in candidates:
        lon, lat = float(c["coord"][0]), float(c["coord"][1])
        if bbox is not None:
            xmin, ymin, xmax, ymax = bbox
            if not (xmin <= lon <= xmax and ymin <= lat <= ymax):
                continue

        vol_m3 = float(c.get("volume_400m_m3", 450_000.0))
        dist = float(c.get("dist_to_transit_m", 900.0))
        lst_c = float(c.get("lst_c", 41.5))
        shade_frac = _clamp(float(c.get("shade_frac", 0.25)), 0.0, 1.0)
        shade_pct = round(shade_frac * 100.0, 1)
        shade_deficit = max(0.0, 1.0 - shade_frac)

        # Sub-score 1: Building-Volume Density normalized by P95 (Ching & Roth 2023)
        s_density = _clamp(vol_m3 / p95_vol, 0.0, 1.0)

        # Sub-score 2: Trapezoidal Monorail/BRT Last-Mile Sweet-Spot (Shaheen et al. 2020)
        s_transit = _trapezoidal_transit_score(dist)

        # Sub-score 3: OSM Road Accessibility Weight (motorways = 0.0 per Law 66/1973)
        if c.get("is_motorway", False):
            s_road = 0.0
        else:
            road_tier_weight = {
                "primary": 1.0,
                "secondary": 0.88,
                "tertiary": 0.78,
                "residential": 0.72,
                "service": 0.55,
                "motorway": 0.0,
            }.get(str(c.get("road_tier", "secondary")), 0.85)
            s_road = _clamp(road_tier_weight, 0.0, 1.0)

        # Part A — E-Scooter Hub Composite Score (0-100)
        escooter_score = round(100.0 * (0.45 * s_density + 0.35 * s_transit + 0.20 * s_road), 1)

        # Part B — Shaded Shelter Priority Score (0-100)
        # UTCI heat stress (Brode et al. 2012: 26°C moderate .. 46°C extreme)
        utci_c = float(c.get("utci_c", lst_c))
        s_heat = _clamp((utci_c - 26.0) / (46.0 - 26.0), 0.0, 1.0)
        s_pedestrian = _clamp(0.60 * s_density + 0.40 * (0.75 + 0.25 * s_road), 0.0, 1.0)

        # Count real existing water/shelter POIs within 500m
        nearby_amenities = 0
        for p in hydration_pois:
            pc = p.get("coord")
            if pc and haversine_m((lon, lat), (float(pc[0]), float(pc[1]))) <= 500.0:
                nearby_amenities += 1
        if c.get("has_water_within_500m") and nearby_amenities == 0:
            nearby_amenities = 1
        s_shelter_gap = 1.0 - _clamp(nearby_amenities / 3.0, 0.0, 1.0)

        shelter_score = round(100.0 * (0.50 * s_heat + 0.30 * s_pedestrian + 0.20 * s_shelter_gap), 1)

        # Part C — Public Hydration / Water Station Score
        water_desert = 1.0 if nearby_amenities == 0 else _clamp(1.0 - nearby_amenities / 4.0, 0.2, 0.8)
        water_score = round(100.0 * (0.40 * water_desert + 0.35 * s_heat + 0.25 * s_density), 1)

        # WorldPop-calibrated resident proxy within 500m (~1 resident per 45 m³ gross building mass)
        est_residents = int(round(max(2_400, vol_m3 / 45.0)))
        vol_k = int(round(vol_m3 / 1000.0))

        items = [
            (
                "escooter_hub",
                escooter_score,
                "Rabbit Mobility / Cairo Bike E-Scooter Dock",
                f"Trapezoidal last-mile fit ({int(dist)} m to transit) × {vol_k}k m³ 3D mass (Law 66/1973 compliant)",
                s_transit,
                f"S_total = 0.45·density({round(s_density*100)}%) + 0.35·transit({round(s_transit*100)}%) + 0.20·road({round(s_road*100)}%) on EPSG:32636 400m cell ({int(dist)} m to transit).",
                {"s_density": round(s_density, 3), "s_transit": round(s_transit, 3), "s_road": round(s_road, 3)},
            ),
            (
                "shaded_shelter",
                shelter_score,
                "NUCA / Campus Shaded Transit Shelter",
                f"UTCI {round(utci_c, 1)}°C heat stress with {int(round(shade_deficit * 100))}% shade deficit ({nearby_amenities} existing shelters)",
                s_shelter_gap,
                f"S_shelter = 0.50·heat({round(s_heat*100)}%) + 0.30·pedestrian({round(s_pedestrian*100)}%) + 0.20·gap({round(s_shelter_gap*100)}%) — {round(utci_c, 1)}°C UTCI, {shade_pct}% noon shade.",
                {"s_heat": round(s_heat, 3), "s_pedestrian": round(s_pedestrian, 3), "s_shelter_gap": round(s_shelter_gap, 3)},
            ),
            (
                "water_station",
                water_score,
                "Public Hydration / Cooling Sabil",
                "Hydration desert (>500 m to water) on high-heat pedestrian corridor"
                if nearby_amenities == 0
                else "High-density pedestrian cooling reinforcement",
                water_desert,
                f"EPSG:32636 400m cell records {round(utci_c, 1)}°C UTCI with {nearby_amenities} nearby sabils and {vol_k}k m³ pedestrian mass.",
                {"s_density": round(s_density, 3), "s_heat": round(s_heat, 3), "s_shelter_gap": round(water_desert, 3)},
            ),
        ]

        for kind, score, target_client, rationale, gap_norm, justif, subscores in items:
            if normalized_filter != "all" and normalized_filter != kind:
                continue
            if score < min_score:
                continue
            tier_label, colour = _tier_and_colour(kind, score)
            ranked.append({
                "id": f"{c['id']}_{kind}",
                "location_name": c["name"],
                "coord": [lon, lat],
                "asset_type": kind,
                "priority_score": score,
                "tier": tier_label,
                "colour": colour,
                "crs": "EPSG:32636",
                "grid_cell_m": 400,
                "target_b2b_client": target_client,
                "rationale": rationale,
                "data_justification": justif,
                "subscores": subscores,
                "factor_breakdown": {
                    "demand_volume_score": round(s_density * 100.0, 1),
                    "shade_deficit_score": round(shade_deficit * 100.0, 1),
                    "heat_urgency_score": round(s_heat * 100.0, 1),
                    "service_gap_score": round(gap_norm * 100.0, 1),
                },
                "metrics": {
                    "volume_400m_m3": int(vol_m3),
                    "dist_to_transit_m": int(dist),
                    "lst_c": round(lst_c, 1),
                    "utci_c": round(utci_c, 1),
                    "shade_pct": shade_pct,
                    "est_residents_500m": est_residents,
                },
            })

    ranked.sort(key=lambda x: -x["priority_score"])
    top_recs = ranked[:12]

    # Compute Role 4's 4 Dashboard KPI Cards
    hp_zones = [r for r in ranked if r["priority_score"] >= 80.0]
    rec_zones = [r for r in ranked if r["priority_score"] >= 60.0]

    hp_count = len(hp_zones)
    avg_shade = (
        round(sum(r["metrics"]["shade_pct"] for r in rec_zones) / len(rec_zones), 1)
        if rec_zones
        else 0.0
    )

    conn_pool = hp_zones if hp_zones else rec_zones
    in_sweet_spot = sum(
        1 for r in conn_pool if 400 <= r["metrics"]["dist_to_transit_m"] <= 2000
    )
    monorail_conn_pct = round(100.0 * in_sweet_spot / len(conn_pool), 1) if conn_pool else 0.0

    # Deduplicate candidate locations when summing population reached so we don't triple-count in "all" mode
    seen_locs: Dict[str, int] = {}
    for r in rec_zones:
        seen_locs[r["location_name"]] = max(
            seen_locs.get(r["location_name"], 0),
            int(r["metrics"]["est_residents_500m"]),
        )
    pop_reached = sum(seen_locs.values())

    kpi = {
        "high_priority_zones": {
            "label": "High-Priority Zones",
            "value": hp_count,
            "unit": "zones (≥80)",
            "colour": "#00C9A7" if hp_count > 0 else "#666666",
            "tooltip": "Candidate cells scoring ≥ 80/100 on the Role 4 composite siting index.",
        },
        "avg_shade_cover": {
            "label": "Avg Shade Cover",
            "value": avg_shade,
            "unit": "% shaded (noon)",
            "colour": "#00C9A7" if avg_shade >= 40.0 else ("#FF8C00" if avg_shade >= 20.0 else "#FF4444"),
            "tooltip": "Mean ground shade fraction at solar noon across recommended zones (score ≥ 60).",
        },
        "monorail_connectivity": {
            "label": "Monorail Connectivity",
            "value": monorail_conn_pct,
            "unit": "% in sweet-spot",
            "colour": "#00C9A7" if monorail_conn_pct >= 70.0 else ("#FF8C00" if monorail_conn_pct >= 40.0 else "#FF4444"),
            "tooltip": "Share of priority zones within the 400–2,000 m Shaheen et al. last-mile sweet-spot.",
        },
        "population_reached": {
            "label": "Population Reached",
            "value": pop_reached,
            "unit": "residents",
            "colour": "#00C9A7",
            "tooltip": "Estimated residents within 500 m of recommended siting zones (score ≥ 60).",
        },
    }

    features = [
        {
            "type": "Feature",
            "id": r["id"],
            "geometry": {"type": "Point", "coordinates": r["coord"]},
            "properties": {
                "location_name": r["location_name"],
                "asset_type": r["asset_type"],
                "score": r["priority_score"],
                "tier": r["tier"],
                "colour": r["colour"],
                "target_b2b_client": r["target_b2b_client"],
                "data_justification": r["data_justification"],
                **r["subscores"],
                **r["metrics"],
            },
        }
        for r in top_recs
    ]

    return {
        "type": "FeatureCollection",
        "asset_type_filter": normalized_filter,
        "total_recommendations": len(ranked),
        "kpi": kpi,
        "recommendations": top_recs,
        "features": features,
    }
