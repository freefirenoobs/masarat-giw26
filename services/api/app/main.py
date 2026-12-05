r"""
Masarat (masarat.app) — FastAPI Entrypoint (GIW 2026 Track 1)
Run locally:
    cd c:\Users\amrta\Downloads\GIW\services\api
    uvicorn app.main:app --reload --port 8000
"""

from __future__ import annotations

import json
import sqlite3
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Dict, List, Literal, Optional, Tuple

from fastapi import FastAPI, Query, Response
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from .microbus_clusters import discover_microbus_clusters
from .routing_engine import plan_route
from .shaded_parking import rank_shaded_parking
from .siting_b2b import compute_siting_recommendations
from .solar_engine import cast_building_shadow, haversine_m, solar_position
from .transit_lines import get_nearby_transit_lines
from .weather_live import resolve_weather_context

ROOT_DIR = Path(__file__).resolve().parents[3]
SEED_PATH = ROOT_DIR / "spatial" / "outputs" / "seed_east_cairo.json"
TRANSIT_POIS_PATH = ROOT_DIR / "spatial" / "outputs" / "cairo_transit_pois.json"
CLIPPED_BUILDINGS_PATH = ROOT_DIR / "spatial" / "outputs" / "zone_a_buildings.geojson"
MBTILES_PATH = ROOT_DIR / "spatial" / "outputs" / "greater_cairo_buildings.mbtiles"
STATS_PATH = ROOT_DIR / "spatial" / "outputs" / "greater_cairo_stats.json"

# Instant Greater Cairo landmark gazetteer (zero-latency fallback & boost for Google-Maps search)
CAIRO_GAZETTEER: List[Dict[str, object]] = [
    {"name": "AUC Tahrir Campus (Downtown Cairo)", "subtitle": "University • Tahrir / Mohamed Mahmoud St", "coord": [31.2367, 30.0428]},
    {"name": "Talaat Harb Square & Cairo Bike Dock", "subtitle": "Historic Downtown • Shaded Arcade", "coord": [31.2383, 30.0478]},
    {"name": "Qasr El Nil Street (Downtown Shaded Walk)", "subtitle": "Commercial • Downtown Cairo", "coord": [31.2405, 30.0468]},
    {"name": "Abdel Moneim Riad Bus & Microbus Hub", "subtitle": "Central Transit Hub • Tahrir", "coord": [31.2328, 30.0497]},
    {"name": "Cairo Opera House (Gezira)", "subtitle": "Landmark • Zamalek", "coord": [31.2241, 30.0424]},
    {"name": "GUC — German University in Cairo (Fifth Settlement)", "subtitle": "University • New Cairo", "coord": [31.4415, 29.9868]},
    {"name": "GIU — German International University (New Capital)", "subtitle": "University • NAC", "coord": [31.7180, 30.0095]},
    {"name": "AUC — American University in Cairo (New Cairo)", "subtitle": "University • Fifth Settlement", "coord": [31.4997, 30.0195]},
    {"name": "Point 90 Mall & East Nile Monorail Station", "subtitle": "Mall & Monorail • New Cairo", "coord": [31.4945, 30.0206]},
    {"name": "Cairo Festival City Mall (CFC)", "subtitle": "Mall • Fifth Settlement", "coord": [31.4080, 30.0285]},
    {"name": "Downtown Katameya Mall", "subtitle": "Commercial • New Cairo", "coord": [31.4165, 30.0175]},
    {"name": "Arabella Plaza (West Arabella)", "subtitle": "Commercial • Fifth Settlement", "coord": [31.4342, 29.9935]},
    {"name": "Concord Plaza (South Teseen)", "subtitle": "Commercial & Rabbit Hub • New Cairo", "coord": [31.4840, 30.0235]},
    {"name": "South Teseen Microbus & Bus Hub", "subtitle": "Transit Hub • New Cairo", "coord": [31.4488, 30.0025]},
    {"name": "Al Rehab City Mall / Gate 6", "subtitle": "Residential • New Cairo", "coord": [31.4912, 30.0604]},
    {"name": "Madinaty Open Air Mall", "subtitle": "Commercial • East Cairo", "coord": [31.6440, 30.0888]},
    {"name": "Mostakbal City (Midar Gate)", "subtitle": "Smart City • East Cairo", "coord": [31.6150, 30.0280]},
    {"name": "Tahrir Square / Sadat Metro Station", "subtitle": "Downtown Cairo • Metro Lines 1 & 2", "coord": [31.2357, 30.0444]},
    {"name": "Cairo Tower & Zamalek Gezira", "subtitle": "Landmark • Zamalek", "coord": [31.2243, 30.0459]},
    {"name": "Citystars Mall (Nasr City)", "subtitle": "Mall • Nasr City", "coord": [31.3458, 30.0729]},
    {"name": "Cairo International Airport (Terminal 3)", "subtitle": "Airport • Heliopolis", "coord": [31.4056, 30.1119]},
    {"name": "Cairo Stadium Metro Line 3 & Monorail Transfer", "subtitle": "Metro & Monorail • Nasr City", "coord": [31.3175, 30.0728]},
    {"name": "Maadi Road 9 / Degla", "subtitle": "District • Maadi", "coord": [31.2589, 29.9602]},
    {"name": "Giza Pyramids Plateau / Great Pyramid", "subtitle": "Landmark • Giza", "coord": [31.1342, 29.9792]},
    {"name": "Mall of Egypt (6th of October)", "subtitle": "Mall • West Cairo", "coord": [31.0169, 29.9721]},
    {"name": "Iconic Tower CBD (New Administrative Capital)", "subtitle": "Landmark • NAC", "coord": [31.7418, 30.0074]},
]


