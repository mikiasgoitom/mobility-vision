"""Analytics service entrypoint: run Spark jobs and ML tasks.

Usage: python main.py --job daily-aggregate
"""
from __future__ import annotations

import argparse
import logging

from spark.spark_session import create_spark
from jobs import daily_aggregate, load_from_pg
import os


def setup_logging():
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s - %(message)s")


def parse_args():
    p = argparse.ArgumentParser()
    p.add_argument("--job", required=True, help="Name of job to run")
    return p.parse_args()


def main():
    setup_logging()
    args = parse_args()

    spark = create_spark(app_name="urban_mobility_analytics")

    if args.job == "daily-aggregate":
        daily_aggregate.run(spark)
    elif args.job == "load-from-pg":
        db_config = {
            "host": os.getenv("POSTGRES_HOST", "postgres-service"),
            "port": int(os.getenv("POSTGRES_PORT", "5432")),
            "user": os.getenv("POSTGRES_USER", "mobility_user"),
            "password": os.getenv("POSTGRES_PASSWORD", "mobility_secure_pass_2024"),
            "db": os.getenv("POSTGRES_DB", "urban_mobility"),
        }
        load_from_pg.run(spark, db_config)
    else:
        raise SystemExit(f"Unknown job: {args.job}")


if __name__ == "__main__":
    main()
