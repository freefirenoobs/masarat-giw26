"""
PostGIS ST_ClusterDBSCAN — Informal Microbus Stop Discovery & Cluster Rendering.

For the live demo, runs a lightweight DBSCAN-like spatial clustering on the
in-memory DATASET transit stops (mode=microbus_hub or bus).  In production B2G
deployments this endpoint queries the PostGIS transit_stops table with:
    SELECT ST_ClusterDBSCAN(geom, eps := 500, minpoints := 3) OVER () AS cid, ...
to discover natural microbus stop clusters and their centroids for NUCA /
Transport Authority last-mile gap analysis.

Reference: sql/002_microbus_clusters.sql for the production PostGIS query.
"""

from __future__ import annotations

import math
from typing import Any, Dict, List, Optional, Tuple

from .solar_engine import haversine_m


def discover_microbus_clusters(
    dataset: Dict[str, Any],
    eps_m: float = 500.0,
    min_stops: int = 3,
) -> Dict[str, Any]:
    """
    Discover informal microbus stop clusters from the in-memory transit_stops pool.

    Uses a simple density-based clustering (DBSCAN-lite) that groups stops
    within *eps_m* metres of each other, requiring at least *min_stops* per
    cluster.  Returns cluster centroids, member stops, and coverage radius.
    """
    # Collect microbus / bus stops from the dataset
    stops: List[Dict[str, Any]] = []
    for st in dataset.get("transit_stops", []):
        mode = st.get("mode", "")
        if mode in ("microbus_hub", "bus"):
            stops.append(st)

    if len(stops) < min_stops:
        return {
            "algorithm": "dbscan_lite",
            "eps_m": eps_m,
            "min_stops": min_stops,
            "total_stops_considered": len(stops),
            "clusters": [],
            "note": f"Only {len(stops)} microbus/bus stops — need at least {min_stops} for clustering.",
        }

    n = len(stops)
    visited = [False] * n
    cluster_id = -1
    labels: List[int] = [-1] * n  # -1 = noise

    # Precompute distance matrix (small N, fast enough)
    dist: List[List[float]] = [[0.0] * n for _ in range(n)]
    for i in range(n):
        ci = stops[i].get("coord", [0, 0])
        for j in range(i + 1, n):
            cj = stops[j].get("coord", [0, 0])
            d = haversine_m(tuple(ci), tuple(cj))
            dist[i][j] = d
            dist[j][i] = d

    for i in range(n):
        if visited[i]:
            continue
        visited[i] = True
        # Find neighbours within eps
        neighbours = [j for j in range(n) if i != j and dist[i][j] <= eps_m]
        if len(neighbours) + 1 < min_stops:
            labels[i] = -1  # noise
        else:
            cluster_id += 1
            labels[i] = cluster_id
            # Expand cluster
            seed = list(neighbours)
            while seed:
                q = seed.pop()
                if visited[q]:
                    continue
                visited[q] = True
                q_neighbours = [j for j in range(n) if q != j and dist[q][j] <= eps_m]
                if len(q_neighbours) + 1 >= min_stops:
                    for nb in q_neighbours:
                        if not visited[nb]:
                            seed.append(nb)
                if labels[q] == -1:
                    labels[q] = cluster_id

    # Build cluster results
    clusters_map: Dict[int, List[Dict[str, Any]]] = {}
    for i, lid in enumerate(labels):
        if lid >= 0:
            clusters_map.setdefault(lid, []).append(stops[i])

    noise_stops = [stops[i] for i, lid in enumerate(labels) if lid == -1]

    results: List[Dict[str, Any]] = []
    for cid, members in clusters_map.items():
        lats = [m["coord"][1] for m in members]
        lons = [m["coord"][0] for m in members]
        centroid = [round(sum(lons) / len(lons), 6), round(sum(lats) / len(lats), 6)]

        # Cluster radius (max distance from centroid)
        radius = max(
            haversine_m(tuple(centroid), tuple(m["coord"]))
            for m in members
        )

        results.append({
            "cluster_id": cid + 1,
            "centroid": centroid,
            "radius_m": round(radius, 0),
            "stop_count": len(members),
            "stops": [
                {
                    "name_en": m.get("name_en", m.get("name", "")),
                    "name_ar": m.get("name_ar", ""),
                    "coord": m["coord"],
                    "mode": m.get("mode", "bus"),
                    "operator": m.get("operator", "Informal"),
                }
                for m in sorted(members, key=lambda x: x.get("name_en", ""))
            ],
        })

    results.sort(key=lambda c: -c["stop_count"])

    return {
        "algorithm": "dbscan_lite (in-memory; production uses PostGIS ST_ClusterDBSCAN)",
        "eps_m": eps_m,
        "min_stops": min_stops,
        "total_stops_considered": len(stops),
        "clusters_found": len(results),
        "noise_stops": len(noise_stops),
        "clusters": results,
    }
