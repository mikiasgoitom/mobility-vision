import type { WsSnapshot } from "../types";

type LiveTickerProps = {
  snapshot: WsSnapshot | null;
  connected: boolean;
};

export default function LiveTicker({ snapshot, connected }: LiveTickerProps) {
  const latest = snapshot?.latest_trips?.[0];
  const anomalyText = snapshot?.anomalies?.length
    ? ` | Anomalies: ${snapshot.anomalies.map((a) => `${a.anomaly_type}@#${a.zone_id}`).join(", ")}`
    : "";

  const liveInfo = latest
    ? `Live trip: zone ${latest.pickup_location_id} → ${latest.dropoff_location_id} | $${latest.total_amount.toFixed(2)} | ${new Date(latest.pickup_datetime).toLocaleTimeString()}`
    : "";

  const text = snapshot
    ? `Trips: ${snapshot.overview.trips?.toLocaleString() ?? "—"} | Forecast: ${snapshot.overview.demand_forecast?.toLocaleString() ?? "—"} rows${anomalyText} | ${liveInfo}`
    : "Waiting for live stream...";

  return (
    <div className="overflow-hidden rounded-xl border border-ink/15 bg-ink/95 px-4 py-3 text-paper">
      <div className="animate-[marquee_22s_linear_infinite] whitespace-nowrap text-sm">
        <span className={connected ? "text-green-400" : "text-ink/50"}>
          {connected ? "● LIVE" : "○ OFFLINE"}
        </span>
        {"  "}
        {text}
      </div>
    </div>
  );
}
