from __future__ import annotations

import logging
from datetime import datetime, timezone

import numpy as np
import pandas as pd
import psycopg2
from sklearn.ensemble import IsolationForest

logger = logging.getLogger("ml.anomaly_detection")

ANOMALY_TYPES = {
    "spike": "Unusually high trip count",
    "drop": "Unusually low trip count",
    "speed_drop": "Unusually low average speed (congestion anomaly)",
}


def _load_hourly_stats(conn) -> pd.DataFrame:
    query = """
        SELECT
            pickup_location_id AS zone_id,
            EXTRACT(DOW FROM pickup_datetime)::int AS day_of_week,
            EXTRACT(HOUR FROM pickup_datetime)::int AS hour_of_day,
            DATE(pickup_datetime) AS trip_date,
            COUNT(*) AS trip_count,
            AVG(speed_mph) AS avg_speed,
            AVG(fare_amount) AS avg_fare,
            AVG(duration_minutes) AS avg_duration
        FROM trips
        WHERE speed_mph IS NOT NULL AND speed_mph > 0
        GROUP BY pickup_location_id, DATE(pickup_datetime), EXTRACT(DOW FROM pickup_datetime), EXTRACT(HOUR FROM pickup_datetime)
        ORDER BY pickup_location_id, trip_date, hour_of_day
    """
    return pd.read_sql(query, conn)


def _detect_anomalies_per_zone(df_zone: pd.DataFrame) -> list[dict]:
    records = []

    if len(df_zone) < 10:
        return records

    feature_cols = ["hour_of_day", "day_of_week", "trip_count", "avg_speed", "avg_fare", "avg_duration"]
    X = df_zone[feature_cols].fillna(0).values

    iso = IsolationForest(contamination=0.05, random_state=42, n_jobs=-1)
    preds = iso.fit_predict(X)
    scores = iso.score_samples(X)

    for pos, (_, row) in enumerate(df_zone.iterrows()):
        if preds[pos] == -1:
            zscore = abs((row["trip_count"] - df_zone["trip_count"].mean()) / max(df_zone["trip_count"].std(), 1))
            anomaly_score = float(np.clip((scores[pos] - scores.mean()) / max(scores.std(), 1e-6), -3, 3))

            if row["trip_count"] > df_zone["trip_count"].mean():
                atype = "spike"
                severity = min(zscore / 3.0, 1.0)
                desc = f"Trip count {int(row['trip_count'])} is unusually high for zone {int(row['zone_id'])} at hour {int(row['hour_of_day'])} on day {int(row['day_of_week'])}"
            else:
                atype = "drop"
                severity = min(zscore / 3.0, 1.0)
                desc = f"Trip count {int(row['trip_count'])} is unusually low for zone {int(row['zone_id'])} at hour {int(row['hour_of_day'])} on day {int(row['day_of_week'])}"

            detected_at = datetime.combine(row["trip_date"], datetime.min.time()).replace(
                hour=int(row["hour_of_day"]), tzinfo=timezone.utc
            )

            records.append({
                "anomaly_type": atype,
                "zone_id": int(row["zone_id"]),
                "detected_at": detected_at,
                "severity": float(round(severity, 4)),
                "anomaly_score": float(round(anomaly_score, 4)),
                "description": desc,
                "trip_count": int(row["trip_count"]),
                "reference_value": float(round(df_zone["trip_count"].mean(), 2)),
                "actual_value": float(round(row["trip_count"], 2)),
            })

    return records


def run(db_config: dict) -> None:
    logger.info("Starting anomaly detection")

    conn = psycopg2.connect(
        host=db_config["host"], port=db_config["port"],
        user=db_config["user"], password=db_config["password"],
        dbname=db_config["db"],
    )

    try:
        df = _load_hourly_stats(conn)
        logger.info("Loaded %d hourly stat rows", len(df))

        if df.empty:
            logger.warning("No data available for anomaly detection")
            return

        all_anomalies = []
        for zid in sorted(df["zone_id"].unique()):
            df_zone = df[df["zone_id"] == zid].copy()
            anomalies = _detect_anomalies_per_zone(df_zone)
            all_anomalies.extend(anomalies)

        logger.info("Detected %d anomalies across %d zones",
                     len(all_anomalies), len(df["zone_id"].unique()))

        if not all_anomalies:
            return

        with conn.cursor() as cur:
            cur.execute("DELETE FROM anomalies")
            for i in range(0, len(all_anomalies), 500):
                batch = all_anomalies[i : i + 500]
                rows = []
                for r in batch:
                    rows.append((
                        r["anomaly_type"], r["zone_id"], r["detected_at"],
                        r["severity"], r["anomaly_score"], r["description"],
                        r["trip_count"], r["reference_value"], r["actual_value"],
                    ))
                args = ",".join(cur.mogrify(
                    "(%s,%s,%s,%s,%s,%s,%s,%s,%s)", r
                ).decode("utf-8") for r in rows)
                cur.execute(
                    "INSERT INTO anomalies (anomaly_type, zone_id, detected_at, severity, anomaly_score, description, trip_count, reference_value, actual_value) VALUES "
                    + args
                )
            conn.commit()
            logger.info("Inserted %d anomaly records", len(all_anomalies))

    finally:
        conn.close()
