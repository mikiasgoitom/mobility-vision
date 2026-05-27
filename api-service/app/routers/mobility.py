from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, Query
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from ..db import get_session
from ..schemas import (
    AnomalyRecord,
    CongestionIndex,
    MetricSummary,
    TemporalDailyTrend,
    TemporalHourlyPattern,
    TripRecord,
)

router = APIRouter()


async def _fetch_all(session: AsyncSession, statement: str, params: dict[str, Any] | None = None) -> list[dict[str, Any]]:
    result = await session.execute(text(statement), params or {})
    return [dict(row._mapping) for row in result.fetchall()]


@router.get("/overview", response_model=MetricSummary)
async def overview(session: AsyncSession = Depends(get_session)) -> MetricSummary:
    rows = await _fetch_all(
        session,
        """
        SELECT
            (SELECT COUNT(*) FROM trips) AS trips,
            (SELECT COUNT(*) FROM temporal_hourly_patterns) AS temporal_hourly_patterns,
            (SELECT COUNT(*) FROM temporal_daily_trends) AS temporal_daily_trends,
            (SELECT COUNT(*) FROM congestion_index) AS congestion_index,
            (SELECT COUNT(*) FROM od_matrix) AS od_matrix,
            (SELECT COUNT(*) FROM zone_clusters) AS zone_clusters,
            (SELECT COUNT(*) FROM demand_forecast) AS demand_forecast,
            (SELECT COUNT(*) FROM anomalies) AS anomalies
        """,
    )
    return MetricSummary(**rows[0])


@router.get("/trips/recent", response_model=list[TripRecord])
async def recent_trips(
    limit: int = Query(default=20, ge=1, le=100),
    session: AsyncSession = Depends(get_session),
) -> list[TripRecord]:
    rows = await _fetch_all(
        session,
        """
        SELECT
            trip_id,
            pickup_datetime,
            dropoff_datetime,
            pickup_location_id,
            dropoff_location_id,
            passenger_count,
            trip_distance,
            fare_amount,
            tip_amount,
            total_amount,
            duration_minutes,
            speed_mph
        FROM trips
        ORDER BY pickup_datetime DESC
        LIMIT :limit
        """,
        {"limit": limit},
    )
    return [TripRecord(**row) for row in rows]


@router.get("/temporal/hourly-patterns", response_model=list[TemporalHourlyPattern])
async def hourly_patterns(session: AsyncSession = Depends(get_session)) -> list[TemporalHourlyPattern]:
    rows = await _fetch_all(
        session,
        """
        SELECT hour_of_day, day_of_week, avg_trip_count, avg_fare, avg_duration, avg_distance, computed_at
        FROM temporal_hourly_patterns
        ORDER BY day_of_week, hour_of_day
        """,
    )
    return [TemporalHourlyPattern(**row) for row in rows]


@router.get("/temporal/daily-trends", response_model=list[TemporalDailyTrend])
async def daily_trends(session: AsyncSession = Depends(get_session)) -> list[TemporalDailyTrend]:
    rows = await _fetch_all(
        session,
        """
        SELECT trip_date, total_trips, total_revenue, avg_fare, avg_distance, avg_duration, peak_hour
        FROM temporal_daily_trends
        ORDER BY trip_date DESC
        """,
    )
    return [TemporalDailyTrend(**row) for row in rows]


@router.get("/congestion", response_model=list[CongestionIndex])
async def congestion_index(session: AsyncSession = Depends(get_session)) -> list[CongestionIndex]:
    rows = await _fetch_all(
        session,
        """
        SELECT zone_id, hour_of_day, day_of_week, avg_speed_mph, congestion_score, trip_volume, computed_at
        FROM congestion_index
        ORDER BY zone_id, hour_of_day
        """,
    )
    return [CongestionIndex(**row) for row in rows]


@router.get("/anomalies", response_model=list[AnomalyRecord])
async def anomalies(session: AsyncSession = Depends(get_session)) -> list[AnomalyRecord]:
    rows = await _fetch_all(
        session,
        """
        SELECT anomaly_id, anomaly_type, zone_id, detected_at, severity, anomaly_score, description, trip_count, reference_value, actual_value
        FROM anomalies
        ORDER BY detected_at DESC NULLS LAST, anomaly_id DESC
        """,
    )
    return [AnomalyRecord(**row) for row in rows]
