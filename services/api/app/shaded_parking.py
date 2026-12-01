"""
3D Shaded Car Parking Finder ("Park in Shade from Time X to Time Y").
Evaluates parking bays & Park-and-Ride lots at 30-minute intervals across [start_hour, end_hour]
against 3D building shadows cast from GlobalBuildingAtlas heights.
"""

from __future__ import annotations

from typing import Any, Dict, List
from .solar_engine import is_point_shaded


def _fmt_hour(h: float) -> str:
    hrs = int(h)
    mins = int(round((h - hrs) * 60))
    return f"{hrs:02d}:{mins:02d}"


def rank_shaded_parking(
    dataset: Dict[str, Any],
    start_hour: float = 10.0,
    end_hour: float = 15.0,
    month: int = 7,
    ambient_temp_c: float = 35.0,
) -> Dict[str, Any]:
    start_h = max(6.0, min(20.0, start_hour))
    end_h = max(start_h + 0.5, min(22.0, end_hour))

    # Sample every 30 minutes across the requested parking window
    slots: List[float] = []
    t = start_h
    while t <= end_h + 1e-6:
        slots.append(round(t, 2))
        t += 0.5

    buildings = dataset.get("buildings", [])
    bays = dataset.get("parking_bays", [])
    results: List[Dict[str, Any]] = []

    for bay in bays:
        lon, lat = bay["coord"]
        shaded_slots: List[float] = []
        casting_buildings: Dict[str, float] = {}

        for s in slots:
            shaded, bname, bh = is_point_shaded(lon, lat, buildings, s, month)
            if shaded:
                shaded_slots.append(s)
                if bname:
                    casting_buildings[bname] = max(casting_buildings.get(bname, 0.0), bh)

        coverage_pct = round(100.0 * len(shaded_slots) / max(1, len(slots)), 1)
        # Parked car greenhouse effect: direct Cairo sun adds ~22°C inside cabin;
        # shade reduces cabin heat spike roughly proportionally to coverage.
        cabin_sun_c = round(ambient_temp_c + 22.0, 1)
        cabin_reduction_c = round(16.0 * (coverage_pct / 100.0), 1)
        est_cabin_c = round(cabin_sun_c - cabin_reduction_c, 1)

        if shaded_slots:
            shade_window = f"{_fmt_hour(shaded_slots[0])} – {_fmt_hour(shaded_slots[-1])}"
        else:
            shade_window = "Direct Sun Throughout Window"

        primary_bldg = (
            max(casting_buildings.items(), key=lambda kv: kv[1])
            if casting_buildings
            else ("None", 0.0)
        )

        results.append({
            "id": bay["id"],
            "name_en": bay["name_en"],
            "name_ar": bay.get("name_ar"),
            "coord": bay["coord"],
            "capacity": bay.get("capacity", 20),
            "is_park_and_ride": bay.get("is_park_and_ride", False),
            "near_station": bay.get("near_station"),
            "hourly_egp": bay.get("hourly_egp", 10),
            "shade_coverage_pct": coverage_pct,
            "shaded_window": shade_window,
            "casting_building": primary_bldg[0],
            "casting_building_height_m": primary_bldg[1],
            "est_cabin_temp_c": est_cabin_c,
            "cabin_heat_reduction_c": cabin_reduction_c,
            "rating": "Optimal Shade" if coverage_pct >= 70 else ("Partial Shade" if coverage_pct >= 35 else "Sun Exposed"),
        })

    results.sort(key=lambda x: (-x["shade_coverage_pct"], not x["is_park_and_ride"]))
    return {
        "window": f"{_fmt_hour(start_h)} – {_fmt_hour(end_h)}",
        "month": month,
        "ambient_temp_c": ambient_temp_c,
        "unshaded_car_cabin_c": round(ambient_temp_c + 22.0, 1),
        "bays": results,
    }
