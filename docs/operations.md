# Operations Guide

## Local Workflow

1. Prepare historical and simulated input files.
2. Normalize them into the canonical schema.
3. Write Parquet outputs.
4. Load data into DuckDB or PostGIS.
5. Run temporal and spatial analysis queries.
6. Export charts, tables, and maps for the final report.

## Performance Rules

- Keep services off unless needed.
- Prefer batch processing before streaming.
- Avoid running Spark or Flink locally on the 8 GB laptop.
- Use free cloud resources only for short validation windows.

## Validation Checklist

- Historical and simulated data map to the same schema.
- Temporal metrics can be reproduced from a clean run.
- Spatial queries return stable results.
- The pipeline finishes without memory swapping on the laptop.

## Deliverables

- Architecture documentation
- Technology rationale
- Cloud usage decision
- Data schema definition
- Operations and validation notes
