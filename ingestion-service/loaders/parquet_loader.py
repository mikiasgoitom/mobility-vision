from __future__ import annotations

import hashlib
import logging
import os
from typing import Dict, Iterable

import pandas as pd
import psycopg2
from psycopg2 import sql as pysql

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


def _trip_hash(row: tuple) -> str:
    raw = f"{row[0]}|{row[1]}|{row[2]}|{row[5]}|{row[6]}|{row[10]}"
    return hashlib.md5(raw.encode()).hexdigest()


def _insert_chunk(conn, rows: list[tuple]):
    with conn.cursor() as cur:
        args_str = ",".join(cur.mogrify("(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)", r).decode("utf-8") for r in rows)
        sql = (
            "INSERT INTO trips (vendor_id, pickup_datetime, dropoff_datetime, passenger_count, trip_distance, "
            "pickup_location_id, dropoff_location_id, fare_amount, tip_amount, tolls_amount, total_amount, payment_type, "
            "duration_minutes, speed_mph, hour_of_day, day_of_week, is_weekend, trip_hash) VALUES " + args_str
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
            bool(r.get("is_weekend", False)),
        )


def load_parquet_files(raw_dir: str, db_config: Dict[str, str], chunk_size: int = 2000) -> Dict[str, int]:
    stats = {"files": 0, "rows_read": 0, "rows_after_clean": 0, "rows_inserted": 0, "rejected": 0}
    files = list(_iter_parquet_files(raw_dir))
    if not files:
        logger.warning("No parquet files found in %s", raw_dir)
        return stats

    conn = _connect(db_config)

    try:
        # Drop unique index for faster bulk load, recreate afterwards
        with conn.cursor() as cur:
            cur.execute("DROP INDEX IF EXISTS idx_trips_unique")
            cur.execute("DROP INDEX IF EXISTS idx_trips_trip_hash")
        logger.info("Dropped unique index for bulk load")

        for path in files:
            logger.info("Reading parquet %s", path)
            df = pd.read_parquet(path, engine="pyarrow")
            # Normalize TLC column names to canonical form
            df.rename(columns={
                "VendorID": "vendor_id",
                "tpep_pickup_datetime": "pickup_datetime",
                "tpep_dropoff_datetime": "dropoff_datetime",
                "RatecodeID": "ratecode_id",
                "PULocationID": "pickup_location_id",
                "DOLocationID": "dropoff_location_id",
            }, inplace=True, errors="ignore")
            stats["files"] += 1
            stats["rows_read"] += len(df)

            # Only keep rows within existing partitions (Jan 2024)
            df["pickup_datetime"] = pd.to_datetime(df["pickup_datetime"], errors="coerce")
            df = df[(df["pickup_datetime"] >= "2024-01-01") & (df["pickup_datetime"] < "2024-02-01")]

            df, clean_stats = clean_trips(df)

            # Pre-deduplicate by trip_hash+pickup_datetime before insert
            df["trip_hash"] = df.apply(
                lambda r: hashlib.md5(f"{int(r.get('vendor_id',0))}|{r['pickup_datetime']}|{r['dropoff_datetime']}|{int(r.get('pickup_location_id',0))}|{int(r.get('dropoff_location_id',0))}|{float(r.get('total_amount',0.0))}".encode()).hexdigest(),
                axis=1,
            )
            before_dedup = len(df)
            df.drop_duplicates(subset=["trip_hash", "pickup_datetime"], keep="first", inplace=True)
            if before_dedup - len(df):
                logger.info("Removed %d duplicate rows in preprocessing", before_dedup - len(df))
            # Drop the temp hash column; it will be recomputed per row in _row_generator/_trip_hash
            df.drop(columns=["trip_hash"], inplace=True)
            stats["rejected"] += clean_stats["rejected"]
            stats["rows_after_clean"] += clean_stats["after"]

            # Insert in chunks
            it = _row_generator(df)
            buffer = []
            inserted = 0
            for row in it:
                buffer.append(row + (_trip_hash(row),))
                if len(buffer) >= chunk_size:
                    _insert_chunk(conn, buffer)
                    inserted += len(buffer)
                    buffer = []
            if buffer:
                _insert_chunk(conn, buffer)
                inserted += len(buffer)

            stats["rows_inserted"] += inserted
            logger.info("Finished inserting %d rows from %s", inserted, path)

        # Recreate unique index (skip CONCURRENTLY since we're in same connection)
        logger.info("Recreating unique index on trips...")
        with conn.cursor() as cur:
            cur.execute("CREATE UNIQUE INDEX IF NOT EXISTS idx_trips_unique ON trips (trip_hash, pickup_datetime)")
            cur.execute("CREATE INDEX IF NOT EXISTS idx_trips_trip_hash ON trips (trip_hash)")
        logger.info("Unique index recreated")
    finally:
        conn.close()

    return stats
