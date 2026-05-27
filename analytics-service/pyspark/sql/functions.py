from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable

import pandas as pd


@dataclass(frozen=True)
class ColumnExpression:
    evaluator: Callable[[pd.DataFrame], Any]

    def __call__(self, frame: pd.DataFrame) -> Any:
        return self.evaluator(frame)


def _normalize(expression: Any) -> ColumnExpression:
    if isinstance(expression, ColumnExpression):
        return expression
    if isinstance(expression, str):
        return col(expression)
    if callable(expression):
        return ColumnExpression(expression)
    return ColumnExpression(lambda frame: expression)


def col(name: str) -> ColumnExpression:
    return ColumnExpression(lambda frame: frame[name])


def to_date(expression: Any) -> ColumnExpression:
    normalized = _normalize(expression)
    return ColumnExpression(lambda frame: pd.to_datetime(normalized(frame)).dt.date)


def hour(expression: Any) -> ColumnExpression:
    normalized = _normalize(expression)
    return ColumnExpression(lambda frame: pd.to_datetime(normalized(frame)).dt.hour)