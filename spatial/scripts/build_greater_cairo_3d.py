#!/usr/bin/env python3
"""
Build Greater Cairo 3D Buildings Vector Tiles (.mbtiles) + East Cairo Corridor GeoJSON
Sources:
  1. Overture Maps release/2026-11-18.0 (Microsoft Bing ML Buildings + Google Open Buildings + Esri + OSM)
  2. Optional GIW 2026 GlobalBuildingAtlas 2.shp/2.dbf height enrichment (GUC Drive)
  3. Cairo urban-morphology 3D height estimator fallback for post-2019 buildings lacking explicit height tags

Outputs:
  - spatial/outputs/greater_cairo_buildings.mbtiles  (all of Greater Cairo, Z11-Z16, served via /api/v1/tiles/buildings/{z}/{x}/{y}.pbf)
  - spatial/outputs/zone_a_buildings.geojson         (~1,800 real East Cairo corridor buildings for real-time 3D shadow engine)
  - spatial/outputs/greater_cairo_stats.json         (building count & data-source breakdown)
"""

from __future__ import annotations

import hashlib
import heapq
import json
import math
import os
import shutil
import subprocess
import sys
import time
from collections import Counter
from pathlib import Path

import duckdb

ROOT_DIR = Path(__file__).resolve().parents[2]
OUT_DIR = ROOT_DIR / "spatial" / "outputs"
OUT_DIR.mkdir(parents=True, exist_ok=True)

MBTILES_OUT = OUT_DIR / "greater_cairo_buildings.mbtiles"
ZONE_A_OUT = OUT_DIR / "zone_a_buildings.geojson"
STATS_OUT = OUT_DIR / "greater_cairo_stats.json"
TMP_GEOJSONL = Path("/tmp/greater_cairo.geojsonl")
TMP_GBA_DIR = Path("/tmp/giw_gba")

# Greater Cairo mega-corridor: 6th of October & Giza -> Downtown/Zamalek/Maadi/Heliopolis/Nasr City -> New Cairo/GUC/Teseen/Monorail -> Mostakbal City -> GIU/NAC
BBOX = (30.88, 29.82, 31.76, 30.22)  # xmin, ymin, xmax, ymax
OVERTURE_RELEASE = "2026-11-18.0"
OVERTURE_S3 = f"s3://overturemaps-us-west-2/release/{OVERTURE_RELEASE}/theme=buildings/type=building/*"

# East Cairo key hubs for prioritizing real 3D shadow-casting buildings in Zone A
ZONE_A_HUBS = [
    (31.4420, 29.9880),  # GUC Campus
    (31.4348, 29.9936),  # Arabella Plaza
    (31.4495, 30.0028),  # South Teseen Hub
    (31.4690, 30.0155),  # Teseen Tech Park
    (31.4840, 30.0238),  # Concord Plaza
    (31.4940, 30.0208),  # Point 90 / AUC Monorail
    (31.4168, 30.0175),  # Downtown Katameya
]


