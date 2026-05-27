import type { WsSnapshot } from "../types";

type LiveTickerProps = {
  snapshot: WsSnapshot | null;
  connected: boolean;
};

export default function LiveTicker({ snapshot, connected }: LiveTickerProps) {
  const text = snapshot
    ? `Live: ${snapshot.latest_trips.length} recent records streamed | Trips: ${snapshot.overview.trips ?? 0}`
    : "Waiting for live stream...";

  return (
    <div className="overflow-hidden rounded-xl border border-ink/15 bg-ink/95 px-4 py-3 text-paper">
      <div className="animate-[marquee_18s_linear_infinite] whitespace-nowrap text-sm">
        {connected ? "● " : "○ "}
        {text}
      </div>
    </div>
  );
}
