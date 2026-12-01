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

        shelter_score = round(100.0 * (0.40 * vol_norm + 0.35 * shade_deficit + 0.25 * heat_norm), 1)

        water_desert = 1.0 if not c.get("has_water_within_500m", False) else 0.25
        water_score = round(100.0 * (0.40 * water_desert + 0.35 * heat_norm + 0.25 * vol_norm), 1)

        items = [
            ("escooter_hub", escooter_score, "Rabbit Mobility / Midar E-Scooter Dock", "High 3D density in 400–1,800 m Monorail last-mile sweet spot"),
            ("shaded_shelter", shelter_score, "NUCA / Campus Shaded Transit Shelter", f"High surface heat ({c['lst_c']}°C LST) with only {int(c['shade_frac']*100)}% building shade"),
            ("water_station", water_score, "Public Hydration / Cooling Fountain", "Hydration desert (>500 m to water) on high-heat pedestrian corridor" if not c.get("has_water_within_500m") else "High-density pedestrian cooling reinforcement"),
        ]

        for kind, score, target_client, rationale in items:
            if asset_type != "all" and asset_type != kind:
                continue
            ranked.append({
                "id": f"{c['id']}_{kind}",
                "location_name": c["name"],
                "coord": c["coord"],
                "asset_type": kind,
                "priority_score": score,
                "target_b2b_client": target_client,
                "rationale": rationale,
                "metrics": {
                    "volume_400m_m3": c["volume_400m_m3"],
                    "dist_to_transit_m": c["dist_to_transit_m"],
                    "lst_c": c["lst_c"],
                    "shade_pct": round(c["shade_frac"] * 100, 1),
                },
            })

    ranked.sort(key=lambda x: -x["priority_score"])
    return {
        "asset_type_filter": asset_type,
        "total_recommendations": len(ranked),
        "recommendations": ranked[:12],
    }
