from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from typing import Any


@dataclass(slots=True)
class UsageRecord:
    provider: str
    day: date
    requests: int = 0
    accepted: int = 0
    rejected: int = 0
    active: bool | None = None
    lines_added: int = 0
    lines_deleted: int = 0
    spend_usd: float | None = None
    model_breakdown: dict[str, int] = field(default_factory=dict)
    raw: dict[str, Any] = field(default_factory=dict)