def _extract_geojson_buildings(path: Path, max_features: int = 2500) -> List[dict]:
    """Parse clipped building GeoJSON into normalized building dicts."""
    raw = json.loads(path.read_text(encoding="utf-8"))
    out: List[dict] = []
    for idx, feat in enumerate(raw.get("features", [])[:max_features]):
        geom = feat.get("geometry") or {}
        gtype = geom.get("type")
        coords = geom.get("coordinates") or []
        ring = None
        if gtype == "Polygon" and coords:
            ring = coords[0]
        elif gtype == "MultiPolygon" and coords and coords[0]:
            ring = coords[0][0]
        if not ring or len(ring) < 3:
            continue
        props = feat.get("properties") or {}
        h_raw = props.get("height_m", props.get("height", props.get("h_mean", 12.0)))
        try:
            height_m = max(3.0, float(h_raw or 12.0))
        except (TypeError, ValueError):
            height_m = 12.0
        out.append({
            "id": str(props.get("id", f"gba_{idx}")),
            "name": str(props.get("name", f"Building #{idx + 1}")),
            "height_m": round(height_m, 1),
            "polygon": [[float(pt[0]), float(pt[1])] for pt in ring],
        })
    return out


def _merge_unique_pois(base: List[dict], extra: List[dict], min_sep_m: float = 80.0) -> List[dict]:
    merged = list(base)
    for item in extra:
        c = item.get("coord")
        if not c or len(c) != 2:
            continue
        if any(haversine_m((c[0], c[1]), (m["coord"][0], m["coord"][1])) < min_sep_m for m in merged):
            continue
        merged.append(item)
    return merged


def load_dataset(clipped_path: Path = CLIPPED_BUILDINGS_PATH) -> dict:
    data = json.loads(SEED_PATH.read_text(encoding="utf-8"))
    if TRANSIT_POIS_PATH.exists():
        try:
            osm_pois = json.loads(TRANSIT_POIS_PATH.read_text(encoding="utf-8"))
            data["transit_stops"] = _merge_unique_pois(
                data.get("transit_stops", []), osm_pois.get("transit_stops", []), min_sep_m=90.0
            )
            data["hydration_pois"] = _merge_unique_pois(
                data.get("hydration_pois", []), osm_pois.get("hydration_pois", []), min_sep_m=50.0
            )
            data["transit_source"] = osm_pois.get("source", "OpenStreetMap + Verified East Cairo Seed")
        except Exception:
            data["transit_source"] = "seed_east_cairo"
    else:
        data["transit_source"] = "seed_east_cairo"

    if clipped_path.exists():
        clipped = _extract_geojson_buildings(clipped_path)
        if clipped:
            data["buildings"] = clipped
            data["buildings_source"] = "clipped_globalbuildingatlas_geojson"
            return data
    data["buildings_source"] = "seed_east_cairo"
    return data


