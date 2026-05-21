from __future__ import annotations

import base64
import json
from datetime import date, datetime, timedelta, timezone
from urllib import request as urlrequest
from urllib.error import HTTPError, URLError

from ..models import UsageRecord
from .base import UsageProvider


class CursorAdminApiProvider(UsageProvider):
    name = "cursor"
    base_url = "https://api.cursor.com"

    def __init__(self, api_key: str):
        self.api_key = api_key.strip()

    def _auth_header(self) -> str:
        token = base64.b64encode(f"{self.api_key}:".encode("utf-8")).decode("ascii")
        return f"Basic {token}"

    def _request_json(self, method: str, path: str, payload: dict | None = None) -> dict:
        data = None
        headers = {
            "Authorization": self._auth_header(),
            "Content-Type": "application/json",
            "Accept": "application/json",
        }
        if payload is not None:
            data = json.dumps(payload).encode("utf-8")
        req = urlrequest.Request(f"{self.base_url}{path}", data=data, headers=headers, method=method)
        try:
            with urlrequest.urlopen(req, timeout=30) as resp:
                body = resp.read().decode("utf-8")
                return json.loads(body) if body else {}
        except HTTPError as exc:
            detail = exc.read().decode("utf-8", errors="replace")
            raise RuntimeError(f"Cursor API error {exc.code}: {detail}") from exc
        except URLError as exc:
            raise RuntimeError(f"Cursor API request failed: {exc.reason}") from exc

    def fetch(self, start: date, end: date) -> list[UsageRecord]:
        # Cursor docs cap each request at 90 days, so we chunk the inclusive range [start, end].
        records: list[UsageRecord] = []
        cursor_start = start
        while cursor_start <= end:
            chunk_end = min(cursor_start + timedelta(days=89), end)
            payload = {
                "startDate": int(datetime.combine(cursor_start, datetime.min.time(), tzinfo=timezone.utc).timestamp() * 1000),
                "endDate": int(datetime.combine(chunk_end + timedelta(days=1), datetime.min.time(), tzinfo=timezone.utc).timestamp() * 1000),
            }
            response = self._request_json("POST", "/teams/daily-usage-data", payload)
            for item in response.get("data", []):
                records.append(self._normalize(item))
            cursor_start = chunk_end + timedelta(days=1)
        return records

    def _normalize(self, item: dict) -> UsageRecord:
        raw_date = item.get("date")
        if isinstance(raw_date, (int, float)):
            day = datetime.fromtimestamp(raw_date / 1000, tz=timezone.utc).date()
        else:
            day = date.fromisoformat(str(raw_date)[:10])

        requests = int(item.get("composerRequests", 0)) + int(item.get("chatRequests", 0)) + int(item.get("agentRequests", 0))
        accepted = int(item.get("totalAccepts", 0))
        rejected = int(item.get("totalRejects", 0))
        model_breakdown = {
            "composer": int(item.get("composerRequests", 0)),
            "chat": int(item.get("chatRequests", 0)),
            "agent": int(item.get("agentRequests", 0)),
            "tabs_shown": int(item.get("totalTabsShown", 0)),
            "tabs_accepted": int(item.get("totalTabsAccepted", 0)),
            "applies": int(item.get("totalApplies", 0)),
            "cmdk_usages": int(item.get("cmdkUsages", 0)),
            "subscription_included_reqs": int(item.get("subscriptionIncludedReqs", 0)),
            "api_key_reqs": int(item.get("apiKeyReqs", 0)),
            "usage_based_reqs": int(item.get("usageBasedReqs", 0)),
            "bugbot_usages": int(item.get("bugbotUsages", 0)),
        }
        spend = item.get("spendUsd")
        if spend is None:
            spend = item.get("spend")
        return UsageRecord(
            provider=self.name,
            day=day,
            requests=requests,
            accepted=accepted,
            rejected=rejected,
            active=bool(item.get("isActive")) if item.get("isActive") is not None else None,
            lines_added=int(item.get("totalLinesAdded", 0)),
            lines_deleted=int(item.get("totalLinesDeleted", 0)),
            spend_usd=float(spend) if spend is not None else None,
            model_breakdown=model_breakdown,
            raw=item,
        )
