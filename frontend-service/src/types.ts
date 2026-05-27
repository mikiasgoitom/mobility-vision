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

export type WsSnapshot = {
  overview: Partial<Overview>;
  latest_trips: Array<{
    pickup_datetime: string;
    dropoff_datetime: string;
    pickup_location_id: number;
    dropoff_location_id: number;
    total_amount: number;
  }>;
};
