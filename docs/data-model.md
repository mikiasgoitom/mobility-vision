# Data Model

## Overview

The platform uses a PostGIS-backed relational data model with 9 tables organized into reference, fact, gold aggregate, and ML output layers. All trip data is normalized from NYC TLC Parquet format into a canonical schema.

## Entity-Relationship Diagram

```mermaid
erDiagram
    taxi_zones {
        int zone_id PK
        varchar zone_name
        varchar borough
        varchar service_zone
        geometry geom
    }

    trips {
        bigint trip_id PK
        int vendor_id
        timestamptz pickup_datetime PK
        timestamptz dropoff_datetime
        smallint passenger_count
        numeric trip_distance
        int pickup_location_id FK
        int dropoff_location_id FK
        numeric fare_amount
        numeric tip_amount
        numeric tolls_amount
        numeric total_amount
        smallint payment_type
        numeric duration_minutes
        numeric speed_mph
        smallint hour_of_day
        smallint day_of_week
        boolean is_weekend
        varchar trip_hash
        timestamptz loaded_at
    }

    temporal_hourly_patterns {
        smallint hour_of_day PK
        smallint day_of_week PK
        numeric avg_trip_count
        numeric avg_fare
        numeric avg_duration
        numeric avg_distance
        timestamptz computed_at
    }

    temporal_daily_trends {
        date trip_date PK
        int total_trips
        numeric total_revenue
        numeric avg_fare
        numeric avg_distance
        numeric avg_duration
        smallint peak_hour
    }

    congestion_index {
        int zone_id PK
        smallint hour_of_day PK
        smallint day_of_week PK
        numeric avg_speed_mph
        numeric congestion_score
        int trip_volume
        timestamptz computed_at
    }

    od_matrix {
        int origin_zone_id PK
        int destination_zone_id PK
        smallint hour_bucket PK
        int trip_count
        numeric avg_fare
        numeric avg_duration
        timestamptz computed_at
    }

    zone_clusters {
        int zone_id PK
        int cluster_id PK
        varchar cluster_label
        numeric avg_daily_pickups
        numeric avg_daily_dropoffs
        timestamptz computed_at
    }

    demand_forecast {
        bigint forecast_id PK
        int zone_id
        timestamptz forecast_datetime
        int predicted_demand
        int lower_bound
        int upper_bound
        varchar model_version
        timestamptz created_at
    }

    anomalies {
        bigint anomaly_id PK
        varchar anomaly_type
        int zone_id
        timestamptz detected_at
        numeric severity
        numeric anomaly_score
        text description
        int trip_count
        numeric reference_value
        numeric actual_value
    }

    taxi_zones ||--o{ trips : "pickup_location_id"
    taxi_zones ||--o{ trips : "dropoff_location_id"
    trips ||--o{ temporal_hourly_patterns : ""
    trips ||--o{ temporal_daily_trends : ""
    trips ||--o{ congestion_index : ""
    trips ||--o{ od_matrix : ""
    trips ||--o{ zone_clusters : ""
    trips ||--o{ demand_forecast : ""
    trips ||--o{ anomalies : ""
```

## Table Definitions

### Reference: `taxi_zones`

| Column | Type | Description |
|--------|------|-------------|
| `zone_id` | `INTEGER PK` | TLC zone identifier |
| `zone_name` | `VARCHAR(100)` | Human-readable name (e.g. "Midtown Center") |
| `borough` | `VARCHAR(50)` | NYC borough (Manhattan, Brooklyn, etc.) |
| `service_zone` | `VARCHAR(50)` | Service zone type |
| `geom` | `GEOMETRY(MultiPolygon, 4326)` | Spatial boundary with SRID 4326 |

**Source**: NYC TLC taxi_zone_lookup.csv + taxi_zones shapefile.

**Indexes**: `idx_taxi_zones_borough`, `idx_taxi_zones_geom` (GIST spatial).

---

### Fact: `trips`