DATASET = load_dataset()

app = FastAPI(
    title="Masarat API (masarat.app — GIW 2026 Track 1)",
    version="1.1.0",
    description="Masarat: Greater Cairo 3D Shade, Real-Road Multimodal Routing, Runner Mode, Shaded Parking & B2B Siting API",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["Content-Encoding", "Content-Length", "Cache-Control"],
)


class RunnerSettings(BaseModel):
    goal: Literal["easy_jog", "tempo", "intervals", "cool_recovery"] = "easy_jog"
    avoid_traffic: bool = True
    prefer_shade: bool = True
    hydration_interval_km: float = Field(2.0, ge=0.5, le=10.0)


class RouteRequest(BaseModel):
    origin: Tuple[float, float] = Field(..., description="[lon, lat] Point A")
    destination: Tuple[float, float] = Field(..., description="[lon, lat] Point B")
    preference: Literal["shaded", "fastest", "clean_air", "multimodal"] = "shaded"
    activity: Literal["auto", "walk", "brisk_walk", "run", "ebike", "escooter", "car"] = "walk"
    weather_mode: Literal["live", "summer_peak"] = "live"
    hour: Optional[float] = Field(None, ge=0.0, le=23.9)
    month: Optional[int] = Field(None, ge=1, le=12)
    ambient_temp_c: Optional[float] = Field(None, ge=5.0, le=50.0)
    user_weight_kg: float = Field(70.0, ge=30.0, le=180.0)
    runner_settings: Optional[RunnerSettings] = None


@app.get("/api/v1/health")
def health() -> dict:
    stats = None
    if STATS_PATH.exists():
        try:
            stats = json.loads(STATS_PATH.read_text(encoding="utf-8"))
        except Exception:
            stats = None
    return {
        "status": "ok",
        "project": "Masarat (masarat.app — GIW 2026 Track 1)",
        "buildings_source": DATASET.get("buildings_source", "seed_east_cairo"),
        "transit_source": DATASET.get("transit_source", "seed_east_cairo"),
        "buildings_loaded": len(DATASET.get("buildings", [])),
        "greater_cairo_tiles_ready": MBTILES_PATH.exists(),
        "greater_cairo_stats": stats,
        "transit_stops_loaded": len(DATASET.get("transit_stops", [])),
        "hydration_pois_loaded": len(DATASET.get("hydration_pois", [])),
        "parking_bays_loaded": len(DATASET.get("parking_bays", [])),
    }


