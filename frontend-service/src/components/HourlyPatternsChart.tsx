import { useMemo } from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

import type { HourlyPattern } from "../types";

type HourlyPatternsChartProps = {
  data: HourlyPattern[];
};

const DAY_LABELS = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"];

export default function HourlyPatternsChart({
  data,
}: HourlyPatternsChartProps) {
  const grouped = useMemo(() => {
    const map = new Map<number, { hour: number; sun: number; mon: number; tue: number; wed: number; thu: number; fri: number; sat: number }>();
    for (let h = 0; h < 24; h++) {
      map.set(h, { hour: h, sun: 0, mon: 0, tue: 0, wed: 0, thu: 0, fri: 0, sat: 0 });
    }
    for (const row of data) {
      const h = row.hour_of_day;
      const entry = map.get(h)!;
      const key = DAY_LABELS[row.day_of_week].toLowerCase() as "sun" | "mon" | "tue" | "wed" | "thu" | "fri" | "sat";
      entry[key] = row.avg_trip_count ?? 0;
    }
    return Array.from(map.values());
  }, [data]);

  const maxVal = Math.max(
    ...grouped.flatMap((g) => [g.sun, g.mon, g.tue, g.wed, g.thu, g.fri, g.sat]),
    1,
  );

  return (
    <section className="rounded-2xl border border-ink/10 bg-white/80 p-4 shadow-panel">
      <h3 className="text-sm font-medium uppercase tracking-[0.2em] text-ink/70">
        Hourly Patterns × Day of Week
      </h3>
      <p className="mt-1 text-xs text-ink/60">
        Average trip count per hour-of-day, stacked by weekday
      </p>
      <div className="mt-4 h-80 w-full">
        <ResponsiveContainer width="100%" height="100%">
          <BarChart data={grouped} barCategoryGap={2}>
            <CartesianGrid strokeDasharray="3 3" stroke="#1f222820" />
            <XAxis
              dataKey="hour"
              stroke="#1f2228"
              tick={{ fontSize: 11 }}
              tickFormatter={(h) => `${h}:00`}
            />
            <YAxis stroke="#1f2228" tick={{ fontSize: 11 }} domain={[0, maxVal]} />
            <Tooltip />
            {["sun", "mon", "tue", "wed", "thu", "fri", "sat"].map((day, i) => (
              <Bar
                key={day}
                dataKey={day}
                stackId="a"
                fill={`hsl(${200 + i * 20}, 55%, ${60 - i * 4}%)`}
                name={DAY_LABELS[i]}
              />
            ))}
          </BarChart>
        </ResponsiveContainer>
      </div>
    </section>
  );
}
