from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone

import numpy as np
import pandas as pd
import psycopg2
from sklearn.ensemble import RandomForestRegressor

logger = logging.getLogger("ml.demand_forecast")

ZONE_IDS = list(range(1, 264))
HOURS = list(range(24))
DAYS = list(range(7))


def _load_training_data(conn) -> pd.DataFrame:
    query = """
        SELECT
            pickup_location_id AS zone_id,
            EXTRACT(DOW FROM pickup_datetime)::int AS day_of_week,
            EXTRACT(HOUR FROM pickup_datetime)::int AS hour_of_day,
            DATE(pickup_datetime) AS trip_date,
            COUNT(*) AS trip_count
        FROM trips
        GROUP BY pickup_location_id, DATE(pickup_datetime), EXTRACT(DOW FROM pickup_datetime), EXTRACT(HOUR FROM pickup_datetime)
        ORDER BY pickup_location_id, trip_date, hour_of_day
    """
    return pd.read_sql(query, conn)


def _generate_forecasts(
    model: RandomForestRegressor,
    hist_std: dict[tuple[int, int, int], float],
    start_date: datetime,
    num_days: int = 7,
) -> list[dict]:
    records = []
    for zid in ZONE_IDS:
        zrows = []
        for day_offset in range(num_days):
            dt = start_date + timedelta(days=day_offset)
            dow = dt.weekday()
            for hour in HOURS:
                zrows.append((zid, dow, hour, dt))
        h_sin = np.sin(2 * np.pi * np.array([r[2] for r in zrows]) / 24)
        h_cos = np.cos(2 * np.pi * np.array([r[2] for r in zrows]) / 24)
        d_sin = np.sin(2 * np.pi * np.array([r[1] for r in zrows]) / 7)
        d_cos = np.cos(2 * np.pi * np.array([r[1] for r in zrows]) / 7)
        X = pd.DataFrame({
            "zone_id": [r[0] for r in zrows],
            "hour_of_day_sin": h_sin,
            "hour_of_day_cos": h_cos,
            "day_of_week_sin": d_sin,
            "day_of_week_cos": d_cos,
        })
        preds = model.predict(X)
        for (zid, dow, hour, dt), pred in zip(zrows, preds):
            std = hist_std.get((zid, dow, hour), pred * 0.2)
            lower = max(0, int(pred - 1.28 * std))
            upper = int(pred + 1.28 * std)
            forecast_dt = dt.replace(hour=hour, minute=0, second=0, microsecond=0, tzinfo=timezone.utc)
            records.append({
                "zone_id": zid,
                "forecast_datetime": forecast_dt,
                "predicted_demand": int(round(pred)),
                "lower_bound": lower,
                "upper_bound": upper,
                "model_version": "rf_v1",
            })
    return records


_hist_cache: dict[tuple[int, int, int], list[float]] = {}


def run(db_config: dict) -> None:
    logger.info("Starting demand forecast")

    conn = psycopg2.connect(
        host=db_config["host"], port=db_config["port"],
        user=db_config["user"], password=db_config["password"],
        dbname=db_config["db"],
    )

    try:
        df = _load_training_data(conn)
        logger.info("Loaded %d rows of training data", len(df))

        if df.empty:
            logger.warning("No training data available")
            return

        df["hour_of_day_sin"] = np.sin(2 * np.pi * df["hour_of_day"] / 24)
        df["hour_of_day_cos"] = np.cos(2 * np.pi * df["hour_of_day"] / 24)
        df["day_of_week_sin"] = np.sin(2 * np.pi * df["day_of_week"] / 7)
        df["day_of_week_cos"] = np.cos(2 * np.pi * df["day_of_week"] / 7)

        global _hist_cache
        for _, row in df.iterrows():
            key = (int(row["zone_id"]), int(row["day_of_week"]), int(row["hour_of_day"]))
            _hist_cache.setdefault(key, []).append(float(row["trip_count"]))

        feature_cols = ["zone_id", "hour_of_day_sin", "hour_of_day_cos", "day_of_week_sin", "day_of_week_cos"]
        X = df[feature_cols]
        y = df["trip_count"]

        model = RandomForestRegressor(n_estimators=100, max_depth=10, random_state=42, n_jobs=-1)
        model.fit(X, y)
        logger.info("Trained RF model (score=%.3f)", model.score(X, y))

        hist_std: dict[tuple[int, int, int], float] = {}
        for (zid, dow, hour), vals in _hist_cache.items():
            if len(vals) > 1:
                arr = np.array(vals)
                mean = arr.mean()
                if mean > 0:
                    hist_std[(zid, dow, hour)] = abs(arr - mean).mean()

        start_date = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
        all_records = _generate_forecasts(model, hist_std, start_date, num_days=7)

        logger.info("Generated %d forecast records", len(all_records))

        with conn.cursor() as cur:
            cur.execute("DELETE FROM demand_forecast")
            for i in range(0, len(all_records), 500):
                batch = all_records[i : i + 500]
                rows = []
                for r in batch:
                    rows.append((
                        r["zone_id"], r["forecast_datetime"],
                        r["predicted_demand"], r["lower_bound"], r["upper_bound"],
                        r["model_version"],
                    ))
                args = ",".join(cur.mogrify(
                    "(%s,%s,%s,%s,%s,%s)", r
                ).decode("utf-8") for r in rows)
                cur.execute(
                    "INSERT INTO demand_forecast (zone_id, forecast_datetime, predicted_demand, lower_bound, upper_bound, model_version) VALUES "
                    + args
                )
            conn.commit()
            logger.info("Inserted %d forecast rows", len(all_records))

    finally:
        conn.close()
