from __future__ import annotations

import json
import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Iterable

from .models import UsageRecord


SCHEMA = """
CREATE TABLE IF NOT EXISTS usage_records (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    provider TEXT NOT NULL,
    day TEXT NOT NULL,
    requests INTEGER NOT NULL DEFAULT 0,
    accepted INTEGER NOT NULL DEFAULT 0,
    rejected INTEGER NOT NULL DEFAULT 0,
    active INTEGER,
    lines_added INTEGER NOT NULL DEFAULT 0,
    lines_deleted INTEGER NOT NULL DEFAULT 0,
    spend_usd REAL,
    model_breakdown_json TEXT NOT NULL DEFAULT '{}',
    raw_json TEXT NOT NULL DEFAULT '{}',
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(provider, day)
);
"""


def connect(db_path: Path) -> sqlite3.Connection:
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn


def init_db(db_path: Path) -> None:
    conn = connect(db_path)
    try:
        conn.executescript(SCHEMA)
        conn.commit()
    finally:
        conn.close()


def upsert_records(db_path: Path, records: Iterable[UsageRecord]) -> int:
    conn = connect(db_path)
    count = 0
    try:
        for record in records:
            conn.execute(
                """
                INSERT INTO usage_records (
                    provider, day, requests, accepted, rejected, active,
                    lines_added, lines_deleted, spend_usd,
                    model_breakdown_json, raw_json
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(provider, day) DO UPDATE SET
                    requests=excluded.requests,
                    accepted=excluded.accepted,
                    rejected=excluded.rejected,
                    active=excluded.active,
                    lines_added=excluded.lines_added,
                    lines_deleted=excluded.lines_deleted,
                    spend_usd=excluded.spend_usd,
                    model_breakdown_json=excluded.model_breakdown_json,
                    raw_json=excluded.raw_json
                """,
                (
                    record.provider,
                    record.day.isoformat(),
                    record.requests,
                    record.accepted,
                    record.rejected,
                    None if record.active is None else int(record.active),
                    record.lines_added,
                    record.lines_deleted,
                    record.spend_usd,
                    json.dumps(record.model_breakdown, ensure_ascii=False),
                    json.dumps(record.raw, ensure_ascii=False, default=str),
                ),
            )
            count += 1
        conn.commit()
        return count
    finally:
        conn.close()


def load_records(db_path: Path, provider: str | None = None) -> list[UsageRecord]:
    conn = connect(db_path)
    try:
        if provider:
            rows = conn.execute(
                "SELECT * FROM usage_records WHERE provider = ? ORDER BY day",
                (provider,),
            ).fetchall()
        else:
            rows = conn.execute("SELECT * FROM usage_records ORDER BY provider, day").fetchall()
        records: list[UsageRecord] = []
        for row in rows:
            records.append(
                UsageRecord(
                    provider=row["provider"],
                    day=datetime.strptime(row["day"], "%Y-%m-%d").date(),
                    requests=row["requests"],
                    accepted=row["accepted"],
                    rejected=row["rejected"],
                    active=None if row["active"] is None else bool(row["active"]),
                    lines_added=row["lines_added"],
                    lines_deleted=row["lines_deleted"],
                    spend_usd=row["spend_usd"],
                    model_breakdown=json.loads(row["model_breakdown_json"] or "{}"),
                    raw=json.loads(row["raw_json"] or "{}"),
                )
            )
        return records
    finally:
        conn.close()
