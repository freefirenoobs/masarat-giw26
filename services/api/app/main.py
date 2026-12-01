r"""
Masarat (masarat.app) — FastAPI Entrypoint (GIW 2026 Track 1)
Run locally:
    cd c:\Users\amrta\Downloads\GIW\services\api
    uvicorn app.main:app --reload --port 8000
"""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import List, Literal, Tuple

from fastapi import FastAPI, Query, Response
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from .routing_engine import plan_route
from .shaded_parking import rank_shaded_parking
from .siting_b2b import compute_siting_recommendations
from .solar_engine import cast_building_shadow, solar_position

ROOT_DIR = Path(__file__).resolve().parents[3]
SEED_PATH = ROOT_DIR / "spatial" / "outputs" / "seed_east_cairo.json"
CLIPPED_BUILDINGS_PATH = ROOT_DIR / "spatial" / "outputs" / "zone_a_buildings.geojson"
MBTILES_PATH = ROOT_DIR / "spatial" / "outputs" / "greater_cairo_buildings.mbtiles"
STATS_PATH = ROOT_DIR / "spatial" / "outputs" / "greater_cairo_stats.json"


def _extract_geojson_buildings(path: Path, max_features: int = 2500) -> List[dict]:
    """Parse Role 5's clipped GlobalBuildingAtlas GeoJSON into normalized building dicts."""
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


def load_dataset(clipped_path: Path = CLIPPED_BUILDINGS_PATH) -> dict:
    data = json.loads(SEED_PATH.read_text(encoding="utf-8"))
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
    version="1.0.0",
    description="Masarat: Cairo Shade, Health, Shaded Car Parking, Multimodal Routing & B2B Siting API",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["Content-Encoding", "Content-Length", "Cache-Control"],
)


class RouteRequest(BaseModel):
    origin: Tuple[float, float] = Field(..., description="[lon, lat] Point A")
    destination: Tuple[float, float] = Field(..., description="[lon, lat] Point B")
    preference: Literal["shaded", "fastest", "clean_air", "multimodal"] = "shaded"
    activity: Literal["walk", "brisk_walk", "run", "escooter"] = "walk"
    hour: float = Field(14.0, ge=0.0, le=23.9)
    month: int = Field(7, ge=1, le=12)
    ambient_temp_c: float = Field(35.0, ge=5.0, le=50.0)
    user_weight_kg: float = Field(70.0, ge=30.0, le=180.0)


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
        "buildings_loaded": len(DATASET.get("buildings", [])),
        "greater_cairo_tiles_ready": MBTILES_PATH.exists(),
        "greater_cairo_stats": stats,
        "transit_stops_loaded": len(DATASET.get("transit_stops", [])),
        "hydration_pois_loaded": len(DATASET.get("hydration_pois", [])),
        "parking_bays_loaded": len(DATASET.get("parking_bays", [])),
    }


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
    """Hot-reload spatial/outputs/zone_a_buildings.geojson when Role 5 drops clipped 3D data."""
    global DATASET
    DATASET = load_dataset()
    return {
        "status": "reloaded",
        "buildings_source": DATASET.get("buildings_source"),
        "buildings_loaded": len(DATASET.get("buildings", [])),
    }


@app.get("/api/v1/map/layers")
def map_layers(
    hour: float = Query(14.0, ge=0.0, le=23.9),
    month: int = Query(7, ge=1, le=12),
    include_buildings: bool = Query(True),
) -> dict:
    sun = solar_position(hour, month)
    building_features: List[dict] = []
    shadow_features: List[dict] = []

    for b in DATASET.get("buildings", []):
        if include_buildings:
            building_features.append({
                "type": "Feature",
                "properties": {"id": b["id"], "name": b["name"], "height_m": b["height_m"]},
                "geometry": {"type": "Polygon", "coordinates": [b["polygon"]]},
            })
        shadow_poly = cast_building_shadow(b["polygon"], b["height_m"], hour, month)
        if shadow_poly:
            shadow_features.append({
                "type": "Feature",
                "properties": {"building_id": b["id"], "height_m": b["height_m"]},
                "geometry": {"type": "Polygon", "coordinates": [shadow_poly]},
            })

    return {
        "solar": sun,
        "presets": DATASET.get("presets", []),
        "buildings": {"type": "FeatureCollection", "features": building_features},
        "shadows": {"type": "FeatureCollection", "features": shadow_features},
        "transit_stops": DATASET.get("transit_stops", []),
        "hydration_pois": DATASET.get("hydration_pois", []),
        "parking_bays": DATASET.get("parking_bays", []),
    }


@app.post("/api/v1/route/plan")
def route_plan(req: RouteRequest) -> dict:
    return plan_route(
        origin=req.origin,
        destination=req.destination,
        dataset=DATASET,
        preference=req.preference,
        activity=req.activity,
        hour=req.hour,
        month=req.month,
        ambient_temp_c=req.ambient_temp_c,
        user_weight_kg=req.user_weight_kg,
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
    asset_type: Literal["all", "escooter_hub", "shaded_shelter", "water_station"] = "all",
) -> dict:
    return compute_siting_recommendations(dataset=DATASET, asset_type=asset_type)