@app.get("/api/v1/geocode/search")
def geocode_search(
    q: str = Query(..., min_length=2, max_length=120),
    limit: int = Query(6, ge=1, le=12),
) -> dict:
    """Google-Maps-style Greater Cairo search (English & Arabic): local landmarks + Metro/Monorail stations + live Photon OSM."""
    q_low = q.strip().lower()
    results: List[dict] = []
    seen_coords: List[Tuple[float, float]] = []

    def _add(name: str, subtitle: str, coord: List[float], source: str) -> None:
        lon, lat = float(coord[0]), float(coord[1])
        if any(haversine_m((lon, lat), c) < 120.0 for c in seen_coords):
            return
        seen_coords.append((lon, lat))
        results.append({"name": name, "subtitle": subtitle, "coord": [round(lon, 6), round(lat, 6)], "source": source})

    # 1. Instant local Greater Cairo gazetteer
    for g in CAIRO_GAZETTEER:
        if q_low in str(g["name"]).lower() or q_low in str(g["subtitle"]).lower():
            _add(str(g["name"]), str(g["subtitle"]), list(g["coord"]), "cairo_landmark")

    # 2. Instant match against all loaded Cairo Metro / Monorail / Bus stations
    for st in DATASET.get("transit_stops", []):
        nm_en = str(st.get("name_en") or "")
        nm_ar = str(st.get("name_ar") or "")
        if q_low in nm_en.lower() or q_low in nm_ar.lower():
            _add(
                nm_en or nm_ar,
                f"{str(st.get('mode', 'transit')).upper()} • {st.get('operator', 'Greater Cairo')}",
                st["coord"],
                "cairo_transit",
            )
            if len(results) >= limit:
                break

    # 3. Live Photon OSM autocomplete bounded to Greater Cairo
    if len(results) < limit:
        try:
            params = urllib.parse.urlencode({
                "q": q.strip(),
                "lat": 30.01,
                "lon": 31.40,
                "bbox": "30.85,29.75,31.85,30.30",
                "limit": limit,
            })
            req = urllib.request.Request(
                f"https://photon.komoot.io/api/?{params}",
                headers={"User-Agent": "Masarat-GIW2026/1.0"},
            )
            with urllib.request.urlopen(req, timeout=3.5) as resp:
                pdata = json.loads(resp.read().decode("utf-8"))
            for feat in pdata.get("features", []):
                coords = (feat.get("geometry") or {}).get("coordinates") or []
                if len(coords) != 2:
                    continue
                props = feat.get("properties") or {}
                title = props.get("name") or props.get("street") or props.get("district")
                if not title:
                    continue
                parts = [p for p in [props.get("street"), props.get("district"), props.get("city")] if p and p != title]
                _add(str(title), " • ".join(parts) or "Greater Cairo, Egypt", coords, "osm_photon")
                if len(results) >= limit:
                    break
        except Exception:
            pass

    return {"query": q, "results": results[:limit]}


@app.get("/api/v1/geocode/reverse")
def geocode_reverse(
    lon: float = Query(..., ge=24.0, le=37.0),
    lat: float = Query(..., ge=22.0, le=32.0),
) -> dict:
    """Resolve map-click or GPS coordinates to a readable Cairo street/landmark label."""
    # Check if very close to a known Cairo landmark or transit stop first
    for g in CAIRO_GAZETTEER:
        c = list(g["coord"])
        if haversine_m((lon, lat), (float(c[0]), float(c[1]))) <= 220.0:
            return {"label": str(g["name"]), "coord": [round(lon, 6), round(lat, 6)]}
    try:
        req = urllib.request.Request(
            f"https://photon.komoot.io/reverse?lon={lon}&lat={lat}",
            headers={"User-Agent": "Masarat-GIW2026/1.0"},
        )
        with urllib.request.urlopen(req, timeout=3.0) as resp:
            pdata = json.loads(resp.read().decode("utf-8"))
        feats = pdata.get("features") or []
        if feats:
            props = feats[0].get("properties") or {}
            parts = [p for p in [props.get("name"), props.get("street"), props.get("district"), props.get("city")] if p]
            if parts:
                return {"label": ", ".join(parts[:3]), "coord": [round(lon, 6), round(lat, 6)]}
    except Exception:
        pass
    return {"label": f"Pin ({lat:.4f}, {lon:.4f})", "coord": [round(lon, 6), round(lat, 6)]}


@app.get("/api/v1/nearby")
def nearby_pois(
    lon: float = Query(..., ge=24.0, le=37.0),
    lat: float = Query(..., ge=22.0, le=32.0),
    kind: Literal["transit", "water", "parking"] = Query("transit"),
    limit: int = Query(5, ge=1, le=20),
) -> dict:
    """Return nearest Greater Cairo transit stations, drinking water fountains, or shaded parking bays."""
    key_map = {
        "transit": "transit_stops",
        "water": "hydration_pois",
        "parking": "parking_bays",
    }
    pool = DATASET.get(key_map[kind], [])
    ranked = []
    for item in pool:
        c = item.get("coord")
        if not c or len(c) != 2:
            continue
        d = haversine_m((lon, lat), (float(c[0]), float(c[1])))
        ranked.append((d, item))
    ranked.sort(key=lambda pair: pair[0])
    results = []
    for d, item in ranked[:limit]:
        results.append({
            **item,
            "distance_m": round(d, 0),
        })
    return {"kind": kind, "origin": [round(lon, 6), round(lat, 6)], "results": results}


