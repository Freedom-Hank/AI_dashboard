from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Settings:
    db_path: Path
    cursor_api_key: str | None
    host: str
    port: int


def load_settings() -> Settings:
    base_dir = Path(os.getenv("USAGE_DASHBOARD_HOME", Path.cwd() / ".usage-dashboard"))
    base_dir.mkdir(parents=True, exist_ok=True)
    return Settings(
        db_path=Path(os.getenv("USAGE_DASHBOARD_DB", base_dir / "usage.sqlite3")),
        cursor_api_key=os.getenv("CURSOR_API_KEY"),
        host=os.getenv("USAGE_DASHBOARD_HOST", "127.0.0.1"),
        port=int(os.getenv("USAGE_DASHBOARD_PORT", "8501")),
    )
