-- Masarat (masarat.app) — Canonical PostgreSQL 16 + PostGIS 3.4 Schema (Day-1 Contract Freeze)
CREATE EXTENSION IF NOT EXISTS postgis;

-- 1. Clipped Zone A 3D Buildings (GlobalBuildingAtlas academic prototype / Clean-room BIM in prod)
CREATE TABLE IF NOT EXISTS buildings_3d (
    id              BIGSERIAL PRIMARY KEY,
    name            TEXT,
    height_m        REAL NOT NULL CHECK (height_m >= 0),
    area_m2         DOUBLE PRECISION,
    volume_m3       DOUBLE PRECISION GENERATED ALWAYS AS (COALESCE(area_m2, 0) * height_m) STORED,
    post_2019_flag  BOOLEAN DEFAULT FALSE,
    source_license  TEXT DEFAULT 'GBA_CC_BY_NC_PROTOTYPE',
    geom            GEOMETRY(Polygon, 4326) NOT NULL,
    geom_utm        GEOMETRY(Polygon, 32636)
);
CREATE INDEX IF NOT EXISTS idx_buildings_3d_geom ON buildings_3d USING GIST (geom);
CREATE INDEX IF NOT EXISTS idx_buildings_3d_utm ON buildings_3d USING GIST (geom_utm);

-- 2. Road & Pedestrian Walkway Graph Edges (with Traffic Tier & 3D Street-Canyon Aspect Ratio)
CREATE TABLE IF NOT EXISTS road_walk_edges (
    id              BIGSERIAL PRIMARY KEY,
    osm_way_id      BIGINT,
    name_en         TEXT,
    name_ar         TEXT,
    road_class      TEXT NOT NULL, -- pedestrian, residential, secondary, primary, trunk
    length_m        REAL NOT NULL,
    canyon_hw_ratio REAL DEFAULT 0.4, -- Building Height / Street Width ratio (exhaust trapping)
    lst_c           REAL DEFAULT 38.0, -- Landsat 8/9 TIRS surface temperature proxy
    geom            GEOMETRY(LineString, 4326) NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_road_walk_edges_geom ON road_walk_edges USING GIST (geom);

-- 3. Multimodal Transit Stops & Micro-Mobility Zones (Metro, Monorail, BRT, Bus, Microbus, E-Scooter)
CREATE TABLE IF NOT EXISTS transit_stops (
    id              BIGSERIAL PRIMARY KEY,
    stop_code       TEXT UNIQUE,
    name_en         TEXT NOT NULL,
    name_ar         TEXT,
    mode            TEXT NOT NULL, -- monorail, metro, brt, bus, microbus_hub, escooter_zone
    operator        TEXT,          -- East Nile Monorail, Cairo Metro, CTA, Mwasalat Misr, Informal, Rabbit
    fare_egp        REAL,
    geom            GEOMETRY(Point, 4326) NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_transit_stops_geom ON transit_stops USING GIST (geom);

-- 4. Hydration / Water Fountains & Cooling POIs
CREATE TABLE IF NOT EXISTS hydration_pois (
    id              BIGSERIAL PRIMARY KEY,
    name_en         TEXT NOT NULL,
    name_ar         TEXT,
    poi_type        TEXT NOT NULL, -- drinking_fountain, sabil, mosque_water, campus_cooler, kiosk
    is_free         BOOLEAN DEFAULT TRUE,
    geom            GEOMETRY(Point, 4326) NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_hydration_pois_geom ON hydration_pois USING GIST (geom);

-- 5. Shaded Car Parking Bays & Park-and-Ride Lots
CREATE TABLE IF NOT EXISTS parking_bays (
    id              BIGSERIAL PRIMARY KEY,
    name_en         TEXT NOT NULL,
    name_ar         TEXT,
    capacity        INT DEFAULT 20,
    is_park_and_ride BOOLEAN DEFAULT FALSE,
    near_station    TEXT,
    hourly_egp      REAL DEFAULT 10.0,
    geom            GEOMETRY(Point, 4326) NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_parking_bays_geom ON parking_bays USING GIST (geom);
