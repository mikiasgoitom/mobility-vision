from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import shutil
from typing import Any, Callable, Dict, Iterable, List, Optional

import pandas as pd
import psycopg2

from .functions import ColumnExpression


def _evaluate_expression(expression: Any, frame: pd.DataFrame) -> Any:
    if isinstance(expression, ColumnExpression):
        return expression(frame)
    if callable(expression):
        return expression(frame)
    return expression


class DataFrameWriter:
    def __init__(self, frame: pd.DataFrame):
        self._frame = frame
        self._mode = "errorifexists"

    def mode(self, value: str) -> "DataFrameWriter":
        self._mode = value
        return self

    def parquet(self, path: str) -> None:
        output_path = Path(path)
        if self._mode == "overwrite" and output_path.exists():
            shutil.rmtree(output_path)
        output_path.mkdir(parents=True, exist_ok=True)
        target_file = output_path / "part-00000.csv"
        self._frame.to_csv(target_file, index=False)


class GroupedData:
    def __init__(self, frame: pd.DataFrame, group_columns: List[str]):
        self._frame = frame
        self._group_columns = group_columns

    def agg(self, aggregations: Dict[str, str]) -> "DataFrame":
        pandas_aggregations = {}
        for column, operation in aggregations.items():
            pandas_operation = {"avg": "mean", "count": "count"}.get(operation, operation)
            output_name = f"{operation}({column})"
            pandas_aggregations[output_name] = (column, pandas_operation)
        grouped = self._frame.groupby(self._group_columns, dropna=False, sort=True)
        result = grouped.agg(**pandas_aggregations).reset_index()
        return DataFrame(result)


class DataFrame:
    def __init__(self, frame: pd.DataFrame):
        self._frame = frame.copy()

    def coalesce(self, partitions: int) -> "DataFrame":
        return self

    @property
    def write(self) -> DataFrameWriter:
        return DataFrameWriter(self._frame)

    def withColumn(self, name: str, expression: Any) -> "DataFrame":
        frame = self._frame.copy()
        frame[name] = _evaluate_expression(expression, frame)
        return DataFrame(frame)

    def groupBy(self, *columns: str) -> GroupedData:
        return GroupedData(self._frame, list(columns))

    def withColumnRenamed(self, old_name: str, new_name: str) -> "DataFrame":
        return DataFrame(self._frame.rename(columns={old_name: new_name}))

    def orderBy(self, *columns: str) -> "DataFrame":
        return DataFrame(self._frame.sort_values(list(columns)).reset_index(drop=True))

    def toPandas(self) -> pd.DataFrame:
        return self._frame.copy()


class DataFrameReader:
    def __init__(self, session: "SparkSession"):
        self._session = session

    def parquet(self, path: str) -> DataFrame:
        source_path = Path(path)
        if not source_path.exists():
            raise FileNotFoundError(path)
        if source_path.is_file():
            if source_path.suffix == ".csv":
                return DataFrame(pd.read_csv(source_path))
            return DataFrame(pd.read_parquet(source_path))
        csv_files = sorted(source_path.glob("*.csv"))
        if csv_files:
            frames = [pd.read_csv(file_path) for file_path in csv_files]
            return DataFrame(pd.concat(frames, ignore_index=True))
        parquet_files = sorted(source_path.glob("*.parquet"))
        if not parquet_files:
            raise FileNotFoundError(f"No parquet or csv files found in {path}")
        frames = [pd.read_parquet(file_path) for file_path in parquet_files]
        return DataFrame(pd.concat(frames, ignore_index=True))

    def jdbc(self, url: str, table: str, properties: Dict[str, Any]) -> DataFrame:
        if not url.startswith("jdbc:postgresql://"):
            raise ValueError(f"Unsupported JDBC URL: {url}")

        remainder = url.removeprefix("jdbc:postgresql://")
        host_port, database = remainder.split("/", 1)
        if ":" in host_port:
            host, port_text = host_port.split(":", 1)
            port = int(port_text)
        else:
            host = host_port
            port = 5432

        connection = psycopg2.connect(
            host=host,
            port=port,
            dbname=database,
            user=properties.get("user"),
            password=properties.get("password"),
        )
        try:
            with connection.cursor() as cursor:
                cursor.execute(f"SELECT * FROM {table}")
                rows = cursor.fetchall()
                columns = [description[0] for description in cursor.description]
        finally:
            connection.close()

        return DataFrame(pd.DataFrame(rows, columns=columns))


class SparkSession:
    def __init__(self, options: Optional[Dict[str, Any]] = None):
        self.options = options or {}
        self.read = DataFrameReader(self)

    def createDataFrame(self, data: Iterable[Iterable[Any]], schema: Optional[List[str]] = None) -> DataFrame:
        return DataFrame(pd.DataFrame(list(data), columns=schema))

    def stop(self) -> None:
        return None


class SparkSessionBuilder:
    def __init__(self):
        self._options: Dict[str, Any] = {}

    def master(self, value: str) -> "SparkSessionBuilder":
        self._options["master"] = value
        return self

    def appName(self, value: str) -> "SparkSessionBuilder":
        self._options["appName"] = value
        return self

    def config(self, key: str, value: Any) -> "SparkSessionBuilder":
        self._options[key] = value
        return self

    def getOrCreate(self) -> SparkSession:
        return SparkSession(self._options.copy())


SparkSession.builder = SparkSessionBuilder()