def _try_load_giw_gba_heights() -> dict[tuple[int, int], float]:
    """Best-effort download of GIW 2026 2.shp+2.dbf (~690 MB) within 120s for TUM satellite ML heights."""
    heights: dict[tuple[int, int], float] = {}
    TMP_GBA_DIR.mkdir(parents=True, exist_ok=True)
    files = {
        "2.shp": "1WrLT83YbmtkbJ0laY59HQc5iyz09uSBI",
        "2.shx": "18DpaTh8zMpL7tFn_qZx4TxJZlpdfuW-A",
        "2.dbf": "1w8tPhFUFH609DI4RAzFbzzcK2M-d91Xg",
    }
    try:
        for fname, fid in files.items():
            dest = TMP_GBA_DIR / fname
            if dest.exists() and dest.stat().st_size > 1000:
                continue
            print(f"[GBA] Attempting fast download of {fname} (timeout 90s)...", flush=True)
            res = subprocess.run(
                [sys.executable, "-m", "gdown", "--id", fid, "-O", str(dest), "--quiet"],
                timeout=90,
                capture_output=True,
                text=True,
            )
            if res.returncode != 0 or not dest.exists() or dest.stat().st_size < 1000:
                print(f"[GBA] Skipping GIW Drive height join ({fname} unavailable/rate-limited).", flush=True)
                return {}

        import shapefile  # pyshp

        print("[GBA] Indexing GIW GlobalBuildingAtlas 2.shp heights...", flush=True)
        sf = shapefile.Reader(str(TMP_GBA_DIR / "2.shp"))
        field_names = [f[0].lower() for f in sf.fields[1:]]
        h_idx = None
        for cand in ("height", "height_m", "h_mean", "h", "z"):
            if cand in field_names:
                h_idx = field_names.index(cand)
                break
        if h_idx is None:
            print(f"[GBA] No height field found in {field_names}; skipping.", flush=True)
            return {}

        for sr in sf.iterShapeRecords():
            try:
                h = float(sr.record[h_idx])
            except (TypeError, ValueError):
                continue
            if not (3.0 <= h <= 400.0):
                continue
            x0, y0, x1, y1 = sr.shape.bbox
            mx, my = (x0 + x1) * 0.5, (y0 + y1) * 0.5
            # Convert EPSG:3857 -> EPSG:4326 if projected
            if abs(mx) > 180.0 or abs(my) > 90.0:
                lon = mx * 180.0 / 20037508.342789244
                lat = math.degrees(math.atan(math.sinh(my * math.pi / 20037508.342789244)))
            else:
                lon, lat = mx, my
            key = (round(lon * 7000), round(lat * 7000))
            if key not in heights or h > heights[key]:
                heights[key] = round(h, 1)
        print(f"[GBA] Indexed {len(heights):,} real GlobalBuildingAtlas 3D heights!", flush=True)
    except Exception as exc:
        print(f"[GBA] Optional GIW Drive enrichment skipped: {exc}", flush=True)
        return {}
    return heights


def _deterministic_jitter(bid: str) -> float:
    """Return a deterministic value in [-0.18, +0.22] from building id."""
    digest = hashlib.blake2b(bid.encode("utf-8"), digest_size=2).digest()
    val = int.from_bytes(digest, "big") / 65535.0
    return -0.18 + val * 0.40


def _estimate_height(
    bid: str,
    cx: float,
    cy: float,
    area_m2: float,
    height: float | None,
    num_floors: int | None,
    subtype: str | None,
    bclass: str | None,
    gba_heights: dict[tuple[int, int], float],
) -> tuple[float, str]:
    """Height waterfall: Overture height -> floors*3.2 -> GIW GBA height -> Cairo urban morphology."""
    if height is not None and 3.0 <= float(height) <= 400.0:
        return round(float(height), 1), "explicit_height"
    if num_floors is not None and 1 <= int(num_floors) <= 120:
        return round(max(3.5, int(num_floors) * 3.2), 1), "explicit_floors"
    if gba_heights:
        gba_h = gba_heights.get((round(cx * 7000), round(cy * 7000)))
        if gba_h is not None:
            return gba_h, "giw_gba_3d"

    sub = (subtype or "").lower()
    cls = (bclass or "").lower()
    jitter = 1.0 + _deterministic_jitter(bid)

    # New Administrative Capital CBD & Iconic Tower corridor
    if 31.715 <= cx <= 31.765 and 29.990 <= cy <= 30.030 and area_m2 >= 750:
        base = 52.0 if area_m2 >= 1800 else 36.0
    # Dense Historic & Central Greater Cairo (Downtown, Zamalek, Mohandessin, Dokki, Maadi, Heliopolis, Nasr City)
    elif 31.180 <= cx <= 31.365 and 29.950 <= cy <= 30.125:
        if area_m2 >= 600:
            base = 28.0
        elif area_m2 >= 160:
            base = 22.0
        elif area_m2 >= 75:
            base = 16.0
        else:
            base = 11.0
    # Commercial / University / Mall / Office / South & North Teseen business spine
    elif (
        sub in ("commercial", "education", "civic", "medical")
        or cls in ("commercial", "office", "retail", "university", "hospital", "hotel", "apartments")
        or (31.410 <= cx <= 31.515 and 29.985 <= cy <= 30.032 and area_m2 >= 420)
    ):
        base = 26.0 if area_m2 >= 700 else 19.0
    # New Cairo / Fifth Settlement / Sheikh Zayed / 6th of October residential
    else:
        if area_m2 >= 350:
            base = 18.0
        elif area_m2 >= 160:
            base = 13.5
        else:
            base = 9.5

    est = max(4.5, min(120.0, base * jitter))
    return round(est, 1), "cairo_morphology"


