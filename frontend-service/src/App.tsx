import { useEffect, useMemo, useState } from "react";

import {
  fetchAnomalies,
  fetchCongestionIndex,
  fetchDailyTrends,
  fetchHourlyPatterns,
  fetchOverview,
  fetchRecentTrips,
} from "./api";
import type { AnomalyRecord, CongestionIndex, DailyTrend, HourlyPattern, Overview, Trip, WsSnapshot } from "./types";
import MetricCard from "./components/MetricCard";
import RevenueChart from "./components/RevenueChart";
import TripsTable from "./components/TripsTable";
import ZoneMap from "./components/ZoneMap";
import LiveTicker from "./components/LiveTicker";
import HourlyPatternsChart from "./components/HourlyPatternsChart";
import DailyTrendsChart from "./components/DailyTrendsChart";
import CongestionPanel from "./components/CongestionPanel";
import AnomalyTable from "./components/AnomalyTable";

const WS_URL = import.meta.env.VITE_WS_URL ?? "ws://localhost:8000/api/live/ws";

function useLiveFeed() {
  const [snapshot, setSnapshot] = useState<WsSnapshot | null>(null);
  const [connected, setConnected] = useState(false);

  useEffect(() => {
    const socket = new WebSocket(WS_URL);
    socket.onopen = () => setConnected(true);
    socket.onclose = () => setConnected(false);
    socket.onmessage = (event) => {
      try {
        setSnapshot(JSON.parse(event.data) as WsSnapshot);
      } catch {
      }
    };
    return () => socket.close();
  }, []);

  return { snapshot, connected };
}

export default function App() {
  const [overview, setOverview] = useState<Overview | null>(null);
  const [trips, setTrips] = useState<Trip[]>([]);
  const [hourlyPatterns, setHourlyPatterns] = useState<HourlyPattern[]>([]);
  const [dailyTrends, setDailyTrends] = useState<DailyTrend[]>([]);
  const [congestion, setCongestion] = useState<CongestionIndex[]>([]);
  const [anomalies, setAnomalies] = useState<AnomalyRecord[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  const { snapshot, connected } = useLiveFeed();

  useEffect(() => {
    let mounted = true;

    async function load() {
      try {
        setLoading(true);
        const [overviewData, tripData, hourlyData, dailyData, congestionData, anomalyData] =
          await Promise.all([
            fetchOverview(),
            fetchRecentTrips(20),
            fetchHourlyPatterns(),
            fetchDailyTrends(),
            fetchCongestionIndex(),
            fetchAnomalies(),
          ]);
        if (!mounted) return;
        setOverview(overviewData);
        setTrips(tripData);
        setHourlyPatterns(hourlyData);
        setDailyTrends(dailyData);
        setCongestion(congestionData);
        setAnomalies(anomalyData);
        setError(null);
      } catch (loadError) {
        if (!mounted) return;
        setError(
          loadError instanceof Error
            ? loadError.message
            : "Failed to load dashboard data.",
        );
      } finally {
        if (mounted) setLoading(false);
      }
    }

    load();
    return () => { mounted = false; };
  }, []);

  const summary = useMemo(
    () =>
      overview ?? {
        trips: 0,
        temporal_hourly_patterns: 0,
        temporal_daily_trends: 0,
        congestion_index: 0,
        od_matrix: 0,
        zone_clusters: 0,
        demand_forecast: 0,
        anomalies: 0,
      },
    [overview],
  );

  return (
    <main className="min-h-screen bg-[radial-gradient(circle_at_10%_10%,#f6d7c7_0%,#f4efe6_40%,#d6ecf2_100%)] px-4 py-8 text-ink sm:px-8">
      <div className="mx-auto max-w-7xl space-y-6">
        <header className="rounded-2xl border border-ink/20 bg-paper/85 p-6 shadow-panel">
          <p className="font-mono text-xs uppercase tracking-[0.28em] text-ink/70">
            Urban Mobility Intelligence Deck
          </p>
          <h1 className="mt-2 text-3xl font-semibold sm:text-4xl">
            Real-Time Local Insights from NYC Trips
          </h1>
          <p className="mt-3 max-w-3xl text-sm text-ink/75 sm:text-base">
            This dashboard reads directly from local API service and
            streams live snapshots over websocket.
          </p>
          <div className="mt-4">
            <LiveTicker snapshot={snapshot} connected={connected} />
          </div>
        </header>

        {error && (
          <section className="rounded-2xl border border-ember/35 bg-ember/10 p-4 text-sm text-ink">
            Failed to load API data: {error}
          </section>
        )}

        <section className="grid grid-cols-2 gap-3 sm:grid-cols-4">
          <MetricCard label="Trips" value={summary.trips} accent="tide" />
          <MetricCard
            label="Hourly Patterns"
            value={summary.temporal_hourly_patterns}
            accent="algae"
          />
          <MetricCard
            label="Forecast Rows"
            value={summary.demand_forecast}
            accent="tide"
          />
          <MetricCard
            label="Anomalies"
            value={summary.anomalies}
            accent="ember"
          />
        </section>

        <section className="grid grid-cols-1 gap-6 lg:grid-cols-2">
          <RevenueChart trips={trips} />
          <ZoneMap trips={trips} />
        </section>

        <section className="grid grid-cols-1 gap-6 lg:grid-cols-2">
          <HourlyPatternsChart data={hourlyPatterns} />
          <DailyTrendsChart data={dailyTrends} />
        </section>

        <section className="grid grid-cols-1 gap-6 lg:grid-cols-2">
          <CongestionPanel data={congestion} />
          <AnomalyTable data={anomalies} />
        </section>

        <TripsTable trips={trips} />

        {loading && (
          <p className="text-sm font-mono text-ink/70">
            Loading dashboard data...
          </p>
        )}
      </div>
    </main>
  );
}
