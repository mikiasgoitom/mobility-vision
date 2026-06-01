"""Analytics service entrypoint: run Spark jobs and ML tasks.

Usage: python main.py --job <job-name>
"""
from __future__ import annotations

import argparse
import logging
import os

from ml import anomaly_detection, demand_forecast


def setup_logging():
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s - %(message)s")


def parse_args():
    p = argparse.ArgumentParser()
    p.add_argument("--job", required=True, help="Name of job to run")
    return p.parse_args()


def _db_config() -> dict:
    return {
        "host": os.getenv("POSTGRES_HOST", "postgres-service"),
        "port": int(os.getenv("POSTGRES_PORT", "5432")),
        "user": os.getenv("POSTGRES_USER", "mobility_user"),
        "password": os.getenv("POSTGRES_PASSWORD", "mobility_secure_pass_2024"),
        "db": os.getenv("POSTGRES_DB", "urban_mobility"),
    }


def main():
    setup_logging()
    args = parse_args()
    db_cfg = _db_config()

    if args.job == "daily-aggregate":
        from spark.spark_session import create_spark
        from jobs import daily_aggregate
        spark = create_spark(app_name="urban_mobility_analytics")
        daily_aggregate.run(spark)
    elif args.job == "load-from-pg":
        from spark.spark_session import create_spark
        from jobs import load_from_pg
        spark = create_spark(app_name="urban_mobility_analytics")
        load_from_pg.run(spark, db_cfg)
    elif args.job == "demand-forecast":
        demand_forecast.run(db_cfg)
    elif args.job == "anomaly-detection":
        anomaly_detection.run(db_cfg)
    else:
        raise SystemExit(f"Unknown job: {args.job}")


if __name__ == "__main__":
    main()
