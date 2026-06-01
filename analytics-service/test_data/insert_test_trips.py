from __future__ import annotations

import datetime
import hashlib
import logging
import os
import psycopg2

logger = logging.getLogger("test_data")


def _connect(db_config: dict):
    return psycopg2.connect(
        host=db_config.get("host", "postgres-service"),
        port=int(db_config.get("port", 5432)),
        user=db_config.get("user"),
        password=db_config.get("password"),
        dbname=db_config.get("db"),
    )


def insert_sample_trips(db_config: dict) -> None:
    def _trip_hash(vendor_id, pickup, dropoff, pickup_loc, dropoff_loc, total):
        raw = f"{vendor_id}|{pickup}|{dropoff}|{pickup_loc}|{dropoff_loc}|{total}"
        return hashlib.md5(raw.encode()).hexdigest()

    sample = [
        {
            "vendor_id": 1,
            "pickup_datetime": datetime.datetime(2024, 1, 1, 8, 0),
            "dropoff_datetime": datetime.datetime(2024, 1, 1, 8, 15),
            "passenger_count": 1,
            "trip_distance": 3.2,
            "pickup_location_id": 138,
            "dropoff_location_id": 237,
            "fare_amount": 10.5,
            "tip_amount": 2.0,
            "tolls_amount": 0.0,
            "total_amount": 12.5,
            "payment_type": 1,
            "duration_minutes": 15.0,
            "speed_mph": 12.8,
            "hour_of_day": 8,
            "day_of_week": 1,
            "is_weekend": False,
        },
        {
            "vendor_id": 2,
            "pickup_datetime": datetime.datetime(2024, 1, 1, 9, 30),
            "dropoff_datetime": datetime.datetime(2024, 1, 1, 9, 55),
            "passenger_count": 2,
            "trip_distance": 6.0,
            "pickup_location_id": 161,
            "dropoff_location_id": 42,
            "fare_amount": 18.0,
            "tip_amount": 3.5,
            "tolls_amount": 0.0,
            "total_amount": 21.5,
            "payment_type": 1,
            "duration_minutes": 25.0,
            "speed_mph": 14.4,
            "hour_of_day": 9,
            "day_of_week": 1,
            "is_weekend": False,
        },
    ]

    conn = _connect(db_config)
    try:
        with conn.cursor() as cur:
            for r in sample:
                th = _trip_hash(
                    r["vendor_id"], r["pickup_datetime"], r["dropoff_datetime"],
                    r["pickup_location_id"], r["dropoff_location_id"], r["total_amount"],
                )
                cur.execute(
                    "INSERT INTO trips (vendor_id, pickup_datetime, dropoff_datetime, passenger_count, trip_distance, pickup_location_id, dropoff_location_id, fare_amount, tip_amount, tolls_amount, total_amount, payment_type, duration_minutes, speed_mph, hour_of_day, day_of_week, is_weekend, trip_hash) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s) ON CONFLICT (trip_hash, pickup_datetime) DO NOTHING",
                    (
                        r["vendor_id"],
                        r["pickup_datetime"],
                        r["dropoff_datetime"],
                        r["passenger_count"],
                        r["trip_distance"],
                        r["pickup_location_id"],
                        r["dropoff_location_id"],
                        r["fare_amount"],
                        r["tip_amount"],
                        r["tolls_amount"],
                        r["total_amount"],
                        r["payment_type"],
                        r["duration_minutes"],
                        r["speed_mph"],
                        r["hour_of_day"],
                        r["day_of_week"],
                        r["is_weekend"],
                        th,
                    ),
                )
        conn.commit()
        logger.info("Inserted %d sample trips", len(sample))
    finally:
        conn.close()


if __name__ == "__main__":
    import json

    # read DB config from env with sensible defaults
    cfg = {
        "host": os.getenv("POSTGRES_HOST", "postgres-service"),
        "port": int(os.getenv("POSTGRES_PORT", "5432")),
        "user": os.getenv("POSTGRES_USER", "mobility_user"),
        "password": os.getenv("POSTGRES_PASSWORD", "mobility_secure_pass_2024"),
        "db": os.getenv("POSTGRES_DB", "urban_mobility"),
    }
    insert_sample_trips(cfg)
