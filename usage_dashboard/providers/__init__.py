from __future__ import annotations

from .base import UsageProvider
from .cursor import CursorAdminApiProvider

AVAILABLE_PROVIDERS = ("cursor",)


def create_provider(name: str, *, cursor_api_key: str | None = None) -> UsageProvider:
    if name == "cursor":
        if not cursor_api_key:
            raise ValueError("CURSOR_API_KEY is required for Cursor fetches.")
        return CursorAdminApiProvider(cursor_api_key)
    raise ValueError(f"Unsupported provider: {name}")
