from __future__ import annotations

import logging
from typing import Dict

from pyspark.sql import SparkSession

logger = logging.getLogger("jdbc_reader")


def read_trips_from_postgres(spark: SparkSession, db_config: Dict[str, str], table: str = "trips"):
    """Read the `trips` table from Postgres into a Spark DataFrame using JDBC."""
    host = db_config.get("host", "postgres-service")
    port = db_config.get("port", 5432)
    db = db_config.get("db", "urban_mobility")
    user = db_config.get("user")
    password = db_config.get("password")

    url = f"jdbc:postgresql://{host}:{port}/{db}"
    properties = {
        "user": user,
        "password": password,
        "driver": "org.postgresql.Driver",
    }

    logger.info("Reading table %s from %s", table, url)
    df = spark.read.jdbc(url=url, table=table, properties=properties)
    return df
