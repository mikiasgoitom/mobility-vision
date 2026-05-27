# Architecture Overview

## Goal

Analyze urban mobility patterns over time using historical and simulated traffic data. The architecture should support reproducible batch analysis on a laptop and optional scale-out validation in the cloud.

This architecture is redefined for Uber-scale style workloads by using publicly available large trip data (NYC TLC) as the historical backbone and SUMO-generated synthetic scenarios for controlled experiments.

## Design Principles

- Local-first execution on the development machine.
- One canonical data schema for historical and simulated sources.
- Minimal always-on services to avoid memory pressure.
- Optional cloud components for demos, not core execution.
- Clear separation of ingestion, processing, storage, analysis, and reporting.

## High-Level Flow

```mermaid
flowchart LR
  A[Historical Data] --> B[Ingestion Layer]
  C[Simulated Traffic] --> B
  B --> D[Parquet / Arrow]
  D --> E[DuckDB]
  D --> F[PostGIS]
  E --> G[Temporal Analytics]
  F --> G
  G --> H[Reports / Dashboard]
  G --> I[Optional Cloud Validation]
```

## Reference Architecture (Medallion Pattern)

The platform follows a Bronze → Silver → Gold medallion pattern so you can scale from local reproducible runs to cloud-backed validation runs.

- Bronze (Raw landing): monthly Parquet files (TLC), OSM extracts, SUMO CSV/trace outputs.
- Silver (Standardized): typed, cleansed, validated Parquet partitioned by year/month.
- Gold (Mart): aggregated, denormalized datasets for analytics (hourly patterns, OD matrices, congestion indices, forecasts, anomalies).

Consumers:

- Local analytics: DuckDB (fast local SQL) and Python analysis notebooks.
- Spatial analytics: PostGIS for zone polygons, centroids, and spatial joins.
- Optional scale validation: Spark jobs executed remotely using the same Silver data.

### Why This Redefinition

- It preserves a true big-data narrative while staying executable on an 8 GB laptop.
- It supports both thesis reproducibility (local) and scale validation (optional cloud).
- It allows direct comparison between historical and simulated traffic patterns.

## Core Layers

### Ingestion

Convert CSV, JSON, or simulation output into a normalized event format. Keep ingestion batch-oriented by default so the project remains light on memory.

Implementation notes:

- Scan `data/raw/` for monthly partitions; ingest one month as default for local runs.
- Validate schema using PyArrow/fastparquet and cast to canonical types during Silver writes.
- Persist Bronze files unchanged and write Silver partitioned Parquet for downstream jobs.

### Storage

Use Parquet as the interchange and archive format. Use DuckDB for fast local analytics and PostGIS for spatial queries.

Organize storage into Bronze, Silver, and Gold layers (on local disk `./data/` mounted into services):

- `data/raw/bronze/` — original Parquet and source files.
- `data/processed/silver/` — cleaned Parquet partitioned by `year`/`month`.
- `data/processed/gold/` — analytics marts and materialized query outputs (Parquet/JSON) and database tables.

### Processing

Perform time-window aggregation, corridor-level metrics, anomaly detection, and historical-vs-simulated comparisons.
Processing modes:

- Local mode: use DuckDB + Pandas + LightGBM for development and small runs.
- Spark mode: lightweight Spark configuration (constrained to 1.2GB driver/executor) for larger validation runs (use cloud VM for memory headroom).
  Processing should be split into two modes:

- Local mode: DuckDB and Python/Go jobs for full reproducibility.
- Scale mode: optional Spark or Flink execution for selected heavy queries only.

### Presentation

Generate tables, charts, and map-based summaries for thesis defense or report export.

## Deployment Model

- Local laptop: development, data preparation, analysis, and report generation.
- Free cloud: short validation runs, optional distributed comparison, or alternate deployment proof.

Deployment notes:

- Development target: single machine using Docker Compose with memory budget ≤ 6GB for containers.
- Cloud validation: use Oracle Cloud Always Free or Google Cloud trial (single VM) to demonstrate Spark-backed scale jobs if required by supervisor.

## Data Volume & Sampling Strategy

- Start with one month of TLC data for rapid iteration.
- Maintain a sampled subset (`data/processed/sample/`) for UI demos and local EDA.
- Keep full month(s) in Bronze for final runs and reproducibility.

## Data Volume Strategy

- Use date partitioning (`year`, `month`, `day`) to reduce memory usage.
- Push down filters early (time windows, zones, provider type).
- Materialize intermediate Silver partitions to avoid repeated raw parsing.
- Keep a sampled subset for rapid iteration and a full dataset path for final evidence.
