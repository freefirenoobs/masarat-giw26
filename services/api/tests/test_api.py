from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_health():
    r = client.get("/api/v1/health")
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "ok"
    assert body["buildings_loaded"] >= 10
    assert body["transit_stops_loaded"] >= 5


def test_shaded_vs_fastest_short_walk():
    # GUC Gate -> Arabella (~1 km short walk)
    shaded = client.post("/api/v1/route/plan", json={
        "origin": [31.4415, 29.9868],
        "destination": [31.4342, 29.9935],
        "preference": "shaded",
        "activity": "walk",
        "hour": 14.0,
    }).json()

    fastest = client.post("/api/v1/route/plan", json={
        "origin": [31.4415, 29.9868],
        "destination": [31.4342, 29.9935],
        "preference": "fastest",
        "activity": "walk",
        "hour": 14.0,
    }).json()

    assert shaded["shade_percentage"] > fastest["shade_percentage"]
    assert shaded["thermal_comfort"]["route_feels_like_c"] < fastest["thermal_comfort"]["route_feels_like_c"]
    assert shaded["health_and_climate"]["calories_kcal"] > 0
    assert shaded["health_and_climate"]["co2_saved_grams"] > 0
    assert shaded["nearest_water_fountain"] is not None


def test_clean_air_runner_mode():
    clean = client.post("/api/v1/route/plan", json={
        "origin": [31.4415, 29.9868],
        "destination": [31.4342, 29.9935],
        "preference": "clean_air",
        "activity": "run",
        "hour": 17.5,  # Rush hour
    }).json()
    assert clean["air_quality"]["clean_air_score"] >= 70
    assert clean["health_and_climate"]["calories_kcal"] > 40


def test_logical_multimodal_and_taxi_fallback():
    # GUC -> Point 90 Monorail (~6.5 km) -> Multimodal chain
    multi = client.post("/api/v1/route/plan", json={
        "origin": [31.4415, 29.9868],
        "destination": [31.4945, 30.0206],
        "preference": "multimodal",
        "hour": 14.0,
    }).json()
    assert len(multi["legs"]) == 3
    assert "Multimodal" in multi["recommendation_banner"]

    # Remote unserved desert point -> Logical Taxi / Park & Ride fallback
    taxi = client.post("/api/v1/route/plan", json={
        "origin": [31.4415, 29.9868],
        "destination": [31.5500, 29.9200],
        "preference": "shaded",
        "hour": 14.0,
    }).json()
    assert taxi["legs"][0]["mode"] == "taxi_or_park_and_ride"


def test_shaded_parking_window():
    r = client.get("/api/v1/parking/shaded?start_hour=10&end_hour=15&month=7&ambient_temp_c=36")
    assert r.status_code == 200
    body = r.json()
    assert len(body["bays"]) >= 5
    # Verify sorted by shade_coverage_pct descending
    pcts = [b["shade_coverage_pct"] for b in body["bays"]]
    assert pcts == sorted(pcts, reverse=True)


def test_b2b_siting_recommendations():
    r = client.get("/api/v1/siting/recommendations?asset_type=escooter_hub")
    assert r.status_code == 200
    body = r.json()
    assert body["total_recommendations"] >= 4
    assert all(rec["asset_type"] == "escooter_hub" for rec in body["recommendations"])


def test_geojson_autoloader_and_reload(tmp_path):
    import json
    from app.main import load_dataset

    sample_gj = tmp_path / "zone_a_buildings.geojson"
    sample_gj.write_text(json.dumps({
        "type": "FeatureCollection",
        "features": [{
            "type": "Feature",
            "properties": {"id": "gba_test_1", "height": 27.5},
            "geometry": {
                "type": "Polygon",
                "coordinates": [[[31.441, 29.987], [31.442, 29.987], [31.442, 29.988], [31.441, 29.988], [31.441, 29.987]]],
            },
        }],
    }), encoding="utf-8")

    loaded = load_dataset(clipped_path=sample_gj)
    assert loaded["buildings_source"] == "clipped_globalbuildingatlas_geojson"
    assert len(loaded["buildings"]) == 1
    assert loaded["buildings"][0]["height_m"] == 27.5

    r = client.post("/api/v1/admin/reload-spatial")
    assert r.status_code == 200
    assert r.json()["status"] == "reloaded"


def test_map_layers_shadow_only_and_vector_tile_endpoint():
    r = client.get("/api/v1/map/layers?hour=14&include_buildings=false")
    assert r.status_code == 200
    body = r.json()
    assert body["buildings"]["features"] == []
    assert len(body["shadows"]["features"]) >= 1

    tile_r = client.get("/api/v1/tiles/buildings/15/19245/13520.pbf")
    assert tile_r.status_code in (200, 204)


def test_google_maps_search_and_smart_modes():
    s = client.get("/api/v1/geocode/search?q=GUC")
    assert s.status_code == 200
    assert len(s.json()["results"]) >= 1

    ebike = client.post("/api/v1/route/plan", json={
        "origin": [31.4415, 29.9868],
        "destination": [31.4488, 30.0025],
        "preference": "shaded",
        "activity": "ebike",
        "hour": 14.0,
    }).json()
    assert ebike["activity"] == "ebike"
    assert len(ebike["mode_recommendations"]) >= 5
    assert any(m["recommended"] for m in ebike["mode_recommendations"])

    runner = client.post("/api/v1/route/plan", json={
        "origin": [31.4415, 29.9868],
        "destination": [31.4342, 29.9935],
        "preference": "clean_air",
        "activity": "run",
        "hour": 17.5,
        "runner_settings": {"goal": "tempo", "avoid_traffic": True, "prefer_shade": True, "hydration_interval_km": 1.5},
    }).json()
    assert runner["runner_summary"]["goal"] == "tempo"
    assert runner["runner_summary"]["est_hydration_ml"] > 0

    near_t = client.get("/api/v1/nearby?lon=31.4415&lat=29.9868&kind=transit&limit=3")
    assert near_t.status_code == 200
    assert len(near_t.json()["results"]) >= 1
    assert near_t.json()["results"][0]["distance_m"] >= 0

    near_w = client.get("/api/v1/nearby?lon=31.4415&lat=29.9868&kind=water&limit=3")
    assert near_w.status_code == 200
    assert len(near_w.json()["results"]) >= 1

    # Verify Cairo Transit Lines explorer + Turn-by-Turn landmark navigation
    lines_r = client.get("/api/v1/transit/lines?lon=31.2367&lat=30.0428")
    assert lines_r.status_code == 200
    lines = lines_r.json()["lines"]
    assert len(lines) >= 3
    assert len(lines[0]["stops"]) >= 5

    auc_walk = client.post("/api/v1/route/plan", json={
        "origin": [31.2367, 30.0428],
        "destination": [31.2383, 30.0478],
        "preference": "shaded",
        "activity": "walk",
        "hour": 14.0,
    }).json()
    assert len(auc_walk["turn_by_turn"]) >= 2