def _short_source(ds: str | None) -> str:
    d = (ds or "").lower()
    if "microsoft" in d or "bing" in d:
        return "bing"
    if "google" in d:
        return "google"
    if "esri" in d:
        return "esri"
    if "openstreetmap" in d or "osm" in d:
        return "osm"
    return "overture"


def main() -> None:
    t0 = time.time()
    gba_heights = _try_load_giw_gba_heights()

    print(f"[Overture] Querying release {OVERTURE_RELEASE} for Greater Cairo {BBOX}...", flush=True)
    Path("/tmp/duckdb_tmp").mkdir(parents=True, exist_ok=True)
    con = duckdb.connect()
    con.execute("INSTALL spatial; LOAD spatial; INSTALL httpfs; LOAD httpfs;")
    con.execute("SET s3_region='us-west-2'; SET memory_limit='1800MB'; SET threads=2; SET temp_directory='/tmp/duckdb_tmp';")

    xmin, ymin, xmax, ymax = BBOX
    sql = f"""
    SELECT
        id,
        ST_AsGeoJSON(geometry) AS geom_json,
        (bbox.xmin + bbox.xmax) * 0.5 AS cx,
        (bbox.ymin + bbox.ymax) * 0.5 AS cy,
        (bbox.xmax - bbox.xmin) * 96000.0 * (bbox.ymax - bbox.ymin) * 111000.0 AS approx_area_m2,
        height,
        num_floors,
        min_height,
        subtype,
        class,
        CASE WHEN len(sources) > 0 THEN sources[1].dataset ELSE NULL END AS src_dataset,
        names."primary" AS primary_name
    FROM read_parquet('{OVERTURE_S3}', hive_partitioning=1)
    WHERE bbox.xmin <= {xmax}
      AND bbox.xmax >= {xmin}
      AND bbox.ymin <= {ymax}
      AND bbox.ymax >= {ymin}
      AND geometry IS NOT NULL
    """

    cur = con.execute(sql)
    total = 0
    src_counts: Counter[str] = Counter()
    height_src_counts: Counter[str] = Counter()
    # Keep top 1,800 Zone A corridor buildings by proximity to key hubs & height
    zone_a_heap: list[tuple[float, str, dict]] = []
    ZONE_A_LIMIT = 1800

    with TMP_GEOJSONL.open("w", encoding="utf-8") as fout:
        while True:
            rows = cur.fetchmany(25000)
            if not rows:
                break
            for row in rows:
                bid, geom_json, cx, cy, area_m2, height, num_floors, min_h, subtype, bclass, src_ds, pname = row
                if not geom_json:
                    continue
                area_m2 = float(area_m2 or 0.0)
                if area_m2 < 12.0:
                    continue
                h_m, h_src = _estimate_height(
                    str(bid), float(cx), float(cy), area_m2, height, num_floors, subtype, bclass, gba_heights
                )
                s_tag = _short_source(src_ds)
                src_counts[s_tag] += 1
                height_src_counts[h_src] += 1
                total += 1

                m_h = round(float(min_h), 1) if (min_h is not None and 0.0 <= float(min_h) < h_m) else 0.0
                fout.write(
                    f'{{"type":"Feature","properties":{{"h":{h_m},"m":{m_h},"s":"{s_tag}"}},"geometry":{geom_json}}}\n'
                )

                # Zone A corridor candidate for real-time 3D shadow engine
                if 31.405 <= cx <= 31.505 and 29.980 <= cy <= 30.030 and h_m >= 9.0 and area_m2 >= 140.0:
                    min_dist = min(
                        math.hypot((cx - hx) * 96000.0, (cy - hy) * 111000.0)
                        for hx, hy in ZONE_A_HUBS
                    )
                    if min_dist <= 1650.0:
                        # Higher score = closer to hubs & taller building
                        score = (h_m * 15.0) - min_dist
                        feat = {
                            "type": "Feature",
                            "properties": {
                                "id": str(bid),
                                "name": str(pname or f"Building ({s_tag.upper()})"),
                                "height_m": h_m,
                                "source": s_tag,
                            },
                            "geometry": json.loads(geom_json),
                        }
                        if len(zone_a_heap) < ZONE_A_LIMIT:
                            heapq.heappush(zone_a_heap, (score, str(bid), feat))
                        elif score > zone_a_heap[0][0]:
                            heapq.heapreplace(zone_a_heap, (score, str(bid), feat))

            if total % 200000 < 25000:
                print(f"[Overture] Streamed {total:,} Greater Cairo buildings ({time.time() - t0:.1f}s)...", flush=True)

    con.close()
    print(f"[Overture] Done streaming {total:,} buildings in {time.time() - t0:.1f}s!", flush=True)

    zone_a_features = [item[2] for item in sorted(zone_a_heap, key=lambda x: x[0], reverse=True)]
    ZONE_A_OUT.write_text(
        json.dumps({"type": "FeatureCollection", "features": zone_a_features}, separators=(",", ":")),
        encoding="utf-8",
    )
    print(f"[Zone A] Wrote {len(zone_a_features):,} corridor shadow buildings -> {ZONE_A_OUT} ({ZONE_A_OUT.stat().st_size / 1e6:.2f} MB)", flush=True)

    print("[Tippecanoe] Compiling Greater Cairo 3D MBTiles (Z11-Z16)...", flush=True)
    t_tip = time.time()
    subprocess.run(
        [
            "tippecanoe",
            "-P",
            "-o",
            str(MBTILES_OUT),
            "-l",
            "buildings",
            "-n",
            "Greater Cairo 3D Buildings (Masarat GIW 2026)",
            "-Z13",
            "-z15",
            "-d12",
            "-D10",
            "--simplification=4",
            "--drop-smallest-as-needed",
            "--maximum-tile-bytes=1500000",
            "--force",
            str(TMP_GEOJSONL),
        ],
        check=True,
    )
    print(f"[Tippecanoe] Built {MBTILES_OUT} ({MBTILES_OUT.stat().st_size / 1e6:.1f} MB) in {time.time() - t_tip:.1f}s!", flush=True)

    stats = {
        "overture_release": OVERTURE_RELEASE,
        "bbox": list(BBOX),
        "total_buildings": total,
        "zone_a_shadow_buildings": len(zone_a_features),
        "mbtiles_size_mb": round(MBTILES_OUT.stat().st_size / 1e6, 2),
        "sources": dict(src_counts),
        "height_sources": dict(height_src_counts),
        "built_at_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }
    STATS_OUT.write_text(json.dumps(stats, indent=2), encoding="utf-8")
    print("[Stats]", json.dumps(stats), flush=True)

    # Clean up temporary files
    if TMP_GEOJSONL.exists():
        TMP_GEOJSONL.unlink()
    if TMP_GBA_DIR.exists():
        shutil.rmtree(TMP_GBA_DIR, ignore_errors=True)
    print(f"[DONE] Total elapsed: {time.time() - t0:.1f}s", flush=True)


if __name__ == "__main__":
    main()
