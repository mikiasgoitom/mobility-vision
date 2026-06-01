import {
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

import type { DailyTrend } from "../types";

type DailyTrendsChartProps = {
  data: DailyTrend[];
};

export default function DailyTrendsChart({ data }: DailyTrendsChartProps) {
  const sorted = [...data].sort(
    (a, b) => a.trip_date.localeCompare(b.trip_date),
  );

  return (
    <section className="rounded-2xl border border-ink/10 bg-white/80 p-4 shadow-panel">
      <h3 className="text-sm font-medium uppercase tracking-[0.2em] text-ink/70">
        Daily Trends
      </h3>
      <p className="mt-1 text-xs text-ink/60">
        Total trips and average fare per day
      </p>
      <div className="mt-4 h-80 w-full">
        <ResponsiveContainer width="100%" height="100%">
          <LineChart data={sorted}>
            <CartesianGrid strokeDasharray="3 3" stroke="#1f222820" />
            <XAxis
              dataKey="trip_date"
              stroke="#1f2228"
              tick={{ fontSize: 11 }}
              tickFormatter={(d: string) => {
                const dt = new Date(d + "T00:00:00");
                return `${dt.getMonth() + 1}/${dt.getDate()}`;
              }}
            />
            <YAxis
              yAxisId="trips"
              stroke="#14796f"
              tick={{ fontSize: 11 }}
            />
            <YAxis
              yAxisId="fare"
              orientation="right"
              stroke="#0b6e99"
              tick={{ fontSize: 11 }}
            />
            <Tooltip />
            <Line
              yAxisId="trips"
              type="monotone"
              dataKey="total_trips"
              stroke="#14796f"
              strokeWidth={2}
              dot={false}
              name="Trips"
            />
            <Line
              yAxisId="fare"
              type="monotone"
              dataKey="avg_fare"
              stroke="#0b6e99"
              strokeWidth={2}
              dot={false}
              name="Avg Fare ($)"
            />
          </LineChart>
        </ResponsiveContainer>
      </div>
    </section>
  );
}
