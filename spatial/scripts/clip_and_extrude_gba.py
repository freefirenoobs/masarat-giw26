#!/usr/bin/env python3
"""
Biotech / GIS Lead Helper — Clip 3.1 GB GlobalBuildingAtlas (1.shp, 2.shp)
to East Cairo Pilot Zone A (~6 km x 6 km: GUC <-> Teseen <-> Point 90 Monorail)
in metric EPSG:32636 and export lightweight WGS84 GeoJSON (<15 MB) for MapLibre 3D.

Usage (from OSGeo4W Shell or Python env with ogr2ogr on PATH):
    python spatial/scripts/clip_and_extrude_gba.py --raw-dir data_raw --out-dir spatial/outputs
"""

import argparse
import json
import subprocess
from pathlib import Path

# Pilot Zone A (~6 km x 6 km): GUC, Arabella, South/North Teseen, Point 90 Monorail, Concord Plaza
ZONE_A_GEOJSON = {
    "type": "FeatureCollection",
    "crs": {"type": "name", "properties": {"name": "EPSG:4326"}},
    "features": [
        {
            "type": "Feature",
            "properties": {"name": "East_Cairo_Pilot_Zone_A"},
            "geometry": {
                "type": "Polygon",
                "coordinates": [[
                    [31.4100, 29.9780],
                    [31.5050, 29.9780],
                    [31.5050, 30.0350],
                    [31.4100, 30.0350],
                    [31.4100, 29.9780],
                ]],
            },
        }
    ],
}


def run(cmd: list[str]) -> None:
    print(">>", " ".join(cmd))
    subprocess.run(cmd, check=True)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--raw-dir", default="data_raw", help="Folder containing extracted 1.shp & 2.shp")
    parser.add_argument("--out-dir", default="spatial/outputs", help="Output folder for clipped GPKG & GeoJSON")
    args = parser.parse_args()

    raw_dir = Path(args.raw_dir)
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    clip_poly = out_dir / "zone_a_boundary.geojson"
    clip_poly.write_text(json.dumps(ZONE_A_GEOJSON, indent=2), encoding="utf-8")

    gpkg_out = out_dir / "zone_a_buildings_32636.gpkg"
    if gpkg_out.exists():
        gpkg_out.unlink()

    for idx, shp_name in enumerate(["2.shp", "1.shp"]):
        src = raw_dir / shp_name
        if not src.exists():
            print(f"[WARN] {src} not found — skipping. Place extracted GIW shapefiles in {raw_dir}/")
            continue
        cmd = [
            "ogr2ogr",
            "-f", "GPKG",
            "-t_srs", "EPSG:32636",
            "-clipsrc", str(clip_poly),
            "-nln", "buildings_zone_a",
            "-nlt", "PROMOTE_TO_MULTI",
        ]
        if idx > 0 and gpkg_out.exists():
            cmd.append("-append")
        cmd.extend([str(gpkg_out), str(src)])
        run(cmd)

    if gpkg_out.exists():
        web_geojson = out_dir / "zone_a_buildings.geojson"
        run([
            "ogr2ogr",
            "-f", "GeoJSON",
            "-t_srs", "EPSG:4326",
            "-lco", "COORDINATE_PRECISION=5",
            str(web_geojson),
            str(gpkg_out),
            "buildings_zone_a",
        ])
        size_mb = web_geojson.stat().st_size / (1024 * 1024)
        print(f"Done! Clipped 3D buildings exported to {web_geojson} ({size_mb:.2f} MB)")


if __name__ == "__main__":
    main()
