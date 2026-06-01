from __future__ import annotations

import logging
from typing import Dict

import pandas as pd

logger = logging.getLogger("cleaner")


def clean_trips(df: pd.DataFrame) -> tuple[pd.DataFrame, Dict[str, int]]:
    """Apply cleaning rules to the trips DataFrame.

    Returns (cleaned_df, stats_dict).

    Rules applied (in order):
    - Remove rows where fare_amount <= 0 or total_amount <= 0
    - Remove rows where trip_distance <= 0
    - Remove rows where pickup_datetime >= dropoff_datetime
    - Remove rows where duration_minutes > 300
    - Remove rows where speed_mph > 100
    - Remove rows where pickup/dropoff null
    - Remove rows where passenger_count not in range [1,8]

    Also computes derived fields: duration_minutes, speed_mph, hour_of_day, day_of_week, is_weekend
    """
    before = len(df)

    # Ensure datetimes
    df["pickup_datetime"] = pd.to_datetime(df["pickup_datetime"], errors="coerce")
    df["dropoff_datetime"] = pd.to_datetime(df["dropoff_datetime"], errors="coerce")

    # Drop nulls for key fields
    df = df.dropna(subset=["pickup_datetime", "dropoff_datetime", "pickup_location_id", "dropoff_location_id"])

    # Compute duration
    df["duration_minutes"] = (df["dropoff_datetime"] - df["pickup_datetime"]).dt.total_seconds() / 60.0

    # Filter basic numeric constraints
    df = df[df["fare_amount"].fillna(0) > 0]
    df = df[df["total_amount"].fillna(0) > 0]
    df = df[df["trip_distance"].fillna(0) > 0]

    df = df[df["duration_minutes"] > 0]
    df = df[df["duration_minutes"] <= 300]

    # speed_mph: guard against zero duration
    df["speed_mph"] = df.apply(
        lambda r: (r["trip_distance"] / r["duration_minutes"] * 60.0)
        if (r["duration_minutes"] and r["duration_minutes"] > 0) else float("nan"), axis=1
    )

    df = df[df["speed_mph"].fillna(0) <= 100]

    # Passenger count rule: allow 1-8 inclusive
    df = df[df["passenger_count"].between(1, 8, inclusive="both")]

    # Pickup before dropoff
    df = df[df["pickup_datetime"] < df["dropoff_datetime"]]

    # Temporal features
    df["hour_of_day"] = df["pickup_datetime"].dt.hour
    df["day_of_week"] = df["pickup_datetime"].dt.weekday
    df["is_weekend"] = df["day_of_week"] >= 5

    after = len(df)
    rejected = before - after

    logger.info("Cleaned trips: before=%d, after=%d, rejected=%d", before, after, rejected)

    return df, {
        "before": before,
        "after": after,
        "rejected": rejected,
    }
