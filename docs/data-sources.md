# Data Sources

## Objective

Use real, large-scale urban mobility data with simulation augmentation so the thesis demonstrates both practical analytics and big-data engineering discipline.

## Primary Historical Dataset

### NYC TLC Trip Record Data

- Official monthly trip records in Parquet format.
- Includes Yellow, Green, FHV, and HVFHV categories.
- Suitable proxy for ride-hailing scale analysis where direct Uber private data is unavailable.
- Includes fields for pickup/dropoff time, zone IDs, trip distance, fare components, and other operational dimensions.

Notes:

Primary download targets (example month):

```
https://d37ci6vzurychx.cloudfront.net/trip-data/yellow_tripdata_2024-01.parquet
https://d37ci6vzurychx.cloudfront.net/misc/taxi_zone_lookup.csv
https://d37ci6vzurychx.cloudfront.net/misc/taxi_zones.zip
```

Notes:

- Use one month for local runs; optionally increase to multiple months for final validation.
- The AWS Registry of Open Data provides an easy S3 mirror for programmatic access.

## Ride-Hailing Context

The former Uber Movement public portal is no longer reliably available. For a stable thesis workflow, use TLC HVFHV and related public records as the primary ride-hailing proxy.

## Network and Geospatial Context

### Taxi Zone Lookup and Shapefiles

- Use official zone mapping tables for zone-based aggregation and choropleth visualizations.

### OpenStreetMap Extracts

- Use city or regional extracts (for example via Geofabrik) rather than full planet dumps.
- Enrich trip analysis with road classes, topology, and route context.

## Simulation: SUMO

- Use SUMO to generate controlled traffic scenarios (rush hour, incident, closure, demand surge).
- Export SUMO traces (FCD) and convert to the canonical schema for Silver ingestion.

## Quick prototyping datasets

- Kaggle mirrors of TLC and Uber-style datasets for smaller, precleaned samples.
- City open data portals for events, weather, and road closures to enrich anomaly detection.

## Simulated Dataset

### SUMO Outputs

- Generate controlled scenarios (rush hour, incidents, weather proxies, route closures).
- Export synthetic trajectories and aggregate them to the canonical schema.
- Use simulation outputs to compare observed vs expected mobility dynamics.

## Optional Supplementary Sources

- Kaggle mirrors of TLC/Uber-like data for quick prototyping.
- City open-data portals for weather, events, and road closures.

## Dataset Readiness Checklist

- Licensing and attribution confirmed.
- Schema dictionary attached per source.
- Partitioning strategy defined.
- Data quality checks implemented.
- Historical and simulated sources mapped to one canonical schema.