@app.get("/api/v1/transit/lines")
def nearby_transit_lines(
    lon: float = Query(31.2367, ge=24.0, le=37.0),
    lat: float = Query(30.0428, ge=22.0, le=32.0),
    max_dist_m: float = Query(6000.0, ge=500.0, le=25000.0),
) -> dict:
    """List all Cairo Metro, East Nile Monorail, and Bus routes serving the given location with full ordered stops."""
    lines = get_nearby_transit_lines(lon, lat, max_dist_m=max_dist_m)
    return {"origin": [round(lon, 6), round(lat, 6)], "lines": lines}


@app.get("/api/v1/transit/microbus-clusters")
def microbus_clusters(
    eps_m: float = Query(500.0, ge=100.0, le=5000.0),
    min_stops: int = Query(3, ge=2, le=50),
) -> dict:
    """PostGIS ST_ClusterDBSCAN demo: discover informal microbus stop clusters.
    Production queries the PostGIS transit_stops table; in-memory fallback for demo."""
    return discover_microbus_clusters(dataset=DATASET, eps_m=eps_m, min_stops=min_stops)


@app.get("/api/v1/tiles/buildings/{z}/{x}/{y}.pbf")
def building_vector_tile(z: int, x: int, y: int) -> Response:
    """Serve Greater Cairo 3D buildings as standard Mapbox Vector Tiles (.pbf) from MBTiles."""
    if not MBTILES_PATH.exists() or z < 0 or z > 22:
        return Response(status_code=204)
    tms_y = (1 << z) - 1 - y
    try:
        with sqlite3.connect(f"file:{MBTILES_PATH.as_posix()}?mode=ro", uri=True) as conn:
            row = conn.execute(
                "SELECT tile_data FROM tiles WHERE zoom_level = ? AND tile_column = ? AND tile_row = ?",
                (z, x, tms_y),
            ).fetchone()
    except sqlite3.Error:
        return Response(status_code=204)
    if not row or not row[0]:
        return Response(status_code=204, headers={"Cache-Control": "public, max-age=3600"})
    payload = bytes(row[0])
    headers = {"Cache-Control": "public, max-age=86400"}
    if payload[:2] == b"\x1f\x8b":
        headers["Content-Encoding"] = "gzip"
    return Response(content=payload, media_type="application/x-protobuf", headers=headers)


@app.post("/api/v1/admin/reload-spatial")
def reload_spatial() -> dict:
    """Hot-reload spatial/outputs/zone_a_buildings.geojson and cairo_transit_pois.json."""
    global DATASET
    DATASET = load_dataset()
    return {
        "status": "reloaded",
        "buildings_source": DATASET.get("buildings_source"),
        "buildings_loaded": len(DATASET.get("buildings", [])),
        "transit_stops_loaded": len(DATASET.get("transit_stops", [])),
    }


