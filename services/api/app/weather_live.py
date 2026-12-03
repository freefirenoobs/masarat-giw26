"""
Live Greater Cairo Weather & Local Solar Clock Resolver (Open-Meteo, 10-min TTL Cache).

No API key required. Falls back cleanly to Cairo seasonal baselines if Open-Meteo is
unreachable or slow (>2.5s timeout) so routing & map layers never stall.
"""

from __future__ import annotations

import json
import time
import urllib.request
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, Optional

try:
    from zoneinfo import ZoneInfo
except Exception:  # pragma: no cover
    ZoneInfo = None  # type: ignore

from .solar_engine import solar_position

OPEN_METEO_CAIRO_URL = (
    "https://api.open-meteo.com/v1/forecast"
    "?latitude=30.0444&longitude=31.2357"
    "&current=temperature_2m,relative_humidity_2m,is_day"
    "&timezone=Africa%2FCairo"
)
CACHE_TTL_S = 600.0  # 10 minutes
_CACHE: Dict[str, Any] = {"ts": 0.0, "data": None}


def _cairo_now() -> datetime:
    if ZoneInfo is not None:
        try:
            return datetime.now(ZoneInfo("Africa/Cairo"))
        except Exception:
            pass
    # Egypt Standard Time is UTC+2 in winter (Dec)
    return datetime.now(timezone(timedelta(hours=2)))


def _seasonal_fallback_temp_c(month: int) -> float:
    if month in (12, 1, 2):
        return 19.5
    if month in (3, 4, 11):
        return 24.5
    if month in (5, 10):
        return 29.5
    return 35.0


def fetch_live_cairo_weather(force_refresh: bool = False) -> Dict[str, Any]:
    """Fetch current Cairo air temp & humidity from Open-Meteo with 10-minute TTL cache."""
    now_mono = time.monotonic()
    cached = _CACHE.get("data")
    if not force_refresh and cached is not None and (now_mono - float(_CACHE.get("ts", 0.0))) < CACHE_TTL_S:
        # Refresh clock fields on each call while reusing HTTP temperature payload within TTL
        cairo_dt = _cairo_now()
        out = dict(cached)
        out["live_hour"] = round(cairo_dt.hour + cairo_dt.minute / 60.0, 2)
        out["live_month"] = cairo_dt.month
        return out

    cairo_dt = _cairo_now()
    live_hour = round(cairo_dt.hour + cairo_dt.minute / 60.0, 2)
    live_month = cairo_dt.month

    try:
        req = urllib.request.Request(
            OPEN_METEO_CAIRO_URL,
            headers={"User-Agent": "Masarat-GIW2026/1.1"},
        )
        with urllib.request.urlopen(req, timeout=2.5) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
        cur = payload.get("current") or {}
        temp_c = float(cur["temperature_2m"])
        rh_pct = float(cur.get("relative_humidity_2m", 48.0))
        data = {
            "temperature_2m": round(temp_c, 1),
            "relative_humidity_2m": round(rh_pct, 1),
            "is_day_api": bool(cur.get("is_day", 1)),
            "weather_source": "Open-Meteo Live Cairo",
            "live_hour": live_hour,
            "live_month": live_month,
        }
        _CACHE["ts"] = now_mono
        _CACHE["data"] = data
        return dict(data)
    except Exception:
        fallback = {
            "temperature_2m": _seasonal_fallback_temp_c(live_month),
            "relative_humidity_2m": 48.0,
            "is_day_api": 6.0 <= live_hour <= 17.5,
            "weather_source": "Cairo Seasonal Fallback",
            "live_hour": live_hour,
            "live_month": live_month,
        }
        _CACHE["ts"] = now_mono
        _CACHE["data"] = fallback
        return dict(fallback)


def resolve_weather_context(
    weather_mode: str = "live",
    hour: Optional[float] = None,
    month: Optional[int] = None,
    ambient_temp_c: Optional[float] = None,
) -> Dict[str, Any]:
    """
    Resolve weather mode ("live" vs "summer_peak") into concrete solar & thermal parameters.
    """
    mode = "summer_peak" if weather_mode == "summer_peak" else "live"

    if mode == "summer_peak":
        resolved_hour = 14.0 if hour is None else float(hour)
        resolved_month = 7 if month is None else int(month)
        resolved_temp = 35.0 if ambient_temp_c is None else float(ambient_temp_c)
        weather_source = "July 14:00 Peak Sim"
        rh_pct = 40.0
    else:
        live = fetch_live_cairo_weather()
        resolved_hour = live["live_hour"] if hour is None else float(hour)
        resolved_month = live["live_month"] if month is None else int(month)
        resolved_temp = live["temperature_2m"] if ambient_temp_c is None else float(ambient_temp_c)
        weather_source = str(live["weather_source"])
        rh_pct = float(live["relative_humidity_2m"])

    sun = solar_position(resolved_hour, resolved_month)
    is_night = sun["altitude_deg"] <= 0.0

    return {
        "weather_mode": mode,
        "weather_source": weather_source,
        "ambient_temp_c": round(resolved_temp, 1),
        "relative_humidity_pct": round(rh_pct, 1),
        "hour": round(resolved_hour, 2),
        "month": resolved_month,
        "solar_altitude_deg": sun["altitude_deg"],
        "solar_azimuth_deg": sun["azimuth_deg"],
        "is_night": is_night,
    }
