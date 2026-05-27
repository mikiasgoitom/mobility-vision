# Technology Selection

## Locked Technology Stack (Project Requirement)

This project follows the locked stack provided in the thesis specification. The stack is intentionally constrained to be runnable on an 8GB RAM machine using Docker Compose.

Primary components (locked):

- Frontend: React 18 + TypeScript + Vite + TailwindCSS + React Leaflet + Recharts
- Backend API: FastAPI (async) + SQLAlchemy (async) + Pydantic v2 + asyncpg
- Analytics: PySpark (configured for low memory), Pandas, NumPy, scikit-learn, LightGBM
- Database: PostgreSQL 15 + PostGIS 3.3
- Orchestration: Docker Compose (single-machine)
- Data interchange: Parquet + Arrow (where needed)

Rationale for locked choices:

- FastAPI + asyncpg: lightweight async API that scales on a single host and integrates with PostGIS.
- DuckDB is used for local ad-hoc queries during development, while PostGIS stores authoritative spatial data.
- PySpark is included but configured to strict memory limits so large operations can be demonstrated on a cloud VM for final evidence.

Memory policy:

- The Docker Compose stack must enforce memory limits so total container memory ≤ 6GB by default. Spark driver/executor sizes are strictly limited per the specification.

Tooling notes:

- Use `postgis/postgis:15-3.3` for the database image.
- Use Python 3.11-slim base images for services.
- Use Node 20-alpine for frontend.
