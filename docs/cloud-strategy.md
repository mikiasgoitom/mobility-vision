# Cloud Strategy

## Objective

Use free cloud resources only for short validation and scale demonstration runs. The core reproducible workflow is local-first and must run on the specified laptop.

## Recommended Free-Tier Options

- Oracle Cloud Always Free: best for a small always-on VM to run Spark-backed validation or to host a remote PostGIS instance.
- Google Cloud Free Tier ($300 credit + always-free): useful for one-off experiments and BigQuery-based exploration if desired.
- Azure free account ($200 credit): alternative if you prefer Microsoft tooling.
- AWS Free Tier: useful for short trials and leveraging Registry of Open Data (e.g., NYC TLC on S3) but not recommended for always-on student demos.

## Usage Pattern

- Local Development: run full reproducible pipeline on the laptop for one-month datasets.
- Cloud Validation: push Silver Parquet to cloud storage or copy Bronze/Gold partitions to a cloud VM for Spark runs when you need to show scale evidence.
- Avoid deploying all services permanently to free tiers; use them only to run verification jobs and collect logs/screenshots for your thesis.

## Practical Advice

- Use Oracle Cloud if you need persistent remote VM with few surprises.
- Use Google Cloud for ad-hoc analytics and if you want managed services (but monitor credit usage closely).
- Always set budget alerts and test with small subsets before full runs.
