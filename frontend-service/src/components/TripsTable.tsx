import type { Trip } from "../types";

type TripsTableProps = {
  trips: Trip[];
};

export default function TripsTable({ trips }: TripsTableProps) {
  return (
    <section className="rounded-2xl border border-ink/10 bg-white/80 p-4 shadow-panel">
      <h3 className="text-sm font-medium uppercase tracking-[0.2em] text-ink/70">
        Latest Trips
      </h3>
      <div className="mt-4 overflow-x-auto">
        <table className="min-w-full text-left text-sm">
          <thead>
            <tr className="border-b border-ink/15 text-ink/70">
              <th className="px-2 py-2">Trip</th>
              <th className="px-2 py-2">Pickup</th>
              <th className="px-2 py-2">Route</th>
              <th className="px-2 py-2">Distance</th>
              <th className="px-2 py-2">Total</th>
            </tr>
          </thead>
          <tbody>
            {trips.map((trip) => (
              <tr key={trip.trip_id} className="border-b border-ink/10">
                <td className="px-2 py-2 font-mono">#{trip.trip_id}</td>
                <td className="px-2 py-2">
                  {new Date(trip.pickup_datetime).toLocaleString()}
                </td>
                <td className="px-2 py-2">{`${trip.pickup_location_id} -> ${trip.dropoff_location_id}`}</td>
                <td className="px-2 py-2">
                  {trip.trip_distance?.toFixed(1)} mi
                </td>
                <td className="px-2 py-2">${trip.total_amount?.toFixed(2)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  );
}
