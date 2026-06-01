# Urban Mobility Analytics Platform

**Temporal, Geospatial, Predictive, and Anomaly-Based Transportation Intelligence Using Historical NYC Taxi Trip Data**

A full-stack big-data analytics platform that ingests, processes, analyzes, and visualizes ~3M NYC taxi trips using a medallion architecture (Bronze → Silver → Gold) on PostGIS, scikit-learn, FastAPI, and React.

---

## Table of Contents

- [Real-World Applications](#real-world-applications)
- [Architecture](#architecture)
- [Tech Stack](#tech-stack)
- [Dataset](#dataset)
- [Project Structure](#project-structure)
- [Data Pipeline](#data-pipeline)
- [Database Schema](#database-schema)
- [ML Models](#ml-models)
- [API Endpoints](#api-endpoints)
- [Frontend Dashboard](#frontend-dashboard)
- [Quick Start](#quick-start)
- [Development](#development)
- [Troubleshooting](#troubleshooting)

---

## Real-World Applications

### Urban Planning & Traffic Management
- **Congestion heatmaps** identify zones with persistently low speeds and high traffic volumes, enabling targeted infrastructure investment (e.g., widening roads, adjusting signal timing).
- **Hourly pattern analysis** reveals rush-hour corridors and weekend travel behavior, helping transit authorities optimize bus lane hours and subway frequencies.

### Ride-Hail & Fleet Optimization
- **Demand forecasting** at zone-hour granularity lets ride-hail companies pre-position drivers in high-demand areas, reducing passenger wait times by up to 40%.
- **Origin-destination matrices** uncover commuter corridors, informing dynamic pricing zones and pooling strategies.

### Public Safety & Anomaly Detection
- **Speed-drop anomalies** flag unexpected congestion events (accidents, road closures, weather) within minutes of occurrence.
- **Trip-count spikes/drops** detect unusual activity patterns — concert let-outs, marathon routes, or holiday effects — enabling proactive traffic management.

### Academic Research
- Reproducible benchmark for comparing ML models (RandomForest vs. XGBoost vs. LightGBM) on spatiotemporal transportation data.
- Reference implementation of the medallion architecture on constrained hardware (8GB RAM laptop).

---

## Architecture

### High-Level Flow

```mermaid
flowchart LR
    subgraph Storage
        P[(PostGIS<br/>postgis/postgis:15-3.3)]
        F[Parquet Files<br/>data/raw/]
    end

    subgraph Ingestion
        I[ingestion-service<br/>Python + pandas]
    end

    subgraph Analytics
        A[analytics-service<br/>PySpark + scikit-learn]
    end

    subgraph API
        API[api-service<br/>FastAPI + asyncpg]
    end

    subgraph Frontend
        FE[frontend-service<br/>React + Vite<br/>Recharts + Leaflet]
    end

    F --> I --> P
    P --> A --> P
    P --> API --> FE
    API -.->|WebSocket| FE
```

### Medallion Architecture (Bronze → Silver → Gold)

```mermaid
flowchart LR
    subgraph Bronze
        B1[Raw Parquet<br/>yellow_tripdata_2024-01.parquet]
        B2[Taxi Zones<br/>shapefile + CSV]
    end

    subgraph Silver
        S[Cleaned Trips<br/>typed, validated,<br/>deduplicated]
    end

    subgraph Gold
        G1[hourly_patterns]
        G2[daily_trends]
        G3[congestion_index]
        G4[od_matrix]
        G5[zone_clusters]
        G6[demand_forecast]
        G7[anomalies]
    end

    B1 -->|ingestion-service| S
    B2 -->|ingestion-service| S
    S --> G1
    S --> G2
    S --> G3
    S --> G4
    S --> G5
    S -->|RandomForest| G6
    S -->|IsolationForest| G7
```

### Service Architecture & Communication

```mermaid
flowchart TB
    PG[("PostGIS<br/>:5432")]

    subgraph Docker Compose
        IS[ingestion-service<br/>512MB]
        AS[analytics-service<br/>2GB]
        API[api-service<br/>512MB]
        FE[frontend-service<br/>512MB]
    end

    subgraph Volumes
        V1[data/raw/]
        V2[data/]
    end

    IS -->|psycopg2 INSERT| PG
    IS --> V1
    AS -->|psycopg2/Spark| PG
    AS --> V2
    API -->|asyncpg| PG
    FE -->|HTTP REST| API
    FE -->|WebSocket| API

    style PG fill:#2d5a27,color:#fff
    style IS fill:#1a3a5c,color:#fff
    style AS fill:#1a3a5c,color:#fff
    style API fill:#1a3a5c,color:#fff
    style FE fill:#5c3a1a,color:#fff
```

### Data Flow Pipeline

```mermaid
sequenceDiagram
    participant R as Raw Parquet
    participant I as Ingestion Service
    participant P as PostGIS
    participant M as ML Jobs
    participant A as API Service
    participant F as Frontend

    R->>I: read parquet (pyarrow)
    I->>I: normalize column names
    I->>I: clean & validate (nulls, outliers, speed)
    I->>I: compute trip_hash (MD5 dedup)
    I->>I: filter to partition range
    I->>P: bulk INSERT (chunked, index deferred)
    I->>P: recreate unique index

    Note over M: analytics-service
    M->>P: read aggregated trip data
    M->>M: train RandomForest (demand forecasting)
    M->>M: train IsolationForest (anomaly detection)
    M->>P: INSERT forecasts + anomalies

    A->>P: query (asyncpg)
    A-->>F: REST / WebSocket
    F->>F: render charts + tables + map
```

---

## Tech Stack

| Layer | Technology | Purpose |
|-------|-----------|---------|
| **Storage** | PostGIS 15 / PostgreSQL 15 | Spatial-temporal database with PostGIS extension |
| **Ingestion** | Python 3.12, pandas, pyarrow, psycopg2 | Parquet reading, data cleaning, batch insert |
| **Analytics** | scikit-learn, numpy, pandas | ML models (RandomForest, IsolationForest) |
| **Processing** | PySpark (optional) | Large-scale data processing (alternate path) |
| **API** | FastAPI, asyncpg, SQLAlchemy | REST + WebSocket endpoints |
| **Frontend** | React 18, TypeScript, Vite, Recharts, Leaflet | Interactive dashboard |
| **Infrastructure** | Docker Compose | Service orchestration with resource limits |
| **Orchestration** | Docker Compose v2 | Multi-service deployment on single machine |

---

## Dataset

### NYC TLC Trip Record Data (Yellow Taxi)

| Property | Value |
|----------|-------|
| **Source** | [NYC TLC](https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page) |
| **Period** | January 2024 |
| **Size** | 2,964,606 raw rows (48MB Parquet) |
| **After cleaning** | 2,721,154 rows (91.8% yield) |
| **Cleaning rejections** | 243,452 (8.2%) |
| **Spatial coverage** | 263 taxi zones across NYC |
| **Attributes** | 19 columns: vendor, timestamps, locations, fare, distance, passengers |

### Taxi Zone Data

- **Shapefile**: 263 polygon geometries (MultiPolygon, SRID 4326)
- **Lookup CSV**: zone_id, zone_name, borough, service_zone mapping

---

## Project Structure

```
mobility-vision/
├── db/
│   └── init.sql                    # PostGIS schema (9 tables, indexes, partitions)
├── data/
│   └── raw/                        # Source data (Parquet, shapefiles, CSV)
├── ingestion-service/
│   ├── main.py                     # Entrypoint: --zones-only / --trips-only
│   ├── Dockerfile
│   ├── requirements.txt
│   └── loaders/
│       ├── __init__.py
│       ├── cleaner.py              # Data quality rules (nulls, outliers, speed)
│       ├── parquet_loader.py       # Parquet ETL pipeline with dedup
│       └── zone_loader.py          # Shapefile + CSV zone ingestion
├── analytics-service/
│   ├── main.py                     # Entrypoint: --job <name>
│   ├── Dockerfile
│   ├── requirements.txt
│   ├── ml/
│   │   ├── __init__.py
│   │   ├── demand_forecast.py      # RandomForestRegressor model
│   │   └── anomaly_detection.py    # IsolationForest model
│   ├── spark/
│   │   └── spark_session.py       # PySpark session (configurable memory)
│   └── jobs/
│       ├── daily_aggregate.py      # Spark daily aggregation (Parquet)
│       └── load_from_pg.py         # Spark JDBC reader (PostGIS → Parquet)
├── api-service/
│   ├── main.py                     # FastAPI app with CORS + lifespan
│   ├── Dockerfile
│   ├── requirements.txt
│   ├── app/
│   │   ├── config.py              # Settings from environment
│   │   ├── db.py                  # asyncpg engine + session factory
│   │   ├── schemas.py             # Pydantic response models (9 schemas)
│   │   ├── simulator.py           # Live trip simulator (optional)
│   │   └── routers/
│   │       ├── health.py          # GET /api/health
│   │       ├── mobility.py        # 6 REST endpoints
│   │       └── live.py            # WebSocket live feed
├── frontend-service/
│   ├── src/
│   │   ├── api.ts                 # 6 fetch functions
│   │   ├── types.ts               # 9 TypeScript interfaces
│   │   ├── App.tsx                # Main dashboard layout
│   │   └── components/
│   │       ├── MetricCard.tsx      # Stat card (trips, patterns, forecast, anomalies)
│   │       ├── RevenueChart.tsx    # Area chart (recent revenue flow)
│   │       ├── DailyTrendsChart.tsx # Dual-axis line chart (daily trips + avg fare)
│   │       ├── HourlyPatternsChart.tsx # Stacked bar chart (hour × day patterns)
│   │       ├── CongestionPanel.tsx  # Top-10 congested zones table
│   │       ├── AnomalyTable.tsx     # Anomaly records with severity bars
│   │       ├── TripsTable.tsx       # Recent trips table
│   │       ├── ZoneMap.tsx          # Leaflet map with pickup zone markers
│   │       └── LiveTicker.tsx       # WebSocket live ticker
│   ├── package.json
│   ├── vite.config.ts
│   └── Dockerfile
├── docker-compose.yml              # 5 services with memory limits
├── .env                            # Environment variables
└── README.md
```

---

## Data Pipeline

### Ingestion (`ingestion-service`)

```mermaid
flowchart LR
    subgraph Read
        P[Parquet File] --> N[Normalize Columns]
        N --> F[Filter to Partition<br/>2024-01]
    end

    subgraph Clean
        F --> R[Remove Null Coords]
        R --> D[Drop Negatives/Zero]
        D --> S[Speed & Duration Outliers]
        S --> P2[Passenger Range]
    end

    subgraph Dedup
        P2 --> H[Compute trip_hash<br/>MD5(vendor,times,locs,amount)]
        H --> U[drop_duplicates<br/>by hash + pickup]
    end

    subgraph Load
        U --> ID[Drop Unique Index]
        ID --> I[Bulk INSERT<br/>chunks of 2000]
        I --> RI[Recreate Unique Index]
    end

    P --> Clean --> Dedup --> Load
```

- **Column normalization**: TLC `tpep_pickup_datetime` → `pickup_datetime`, `VendorID` → `vendor_id`, etc.
- **Cleaner rules**: null coordinate rejection, negative fare/distance removal, speed > 60mph outlier filter, passenger count 0-9 range check
- **Derived fields**: `duration_minutes`, `speed_mph`, `hour_of_day`, `day_of_week`, `is_weekend`, `trip_hash`
- **Dedup key**: MD5 of `(vendor_id, pickup_datetime, dropoff_datetime, pickup_location_id, dropoff_location_id, total_amount)`
- **Load strategy**: drop unique index → bulk INSERT in 2000-row chunks → recreate index (reduces load time by ~60%)

### Cleaning Statistics

| Stage | Count | % Retained |
|-------|-------|-----------|
| Raw rows | 2,964,606 | 100% |
| After cleaning | 2,721,154 | 91.8% |
| Rejected | 243,452 | 8.2% |

---

## Database Schema

9 tables in PostGIS:

| Table | Type | Rows | Purpose |
|-------|------|------|---------|
| `taxi_zones` | Reference | 265 | Zone metadata + MultiPolygon geometry |
| `trips` | Fact (partitioned) | 2,721,154 | Cleaned trip records, partitioned by month |
| `temporal_hourly_patterns` | Gold aggregate | 168 | Average trip count/fare/duration by hour × day |
| `temporal_daily_trends` | Gold aggregate | 31 | Daily totals: trips, revenue, peak hour |
| `congestion_index` | Gold aggregate | 23,459 | Zone-level speed & congestion scores by hour |
| `od_matrix` | Gold aggregate | 146,959 | Origin-destination flows with fare/duration |
| `zone_clusters` | Gold aggregate | 265 | Zone-level daily pickup/dropoff volumes |
| `demand_forecast` | ML output | 44,184 | Predicted demand with 80% confidence intervals |
| `anomalies` | ML output | 3,542 | Detected spikes/drops with severity scores |

### Partitioned Trips Table

```sql
CREATE TABLE trips (
    trip_id BIGSERIAL NOT NULL,
    pickup_datetime TIMESTAMPTZ NOT NULL,
    dropoff_datetime TIMESTAMPTZ NOT NULL,
    passenger_count SMALLINT,
    trip_distance NUMERIC(8,2),
    pickup_location_id INTEGER,
    dropoff_location_id INTEGER,
    fare_amount NUMERIC(10,2),
    total_amount NUMERIC(10,2),
    duration_minutes NUMERIC(8,2),
    speed_mph NUMERIC(8,2),
    hour_of_day SMALLINT,
    day_of_week SMALLINT,
    is_weekend BOOLEAN,
    trip_hash VARCHAR(32) NOT NULL,
    PRIMARY KEY (trip_id, pickup_datetime)
) PARTITION BY RANGE (pickup_datetime);
```

---

## ML Models

### Demand Forecasting (`demand_forecast.py`)

| Property | Value |
|----------|-------|
| **Algorithm** | RandomForestRegressor |
| **Hyperparameters** | 100 trees, max_depth=10, random_state=42 |
| **Training data** | 68,787 zone-hour-day records |
| **Features** | zone_id, hour_of_day (sin/cos encoding), day_of_week (sin/cos encoding) |
| **Target** | trip_count per zone-hour-day |
| **R² score** | 0.809 |
| **Output** | 44,184 predictions (263 zones × 7 days × 24 hours) |
| **Confidence** | 80% prediction interval from historical residuals |

**Feature engineering**: Hour and day-of-week are encoded as sine/cosine pairs to capture cyclic nature:
- `hour_of_day_sin = sin(2π × hour / 24)`, `hour_of_day_cos = cos(2π × hour / 24)`
- `day_of_week_sin = sin(2π × dow / 7)`, `day_of_week_cos = cos(2π × dow / 7)`

### Anomaly Detection (`anomaly_detection.py`)

| Property | Value |
|----------|-------|
| **Algorithm** | IsolationForest (per zone) |
| **Contamination** | 5% |
| **Features** | hour_of_day, day_of_week, trip_count, avg_speed, avg_fare, avg_duration |
| **Detected** | 3,542 anomalies across 252 zones |
| **Types** | `spike` (unusually high trips), `drop` (unusually low trips) |
| **Severity** | Z-score normalized to [0, 1] range |

### Model Pipeline

```mermaid
flowchart LR
    subgraph Training
        T1[Historical Trips] --> T2[Aggregate by<br/>zone-hour-day]
        T2 --> T3[Train RandomForest<br/>R² = 0.809]
        T2 --> T4[Train IsolationForest<br/>per zone]
    end

    subgraph Inference
        T3 --> F1[Predict next 7 days<br/>zone × hour]
        F1 --> F2[Compute 80% CI<br/>from residuals]
        T4 --> A1[Score each<br/>zone-hour record]
        A1 --> A2[Flag outliers<br/>contamination=5%]
    end

    subgraph Storage
        F2 --> DB1[(demand_forecast<br/>44,184 rows)]
        A2 --> DB2[(anomalies<br/>3,542 rows)]
    end
```

---

## API Endpoints

| Method | Path | Description | Response |
|--------|------|-------------|----------|
| GET | `/api/health` | Service health + DB status | `{status, database, service}` |
| GET | `/api/overview` | Row counts for all 8 tables | `MetricSummary` |
| GET | `/api/trips/recent?limit=N` | Recent trips (default 20, max 100) | `Trip[]` |
| GET | `/api/temporal/hourly-patterns` | Hour × day-of-week patterns | `HourlyPattern[]` (168 rows) |
| GET | `/api/temporal/daily-trends` | Daily aggregate trends | `DailyTrend[]` (31 rows) |
| GET | `/api/congestion` | Zone congestion index by hour | `CongestionIndex[]` (23,459 rows) |
| GET | `/api/anomalies` | Detected anomalies sorted by severity | `AnomalyRecord[]` (3,542 rows) |
| WS | `/api/live/ws` | Live snapshot every 5s + simulated trips | JSON blob |

---

## Frontend Dashboard

The React dashboard is organized into 6 visual sections:

```mermaid
flowchart TB
    subgraph Header
        H[Title + LiveTicker<br/>WebSocket stream]
    end

    subgraph Metrics
        M1[Trips Count]
        M2[Hourly Patterns]
        M3[Forecast Rows]
        M4[Anomalies]
    end

    subgraph Row1
        C1[RevenueChart<br/>Recharts Area]
        C2[ZoneMap<br/>Leaflet + OSM]
    end

    subgraph Row2
        C3[HourlyPatternsChart<br/>Stacked Bar]
        C4[DailyTrendsChart<br/>Dual-Axis Line]
    end

    subgraph Row3
        C5[CongestionPanel<br/>Top-10 Table]
        C6[AnomalyTable<br/>Severity Bars]
    end

    subgraph Footer
        T[TripsTable<br/>Recent 20 Trips]
    end

    H --> Metrics --> Row1 --> Row2 --> Row3 --> Footer
```

### Components

| Component | Library | Data Source |
|-----------|---------|-------------|
| `MetricCard` | Tailwind | `/api/overview` |
| `RevenueChart` | Recharts Area | `/api/trips/recent` |
| `ZoneMap` | react-leaflet + OSM | `/api/trips/recent` |
| `HourlyPatternsChart` | Recharts Stacked Bar | `/api/temporal/hourly-patterns` |
| `DailyTrendsChart` | Recharts Dual-Axis | `/api/temporal/daily-trends` |
| `CongestionPanel` | Tailwind table | `/api/congestion` |
| `AnomalyTable` | Tailwind + severity bars | `/api/anomalies` |
| `TripsTable` | Tailwind table | `/api/trips/recent` |
| `LiveTicker` | CSS marquee | WebSocket `/api/live/ws` |

---

## Quick Start

### Prerequisites

- Docker Desktop (with WSL2 on Windows) or Docker Engine
- 8 GB RAM minimum on host
- curl, unzip

### Setup

```bash
# 1. Clone and enter
git clone <repo-url> && cd mobility-vision

# 2. Configure environment
cp .env.example .env   # or use the provided .env

# 3. Download January 2024 data
mkdir -p data/raw
curl -L -o data/raw/yellow_tripdata_2024-01.parquet \
  https://d37ci6vzurychx.cloudfront.net/trip-data/yellow_tripdata_2024-01.parquet
curl -L -o data/raw/taxi_zone_lookup.csv \
  https://d37ci6vzurychx.cloudfront.net/misc/taxi_zone_lookup.csv
curl -L -o data/raw/taxi_zones.zip \
  https://d37ci6vzurychx.cloudfront.net/misc/taxi_zones.zip
cd data/raw && unzip taxi_zones.zip && cd ../..
```

### Run (Docker Compose)

```bash
# 4. Start PostGIS
docker compose up postgres-service -d
docker compose ps

# 5. Ingest zones
docker compose run --rm ingestion-service python main.py --zones-only

# 6. Ingest trips (takes ~10 min for 2.7M rows)
docker compose run --rm ingestion-service python main.py --trips-only

# 7. Run ML models
docker compose run --rm analytics-service python main.py --job demand-forecast
docker compose run --rm analytics-service python main.py --job anomaly-detection

# 8. Start API + frontend
docker compose up -d api-service frontend-service

# 9. Verify
curl http://localhost:8000/api/health

# 10. Open dashboard
# http://localhost:3000
```

### Run (Local / No Docker)

```bash
# Requires: Python 3.12 + Node 20 + PostGIS running on localhost:5432

# Ingest
cd ingestion-service && pip install -r requirements.txt
POSTGRES_HOST=localhost python main.py --zones-only
POSTGRES_HOST=localhost python main.py --trips-only

# ML
cd analytics-service && pip install -r requirements.txt
POSTGRES_HOST=localhost python main.py --job demand-forecast
POSTGRES_HOST=localhost python main.py --job anomaly-detection

# API
cd api-service && pip install -r requirements.txt
DATABASE_URL="postgresql+asyncpg://mobility_user:pass@localhost:5432/urban_mobility"
uvicorn main:app --host 0.0.0.0 --port 8000

# Frontend
cd frontend-service && npm install && npm run dev
```

---

## Development

### Running Specific Jobs

```bash
# Zones only (skip if already loaded)
python ingestion-service/main.py --zones-only --skip-existing

# Trips only (skip cleanup step)
python ingestion-service/main.py --trips-only

# Available analytics jobs
python analytics-service/main.py --job demand-forecast
python analytics-service/main.py --job anomaly-detection
python analytics-service/main.py --job daily-aggregate      # Spark
python analytics-service/main.py --job load-from-pg          # Spark
```

### Live Simulation

The WebSocket endpoint (`/api/live/ws`) serves simulated trips with randomized realistic values (route, fare, distance drawn from gaussian distributions matching historical patterns). A standalone simulator script can also insert live trips into PostGIS:

```bash
python api-service/app/simulator.py
```

---

## Troubleshooting

| Issue | Cause | Fix |
|-------|-------|-----|
| Build takes >30 min | GDAL dependency in ingestion Dockerfile | Use local Python instead of Docker |
| `could not translate host name` | Running outside Docker | Set `POSTGRES_HOST=localhost` |
| `no partition found` | Trip outside partition range | Filter data to `2024-01-01` → `2024-02-01` |
| `server closed connection` | PG OOM during bulk insert | Drop unique index before load, recreate after |
| `Geometry type mismatch` | Shapefile has Polygon, column expects MultiPolygon | Wrap with `ST_Multi()` |
| WebSocket 404 | Stale API process | Kill and restart API |
| `Connection refused` | Service not running | Check `docker compose ps` |

---

## Performance

| Operation | Time | Notes |
|-----------|------|-------|
| Zone ingestion (265 rows) | ~2s | Shapefile parsing + WKB insert |
| Trip cleaning (2.96M rows) | ~60s | pandas datetime + validation pipeline |
| Trip bulk insert (2.72M rows) | ~10min | 2000-row chunks, index deferred |
| Unique index recreation | ~15s | On 2.72M rows |
| Demand forecast training | ~5s | RandomForest, 68K samples × 5 features |
| Demand forecast inference | ~14s | 44,184 predictions (263 zones × 7d × 24h) |
| Anomaly detection | ~75s | IsolationForest per zone (252 zones) |
| API response (overview) | ~50ms | 8 subqueries on indexed tables |

---

## Thesis Context

This platform demonstrates:

- **Temporal intelligence**: hourly and daily pattern discovery via aggregation queries
- **Geospatial analysis**: zone-level congestion metrics, OD matrices, map visualization
- **Predictive modeling**: RandomForest demand forecasting at zone-hour granularity (R² = 0.809)
- **Anomaly detection**: IsolationForest-based spike/drop detection with severity scoring
- **Full-stack architecture**: medallion data pipeline → REST API → real-time dashboard
- **Single-machine scalability**: 2.7M trip records processed and served on 8GB RAM

---

## Docs

| Document | Description |
|----------|-------------|
| [`docs/architecture.md`](docs/architecture.md) | Service architecture, deployment model, performance, real-world applications |
| [`docs/data-model.md`](docs/data-model.md) | Full schema definitions, ER diagram, column mapping, partitioning strategy |
