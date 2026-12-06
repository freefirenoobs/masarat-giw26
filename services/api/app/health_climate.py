"""
Human Thermal Comfort (UTCI Feels-Like °C), ACSM METs Calorie Burn,
CO2 / EGP Car-Replacement Savings, and Street-Scale Clean-Air Exposure Model.

Owned scientifically by Biotech Lead (validated equations for GIW 2026).
"""

from __future__ import annotations

import datetime
import json
import time
import urllib.parse
import urllib.request
from typing import Any, Dict, Optional
from zoneinfo import ZoneInfo

from .solar_engine import solar_position

# Live Open-Meteo CAMS Air Quality cache (30-min TTL, 2.5s timeout, safe fallback)
_CAIRO_AQ_CACHE: Dict[str, Any] = {}
_AQ_CACHE_TTL_S = 1800
_DEFAULT_PM25 = 62.0  # ug/m3 typical Cairo midday
_DEFAULT_NO2 = 48.0   # ug/m3

# ACSM Compendium of Physical Activities MET values & average speeds (km/h)
ACTIVITY_PROFILES: Dict[str, Dict[str, float]] = {
    "walk": {"met": 3.5, "speed_kmh": 4.8, "co2_g_per_km": 0.0},
    "brisk_walk": {"met": 4.3, "speed_kmh": 5.8, "co2_g_per_km": 0.0},
    "run": {"met": 8.3, "speed_kmh": 9.5, "co2_g_per_km": 0.0},
    "ebike": {"met": 3.0, "speed_kmh": 20.0, "co2_g_per_km": 10.0},
    "escooter": {"met": 1.8, "speed_kmh": 16.0, "co2_g_per_km": 18.0},
    "car": {"met": 1.3, "speed_kmh": 34.0, "co2_g_per_km": 185.0},
}

RUNNER_GOALS: Dict[str, Dict[str, float | str]] = {
    "easy_jog": {"label": "Easy Shaded Jog", "speed_kmh": 8.2, "met": 7.0, "hydration_ml_per_km": 95.0},
    "tempo": {"label": "Tempo Run (Clean Air)", "speed_kmh": 11.2, "met": 9.8, "hydration_ml_per_km": 120.0},
    "intervals": {"label": "HIIT / Speed Intervals", "speed_kmh": 12.5, "met": 11.0, "hydration_ml_per_km": 135.0},
    "cool_recovery": {"label": "Max-Shade Cool Recovery", "speed_kmh": 7.4, "met": 6.2, "hydration_ml_per_km": 90.0},
}

CAR_CO2_G_PER_KM = 185.0  # Representative Cairo petrol sedan / taxi
TRANSIT_CO2_G_PER_KM = 32.0  # Monorail / Metro / shared bus per passenger-km
CAR_COST_EGP_PER_KM = 12.0  # Representative ride-hail / taxi per km in Cairo (2026)


def compute_utci_sun_vs_shade(
    ambient_temp_c: float, hour: float, month: int = 7, shade_fraction: float = 0.7
) -> Dict[str, float]:
    """
    Models perceived 'Feels-Like' Thermal Stress (UTCI °C) in direct Cairo sun vs.
    3D building shade. While ambient air temp shifts only ~1°C in shade, removing
    direct shortwave solar radiation reduces Mean Radiant Temperature (MRT) by
    15–28°C, lowering UTCI perceived heat by ~5–10°C at midday.
    """
    sun = solar_position(hour, month)
    if sun["altitude_deg"] <= 0.0 or not sun["is_daylight"]:
        return {
            "ambient_air_c": round(ambient_temp_c, 1),
            "feels_like_sun_c": round(ambient_temp_c, 1),
            "feels_like_shade_c": round(ambient_temp_c, 1),
            "route_feels_like_c": round(ambient_temp_c, 1),
            "cooling_benefit_c": 0.0,
        }

    # Solar intensity scales with sin(altitude)
    import math
    solar_factor = max(0.15, math.sin(math.radians(max(sun["altitude_deg"], 5.0))))
    sun_radiant_penalty_c = round(8.5 * solar_factor, 1)  # Up to +8.5°C UTCI load in direct sun
    shade_relief_c = round(0.8 * solar_factor, 1)  # Mild convective/albedo cooling in shade

    feels_like_sun = ambient_temp_c + sun_radiant_penalty_c
    feels_like_shade = ambient_temp_c - shade_relief_c
    route_feels_like = (
        shade_fraction * feels_like_shade + (1.0 - shade_fraction) * feels_like_sun
    )

    return {
        "ambient_air_c": round(ambient_temp_c, 1),
        "feels_like_sun_c": round(feels_like_sun, 1),
        "feels_like_shade_c": round(feels_like_shade, 1),
        "route_feels_like_c": round(route_feels_like, 1),
        "cooling_benefit_c": round(feels_like_sun - route_feels_like, 1),
    }