| Column | Type | Description |
|--------|------|-------------|
| `trip_id` | `BIGSERIAL` | Auto-incremented surrogate key |
| `vendor_id` | `INTEGER` | TLC vendor code (1=Creative Mobile, 2=VeriFone, 4=other) |
| `pickup_datetime` | `TIMESTAMPTZ` | Pickup timestamp (partition key) |
| `dropoff_datetime` | `TIMESTAMPTZ` | Dropoff timestamp |
| `passenger_count` | `SMALLINT` | Number of passengers (0–9) |
| `trip_distance` | `NUMERIC(8,2)` | Trip distance in miles |
| `pickup_location_id` | `INTEGER` | FK to taxi_zones.zone_id |
| `dropoff_location_id` | `INTEGER` | FK to taxi_zones.zone_id |
| `fare_amount` | `NUMERIC(10,2)` | Base fare |
| `tip_amount` | `NUMERIC(10,2)` | Tip amount |
| `tolls_amount` | `NUMERIC(10,2)` | Toll charges |
| `total_amount` | `NUMERIC(10,2)` | Total fare including surcharges |
| `payment_type` | `SMALLINT` | 1=Credit, 2=Cash, 3=No charge, 4=Dispute, 5=Unknown, 6=Voided |
| `duration_minutes` | `NUMERIC(8,2)` | Derived: dropoff - pickup in minutes |
| `speed_mph` | `NUMERIC(8,2)` | Derived: distance / (duration / 60) |
| `hour_of_day` | `SMALLINT` | Derived: EXTRACT(HOUR FROM pickup_datetime) |
| `day_of_week` | `SMALLINT` | Derived: EXTRACT(DOW FROM pickup_datetime) (0=Sunday) |
| `is_weekend` | `BOOLEAN` | Derived: TRUE if day_of_week ≥ 5 |
| `trip_hash` | `VARCHAR(32)` | MD5 hash for idempotent dedup |
| `loaded_at` | `TIMESTAMPTZ` | Insert timestamp, default NOW() |

**Partitioning**: RANGE on `pickup_datetime` with monthly partitions.

**Unique constraint**: `(trip_hash, pickup_datetime)` — includes partition key as required by PostgreSQL.

**Indexes**:
- `idx_trips_pickup_dt` on `pickup_datetime`
- `idx_trips_dropoff_dt` on `dropoff_datetime`
- `idx_trips_pickup_loc` on `pickup_location_id`
- `idx_trips_dropoff_loc` on `dropoff_location_id`
- `idx_trips_pickup_loc_dt` on `(pickup_location_id, pickup_datetime)`

**Cleaning rules** (applied in order):
1. Drop rows with null pickup/dropoff coordinates
2. Drop rows with negative or zero fare, distance, or duration
3. Drop rows with speed > 60 mph
4. Drop rows with passenger count outside 0–9 range
5. Drop rows with duration < 1 minute

---

### Gold: `temporal_hourly_patterns`

| Column | Type | Description |
|--------|------|-------------|
| `hour_of_day` | `SMALLINT PK` | 0–23 |
| `day_of_week` | `SMALLINT PK` | 0=Sunday, 6=Saturday |
| `avg_trip_count` | `NUMERIC` | Average trip count for this slot |
| `avg_fare` | `NUMERIC` | Average fare amount |
| `avg_duration` | `NUMERIC` | Average trip duration (minutes) |
| `avg_distance` | `NUMERIC` | Average trip distance (miles) |
| `computed_at` | `TIMESTAMPTZ` | When the aggregation was computed |

**Population**:
```sql
INSERT INTO temporal_hourly_patterns (hour_of_day, day_of_week, ...)
SELECT hour_of_day, day_of_week,
    COUNT(*)::numeric / COUNT(DISTINCT pickup_datetime::date) AS avg_trip_count,
    AVG(fare_amount) AS avg_fare,
    AVG(duration_minutes) AS avg_duration,
    AVG(trip_distance) AS avg_distance
FROM trips
GROUP BY hour_of_day, day_of_week;
```

---

### Gold: `temporal_daily_trends`

| Column | Type | Description |
|--------|------|-------------|
| `trip_date` | `DATE PK` | Calendar date |
| `total_trips` | `INTEGER` | Trip count for the day |
| `total_revenue` | `NUMERIC` | Sum of total_amount |
| `avg_fare` | `NUMERIC` | Average fare amount |
| `avg_distance` | `NUMERIC` | Average trip distance |
| `avg_duration` | `NUMERIC` | Average trip duration |
| `peak_hour` | `SMALLINT` | Hour with most trips (statistical mode) |

---

### Gold: `congestion_index`

| Column | Type | Description |
|--------|------|-------------|
| `zone_id` | `INTEGER PK` | Pickup zone |
| `hour_of_day` | `SMALLINT PK` | Hour of day |
| `day_of_week` | `SMALLINT PK` | Day of week |
| `avg_speed_mph` | `NUMERIC` | Average speed in zone |
| `congestion_score` | `NUMERIC` | 0–100 scale: max(0, (25 - avg_speed) / 25 × 100) |
| `trip_volume` | `INTEGER` | Number of trips originating in zone |
| `computed_at` | `TIMESTAMPTZ` | Computation timestamp |

**Congestion score formula**: `GREATEST(0, (25 - AVG(speed_mph)) / 25.0 * 100)` — a score of 100 means standstill traffic (0 mph), 0 means free-flowing (≥25 mph).

---

### Gold: `od_matrix`

| Column | Type | Description |
|--------|------|-------------|
| `origin_zone_id` | `INTEGER PK` | Pickup zone |
| `destination_zone_id` | `INTEGER PK` | Dropoff zone |
| `hour_bucket` | `SMALLINT PK` | Hour of day |
| `trip_count` | `INTEGER` | Number of trips on this OD pair |
| `avg_fare` | `NUMERIC` | Average fare for this OD pair |
| `avg_duration` | `NUMERIC` | Average duration for this OD pair |
| `computed_at` | `TIMESTAMPTZ` | Computation timestamp |

