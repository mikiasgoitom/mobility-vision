from __future__ import annotations

import logging
import os

from pyspark.sql import SparkSession

from spark.jdbc_reader import read_trips_from_postgres

logger = logging.getLogger("load_from_pg")


def run(spark: SparkSession, db_config: dict) -> None:
    df = read_trips_from_postgres(spark, db_config, table="trips")
    out_path = "/app/data/silver/trips_from_pg"
    df.coalesce(1).write.mode("overwrite").parquet(out_path)
    logger.info("Wrote trips_from_pg to %s", out_path)
