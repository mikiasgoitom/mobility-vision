# Frontend Service

React + TypeScript + Vite dashboard for Urban Mobility analytics.

## Features

- API-backed summary cards
- Recent trip revenue chart
- Zone signal map (demo coordinates from zone IDs)
- Live websocket ticker from `/api/live/ws`

## Local commands

```bash
npm install
npm run dev
npm run build
```

Environment variables:

- `VITE_API_BASE_URL` (default: `http://localhost:8000`)
- `VITE_WS_URL` (default: `ws://localhost:8000/api/live/ws`)