def compute_calories_and_emissions(
    active_km: float,
    transit_km: float = 0.0,
    activity: str = "walk",
    user_weight_kg: float = 70.0,
) -> Dict[str, float]:
    """
    ACSM METs calorie burn + CO2 & EGP saved compared to a solo petrol car/taxi trip.
    """
    prof = ACTIVITY_PROFILES.get(activity, ACTIVITY_PROFILES["walk"])
    active_hours = active_km / max(prof["speed_kmh"], 1.0)
    calories_kcal = prof["met"] * user_weight_kg * active_hours

    total_km = active_km + transit_km
    baseline_car_co2_g = total_km * CAR_CO2_G_PER_KM
    if activity == "car":
        actual_co2_g = baseline_car_co2_g
        co2_saved_g = 0.0
    else:
        actual_co2_g = active_km * prof["co2_g_per_km"] + transit_km * TRANSIT_CO2_G_PER_KM
        co2_saved_g = max(0.0, baseline_car_co2_g - actual_co2_g)

    baseline_taxi_egp = total_km * CAR_COST_EGP_PER_KM
    est_trip_egp = (
        (20.0 if transit_km > 0 else 0.0)
        + (25.0 if activity == "escooter" else 0.0)
        + (15.0 if activity == "ebike" else 0.0)
        + (baseline_taxi_egp if activity == "car" else 0.0)
    )
    egp_saved = max(0.0, baseline_taxi_egp - est_trip_egp)

    return {
        "calories_kcal": round(calories_kcal, 1),
        "active_duration_min": round(active_hours * 60.0, 1),
        "co2_saved_grams": round(co2_saved_g, 0),
        "egp_saved_vs_taxi": round(egp_saved, 0),
    }


def fetch_live_cairo_aq() -> Dict[str, Any]:
    """Fetch live Cairo hourly PM2.5 and NO2 from Open-Meteo CAMS Air Quality (30-min cache, safe fallback)."""
    now = time.time()
    if _CAIRO_AQ_CACHE and (now - float(_CAIRO_AQ_CACHE.get("_ts", 0.0))) < _AQ_CACHE_TTL_S:
        return _CAIRO_AQ_CACHE

    result: Dict[str, Any] = {
        "pm25_ugm3": _DEFAULT_PM25,
        "no2_ugm3": _DEFAULT_NO2,
        "source": "fallback_defaults",
        "_ts": now,
    }
    try:
        aq_params = urllib.parse.urlencode({
            "latitude": 30.0444,
            "longitude": 31.2357,
            "hourly": "pm2_5,nitrogen_dioxide",
            "forecast_days": 1,
            "timezone": "Africa/Cairo",
        })
        req = urllib.request.Request(
            f"https://air-quality-api.open-meteo.com/v1/air-quality?{aq_params}",
            headers={"User-Agent": "Masarat-GIW2026/1.0"},
        )
        with urllib.request.urlopen(req, timeout=2.5) as resp:
            aq_data = json.loads(resp.read().decode("utf-8"))
        aq_hourly = aq_data.get("hourly", {})
        pm25_vals = aq_hourly.get("pm2_5", [])
        no2_vals = aq_hourly.get("nitrogen_dioxide", [])
        if pm25_vals:
            try:
                cairo_hour = datetime.datetime.now(ZoneInfo("Africa/Cairo")).hour
            except Exception:
                cairo_hour = (datetime.datetime.now(datetime.timezone.utc).hour + 2) % 24
            idx = min(cairo_hour, len(pm25_vals) - 1)
            if pm25_vals[idx] is not None:
                result["pm25_ugm3"] = round(float(pm25_vals[idx]), 1)
                if no2_vals and idx < len(no2_vals) and no2_vals[idx] is not None:
                    result["no2_ugm3"] = round(float(no2_vals[idx]), 1)
                result["source"] = "open_meteo_cams"
    except Exception:
        pass

    _CAIRO_AQ_CACHE.clear()
    _CAIRO_AQ_CACHE.update(result)
    return result


def compute_clean_air_score(
    road_tier: str,
    hour: float,
    canyon_hw_ratio: float = 0.5,
    live_aq: Optional[Dict[str, Any]] = None,
) -> Dict[str, float | str]:
    """
    Street-scale Clean-Air Exposure Index (0 = severe exhaust, 100 = cleanest air).
    Avoids the 38.3x Sentinel-5P pixel mismatch by combining:
      1. OSM road traffic tier (arterial Teseen vs residential/greenway)
      2. Cairo time-of-day rush-hour traffic multiplier (08:00-10:00, 16:00-20:00)
      3. 3D building street-canyon trapping factor (H/W ratio)
      4. Live Open-Meteo CAMS hourly Cairo PM2.5 / NO2 baseline (cached, safe fallback).
    """
    tier_emission = {
        "greenway": 12.0,
        "pedestrian": 15.0,
        "residential": 22.0,
        "secondary": 45.0,
        "primary": 68.0,
        "arterial": 78.0,
    }.get(road_tier, 40.0)

    # Cairo rush-hour multiplier
    if 7.5 <= hour <= 10.5 or 15.5 <= hour <= 20.5:
        rush_mult = 1.30
    elif 11.0 <= hour <= 15.0:
        rush_mult = 1.00
    else:
        rush_mult = 0.70

    aq = live_aq or fetch_live_cairo_aq()
    pm25 = float(aq.get("pm25_ugm3", _DEFAULT_PM25))
    pm25_penalty = max(0.0, min(20.0, (pm25 - 20.0) * 0.25))

    canyon_trap = 1.0 + min(0.35, max(0.0, (canyon_hw_ratio - 0.4) * 0.4))
    pollution_load = min(98.0, tier_emission * rush_mult * canyon_trap + pm25_penalty)
    clean_score = round(max(2.0, 100.0 - pollution_load), 1)

    if clean_score >= 70:
        label = "Good — Recommended for Running & Walking"
    elif clean_score >= 45:
        label = "Moderate — Acceptable for Short Commutes"
    else:
        label = "High Traffic Exhaust — Prefer Parallel Shaded Greenway"

    return {
        "clean_air_score": clean_score,
        "air_quality_label": label,
        "rush_hour_active": rush_mult > 1.0,
        "live_pm25_ugm3": round(pm25, 1),
        "aq_source": str(aq.get("source", "fallback_defaults")),
    }
