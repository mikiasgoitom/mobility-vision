from __future__ import annotations

import logging
from pathlib import Path

import pandas as pd
from sklearn.ensemble import RandomForestRegressor

logger = logging.getLogger("ml.train")


def train_from_parquet(parquet_path: str, output_path: str) -> None:
    logger.info("Loading training data from %s", parquet_path)
    df = pd.read_parquet(parquet_path)
    if df.empty:
        logger.warning("No training data at %s", parquet_path)
        return

    features = [c for c in df.columns if c not in ("trip_distance", "pickup_datetime", "dropoff_datetime")]
    X = df[features].fillna(0)
    y = df["trip_distance"]

    model = RandomForestRegressor(n_estimators=10, random_state=42)
    model.fit(X, y)

    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    import joblib

    joblib.dump(model, output_path)
    logger.info("Saved model to %s", output_path)
