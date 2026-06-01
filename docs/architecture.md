# Architecture Overview

## Goal

Analyze urban mobility patterns from historical NYC taxi trip data using a medallion architecture (Bronze → Silver → Gold) deployed on a single 8GB RAM machine via Docker Compose. Ingest ~3M trips, compute temporal/geospatial analytics, train ML models (demand forecasting, anomaly detection), and serve via a real-time dashboard.

## Design Principles

- **Local-first**: fully executable on a development laptop with Docker Compose.
- **Medallion pattern**: Bronze (raw Parquet) → Silver (cleaned, validated) → Gold (aggregated, ML outputs).
- **Single canonical schema**: all trip data normalized into one PostGIS table with consistent column naming.
- **Minimal always-on services**: PostGIS + API + frontend; ingestion and analytics run on-demand.
- **Resource-budgeted**: Docker Compose memory limits keep total container usage ≤ 6GB.

## Service Architecture

```mermaid
flowchart TB
    PG[("PostGIS :5432<br/>postgis/postgis:15-3.3<br/>2GB limit")]

    subgraph Docker Compose
        IS[ingestion-service<br/>512MB limit<br/>Python + pandas + pyarrow]
        AS[analytics-service<br/>2GB limit<br/>scikit-learn + PySpark]
        API[api-service<br/>512MB limit<br/>FastAPI + asyncpg + SQLAlchemy]
        FE[frontend-service<br/>512MB limit<br/>React + Vite + Recharts + Leaflet]
    end

    subgraph Volumes
        V1[data/raw/<br/>Bronze layer]
    end

    IS -->|psycopg2 INSERT| PG
    IS --> V1
    AS -->|psycopg2| PG
    API -->|asyncpg| PG
    FE -->|HTTP REST| API
    FE -->|WebSocket| API
```

## Data Flow

```mermaid
sequenceDiagram
    participant R as Bronze (Parquet)
    participant I as Ingestion Service
    participant P as PostGIS (Silver/Gold)
    participant M as ML Jobs
    participant A as API Service
    participant F as Frontend

    R->>I: pyarrow.read_parquet()
    I->>I: normalize TLC column names
    I->>I: clean (nulls, negatives, outliers)
    I->>I: compute trip_hash (MD5 dedup)
    I->>I: filter to partition (2024-01)
    I->>P: bulk INSERT (drop index → load → recreate)

    Note over M: scikit-learn jobs
    M->>P: read aggregated trip counts
    M->>M: train RandomForest (demand forecast)
    M->>M: train IsolationForest (anomaly detection)
    M->>P: INSERT 44K forecasts + 3.5K anomalies

    A->>P: async queries (7 REST endpoints)
    A-->>F: JSON responses
    A-->>F: WebSocket (simulated live stream, 5s interval)
    F->>F: render with Recharts, Leaflet, Tailwind
```

## Medallion Pattern

### Bronze Layer

- Raw NYC TLC Parquet files in `data/raw/`
- Taxi zone shapefiles and CSV lookups
- Immutable — never modified after download

### Silver Layer

- **`trips` table** (PostGIS, partitioned by month): 2,721,154 cleaned rows
- Column normalization applied (`tpep_pickup_datetime` → `pickup_datetime`, `VendorID` → `vendor_id`)
- Data quality rules enforced:
  - null/zero coordinate rejection
  - negative fare/distance removal
  - speed outliers (>60 mph) filtered
  - passenger count range 0–9
  - duration minimum 1 minute
- Derived fields computed: `duration_minutes`, `speed_mph`, `hour_of_day`, `day_of_week`, `is_weekend`
- `trip_hash` (MD5 of vendor_id, pickup/dropoff times/locations, total_amount) for idempotent re-ingestion

### Gold Layer

