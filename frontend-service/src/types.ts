export type Overview = {
  trips: number;
  temporal_hourly_patterns: number;
  temporal_daily_trends: number;
  congestion_index: number;
  od_matrix: number;
  zone_clusters: number;
  demand_forecast: number;
  anomalies: number;
};

export type Trip = {
  trip_id: number;
  pickup_datetime: string;
  dropoff_datetime: string;
  pickup_location_id: number;
  dropoff_location_id: number;
  passenger_count: number;
  trip_distance: number;
  fare_amount: number;
  tip_amount: number;
  total_amount: number;
  duration_minutes: number;
  speed_mph: number;
};

export type HourlyPattern = {
  hour_of_day: number;
  day_of_week: number;
  avg_trip_count: number | null;
  avg_fare: number | null;
  avg_duration: number | null;
  avg_distance: number | null;
  computed_at: string | null;
};

export type DailyTrend = {
  trip_date: string;
  total_trips: number | null;
  total_revenue: number | null;
  avg_fare: number | null;
  avg_distance: number | null;
  avg_duration: number | null;
  peak_hour: number | null;
};

export type CongestionIndex = {
  zone_id: number;
  hour_of_day: number;
  day_of_week: number | null;
  avg_speed_mph: number | null;
  congestion_score: number | null;
  trip_volume: number | null;
  computed_at: string | null;
};

export type AnomalyRecord = {
  anomaly_id: number | null;
  anomaly_type: string | null;
  zone_id: number | null;
  detected_at: string | null;
  severity: number | null;
  anomaly_score: number | null;
  description: string | null;
  trip_count: number | null;
  reference_value: number | null;
  actual_value: number | null;
};

export type WsSnapshot = {
  overview: Partial<Overview>;
  latest_trips: Array<{
    pickup_datetime: string;
    dropoff_datetime: string;
    pickup_location_id: number;
    dropoff_location_id: number;
    total_amount: number;
  }>;
  anomalies?: Array<{
    anomaly_type: string;
    zone_id: number;
    severity: number;
    description: string;
    trip_count: number;
  }>;
};
