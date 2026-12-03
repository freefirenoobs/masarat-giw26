"""
Human Thermal Comfort (UTCI Feels-Like °C), ACSM METs Calorie Burn,
CO2 / EGP Car-Replacement Savings, and Street-Scale Clean-Air Exposure Model.

Owned scientifically by Biotech Lead (validated equations for GIW 2026).
"""

from __future__ import annotations

from typing import Dict
from .solar_engine import solar_position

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


def compute_clean_air_score(
    road_tier: str, hour: float, canyon_hw_ratio: float = 0.5
) -> Dict[str, float | str]:
    """
    Street-scale Clean-Air Exposure Index (0 = severe exhaust, 100 = cleanest air).
    Avoids the 38.3x Sentinel-5P pixel mismatch by combining:
      1. OSM road traffic tier (arterial Teseen vs residential/greenway)
      2. Cairo time-of-day rush-hour traffic multiplier (08:00-10:00, 16:00-20:00)
      3. 3D building street-canyon trapping factor (H/W ratio)
    TODO (Manual CS Dev B): Blend live Open-Meteo CAMS hourly Cairo PM2.5/NO2 baseline.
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

    canyon_trap = 1.0 + min(0.35, max(0.0, (canyon_hw_ratio - 0.4) * 0.4))
    pollution_load = min(98.0, tier_emission * rush_mult * canyon_trap)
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
    }
