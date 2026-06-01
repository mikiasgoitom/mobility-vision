-- Initialize PostGIS and create schema for Urban Mobility project
-- This script is executed by the PostGIS Docker image on first startup

CREATE EXTENSION IF NOT EXISTS postgis;
CREATE EXTENSION IF NOT EXISTS postgis_topology;

-- Reference table for taxi zones
CREATE TABLE IF NOT EXISTS taxi_zones (
    zone_id INTEGER PRIMARY KEY,
    zone_name VARCHAR(100),
    borough VARCHAR(50),
    service_zone VARCHAR(50),
    geom GEOMETRY(MultiPolygon, 4326)
);

CREATE INDEX IF NOT EXISTS idx_taxi_zones_borough ON taxi_zones(borough);
CREATE INDEX IF NOT EXISTS idx_taxi_zones_geom ON taxi_zones USING GIST(geom);

-- Parent trips table partitioned by RANGE on pickup_datetime
DROP TABLE IF EXISTS trips CASCADE;
CREATE TABLE trips (
    trip_id BIGSERIAL NOT NULL,
    vendor_id INTEGER,
    pickup_datetime TIMESTAMPTZ NOT NULL,
    dropoff_datetime TIMESTAMPTZ NOT NULL,
    passenger_count SMALLINT,
    trip_distance NUMERIC(8,2),
    pickup_location_id INTEGER,
    dropoff_location_id INTEGER,
    fare_amount NUMERIC(10,2),
    tip_amount NUMERIC(10,2),
    tolls_amount NUMERIC(10,2),
    total_amount NUMERIC(10,2),
    payment_type SMALLINT,
    duration_minutes NUMERIC(8,2),
    speed_mph NUMERIC(8,2),
    hour_of_day SMALLINT,
    day_of_week SMALLINT,
    is_weekend BOOLEAN,
    trip_hash VARCHAR(32) NOT NULL,
    loaded_at TIMESTAMPTZ DEFAULT NOW(),
    PRIMARY KEY (trip_id, pickup_datetime)
) PARTITION BY RANGE (pickup_datetime);

-- Unique constraint on (trip_hash, pickup_datetime) for idempotent re-ingestion
-- pickup_datetime is required because PG requires partition key in unique indexes
CREATE UNIQUE INDEX IF NOT EXISTS idx_trips_trip_hash ON trips (trip_hash, pickup_datetime);

-- Create an initial partition for January 2024
CREATE TABLE IF NOT EXISTS trips_2024_01 PARTITION OF trips
    FOR VALUES FROM ('2024-01-01') TO ('2024-02-01');

-- Indexes for partitioned data
CREATE INDEX IF NOT EXISTS idx_trips_pickup_dt ON trips (pickup_datetime);
CREATE INDEX IF NOT EXISTS idx_trips_dropoff_dt ON trips (dropoff_datetime);
CREATE INDEX IF NOT EXISTS idx_trips_pickup_loc ON trips (pickup_location_id);
CREATE INDEX IF NOT EXISTS idx_trips_dropoff_loc ON trips (dropoff_location_id);
CREATE INDEX IF NOT EXISTS idx_trips_pickup_loc_dt ON trips (pickup_location_id, pickup_datetime);

-- Temporal and aggregated tables
CREATE TABLE IF NOT EXISTS temporal_hourly_patterns (
    hour_of_day SMALLINT,
    day_of_week SMALLINT,
    avg_trip_count NUMERIC,
    avg_fare NUMERIC,
    avg_duration NUMERIC,
    avg_distance NUMERIC,
    computed_at TIMESTAMPTZ DEFAULT NOW(),
    PRIMARY KEY (hour_of_day, day_of_week)
);

CREATE TABLE IF NOT EXISTS temporal_daily_trends (
    trip_date DATE PRIMARY KEY,
    total_trips INTEGER,
    total_revenue NUMERIC,
    avg_fare NUMERIC,
    avg_distance NUMERIC,
    avg_duration NUMERIC,
    peak_hour SMALLINT
);

CREATE TABLE IF NOT EXISTS congestion_index (
    zone_id INTEGER,
    hour_of_day SMALLINT,
    day_of_week SMALLINT,
    avg_speed_mph NUMERIC,
    congestion_score NUMERIC,
    trip_volume INTEGER,
    computed_at TIMESTAMPTZ DEFAULT NOW(),
    PRIMARY KEY (zone_id, hour_of_day, day_of_week)
);

CREATE TABLE IF NOT EXISTS od_matrix (
    origin_zone_id INTEGER,
    destination_zone_id INTEGER,
    trip_count INTEGER,
    avg_fare NUMERIC,
    avg_duration NUMERIC,
    hour_bucket SMALLINT,
    computed_at TIMESTAMPTZ DEFAULT NOW(),
    PRIMARY KEY (origin_zone_id, destination_zone_id, hour_bucket)
);

CREATE TABLE IF NOT EXISTS zone_clusters (
    zone_id INTEGER,
    cluster_id INTEGER,
    cluster_label VARCHAR(50),
    avg_daily_pickups NUMERIC,
    avg_daily_dropoffs NUMERIC,
    computed_at TIMESTAMPTZ DEFAULT NOW(),
    PRIMARY KEY (zone_id, cluster_id)
);

CREATE TABLE IF NOT EXISTS demand_forecast (
    forecast_id BIGSERIAL PRIMARY KEY,
    zone_id INTEGER,
    forecast_datetime TIMESTAMPTZ,
    predicted_demand INTEGER,
    lower_bound INTEGER,
    upper_bound INTEGER,
    model_version VARCHAR(50),
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS anomalies (
    anomaly_id BIGSERIAL PRIMARY KEY,
    anomaly_type VARCHAR(50),
    zone_id INTEGER,
    detected_at TIMESTAMPTZ,
    severity NUMERIC,
    anomaly_score NUMERIC,
    description TEXT,
    trip_count INTEGER,
    reference_value NUMERIC,
    actual_value NUMERIC
);

-- Grants for the local Docker user account
GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA public TO mobility_user;
GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA public TO mobility_user;
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT ALL PRIVILEGES ON TABLES TO mobility_user;
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT ALL PRIVILEGES ON SEQUENCES TO mobility_user;
