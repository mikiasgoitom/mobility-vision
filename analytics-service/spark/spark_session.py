from __future__ import annotations

from pyspark.sql import SparkSession


def create_spark(app_name: str = "urban_mobility") -> SparkSession:
    builder = SparkSession.builder.master("local[1]").appName(app_name)
    # sensible local defaults; can be overridden with env/submit options
    # include Postgres JDBC driver for Spark JDBC reads
    builder = builder.config("spark.jars.packages", "org.postgresql:postgresql:42.6.0")
    builder = builder.config("spark.sql.shuffle.partitions", "2")
    builder = builder.config("spark.driver.memory", "1g")
    builder = builder.config("spark.executor.memory", "1g")
    return builder.getOrCreate()
