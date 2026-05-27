"""Ingestion service entrypoint.

Usage:
  python main.py [--zones-only] [--trips-only] [--skip-existing]

This script orchestrates loading taxi zones and parquet trip files into Postgres.
"""
from __future__ import annotations

import argparse
import logging
import os
import sys

from loaders import parquet_loader, zone_loader


def setup_logging() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s - %(message)s",
    )


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Ingestion service runner")
    parser.add_argument("--zones-only", action="store_true")
    parser.add_argument("--trips-only", action="store_true")
    parser.add_argument("--skip-existing", action="store_true")
    return parser.parse_args()


def main() -> int:
    setup_logging()
    args = parse_args()
    db_config = {
        "host": os.getenv("POSTGRES_HOST", "postgres-service"),
        "port": int(os.getenv("POSTGRES_PORT", "5432")),
        "user": os.getenv("POSTGRES_USER", "mobility_user"),
        "password": os.getenv("POSTGRES_PASSWORD", "mobility_secure_pass_2024"),
        "db": os.getenv("POSTGRES_DB", "urban_mobility"),
    }

    data_dir = os.path.join(os.getcwd(), "data")
    raw_dir = os.path.join(data_dir, "raw")

    try:
        if not args.trips_only:
            logging.info("Loading taxi zones...")
            zone_loader.load_zones(raw_dir, db_config, skip_existing=args.skip_existing)

        if not args.zones_only:
            logging.info("Loading parquet trip files...")
            stats = parquet_loader.load_parquet_files(raw_dir, db_config, chunk_size=10000)
            logging.info("Parquet load stats: %s", stats)

    except Exception:
        logging.exception("Ingestion failed")
        return 1

    logging.info("Ingestion completed successfully")
    return 0


if __name__ == "__main__":
    sys.exit(main())
