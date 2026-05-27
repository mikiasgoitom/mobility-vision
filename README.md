# Urban Mobility Analytics Platform

Project: Urban Mobility Analytics Platform: Temporal, Geospatial, Predictive, and Anomaly-Based Transportation Intelligence Using Historical NYC Taxi Trip Data

This repository implements a reproducible, single-machine analytics platform optimized for an 8GB RAM development laptop. It is intended for an academic master's thesis: production-quality analytics with clear evidence of scale via optional cloud validation.

---

## Quick Overview

- Ingest monthly NYC TLC Parquet into a Bronze landing zone.
- Clean, normalize and write Silver partitioned Parquet.
- Run analytics jobs (temporal, geospatial, congestion, forecasting, anomalies) to produce Gold marts stored in PostGIS and Parquet.
- Expose results via a FastAPI backend and a React frontend dashboard.

## Prerequisites

- Docker Desktop (with WSL2 on Windows)
- At least 8 GB RAM on host (Docker memory budget ≤ 6GB)
- Git, curl, unzip
- Optional: NVIDIA drivers for GPU-accelerated ML (RTX 3050)

## Dataset (example month)

Download these three files into `data/raw/`:

```bash
mkdir -p data/raw
curl -L -o data/raw/yellow_tripdata_2024-01.parquet \
  https://d37ci6vzurychx.cloudfront.net/trip-data/yellow_tripdata_2024-01.parquet
curl -L -o data/raw/taxi_zone_lookup.csv \
  https://d37ci6vzurychx.cloudfront.net/misc/taxi_zone_lookup.csv
curl -L -o data/raw/taxi_zones.zip \
  https://d37ci6vzurychx.cloudfront.net/misc/taxi_zones.zip
cd data/raw && unzip taxi_zones.zip && cd ../../
```

Start with one month to keep local memory usage manageable.

## Docker Compose (summary)

- Network: `mobility_net` (bridge)
- Services and memory limits:
  - `postgres-service` — `postgis/postgis:15-3.3` — 5432 — 2GB — restart: unless-stopped
  - `ingestion-service` — Python 3.11-slim — 512MB — on-failure
  - `analytics-service` — Python 3.11 (+ constrained Spark) — 2GB — on-failure
  - `api-service` — Python 3.11-slim — 8000 — 512MB — unless-stopped
  - `frontend-service` — Node 20-alpine — 3000 — 512MB — unless-stopped

Mounts:

- `./data` → mounted into ingestion and analytics containers for access to raw/processed files.

Env file: see `.env` (DB credentials, Spark limits, API host)

## Database Schema

The PostGIS schema is defined in `db/init.sql`. Core tables include `taxi_zones`, `trips` (monthly partitions), `temporal_hourly_patterns`, `temporal_daily_trends`, `congestion_index`, `od_matrix`, `zone_clusters`, `demand_forecast`, and `anomalies`.

## Execution Order (exact commands)

```bash
cd urban-mobility

# 1. Download data
# (see dataset commands above)

# 2. Start Postgres
docker compose up postgres-service -d
docker compose ps

# 3. Ingest zones + trips
docker compose run --rm ingestion-service python main.py --zones-only
docker compose run --rm ingestion-service python main.py --trips-only

# 4. Run analytics jobs
docker compose run --rm analytics-service python jobs/run_temporal_jobs.py
docker compose run --rm analytics-service python jobs/run_geospatial_jobs.py
docker compose run --rm analytics-service python jobs/run_forecasting_jobs.py
docker compose run --rm analytics-service python jobs/run_anomaly_jobs.py

# 5. Start API and frontend
docker compose up -d api-service frontend-service

# 6. Health checks
curl http://localhost:8000/api/health
curl http://localhost:8000/api/temporal/hourly-patterns

# 7. Open dashboard
# http://localhost:3000
```

## Development Notes

- Use sample partitions for fast iteration: `data/processed/sample/`.
- Keep heavy Spark validation runs on a cloud VM (Oracle Cloud Always Free recommended) if you need to process multiple months.

## Troubleshooting

- OOM: lower Docker memory or run jobs on smaller samples.
- PostGIS errors: ensure extension installed and `db/init.sql` applied.
- Spark failures: verify `SPARK_DRIVER_MEMORY` / `SPARK_EXECUTOR_MEMORY` in `.env` and keep them ≤ 1200m.

## Thesis Context

This platform demonstrates:

- Temporal intelligence: hourly and daily pattern discovery, rolling averages.
- Geospatial analysis: heatmaps, OD matrices, zone-level congestion metrics.
- Predictive modeling: LightGBM forecasting of demand at zone-hour granularity.
- Anomaly detection: fare, surge, speed and congestion anomalies using isolation forest and statistical rules.

---

For full API, schema definitions, and service docs see the `docs/` folder.
