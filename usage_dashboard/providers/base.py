from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import date

from ..models import UsageRecord


class UsageProvider(ABC):
    name: str

    @abstractmethod
    def fetch(self, start: date, end: date) -> list[UsageRecord]:
        raise NotImplementedError

