from __future__ import annotations

import asyncio

from fastapi import APIRouter, Depends, WebSocket, WebSocketDisconnect
from fastapi.encoders import jsonable_encoder
from sqlalchemy.ext.asyncio import AsyncSession

from ..db import get_session
from .mobility import _fetch_all

router = APIRouter()


async def _build_snapshot(session: AsyncSession) -> dict[str, object]:
    overview_rows = await _fetch_all(
        session,
        """
        SELECT
            (SELECT COUNT(*) FROM trips) AS trips,
            (SELECT COUNT(*) FROM temporal_hourly_patterns) AS temporal_hourly_patterns,
            (SELECT COUNT(*) FROM temporal_daily_trends) AS temporal_daily_trends,
            (SELECT COUNT(*) FROM congestion_index) AS congestion_index,
            (SELECT COUNT(*) FROM anomalies) AS anomalies
        """,
    )
    latest_trips = await _fetch_all(
        session,
        """
        SELECT pickup_datetime, dropoff_datetime, pickup_location_id, dropoff_location_id, total_amount
        FROM trips
        ORDER BY pickup_datetime DESC
        LIMIT 5
        """,
    )
    return {
        "overview": overview_rows[0],
        "latest_trips": latest_trips,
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
