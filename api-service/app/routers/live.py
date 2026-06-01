from __future__ import annotations

import asyncio
import random
from datetime import datetime, timezone, timedelta

from fastapi import APIRouter, Depends, WebSocket, WebSocketDisconnect
from fastapi.encoders import jsonable_encoder
from sqlalchemy.ext.asyncio import AsyncSession

from ..db import get_session
from .mobility import _fetch_all

router = APIRouter()

ZONE_IDS = list(range(1, 264))


def _gen_simulated_trip() -> dict:
    pickup_id = random.choice(ZONE_IDS)
    dropoff_id = random.choice([z for z in ZONE_IDS if z != pickup_id] + [pickup_id])
    now = datetime.now(timezone.utc) - timedelta(seconds=random.randint(0, 120))
    dur = round(random.gauss(15, 8), 2)
    dist = round(random.gauss(3.0, 2.5), 2)
    amount = round(3.5 + dist * 2.5 + random.gauss(0, 2), 2)
    return {
        "pickup_datetime": now.isoformat(),
        "dropoff_datetime": (now + timedelta(minutes=dur)).isoformat(),
        "pickup_location_id": pickup_id,
        "dropoff_location_id": dropoff_id,
        "total_amount": max(2.5, amount),
    }


async def _build_snapshot(session: AsyncSession) -> dict[str, object]:
    overview_rows = await _fetch_all(
        session,
        """
        SELECT
            (SELECT COUNT(*) FROM trips) AS trips,
            (SELECT COUNT(*) FROM temporal_hourly_patterns) AS temporal_hourly_patterns,
            (SELECT COUNT(*) FROM temporal_daily_trends) AS temporal_daily_trends,
            (SELECT COUNT(*) FROM congestion_index) AS congestion_index,
            (SELECT COUNT(*) FROM od_matrix) AS od_matrix,
            (SELECT COUNT(*) FROM zone_clusters) AS zone_clusters,
            (SELECT COUNT(*) FROM demand_forecast) AS demand_forecast,
            (SELECT COUNT(*) FROM anomalies) AS anomalies
        """,
    )
    anomalies = await _fetch_all(
        session,
        """
        SELECT anomaly_type, zone_id, severity, description, trip_count
        FROM anomalies
        ORDER BY severity DESC NULLS LAST
        LIMIT 3
        """,
    )
    return {
        "overview": overview_rows[0],
        "latest_trips": [_gen_simulated_trip() for _ in range(5)],
        "anomalies": anomalies,
    }


@router.websocket("/live/ws")
async def live_feed(websocket: WebSocket, session: AsyncSession = Depends(get_session)) -> None:
    await websocket.accept()
    try:
        while True:
            snapshot = await _build_snapshot(session)
            await websocket.send_json(jsonable_encoder(snapshot))
            await asyncio.sleep(5)
    except WebSocketDisconnect:
        return
