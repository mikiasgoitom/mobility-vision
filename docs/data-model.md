# Data Model

## Canonical Mobility Event

All sources should normalize into one event-based schema.

Suggested fields:

- `event_id`
- `source_type` (`historical` or `simulated`)
- `vehicle_id` or `trip_id`
- `timestamp`
- `latitude`
- `longitude`
- `road_segment_id`
- `speed`
- `heading`
- `travel_time`
- `delay`
- `occupancy` if available

Recommended additional fields for scale analytics:

- `pickup_zone_id`
- `dropoff_zone_id`
- `provider_class` (taxi, fhv, hvfhv, simulated)
- `fare_amount` and `total_amount` where available
- `partition_year`, `partition_month`

## Source Types

### Historical Data

Imported from CSV, logs, open mobility datasets, or city traffic exports.

For NYC TLC-style data, map source fields into canonical names and keep original fields in a source payload column when needed for traceability.

### Simulated Data

Generated from a traffic simulator or scenario engine and mapped into the same schema.

For SUMO outputs, map simulated entities and timestamps to `trip_id`, `timestamp`, location fields, and derived speed/travel-time metrics.

## Source-to-Canonical Mapping

- TLC pickup datetime -> `timestamp`
- TLC pickup/dropoff location IDs -> `pickup_zone_id`, `dropoff_zone_id`
- TLC trip distance -> distance metric used for speed and anomaly rules
- SUMO vehicle trajectory events -> `trip_id`, `latitude`, `longitude`, `speed`
- OSM/zone lookup enrichments -> `road_segment_id` and geospatial attributes

## Analytical Views

- Trip-level facts
- Time-window aggregates
- Corridor-level metrics
- Spatial density grids
- Historical-vs-simulated comparison sets

## Storage Format

- Raw landing zone: original files unchanged
- Normalized zone: Parquet tables
- Query layer: DuckDB and PostGIS views

## Table-backed materialization

The platform writes Gold-level marts into PostGIS-backed tables described in `db/init.sql`. For scale runs, the analytics service can also write JSON/Parquet marts into `data/processed/gold/` for API consumption.

## Partitioning and Scale

## Partitioning and Scale

- Partition normalized Parquet by `partition_year` and `partition_month`.
- For heavy periods, optionally subpartition by pickup zone cluster.
- Keep both sampled and full partitions for iterative development vs final benchmarking.

## Practical tips

- Keep Bronze unchanged for provenance; never overwrite raw files.
- Use Silver for typed transformations and to enforce the canonical schema.
- Materialize only required Gold marts to avoid storage bloat on the laptop.
