"""
3D Solar Position & Building Shadow Projection Engine for Greater Cairo.
Computes solar altitude/azimuth for any date & Cairo local hour (UTC+2/3)
and casts 3D building shadow polygons from GlobalBuildingAtlas heights.
"""

from __future__ import annotations

import math
from typing import Dict, List, Tuple

CAIRO_LAT = 30.0074
CAIRO_LON = 31.4514
METERS_PER_DEG_LAT = 111_132.0
METERS_PER_DEG_LON = 111_320.0 * math.cos(math.radians(CAIRO_LAT))


def haversine_m(c1: Tuple[float, float], c2: Tuple[float, float]) -> float:
    """Distance in meters between two [lon, lat] points."""
    lon1, lat1 = math.radians(c1[0]), math.radians(c1[1])
    lon2, lat2 = math.radians(c2[0]), math.radians(c2[1])
    dlat = lat2 - lat1
    dlon = lon2 - lon1
    a = math.sin(dlat / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon / 2) ** 2
    return 6_371_000.0 * 2.0 * math.atan2(math.sqrt(a), math.sqrt(1 - a))


def solar_position(hour: float, month: int = 7, lat: float = CAIRO_LAT) -> Dict[str, float]:
    """
    Approximate solar altitude & azimuth (degrees, azimuth clockwise from North)
    for Cairo at local solar hour (e.g., 14.0 = 2:00 PM) and month (1-12).
    """
    day_of_year = min(365, max(1, (month - 1) * 30 + 15))
    decl_rad = math.radians(23.44 * math.sin(math.radians((360.0 / 365.0) * (day_of_year - 81))))
    lat_rad = math.radians(lat)
    hour_angle_rad = math.radians(15.0 * (hour - 12.0))

    sin_alt = (
        math.sin(lat_rad) * math.sin(decl_rad)
        + math.cos(lat_rad) * math.cos(decl_rad) * math.cos(hour_angle_rad)
    )
    sin_alt = max(-1.0, min(1.0, sin_alt))
    alt_rad = math.asin(sin_alt)
    alt_deg = math.degrees(alt_rad)

    cos_az = (math.sin(decl_rad) - math.sin(alt_rad) * math.sin(lat_rad)) / (
        max(1e-6, math.cos(alt_rad) * math.cos(lat_rad))
    )
    cos_az = max(-1.0, min(1.0, cos_az))
    az_deg = math.degrees(math.acos(cos_az))
    if hour > 12.0:
        az_deg = 360.0 - az_deg

    return {
        "altitude_deg": round(alt_deg, 2),
        "azimuth_deg": round(az_deg, 2),
        "is_daylight": alt_deg > 2.0,
    }


def _convex_hull(points: List[Tuple[float, float]]) -> List[Tuple[float, float]]:
    """Andrew's monotone chain 2D convex hull for fast pure-Python shadow sweep."""
    pts = sorted(set(points))
    if len(pts) <= 2:
        return pts

    def cross(o: Tuple[float, float], a: Tuple[float, float], b: Tuple[float, float]) -> float:
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])

    lower: List[Tuple[float, float]] = []
    for p in pts:
        while len(lower) >= 2 and cross(lower[-2], lower[-1], p) <= 0:
            lower.pop()
        lower.append(p)

    upper: List[Tuple[float, float]] = []
    for p in reversed(pts):
        while len(upper) >= 2 and cross(upper[-2], upper[-1], p) <= 0:
            upper.pop()
        upper.append(p)

    hull = lower[:-1] + upper[:-1]
    hull.append(hull[0])
    return hull


def cast_building_shadow(
    polygon: List[List[float]], height_m: float, hour: float, month: int = 7
) -> List[List[float]]:
    """
    Cast a 3D building footprint shadow onto the ground plane using:
      dx = -H * cot(alt) * sin(az)
      dy = -H * cot(alt) * cos(az)
    Returns a closed WGS84 polygon representing the combined building + shadow footprint.
    """
    sun = solar_position(hour, month)
    if not sun["is_daylight"] or height_m <= 0:
        return []

    alt_rad = math.radians(max(sun["altitude_deg"], 6.0))
    az_rad = math.radians(sun["azimuth_deg"])
    shadow_len_m = min(height_m / math.tan(alt_rad), 180.0)

    dx_m = -shadow_len_m * math.sin(az_rad)
    dy_m = -shadow_len_m * math.cos(az_rad)
    dlon = dx_m / METERS_PER_DEG_LON
    dlat = dy_m / METERS_PER_DEG_LAT

    combined: List[Tuple[float, float]] = []
    for lon, lat in polygon:
        combined.append((lon, lat))
        combined.append((round(lon + dlon, 6), round(lat + dlat, 6)))

    hull = _convex_hull(combined)
    return [[p[0], p[1]] for p in hull]


def point_in_polygon(lon: float, lat: float, poly: List[List[float]]) -> bool:
    """Ray-casting point-in-polygon check."""
    if len(poly) < 3:
        return False
    inside = False
    j = len(poly) - 1
    for i in range(len(poly)):
        xi, yi = poly[i]
        xj, yj = poly[j]
        if ((yi > lat) != (yj > lat)) and (
            lon < (xj - xi) * (lat - yi) / ((yj - yi) + 1e-12) + xi
        ):
            inside = not inside
        j = i
    return inside


def is_point_shaded(
    lon: float, lat: float, buildings: List[Dict], hour: float, month: int = 7
) -> Tuple[bool, str | None, float]:
    """
    Returns (is_shaded, casting_building_name, casting_building_height_m).
    Uses a fast ~200m bbox pre-filter so checking 1,800+ corridor buildings takes <2ms.
    """
    sun = solar_position(hour, month)
    if not sun["is_daylight"]:
        return True, "Nighttime / Dusk (No Direct Solar Load)", 0.0

    # Fast spatial pre-filter (~220m in deg) before expensive shadow hull projection
    nearby: List[Tuple[Dict, float, float]] = []
    for b in buildings:
        poly = b.get("polygon")
        if not poly:
            continue
        p0x, p0y = poly[0][0], poly[0][1]
        if abs(p0x - lon) > 0.0025 or abs(p0y - lat) > 0.0022:
            continue
        cx = sum(p[0] for p in poly) / len(poly)
        cy = sum(p[1] for p in poly) / len(poly)
        nearby.append((b, cx, cy))

    for b, _cx, _cy in nearby:
        shadow_poly = cast_building_shadow(b["polygon"], b["height_m"], hour, month)
        if shadow_poly and point_in_polygon(lon, lat, shadow_poly):
            return True, b.get("name", b["id"]), float(b["height_m"])

    # Secondary check: within 1.1x shadow reach on the opposite side of solar azimuth
    alt_rad = math.radians(max(sun["altitude_deg"], 10.0))
    az_rad = math.radians(sun["azimuth_deg"])
    sun_opp_x = -math.sin(az_rad)
    sun_opp_y = -math.cos(az_rad)

    for b, cx, cy in nearby:
        dx_m = (lon - cx) * METERS_PER_DEG_LON
        dy_m = (lat - cy) * METERS_PER_DEG_LAT
        dist_m = math.hypot(dx_m, dy_m)
        reach_m = min(float(b["height_m"]) / math.tan(alt_rad) + 35.0, 140.0)
        if 5.0 < dist_m <= reach_m:
            dot = (dx_m * sun_opp_x + dy_m * sun_opp_y) / dist_m
            if dot >= 0.45:
                return True, b.get("name", b["id"]), float(b["height_m"])

    return False, None, 0.0
