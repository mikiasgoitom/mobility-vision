import {
  Area,
  AreaChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

import type { Trip } from "../types";

type RevenueChartProps = {
  trips: Trip[];
};

export default function RevenueChart({ trips }: RevenueChartProps) {
  const points = [...trips]
    .sort((a, b) => a.pickup_datetime.localeCompare(b.pickup_datetime))
    .map((trip) => ({
      time: new Date(trip.pickup_datetime).toLocaleTimeString([], {
        hour: "2-digit",
        minute: "2-digit",
      }),
      total: Number(trip.total_amount ?? 0),
    }));

  return (
    <section className="rounded-2xl border border-ink/10 bg-white/80 p-4 shadow-panel">
      <h3 className="text-sm font-medium uppercase tracking-[0.2em] text-ink/70">
        Recent Revenue Flow
      </h3>
      <div className="mt-4 h-64 w-full">
        <ResponsiveContainer width="100%" height="100%">
          <AreaChart data={points}>
            <defs>
              <linearGradient id="revenueGradient" x1="0" y1="0" x2="0" y2="1">
                <stop offset="5%" stopColor="#0b6e99" stopOpacity={0.6} />
                <stop offset="95%" stopColor="#0b6e99" stopOpacity={0.05} />
              </linearGradient>
            </defs>
            <XAxis dataKey="time" stroke="#1f2228" tick={{ fontSize: 12 }} />
            <YAxis stroke="#1f2228" tick={{ fontSize: 12 }} />
            <Tooltip />
            <Area
              type="monotone"
              dataKey="total"
              stroke="#0b6e99"
              fill="url(#revenueGradient)"
              strokeWidth={2}
            />
          </AreaChart>
        </ResponsiveContainer>
      </div>
    </section>
  );
}