---

### Gold: `zone_clusters`

| Column | Type | Description |
|--------|------|-------------|
| `zone_id` | `INTEGER PK` | Taxi zone |
| `cluster_id` | `INTEGER PK` | Cluster assignment |
| `cluster_label` | `VARCHAR(50)` | Human-readable label |
| `avg_daily_pickups` | `NUMERIC` | Average daily trips originating |
| `avg_daily_dropoffs` | `NUMERIC` | Average daily trips terminating |
| `computed_at` | `TIMESTAMPTZ` | Computation timestamp |

---

### ML Output: `demand_forecast`

| Column | Type | Description |
|--------|------|-------------|
| `forecast_id` | `BIGSERIAL PK` | Auto-incremented |
| `zone_id` | `INTEGER` | Taxi zone |
| `forecast_datetime` | `TIMESTAMPTZ` | Predicted time slot |
| `predicted_demand` | `INTEGER` | Predicted trip count |
| `lower_bound` | `INTEGER` | 80% CI lower bound |
| `upper_bound` | `INTEGER` | 80% CI upper bound |
| `model_version` | `VARCHAR(50)` | Model identifier (e.g. "rf_v1") |
| `created_at` | `TIMESTAMPTZ` | Record creation time, default NOW() |

**Model**: RandomForestRegressor (100 trees, max_depth=10, R²=0.809).
**Confidence interval**: derived from historical residual distribution per (zone, day_of_week, hour_of_day) using 1.28× standard deviation (80% CI).

---

### ML Output: `anomalies`

| Column | Type | Description |
|--------|------|-------------|
| `anomaly_id` | `BIGSERIAL PK` | Auto-incremented |
| `anomaly_type` | `VARCHAR(50)` | `spike` or `drop` |
| `zone_id` | `INTEGER` | Zone where anomaly occurred |
| `detected_at` | `TIMESTAMPTZ` | Timestamp of the anomalous event |
| `severity` | `NUMERIC` | 0–1 normalized severity |
| `anomaly_score` | `NUMERIC` | IsolationForest anomaly score |
| `description` | `TEXT` | Human-readable description |
| `trip_count` | `INTEGER` | Observed trip count |
| `reference_value` | `NUMERIC` | Historical average for this slot |
| `actual_value` | `NUMERIC` | Same as trip_count (for comparison) |

**Model**: IsolationForest per zone (contamination=5%, 6 features).
**Severity**: z-score normalized, capped at [0, 1].

## TLC-to-Canonical Column Mapping

| TLC Parquet Column | Canonical Column | Notes |
|-------------------|------------------|-------|
| `VendorID` | `vendor_id` | Renamed |
| `tpep_pickup_datetime` | `pickup_datetime` | Renamed, partition key |
| `tpep_dropoff_datetime` | `dropoff_datetime` | Renamed |
| `passenger_count` | `passenger_count` | Kept as-is |
| `trip_distance` | `trip_distance` | Kept as-is |
| `RatecodeID` | — | Dropped (not used in analytics) |
| `PULocationID` | `pickup_location_id` | Renamed |
| `DOLocationID` | `dropoff_location_id` | Renamed |
| `payment_type` | `payment_type` | Kept as-is |
| `fare_amount` | `fare_amount` | Kept as-is |
| `extra` | — | Dropped |
| `mta_tax` | — | Dropped |
| `tip_amount` | `tip_amount` | Kept as-is |
| `tolls_amount` | `tolls_amount` | Kept as-is |
| `improvement_surcharge` | — | Dropped |
| `total_amount` | `total_amount` | Kept as-is |
| `congestion_surcharge` | — | Dropped |
| `Airport_fee` | — | Dropped |
| — | `duration_minutes` | Derived |
| — | `speed_mph` | Derived |
| — | `hour_of_day` | Derived |
| — | `day_of_week` | Derived |
| — | `is_weekend` | Derived |
| — | `trip_hash` | Derived (MD5) |

## Partitioning Strategy

- **`trips`** table is partitioned by RANGE on `pickup_datetime` (monthly).
- Default partition: `trips_2024_01` covering January 2024.
- Additional partitions can be added for other months:
  ```sql
  CREATE TABLE trips_YYYY_MM PARTITION OF trips
      FOR VALUES FROM ('YYYY-MM-01') TO ('YYYY-MM-01' + INTERVAL '1 month');
  ```
- All unique indexes on partitioned tables must include the partition key (`pickup_datetime`).

## Storage

- **PostGIS**: primary store for all tables (reference, fact, gold, ML outputs).
- **Parquet**: raw source files preserved in `data/raw/` as Bronze layer.
- **No Parquet-based Silver/Gold layers** — the current implementation uses PostGIS exclusively for all layers beyond raw ingestion.
