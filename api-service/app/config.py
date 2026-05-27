from __future__ import annotations

import os
from dataclasses import dataclass, field


def _parse_csv(value: str | None, default: list[str]) -> list[str]:
    if not value:
        return default
    items = [item.strip() for item in value.split(",")]
    return [item for item in items if item]


@dataclass(frozen=True)
class Settings:
    database_url: str = os.getenv(
        "DATABASE_URL",
        "postgresql+asyncpg://mobility_user:mobility_secure_pass_2024@postgres-service:5432/urban_mobility",
    )
    cors_origins: list[str] = field(default_factory=lambda: _parse_csv(os.getenv("CORS_ORIGINS"), ["http://localhost:3000"]))
    api_host: str = os.getenv("API_HOST", "0.0.0.0")
    api_port: int = int(os.getenv("API_PORT", "8000"))


settings = Settings()
