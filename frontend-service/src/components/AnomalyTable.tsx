import { useMemo } from "react";

import type { AnomalyRecord } from "../types";

type AnomalyTableProps = {
  data: AnomalyRecord[];
};

export default function AnomalyTable({ data }: AnomalyTableProps) {
  const sorted = useMemo(
    () =>
      [...data].sort((a, b) => {
        const sa = a.severity ?? 0;
        const sb = b.severity ?? 0;
        return sb - sa;
      }),
    [data],
  );

  const badgeColor = (type: string | null) => {
    if (type === "spike") return "bg-amber-100 text-amber-800 border-amber-300";
    if (type === "drop") return "bg-blue-100 text-blue-800 border-blue-300";
    return "bg-gray-100 text-gray-800 border-gray-300";
  };

  const severityBar = (s: number | null) => {
    const pct = s != null ? Math.round(s * 100) : 0;
    return (
      <div className="flex items-center gap-2">
        <div className="h-2 w-20 overflow-hidden rounded-full bg-ink/10">
          <div
            className={`h-full rounded-full transition-all ${pct > 66 ? "bg-red-500" : pct > 33 ? "bg-amber-500" : "bg-blue-500"}`}
            style={{ width: `${pct}%` }}
          />
        </div>
        <span className="text-xs text-ink/70">{pct}%</span>
      </div>
    );
  };

  return (
    <section className="rounded-2xl border border-ink/10 bg-white/80 p-4 shadow-panel">
      <h3 className="text-sm font-medium uppercase tracking-[0.2em] text-ink/70">
        Anomaly Detection
      </h3>
      <p className="mt-1 text-xs text-ink/60">
        Unusual trip patterns detected by IsolationForest
      </p>
      <div className="mt-4 max-h-80 overflow-y-auto">
        <table className="min-w-full text-left text-sm">
          <thead className="sticky top-0 bg-white/90">
            <tr className="border-b border-ink/15 text-ink/70">
              <th className="px-2 py-2">Type</th>
              <th className="px-2 py-2">Zone</th>
              <th className="px-2 py-2">Severity</th>
              <th className="px-2 py-2">Trip Count</th>
              <th className="px-2 py-2">Description</th>
            </tr>
          </thead>
          <tbody>
            {sorted.slice(0, 50).map((a, i) => (
              <tr key={a.anomaly_id ?? i} className="border-b border-ink/10">
                <td className="px-2 py-2">
                  <span
                    className={`rounded border px-2 py-0.5 text-xs font-medium ${badgeColor(a.anomaly_type)}`}
                  >
                    {a.anomaly_type ?? "unknown"}
                  </span>
                </td>
                <td className="px-2 py-2 font-mono">#{a.zone_id}</td>
                <td className="px-2 py-2">{severityBar(a.severity)}</td>
                <td className="px-2 py-2 font-mono">{a.trip_count ?? 0}</td>
                <td className="max-w-xs truncate px-2 py-2 text-ink/75">
                  {a.description ?? ""}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  );
}
