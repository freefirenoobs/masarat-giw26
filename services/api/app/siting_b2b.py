"""
B2B / B2G Urban Mobility & Micro-Mobility Siting Engine.
Ranks optimal locations for:
  1. E-Scooter / Bike-Share Hubs (Rabbit Mobility, Cairo Bike, Midar Mostakbal City)
  2. Shaded Transit Shelters (NUCA, Ministry of Housing, GUC/GIU)
  3. Public Hydration / Water Stations (Campuses, ESG Developers)
"""

from __future__ import annotations

from typing import Any, Dict, List


def compute_siting_recommendations(
    dataset: Dict[str, Any], asset_type: str = "all"
) -> Dict[str, Any]:
    candidates = dataset.get("siting_candidates", [])
    ranked: List[Dict[str, Any]] = []

    for c in candidates:
        vol_norm = min(1.0, c["volume_400m_m3"] / 750_000.0)
        heat_norm = min(1.0, max(0.0, (c["lst_c"] - 36.0) / 10.0))
        shade_deficit = max(0.0, 1.0 - c["shade_frac"])

        # E-Scooter sweet spot: 400m - 2000m from rapid transit (too far to walk in heat, ideal for 5-min scooter)
        dist = c["dist_to_transit_m"]
        scooter_dist_fit = 1.0 if 400 <= dist <= 1800 else (0.55 if dist < 400 else 0.4)
        escooter_score = round(100.0 * (0.45 * vol_norm + 0.35 * scooter_dist_fit + 0.20 * heat_norm), 1)

        shelter_gap = min(1.0, max(0.35, 0.65 * shade_deficit + 0.35 * min(1.0, dist / 1500.0)))
        shelter_score = round(100.0 * (0.40 * vol_norm + 0.35 * shade_deficit + 0.25 * heat_norm), 1)

        water_desert = 1.0 if not c.get("has_water_within_500m", False) else 0.25
        water_score = round(100.0 * (0.40 * water_desert + 0.35 * heat_norm + 0.25 * vol_norm), 1)

        vol_k = int(round(c["volume_400m_m3"] / 1000.0))
        shade_pct = round(c["shade_frac"] * 100.0, 1)

        items = [
            (
                "escooter_hub",
                escooter_score,
                "Rabbit Mobility / Midar E-Scooter Dock",
                "High 3D density in 400–1,800 m Monorail last-mile sweet spot",
                scooter_dist_fit,
                f"EPSG:32636 400m cell captures {vol_k}k m³ building mass, {dist} m from rapid transit at {c['lst_c']}°C LST.",
            ),
            (
                "shaded_shelter",
                shelter_score,
                "NUCA / Campus Shaded Transit Shelter",
                f"High surface heat ({c['lst_c']}°C LST) with only {int(c['shade_frac']*100)}% building shade",
                shelter_gap,
                f"EPSG:32636 400m cell records {c['lst_c']}°C LST with {round(100.0 - shade_pct, 1)}% shade deficit and {vol_k}k m³ demand.",
            ),
            (
                "water_station",
                water_score,
                "Public Hydration / Cooling Fountain",
                "Hydration desert (>500 m to water) on high-heat pedestrian corridor"
                if not c.get("has_water_within_500m")
                else "High-density pedestrian cooling reinforcement",
                water_desert,
                f"EPSG:32636 400m cell shows {c['lst_c']}°C surface heat with {'no public water within 500 m' if not c.get('has_water_within_500m') else f'{vol_k}k m³ high foot-traffic density'}.",
            ),
        ]

        for kind, score, target_client, rationale, gap_norm, justif in items:
            if asset_type != "all" and asset_type != kind:
                continue
            ranked.append({
                "id": f"{c['id']}_{kind}",
                "location_name": c["name"],
                "coord": c["coord"],
                "asset_type": kind,
                "priority_score": score,
                "crs": "EPSG:32636",
                "grid_cell_m": 400,
                "target_b2b_client": target_client,
                "rationale": rationale,
                "data_justification": justif,
                "factor_breakdown": {
                    "demand_volume_score": round(vol_norm * 100.0, 1),
                    "shade_deficit_score": round(shade_deficit * 100.0, 1),
                    "heat_urgency_score": round(heat_norm * 100.0, 1),
                    "service_gap_score": round(gap_norm * 100.0, 1),
                },
                "metrics": {
                    "volume_400m_m3": c["volume_400m_m3"],
                    "dist_to_transit_m": c["dist_to_transit_m"],
                    "lst_c": c["lst_c"],
                    "shade_pct": shade_pct,
                },
            })

    ranked.sort(key=lambda x: -x["priority_score"])
    return {
        "asset_type_filter": asset_type,
        "total_recommendations": len(ranked),
        "recommendations": ranked[:12],
    }
