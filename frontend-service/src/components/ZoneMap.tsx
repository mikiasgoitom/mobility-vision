import { CircleMarker, MapContainer, TileLayer, Tooltip } from "react-leaflet";

import type { Trip } from "../types";

type ZoneMapProps = {
  trips: Trip[];
};

function zoneToLatLng(zoneId: number): [number, number] {
  const baseLat = 40.62;
  const baseLng = -74.15;
  const latOffset = (zoneId % 16) * 0.02;
  const lngOffset = (zoneId % 20) * 0.03;
  return [baseLat + latOffset, baseLng + lngOffset];
}

export default function ZoneMap({ trips }: ZoneMapProps) {
  return (
    <section className="rounded-2xl border border-ink/10 bg-white/80 p-4 shadow-panel">
      <h3 className="text-sm font-medium uppercase tracking-[0.2em] text-ink/70">
        Pickup Zone Signals
      </h3>
      <p className="mt-1 text-xs text-ink/60">
        Approximate coordinates derived from zone IDs for local demo
        visualization.
      </p>
      <div className="mt-4 h-72 overflow-hidden rounded-xl">
        <MapContainer
          center={[40.73, -73.94]}
          zoom={10}
          className="h-full w-full"
        >
          <TileLayer
            attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
            url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
          />
          {trips.map((trip) => {
            const [lat, lng] = zoneToLatLng(trip.pickup_location_id);
            return (
              <CircleMarker
                key={trip.trip_id}
                center={[lat, lng]}
                radius={6}
                pathOptions={{ color: "#14796f", fillOpacity: 0.55 }}
              >
                <Tooltip direction="top" offset={[0, -4]} opacity={1}>
                  <span>
                    Trip #{trip.trip_id} | Zone {trip.pickup_location_id} | $
                    {trip.total_amount?.toFixed(2)}
                  </span>
                </Tooltip>
              </CircleMarker>
            );
          })}
        </MapContainer>
      </div>
    </section>
  );
}
