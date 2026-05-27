import type { Overview, Trip } from "./types";

const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000";

async function requestJson<T>(path: string): Promise<T> {
  const response = await fetch(`${API_BASE_URL}${path}`);
  if (!response.ok) {
    throw new Error(
      `Request failed: ${response.status} ${response.statusText}`,
    );
  }
  return (await response.json()) as T;
}

export function fetchOverview(): Promise<Overview> {
  return requestJson<Overview>("/api/overview");
}

export function fetchRecentTrips(limit = 20): Promise<Trip[]> {
  return requestJson<Trip[]>(`/api/trips/recent?limit=${limit}`);
}
