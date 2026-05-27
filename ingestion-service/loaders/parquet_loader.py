from __future__ import annotations

import logging
import os
from typing import Dict, Iterable

import pandas as pd
import psycopg2

from .cleaner import clean_trips

logger = logging.getLogger("parquet_loader")


def _iter_parquet_files(raw_dir: str) -> Iterable[str]:
    if not os.path.isdir(raw_dir):
        return []
    for fname in os.listdir(raw_dir):
        if fname.lower().endswith(".parquet"):
            yield os.path.join(raw_dir, fname)


def _connect(db_config: Dict[str, str]):
    conn = psycopg2.connect(
        host=db_config.get("host"),
        port=db_config.get("port"),
        user=db_config.get("user"),
        password=db_config.get("password"),
        dbname=db_config.get("db"),
    )
    conn.autocommit = True
    return conn


def _insert_chunk(conn, rows: Iterable[tuple]):
    with conn.cursor() as cur:
        args_str = ",".join(cur.mogrify("(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)", r).decode("utf-8") for r in rows)
        sql = (
            "INSERT INTO trips (vendor_id, pickup_datetime, dropoff_datetime, passenger_count, trip_distance, "
            "pickup_location_id, dropoff_location_id, fare_amount, tip_amount, tolls_amount, total_amount, payment_type, "
            "duration_minutes, speed_mph, hour_of_day, day_of_week) VALUES " + args_str + " ON CONFLICT DO NOTHING"
        )
        cur.execute(sql)


def _row_generator(df: pd.DataFrame):
    for _, r in df.iterrows():
        yield (
            int(r.get("vendorid") or r.get("vendor_id") or 0),
            r["pickup_datetime"],
            r["dropoff_datetime"],
            int(r.get("passenger_count", 0)),
            float(r.get("trip_distance", 0.0)),
            int(r.get("PULocationID") or r.get("pickup_location_id") or 0),
            int(r.get("DOLocationID") or r.get("dropoff_location_id") or 0),
            float(r.get("fare_amount", 0.0)),
            float(r.get("tip_amount", 0.0)),
            float(r.get("tolls_amount", 0.0)),
            float(r.get("total_amount", 0.0)),
            int(r.get("payment_type") or 0),
            float(r.get("duration_minutes", 0.0)),
            float(r.get("speed_mph", 0.0)),
            int(r.get("hour_of_day", 0)),
            int(r.get("day_of_week", 0)),
        )


def load_parquet_files(raw_dir: str, db_config: Dict[str, str], chunk_size: int = 10000) -> Dict[str, int]:
    stats = {"files": 0, "rows_read": 0, "rows_after_clean": 0, "rows_inserted": 0, "rejected": 0}
    files = list(_iter_parquet_files(raw_dir))
    if not files:
        logger.warning("No parquet files found in %s", raw_dir)
        return stats

    conn = _connect(db_config)

    try:
        for path in files:
            logger.info("Reading parquet %s", path)
            df = pd.read_parquet(path, engine="pyarrow")
            stats["files"] += 1
            stats["rows_read"] += len(df)

            clean_stats = clean_trips(df)
            stats["rejected"] += clean_stats["rejected"]
            stats["rows_after_clean"] += clean_stats["after"]

            # Insert in chunks
            it = _row_generator(df)
            buffer = []
            inserted = 0
            for row in it:
                buffer.append(row)
                if len(buffer) >= chunk_size:
                    _insert_chunk(conn, buffer)
                    inserted += len(buffer)
                    buffer = []
            if buffer:
                _insert_chunk(conn, buffer)
                inserted += len(buffer)

            stats["rows_inserted"] += inserted
            logger.info("Finished inserting %d rows from %s", inserted, path)
    finally:
        conn.close()

    return stats