@app.get("/api/v1/map/layers")
def map_layers(
    weather_mode: Literal["live", "summer_peak"] = Query("live"),
    hour: Optional[float] = Query(None, ge=0.0, le=23.9),
    month: Optional[int] = Query(None, ge=1, le=12),
    include_buildings: bool = Query(True),
) -> dict:
    wctx = resolve_weather_context(weather_mode=weather_mode, hour=hour, month=month)
    resolved_hour = float(wctx["hour"])
    resolved_month = int(wctx["month"])
    sun = solar_position(resolved_hour, resolved_month)
    building_features: List[dict] = []
    shadow_features: List[dict] = []

    for b in DATASET.get("buildings", []):
        if include_buildings:
            building_features.append({
                "type": "Feature",
                "properties": {"id": b["id"], "name": b["name"], "height_m": b["height_m"]},
                "geometry": {"type": "Polygon", "coordinates": [b["polygon"]]},
            })
        if not wctx["is_night"]:
            shadow_poly = cast_building_shadow(b["polygon"], b["height_m"], resolved_hour, resolved_month)
            if shadow_poly:
                shadow_features.append({
                    "type": "Feature",
                    "properties": {"building_id": b["id"], "height_m": b["height_m"]},
                    "geometry": {"type": "Polygon", "coordinates": [shadow_poly]},
                })

    return {
        "solar": sun,
        "weather_mode": wctx["weather_mode"],
        "weather_source": wctx["weather_source"],
        "ambient_temp_c": wctx["ambient_temp_c"],
        "hour": resolved_hour,
        "month": resolved_month,
        "is_night": wctx["is_night"],
        "presets": DATASET.get("presets", []),
        "buildings": {"type": "FeatureCollection", "features": building_features},
        "shadows": {"type": "FeatureCollection", "features": shadow_features},
        "transit_stops": DATASET.get("transit_stops", []),
        "hydration_pois": DATASET.get("hydration_pois", []),
        "parking_bays": DATASET.get("parking_bays", []),
    }


@app.post("/api/v1/route/plan")
def route_plan(req: RouteRequest) -> dict:
    wctx = resolve_weather_context(
        weather_mode=req.weather_mode,
        hour=req.hour,
        month=req.month,
        ambient_temp_c=req.ambient_temp_c,
    )
    return plan_route(
        origin=req.origin,
        destination=req.destination,
        dataset=DATASET,
        preference=req.preference,
        activity=req.activity,
        hour=float(wctx["hour"]),
        month=int(wctx["month"]),
        ambient_temp_c=float(wctx["ambient_temp_c"]),
        user_weight_kg=req.user_weight_kg,
        runner_settings=req.runner_settings.model_dump() if req.runner_settings else None,
        weather_mode=str(wctx["weather_mode"]),
        weather_source=str(wctx["weather_source"]),
        is_night=bool(wctx["is_night"]),
    )


@app.get("/api/v1/parking/shaded")
def shaded_parking(
    start_hour: float = Query(10.0, ge=6.0, le=20.0),
    end_hour: float = Query(15.0, ge=6.5, le=22.0),
    month: int = Query(7, ge=1, le=12),
    ambient_temp_c: float = Query(35.0, ge=5.0, le=50.0),
) -> dict:
    return rank_shaded_parking(
        dataset=DATASET,
        start_hour=start_hour,
        end_hour=end_hour,
        month=month,
        ambient_temp_c=ambient_temp_c,
    )


@app.get("/api/v1/siting/recommendations")
def siting_recommendations(
    asset_type: Literal["all", "escooter_hub", "shaded_shelter", "shade_shelter", "water_station"] = "all",
    min_score: float = Query(0.0, ge=0.0, le=100.0),
) -> dict:
    return compute_siting_recommendations(dataset=DATASET, asset_type=asset_type, min_score=min_score)


@app.get("/api/v1/siting/scores")
def siting_scores(
    stream_type: Literal["all", "escooter_hub", "shade_shelter", "shaded_shelter", "water_station"] = "escooter_hub",
    xmin: Optional[float] = Query(None, ge=-180.0, le=180.0),
    ymin: Optional[float] = Query(None, ge=-90.0, le=90.0),
    xmax: Optional[float] = Query(None, ge=-180.0, le=180.0),
    ymax: Optional[float] = Query(None, ge=-90.0, le=90.0),
    min_score: float = Query(0.0, ge=0.0, le=100.0),
) -> dict:
    bbox = (xmin, ymin, xmax, ymax) if None not in (xmin, ymin, xmax, ymax) else None  # type: ignore[arg-type]
    return compute_siting_recommendations(
        dataset=DATASET,
        asset_type=stream_type,
        min_score=min_score,
        bbox=bbox,
    )
