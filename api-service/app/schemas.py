from __future__ import annotations

from datetime import datetime, date

from pydantic import BaseModel


class HealthResponse(BaseModel):
    status: str
    database: str
    service: str


class MetricSummary(BaseModel):
    trips: int
    temporal_hourly_patterns: int
    temporal_daily_trends: int
    congestion_index: int
    od_matrix: int
    zone_clusters: int
    demand_forecast: int
    anomalies: int


class TripRecord(BaseModel):
    trip_id: int | None = None
    pickup_datetime: datetime
    dropoff_datetime: datetime
    pickup_location_id: int | None = None
    dropoff_location_id: int | None = None
    passenger_count: int | None = None
    trip_distance: float | None = None
    fare_amount: float | None = None
    tip_amount: float | None = None
    total_amount: float | None = None
    duration_minutes: float | None = None
    speed_mph: float | None = None


class TemporalHourlyPattern(BaseModel):
    hour_of_day: int
    day_of_week: int
    avg_trip_count: float | None = None
    avg_fare: float | None = None
    avg_duration: float | None = None
    avg_distance: float | None = None
    computed_at: datetime | None = None


class TemporalDailyTrend(BaseModel):
    trip_date: date
    total_trips: int | None = None
    total_revenue: float | None = None
    avg_fare: float | None = None
    avg_distance: float | None = None
    avg_duration: float | None = None
    peak_hour: int | None = None


class CongestionIndex(BaseModel):
    zone_id: int
    hour_of_day: int
    day_of_week: int | None = None
    avg_speed_mph: float | None = None
    congestion_score: float | None = None
    trip_volume: int | None = None
    computed_at: datetime | None = None


class AnomalyRecord(BaseModel):
    anomaly_id: int | None = None
    anomaly_type: str | None = None
    zone_id: int | None = None
    detected_at: datetime | None = None
    severity: float | None = None
    anomaly_score: float | None = None
    description: str | None = None
    trip_count: int | None = None
    reference_value: float | None = None
    actual_value: float | None = None
