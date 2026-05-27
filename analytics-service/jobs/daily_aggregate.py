from __future__ import annotations

import logging

from pyspark.sql import SparkSession
from pyspark.sql.functions import col, to_date, hour

logger = logging.getLogger("daily_aggregate")


def run(spark: SparkSession) -> None:
    logger.info("Starting daily aggregate job")

    # For local testing, read Bronze parquet if available, else exit
    try:
        df = spark.read.parquet("/app/data/silver/trips")
    except Exception:
        logger.warning("Could not read /app/data/silver/trips parquet — ensure data is mounted for local runs")
        return

    # Compute daily counts and average trip distance
    agg = (
        df.withColumn("date", to_date(col("pickup_datetime")))
        .groupBy("date")
        .agg({"trip_distance": "avg", "pickup_datetime": "count"})
        .withColumnRenamed("avg(trip_distance)", "avg_trip_distance")
        .withColumnRenamed("count(pickup_datetime)", "trip_count")
        .orderBy("date")
    )

    out_path = "/app/data/gold/daily_aggregates"
    agg.coalesce(1).write.mode("overwrite").parquet(out_path)
    logger.info("Wrote daily aggregates to %s", out_path)
