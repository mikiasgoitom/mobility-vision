from __future__ import annotations

import hashlib
import logging
import random
import time
from datetime import datetime, timezone, timedelta

import psycopg2

logger = logging.getLogger("simulator")

ZONE_IDS = list(range(1, 264))
VENDOR_IDS = [1, 2, 4]
PAYMENT_TYPES = [1, 2, 3, 4, 5, 6]


def _pick_hourly_rate(hour: int) -> float:
    """Approximate NYC taxi trip rate per hour (relative scale)."""
    rates = {
        0: 0.3, 1: 0.2, 2: 0.15, 3: 0.1, 4: 0.12,
        5: 0.25, 6: 0.5, 7: 0.85, 8: 0.95, 9: 0.8,
        10: 0.75, 11: 0.8, 12: 0.85, 13: 0.8, 14: 0.8,
        15: 0.85, 16: 0.9, 17: 1.0, 18: 0.95, 19: 0.85,
        20: 0.75, 21: 0.65, 22: 0.5, 23: 0.4,
    }
    return rates.get(hour, 0.5)


def _gen_trip(now: datetime, rate: float) -> tuple:
    duration = random.gauss(15, 8)
    duration = max(2, min(120, duration))
    distance = random.gauss(3.0, 2.5)
    distance = max(0.5, min(30, distance))
    speed = distance / (duration / 60) if duration > 0 else 10
    speed = max(2, min(60, speed))
    fare = round(3.5 + distance * 2.5 + random.gauss(0, 2), 2)
    tip = round(fare * random.uniform(0, 0.25), 2)
    tolls = round(random.choices([0, 0, 0, 0, 6.50, 9.50], weights=[80, 5, 5, 5, 3, 2])[0], 2)
    total = round(fare + tip + tolls, 2)
    pickup_id = random.choice(ZONE_IDS)
    dropoff_id = random.choice([z for z in ZONE_IDS if z != pickup_id] + [pickup_id] * 3)
    vendor = random.choice(VENDOR_IDS)
    payment = random.choice(PAYMENT_TYPES)
    pickup_dt = now - timedelta(seconds=random.randint(0, 300))
    dropoff_dt = pickup_dt + timedelta(minutes=duration)
    hour = pickup_dt.hour
    dow = pickup_dt.weekday()
    is_weekend = dow >= 5
    raw_hash = f"{vendor}|{pickup_dt.isoformat()}|{dropoff_dt.isoformat()}|{pickup_id}|{dropoff_id}|{total}"
    trip_hash = hashlib.md5(raw_hash.encode()).hexdigest()
    return (
        vendor, pickup_dt, dropoff_dt, random.randint(1, 4), round(distance, 2),
        pickup_id, dropoff_id, round(fare, 2), round(tip, 2), round(tolls, 2),
        round(total, 2), payment, round(duration, 2), round(speed, 2),
        hour, dow, is_weekend, trip_hash,
    )


def run_loop(db_config: dict, interval: float = 3.0) -> None:
    logger.info("Starting trip simulator (interval=%.1fs)", interval)
    conn = psycopg2.connect(
        host=db_config["host"], port=db_config["port"],
        user=db_config["user"], password=db_config["password"],
        dbname=db_config["db"],
    )
    conn.autocommit = True
    try:
        while True:
            now = datetime.now(timezone.utc)
            rate = _pick_hourly_rate(now.hour)
            n = random.randint(1, max(1, int(rate * 4)))
            trips = [_gen_trip(now, rate) for _ in range(n)]
            with conn.cursor() as cur:
                args = ",".join(
                    cur.mogrify(
                        "(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)", t
                    ).decode("utf-8")
                    for t in trips
                )
                cur.execute(
                    "INSERT INTO trips (vendor_id, pickup_datetime, dropoff_datetime, passenger_count, trip_distance, "
                    "pickup_location_id, dropoff_location_id, fare_amount, tip_amount, tolls_amount, total_amount, payment_type, "
                    "duration_minutes, speed_mph, hour_of_day, day_of_week, is_weekend, trip_hash) VALUES "
                    + args
                    + " ON CONFLICT (trip_hash, pickup_datetime) DO NOTHING"
                )
                inserted = cur.rowcount
            logger.info("Simulated %d trips (%d inserted)", n, inserted)
            time.sleep(interval)
    except KeyboardInterrupt:
        logger.info("Simulator stopped")
    finally:
        conn.close()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s - %(message)s")
    run_loop({
        "host": "localhost", "port": 5432,
        "user": "mobility_user", "password": "mobility_secure_pass_2024",
        "db": "urban_mobility",
    })
