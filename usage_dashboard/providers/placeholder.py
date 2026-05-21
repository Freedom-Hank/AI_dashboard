from __future__ import annotations

from datetime import date

from ..models import UsageRecord
from .base import UsageProvider


class PlaceholderProvider(UsageProvider):
    def __init__(self, name: str):
        self.name = name

    def fetch(self, start: date, end: date) -> list[UsageRecord]:
        return []

