import { useMemo } from "react";

import type { CongestionIndex } from "../types";

type CongestionPanelProps = {
  data: CongestionIndex[];
};

export default function CongestionPanel({ data }: CongestionPanelProps) {
  const topCongested = useMemo(() => {
    const zoneScores = new Map<number, { zone: number; score: number; volume: number; avgSpeed: number; count: number }>();
    for (const row of data) {
      if (row.congestion_score == null) continue;
      const existing = zoneScores.get(row.zone_id) ?? {
        zone: row.zone_id,
        score: 0,
        volume: 0,
        avgSpeed: 0,
        count: 0,
      };
      existing.score += row.congestion_score;
      existing.volume += row.trip_volume ?? 0;
      existing.avgSpeed += row.avg_speed_mph ?? 0;
      existing.count += 1;
      zoneScores.set(row.zone_id, existing);
    }
    return Array.from(zoneScores.values())
      .map((z) => ({
        zone: z.zone,
        avgScore: Math.round(z.score / z.count),
        volume: z.volume,
        avgSpeed: (z.avgSpeed / z.count).toFixed(1),
      }))
      .sort((a, b) => b.avgScore - a.avgScore)
      .slice(0, 10);
  }, [data]);

  const scoreColor = (s: number) => {
    if (s >= 70) return "text-red-600";
    if (s >= 45) return "text-amber-600";
    return "text-green-600";
  };

  return (
    <section className="rounded-2xl border border-ink/10 bg-white/80 p-4 shadow-panel">
      <h3 className="text-sm font-medium uppercase tracking-[0.2em] text-ink/70">
        Top Congested Zones
      </h3>
      <p className="mt-1 text-xs text-ink/60">
        Zones ranked by average congestion score
      </p>
      <div className="mt-4 overflow-x-auto">
        <table className="min-w-full text-left text-sm">
          <thead>
            <tr className="border-b border-ink/15 text-ink/70">
              <th className="px-2 py-2">Zone</th>
              <th className="px-2 py-2">Congestion</th>
              <th className="px-2 py-2">Avg Speed</th>
              <th className="px-2 py-2">Trip Volume</th>
            </tr>
          </thead>
          <tbody>
            {topCongested.map((z) => (
              <tr key={z.zone} className="border-b border-ink/10">
                <td className="px-2 py-2 font-mono">#{z.zone}</td>
                <td className={`px-2 py-2 font-semibold ${scoreColor(z.avgScore)}`}>
                  {z.avgScore}
                </td>
                <td className="px-2 py-2">{z.avgSpeed} mph</td>
                <td className="px-2 py-2">{z.volume.toLocaleString()}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  );
}