| Table | Rows | Description | Population Method |
|-------|------|-------------|-------------------|
| `temporal_hourly_patterns` | 168 | Avg trips/fare/duration by hour × day-of-week | SQL aggregation |
| `temporal_daily_trends` | 31 | Daily totals with peak hour | SQL aggregation |
| `congestion_index` | 23,459 | Zone-level speed + congestion score by hour | SQL aggregation |
| `od_matrix` | 146,959 | Origin–destination flows by hour bucket | SQL aggregation |
| `zone_clusters` | 265 | Zone daily pickup/dropoff volumes | SQL aggregation |
| `demand_forecast` | 44,184 | 7-day predicted demand (80% CI) | RandomForestRegressor |
| `anomalies` | 3,542 | Spike/drop detections with severity | IsolationForest |

## Core Components

### Ingestion Service

- **Language**: Python 3.12
- **Libraries**: pandas, pyarrow (Parquet), psycopg2 (PostgreSQL), geopandas + pyogrio (shapefiles)
- **Entrypoint**: `main.py --zones-only` / `--trips-only`
- **Key logic** (`loaders/`):
  - `cleaner.py`: 6 data quality rules applied sequentially
  - `parquet_loader.py`: chunked INSERT with index drop/recreate for performance
  - `zone_loader.py`: shapefile → WKB → `ST_Multi(ST_GeomFromWKB(...))` → PostGIS

### Analytics Service

- **ML models** (`ml/`):
  - `demand_forecast.py`: RandomForestRegressor (100 trees, depth 10, R²=0.809) with sin/cos cyclic encoding for hour and day-of-week
  - `anomaly_detection.py`: IsolationForest per zone (5% contamination, 6 features) producing spike/drop classifications with z-score severity
- **Spark jobs** (`jobs/`, optional alternate path): `daily_aggregate` and `load-from-pg` for Parquet-based processing

### API Service

- **Framework**: FastAPI with async support
- **Database**: asyncpg via SQLAlchemy async engine
- **Endpoints**: 7 REST routes + 1 WebSocket
- **Live simulation**: WebSocket generates randomized realistic trips (gaussian distributions matched to historical patterns) every 5 seconds

### Frontend Service

- **Framework**: React 18 + TypeScript + Vite
- **Charts**: Recharts (area, bar, line)
- **Map**: react-leaflet + OpenStreetMap tiles
- **Styling**: Tailwind CSS with custom palette (ink, paper, tide, algae, ember)
- **Live updates**: WebSocket feed with CSS marquee ticker
- **Layout**: metric cards → revenue chart + zone map → hourly patterns + daily trends → congestion + anomalies → trips table

## Deployment Model

### Local Development (Docker Compose)

```bash
docker compose up postgres-service -d
docker compose run --rm ingestion-service python main.py --zones-only
docker compose run --rm ingestion-service python main.py --trips-only
docker compose run --rm analytics-service python main.py --job demand-forecast
docker compose run --rm analytics-service python main.py --job anomaly-detection
docker compose up -d api-service frontend-service
```

### Local Development (No Docker)

Requires Python 3.12 + Node 20 + PostGIS on `localhost:5432`. See root `README.md` for commands.

### Resource Budget

| Service | Memory Limit | Restart Policy |
|---------|-------------|----------------|
| postgres-service | 2GB | unless-stopped |
| ingestion-service | 512MB | on-failure |
| analytics-service | 2GB | on-failure |
| api-service | 512MB | unless-stopped |
| frontend-service | 512MB | unless-stopped |
| **Total** | **≤ 6GB** | |

## Performance Characteristics

| Operation | Time | Details |
|-----------|------|---------|
| Zone ingestion | ~2s | 265 shapefile geometries |
| Trip cleaning | ~60s | 2.96M → 2.72M rows |
| Trip bulk insert | ~10min | 2000-row chunks, index deferred |
| Index recreate | ~15s | 2.72M rows |
| Demand forecast | ~20s | train (5s) + predict 44K (14s) |
| Anomaly detection | ~75s | IsolationForest across 252 zones |
| API overview | ~50ms | 8 subqueries |

## Real-World Applications

See root `README.md` for detailed use cases in urban planning, ride-hail optimization, public safety, and academic research.
